"""
Step 3 of the pipeline: how each group, country and national party voted
(docs/PLAN.md, section 2.4 D, E, F).

For one unit (group, country or national party) on one vote we count its present
members: FOR, AGAINST, ABSTENTION. Absent members (DID_NOT_VOTE) are counted apart
and never treated as abstention.

    position = the most common choice; a tie, or fewer than 2 present members -> none
    ai       = Agreement Index (Hix, Noury & Roland 2005), 1 = everyone voted the same

Then, for every MEP who left their group's position, we say whom they followed
instead: the rest of their national party, the rest of their country, both, or nobody.

Output (data/processed/):
    group_positions.parquet    group × vote
    country_positions.parquet  country × vote
    party_positions.parquet    national party × vote
    defections.parquet         MEP × vote where the MEP left their group

Run from the repo root (after src.scope):
    python -m src.positions
"""

import pandas as pd

from src.config import GROUP_CODE_FIX, NO_GROUP_LINE, NO_PARTY_LABELS, PROCESSED_DIR, RAW_DIR

CHOICES = ["FOR", "AGAINST", "ABSTENTION"]
COUNT_COLUMNS = ["n_for", "n_against", "n_abst"]


# --------------------------------------------------------------------------- #
# 0. Load the MEP votes and clean two things (src/config.py explains why)
# --------------------------------------------------------------------------- #

def load_member_votes() -> pd.DataFrame:
    mv = pd.read_parquet(PROCESSED_DIR / "mig_member_votes.parquet")
    mv["group_code"] = mv["group_code"].replace(GROUP_CODE_FIX)

    parties = pd.read_csv(RAW_DIR / "national_parties.csv.gz")
    not_a_party = parties.loc[parties["label"].isin(NO_PARTY_LABELS), "id"]
    mv.loc[mv["national_party_id"].isin(not_a_party), "national_party_id"] = pd.NA
    return mv


# --------------------------------------------------------------------------- #
# 1. Small helpers on the three counts
# --------------------------------------------------------------------------- #

def plurality(table: pd.DataFrame) -> pd.Series:
    """Most common choice of each row (FOR / AGAINST / ABSTENTION).
    A tie, or no present member, gives NaN (2.4 D)."""
    counts = table[COUNT_COLUMNS]
    top = counts.max(axis=1)
    n_at_top = counts.eq(top, axis=0).sum(axis=1)
    winner = counts.idxmax(axis=1).map(dict(zip(COUNT_COLUMNS, CHOICES)))
    return winner.where((n_at_top == 1) & (top > 0))


def agreement_index(table: pd.DataFrame) -> pd.Series:
    """AI = (max - (n - max) / 2) / n, with n the present members (2.4 E)."""
    counts = table[COUNT_COLUMNS]
    n = counts.sum(axis=1)
    top = counts.max(axis=1)
    return ((top - 0.5 * (n - top)) / n).where(n >= 2)


# --------------------------------------------------------------------------- #
# 2. Positions of every unit on every vote
# --------------------------------------------------------------------------- #

def unit_positions(mv: pd.DataFrame, unit: str) -> pd.DataFrame:
    """One row per (vote, unit): counts, position and Agreement Index."""
    counts = pd.crosstab([mv["vote_id"], mv[unit]], mv["position"])
    counts = counts.reindex(columns=CHOICES + ["DID_NOT_VOTE"], fill_value=0)
    counts.columns = COUNT_COLUMNS + ["n_absent"]
    table = counts.reset_index()

    table["n_present"] = table[COUNT_COLUMNS].sum(axis=1)
    table["position"] = plurality(table).where(table["n_present"] >= 2)
    table["ai"] = agreement_index(table)

    term = mv.drop_duplicates("vote_id").set_index("vote_id")["term"]
    table.insert(1, "term", table["vote_id"].map(term))
    return table


# --------------------------------------------------------------------------- #
# 3. Defections (2.4 F)
# --------------------------------------------------------------------------- #

