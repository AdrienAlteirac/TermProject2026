# NOTE: we use a STRICTER rule than docs/PLAN.md to pick the migration votes (see step 1.1).
#
# Question 2: which camps form on migration? Do MEPs cluster by political group or by geography?
#
# How to run:  .venv\Scripts\python.exe notebooks\30_blocs_pca.py
# In VS Code you can also click "Run Cell" above each "# %%" block.
# Charts are saved as PNG images in the folder Q2_Charts.

# %% Setup: tools and folders
from pathlib import Path

import duckdb                    # reads the huge CSV without loading it all in memory
import matplotlib.pyplot as plt  # draws the charts
import pandas as pd              # works with tables
from matplotlib.patheffects import withStroke
from sklearn.decomposition import PCA

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
if (RAW / "export" / "votes.csv").exists():   # the HowTheyVote zip unpacks into data/raw/export
    RAW = RAW / "export"
PROCESSED = ROOT / "data" / "processed"
CHARTS = ROOT / "Q2_Charts"
PROCESSED.mkdir(parents=True, exist_ok=True)
CHARTS.mkdir(exist_ok=True)

TERM_10_START = pd.Timestamp("2024-07-16")  # first day of the current Parliament
MIN_PRESENCE = 0.50                         # we keep MEPs present in at least 50% of the votes
TERM_NAMES = {9: "Term 9 (2019-2024)", 10: "Term 10 (2024-now)"}

# =============================================================================
# PART 1: PREPARE THE DATA
# =============================================================================

# %% 1.1 Pick the migration votes (stricter rule)
# Team rule (docs/PLAN.md 2.4 C): the vote has a migration OEIL code OR a migration EuroVoc tag.
#   Problem: it keeps off-topic votes, such as 126 votes on the 2026 EU budget.
# Stricter rule used here: the vote has a migration OEIL code,
#   OR it has a migration EuroVoc tag AND a migration word in its title.
OEIL_CODES = ["7.10", "7.10.04", "7.10.06", "7.10.08"]
EUROVOC_IDS = [
    "1302", "1462", "185", "1909", "1911", "1913", "1915", "2509", "259", "2867", "2986",
    "2991", "3320", "447958", "5540", "5597", "5649", "6541", "8439",
    "c_ff638149", "c_0894af6b",
]
TITLE_WORDS = "migr|asyl|refug|border|return|frontex|visa"

votes = pd.read_csv(RAW / "votes.csv", usecols=["id", "timestamp", "display_title"])
votes["timestamp"] = pd.to_datetime(votes["timestamp"], format="ISO8601")
oeil = pd.read_csv(RAW / "oeil_subject_votes.csv", dtype={"oeil_subject_code": str})
eurovoc = pd.read_csv(RAW / "eurovoc_concept_votes.csv", dtype={"eurovoc_concept_id": str})

has_oeil = votes["id"].isin(oeil.loc[oeil["oeil_subject_code"].isin(OEIL_CODES), "vote_id"])
has_eurovoc = votes["id"].isin(
    eurovoc.loc[eurovoc["eurovoc_concept_id"].isin(EUROVOC_IDS), "vote_id"])
has_word = votes["display_title"].fillna("").str.contains(TITLE_WORDS, case=False)

mig_votes = votes[has_oeil | (has_eurovoc & has_word)].copy()
mig_votes["term"] = (mig_votes["timestamp"] >= TERM_10_START).map({False: 9, True: 10})

print("1.1 Migration votes kept")
for term, v in mig_votes.groupby("term"):
    texts = v["display_title"].value_counts()
    print(f"  {TERM_NAMES[term]}: {len(v)} votes on {len(texts)} different texts. "
          f"Biggest text: {texts.iloc[0]} votes ({texts.index[0][:60]}...)")

# %% 1.2 Get how every MEP voted on those votes
# member_votes.csv is about 850 MB, so DuckDB reads it and returns only the rows we need.
wanted = mig_votes[["id", "term"]].rename(columns={"id": "vote_id"})
con = duckdb.connect()
con.register("wanted", wanted)
mv = con.execute(f"""
    SELECT m.vote_id, m.member_id, m.position, m.country_code, m.group_code, w.term
    FROM read_csv_auto('{(RAW / "member_votes.csv").as_posix()}', header = true) AS m
    JOIN wanted AS w USING (vote_id)
""").df()
con.close()

# Words become numbers. DID_NOT_VOTE is not in the list, so it becomes empty (NaN), never 0.
mv["value"] = mv["position"].map({"FOR": 1, "AGAINST": -1, "ABSTENTION": 0})
assert not mv.duplicated(["vote_id", "member_id"]).any(), "an MEP appears twice in one vote"

