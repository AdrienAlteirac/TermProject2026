"""
Step 4 of the pipeline: the tables for Q4 (docs/PLAN.md, 50_forecast).

Q4 asks: can we predict whether an amendment passes, and which groups back it,
from WHO WROTE IT? Authors and results exist only from 15 January 2024, and there
are only 82 migration amendments, so we use ALL amendments since then and flag the
migration ones (our 490-vote scope).

Inputs we allow (known before the vote): the author groups, the author type
(group, committee, members, rapporteur), the type of procedure, the term, the
migration flag. Never the vote counts or the group positions: they are the answer.

Output (data/processed/):
    amendments.parquet               one row per amendment vote (target: adopted)
    amendment_group_support.parquet  one row per amendment x political group
                                     (target: supports = the group's position is FOR)

Run from the repo root (after src.positions):
    python -m src.amendments
"""

import pandas as pd

from src.config import GROUP_CODE_FIX, NO_GROUP_LINE, PROCESSED_DIR, RAW_DIR, VOTE_VALUE, term_of
from src.positions import unit_positions

FIRST_DAY = pd.Timestamp("2024-01-15")   # first vote with amendment authors in the data


def read_raw(name: str, **kwargs) -> pd.DataFrame:
    return pd.read_csv(RAW_DIR / f"{name}.csv.gz", **kwargs)


# --------------------------------------------------------------------------- #
# 1. One row per amendment vote
# --------------------------------------------------------------------------- #

def build_amendments() -> pd.DataFrame:
    votes = read_raw("votes", usecols=["id", "timestamp", "display_title", "is_main", "amendment_number",
                                       "procedure_reference", "procedure_type", "result"])
    votes = votes.rename(columns={"id": "vote_id"})
    votes["timestamp"] = pd.to_datetime(votes["timestamp"], format="ISO8601")

    # Same amendment rule as src/scope.py: not a main vote, and a number in amendment_number
    is_amendment = ~votes["is_main"] & votes["amendment_number"].astype(str).str.contains(r"\d", na=False)
    am = votes[is_amendment & (votes["timestamp"] >= FIRST_DAY) & votes["result"].isin(["ADOPTED", "REJECTED"])].copy()
    am["adopted"] = (am["result"] == "ADOPTED").astype(int)
    am["term"] = term_of(am["timestamp"])

    # Who wrote it: one column per author group (by_EPP, by_SD, ...) and per author type
    authors = read_raw("amendment_authors_votes")
    authors = authors[authors["vote_id"].isin(am["vote_id"])]
    authors["group_code"] = authors["group_code"].replace(GROUP_CODE_FIX)
    groups = authors[authors["author_type"] == "GROUP"]
    by_group = pd.crosstab(groups["vote_id"], groups["group_code"]).clip(upper=1).add_prefix("by_")
    by_type = pd.crosstab(authors["vote_id"], authors["author_type"]).clip(upper=1)
    by_type = by_type.reindex(columns=["COMMITTEE", "MEMBERS", "RAPPORTEUR"], fill_value=0)
    by_type.columns = ["by_committee", "by_members", "by_rapporteur"]

    am = am[am["vote_id"].isin(authors["vote_id"])]            # keep amendments whose author is known
    am = am.join(by_group, on="vote_id").join(by_type, on="vote_id")
    author_cols = [c for c in am.columns if c.startswith("by_")]
    am[author_cols] = am[author_cols].fillna(0).astype(int)
    am["n_author_groups"] = am[by_group.columns].sum(axis=1)

    mig = pd.read_parquet(PROCESSED_DIR / "mig_votes.parquet", columns=["vote_id"])
    am["migration"] = am["vote_id"].isin(mig["vote_id"]).astype(int)
    return am.sort_values("timestamp").reset_index(drop=True)


# --------------------------------------------------------------------------- #
# 2. One row per amendment x group: did the group back it?
# --------------------------------------------------------------------------- #

def build_group_support(am: pd.DataFrame) -> pd.DataFrame:
    """Group positions on every amendment (same rules as src/positions.py), read from
    member_votes in pieces. A group with no clear position (tie, < 2 present) is left out."""
    wanted = set(am["vote_id"])
    pieces = [chunk[chunk["vote_id"].isin(wanted)] for chunk in read_raw("member_votes", chunksize=2_000_000)]
    mv = pd.concat(pieces, ignore_index=True)
    mv["group_code"] = mv["group_code"].replace(GROUP_CODE_FIX)
    mv["value"] = mv["position"].map(VOTE_VALUE)
    mv["term"] = mv["vote_id"].map(am.set_index("vote_id")["term"])

    groups = unit_positions(mv, "group_code")
    groups = groups[groups["position"].notna() & ~groups["group_code"].isin(NO_GROUP_LINE)]
    support = groups[["vote_id", "group_code", "position"]].copy()
    support["supports"] = (support["position"] == "FOR").astype(int)

    keep = ["vote_id", "timestamp", "term", "migration", "procedure_type", "n_author_groups"] + \
           [c for c in am.columns if c.startswith("by_")]
    support = support.merge(am[keep], on="vote_id", how="inner")
    # Did this group write (or co-write) the amendment?
    support["own_amendment"] = [row.get(f"by_{g}", 0) for row, g in
                                zip(support.to_dict("records"), support["group_code"])]
    return support.drop(columns="position").sort_values("timestamp").reset_index(drop=True)


def main() -> None:
    am = build_amendments()
    support = build_group_support(am)
    am.to_parquet(PROCESSED_DIR / "amendments.parquet", index=False)
    support.to_parquet(PROCESSED_DIR / "amendment_group_support.parquet", index=False)

    print(f"amendments:               {len(am):,} ({am['adopted'].mean():.1%} adopted, "
          f"{am['migration'].sum()} on migration)")
    print(f"  from {am['timestamp'].min().date()} to {am['timestamp'].max().date()}")
    print(f"amendment x group rows:   {len(support):,} ({support['supports'].mean():.1%} supported)")


if __name__ == "__main__":
    main()
