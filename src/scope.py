"""Migration scope (docs/PLAN.md 2.4 C) -> data/processed/mig_votes, mig_member_votes.

Rule (PLAN, PROPOSED): a vote is a migration vote if it has at least one selected OEIL subject
OR at least one selected EuroVoc concept. LIBE and title keywords are extra signals only.

We never merge all raw tables into one big table. Each tag table is reduced to one row per vote
first (no many-to-many explosion), then joined to `votes` with a one-to-one check.

The large member_votes.csv (~850 MB) is filtered on disk by DuckDB: only the rows of the
selected votes are read into memory.

Run from the repository root:  .venv\\Scripts\\python.exe -m src.scope
"""

from __future__ import annotations

import logging

import duckdb
import numpy as np
import pandas as pd

from src import config as C

log = logging.getLogger("scope")


# --------------------------------------------------------------------------- #
# Loading
# --------------------------------------------------------------------------- #
def raw_path(name: str):
    """Path of a raw table, accepting .csv and .csv.gz."""
    for suffix in (".csv", ".csv.gz"):
        p = C.RAW / f"{name}{suffix}"
        if p.exists():
            return p
    raise FileNotFoundError(f"{name}.csv(.gz) not found in {C.RAW}")


def load_votes() -> pd.DataFrame:
    """All roll-call votes, with typed timestamp and the time features used in every notebook."""
    v = pd.read_csv(raw_path("votes"), dtype={"amendment_number": str})
    v["timestamp"] = pd.to_datetime(v["timestamp"], format="ISO8601")
    assert v["id"].is_unique, "votes.id is not unique"
    return add_time_features(v.rename(columns={"id": "vote_id"}))


def add_time_features(df: pd.DataFrame, ts: str = "timestamp") -> pd.DataFrame:
    t = df[ts]
    df["date"] = t.dt.normalize()
    df["year"] = t.dt.year.astype("int16")
    df["month"] = t.dt.month.astype("int8")
    df["quarter"] = t.dt.quarter.astype("int8")
    df["year_month"] = t.dt.to_period("M").astype(str)
    df["year_quarter"] = t.dt.to_period("Q").astype(str)
    df["term"] = C.term_of(t)
    return df


def load_tag_table(name: str, code_col: str) -> pd.DataFrame:
    t = pd.read_csv(raw_path(name), dtype={code_col: str})
    assert not t.duplicated().any(), f"duplicate rows in {name}"
    return t


# --------------------------------------------------------------------------- #
# Vote type (PROPOSED is_amendment definition)
# --------------------------------------------------------------------------- #
def vote_type(votes: pd.DataFrame) -> pd.Series:
    """main / amendment / separate_vote / other.

    - main: `is_main` is True (final vote on the text, incl. provisional agreements)
    - amendment: description contains "Am <number>" (present in every year of the data)
    - separate_vote: a separate or split vote on a part of the original text (§, recital, article)
    - other: procedural or unlabelled votes
    """
    d = votes["description"].fillna("")
    is_amd = d.str.contains(C.AMENDMENT_PATTERN, regex=True)
    is_part = d.str.contains(
        r"(?i)^(?:§|considérant|article|annexe|visa|après|avant|point|tiret|recital|paragraph)"
        r"|/\d", regex=True)
    out = np.select([votes["is_main"], is_amd, is_part],
                    ["main", "amendment", "separate_vote"], "other")
    return pd.Series(out, index=votes.index)


# --------------------------------------------------------------------------- #
# Scope signals
# --------------------------------------------------------------------------- #
def per_vote_matches(tags: pd.DataFrame, code_col: str, codes: list[str],
                     topic_map: dict[str, str], prefix: str) -> pd.DataFrame:
    """One row per vote that matches at least one selected code (no join explosion)."""
    m = tags[tags[code_col].isin(codes)].copy()
    m["topic"] = m[code_col].map(topic_map)
    return m.groupby("vote_id").agg(
        **{f"n_{prefix}": (code_col, "nunique"),
           f"{prefix}_codes": (code_col, lambda s: "|".join(sorted(set(s)))),
           f"{prefix}_topics": ("topic", lambda s: "|".join(sorted(set(s))))})


