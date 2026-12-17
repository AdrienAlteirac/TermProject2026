"""
The charts of the A0 poster, drawn at the exact size they are printed.

The notebooks draw charts for a screen (small text). On an A0 poster each chart is
printed about 37 cm (14.6 in) wide, so here every chart is drawn at that physical size
with text of 22-30 pt: readable from 1-2 metres. Titles are left out: the poster's
section headings carry them.

Same data and same code as the notebooks (src/positions.py, src/q3_temporal.py, the
Q2 map saved by 30_blocs_pca, the Q4 features of 50_forecast): only the drawing changes.

Run from the repo root after `make data` and `make analysis`:
    python -m src.poster_figures        ->  docs/poster/a0/*.png (300 dpi)

brief_1 and brief_4 are the two charts of the final poster; p1 to p8 are the fuller set for questions.
"""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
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
# Q2: the map of MEPs and who votes with whom
# --------------------------------------------------------------------------- #

GROUP_STYLE = {  # same names and colours as 30_blocs_pca
    "GUE_NGL": ("The Left", "#8c1c2b"), "GREEN_EFA": ("Greens", "#2e9e3f"), "SD": ("S&D", "#ec4647"),
    "RENEW": ("Renew", "#f2a600"), "EPP": ("EPP", "#3b9bf0"), "ECR": ("ECR", "#1f5fa8"),
    "ID": ("ID", "#22264f"), "PFE": ("PfE", "#22264f"), "ESN": ("ESN", "#8a5a2b"), "NI": ("no group", "#a3a29a"),
}
COALITION_COLOUR = {"left": BLUE, "epp": ORANGE, "right": AQUA}
# where to write each group's name: (dx, dy) in points from the group's median dot
LABEL_AT = {9: {"EPP": (55, 10), "RENEW": (45, 0), "SD": (40, -5), "GREEN_EFA": (40, 0), "GUE_NGL": (45, -10),
                "ECR": (45, 15), "ID": (45, -10)},
            10: {"EPP": (60, 5), "RENEW": (40, 0), "SD": (40, -5), "GREEN_EFA": (40, 0), "GUE_NGL": (45, -10),
                 "ECR": (40, 10), "PFE": (40, 30), "ESN": (40, -10)}}
# where each coalition's name goes: above its area, or on its left
COALITION_LABEL = {9: {"left": "top-left", "right": "top"}, 10: {"left": "top", "epp": "top", "right": "left"}}
ROOM_RIGHT = {9: 0.07, 10: 0.2}   # free space on the right for the group names, share of the width


def coalitions(m):
    """Name each coalition found by k-means from the groups whose MEPs mostly sit in it."""
    home = m[m["group_code"] != "NI"].groupby("group_code")["camp"].agg(lambda s: s.value_counts().index[0])
    out = {}
    for camp in sorted(m["camp"].unique()):
        groups = set(home[home == camp].index)
        if "SD" in groups:
            out[camp] = ("Left, centre and EPP" if "EPP" in groups else "Left and centre", "left")
        elif "EPP" in groups:
            out[camp] = ("EPP and allies", "epp")
        else:
            out[camp] = ("Right", "right")
    return home, out


def outline(points, keep=0.95, grow=1.1):
    """Dashed area of a coalition: convex hull of its 95% most central MEPs, grown by 10%.
    The few far-away MEPs are still drawn as dots, just not used for the outline."""
    from scipy.spatial import ConvexHull
    centre = np.median(points, axis=0)
    spread = points.std(axis=0)
    dist = np.sqrt((((points - centre) / spread) ** 2).sum(axis=1))
    core = points[dist <= np.quantile(dist, keep)]
    hull = core[ConvexHull(core).vertices]
    return centre + (hull - centre) * grow


