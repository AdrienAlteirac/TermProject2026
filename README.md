# Group or country? How MEPs vote on migration

M1 MIAGE 2IS term project (Data Science for Collective Decision Making), 14–18 December 2026.
Team: Adrien, Hanane, Ali.

> **On migration, do Members of the European Parliament vote with their political group or with
> their country, and do crises change that?**

| # | Sub-question | Method |
|---|---|---|
| Q1 | **Group or country?** When an MEP breaks from their group, do they follow their national party or their country? | Defection types per vote |
| Q2 | **Which coalitions form?** Do MEPs cluster by group or by geography? | MEP × vote matrix → PCA → k-means (k chosen by silhouette) |
| Q3 | **Did the Ukraine invasion change it?** (the 2024 election as the second line) | Cohesion over time; before/after 24 Feb 2022 inside term 9 |
| Q4 | **Forecast:** which groups back a migration amendment, and does it pass? | Baseline vs decision tree vs logistic regression, time-based split |

Product: a pipeline anyone can rerun, four analysis notebooks, a forecast notebook, and a web app
(a tour of the Parliament, then interactive charts and every vote). The poster is the main deliverable.

The full spec is [`docs/PLAN.md`](docs/PLAN.md) (data model, shared definitions, roles).
Rules tagged **[PROPOSED]** there still need the team's approval.
The task list with owners and deadlines is [`docs/TASKS.md`](docs/TASKS.md).

## Status

| Phase | What | Owner | Status |
|---|---|---|---|
| 1 | Setup, download, migration scope | A | built; scope rule decided (16 Dec); hand check to do |
| 2 | Shared tables (positions, matrices) | A | done (the Q2 matrices are built inside the Q2 notebook) |
| 3 | Notebooks Q1–Q3 | B | **Q1 done** (`20_group_vs_country`), **Q2 done** (`30_blocs_pca`, Adrien), **Q3 done** (`40_time_events`, Hanane) |
| 4 | Forecast (Q4) | C | **done** (`50_forecast`, all amendments since 2024) |
| 5 | Web app (`docs/index.html`, for GitHub Pages) | C | first version built (17 Dec); Pages not switched on yet |

No result in this repo is final until it comes out of the scripts below. We do not quote numbers
that were not computed from the data.

## Data