def rest_of_unit(present: pd.DataFrame, unit: str) -> pd.DataFrame:
    """For each present MEP: what the OTHER present members of their unit voted.
    The MEP is taken out first, so a party is never 'followed' only because the
    MEP voted that way. Returns two columns:
        n_others  how many other members of the unit were present
        position  their most common choice (NaN if nobody else, or a tie)"""
    counts = pd.crosstab([present["vote_id"], present[unit]], present["position"])
    counts = counts.reindex(columns=CHOICES, fill_value=0)
    counts.columns = COUNT_COLUMNS

    # Look up the unit's counts on each MEP's row, then remove the MEP's own vote
    keys = pd.MultiIndex.from_frame(present[["vote_id", unit]])
    rest = counts.reindex(keys).reset_index(drop=True)  # units with NaN id get NaN counts
    rest.index = present.index
    for choice, column in zip(CHOICES, COUNT_COLUMNS):
        rest[column] -= (present["position"] == choice).astype(int)

    rest = rest.fillna(0)
    return pd.DataFrame({"n_others": rest.sum(axis=1), "position": plurality(rest)})


def build_defections(mv: pd.DataFrame, groups: pd.DataFrame) -> pd.DataFrame:
    present = mv[mv["position"].isin(CHOICES)].copy()

    # The group's position on this vote (NI has no group line: left out)
    group_position = groups.set_index(["vote_id", "group_code"])["position"]
    keys = pd.MultiIndex.from_frame(present[["vote_id", "group_code"]])
    present["group_position"] = group_position.reindex(keys).to_numpy()
    judged = present[present["group_position"].notna() & ~present["group_code"].isin(NO_GROUP_LINE)]

    # An MEP defects when their choice differs from their group's position
    d = judged[judged["position"] != judged["group_position"]].copy()

    party = rest_of_unit(present, "national_party_id").reindex(d.index)
    country = rest_of_unit(present, "country_code").reindex(d.index)
    d["party_position"] = party["position"]
    d["country_position"] = country["position"]
    with_party = d["position"] == d["party_position"]
    with_country = d["position"] == d["country_position"]
    no_party_peer = party["n_others"] == 0   # independent, or alone from their party that day

    d["defection_type"] = "alone"
    d.loc[no_party_peer, "defection_type"] = "no_party_peer"
    d.loc[with_country & ~with_party, "defection_type"] = "country_only"
    d.loc[with_party & ~with_country, "defection_type"] = "party_only"
    d.loc[with_party & with_country, "defection_type"] = "party_and_country"

    columns = ["vote_id", "term", "member_id", "group_code", "country_code", "national_party_id",
               "national_party_short_label", "position", "group_position", "party_position",
               "country_position", "defection_type"]
    return d[columns].reset_index(drop=True)


# --------------------------------------------------------------------------- #
# 4. Run and report
# --------------------------------------------------------------------------- #

def main() -> None:
    mv = load_member_votes()
    groups = unit_positions(mv, "group_code")
    countries = unit_positions(mv, "country_code")
    parties = unit_positions(mv.dropna(subset=["national_party_id"]), "national_party_id")
    defections = build_defections(mv, groups)

    groups.to_parquet(PROCESSED_DIR / "group_positions.parquet", index=False)
    countries.to_parquet(PROCESSED_DIR / "country_positions.parquet", index=False)
    parties.to_parquet(PROCESSED_DIR / "party_positions.parquet", index=False)
    defections.to_parquet(PROCESSED_DIR / "defections.parquet", index=False)

    print(f"group_positions:   {len(groups):,} rows")
    print(f"country_positions: {len(countries):,} rows")
    print(f"party_positions:   {len(parties):,} rows")
    print(f"defections:        {len(defections):,} rows")
    print("\nDefection types per term:")
    print(pd.crosstab(defections["defection_type"], defections["term"]))


if __name__ == "__main__":
    main()
