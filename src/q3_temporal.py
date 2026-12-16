"""Q3 helpers: cohesion over time, anomaly flags and before/after event comparisons.

Written by Hanane for Q3; adapted on 16 Dec to the shared tables of src/positions.py
(group_positions, country_positions: ai is NaN for a unit with fewer than 2 present members)
and trimmed to what the Ukraine story uses.

Aggregation rule (PLAN 2.4 E, "one vote = one observation"):
  1. for each vote, average the Agreement Index over the eligible units (groups or countries);
  2. then average those per-vote values over the votes of a period.
So a vote with many eligible units does not weigh more than another vote.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.config import NO_GROUP_LINE, TERM10_START

SEED = 0   # fixed, so every rerun gives the same bootstrap intervals


# --------------------------------------------------------------------------- #
# Per-vote cohesion table
# --------------------------------------------------------------------------- #
def per_vote_mean(positions: pd.DataFrame, unit: str, prefix: str,
                  drop_units: tuple = (), weighted: bool = False) -> pd.DataFrame:
    """Mean AI over the eligible units of each vote (equal weight per unit, or by present MEPs)."""
    p = positions[positions["ai"].notna() & ~positions[unit].isin(drop_units)]
    if weighted:
        w = p["n_present"]
        agg = (p.assign(_w=w, _wai=p["ai"] * w).groupby("vote_id")[["_w", "_wai"]].sum())
        out = pd.DataFrame({f"{prefix}_ai": agg["_wai"] / agg["_w"]})
    else:
        out = p.groupby("vote_id")["ai"].mean().rename(f"{prefix}_ai").to_frame()
    out[f"n_{prefix}"] = p.groupby("vote_id").size()
    return out


def build_vote_table(mig_votes: pd.DataFrame, groups: pd.DataFrame, countries: pd.DataFrame,
                     include_ni: bool = False, weighted: bool = False) -> pd.DataFrame:
    """One row per migration vote with group and country cohesion and the gap.

    gap = mean group AI - mean country AI (positive: groups more cohesive than countries).
    The non-attached members (NI) are not a political group: left out unless include_ni.
    """
    drop = () if include_ni else tuple(NO_GROUP_LINE)
    g = per_vote_mean(groups, "group_code", "group", drop, weighted)
    c = per_vote_mean(countries, "country_code", "country", (), weighted)
    vt = (mig_votes.merge(g, left_on="vote_id", right_index=True, how="left", validate="one_to_one")
                   .merge(c, left_on="vote_id", right_index=True, how="left", validate="one_to_one"))
    vt["gap"] = vt["group_ai"] - vt["country_ai"]
    for col in ("group_ai", "country_ai"):
        assert vt[col].dropna().between(0, 1).all(), f"{col} outside [0, 1]"
    return vt


# --------------------------------------------------------------------------- #
# Bootstrap and effect sizes
# --------------------------------------------------------------------------- #
def bootstrap_diff(before: pd.DataFrame, after: pd.DataFrame, col: str, n_boot: int = 5000,
                   seed: int = SEED, cluster: str | None = None) -> np.ndarray:
    """Bootstrap distribution of mean(after) - mean(before).

    cluster=None: resample votes. cluster='procedure_reference': resample whole procedures
    (all amendments of one text move together), a robustness check for their dependence.
    Each side is resampled separately (the two periods are independent samples).
    """
    rng = np.random.default_rng(seed)

    def draws(df):
        x = df[col].to_numpy(dtype=float)
        if cluster is None:
            idx = rng.integers(0, len(x), size=(n_boot, len(x)))
            return x[idx].mean(axis=1)
        keys = df[cluster].fillna("NA:" + df["vote_id"].astype(str)).to_numpy()
        uniq, inv = np.unique(keys, return_inverse=True)
        sums = np.bincount(inv, weights=x)
        cnts = np.bincount(inv)
        pick = rng.integers(0, len(uniq), size=(n_boot, len(uniq)))
        return sums[pick].sum(axis=1) / cnts[pick].sum(axis=1)

    return draws(after) - draws(before)


def hedges_g(a: np.ndarray, b: np.ndarray) -> float:
    """Standardised mean difference (b - a), small-sample corrected."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    na, nb = len(a), len(b)
    if na < 2 or nb < 2:
        return np.nan
    sp = np.sqrt(((na - 1) * a.var(ddof=1) + (nb - 1) * b.var(ddof=1)) / (na + nb - 2))
    if sp == 0:
        return np.nan
    j = 1 - 3 / (4 * (na + nb) - 9)
    return j * (b.mean() - a.mean()) / sp