def build_mig_votes(apply_exclusions: bool = True) -> pd.DataFrame:
    votes = load_votes()
    oeil = load_tag_table("oeil_subject_votes", "oeil_subject_code")
    eurovoc = load_tag_table("eurovoc_concept_votes", "eurovoc_concept_id")
    committees = load_tag_table("responsible_committee_votes", "committee_code")

    # Check that every selected code exists in the dictionaries
    oeil_dict = pd.read_csv(raw_path("oeil_subjects"), dtype=str)
    ev_dict = pd.read_csv(raw_path("eurovoc_concepts"), dtype=str)
    missing = (set(C.OEIL_CODES) - set(oeil_dict["code"])) | (set(C.EUROVOC_IDS) - set(ev_dict["id"]))
    assert not missing, f"selected codes not in the dictionaries: {missing}"

    m_oeil = per_vote_matches(oeil, "oeil_subject_code", C.OEIL_CODES, C.TOPIC_OF_OEIL, "oeil")
    m_ev = per_vote_matches(eurovoc, "eurovoc_concept_id", C.EUROVOC_IDS, C.TOPIC_OF_EUROVOC,
                            "eurovoc")
    selected_ids = m_oeil.index.union(m_ev.index)          # PLAN rule: OEIL OR EuroVoc
    log.info("OEIL %d, EuroVoc %d, both %d, union %d votes", len(m_oeil), len(m_ev),
             len(m_oeil.index.intersection(m_ev.index)), len(selected_ids))

    mv = votes[votes["vote_id"].isin(selected_ids)].copy()
    mv = mv.merge(m_oeil, left_on="vote_id", right_index=True, how="left", validate="one_to_one")
    mv = mv.merge(m_ev, left_on="vote_id", right_index=True, how="left", validate="one_to_one")
    for p in ("oeil", "eurovoc"):
        mv[f"n_{p}"] = mv[f"n_{p}"].fillna(0).astype("int16")
        mv[f"{p}_codes"] = mv[f"{p}_codes"].fillna("")
        mv[f"{p}_topics"] = mv[f"{p}_topics"].fillna("")

    libe_ids = set(committees.loc[committees["committee_code"] == C.LIBE, "vote_id"])
    has_committee = set(committees["vote_id"])
    mv["match_oeil"] = mv["n_oeil"] > 0
    mv["match_eurovoc"] = mv["n_eurovoc"] > 0
    mv["match_libe"] = mv["vote_id"].isin(libe_ids)
    mv["has_committee_info"] = mv["vote_id"].isin(has_committee)   # LIBE unknown when False
    mv["match_title"] = mv["display_title"].fillna("").str.contains(
        C.TITLE_PATTERN, case=False, regex=True)
    mv["scope_score"] = (mv["n_oeil"] + mv["n_eurovoc"] + mv["match_libe"].astype(int)
                         + mv["match_title"].astype(int)).astype("int16")

    # Alternative rules, recorded as flags only (sensitivity analysis, not the team rule)
    mv["in_scope_oeil_only"] = mv["match_oeil"]
    mv["in_scope_strict"] = mv["match_oeil"] | (mv["match_eurovoc"] & mv["match_title"])

    # Topics: union of OEIL and EuroVoc sub-topics; primary topic when exactly one
    topics = (mv["oeil_topics"] + "|" + mv["eurovoc_topics"]).str.split("|").map(
        lambda xs: sorted({x for x in xs if x}))
    mv["topics"] = topics.map("|".join)
    for t in C.TOPICS:
        mv[f"topic_{t}"] = topics.map(lambda xs, t=t: t in xs)
    mv["topic_primary"] = topics.map(lambda xs: xs[0] if len(xs) == 1 else "mixed")

    # Vote type and procedure family
    mv["vote_type"] = vote_type(mv)
    mv["is_amendment"] = mv["vote_type"] == "amendment"
    mv["procedure_family"] = mv["procedure_type"].map(C.PROCEDURE_FAMILY).fillna("other")

    # Turnout from the official counts (present = FOR + AGAINST + ABSTENTION)
    cnt = ["count_for", "count_against", "count_abstention", "count_did_not_vote"]
    mv["n_present"] = mv[cnt[:3]].sum(axis=1)
    mv["n_members"] = mv[cnt].sum(axis=1)
    mv["absence_rate"] = mv["count_did_not_vote"] / mv["n_members"]

    # Manual exclusions, applied last (data/manual/scope_exclusions.csv, vote_id + reason)
    mv["excluded"] = False
    excl_path = C.MANUAL / "scope_exclusions.csv"
    if apply_exclusions and excl_path.exists():
        excl = pd.read_csv(excl_path)
        assert {"vote_id", "reason"} <= set(excl.columns)
        unknown = set(excl["vote_id"]) - set(mv["vote_id"])
        if unknown:
            log.warning("%d excluded vote_ids are not in scope", len(unknown))
        n_before = len(mv)
        mv = mv[~mv["vote_id"].isin(excl["vote_id"])]
        log.info("manual exclusions removed %d votes", n_before - len(mv))
    else:
        log.info("no data/manual/scope_exclusions.csv: no manual exclusion applied")

    mv = mv.drop(columns=["excluded"]).sort_values("timestamp").reset_index(drop=True)
    validate_mig_votes(mv)
    return mv


