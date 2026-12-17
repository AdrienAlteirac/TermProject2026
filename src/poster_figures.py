"""
The 8 charts of the A0 poster, drawn at the exact size they are printed.

The notebooks draw charts for a screen (small text). On an A0 poster each chart is
printed about 37 cm (14.6 in) wide, so here every chart is drawn at that physical size
with text of 22-30 pt: readable from 1-2 metres. Titles are left out: the poster's
section headings carry them.

Same data and same code as the notebooks (src/positions.py, src/q3_temporal.py, the
Q2 map saved by 30_blocs_pca, the Q4 features of 50_forecast): only the drawing changes.

Run from the repo root after `make data` and `make analysis`:
    python -m src.poster_figures        ->  docs/poster/a0/*.png (300 dpi)
"""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patheffects import withStroke
from sklearn.tree import DecisionTreeClassifier, plot_tree

import src.q3_temporal as Q
from src.config import NO_GROUP_LINE, POSTER_DIR, PROCESSED_DIR, RAW_DIR, TERM10_START
from src.positions import load_member_votes

OUT = POSTER_DIR / "a0"
W = 14.6                       # printed width of every chart, in inches (one poster column)
DPI = 300
BLUE, ORANGE, RED, GREY, INK = "#257de0", "#f47230", "#c8323c", "#b9b9b9", "#1d1b2a"
AQUA, VIOLET, LGREY = "#00b894", "#6a4ce2", "#a8a8a8"
CHOICES = ["FOR", "AGAINST", "ABSTENTION"]
UKRAINE = pd.Timestamp("2022-02-24")
ELECTION = pd.Timestamp("2024-06-09")
TERMS = {9: "2019–2024", 10: "2024–now"}

plt.rcParams.update({
    "font.size": 24, "axes.labelsize": 26, "xtick.labelsize": 24, "ytick.labelsize": 24,
    "legend.fontsize": 24, "axes.spines.top": False, "axes.spines.right": False,
    "axes.linewidth": 2, "xtick.major.width": 2, "ytick.major.width": 2,
    "xtick.major.size": 7, "ytick.major.size": 7, "axes.grid": True, "grid.color": "#e4e4e4",
    "grid.linewidth": 1.5, "axes.axisbelow": True, "font.family": "DejaVu Sans",
})
HALO = [withStroke(linewidth=6, foreground="white")]


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / name, dpi=DPI)
    plt.close(fig)
    print("saved docs/poster/a0/" + name)


# --------------------------------------------------------------------------- #
# Q1: groups vs countries, and whom MEPs follow when they break
# --------------------------------------------------------------------------- #

