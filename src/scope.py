"""
Step 2 of the pipeline: keep only migration votes (docs/PLAN.md, section 2.4 C).

A vote is a migration vote if (lists in src/config.py):
    it has a migration OEIL subject,
    OR it has a migration EuroVoc concept AND a migration word in its title.
EuroVoc alone is too broad: whole EU budgets carry a migration concept
(decided 16 Dec, issue #2). The LIBE committee is recorded but never selects a vote.

Output (data/processed/):
    mig_votes.parquet         one row per migration vote
    mig_member_votes.parquet  one row per MEP per migration vote

Run from the repo root (after src.download):
    python -m src.scope
"""

import pandas as pd

from src.config import (
    MANUAL_DIR,
    MIGRATION_COMMITTEE,
    MIGRATION_EUROVOC,
    MIGRATION_OEIL,
    MIGRATION_TITLE_WORDS,
    PROCESSED_DIR,
    RAW_DIR,
    VOTE_VALUE,
    term_of,
)


def read_raw(name: str, **kwargs) -> pd.DataFrame:
    """Read one table from data/raw/."""
    return pd.read_csv(RAW_DIR / f"{name}.csv.gz", **kwargs)


def count_matches(table: pd.DataFrame, column: str, wanted: dict) -> pd.Series:
    """For each vote, count how many of its tags are in the `wanted` list."""
    hits = table[table[column].isin(wanted.keys())]
    return hits.groupby("vote_id").size()


# --------------------------------------------------------------------------- #
# 1. Select the migration votes
# --------------------------------------------------------------------------- #

def build_mig_votes() -> pd.DataFrame:
    votes = read_raw("votes")
    votes = votes.rename(columns={"id": "vote_id"})
    # Some timestamps have fractions of a second ("...:37.025000"): ISO8601 accepts both.
    votes["timestamp"] = pd.to_datetime(votes["timestamp"], format="ISO8601")
    votes["term"] = term_of(votes["timestamp"])
    votes["year"] = votes["timestamp"].dt.year

    # Amendment vote = not a main vote, and the amendment number contains a digit
    # ("12", "13D", "1= 11="). A "§" alone is a vote on a paragraph, not an amendment.
    has_number = votes["amendment_number"].astype(str).str.contains(r"\d", na=False)
    votes["is_amendment"] = ~votes["is_main"] & has_number

    # Signal 1: OEIL subjects (codes read as text, so "7.10" stays "7.10")
    oeil = read_raw("oeil_subject_votes", dtype={"oeil_subject_code": str})
    votes["n_oeil"] = votes["vote_id"].map(count_matches(oeil, "oeil_subject_code", MIGRATION_OEIL))

    # Signal 2: EuroVoc concepts (ids read as text, some look like "c_ff638149")
    eurovoc = read_raw("eurovoc_concept_votes", dtype={"eurovoc_concept_id": str})
    votes["n_eurovoc"] = votes["vote_id"].map(
        count_matches(eurovoc, "eurovoc_concept_id", MIGRATION_EUROVOC)
    )
    votes[["n_oeil", "n_eurovoc"]] = votes[["n_oeil", "n_eurovoc"]].fillna(0).astype(int)

    # Extra signal 3: responsible committee is LIBE
    committees = read_raw("responsible_committee_votes")
    libe_votes = committees.loc[committees["committee_code"] == MIGRATION_COMMITTEE, "vote_id"]
    votes["match_libe"] = votes["vote_id"].isin(libe_votes)

    # Extra signal 4: a migration word in the title
    votes["match_title"] = votes["display_title"].str.contains(
        MIGRATION_TITLE_WORDS, case=False, na=False
    )

    votes["match_oeil"] = votes["n_oeil"] > 0
    votes["match_eurovoc"] = votes["n_eurovoc"] > 0

    # The rule: OEIL, or EuroVoc together with a title word
    mig = votes[votes["match_oeil"] | (votes["match_eurovoc"] & votes["match_title"])].copy()

    # Votes rejected by hand after checking (data/manual/scope_exclusions.csv)
    excluded = pd.read_csv(MANUAL_DIR / "scope_exclusions.csv")["vote_id"]
    mig = mig[~mig["vote_id"].isin(excluded)]

    # How sure are we that this is about migration? More signals = more sure.
    mig["scope_score"] = (
        mig["n_oeil"] + mig["n_eurovoc"] + mig["match_libe"].astype(int) + mig["match_title"].astype(int)
    )

    columns = [
        "vote_id", "timestamp", "term", "year", "display_title", "procedure_reference",
        "procedure_title", "is_main", "is_amendment", "amendment_number", "amendment_subject",
        "result", "count_for", "count_against", "count_abstention", "count_did_not_vote",
        "n_oeil", "n_eurovoc", "match_oeil", "match_eurovoc", "match_libe", "match_title",
        "scope_score",
    ]
    return mig[columns].sort_values("timestamp").reset_index(drop=True)