# %% 1.3 Build the big table of each term: one row per MEP, one column per vote
members = pd.read_csv(RAW / "members.csv", usecols=["id", "first_name", "last_name"])
members["name"] = members["first_name"] + " " + members["last_name"]
names = members.set_index("id")["name"]

matrices = {}   # term -> big table of +1 / -1 / 0 / empty
infos = {}      # term -> name, country and group of each MEP (same rows as the big table)
presences = {}  # term -> share of votes each MEP took part in, before we remove anyone

print("\n1.3 Big tables")
for term in (9, 10):
    rows = mv[mv["term"] == term]
    matrix = rows.pivot(index="member_id", columns="vote_id", values="value")

    # Remove MEPs we saw too rarely: we cannot place them reliably on a map.
    presence = matrix.notna().mean(axis=1)
    presences[term] = presence
    matrix = matrix[presence >= MIN_PRESENCE]

    # Some MEPs changed group: we give them the group in which they cast the most votes.
    cast = rows[rows["value"].notna() & rows["member_id"].isin(matrix.index)]
    info = cast.groupby("member_id")[["group_code", "country_code"]].agg(
        lambda s: s.value_counts().index[0])
    info.insert(0, "name", names.reindex(info.index))
    info = info.loc[matrix.index]

    matrices[term], infos[term] = matrix, info
    matrix.rename(columns=str).to_parquet(PROCESSED / f"q2_matrix_t{term}.parquet")
    info.to_parquet(PROCESSED / f"q2_meps_t{term}.parquet")

    print(f"  {TERM_NAMES[term]}: {matrix.shape[0]} MEPs x {matrix.shape[1]} votes "
          f"({(presence < MIN_PRESENCE).sum()} MEPs removed, "
          f"{matrix.isna().mean().mean():.1%} of the cells are empty)")

# %% 1.4 Chart: how often were MEPs present, and whom do we remove?
BLUE, GRAY, INK = "#257de0", "#c3c2b7", "#0b0b0b"
fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), sharey=True)
for ax, term in zip(axes, (9, 10)):
    p = presences[term] * 100
    counts, edges, bars = ax.hist(p, bins=range(0, 101, 10), color=BLUE,
                                  edgecolor="white", linewidth=2)
    for bar, left in zip(bars, edges):
        if left < MIN_PRESENCE * 100:
            bar.set_facecolor(GRAY)
    ax.axvline(MIN_PRESENCE * 100, color=INK, linewidth=1.2, linestyle="--")
    removed = int((p < MIN_PRESENCE * 100).sum())
    ax.set_title(f"{TERM_NAMES[term]}\n{len(p) - removed} MEPs kept (blue), "
                 f"{removed} removed (gray)", fontsize=11, loc="left")
    ax.set_xlabel("Share of migration votes the MEP took part in (%)")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#e1e0d9", linewidth=0.8)
    ax.set_axisbelow(True)
axes[0].set_ylabel("Number of MEPs")
fig.suptitle("Most MEPs took part in most migration votes", x=0.01, ha="left",
             fontsize=14, fontweight="bold")
fig.tight_layout()
fig.savefig(CHARTS / "1_presence.png", dpi=300)
plt.close(fig)
print("\n1.4 Chart saved: Q2_Charts/1_presence.png")

# =============================================================================
# PART 2: DRAW THE MAP OF MEPs (PCA)
# =============================================================================

# %% 2.1 Fill the empty cells, then squeeze the table into 2 numbers per MEP
maps = {}    # term -> position of each MEP on the map (pc1 = left-right, pc2 = up-down)
pcas = {}    # term -> the fitted PCA, to know how much information the map keeps
weights = {} # term -> weight of every vote on axis 1 and axis 2 (what moves an MEP on the map)