Source: [HowTheyVote.eu open data](https://github.com/HowTheyVote/data/releases/latest), one
`.csv.gz` file per table (19 tables in the release of 2026-12-12). The authors call the format
experimental, so we check the real columns against `docs/PLAN.md` after each download.

The two tables that matter most:

- `votes`: one row per roll-call vote (date, title, result, counts, `is_main`).
- `member_votes`: one row per MEP per vote, with the MEP's country, group and position **on that
  day**. About 850 MB uncompressed: never load it whole if you only need migration votes.

A vote is a migration vote if it has a migration OEIL subject, or a migration EuroVoc concept
together with a migration word in its title (rule in `docs/PLAN.md` 2.4 C). The vote `result`, amendment authors and amendment links exist
**only from January 2024 onward**.

`data/raw/` is never committed. `data/raw/DOWNLOADED.txt` records the download date.

## Rules everyone follows

These are the shared definitions; the exact formulas are in `docs/PLAN.md` section 2.4.

- **Vote coding:** FOR = +1, AGAINST = −1, ABSTENTION = 0, DID_NOT_VOTE = **NaN**.
  Absent is not abstention. Never fill it with 0.
- **Two terms, never mixed:** term 9 runs until 2024-07-15, term 10 starts 2024-07-16. Different
  MEPs and different groups, so matrices and PCA are built per term.
- **Cohesion:** Agreement Index per group, country and national party.
- **Migration scope:** one rule, in `src/scope.py`, used by every notebook. Nobody filters
  migration votes their own way.
- **Forecast inputs:** never vote counts or group positions. They are the answer.
- **Amendment direction labels** (restrictive / protective / neutral) are filled in by hand in
  `data/manual/amendment_direction.csv`. Never generated and left unchecked.
- **Known confound:** a change around 2024 may come from new MEPs, not from events. The cleanest
  event test is inside term 9 (before/after Feb 2022).

## Setup

You need Git and Python 3.14 (64-bit).

Windows (PowerShell):

```powershell
git clone https://github.com/<owner>/TermProject2026.git
cd TermProject2026
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Linux / macOS:

```bash
python3.14 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

VS Code picks up `.venv` automatically (`.vscode/settings.json`). If not: `Ctrl+Shift+P` →
**Python: Select Interpreter** → `.venv`. If PowerShell refuses to activate the venv, run
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.

## Run everything

Run from the repo root with the venv active. Each step rebuilds its outputs from scratch.

| Step | Command | Output |
|---|---|---|
| Download + build all tables | `make data` | `data/raw/`, `data/processed/` |
| Run the notebooks (phase 3+) | `make analysis` | figures in `docs/poster/` |
| Export the web app's data | `make site` | `docs/site/data.js` |
| Open the web app | `make app` | http://localhost:8000 |
| Delete built data | `make clean` | keeps `data/manual/` |

Without `make` (Windows), run the same steps by hand, in this order:

```powershell
python -m src.download   # ~1.5 min: 19 tables (~110 MB) + country shapes into data/raw/
python -m src.scope      # ~5 s: migration votes -> data/processed/mig_*.parquet, prints summary
python -m src.positions  # ~5 s: group/country/party positions + defections, prints summary
python -m src.amendments # ~7 s: amendments since 2024 + who backed them (Q4)
```

Notebooks run with the `python` of the active venv: activate it first, or the kernel will
not find pandas/pyarrow.

| Script | Reads | Writes |
|---|---|---|
| `src/config.py` | – | shared rules: vote coding, term split, migration codes, events |
| `src/download.py` | GitHub release | `data/raw/*.csv.gz`, `data/raw/DOWNLOADED.txt` |
| `src/scope.py` | `data/raw/`, `data/manual/scope_exclusions.csv` | `mig_votes.parquet`, `mig_member_votes.parquet` |
| `src/positions.py` | `mig_member_votes.parquet`, `national_parties` | `group_positions`, `country_positions`, `party_positions`, `defections` (.parquet) |
| `src/amendments.py` | `votes`, `amendment_authors_votes`, `member_votes` | `amendments`, `amendment_group_support` (.parquet) |
| `src/poster_figures.py` (`make poster`) | the tables above | the 8 A0 poster charts, `docs/poster/a0/*.png` (300 dpi, 14.6 in wide, 22-30 pt text) |
| `notebooks/20_group_vs_country.ipynb` | the tables above, country shapes | Q1 figures `docs/poster/q1_*.png` (incl. a map of Europe) |
| `notebooks/30_blocs_pca.ipynb` | `mig_votes`, `mig_member_votes`, `members` | Q2 figures `docs/poster/q2_*.png`, `q2_matrix_t*`, `q2_map_t*` |

Load a table in a notebook: `pd.read_parquet("../data/processed/mig_votes.parquet")`.

## Phase 1 results (release 2026-12-12, downloaded 15 Dec)

- 25,962 votes and 18,417,130 MEP votes in the full dataset.
- The first rule (OEIL **or** EuroVoc) kept 1,117 votes, too many: EuroVoc alone let in
  whole budgets (127 votes on the 2026 budget), defence reports and human-rights resolutions.
- The rule we use (16 Dec): OEIL, or EuroVoc with a title word. It selects **490** migration
  votes: 93 main, 82 amendment, **383 in term 9** and **107 in term 10**, no budget votes.
- All key votes (Asylum Pact 2024-04-10, safe third country, safe countries of origin, Return
  Regulation) are in scope.
- Absent MEPs: 7.2% of MEP votes in term 9, 15.2% in term 10.

## Q1 results: group or country? (16 Dec)

On migration, MEPs vote with their **political group, not their country**.

| | 2019–2024 | 2024–now |
|---|---|---|
| Group unity (mean Agreement Index, NI left out) | 0.89 | 0.92 |
| Country unity | 0.71 | 0.58 |
| MEP votes that break from the group | 6.1% | 5.3% |
| Breaks that follow the national party | 69% | 65% |
| Breaks that follow the country against the party | 7% | 10% |

It holds on main votes only and with non-attached MEPs put back (notebook, section 5).
Two data fixes in `src/config.py`: "Independent" pseudo-parties count as no party, and the
old code `GUE_NGL_1995_0` (1 vote) is merged into The Left.

## Q2 results: voting coalitions (Adrien, 16 Dec)

A PCA map of MEPs from their migration votes, then k-means coalitions (number of coalitions chosen by
silhouette): 2 coalitions in 2019–2024, 3 since 2024 (the EPP forms its own coalition in the middle).

| How often we guess an MEP's coalition right (NI left out) | 2019–2024 | 2024–now |
|---|---|---|
| knowing nothing (biggest coalition) | 78% | 42% |
| knowing the MEP's country | 79% | 49% |
| knowing the MEP's political group | 98% | 97% |

Same answer as Q1: coalitions follow political groups, not countries.

## Q3 results: the Ukraine invasion (Hanane, 16 Dec)

Inside the same Parliament (term 9), before vs after 24 Feb 2022:

| Mean Agreement Index | 12 months before | 12 months after | whole term: before → after |
|---|---|---|---|
| political groups | 0.89 | 0.91 | 0.89 → 0.90 |
| countries | 0.68 | **0.79** | 0.72 → 0.70 |

For about a year after the invasion, MEPs of the same country voted more alike, and fewer broke from
their group (6.3% → 4.6%). Groups did not move. It faded by the end of the term, and after the 2024
election countries are more divided than ever (0.58). Only 47 votes on 13 texts fall in the year after,
and the placebo test finds clear changes at other dates too: a temporary convergence, not a proven effect.

**Poland, the exception:** after the invasion Polish MEPs left their group almost three times as often
(2.4% → 7.0%; others 6.4% → 6.2%), mostly on the Asylum Pact: at its final votes the EPP voted 83% FOR,
its Polish MEPs 3%. The poster story built on this: [`docs/POSTER_STORY.md`](docs/POSTER_STORY.md).

## Q4 results: predicting amendments (17 Dec)

All 5,180 amendments since January 2024 (only 82 are on migration). Inputs: who wrote it, author type,
procedure type, term, migration flag; never vote counts or group positions. Trained on the oldest 70%,
tested on the newest 30% (from 28 Apr 2026).

| Macro F1 on the test set | baseline | decision tree (depth 3) | logistic regression |
|---|---|---|---|
| (a) the amendment passes | 0.45 | **0.76** | 0.72 |
| (a) migration amendments only (69) | 0.42 | 0.42 | **0.70** |
| (b) a group backs it | 0.38 | 0.72 | **0.88** |
| (b) migration amendments only (552 rows) | 0.36 | 0.63 | **0.88** |

The tree: a committee amendment passes; otherwise it passes if the EPP or Renew wrote it; anything
else is rejected.

## Web app (17 Dec)

`docs/index.html` is a static page, made to be served by GitHub Pages. It replaces the Streamlit
dashboard of the first plan, because GitHub Pages cannot run Python.

- **What it shows:** the question and its short answer on the first screen, then a scroll-through tour
  that follows Hanane's storytelling deck with real data (map, law-making, hemicycle of real seats, an
  MEP's three loyalties, "now you vote" on the Asylum Pact, Poland), the four answers, and five parts
  to explore: groups or countries, the voting map, before and after the invasion of Ukraine,
  amendments by author, and the 490 votes sorted by text.
- **Your country:** the visitor picks a country once (list or map) and every chart shows its MEPs in gold.
- **Plain numbers:** the page says "94 of 100 MEPs vote the same way" instead of an Agreement Index of
  0.92. It is an exact conversion, not an estimate: share = (2 × index + 1) ÷ 3 (`same()` in `app.js`).
- **The 2-minute talk:** Hanane's presentation is kept as it is in `docs/story/` (clicker, auto mode,
  speaker notes), linked from the menu. Its MEPs and votes are illustrative; the app's are real.