# --------------------------------------------------------------------------- #
# 2. Keep the MEP votes of those votes
# --------------------------------------------------------------------------- #

def build_mig_member_votes(mig_votes: pd.DataFrame) -> pd.DataFrame:
    """member_votes has 18 million rows: read it in pieces and keep only
    the rows of migration votes, so it never sits fully in memory."""
    wanted = set(mig_votes["vote_id"])
    pieces = []
    for chunk in read_raw("member_votes", chunksize=2_000_000):
        pieces.append(chunk[chunk["vote_id"].isin(wanted)])
    mv = pd.concat(pieces, ignore_index=True)

    # 2.4 A: FOR +1, AGAINST -1, ABSTENTION 0, DID_NOT_VOTE NaN
    mv["value"] = mv["position"].map(VOTE_VALUE)
    mv["term"] = mv["vote_id"].map(mig_votes.set_index("vote_id")["term"])
    mv["national_party_id"] = mv["national_party_id"].astype("Int64")
    return mv


# --------------------------------------------------------------------------- #
# 3. Report
# --------------------------------------------------------------------------- #

def report(mig: pd.DataFrame, mv: pd.DataFrame) -> None:
    print(f"Migration votes:        {len(mig):,}")
    print(f"  main votes:           {mig['is_main'].sum():,}")
    print(f"  amendment votes:      {mig['is_amendment'].sum():,}")
    print(f"  MEP votes (rows):     {len(mv):,}")

    print("\nSelected by:")
    print(f"  OEIL only:            {(mig['match_oeil'] & ~mig['match_eurovoc']).sum():,}")
    print(f"  EuroVoc + title only: {(~mig['match_oeil'] & mig['match_eurovoc']).sum():,}")
    print(f"  both:                 {(mig['match_oeil'] & mig['match_eurovoc']).sum():,}")

    print("\nVotes per term (main votes in brackets):")
    for term, g in mig.groupby("term"):
        print(f"  term {term}: {len(g):,} ({g['is_main'].sum()})")

    print("\nVotes per year (main votes in brackets):")
    for year, g in mig.groupby("year"):
        print(f"  {year}: {len(g):,} ({g['is_main'].sum()})")

    print("\nShare of absent MEPs (DID_NOT_VOTE) per term:")
    absent = mv["position"].eq("DID_NOT_VOTE").groupby(mv["term"]).mean()
    for term, share in absent.items():
        print(f"  term {term}: {share:.1%}")

    # One title often has many votes (one per amendment), so we check titles, not votes.
    # A title's score is the best score of its votes; the lowest come first.
    titles = (
        mig.groupby("display_title")
        .agg(votes=("vote_id", "size"), score=("scope_score", "max"), first_date=("timestamp", "min"))
        .sort_values(["score", "votes"], ascending=[True, False])
    )
    print(f"\nDistinct titles: {len(titles):,}")
    print("30 matched titles least likely to be about migration (lowest scope_score):")
    print("  score  votes  first date  title")
    for title, r in titles.head(30).iterrows():
        print(f"  {r.score:>5}  {r.votes:>5}  {r.first_date:%Y-%m-%d}  {str(title)[:95]}")


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    mig = build_mig_votes()
    mv = build_mig_member_votes(mig)

    mig.to_parquet(PROCESSED_DIR / "mig_votes.parquet", index=False)
    mv.to_parquet(PROCESSED_DIR / "mig_member_votes.parquet", index=False)

    report(mig, mv)
    print(f"\nSaved mig_votes and mig_member_votes to {PROCESSED_DIR}")


if __name__ == "__main__":
    main()
