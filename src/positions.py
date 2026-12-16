"""Collective positions and Agreement Index (docs/PLAN.md 2.4 D and E).

For one unit (political group, country or national party) on one vote, using present members
only (FOR, AGAINST, ABSTENTION; DID_NOT_VOTE is left out):

- position = most common choice; a tie -> no position (NaN)
- units with fewer than 2 present members get no position and no Agreement Index
- AI = (max(Y,N,A) - 0.5 * (Y + N + A - max(Y,N,A))) / (Y + N + A)   (Hix, Noury & Roland 2005)

Output tables (one row per unit x vote): group_positions, country_positions, party_positions.

Run from the repository root:  .venv\\Scripts\\python.exe -m src.positions
"""

from __future__ import annotations

import logging

import numpy as np
import pandas as pd

from src import config as C

log = logging.getLogger("positions")


def agreement_index(y, n, a):
    """Agreement Index from counts of FOR (y), AGAINST (n), ABSTENTION (a). NaN if nobody voted."""
    y, n, a = (np.asarray(x, dtype="float64") for x in (y, n, a))
    total = y + n + a
    top = np.maximum(np.maximum(y, n), a)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(total > 0, (top - 0.5 * (total - top)) / total, np.nan)


def unit_positions(member_votes: pd.DataFrame, unit: str) -> pd.DataFrame:
    """Counts, position and Agreement Index of every unit on every vote."""
    df = member_votes.dropna(subset=[unit]) if member_votes[unit].isna().any() else member_votes
    counts = (df.groupby(["vote_id", unit, "position"], observed=True).size()
                .unstack("position", fill_value=0)
                .reindex(columns=C.POSITIONS, fill_value=0))
    out = pd.DataFrame({
        "n_for": counts["FOR"], "n_against": counts["AGAINST"],
        "n_abst": counts["ABSTENTION"], "n_absent": counts["DID_NOT_VOTE"],
    }).astype("int32")
    out["n_present"] = out["n_for"] + out["n_against"] + out["n_abst"]
    out["n_members"] = out["n_present"] + out["n_absent"]

    y, n, a = out["n_for"].to_numpy(), out["n_against"].to_numpy(), out["n_abst"].to_numpy()
    stacked = np.vstack([y, n, a]).T
    top = stacked.max(axis=1)
    is_tie = (stacked == top[:, None]).sum(axis=1) > 1
    labels = np.array(["FOR", "AGAINST", "ABSTENTION"])[stacked.argmax(axis=1)]
    eligible = out["n_present"].to_numpy() >= C.MIN_PRESENT

    out["eligible"] = eligible
    out["position"] = np.where(eligible & ~is_tie, labels, None)
    out["ai"] = np.where(eligible, agreement_index(y, n, a), np.nan)
    out = out.reset_index()
    validate_positions(out, unit)
    return out


def validate_positions(df: pd.DataFrame, unit: str) -> None:
    assert not df.duplicated(["vote_id", unit]).any(), f"duplicate {unit} x vote"
    ai = df["ai"].dropna()
    assert ai.between(-1e-12, 1 + 1e-12).all(), "AI outside [0, 1]"
    assert df.loc[df["n_present"] < C.MIN_PRESENT, "ai"].isna().all()
    assert df.loc[df["n_present"] < C.MIN_PRESENT, "position"].isna().all()


def build_all(member_votes: pd.DataFrame) -> dict[str, pd.DataFrame]:
    groups = unit_positions(member_votes, "group_code")
    countries = unit_positions(member_votes, "country_code")
    parties = unit_positions(member_votes, "national_party_id")
    # A national party belongs to one country: attach it for convenience (checked to be unique)
    party_country = (member_votes.dropna(subset=["national_party_id"])
                     .groupby("national_party_id", observed=True)["country_code"]
                     .agg(lambda s: s.mode().iloc[0]))
    parties = parties.merge(party_country.rename("country_code"), left_on="national_party_id",
                            right_index=True, how="left", validate="many_to_one")
    return {"group_positions": groups, "country_positions": countries, "party_positions": parties}


def run() -> dict[str, pd.DataFrame]:
    mv = pd.read_parquet(C.PROCESSED / "mig_member_votes.parquet")
    tables = build_all(mv)
    for name, df in tables.items():
        df.to_parquet(C.PROCESSED / f"{name}.parquet", index=False)
        log.info("%s: %d rows, %d with an AI", name, len(df), df["ai"].notna().sum())
    return tables


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    run()