def q1(groups, countries, defections):
    real = groups[~groups["group_code"].isin(NO_GROUP_LINE)]
    unity = pd.DataFrame({"groups": real.groupby("term")["ai"].mean(),
                          "countries": countries.groupby("term")["ai"].mean()})
    types = ["party_and_country", "party_only", "country_only", "alone", "no_party_peer"]
    labels = {"party_and_country": "party + country", "party_only": "party only",
              "country_only": "country only", "alone": "alone", "no_party_peer": "no party colleague"}
    colours = {"party_and_country": AQUA, "party_only": BLUE, "country_only": ORANGE,
               "alone": VIOLET, "no_party_peer": LGREY}
    share = 100 * pd.crosstab(defections["defection_type"], defections["term"], normalize="columns").reindex(types)

    fig, (a, b) = plt.subplots(1, 2, figsize=(W, 5.6), gridspec_kw={"width_ratios": [1, 1.55]})
    x = np.arange(2)
    for off, col, colour, lab in ((-0.2, "groups", BLUE, "political groups"), (0.2, "countries", ORANGE, "countries")):
        a.bar(x + off, unity[col], 0.38, color=colour, label=lab)
        for i, v in enumerate(unity[col]):
            a.text(i + off, v + 0.02, f"{v:.2f}", ha="center", fontsize=28, fontweight="bold")
    a.set_xticks(x, list(TERMS.values()))
    a.set_ylim(0, 1.12)
    a.set_yticks([0, 0.5, 1])
    a.set_ylabel("Agreement Index")
    a.grid(axis="x", visible=False)
    a.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=1)

    for row, term in enumerate(TERMS):
        left = 0
        for t in types:
            v = share.loc[t, term]
            b.barh(row, v, left=left, color=colours[t], edgecolor="white", linewidth=3, height=0.62)
            if v >= 15:
                b.text(left + v / 2, row, f"{v:.0f}%", ha="center", va="center", color="white",
                       fontsize=26, fontweight="bold")
            left += v
    b.set_yticks([0, 1], list(TERMS.values()))
    b.invert_yaxis()
    b.set_xlim(0, 100)
    b.set_xticks([0, 50, 100], ["0", "50", "100%"])
    b.set_xlabel("when MEPs break from their group, they follow…", fontsize=23)
    b.grid(visible=False)
    handles = [plt.Rectangle((0, 0), 1, 1, color=colours[t]) for t in types]
    b.legend(handles, [labels[t] for t in types], frameon=False, ncol=3, fontsize=21,
             loc="upper center", bbox_to_anchor=(0.36, -0.3), columnspacing=0.6, handlelength=1.0)
    fig.subplots_adjust(left=0.08, right=0.95, top=0.95, bottom=0.38, wspace=0.42)
    save(fig, "p1_groups_vs_countries.png")


# --------------------------------------------------------------------------- #
# Q2: the map of MEPs and how well group / country predict the coalition
# --------------------------------------------------------------------------- #

GROUP_STYLE = {  # same names and colours as 30_blocs_pca
    "GUE_NGL": ("The Left", "#8c1c2b"), "GREEN_EFA": ("Greens", "#2e9e3f"), "SD": ("S&D", "#ec4647"),
    "RENEW": ("Renew", "#f2a600"), "EPP": ("EPP", "#3b9bf0"), "ECR": ("ECR", "#1f5fa8"),
    "ID": ("ID", "#22264f"), "PFE": ("PfE", "#22264f"), "ESN": ("ESN", "#8a5a2b"), "NI": ("no group", "#a3a29a"),
}
# where to write each group's name next to its dots: (dx, dy) in points
LABEL_AT = {9: {"EPP": (40, 10), "RENEW": (50, 5), "SD": (50, -5), "GREEN_EFA": (55, 0), "GUE_NGL": (60, -15),
                "ECR": (-30, 45), "ID": (20, -55)},
            10: {"EPP": (-150, 10), "RENEW": (50, 20), "SD": (50, 0), "GREEN_EFA": (55, 5), "GUE_NGL": (65, -25),
                 "ECR": (-140, 60), "PFE": (-150, -10), "ESN": (-150, -60)}}
LEADER = {10: {"ECR", "PFE", "ESN"}}   # labels far from their dots get a thin line