print("\n2.1 PCA")
for term in (9, 10):
    matrix = matrices[term]

    # PCA cannot work with empty cells. We fill each one with the average of that vote
    # (a "neutral" guess). We do not use the group's average: that would tell the computer
    # which group the MEP belongs to, and the groups are what we want to test.
    filled = matrix.fillna(matrix.mean())

    pca = PCA(n_components=10, svd_solver="full")
    points = pca.fit_transform(filled)[:, :2]   # keep the 2 most informative directions

    # The sign of a PCA axis is arbitrary. We flip axis 1 so that the GUE/NGL group (The Left)
    # is on the left side of both maps. It changes nothing except how easy it is to read.
    # Same idea for axis 2: we flip it so that the EPP is in the upper half of both maps.
    # When we flip an axis, we also flip the weights of the votes, so they stay consistent.
    signs = [1, 1]
    left_group = (infos[term]["group_code"] == "GUE_NGL").to_numpy()
    if points[left_group, 0].mean() > 0:
        signs[0] = -1
    epp = (infos[term]["group_code"] == "EPP").to_numpy()
    if points[epp, 1].mean() < 0:
        signs[1] = -1
    points[:, :2] *= signs

    # The weight of each vote: an MEP's place on axis 1 is (roughly) the sum over all votes of
    #   weight of the vote x (how the MEP voted, +1 FOR / -1 AGAINST / 0 ABSTAIN, minus the average)
    # So a vote with a big positive weight pushes the MEPs who voted FOR it to the right (or up).
    weights[term] = pd.DataFrame({"axis1": pca.components_[0] * signs[0],
                                  "axis2": pca.components_[1] * signs[1]}, index=matrix.columns)

    maps[term] = infos[term].assign(pc1=points[:, 0], pc2=points[:, 1])
    pcas[term] = pca
    maps[term].to_parquet(PROCESSED / f"q2_map_t{term}.parquet")

    share = pca.explained_variance_ratio_ * 100
    print(f"  {TERM_NAMES[term]}: axis 1 keeps {share[0]:.0f}% of the differences between MEPs, "
          f"axis 2 {share[1]:.0f}%, axis 3 {share[2]:.0f}%. The map (1+2) keeps {share[:2].sum():.0f}%")

# %% 2.2 Chart: the map, coloured by political group
GROUPS = {  # code: (name on the chart, colour), from left to right in the Parliament
    "GUE_NGL": ("The Left", "#8c1c2b"), "GREEN_EFA": ("Greens", "#2e9e3f"),
    "SD": ("S&D", "#ec4647"), "RENEW": ("Renew", "#f2a600"), "EPP": ("EPP", "#3b9bf0"),
    "ECR": ("ECR", "#1f5fa8"), "ID": ("ID", "#22264f"), "PFE": ("PfE", "#22264f"),
    "ESN": ("ESN", "#8a5a2b"), "NI": ("No group", "#a3a29a"),
}
# On which side of its dots we write each group's name (1 = right, -1 = left), to avoid overlaps
LABEL_SIDE = {9: {}, 10: {"EPP": 1, "ECR": -1, "PFE": -1.6, "ESN": 1}}


def tidy_map(ax):
    """Same simple look for every map: no frame, light cross at the centre."""
    ax.axhline(0, color="#e1e0d9", linewidth=0.8, zorder=0)
    ax.axvline(0, color="#e1e0d9", linewidth=0.8, zorder=0)
    ax.spines[:].set_visible(False)
    ax.set_xticks([])
    ax.set_yticks([])


fig, axes = plt.subplots(1, 2, figsize=(14, 6.8))
for ax, term in zip(axes, (9, 10)):
    m = maps[term]
    share = pcas[term].explained_variance_ratio_ * 100
    for code, (name, colour) in GROUPS.items():
        g = m[m["group_code"] == code]
        if g.empty:
            continue
        ax.scatter(g["pc1"], g["pc2"], s=34, color=colour, alpha=0.75, edgecolor="white",
                   linewidth=0.5, label=f"{name} ({len(g)})", zorder=1 if code == "NI" else 2)
        if code != "NI":  # write the group's name next to the middle of its dots
            side = LABEL_SIDE[term].get(code, 1)
            ax.annotate(name, (g["pc1"].median(), g["pc2"].median()), xytext=(side * 32, 0),
                        textcoords="offset points", ha="left" if side > 0 else "right",
                        va="center", fontsize=11, fontweight="bold", zorder=4,
                        path_effects=[withStroke(linewidth=2, foreground="white")])
    tidy_map(ax)
    ax.set_title(f"{TERM_NAMES[term]}: {len(m)} MEPs", fontsize=12, loc="left")
    ax.set_xlabel(f"Axis 1: {share[0]:.0f}% of the differences between MEPs")
    ax.set_ylabel(f"Axis 2: {share[1]:.0f}% of the differences")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.06), ncol=5, frameon=False,
              fontsize=9, handletextpad=0.2, columnspacing=1.2)
fig.suptitle("MEPs who sit in the same political group vote alike on migration",
             x=0.01, ha="left", fontsize=15, fontweight="bold")