- **One look:** same colours and fonts as the deck. Fonts and the map are bundled in `docs/site/`,
  so the page works without internet.
- **Where its numbers come from:** `python -m src.export_site` writes `docs/site/data.js` from the
  same tables as the notebooks (run `make data` and `make analysis` first). The page only draws them.
- **Code:** `docs/site/app.js` (plain JavaScript and SVG, no library) and `docs/site/style.css`.
- **Open it:** `make app`, or double-click `docs/index.html`.
- **Publish it (repo owner):** Settings → Pages → Deploy from a branch → `main`, folder `/docs`.
  The repo is private: Pages on a private repo needs a paid GitHub plan, otherwise the repo must be
  public. The published page is public in both cases.

## Repository layout (target, see `docs/PLAN.md` section 3)

```
docs/PLAN.md          the spec
docs/TASKS.md         who does what, by when
docs/poster/          poster figures (PNG, 300 dpi)
src/                  config.py, download.py, scope.py, positions.py, amendments.py, q3_temporal.py
notebooks/            10_eda, 20_group_vs_country, 30_blocs_pca, 40_time_events, 50_forecast
docs/index.html       the web app (docs/site/: app.js, style.css, data.js)
data/raw/             HowTheyVote CSVs (not in git)
data/processed/       built tables (not in git)
data/manual/          hand-made labels and scope exclusions (in git)
```

## Deadlines

- **Thu 17 Dec, 14:00:** figures frozen.
- **Thu 17 Dec, night (before Fri 08:00):** poster uploaded.
- **Fri 18 Dec:** poster session, room MS 105. About 6 minutes of speech shared by all three, then
  questions. No slides. The poster must stand on its own.

## Working together

- `git pull` before you start. Small commits with clear messages.
- Never commit data files. `.gitignore` blocks them (except `data/manual/`).
- Every figure on the poster must come from a script or notebook in this repo.