def q2(maps):
    fig, axes = plt.subplots(1, 2, figsize=(W, 6.4))
    for ax, term in zip(axes, (9, 10)):
        m = maps[term]
        for code, (name, colour) in GROUP_STYLE.items():
            g = m[m["group_code"] == code]
            if g.empty:
                continue
            ax.scatter(g["pc1"], g["pc2"], s=70, color=colour, alpha=0.8, edgecolor="white", linewidth=0.6,
                       zorder=1 if code == "NI" else 2)
            if code in LABEL_AT[term]:
                dx, dy = LABEL_AT[term][code]
                line = dict(arrowstyle="-", color=colour, lw=2.5) if code in LEADER.get(term, ()) else None
                ax.annotate(name, (g["pc1"].median(), g["pc2"].median()), xytext=(dx, dy),
                            textcoords="offset points", fontsize=26, fontweight="bold", color=colour,
                            ha="left" if dx >= 0 else "right", va="center", path_effects=HALO, zorder=4,
                            arrowprops=line)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.margins(x=0.06, y=0.06)
        for s in ax.spines.values():
            s.set_visible(False)
        ax.grid(visible=False)
        ax.set_title(f"{TERMS[term]}: {len(m)} MEPs", fontsize=26, loc="left")
    fig.text(0.01, 0.02, "One dot = one MEP, placed only from their votes. Grey = no group.", fontsize=21, color="#555555")
    fig.subplots_adjust(left=0.01, right=0.99, top=0.9, bottom=0.1, wspace=0.08)
    save(fig, "p2_map_of_meps.png")

    # How often we guess an MEP's coalition right, NI left out (same rule as 30_blocs_pca 4.1)
    def guess(m, column=None):
        if column is None:
            return m["camp"].value_counts(normalize=True).iloc[0]
        return m.groupby(column)["camp"].agg(lambda s: s.value_counts().iloc[0]).sum() / len(m)

    rows = {}
    for term in (9, 10):
        real = maps[term][maps[term]["group_code"] != "NI"]
        rows[term] = [100 * guess(real), 100 * guess(real, "country_code"), 100 * guess(real, "group_code")]
    fig, ax = plt.subplots(figsize=(W, 4.4))
    names = ["knowing nothing", "knowing the country", "knowing the group"]
    colours = [GREY, ORANGE, BLUE]
    for t_i, term in enumerate((9, 10)):
        for j in range(3):
            y = t_i * 4 + j
            ax.barh(y, rows[term][j], color=colours[j], height=0.8)
            ax.text(rows[term][j] + 1, y, f"{rows[term][j]:.0f}%", va="center", fontsize=26, fontweight="bold")
            ax.text(-1.5, y, names[j], va="center", ha="right", fontsize=22, color="#333333")
        ax.text(-1.5, t_i * 4 - 0.95, TERMS[term], ha="right", va="center", fontsize=24, fontweight="bold")
    ax.set_yticks([])
    ax.set_ylim(6.6, -1.7)
    ax.set_xlim(0, 108)
    ax.set_xticks([0, 50, 100], ["0", "50", "100%"])
    ax.set_xlabel("coalition guessed right")
    ax.spines["left"].set_visible(False)
    ax.grid(axis="y", visible=False)
    fig.subplots_adjust(left=0.27, right=0.98, top=0.97, bottom=0.24)
    save(fig, "p3_guess_the_coalition.png")
    return rows


# --------------------------------------------------------------------------- #
# Q3: timeline, before/after the invasion, Poland
# --------------------------------------------------------------------------- #