def validate_mig_votes(mv: pd.DataFrame) -> None:
    assert mv["vote_id"].is_unique
    assert (mv["match_oeil"] | mv["match_eurovoc"]).all(), "a vote is in scope without OEIL/EuroVoc"
    assert mv["timestamp"].notna().all()
    assert ((mv["term"] == 9) == (mv["timestamp"] < C.TERM_10_START)).all()
    assert mv["absence_rate"].between(0, 1).all()


# --------------------------------------------------------------------------- #
# Member votes, filtered on disk with DuckDB
# --------------------------------------------------------------------------- #
def build_mig_member_votes(mig_votes: pd.DataFrame) -> pd.DataFrame:
    wanted = mig_votes[["vote_id", "term"]]
    con = duckdb.connect()
    con.register("wanted", wanted)
    path = raw_path("member_votes").as_posix()
    df = con.execute(f"""
        SELECT m.vote_id, m.member_id, w.term, m.position, m.country_code, m.group_code,
               m.national_party_id
        FROM read_csv('{path}', header = true,
                      types = {{'national_party_id': 'BIGINT', 'vote_id': 'BIGINT',
                               'member_id': 'BIGINT'}}) AS m
        JOIN wanted AS w USING (vote_id)
    """).df()
    con.close()

    assert set(df["position"].unique()) <= set(C.POSITIONS), "unexpected position value"
    df["value"] = df["position"].map(C.VALUE).astype("float64")     # DID_NOT_VOTE -> NaN
    df["present"] = df["position"] != "DID_NOT_VOTE"
    df["national_party_id"] = df["national_party_id"].astype("Int64")
    for col in ("position", "country_code", "group_code"):
        df[col] = df[col].astype("category")
    df["term"] = df["term"].astype("int8")
    validate_mig_member_votes(df, mig_votes)
    return df.sort_values(["vote_id", "member_id"]).reset_index(drop=True)