fig.text(0.01, 0.915, "One dot = one MEP. Two dots close together = two MEPs who voted alike. "
         "The computer never saw the groups: colours were added afterwards.",
         fontsize=10, color="#555555")
fig.tight_layout(rect=(0, 0, 1, 0.94))
fig.savefig(CHARTS / "2_map_by_group.png", dpi=300)
plt.close(fig)

# %% 2.3 Chart: the same map, showing one country at a time (one image per term)
country_names = pd.read_csv(RAW / "countries.csv").set_index("code")["label"]

for term in (9, 10):
    m = maps[term]
    by_size = m["country_code"].value_counts().index   # biggest countries first
    fig, axes = plt.subplots(4, 7, figsize=(15, 10.2))
    for ax, country in zip(axes.flat, by_size):
        here = m[m["country_code"] == country]
        ax.scatter(m["pc1"], m["pc2"], s=7, color="#e6e5df", zorder=1)   # everyone, in gray
        ax.scatter(here["pc1"], here["pc2"], s=26, zorder=2, alpha=0.9, edgecolor="white",
                   linewidth=0.4, color=here["group_code"].map(lambda g: GROUPS[g][1]))
        tidy_map(ax)
        ax.set_title(f"{country_names[country]} ({len(here)})", fontsize=11, loc="left")
    for ax in axes.flat[len(by_size):]:
        ax.axis("off")

    # The free 28th box holds the legend
    present = [g for g in GROUPS if (m["group_code"] == g).any()]
    dots = [plt.Line2D([], [], marker="o", linestyle="", markersize=7, color=GROUPS[g][1],
                       label=GROUPS[g][0]) for g in present]
    axes.flat[-1].legend(handles=dots, loc="center", ncol=2, frameon=False, fontsize=10,
                         handletextpad=0.2, columnspacing=1, title="Political group")

    fig.suptitle(f"Inside one country, MEPs are split by political group: {TERM_NAMES[term]}",
                 x=0.01, ha="left", fontsize=16, fontweight="bold")
    fig.text(0.01, 0.938, "Same map in every box. Coloured dots = the MEPs of that country "
             "(number in brackets), gray = all the other MEPs.", fontsize=11, color="#555555")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(CHARTS / f"3_map_by_country_term{term}.png", dpi=300)
    plt.close(fig)
print("\n2.2-2.3 Charts saved: 2_map_by_group.png, 3_map_by_country_term9.png and _term10.png")

# %% 2.3b Chart: poster version with the 6 countries that have the most seats, both terms
BIGGEST = ["DEU", "FRA", "ITA", "ESP", "POL", "ROU"]

fig, axes = plt.subplots(2, 6, figsize=(16, 7))
for row, term in zip(axes, (9, 10)):
    m = maps[term]
    for ax, country in zip(row, BIGGEST):
        here = m[m["country_code"] == country]
        ax.scatter(m["pc1"], m["pc2"], s=8, color="#e6e5df", zorder=1)
        ax.scatter(here["pc1"], here["pc2"], s=34, zorder=2, alpha=0.9, edgecolor="white",
                   linewidth=0.4, color=here["group_code"].map(lambda g: GROUPS[g][1]))
        tidy_map(ax)
        ax.set_title(f"{country_names[country]} ({len(here)})", fontsize=13, loc="left")
    row[0].set_ylabel(TERM_NAMES[term], fontsize=12)
# ID (term 9) and PfE (term 10) share one colour and are never on the same map
handles = [plt.Line2D([], [], marker="o", linestyle="", markersize=8, color=GROUPS[g][1],
                      label="ID / PfE" if g == "ID" else GROUPS[g][0])
           for g in GROUPS if g != "PFE"]
fig.legend(handles=handles, loc="lower center", ncol=len(handles), frameon=False, fontsize=12,
           handletextpad=0.2, columnspacing=1.5)
fig.suptitle("Inside the 6 biggest countries, MEPs are split by political group",
             x=0.01, ha="left", fontsize=17, fontweight="bold")
fig.text(0.01, 0.905, "Same map in every box of a row. Coloured dots = the MEPs of that country "
         "(number in brackets), gray = all the other MEPs.", fontsize=12, color="#555555")
fig.tight_layout(rect=(0, 0.05, 1, 0.93))
fig.savefig(CHARTS / "3_map_by_country_top6.png", dpi=300)
plt.close(fig)
print("2.3b Chart saved: 3_map_by_country_top6.png")

# %% 2.4 Number: how far apart are two MEPs on the map, on average?
# Small distance = they vote alike. We compare any two MEPs, two of the same group,
# and two of the same country.
from itertools import combinations
from math import dist


