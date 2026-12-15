"""
Numbers for the mechanics figure (docs/figures/mechanics/).

PROVISIONAL: computed on the OEIL-only migration votes (rule B of PLAN.md 2.4 C,
the core every scope option keeps), before phase 2. When src/positions.py exists,
this script should import its functions instead of repeating 2.4 D and F here.

Run from the repo root after `make data`:
    python docs/figures/mechanics/data.py
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
PROCESSED = ROOT / "data" / "processed"
CHOICES = ["FOR", "AGAINST", "ABSTENTION"]


def plurality(counts: np.ndarray) -> np.ndarray:
    """Index of the most common choice per row, or -1 on a tie or with no votes (2.4 D)."""
    top = counts.max(axis=1, keepdims=True)
    winners = (counts == top) & (top > 0)
    return np.where(winners.sum(axis=1) == 1, counts.argmax(axis=1), -1)


def agreement_index(counts: np.ndarray) -> np.ndarray:
    """Hix-Noury-Roland Agreement Index (2.4 E). NaN below 2 present members."""
    n = counts.sum(axis=1)
    top = counts.max(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        ai = (top - 0.5 * (n - top)) / n
    return np.where(n >= 2, ai, np.nan)


def unit_counts(present: pd.DataFrame, unit: str) -> pd.DataFrame:
    """FOR / AGAINST / ABSTENTION counts for every (vote, unit)."""
    return present.pivot_table(index=["vote_id", unit], columns="position", values="member_id",
                               aggfunc="size", fill_value=0).reindex(columns=CHOICES, fill_value=0)


def main() -> None:
    votes = pd.read_parquet(PROCESSED / "mig_votes.parquet")
    core = votes.loc[votes["match_oeil"], ["vote_id", "term"]]
    mv = pd.read_parquet(PROCESSED / "mig_member_votes.parquet")
    mv = mv[mv["vote_id"].isin(core["vote_id"])]
    present = mv[mv["position"].isin(CHOICES)].copy()
    own = np.stack([(present["position"] == c).to_numpy() for c in CHOICES], axis=1).astype(int)
    mine = own.argmax(axis=1)

    # Group position: everyone present (2.4 D). Party and country: the OTHER members (2.4 F).
    def counts_for(unit: str) -> np.ndarray:
        table = unit_counts(present, unit)
        keys = pd.MultiIndex.from_frame(present[["vote_id", unit]])
        return table.reindex(keys).to_numpy()

    group = counts_for("group_code")
    group_pos = np.where(group.sum(axis=1) >= 2, plurality(group), -1)
    party_rest = counts_for("national_party_id") - own
    country_rest = counts_for("country_code") - own

    has_group = group_pos >= 0
    defects = has_group & (mine != group_pos)
    has_peer = party_rest.sum(axis=1) >= 1
    with_party = has_peer & (plurality(party_rest) == mine)
    with_country = plurality(country_rest) == mine

    kind = np.select(
        [with_party & with_country, with_party, with_country, ~has_peer],
        ["party_and_country", "party_only", "country_only", "no_party_peer"],
        default="alone",
    )
    present["defects"] = defects
    present["kind"] = np.where(defects, kind, "")
    present["has_group"] = has_group

    out = {"scope": "OEIL-only migration votes (provisional)", "release": "2026-12-12", "terms": {}}
    for term, rows in present.groupby("term"):
        judged = rows[rows["has_group"]]
        d = judged[judged["defects"]]
        tv = core[core["term"] == term]
        g_ai = agreement_index(unit_counts(rows, "group_code").to_numpy())
        c_ai = agreement_index(unit_counts(rows, "country_code").to_numpy())
        out["terms"][str(term)] = {
            "votes": int(len(tv)),
            "present_mep_votes": int(len(judged)),
            "follow_group": int((~judged["defects"]).sum()),
            "defections": int(len(d)),
            "kinds": {k: int((d["kind"] == k).sum()) for k in
                      ["party_and_country", "party_only", "country_only", "alone", "no_party_peer"]},
            "group_ai": round(float(np.nanmean(g_ai)), 3),
            "country_ai": round(float(np.nanmean(c_ai)), 3),
        }
    path = Path(__file__).with_name("data.json")
    path.write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
