"""
Step 5 of the pipeline: export the data of the web app (docs/index.html).

The web app is a static page (GitHub Pages cannot run Python), so everything it
shows is computed here, from the same tables as the notebooks, and written to one
small file: docs/site/data.js. The page only draws these numbers (and counts or
adds them up); every measure is computed here.

Run from the repo root, after `make data` and `make analysis`
(the Q2 map and the Q4 scores are written by the notebooks):
    python -m src.export_site
"""

import json

import pandas as pd

import src.q3_temporal as Q
from src.config import NO_GROUP_LINE, PROCESSED_DIR, RAW_DIR, ROOT, TERM10_START
from src.positions import CHOICES, load_member_votes

SITE_DIR = ROOT / "docs" / "site"
UKRAINE = pd.Timestamp("2022-02-24")
PERIODS = ["before", "after", "term10"]       # before the invasion (term 9), after it (term 9), term 10
SHORT = {"FOR": "F", "AGAINST": "A", "ABSTENTION": "0", "DID_NOT_VOTE": "-"}
# Names we gave to the coalitions found by k-means: the same as in notebook 30, section 3.2
COALITION_NAMES = {"9": ["Left, centre and EPP", "Right"],
                   "10": ["Left and centre", "EPP and allies", "Right"]}


def read_raw(name: str, **kwargs) -> pd.DataFrame:
    return pd.read_csv(RAW_DIR / f"{name}.csv.gz", **kwargs)


def period_of(timestamps: pd.Series) -> pd.Series:
    """before / after the invasion inside term 9, or term10."""
    bins = [pd.Timestamp("2019-01-01"), UKRAINE, TERM10_START, pd.Timestamp("2035-01-01")]
    return pd.cut(timestamps, bins, labels=PERIODS, right=False).astype(str)


# --------------------------------------------------------------------------- #
# 1. The hemicycle: one seat per MEP on the day of one real vote
# --------------------------------------------------------------------------- #

def seats_of(vote_id: int, mv: pd.DataFrame, names: pd.Series, parties: pd.Series,
             group_position: pd.Series) -> list:
    """Every MEP listed on that vote: name, country, national party, group, what they
    voted, and whether that differs from their group's position (NI: never judged)."""
    rows = mv[mv["vote_id"] == vote_id]
    seats = []
    for r in rows.itertuples():
        line = group_position.get((vote_id, r.group_code))
        judged = r.position in CHOICES and r.group_code not in NO_GROUP_LINE and pd.notna(line)
        seats.append({
            "n": names.get(r.member_id, "?"), "c": r.country_code, "g": r.group_code,
            "q": parties.get(r.national_party_id, "Independent") if pd.notna(r.national_party_id) else "Independent",
            "p": SHORT[r.position], "b": int(judged and r.position != line),   # b = broke from the group
        })
    return seats


def vote_card(vote_id: int, votes: pd.DataFrame) -> dict:
    v = votes.set_index("vote_id").loc[vote_id]
    return {"id": int(vote_id), "title": v["display_title"], "date": str(v["timestamp"].date()),
            "for": int(v["count_for"]), "against": int(v["count_against"]),
            "abstain": int(v["count_abstention"]), "absent": int(v["count_did_not_vote"])}


# --------------------------------------------------------------------------- #
# 2. Build everything
# --------------------------------------------------------------------------- #