def mean_distance(m, same=None):
    """Average distance between all pairs of MEPs, or only pairs sharing the column `same`."""
    blocks = [m] if same is None else [block for _, block in m.groupby(same)]
    pairs = [dist(a, b) for block in blocks
             for a, b in combinations(block[["pc1", "pc2"]].to_numpy().tolist(), 2)]
    return sum(pairs) / len(pairs)


print("\n2.4 Average distance between two MEPs on the map")
for term in (9, 10):
    m = maps[term]
    print(f"  {TERM_NAMES[term]}: any two {mean_distance(m):.1f}, "
          f"same country {mean_distance(m, 'country_code'):.1f}, "
          f"same group {mean_distance(m, 'group_code'):.1f}")

# %% 2.5 What do the two axes mean?
# The % on each axis: imagine we measure how different all MEPs are from each other, over all
# the votes at once (statistically: the total "variance" of the big table). Axis 1 is the single
# direction that captures the biggest part of these differences; its % is that part.
# Axis 2 captures the biggest part of what is left, and so on. The % of all axes add up to 100%.
#
# Which votes push an MEP right or left? Each vote has a weight on each axis (see 2.1).
# To read the weights in plain words we split the votes in two halves:
#   - "push right" votes: the half of the votes with the biggest positive weights on axis 1
#   - "push left" votes:  the half with the biggest negative weights
# and we look at how often each group voted FOR in each half. Same thing for axis 2 (up / down).
N_AXES_SHOWN = 6


def for_rate_by_side(term, axis):
    """For each group: % of FOR among its MEPs, on the votes that push + and on those that push -."""
    matrix, info, w = matrices[term], infos[term], weights[term][axis]
    strong = w.abs() >= w.abs().median()            # we keep the half of the votes that matter most
    plus, minus = w.index[strong & (w > 0)], w.index[strong & (w < 0)]
    said_for = (matrix == 1).groupby(info["group_code"]).sum()
    took_part = matrix.notna().groupby(info["group_code"]).sum()
    rate = said_for / took_part * 100
    return pd.DataFrame({"plus": rate[plus].mean(axis=1), "minus": rate[minus].mean(axis=1)}), \
        len(plus), len(minus)


print("\n2.5 What the axes mean: % of FOR of each group on the votes that push one way or the other")
PLUS, MINUS = "#f47230", "#257de0"
fig, axes = plt.subplots(2, 3, figsize=(16, 10), width_ratios=[0.8, 1, 1])
for row, term in zip(axes, (9, 10)):
    # Left box: the % kept by each axis
    ax = row[0]
    share = pcas[term].explained_variance_ratio_[:N_AXES_SHOWN] * 100
    ax.bar(range(1, N_AXES_SHOWN + 1), share, color=[BLUE, BLUE] + [GRAY] * (N_AXES_SHOWN - 2),
           width=0.7)
    for x, value in enumerate(share, start=1):
        ax.text(x, value + 1, f"{value:.0f}%", ha="center", fontsize=11, color=INK)
    ax.set_xticks(range(1, N_AXES_SHOWN + 1), [f"Axis {i}" for i in range(1, N_AXES_SHOWN + 1)],
                  fontsize=9.5)
    ax.set_yticks([])
    ax.set_ylim(0, 75)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0)
    ax.set_title(f"{TERM_NAMES[term]}\nShare of the differences kept by each axis",
                 fontsize=11.5, loc="left")

    # Middle and right boxes: who says FOR on the votes that push each way
    for ax, axis, (word_plus, word_minus) in zip(
            row[1:], ("axis1", "axis2"), (("right", "left"), ("up", "down"))):
        rates, n_plus, n_minus = for_rate_by_side(term, axis)
        codes = [g for g in GROUPS if g in rates.index and g != "NI"][::-1]
        rates = rates.loc[codes]
        for y, code in enumerate(codes):
            ax.plot([rates.loc[code, "minus"], rates.loc[code, "plus"]], [y, y], color="#d6d5cd",
                    linewidth=2.5, zorder=1)
        ax.scatter(rates["plus"], range(len(codes)), s=90, color=PLUS, zorder=2,
                   edgecolor="white", linewidth=1,
                   label=f"Votes that push {word_plus} ({n_plus} votes)")
        ax.scatter(rates["minus"], range(len(codes)), s=90, color=MINUS, zorder=2,
                   edgecolor="white", linewidth=1,
                   label=f"Votes that push {word_minus} ({n_minus} votes)")
        ax.set_yticks(range(len(codes)), [GROUPS[g][0] for g in codes], fontsize=11)
        ax.set_xlim(-3, 103)
        ax.set_xticks([0, 25, 50, 75, 100], ["0%", "25%", "50%", "75%", "100%"])
        ax.grid(axis="x", color="#e1e0d9", linewidth=0.8)
        ax.set_axisbelow(True)
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0)
        ax.set_xlabel("Share of the group's MEPs who voted FOR")
        number = axis[-1]
        ax.set_title(f"Axis {number}: who votes FOR the votes that push {word_plus} / {word_minus}",
                     fontsize=11.5, loc="left")
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=2, frameon=False,
                  fontsize=9.5, handletextpad=0.2, columnspacing=1)
        print(f"  {TERM_NAMES[term]}, axis {number} (% FOR on '{word_plus}' / '{word_minus}' votes): "
              + ", ".join(f"{GROUPS[g][0]} {rates.loc[g, 'plus']:.0f}/{rates.loc[g, 'minus']:.0f}"
                          for g in codes[::-1]))