def q3(votes, groups, countries, mv, defections):
    vt = Q.build_vote_table(votes, groups, countries)
    vt["half"] = vt["timestamp"].dt.year.astype(str) + "H" + ((vt["timestamp"].dt.month > 6) + 1).astype(str)
    counts = vt.groupby("half").size()
    halves = [f"{y}H{h}" for y in range(2019, 2027) for h in (1, 2)][1:]
    mid = lambda h: pd.Timestamp(f"{h[:4]}-{'04' if h[-1] == '1' else '10'}-01")

    fig, ax = plt.subplots(figsize=(W, 6.2))
    ax.axvspan(UKRAINE, UKRAINE + pd.DateOffset(months=12), color="#fde6d6", zorder=0)
    for metric, colour, lab in (("group_ai", BLUE, "political groups"), ("country_ai", ORANGE, "countries")):
        s = Q.period_ci(vt, metric, period="half").reindex(halves)
        s.loc[~s.index.isin(counts[counts >= 5].index)] = np.nan       # < 5 votes: left out
        x = [mid(h) for h in s.index]
        ax.fill_between(x, s["ci_low"], s["ci_high"], color=colour, alpha=0.15, linewidth=0)
        ax.plot(x, s["mean"], color=colour, linewidth=5, marker="o", markersize=13, label=lab)
    for date, text in ((UKRAINE, "Russia invades\nUkraine"), (ELECTION, "EU election")):
        ax.axvline(date, color=INK, linewidth=3, linestyle="-" if date == UKRAINE else "--")
        ax.text(date + pd.Timedelta(days=25), 0.43, text, fontsize=24, fontweight="bold", va="bottom")
    ax.text(UKRAINE + pd.Timedelta(days=25), 1.0, "12 months after", fontsize=21, color="#a14b14", va="top")
    ax.set_ylim(0.4, 1.02)
    ax.set_yticks([0.4, 0.6, 0.8, 1.0])
    ax.set_ylabel("Agreement Index")
    ax.set_xlim(pd.Timestamp("2019-07-01"), pd.Timestamp("2026-12-31"))
    ax.set_xticks([pd.Timestamp(f"{y}-01-01") for y in range(2020, 2027)], [str(y) for y in range(2020, 2027)])
    ax.legend(frameon=False, loc="center", bbox_to_anchor=(0.79, 0.62), ncol=1)
    fig.subplots_adjust(left=0.1, right=0.97, top=0.97, bottom=0.1)
    save(fig, "p4_timeline.png")

    # before vs after: one row per window, before -> after, for countries and groups
    windows = [(6, "6 months"), (12, "12 months"), (18, "18 months"), (None, "whole term")]
    res = {}
    for months, label in windows:
        r = Q.compare_windows(vt, str(UKRAINE.date()), months, months, metrics=("group_ai", "country_ai"))
        res[label] = r.set_index("metric")
    fig, ax = plt.subplots(figsize=(W, 4.8))
    for i, (_, label) in enumerate(windows):
        for off, metric, colour in ((-0.17, "country_ai", ORANGE), (0.17, "group_ai", BLUE)):
            b, a = res[label].loc[metric, "mean_before"], res[label].loc[metric, "mean_after"]
            y = i + off
            ax.annotate("", xy=(a, y), xytext=(b, y),
                        arrowprops=dict(arrowstyle="-|>", color=colour, lw=5, mutation_scale=34))
            ax.scatter([b], [y], s=170, color="white", edgecolor=colour, linewidth=4, zorder=3)
            ax.text(max(a, b) + 0.012, y, f"{b:.2f} → {a:.2f}", va="center", fontsize=23,
                    color=colour, fontweight="bold")
    ax.set_yticks(range(len(windows)), [f"{w[1]}\neach side" if w[0] else "whole term" for w in windows])
    ax.invert_yaxis()
    ax.set_xlim(0.6, 1.08)
    ax.set_xlabel("Agreement Index, before → after 24 Feb 2022")
    ax.grid(axis="y", visible=False)
    ax.legend([plt.Line2D([], [], color=ORANGE, lw=5), plt.Line2D([], [], color=BLUE, lw=5)],
              ["countries", "political groups"], frameon=False, loc="lower center", ncol=2, fontsize=23,
              bbox_to_anchor=(0.5, 1.0))
    fig.subplots_adjust(left=0.2, right=0.98, top=0.86, bottom=0.2)
    save(fig, "p5_before_after.png")

    # Poland: break rate in three periods, and the Asylum Pact final votes
    when = votes.set_index("vote_id")["timestamp"]
    present = mv[mv["position"].isin(CHOICES) & ~mv["group_code"].isin(NO_GROUP_LINE)]
    gpos = groups.set_index(["vote_id", "group_code"])["position"]
    judged = present[gpos.reindex(pd.MultiIndex.from_frame(present[["vote_id", "group_code"]])).notna().to_numpy()]
    bins = [pd.Timestamp("2019-01-01"), UKRAINE, TERM10_START, pd.Timestamp("2030-01-01")]
    per = lambda df: pd.cut(df["vote_id"].map(when), bins, labels=[0, 1, 2], right=False)
    who = lambda df: np.where(df["country_code"] == "POL", "Poland", "others")
    rate = (100 * defections.groupby([per(defections), who(defections)], observed=True).size()
            / judged.groupby([per(judged), who(judged)], observed=True).size())

    pact = votes[(votes["timestamp"].dt.date == pd.Timestamp("2024-04-10").date()) & votes["is_main"]
                 & ~votes["display_title"].str.startswith("Agreement")]
    cast = mv[mv["vote_id"].isin(pact["vote_id"]) & mv["position"].isin(CHOICES)]
    rows = [("All MEPs", cast["position"].notna(), GREY),
            ("EPP, all", cast["group_code"] == "EPP", BLUE),
            ("EPP, Germany", (cast["group_code"] == "EPP") & (cast["country_code"] == "DEU"), BLUE),
            ("EPP, Poland", (cast["group_code"] == "EPP") & (cast["country_code"] == "POL"), RED),
            ("PiS (Poland)", cast["national_party_short_label"] == "PiS", RED)]
    pact_for = [(n, 100 * (cast.loc[sel, "position"] == "FOR").mean(), c) for n, sel, c in rows]

    fig, (a, b) = plt.subplots(1, 2, figsize=(W, 5.4), gridspec_kw={"width_ratios": [1, 1.1]})
    x = np.arange(3)
    for off, w_, colour, lab in ((-0.2, "Poland", RED, "Polish MEPs"), (0.2, "others", GREY, "other MEPs")):
        vals = [rate.loc[(p, w_)] for p in range(3)]
        a.bar(x + off, vals, 0.38, color=colour, label=lab)
        for i, v in enumerate(vals):
            a.text(i + off, v + 0.2, f"{v:.1f}", ha="center", fontsize=23, fontweight="bold")
    a.set_xticks(x, ["before\ninvasion", "after\ninvasion", "since\n2024"])
    a.set_ylim(0, 9)
    a.set_ylabel("% of votes against\nown group")
    a.grid(axis="x", visible=False)
    a.legend(frameon=False, loc="lower center", fontsize=22, ncol=2, bbox_to_anchor=(0.5, 1.0),
             columnspacing=0.8, handlelength=1.0)
    for i, (n, v, c) in enumerate(pact_for):
        b.barh(i, v, color=c, height=0.7)
        b.text(v + 2, i, f"{v:.0f}%", va="center", fontsize=25, fontweight="bold")
    b.set_yticks(range(len(pact_for)), [p[0] for p in pact_for])
    b.invert_yaxis()
    b.set_xlim(0, 125)
    b.set_xticks([0, 50, 100], ["0", "50", "100%"])
    b.set_xlabel("voted FOR the Asylum Pact")
    b.set_title("final votes, 10 April 2024", fontsize=22, loc="left")
    b.grid(axis="y", visible=False)
    fig.subplots_adjust(left=0.12, right=0.96, top=0.88, bottom=0.2, wspace=0.62)
    save(fig, "p6_poland.png")


