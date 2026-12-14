"""
Preprocessing pipeline for the European Parliament roll-call votes project.

Data: HowTheyVote.eu CSV export (https://github.com/HowTheyVote/data/releases/latest)
Scope: Term 10 (from 2024-07-16), topics:
    - Climate / energy : OEIL 3.60, 3.70
    - Social           : OEIL 4.10, 4.15, 1.20.02
    - Migration        : OEIL 7.10

Steps:
    1. load      -> read the small CSVs, and use DuckDB to filter the large member_votes.csv
                    (~850 MB) directly on disk, so it never sits fully in memory
    2. filter    -> keep only Term 10 votes on the selected topics
    3. join      -> attach votes, members, groups and countries to every MEP vote
    4. clean     -> fix types, normalise categories, drop duplicates
    5. save      -> write tidy Parquet files to data/processed/

Usage (from the repo root, with the venv active):
    python preprocessing.py                     # expects the CSVs in data/raw/
    python preprocessing.py --raw-dir path/to/csvs
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import polars as pl
import pyarrow  # noqa: F401  (Parquet engine for pandas)
from tqdm import tqdm

# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #

ROOT = Path(__file__).resolve().parent
RAW_DIR = ROOT / "data" / "raw"
OUT_DIR = ROOT / "data" / "processed"

TERM = 10
TERM_START = pd.Timestamp("2024-07-16")  # start of the 10th legislative term

# OEIL subject codes. A vote matches a topic if one of its subject codes starts
# with one of these prefixes (so "3.60" also covers "3.60.01", "3.60.04", ...).
TOPICS: dict[str, list[str]] = {
    "climate_energy": ["3.60", "3.70"],
    "social": ["4.10", "4.15", "1.20.02"],
    "migration": ["7.10"],
}

# Vote positions as they appear in member_votes.csv
POSITIONS = ["FOR", "AGAINST", "ABSTENTION", "DID_NOT_VOTE"]

# All 19 tables of the export (file stem -> description)
TABLES = {
    "votes": "one row per roll-call vote",
    "member_votes": "one row per MEP per vote (large, ~850 MB)",
    "members": "MEPs",
    "countries": "member states",
    "groups": "political groups",
    "group_memberships": "MEP -> group, per term and period",
    "national_parties": "national parties",
    "national_party_memberships": "MEP -> national party, per period",
    "eurovoc_concepts": "EuroVoc thesaurus concepts",
    "eurovoc_concept_votes": "vote -> EuroVoc concept",
    "oeil_subjects": "Legislative Observatory (OEIL) subjects",
    "oeil_subject_votes": "vote -> OEIL subject",
    "geo_areas": "geographic areas",
    "geo_area_votes": "vote -> geographic area",
    "committees": "EP committees",
    "responsible_committee_votes": "vote -> responsible committee",
    "amendment_authors_votes": "who tabled the amendment voted on",
    "amendment_urls": "links to amendment texts",
    "groups_required_for_majority": "groups whose votes were needed for a majority",
}

log = logging.getLogger("preprocessing")


# --------------------------------------------------------------------------- #
# 1. Load
# --------------------------------------------------------------------------- #

def csv_path(raw_dir: Path, name: str) -> Path:
    """Return the path of a table, accepting both .csv and .csv.gz."""
    for suffix in (".csv", ".csv.gz"):
        p = raw_dir / f"{name}{suffix}"
        if p.exists():
            return p
    raise FileNotFoundError(f"{name}.csv(.gz) not found in {raw_dir}")


def load_table(raw_dir: Path, name: str) -> pd.DataFrame:
    """Load a small table with pandas."""
    df = pd.read_csv(csv_path(raw_dir, name), low_memory=False)
    log.info("loaded %-30s %8d rows", name, len(df))
    return df


def load_small_tables(raw_dir: Path) -> dict[str, pd.DataFrame]:
    """Load every table except member_votes (handled by DuckDB)."""
    names = [t for t in TABLES if t != "member_votes"]
    return {name: load_table(raw_dir, name) for name in tqdm(names, desc="loading CSVs")}


def load_member_votes(raw_dir: Path, vote_ids: list[int]) -> pd.DataFrame:
    """Read only the rows of member_votes.csv that belong to the selected votes.

    DuckDB scans the CSV on disk and returns just the matching rows,
    which keeps memory use low even though the file is ~850 MB.
    """
    path = csv_path(raw_dir, "member_votes").as_posix()
    con = duckdb.connect()
    con.register("selected", pd.DataFrame({"vote_id": vote_ids}))
    df = con.execute(
        f"""
        SELECT mv.*
        FROM read_csv_auto('{path}', header = true) AS mv
        JOIN selected USING (vote_id)
        """
    ).df()
    con.close()
    log.info("loaded %-30s %8d rows (filtered)", "member_votes", len(df))
    return df


# --------------------------------------------------------------------------- #
# 2. Filter
# --------------------------------------------------------------------------- #

def topic_of(code: str) -> str | None:
    """Map one OEIL subject code to a topic name, or None."""
    for topic, prefixes in TOPICS.items():
        if any(code == p or code.startswith(p + ".") for p in prefixes):
            return topic
    return None


def select_votes(t: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Return Term 10 votes on the selected topics, with a `topics` column."""
    votes = t["votes"].copy()
    votes["timestamp"] = pd.to_datetime(votes["timestamp"], errors="coerce")
    votes = votes[votes["timestamp"] >= TERM_START]

    subj = t["oeil_subject_votes"].copy()
    subj["topic"] = subj["oeil_subject_code"].astype(str).map(topic_of)
    subj = subj.dropna(subset=["topic"])

    # A vote can belong to several topics: keep them as a sorted, "|"-joined label.
    topics = (
        subj.groupby("vote_id")["topic"]
        .agg(lambda s: "|".join(sorted(set(s))))
        .rename("topics")
    )
    votes = votes.merge(topics, left_on="id", right_index=True, how="inner")
    log.info("selected %d votes (term %d, %s)", len(votes), TERM, ", ".join(TOPICS))
    return votes