fig.suptitle("Axis 1 = does the right or the left support the vote? "
             "Axis 2 = does the EPP (with Renew) support it?", x=0.01, ha="left", fontsize=16, fontweight="bold")
fig.text(0.01, 0.94, "Voting FOR a vote that pushes right moves an MEP to the right of the map. "
         "Example: in term 10, ECR, PfE and EPP vote FOR almost all the votes that push right, "
         "the Left, Greens and S&D almost none.", fontsize=11, color="#555555")
fig.tight_layout(rect=(0, 0, 1, 0.93), h_pad=3)
fig.savefig(CHARTS / "7_what_the_axes_mean.png", dpi=300)
plt.close(fig)

# The 3 votes with the biggest weight on each side of each axis, to quote on the poster
titles = votes.set_index("id")["display_title"]
for term in (9, 10):
    for axis in ("axis1", "axis2"):
        w = weights[term][axis].sort_values()
        for side, ids in (("-", w.index[:3]), ("+", w.index[::-1][:3])):
            for vote_id in ids:
                print(f"    {TERM_NAMES[term]} {axis} {side} weight {w[vote_id]:+.3f}: "
                      f"vote {vote_id}, {titles[int(vote_id)][:80]}")
print("2.5 Chart saved: 7_what_the_axes_mean.png")

# =============================================================================
# PART 3: FIND THE CAMPS (K-MEANS)
# =============================================================================

# %% 3.1 How many camps? Try 2 to 8 and keep the number with the best silhouette score
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

K_VALUES = range(2, 9)
silhouettes = {}  # term -> score for each number of camps
best_k = {}       # term -> number of camps we keep

print("\n3.1 Silhouette score for each number of camps (closer to 1 = better separated)")
for term in (9, 10):
    xy = maps[term][["pc1", "pc2"]].to_numpy()
    scores = {}
    for k in K_VALUES:
        # n_init=50: k-means starts from random places, so we run it 50 times and keep the best.
        # random_state=0: everyone who reruns this code gets exactly the same camps.
        camps = KMeans(n_clusters=k, n_init=50, random_state=0).fit_predict(xy)
        scores[k] = silhouette_score(xy, camps)
    silhouettes[term] = pd.Series(scores)
    best_k[term] = int(silhouettes[term].idxmax())
    print(f"  {TERM_NAMES[term]}: " + ", ".join(f"{k}: {s:.2f}" for k, s in scores.items())
          + f"  ->  we keep {best_k[term]} camps")

fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), sharey=True)
for ax, term in zip(axes, (9, 10)):
    s, k = silhouettes[term], best_k[term]
    ax.plot(s.index, s.values, color=BLUE, linewidth=2, marker="o", markersize=7)
    ax.plot(k, s[k], marker="o", markersize=13, color=BLUE, markeredgecolor=INK,
            markeredgewidth=1.5)
    ax.annotate(f"best: {k} camps ({s[k]:.2f})", (k, s[k]), xytext=(10, 12),
                textcoords="offset points", fontsize=10, fontweight="bold")
    ax.set_title(TERM_NAMES[term], fontsize=11, loc="left")
    ax.set_xlabel("Number of camps we ask for")
    ax.set_ylim(0, 1)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#e1e0d9", linewidth=0.8)
axes[0].set_ylabel("Silhouette score (1 = perfectly separated)")
fig.suptitle("Two camps fit best before 2024, three camps fit best now", x=0.01, ha="left",
             fontsize=14, fontweight="bold")
fig.tight_layout()
fig.savefig(CHARTS / "4_how_many_camps.png", dpi=300)
plt.close(fig)

