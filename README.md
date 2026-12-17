# Group or country? How MEPs vote on migration

> **On migration, do Members of the European Parliament vote with their political group or with
> their country, and do crises change that?**

A data science study of roll-call votes in the European Parliament, built on the open data of
[HowTheyVote.eu](https://howtheyvote.eu). It covers the 490 migration votes of the last two
parliamentary terms (2019–2024 and 2024–now).

**Explore it online:** [adrienalteirac.github.io/TermProject2026](https://adrienalteirac.github.io/TermProject2026)

Term project for the course *Data Science for Collective Decision Making*, Master MIAGE 2IS,
Université Toulouse 1 Capitole (December 2026).

## Short answer

On migration, MEPs vote with their **political group, not their country**. The invasion of Ukraine
brought MEPs of the same country closer together for about a year, but it did not last, and Poland
was the clear exception. Who wrote an amendment is enough to predict most of the time whether it passes.

## Research questions

| # | Question | Method |
|---|---|---|
| Q1 | **Group or country?** When an MEP breaks from their group, do they follow their national party or their country? | Agreement Index per group and country; defection types per vote |
| Q2 | **Which coalitions form?** Do MEPs cluster by group or by geography? | MEP × vote matrix → PCA → k-means (number of clusters chosen by silhouette) |
| Q3 | **Did the invasion of Ukraine change it?** | Cohesion over time; before/after 24 Feb 2022 inside the 2019–2024 term, with a placebo test |
| Q4 | **Can we predict amendments?** Which groups back an amendment, and does it pass? | Baseline vs decision tree vs logistic regression, time-based train/test split |

## Results

### Q1: MEPs follow their group

| | 2019–2024 | 2024–now |
|---|---|---|
| Group unity (mean Agreement Index, non-attached MEPs left out) | 0.89 | 0.92 |
| Country unity | 0.71 | 0.58 |
| MEP votes that break from the group | 6.1% | 5.3% |
| Breaks that follow the national party | 69% | 65% |
| Breaks that follow the country against the party | 7% | 10% |

It holds on final votes only, and with non-attached MEPs put back.

### Q2: coalitions are political, not geographic

A PCA map of MEPs from their migration votes, then k-means coalitions: 2 coalitions in 2019–2024,
3 since 2024 (the EPP forms its own coalition in the middle).

| How often we guess an MEP's coalition right | 2019–2024 | 2024–now |
|---|---|---|
| knowing nothing (biggest coalition) | 78% | 42% |
| knowing the MEP's country | 79% | 49% |
| knowing the MEP's political group | 98% | 97% |

### Q3: the invasion of Ukraine, a temporary convergence

| Mean Agreement Index (2019–2024 term) | 12 months before 24 Feb 2022 | 12 months after |
|---|---|---|
| political groups | 0.89 | 0.91 |
| countries | 0.68 | **0.79** |

For about a year after the invasion, MEPs of the same country voted more alike and fewer broke from
their group (6.3% → 4.6%). It faded by the end of the term. Only 47 votes fall in that year and the
placebo test finds changes at other dates too, so this is a temporary convergence, not a proven effect.

**Poland, the exception:** after the invasion, Polish MEPs broke from their group almost three times
as often (2.4% → 7.0%), mostly on the Asylum Pact. At its final votes the EPP voted 83% in favour,
its Polish MEPs 3%.

### Q4: predicting amendments

All 5,180 amendments since January 2024 (82 on migration). Inputs: who wrote it, author type,
procedure type, term and a migration flag, never vote counts or group positions. Trained on the oldest
70%, tested on the newest 30%.

| Macro F1 on the test set | baseline | decision tree (depth 3) | logistic regression |
|---|---|---|---|
| the amendment passes | 0.45 | **0.76** | 0.72 |
| the amendment passes (migration only) | 0.42 | 0.42 | **0.70** |
| a given group backs it | 0.38 | 0.72 | **0.88** |
| a given group backs it (migration only) | 0.36 | 0.63 | **0.88** |

The decision tree reads: a committee amendment passes; otherwise it passes if the EPP or Renew wrote
it; anything else is rejected.

## Data

Source: [HowTheyVote.eu open data](https://github.com/HowTheyVote/data/releases/latest), release of
12 December 2026: 25,962 roll-call votes and 18.4 million individual MEP votes, in 19 tables.
The tables we use:

| Table | One row is | Used for |
|---|---|---|
| `votes` | a roll call vote (date, title, result, counts, whether it is the final vote) | everything |
| `member_votes` | one MEP on one vote, with their country, group and position on that day | Q1, Q2, Q3 |
| `oeil_subject_votes` | a vote and its official subject code | finding the migration votes |
| `eurovoc_concept_votes` | a vote and its EuroVoc topic label | finding the migration votes |
| `responsible_committee_votes` | a vote and the committee in charge | checking the migration scope |
| `national_parties` | a national party | defections by party, Poland |
| `amendment_authors_votes` | an amendment and who wrote it | Q4 |
| `members`, `countries`, `groups` | an MEP, a country, a group | names on the maps and in the web app |

The raw files are downloaded by `make data` into `data/raw/` and are not stored in this repository
(`member_votes` alone is about 850 MB). From them, `src/` builds the tables in `data/processed/`: the
490 migration votes and every MEP's vote on them, the positions of groups, countries and national
parties on each vote, the defections, and the amendment tables for Q4.

**Migration scope.** A vote is about migration if it has a migration subject code (OEIL), or a
migration EuroVoc concept together with a migration word in its title. This keeps 490 votes
(383 in 2019–2024, 107 since 2024) and leaves out budgets and unrelated reports. The rule lives in
one place, `src/scope.py`, and every analysis uses it. Hand-checked exclusions are in
`data/manual/scope_exclusions.csv`.

**Main conventions**

- Vote coding: FOR = +1, AGAINST = −1, ABSTENTION = 0, absent = missing (never 0).
- The two terms (split on 16 July 2024) have different MEPs and groups, so they are never mixed
  in one matrix or PCA.
- Vote results and amendment authors only exist in the data from January 2024 onward.
- Forecast inputs never include vote counts or group positions, since they are the answer.

The full data model and definitions are in [`docs/PLAN.md`](docs/PLAN.md).

## Methods

**Agreement Index** (Hix, Noury and Roland, 2005). For one vote and one group (or one country), it is 1
when every member present votes the same way and 0 when they split evenly between for, against and
abstain. We average it over votes. Absent MEPs are left out, never counted as abstaining.

**Defections.** An MEP defects when they vote differently from the majority of their group. We then
look at who they sided with: their national party, their country, both, or nobody.

**PCA and k means.** For each term we build a table with one row per MEP and one column per vote.
PCA turns it into a two dimensional map where MEPs who vote alike sit close together. K means then
cuts the map into coalitions, and the silhouette score tells us how many fit best. We compare the
coalitions with groups and countries using the Adjusted Rand Index and a simple "guess the coalition"
score.

**Before and after the invasion.** We compare 6, 12 and 18 months before and after 24 February 2022,
and the whole term, always inside the same Parliament so that the MEPs are the same. 95% confidence
intervals come from a bootstrap that resamples whole legislative texts, because votes on the same text
are not independent. A placebo test repeats the comparison at the start of every quarter to see if
the invasion date really stands out.

**Prediction.** The models only see what is known before the vote. The oldest 70% of amendments train
them and the newest 30% test them, like a real forecast. We report macro F1, which stays fair even
though most amendments are rejected: always guessing "rejected" already gets a high accuracy.

## Limitations

We describe associations, not causes. Parliament votes on different texts at different times, so a
change in cohesion can simply reflect the agenda: the year after the invasion holds only 47 votes on
13 texts. The 2019 and 2024 Parliaments have different MEPs and groups, which is why every event
comparison stays inside one term. Topic labels belong to a whole legislative file, so a few votes may
only partly concern migration. Q4 works on a different population (all 5,180 amendments since 2024)
from Q1 to Q3 (the 490 migration votes), and its 69 migration test amendments come from two
resolutions voted on the same day, far too few to judge migration alone. Finally, roll call votes show
how MEPs voted, not why.

## Repository structure

```
src/                     data pipeline (Python modules, run with python -m src.<name>)
  config.py              shared rules: vote coding, term split, migration codes, events
  download.py            downloads the HowTheyVote release and the country shapes
  scope.py               selects the migration votes
  positions.py           group, country and national party positions, defections
  amendments.py          amendments since 2024 and which groups backed them
  q3_temporal.py         cohesion over time and before/after comparisons
  poster_figures.py      the poster charts at A0 print size
  export_site.py         exports the web app's data to docs/site/data.js
notebooks/
  20_group_vs_country    Q1
  30_blocs_pca           Q2
  40_time_events         Q3
  50_forecast            Q4
data/
  raw/                   downloaded CSVs (not in git)
  processed/             built tables, Parquet (not in git)
  manual/                hand-made inputs (in git)
assets/europe.geojson    country shapes for the maps
docs/                    everything published on GitHub Pages
  index.html, site/      the interactive web app
  story/                 a short interactive presentation that introduces the question
  figures/mechanics/     an interactive explainer of how votes are classified
  poster/                poster charts (a0/) and the final print PDF (rebuilt/)
  PLAN.md                data model and definitions
  POSTER_STORY.md        the story told on the poster
Makefile                 one command per step
requirements.txt         Python dependencies
```

## How to use it

### 1. Install

You need Git and Python 3.14 (64-bit).

```bash
git clone https://github.com/AdrienAlteirac/TermProject2026.git
cd TermProject2026
python3.14 -m venv .venv
.venv/bin/pip install -r requirements.txt     # Windows: .\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 2. Rebuild everything

Run from the repository root with the virtual environment active. Each step rebuilds its outputs
from scratch.

| Step | Command | Output |
|---|---|---|
| Download the data and build all tables (~2 min) | `make data` | `data/raw/`, `data/processed/` |
| Run the four notebooks | `make analysis` | figures in `docs/poster/` |
| Build the poster charts | `make poster` | `docs/poster/a0/*.png` (300 dpi) |
| Export the web app's data | `make site` | `docs/site/data.js` |
| Open the web app | `make app` | http://localhost:8000 |
| Delete the built data | `make clean` | keeps `data/manual/` |

Without `make` (for example on Windows), run the steps of `make data` by hand, in this order:

```bash
python -m src.download
python -m src.scope
python -m src.positions
python -m src.amendments
```

In a notebook, load a table with `pd.read_parquet("../data/processed/mig_votes.parquet")`.

### 3. Open the web app

Run `make app`, or simply open `docs/index.html` in a browser. It is plain HTML, CSS and JavaScript
with no external requests, so it also works offline. It shows the question and the answers, a guided
tour of how the Parliament votes, interactive charts, and all 490 votes; you can pick a country to
highlight its MEPs everywhere.

## Team

- **Adrien Alteirac** ([@AdrienAlteirac](https://github.com/AdrienAlteirac))
- **Hanane Elouchefoune** ([@Elouchefoune-Hanane](https://github.com/Elouchefoune-Hanane))
- **Ali Reza Khorami** ([@khoramism](https://github.com/khoramism))

## Acknowledgements

Vote data: [HowTheyVote.eu](https://howtheyvote.eu). Country shapes: Natural Earth.

Hix, S., Noury, A. and Roland, G. (2005). Power to the parties: cohesion and competition in the
European Parliament, 1979 to 2001. *British Journal of Political Science*, 35(2), 209 to 234.