def main() -> None:
    votes = pd.read_parquet(PROCESSED_DIR / "mig_votes.parquet")
    mv = load_member_votes()
    groups = pd.read_parquet(PROCESSED_DIR / "group_positions.parquet")
    countries = pd.read_parquet(PROCESSED_DIR / "country_positions.parquet")
    defections = pd.read_parquet(PROCESSED_DIR / "defections.parquet")
    when = votes.set_index("vote_id")["timestamp"]

    members = read_raw("members")
    names = (members["first_name"] + " " + members["last_name"]).set_axis(members["id"])
    group_labels = read_raw("groups").set_index("code")["short_label"].to_dict()
    country_table = read_raw("countries")
    country_labels = country_table.set_index("code")["label"].to_dict()
    parties = read_raw("national_parties").set_index("id")["label"]          # full name of each national party
    # Size of the whole dataset, before we keep the migration votes (a few seconds: 18 million rows)
    all_votes = len(read_raw("votes", usecols=["id"]))
    all_mep_votes = sum(len(chunk) for chunk in read_raw("member_votes", usecols=["vote_id"], chunksize=2_000_000))
    group_position = groups.set_index(["vote_id", "group_code"])["position"]

    data = {"release": (RAW_DIR / "DOWNLOADED.txt").read_text().split()[1],
            "groups": group_labels, "countries": country_labels,
            "iso2": country_table.set_index("iso_alpha_2")["code"].to_dict(),      # the map uses 2-letter codes
            "totals": {"votes": all_votes, "mep_votes": all_mep_votes,
                       "first": str(votes["timestamp"].min().date()), "last": str(votes["timestamp"].max().date())},
            "counts": {"votes": len(votes), "main": int(votes["is_main"].sum()),
                       "amendments": int(votes["is_amendment"].sum()),
                       "mep_votes": len(mv), "term9": int((votes["term"] == 9).sum()),
                       "term10": int((votes["term"] == 10).sum())}}

    # ---- Intro: two real seatings ------------------------------------------ #
    # "now": the newest final vote in the data. "pact": the Asylum Pact final vote
    # on asylum and migration management (10 April 2024), used for the Poland story.
    newest = votes[votes["is_main"]].sort_values("timestamp")["vote_id"].iloc[-1]
    pact = votes[(votes["timestamp"].dt.date == pd.Timestamp("2024-04-10").date()) & votes["is_main"]
                 & (votes["display_title"] == "Asylum and migration management")]["vote_id"].iloc[0]
    data["hemicycle"] = {
        "now": {"vote": vote_card(newest, votes), "seats": seats_of(newest, mv, names, parties, group_position)},
        "pact": {"vote": vote_card(pact, votes), "seats": seats_of(pact, mv, names, parties, group_position)},
    }

    # ---- Q1: how united is each group and each country, per term ------------ #
    real_groups = groups[~groups["group_code"].isin(NO_GROUP_LINE)]
    data["unity"] = {
        "groups": [{"code": g, "term": int(t), "ai": round(ai, 3), "votes": int(n)} for (g, t), (ai, n) in
                   real_groups.dropna(subset=["ai"]).groupby(["group_code", "term"])["ai"].agg(["mean", "size"]).iterrows()],
        "countries": [{"code": c, "term": int(t), "ai": round(ai, 3), "votes": int(n)} for (c, t), (ai, n) in
                      countries.dropna(subset=["ai"]).groupby(["country_code", "term"])["ai"].agg(["mean", "size"]).iterrows()],
        "mean": {str(t): {"groups": round(real_groups[real_groups["term"] == t]["ai"].mean(), 3),
                          "countries": round(countries[countries["term"] == t]["ai"].mean(), 3)} for t in (9, 10)},
    }

    # ---- Q1/Q3: breaks from the group, per country and per group, per period - #
    present = mv[mv["position"].isin(CHOICES) & ~mv["group_code"].isin(NO_GROUP_LINE)]
    has_line = group_position.reindex(pd.MultiIndex.from_frame(present[["vote_id", "group_code"]])).notna().to_numpy()
    judged = present[has_line].assign(period=lambda d: period_of(d["vote_id"].map(when)))
    defections = defections.assign(period=period_of(defections["vote_id"].map(when)))

    def breaks_by(unit: str) -> list:
        n_judged = judged.groupby([unit, "period"]).size()
        types = defections.groupby([unit, "period", "defection_type"]).size().unstack(fill_value=0)
        rows = []
        for (code, period), n in n_judged.items():
            t = types.loc[(code, period)].to_dict() if (code, period) in types.index else {}
            rows.append({"code": code, "period": period, "judged": int(n),
                         "breaks": int(sum(t.values())), "types": {k: int(x) for k, x in t.items()}})
        return rows

    data["breaks"] = {"countries": breaks_by("country_code"), "groups": breaks_by("group_code")}

    # ---- Q2: the map of MEPs (written by notebook 30) ----------------------- #
    data["map"] = {}
    data["coalitions"] = COALITION_NAMES
    for term in (9, 10):
        m = pd.read_parquet(PROCESSED_DIR / f"q2_map_t{term}.parquet").reset_index()
        data["map"][str(term)] = [{"n": r.name, "g": r.group_code, "c": r.country_code,
                                   "x": round(r.pc1, 2), "y": round(r.pc2, 2), "k": int(r.camp)}
                                  for r in m.itertuples(index=False)]
        assert m["camp"].nunique() == len(COALITION_NAMES[str(term)]), "coalition names no longer match notebook 30"

    # ---- Q3: unity over time, per half-year (same helper as notebook 40) ---- #
    vt = Q.build_vote_table(votes, groups, countries)
    vt["half"] = vt["timestamp"].dt.year.astype(str) + "H" + ((vt["timestamp"].dt.month > 6) + 1).astype(str)
    series = {m: Q.period_ci(vt, m, period="half") for m in ("group_ai", "country_ai")}
    data["timeline"] = [{"half": h, "votes": int(series["group_ai"].loc[h, "n_votes"]),
                         **{f"{m}{suffix}": round(series[m].loc[h, col], 3) for m in series
                            for suffix, col in (("", "mean"), ("_lo", "ci_low"), ("_hi", "ci_high"))}}
                        for h in series["group_ai"].index]

    # The same two measures before and after the invasion: one year on each side, then the whole term
    data["invasion"] = {}
    for label, months in (("year", 12), ("term", None)):
        w = Q.compare_windows(vt, str(UKRAINE.date()), months, months, metrics=("group_ai", "country_ai")).set_index("metric")
        data["invasion"][label] = {
            "votes": [int(w["n_before"].iloc[0]), int(w["n_after"].iloc[0])],
            "groups": [round(w.loc["group_ai", c], 3) for c in ("mean_before", "mean_after")],
            "countries": [round(w.loc["country_ai", c], 3) for c in ("mean_before", "mean_after")]}

    # ---- Q4: who wrote the amendment, does it pass, who backs it ------------ #
    am = pd.read_parquet(PROCESSED_DIR / "amendments.parquet")
    support = pd.read_parquet(PROCESSED_DIR / "amendment_group_support.parquet")
    author_cols = [c for c in am.columns if c.startswith("by_") and c[3:].isupper()]
    one_group = am[(am["n_author_groups"] == 1) & (am["by_committee"] == 0)].copy()
    one_group["author"] = one_group[author_cols].idxmax(axis=1).str[3:]
    committee = am[(am["by_committee"] == 1) & (am["n_author_groups"] == 0)].assign(author="COMMITTEE")
    authored = pd.concat([one_group, committee])
    backing = support.merge(authored[["vote_id", "author"]], on="vote_id")
    data["amendments"] = {
        "total": len(am), "adopted_share": round(am["adopted"].mean(), 3),
        "pass": [{"author": a, "term": int(t), "n": int(n), "adopted": int(k)} for (a, t), (n, k) in
                 authored.groupby(["author", "term"])["adopted"].agg(["size", "sum"]).iterrows()],
        "backing": [{"author": a, "term": int(t), "group": g, "n": int(n), "for": int(k)} for (a, t, g), (n, k) in
                    backing.groupby(["author", "term", "group_code"])["supports"].agg(["size", "sum"]).iterrows()],
        "scores": pd.read_parquet(PROCESSED_DIR / "q4_scores.parquet").round(6).to_dict("records"),   # the page rounds to 2 decimals
    }

    # ---- Every migration vote, with how each group and country voted -------- #
    def counts(unit: str) -> dict:
        table = (mv.groupby(["vote_id", unit, "position"]).size().unstack(fill_value=0)
                   .reindex(columns=["FOR", "AGAINST", "ABSTENTION", "DID_NOT_VOTE"], fill_value=0))
        return {vid: {code: [int(x) for x in row] for (_, code), row in part.iterrows()}
                for vid, part in table.groupby(level=0)}

    by_group, by_country = counts("group_code"), counts("country_code")
    vt = vt.set_index("vote_id")
    data["votes"] = [{
        "id": int(v.vote_id), "date": str(v.timestamp.date()), "title": v.display_title,
        "kind": "final" if v.is_main else ("amendment" if v.is_amendment else "part"),
        "result": v.result if isinstance(v.result, str) else None,
        "number": v.amendment_number if isinstance(v.amendment_number, str) else None,      # e.g. "12" or "Am 12"
        "subject": v.amendment_subject if isinstance(v.amendment_subject, str) else None,   # the part of the text it changes
        "counts": [int(v.count_for), int(v.count_against), int(v.count_abstention), int(v.count_did_not_vote)],
        "group_ai": round(vt.loc[v.vote_id, "group_ai"], 2), "country_ai": round(vt.loc[v.vote_id, "country_ai"], 2),
        "groups": by_group[v.vote_id], "countries": by_country[v.vote_id],
    } for v in votes.sort_values("timestamp", ascending=False).itertuples()]

    SITE_DIR.mkdir(parents=True, exist_ok=True)
    text = "// Written by src/export_site.py. Do not edit by hand.\n" \
           "// Data source: HowTheyVote.eu (Open Database License, https://opendatacommons.org/licenses/odbl/1-0/).\n" \
           "// This file is a database built from it, shared under the same license.\nwindow.DATA = " + \
           json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n"
    (SITE_DIR / "data.js").write_text(text, encoding="utf-8")
    print(f"wrote docs/site/data.js ({len(text) / 1e6:.2f} MB): {len(data['votes'])} votes, "
          f"{len(data['hemicycle']['now']['seats'])} seats now, {len(data['hemicycle']['pact']['seats'])} on the Pact vote")


if __name__ == "__main__":
    main()