def q2(maps, mv, votes):
    # 1. The map: one dot per MEP, dashed areas = the coalitions the computer found
    fig, axes = plt.subplots(1, 2, figsize=(W, 6.0))
    for ax, term in zip(axes, (9, 10)):
        m = maps[term]
        _, names = coalitions(m)
        for camp, (name, key) in names.items():
            pts = m.loc[m["camp"] == camp, ["pc1", "pc2"]].to_numpy()
            area = outline(pts)
            colour = COALITION_COLOUR[key]
            ax.fill(area[:, 0], area[:, 1], color=colour, alpha=0.10, zorder=0)
            ax.fill(area[:, 0], area[:, 1], fill=False, edgecolor=colour, linestyle=(0, (4, 2.5)),
                    linewidth=3, zorder=0)
            where = COALITION_LABEL[term][key]
            if where == "top":
                x, y, ha, va = area[:, 0].mean(), area[:, 1].max() + 0.6, "center", "bottom"
            elif where == "top-left":
                x, y, ha, va = area[:, 0].min(), area[:, 1].max() + 0.6, "left", "bottom"
            else:
                x, y, ha, va = area[:, 0].min() - 0.6, area[:, 1].mean(), "right", "center"
            ax.text(x, y, f"{name}\n{len(pts)} MEPs", ha=ha, va=va, fontsize=23, fontweight="bold",
                    color=colour, linespacing=1.1, path_effects=HALO, zorder=5)
        for code, (name, colour) in GROUP_STYLE.items():
            g = m[m["group_code"] == code]
            if g.empty:
                continue
            ax.scatter(g["pc1"], g["pc2"], s=55, color=colour, alpha=0.85, edgecolor="white", linewidth=0.6,
                       zorder=1 if code == "NI" else 2)
            if code in LABEL_AT[term]:
                dx, dy = LABEL_AT[term][code]
                ax.annotate(name, (g["pc1"].median(), g["pc2"].median()), xytext=(dx, dy),
                            textcoords="offset points", fontsize=22, fontweight="bold", color=colour,
                            ha="left" if dx >= 0 else "right", va="center", path_effects=HALO, zorder=4)
        ax.set_xticks([])
        ax.set_yticks([])
        width = m["pc1"].max() - m["pc1"].min()
        height = m["pc2"].max() - m["pc2"].min()
        ax.set_xlim(m["pc1"].min() - 0.03 * width, m["pc1"].max() + ROOM_RIGHT[term] * width)
        ax.set_ylim(m["pc2"].min() - 0.06 * height, m["pc2"].max() + 0.25 * height)
        for side in ax.spines.values():
            side.set_visible(False)
        ax.grid(visible=False)
        ax.set_title(f"{TERMS[term]}: {len(m)} MEPs", fontsize=26, fontweight="bold", loc="left", pad=8)
        ax.text(0.0, -0.03, "\u2190 more open to migrants", transform=ax.transAxes, fontsize=19,
                color="#555555", va="top")
        ax.text(1.0, -0.03, "stricter on migration \u2192", transform=ax.transAxes, fontsize=19,
                color="#555555", va="top", ha="right")
    fig.subplots_adjust(left=0.01, right=0.99, top=0.91, bottom=0.085, wspace=0.06)
    save(fig, "p2_map_of_meps.png")

    # 2. Who votes with whom: % of migration votes where the majorities of two groups made the
    #    same choice. Majority = most common choice of the group's MEPs (absent left out).
    #    Each law or resolution (same title) counts once: we average inside a text, then over texts.
    title = votes.set_index("vote_id")["display_title"]
    cmap = LinearSegmentedColormap.from_list("together", ["#fbeee9", "#f0a08f", "#d8393a", "#6e0d13"])
    cmap.set_bad("#e6e3dc")
    order = {9: ["GUE_NGL", "GREEN_EFA", "SD", "RENEW", "EPP", "ECR", "ID"],
             10: ["GUE_NGL", "GREEN_EFA", "SD", "RENEW", "EPP", "ECR", "PFE", "ESN"]}
    tables = {}
    fig, axes = plt.subplots(1, 2, figsize=(W, 6.5), width_ratios=[7, 8])
    for ax, term in zip(axes, (9, 10)):
        rows = mv[(mv["term"] == term) & mv["value"].notna() & (mv["group_code"] != "NI")]
        choice = rows.groupby(["vote_id", "group_code"])["value"].agg(lambda s: s.value_counts().index[0]).unstack()
        codes = order[term]
        table = pd.DataFrame(np.nan, index=codes, columns=codes)
        for a in codes:
            for b in codes:
                if a != b:
                    both = choice[[a, b]].dropna()
                    same = (both[a] == both[b]).astype(float)
                    table.loc[a, b] = 100 * same.groupby(title.reindex(both.index).to_numpy()).mean().mean()
        tables[term] = table
        home, names = coalitions(maps[term])
        key = {code: names[home[code]][1] for code in codes}
        ax.imshow(table.to_numpy(), cmap=cmap, vmin=0, vmax=100, aspect="auto")
        n = len(codes)
        for i in range(n):
            for j in range(n):
                if i != j:
                    v = table.iloc[i, j]
                    ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=22,
                            fontweight="bold" if v >= 75 else "normal", color="white" if v >= 55 else INK)
        labels = [GROUP_STYLE[c][0] for c in codes]
        ax.set_yticks(range(n), labels, fontsize=21)
        ax.set_xticks(range(n), labels, fontsize=21, rotation=40, ha="left", rotation_mode="anchor")
        ax.xaxis.tick_top()
        for tick, code in zip(ax.get_yticklabels(), codes):
            tick.set_color(COALITION_COLOUR[key[code]]); tick.set_fontweight("bold")
        for tick, code in zip(ax.get_xticklabels(), codes):
            tick.set_color(COALITION_COLOUR[key[code]]); tick.set_fontweight("bold")
        ax.set_xticks(np.arange(n + 1) - 0.5, minor=True)
        ax.set_yticks(np.arange(n + 1) - 0.5, minor=True)
        ax.grid(which="minor", color="white", linewidth=3)
        ax.grid(which="major", visible=False)
        ax.tick_params(which="both", length=0)
        for side in ax.spines.values():
            side.set_visible(False)
        # a box around each coalition (its groups sit next to each other)
        start = 0
        for j in range(1, n + 1):
            if j == n or key[codes[j]] != key[codes[start]]:
                ax.add_patch(plt.Rectangle((start - 0.5, start - 0.5), j - start, j - start, fill=False,
                                           edgecolor=COALITION_COLOUR[key[codes[start]]], linewidth=6,
                                           zorder=3, clip_on=False))
                start = j
        ax.set_xlim(-0.55, n - 0.45)
        ax.set_ylim(len(order[10]) - 0.45, -0.55)
    # colour key under the smaller (term 9) matrix
    fig.subplots_adjust(left=0.115, right=0.995, top=0.74, bottom=0.01, wspace=0.25)
    fig.text(0.005, 0.99, TERMS[9], fontsize=26, fontweight="bold", va="top")
    fig.text(axes[1].get_position().x0 - 0.1, 0.99, TERMS[10], fontsize=26, fontweight="bold", va="top")
    box = axes[0].get_position()
    key_ax = fig.add_axes([box.x0 + 0.27 * box.width, box.y0 + 0.004, 0.55 * box.width, 0.024])
    key_ax.imshow(np.linspace(0, 100, 256)[None, :], cmap=cmap, aspect="auto", extent=(0, 100, 0, 1))
    key_ax.set_xticks([])
    key_ax.set_yticks([])
    key_ax.grid(visible=False)
    for side in key_ax.spines.values():
        side.set_visible(False)
    key_ax.text(-2, 0.5, "0%", ha="right", va="center", fontsize=19)
    key_ax.text(102, 0.5, "100%", ha="left", va="center", fontsize=19)
    key_ax.set_title("% of votes where two groups agree", fontsize=18, color="#555555", pad=10)
    save(fig, "p3_who_votes_with_whom.png")
    return tables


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
    for i, (_name, v, c) in enumerate(pact_for):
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