# %% 3.2 Make the camps and look at who is inside
# k-means only gives numbers. WE give the names, after looking at which groups are inside.
CAMP_NAMES = {(9, 2): ["Left, centre and EPP", "Right"],
              (10, 3): ["Left and centre", "EPP and allies", "Right"]}
# "Right" has the same colour in both terms, so the two maps can be compared.
CAMP_COLOURS = {(9, 2): ["#257de0", "#00b894"], (10, 3): ["#257de0", "#f47230", "#00b894"]}
OTHER_COLOURS = ["#257de0", "#f47230", "#00b894", "#8a5a2b", "#6a4ce2", "#ee7fac", "#f2a600", "#008a17"]

print("\n3.2 Who is in each camp (number of MEPs)")
for term in (9, 10):
    m, k = maps[term], best_k[term]
    camps = KMeans(n_clusters=k, n_init=50, random_state=0).fit_predict(m[["pc1", "pc2"]].to_numpy())
    # Number the camps from left to right on the map, so that the numbering means something.
    order = m["pc1"].groupby(camps).mean().sort_values().index
    m["camp"] = pd.Series(camps, index=m.index).map({old: new for new, old in enumerate(order)})
    m.to_parquet(PROCESSED / f"q2_map_t{term}.parquet")
    names_k = CAMP_NAMES.get((term, k), [f"Camp {i + 1}" for i in range(k)])
    table = pd.crosstab(m["group_code"], m["camp"]).reindex([g for g in GROUPS if g in set(m["group_code"])])
    table.index = [GROUPS[g][0] for g in table.index]
    table.columns = names_k
    print(f"\n  {TERM_NAMES[term]}\n{table.to_string()}\n  Total: {table.sum().to_dict()}")

# %% 3.3 Chart: the camps on the map, and which camp each group belongs to
fig, axes = plt.subplots(2, 2, figsize=(14, 11), height_ratios=[1.35, 1])
for col, term in enumerate((9, 10)):
    m, k = maps[term], best_k[term]
    names_k = CAMP_NAMES.get((term, k), [f"Camp {i + 1}" for i in range(k)])

    colours = CAMP_COLOURS.get((term, k), OTHER_COLOURS)

    ax = axes[0, col]
    for i in range(k):
        c = m[m["camp"] == i]
        ax.scatter(c["pc1"], c["pc2"], s=34, color=colours[i], alpha=0.75,
                   edgecolor="white", linewidth=0.5, label=f"{names_k[i]} ({len(c)} MEPs)")
    tidy_map(ax)
    ax.set_title(f"{TERM_NAMES[term]}: {k} camps", fontsize=13, loc="left")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 0.02), ncol=k, frameon=False,
              fontsize=10.5, handletextpad=0.2, columnspacing=1.2)

    ax = axes[1, col]
    codes = [g for g in GROUPS if g in set(m["group_code"])][::-1]
    share = pd.crosstab(m["group_code"], m["camp"], normalize="index").loc[codes] * 100
    left = pd.Series(0.0, index=codes)
    for i in range(k):
        ax.barh(range(len(codes)), share[i], left=left, height=0.68, color=colours[i],
                edgecolor="white", linewidth=1.5)
        for y, (start, width) in enumerate(zip(left, share[i])):
            if width >= 9:
                ax.text(start + width / 2, y, f"{width:.0f}%", ha="center", va="center",
                        fontsize=9.5, color="white", fontweight="bold")
        left += share[i]
    ax.set_yticks(range(len(codes)), [GROUPS[g][0] for g in codes], fontsize=11)
    ax.set_xlim(0, 100)
    ax.set_xticks([])
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0)
    ax.set_title("Share of each group's MEPs in each camp", fontsize=11, loc="left")
fig.suptitle("On migration, nearly every political group sits in a single camp",
             x=0.01, ha="left", fontsize=16, fontweight="bold")
fig.text(0.01, 0.945, "The camps were found by the computer from the votes only. "
         "We added the camp names and the groups afterwards.", fontsize=11, color="#555555")
fig.tight_layout(rect=(0, 0, 1, 0.95), h_pad=2.5)
fig.savefig(CHARTS / "5_camps.png", dpi=300)
plt.close(fig)
print("\n3.1-3.3 Charts saved: 4_how_many_camps.png and 5_camps.png")

# =============================================================================
# PART 4: GROUP OR GEOGRAPHY?
# =============================================================================