def compare_windows(vt: pd.DataFrame, event_date: str, months_before: int | None,
                    months_after: int | None, metrics=("group_ai", "country_ai", "gap"),
                    n_boot: int = 5000, seed: int = SEED, same_term: bool = True,
                    min_n: int = 10) -> pd.DataFrame:
    """Before/after comparison around one date. None = up to the edge of the term (or data)."""
    d = pd.Timestamp(event_date)
    df = vt
    if same_term:
        term = 9 if d < TERM10_START else 10
        df = vt[vt["term"] == term]
    lo = df["timestamp"].min() if months_before is None else d - pd.DateOffset(months=months_before)
    hi = df["timestamp"].max() + pd.Timedelta(seconds=1) if months_after is None \
        else d + pd.DateOffset(months=months_after)
    before = df[(df["timestamp"] >= lo) & (df["timestamp"] < d)]
    after = df[(df["timestamp"] >= d) & (df["timestamp"] < hi)]
    rows = []
    for m in metrics:
        b, a = before.dropna(subset=[m]), after.dropna(subset=[m])
        row = dict(metric=m, window_start=lo.date(), event_date=d.date(), window_end=hi.date(),
                   n_before=len(b), n_after=len(a),
                   procs_before=b["procedure_reference"].nunique(),
                   procs_after=a["procedure_reference"].nunique())
        if len(b) < min_n or len(a) < min_n:
            row["note"] = f"fewer than {min_n} votes on one side: not estimated"
            rows.append(row)
            continue
        boot = bootstrap_diff(b, a, m, n_boot, seed)
        boot_cl = bootstrap_diff(b, a, m, n_boot, seed, cluster="procedure_reference")
        row.update(
            mean_before=b[m].mean(), mean_after=a[m].mean(),
            median_before=b[m].median(), median_after=a[m].median(),
            sd_before=b[m].std(), sd_after=a[m].std(),
            diff=a[m].mean() - b[m].mean(),
            ci_low=np.percentile(boot, 2.5), ci_high=np.percentile(boot, 97.5),
            ci_low_cluster=np.percentile(boot_cl, 2.5), ci_high_cluster=np.percentile(boot_cl, 97.5),
            hedges_g=hedges_g(b[m], a[m]), note="")
        rows.append(row)
    cols = ["metric", "window_start", "event_date", "window_end", "n_before", "n_after",
            "procs_before", "procs_after", "mean_before", "mean_after", "median_before",
            "median_after", "sd_before", "sd_after", "diff", "ci_low", "ci_high",
            "ci_low_cluster", "ci_high_cluster", "hedges_g", "note"]
    return pd.DataFrame(rows).reindex(columns=cols)


def period_ci(vt: pd.DataFrame, metric: str, period: str = "year_quarter", n_boot: int = 2000,
              seed: int = SEED) -> pd.DataFrame:
    """Mean of the per-vote metric in each period with a 95% bootstrap CI over votes."""
    rng = np.random.default_rng(seed)
    rows = []
    for per, df in vt.dropna(subset=[metric]).groupby(period):
        x = df[metric].to_numpy()
        boot = x[rng.integers(0, len(x), size=(n_boot, len(x)))].mean(axis=1)
        rows.append(dict(period=per, n_votes=len(x), mean=x.mean(),
                         ci_low=np.percentile(boot, 2.5), ci_high=np.percentile(boot, 97.5)))
    return pd.DataFrame(rows).set_index("period")


def procedure_level(vt: pd.DataFrame, metrics=("group_ai", "country_ai", "gap")) -> pd.DataFrame:
    """Collapse votes to one row per procedure (each legislative text weighs the same)."""
    key = vt["procedure_reference"].fillna("NA:" + vt["vote_id"].astype(str))
    agg = {m: "mean" for m in metrics}
    agg.update(timestamp="min", term="first", vote_id="first")
    out = vt.assign(procedure_reference=key).groupby("procedure_reference").agg(agg).reset_index()
    return out