# --------------------------------------------------------------------------- #
# The final poster: the main cohesion chart and the Poland chart,
# drawn at their exact printed width, in Arimo (same letter widths as Arial).
# --------------------------------------------------------------------------- #

MM = 1 / 25.4                    # one millimetre in inches
GROUP_BLUE, NATION_ORANGE, DARK, MID_GREY = "#175998", "#a34412", "#2b2740", "#77748a"
BRIEF_STYLE = {"font.family": ["Arimo", "Arial", "Liberation Sans", "DejaVu Sans"],   # the first one installed
                "axes.grid": False, "hatch.linewidth": 2.5, "axes.spines.left": False,
               "axes.spines.bottom": False}


def brief_cohesion(groups, countries, votes):
    """Section 1: Agreement Index of political groups vs national delegations, one pair of bars
    per term, on one 0-1 scale. 781 mm wide = the full poster width inside the margins."""
    real = groups[~groups["group_code"].isin(NO_GROUP_LINE)]
    ai = pd.DataFrame({"groups": real.groupby("term")["ai"].mean(),
                       "delegations": countries.groupby("term")["ai"].mean()})
    n = votes.groupby("term").size()
    periods = {9: ("2019\u20132024", f"{n[9]} roll calls"),
               10: ("2024\u20132026", f"partial term \u00b7 {n[10]} roll calls")}
    width, height = 781 * MM, 5.3
    bar_start, bar_len = 11.8, 17.4            # inches: where 0 is, and how long 1.0 is
    with plt.rc_context(BRIEF_STYLE):
        fig = plt.figure(figsize=(width, height))
        ax = fig.add_axes([bar_start / width, 0.21, bar_len / width, 0.77])
        ax.set_xlim(0, 1)
        ax.set_ylim(4.6, -0.2)
        for x in (0, 0.5, 1):
            ax.axvline(x, color="#dcdae3", linewidth=2, zorder=0)
        ys = {9: (0.45, 1.35), 10: (2.85, 3.75)}
        for term in (9, 10):
            for y, key, colour, name in ((ys[term][0], "groups", GROUP_BLUE, "Political groups"),
                                         (ys[term][1], "delegations", NATION_ORANGE, "National delegations")):
                v = ai.loc[term, key]
                # national delegations also get a light hatching, so the pairs stay apart in grayscale
                ax.barh(y, v, height=0.72, color=colour, zorder=2, linewidth=0,
                        hatch="//" if key == "delegations" else None, edgecolor="#e9c3ae")
                ax.text(v + 0.012, y, f"{v:.2f}", va="center", fontsize=42, fontweight="bold", color=DARK)
                ax.text(-0.012, y, name, va="center", ha="right", fontsize=32, color=DARK)
            mid = sum(ys[term]) / 2
            first, second = periods[term]
            ax.text(-11.6 / bar_len, mid - 0.22, first, va="center", ha="left", fontsize=34,
                    fontweight="bold", color=DARK, transform=ax.get_yaxis_transform())
            ax.text(-11.6 / bar_len, mid + 0.3, second, va="center", ha="left", fontsize=28, color=DARK,
                    transform=ax.get_yaxis_transform())
        ax.set_xticks([0, 0.5, 1], ["0", "0.5", "1"])
        ax.tick_params(axis="x", labelsize=26, colors="#55526a", length=0, pad=10)
        ax.set_yticks([])
        ax.set_xlabel("Agreement Index", fontsize=26, color="#55526a", labelpad=8)
        fig.savefig(OUT / "brief_1_cohesion.png", dpi=DPI)
        plt.close(fig)
    print("saved docs/poster/a0/brief_1_cohesion.png")
    return ai.round(2), n


