# Tasks

Owners: **A** = data pipeline, README, poster layout (critical path).
**B** = Q1–Q3 analysis. **C** = direction labels, forecast, dashboard.

| Role | Name |
|---|---|
| A | _to assign_ |
| B | _to assign_ |
| C | _to assign_ |
| Group lead | _to assign_ |

Each phase ends with a check: show the results, agree, then move on.
"Done when" is what we show at the next morning meeting.

## Tuesday 15 Dec: decisions and data

- [ ] Assign A, B, C and the group lead (everyone)
- [x] Draft `docs/PLAN.md` from the real data
- [ ] Approve or change every **[PROPOSED]** rule in PLAN.md (everyone, before phase 1 code):
  migration scope (2.4 C), positions (D), defection types (F), events (G), PCA details,
  forecast setup, direction label definitions
- [ ] Pitch the problematic to the teacher (everyone)

### Phase 1: setup and data (A) — critical path, nothing else can start without it

- [x] Repo structure from PLAN.md section 3, `.gitignore`, `requirements.txt`, `Makefile`
  (add `nbconvert` so `make analysis` can run the notebooks)
- [x] `src/download.py`: all tables into `data/raw/`, row count per table, `DOWNLOADED.txt`
- [x] Compare real columns with PLAN.md section 2.1, list every difference, update PLAN.md
- [x] `src/scope.py`: migration rule (PLAN.md 2.4) → `mig_votes`, `mig_member_votes`
- [x] Print: total migration votes, main votes, votes per term, votes per year
- [x] Decide the scope rule: OEIL, or EuroVoc with a title word (16 Dec, issue #2)
- [ ] Hand-check the 30 matched titles least likely to be about migration (A + B);
  rejected ones go to `data/manual/scope_exclusions.csv`

Done when: we know the real number of migration votes and the false positives are removed.

### Phase 2: shared tables (A)

- [x] `src/positions.py`: `group_positions`, `country_positions`, `party_positions` with Agreement Index, plus `defections`
- [x] MEP × vote matrices (+1 / −1 / 0 / NaN): built inside `30_blocs_pca` (`q2_matrix_t9`, `q2_matrix_t10`), only Q2 uses them
- [x] `make data` rebuilds everything from an empty `data/` folder (checked 16 Dec: 1.5 min)

Done when: B and C can load every table with one line and nothing is computed twice.

## Wednesday 16 Dec: analysis

### Phase 3: notebooks Q1–Q3 (B)

Each notebook ends with 1–2 key figures saved to `docs/poster/` (PNG, 300 dpi) and one sentence
of conclusion.

- [ ] `10_eda`: what is in the migration data (votes per year, per term, main vs amendments)
- [x] `20_group_vs_country`: defection types (Q1), 3 figures in `docs/poster/q1_*.png` (one is a map of Europe)
- [x] `30_blocs_pca`: PCA + k-means, k chosen by silhouette, one plot per term (Q2, Adrien)
- [x] `40_time_events`: cohesion over time, Ukraine invasion + 2024 election only, before/after Feb 2022 in term 9 (Q3, Hanane)

### Phase 4: forecast (C)

- [x] `src/amendments.py`: all amendments since 2024 with authors (5,180) + group backing (40,359 rows)
- [x] `50_forecast`: baseline vs decision tree (depth 3) vs logistic regression, time-based
  split, accuracy + macro F1, overall and migration-only. Inputs never include vote counts or group positions.
- [ ] (optional, dropped from the model) direction labels for the 82 migration amendments

## Thursday 17 Dec: product and poster

### Phase 5: dashboard (C)

- [x] Web app instead of Streamlit (GitHub Pages cannot run Python): `docs/index.html`, data from
  `src/export_site.py`. Tour of the Parliament, unity, coalitions map, Ukraine timeline + country
  picker, amendment predictor, all 490 votes
- [x] Repo owner switches on GitHub Pages: https://adrienalteirac.github.io/TermProject2026/
- [x] Tour of the web app merged with Hanane's storytelling deck (kept as it is in `docs/story/`)

### Poster (A lead, everyone writes)

- [ ] Update the poster mock-up to the new problematic (it still shows Bridge Finder)
- [ ] Sections: question, dataset, process, Q1–Q4 figures, conclusion, limits, names
- [ ] State the 2024 confound (new MEPs vs events) and the forecast assumptions
- [ ] **14:00: figures frozen**
- [ ] **Night, before Fri 08:00: poster uploaded**
- [ ] README: a stranger can rerun everything from it

## Friday 18 Dec: poster session (MS 105)

- [ ] Rehearse the ~6 min speech with handovers (each person presents their part)
- [ ] Each person can explain every step of their scripts

## Open risks

- Migration vote count unknown until phase 1 runs. Everything depends on it.
- Direction labels take time; if they are not done by Thursday morning, Q4 shrinks to what is labelled.
- `make` is not installed on Windows by default: keep plain `python` commands in the README.