# %% 4.1 Compare the camps with the political groups, then with the countries
# ARI (Adjusted Rand Index): do two ways of sorting the same MEPs agree?
#   1 = exactly the same sorting, about 0 = no better than chance.
# "No group" (NI) is not a real group, so the main score leaves those MEPs out.
from sklearn.metrics import adjusted_rand_score


def guess_rate(m, column=None):
    """How often we guess an MEP's camp right by always answering the most common camp
    (of everyone, or of the MEPs who share the same group / country)."""
    if column is None:
        return m["camp"].value_counts(normalize=True).iloc[0]
    return m.groupby(column)["camp"].agg(lambda s: s.value_counts().iloc[0]).sum() / len(m)


def compare(m):
    """All the scores of Part 4 for one term."""
    real = m[m["group_code"] != "NI"]
    return {
        "ARI group": adjusted_rand_score(real["group_code"], real["camp"]),
        "ARI country": adjusted_rand_score(real["country_code"], real["camp"]),
        "ARI group (with NI)": adjusted_rand_score(m["group_code"], m["camp"]),
        "ARI country (with NI)": adjusted_rand_score(m["country_code"], m["camp"]),
        "guess: nothing known": guess_rate(real),
        "guess: country known": guess_rate(real, "country_code"),
        "guess: group known": guess_rate(real, "group_code"),
    }


results = pd.DataFrame({TERM_NAMES[t]: compare(maps[t]) for t in (9, 10)})
print("\n4.1 Group or geography?")
print(results.round(2).to_string())

# %% 4.2 Does the answer depend on the number of camps? Same scores for 2 to 8 camps
print("\n4.2 ARI for every number of camps (group / country)")
ari_by_k = {}
for term in (9, 10):
    m = maps[term]
    xy, real = m[["pc1", "pc2"]].to_numpy(), (m["group_code"] != "NI").to_numpy()
    rows = {}
    for k in K_VALUES:
        camps = KMeans(n_clusters=k, n_init=50, random_state=0).fit_predict(xy)
        rows[k] = {"group": adjusted_rand_score(m["group_code"][real], camps[real]),
                   "country": adjusted_rand_score(m["country_code"][real], camps[real])}
    ari_by_k[term] = pd.DataFrame(rows).T
    print(f"  {TERM_NAMES[term]}: " + ", ".join(
        f"{k}: {r['group']:.2f}/{r['country']:.2f}" for k, r in ari_by_k[term].iterrows()))

# %% 4.3 How often does the EPP majority vote like the majority of other groups?
# For each vote we take the most common choice of each group, then count the matches.
print("\n4.3 How often the EPP majority votes like the majority of...")
for term in (9, 10):
    rows = mv[(mv["term"] == term) & mv["value"].notna()]
    choice = rows.groupby(["vote_id", "group_code"])["value"].agg(
        lambda s: s.value_counts().index[0]).unstack()
    print(f"  {TERM_NAMES[term]}: " + ", ".join(
        f"{GROUPS[g][0]} {(choice['EPP'] == choice[g]).mean():.0%}" for g in ("SD", "RENEW", "ECR")))

# %% 4.4 Chart: the answer to Question 2
fig, ax = plt.subplots(figsize=(10, 4))
for y, name in enumerate(TERM_NAMES.values()):
    for offset, row, colour in ((-0.18, "ARI group", BLUE), (0.18, "ARI country", "#f47230")):
        value = results.loc[row, name]
        ax.barh(y + offset, value, height=0.33, color=colour)
        ax.text(value + 0.012, y + offset, f"{value:.2f}", va="center", fontsize=12, color=INK)
ax.set_yticks(range(2), list(TERM_NAMES.values()), fontsize=11.5)
ax.invert_yaxis()
ax.set_xlim(0, 1)
ax.set_xlabel("ARI score (0 = no better than chance, 1 = identical)")
ax.spines[["top", "right", "left"]].set_visible(False)
ax.tick_params(axis="y", length=0)
ax.grid(axis="x", color="#e1e0d9", linewidth=0.8)
ax.set_axisbelow(True)
ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=BLUE, label="Camps compared with political groups"),
                   plt.Rectangle((0, 0), 1, 1, color="#f47230", label="Camps compared with countries")],
          loc="upper right", frameon=False, fontsize=10.5)
fig.suptitle("The camps follow political groups, not countries", x=0.01, ha="left",
             fontsize=15, fontweight="bold")
fig.tight_layout(rect=(0, 0, 1, 0.98))
fig.savefig(CHARTS / "6_group_or_country.png", dpi=300)
plt.close(fig)
print("\n4.4 Chart saved: 6_group_or_country.png")