def brief_poland(votes, mv):
    """Section 4: EPP ballots in favour on the nine final Asylum Pact votes (10 April 2024),
    Polish and German EPP members and all EPP members. 380 mm wide = one poster column."""
    pact = votes[(votes["timestamp"].dt.date == pd.Timestamp("2024-04-10").date()) & votes["is_main"]
                 & ~votes["display_title"].str.startswith("Agreement")]
    cast = mv[mv["vote_id"].isin(pact["vote_id"]) & mv["position"].isin(CHOICES)
              & (mv["group_code"] == "EPP")]               # ballots: FOR, AGAINST or ABSTENTION
    rows = [("Polish EPP members", cast["country_code"] == "POL", DARK),
            ("German EPP members", cast["country_code"] == "DEU", DARK),
            ("All EPP members", cast["country_code"].notna(), MID_GREY)]
    table = [(name, int((cast.loc[sel, "position"] == "FOR").sum()), int(sel.sum()), colour)
             for name, sel, colour in rows]
    width, height = 380 * MM, 3.9
    bar_start, bar_len = 4.75, 5.6
    with plt.rc_context(BRIEF_STYLE):
        fig = plt.figure(figsize=(width, height))
        ax = fig.add_axes([bar_start / width, 0.25, bar_len / width, 0.72])
        ax.set_xlim(0, 100)
        ax.set_ylim(2.55, -0.5)
        for x in (0, 50, 100):
            ax.axvline(x, color="#dcdae3", linewidth=2, zorder=0)
        for y, (name, yes, total, colour) in enumerate(table):
            share = 100 * yes / total
            ax.barh(y, share, height=0.62, color=colour, zorder=2)
            ax.text(-1.5, y, name, va="center", ha="right", fontsize=30, color=DARK)
            ax.text(100 + 28, y, f"{share:.0f}%", va="center", ha="right", fontsize=40,
                    fontweight="bold", color=DARK)
            ax.text(100 + 80, y, f"{yes:,} of {total:,}", va="center", ha="right", fontsize=28, color=DARK)
        ax.set_xticks([0, 50, 100], ["0", "50", "100%"])
        ax.tick_params(axis="x", labelsize=26, colors="#55526a", length=0, pad=10)
        ax.set_yticks([])
        ax.set_xlabel("Share of ballots in favor", fontsize=26, color="#55526a", labelpad=8)
        fig.savefig(OUT / "brief_4_poland_epp.png", dpi=DPI)
        plt.close(fig)
    print("saved docs/poster/a0/brief_4_poland_epp.png")
    return [(name, yes, total, round(100 * yes / total)) for name, yes, total, _ in table], len(pact)


def main():
    P = PROCESSED_DIR
    votes = pd.read_parquet(P / "mig_votes.parquet")
    groups = pd.read_parquet(P / "group_positions.parquet")
    countries = pd.read_parquet(P / "country_positions.parquet")
    defections = pd.read_parquet(P / "defections.parquet")
    group_names = pd.read_csv(RAW_DIR / "groups.csv.gz").set_index("code")["short_label"]

    q1(groups, countries, defections)
    mv = load_member_votes()
    tables = q2({t: pd.read_parquet(P / f"q2_map_t{t}.parquet") for t in (9, 10)}, mv, votes)
    for t, table in tables.items():
        print(f"who votes with whom, term {t}:\n{table.round(0).to_string()}")
    q3(votes, groups, countries, mv, defections)
    q4(pd.read_parquet(P / "amendments.parquet"), group_names)
    print("brief, section 1:", brief_cohesion(groups, countries, votes))
    print("brief, section 4:", brief_poland(votes, mv))


if __name__ == "__main__":
    main()