# --------------------------------------------------------------------------- #
# 3. Join
# --------------------------------------------------------------------------- #

def build_member_votes(t: dict[str, pd.DataFrame], votes: pd.DataFrame,
                       member_votes: pd.DataFrame) -> pd.DataFrame:
    """One row per MEP per selected vote, with vote, member, group and country info."""
    members = t["members"][["id", "first_name", "last_name", "date_of_birth"]].rename(
        columns={"id": "member_id"}
    )
    groups = t["groups"][["code", "label"]].rename(
        columns={"code": "group_code", "label": "group_label"}
    )
    countries = t["countries"][["code", "label"]].rename(
        columns={"code": "country_code", "label": "country_label"}
    )
    vote_cols = ["id", "timestamp", "display_title", "procedure_reference",
                 "is_main", "result", "topics"]
    v = votes[vote_cols].rename(columns={"id": "vote_id"})

    df = (
        member_votes
        .merge(v, on="vote_id", how="inner")
        .merge(members, on="member_id", how="left")
        .merge(groups, on="group_code", how="left")
        .merge(countries, on="country_code", how="left")
    )
    return df


def build_vote_features(t: dict[str, pd.DataFrame], votes: pd.DataFrame) -> pd.DataFrame:
    """Vote-level table: votes + amendment authors + groups needed for majority."""
    ids = set(votes["id"])
    authors = t["amendment_authors_votes"]
    authors = authors[authors["vote_id"].isin(ids)]
    author_summary = (
        authors.groupby("vote_id")
        .agg(author_types=("author_type", lambda s: "|".join(sorted(set(s.dropna().astype(str))))),
             author_groups=("group_code", lambda s: "|".join(sorted(set(s.dropna().astype(str))))))
    )
    majority = t["groups_required_for_majority"]
    majority = majority[majority["vote_id"].isin(ids)].set_index("vote_id")

    return (
        votes
        .merge(author_summary, left_on="id", right_index=True, how="left")
        .merge(majority, left_on="id", right_index=True, how="left")
    )


# --------------------------------------------------------------------------- #
# 4. Clean
# --------------------------------------------------------------------------- #

def clean_member_votes(df: pd.DataFrame) -> pd.DataFrame:
    df = df.drop_duplicates(subset=["vote_id", "member_id"])
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df["date_of_birth"] = pd.to_datetime(df["date_of_birth"], errors="coerce")
    df["position"] = pd.Categorical(df["position"].str.upper(), categories=POSITIONS)
    for col in ["country_code", "group_code", "topics"]:
        df[col] = df[col].astype("category")
    # Numeric encoding useful for similarity / cohesion analysis
    df["vote_value"] = df["position"].map(
        {"FOR": 1, "AGAINST": -1, "ABSTENTION": 0, "DID_NOT_VOTE": np.nan}
    ).astype("float")
    return df


def clean_votes(df: pd.DataFrame) -> pd.DataFrame:
    df = df.drop_duplicates(subset=["id"])
    count_cols = ["count_for", "count_against", "count_abstention", "count_did_not_vote"]
    df[count_cols] = df[count_cols].apply(pd.to_numeric, errors="coerce").astype("Int64")
    df["turnout"] = df[["count_for", "count_against", "count_abstention"]].sum(axis=1)
    df["margin"] = (df["count_for"] - df["count_against"]) / df["turnout"].replace(0, np.nan)
    return df


# --------------------------------------------------------------------------- #
# 5. Save
# --------------------------------------------------------------------------- #

def save(df: pd.DataFrame, name: str, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{name}.parquet"
    df.to_parquet(path, index=False)
    log.info("saved %-30s %8d rows -> %s", name, len(df), path)


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #

def run(raw_dir: Path, out_dir: Path) -> None:
    tables = load_small_tables(raw_dir)
    votes = select_votes(tables)
    member_votes = load_member_votes(raw_dir, votes["id"].tolist())

    mv = clean_member_votes(build_member_votes(tables, votes, member_votes))
    vf = clean_votes(build_vote_features(tables, votes))

    save(mv, "member_votes_term10_topics", out_dir)
    save(vf, "votes_term10_topics", out_dir)
    for ref in ["members", "groups", "countries", "group_memberships", "national_parties"]:
        save(tables[ref], ref, out_dir)

    # Quick sanity check with polars (fast for later analysis too)
    summary = (
        pl.read_parquet(out_dir / "member_votes_term10_topics.parquet")
        .group_by("topics")
        .agg(pl.col("vote_id").n_unique().alias("votes"), pl.len().alias("mep_votes"))
        .sort("votes", descending=True)
    )
    print(summary)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--raw-dir", type=Path, default=RAW_DIR)
    parser.add_argument("--out-dir", type=Path, default=OUT_DIR)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    run(args.raw_dir, args.out_dir)


if __name__ == "__main__":
    main()