def validate_mig_member_votes(df: pd.DataFrame, mig_votes: pd.DataFrame) -> None:
    assert not df.duplicated(["vote_id", "member_id"]).any(), "MEP twice in one vote"
    assert set(df["vote_id"]) == set(mig_votes["vote_id"]), "vote ids differ from mig_votes"
    assert df.loc[df["position"] == "DID_NOT_VOTE", "value"].isna().all()
    assert df.loc[df["position"] != "DID_NOT_VOTE", "value"].notna().all()
    # The individual records must add up to the official counts of each vote
    counts = df.pivot_table(index="vote_id", columns="position", values="member_id",
                            aggfunc="count", observed=False).fillna(0)
    ref = mig_votes.set_index("vote_id").loc[counts.index]
    for pos, col in [("FOR", "count_for"), ("AGAINST", "count_against"),
                     ("ABSTENTION", "count_abstention"), ("DID_NOT_VOTE", "count_did_not_vote")]:
        assert (counts[pos].astype(int) == ref[col]).all(), f"{pos} counts differ from votes.csv"


# --------------------------------------------------------------------------- #
# Scope variants for sensitivity analysis (none of them replaces the team rule)
# --------------------------------------------------------------------------- #
PROPOSED_REVIEW = C.MANUAL / "scope_review_procedures_proposed.csv"


def load_procedure_review(path=PROPOSED_REVIEW) -> pd.DataFrame:
    """Procedure-level relevance review (decision = exclude / review), PROPOSED, not applied."""
    rev = pd.read_csv(path)
    assert rev["procedure_reference"].is_unique
    assert set(rev["decision"]) <= {"exclude", "review"}
    return rev


def proposed_vote_exclusions(mig_votes: pd.DataFrame, decisions=("exclude",)) -> pd.DataFrame:
    """Expand the procedure review to vote_id + reason (the format of scope_exclusions.csv)."""
    rev = load_procedure_review()
    rev = rev[rev["decision"].isin(decisions)]
    out = mig_votes[["vote_id", "procedure_reference"]].merge(
        rev, on="procedure_reference", how="inner", validate="many_to_one")
    return out[["vote_id", "procedure_reference", "decision", "reason"]]


def scope_variants(mig_votes: pd.DataFrame) -> dict[str, pd.Series]:
    """Boolean masks over mig_votes, one per scope definition.

    plan        : PLAN rule (OEIL OR EuroVoc), no manual exclusion
    curated     : plan minus procedures proposed for exclusion (clear false positives)
    curated_min : curated minus procedures marked 'review' as well (most conservative)
    strict      : OEIL OR (EuroVoc AND title keyword)  (rule used in the Q2 branch)
    oeil_only   : OEIL subjects only (tagging coverage is stable over time)
    """
    ids = mig_votes["vote_id"]
    excl = set(proposed_vote_exclusions(mig_votes, ("exclude",))["vote_id"])
    rev = set(proposed_vote_exclusions(mig_votes, ("review",))["vote_id"])
    return {
        "plan": pd.Series(True, index=mig_votes.index),
        "curated": ~ids.isin(excl),
        "curated_min": ~ids.isin(excl | rev),
        "strict": mig_votes["in_scope_strict"],
        "oeil_only": mig_votes["in_scope_oeil_only"],
    }


def write_proposed_exclusions(mig_votes: pd.DataFrame) -> None:
    """data/manual/scope_exclusions_proposed.csv, for the team to approve (then rename)."""
    out = proposed_vote_exclusions(mig_votes, ("exclude", "review"))
    out.sort_values(["decision", "procedure_reference", "vote_id"]).to_csv(
        C.MANUAL / "scope_exclusions_proposed.csv", index=False)


def run() -> tuple[pd.DataFrame, pd.DataFrame]:
    C.PROCESSED.mkdir(parents=True, exist_ok=True)
    mig_votes = build_mig_votes()
    mig_member_votes = build_mig_member_votes(mig_votes)
    mig_votes.to_parquet(C.PROCESSED / "mig_votes.parquet", index=False)
    mig_member_votes.to_parquet(C.PROCESSED / "mig_member_votes.parquet", index=False)
    if PROPOSED_REVIEW.exists():
        write_proposed_exclusions(mig_votes)
    log.info("mig_votes: %d rows; mig_member_votes: %d rows", len(mig_votes), len(mig_member_votes))
    return mig_votes, mig_member_votes


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    run()