# --------------------------------------------------------------------------- #
# Q4: the decision tree and the pass rate by author
# --------------------------------------------------------------------------- #

def q4(am, group_names):
    # same inputs and split as 50_forecast
    proc_types = ["COD", "INI", "RSP", "BUD", "DEC", "BUI", "NLE", "APP"]
    X = am[[c for c in am.columns if c.startswith("by_")] + ["n_author_groups", "migration"]].copy()
    X["term_10"] = (am["term"] == 10).astype(int)
    for p in proc_types:
        X[f"procedure_{p}"] = (am["procedure_type"] == p).astype(int)
    y = am["adopted"]
    cut = int(len(am) * 0.7)
    tree = DecisionTreeClassifier(max_depth=3, class_weight="balanced", random_state=0).fit(X.iloc[:cut], y.iloc[:cut])

    question = {"by_committee": "Written by a\ncommittee?", "term_10": "New Parliament\n(2024–)?",
                "procedure_INI": "Own-initiative\nreport?"}
    path = tree.decision_path(X.iloc[:cut])
    reach = path.sum(axis=0).A1
    share = (path.T @ y.iloc[:cut].to_numpy()) / reach
    t = tree.tree_
    fig, ax = plt.subplots(figsize=(W, 6.0))
    boxes = plot_tree(tree, class_names=["rejected", "adopted"], filled=True, rounded=True,
                      impurity=False, fontsize=22, ax=ax)
    arrows = [b for b in boxes if b.get_text().strip() in ("True", "False")]
    for node, box in enumerate([b for b in boxes if b.get_text().strip() not in ("True", "False")]):
        if t.children_left[node] == -1:
            verdict = "PASSES" if t.value[node][0].argmax() == 1 else "FAILS"
            box.set_text(f"{verdict}\n{share[node]:.0%}")
        else:
            col = X.columns[t.feature[node]]
            box.set_text(question.get(col, f"Written by\n{group_names.get(col[3:], col[3:])}?"))
    for a in arrows:
        a.set_text({"True": "no", "False": "yes"}[a.get_text().strip()])
        a.set_fontsize(24)
        a.set_fontweight("bold")
    fig.text(0.01, 0.01, "Left = no, right = yes. % = share adopted in training.", fontsize=20, color="#555555")
    fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.06)
    save(fig, "p7_tree.png")

    # pass rate by author (single author group, or a committee)
    group_cols = [c for c in am.columns if c.startswith("by_") and c[3:].isupper()]
    single = am[(am["n_author_groups"] == 1) & (am["by_committee"] == 0)].copy()
    single["author"] = single[group_cols].idxmax(axis=1).str[3:].map(group_names)
    committee = am[(am["by_committee"] == 1) & (am["n_author_groups"] == 0)].assign(author="a committee")
    rate = pd.concat([single, committee]).groupby(["author", "term"])["adopted"].agg(["size", "mean"]).reset_index()
    r = rate[rate["term"] == 10].sort_values("mean", ascending=False)   # the current Parliament
    centre = {"EPP", "Renew", "S&D", "a committee"}
    fig, ax = plt.subplots(figsize=(W, 6.0))
    colours = [BLUE if a in centre else GREY for a in r["author"]]
    ax.barh(np.arange(len(r)), 100 * r["mean"], height=0.66, color=colours)
    for i, (v, n) in enumerate(zip(100 * r["mean"], r["size"])):
        ax.text(v + 1.2, i, f"{v:.0f}%", va="center", fontsize=24, fontweight="bold")
        ax.text(v + 12, i, f"({n:,} amendments)", va="center", fontsize=19, color="#666666")
    ax.set_yticks(range(len(r)), r["author"], fontsize=24)
    ax.invert_yaxis()
    ax.set_xlim(0, 140)
    ax.set_xticks([0, 50, 100], ["0", "50", "100%"])
    ax.set_xlabel("amendments adopted since July 2024, by who wrote them")
    ax.grid(axis="y", visible=False)
    fig.subplots_adjust(left=0.19, right=0.98, top=0.98, bottom=0.16)
    save(fig, "p8_pass_by_author.png")


def main():
    P = PROCESSED_DIR
    votes = pd.read_parquet(P / "mig_votes.parquet")
    groups = pd.read_parquet(P / "group_positions.parquet")
    countries = pd.read_parquet(P / "country_positions.parquet")
    defections = pd.read_parquet(P / "defections.parquet")
    group_names = pd.read_csv(RAW_DIR / "groups.csv.gz").set_index("code")["short_label"]

    q1(groups, countries, defections)
    rows = q2({t: pd.read_parquet(P / f"q2_map_t{t}.parquet") for t in (9, 10)})
    print("coalition guessed right (nothing / country / group):", {t: [round(v) for v in r] for t, r in rows.items()})
    q3(votes, groups, countries, load_member_votes(), defections)
    q4(pd.read_parquet(P / "amendments.parquet"), group_names)


if __name__ == "__main__":
    main()
