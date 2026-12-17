# PLAN: Group or country? How MEPs vote on migration

Draft of 15 Dec 2026. Two kinds of statements in this file:

- **[CHECKED]**: seen in the real data (HowTheyVote release `2026-12-12`, checked 15 Dec).
- **[PROPOSED]**: a choice we make. The team approves or changes it **before** code uses it.
  Once approved, remove the tag. Every proposed rule has one place in the code where it lives.

Anything not tagged is project logistics or a direct consequence of the question.

---

## 1. Question

> **On migration, do Members of the European Parliament vote with their political group or with
> their country, and do crises change that?**

| # | Sub-question | Answered by |
|---|---|---|
| Q1 | Group or country? When MEPs break from their group, do they follow their national party or their country? | `20_group_vs_country` |
| Q2 | Which coalitions form? Do MEPs cluster by group or by geography? | `30_blocs_pca` |
| Q3 | Did the Ukraine invasion (Feb 2022) change it? The 2024 election is shown as the second line | `40_time_events` |
| Q4 | Forecast: which groups back a migration amendment, and does it pass? | `50_forecast` |

Explain first, predict second: Q1–Q3 are the core, Q4 is a bonus built on them.

---

## 2. Data

### 2.1 Source tables [CHECKED]

Release `2026-12-12`, 19 tables, one `.csv.gz` each (also bundled as `export.zip`).
Votes run from 2019-07-15 to 2026-11-26: 25,962 votes, of which 2,578 have `is_main = True`.

| Table | Columns | Notes |
|---|---|---|
| `votes` | id, timestamp, display_title, reference, description, amendment_subject, amendment_number, is_main, procedure_reference, procedure_title, procedure_type, procedure_stage, majority_type, count_for, count_against, count_abstention, count_did_not_vote, result, texts_adopted_reference | `result` (ADOPTED / REJECTED) and `procedure_stage` are filled **only from Jan 2024**. Some text fields contain line breaks: read with a real CSV parser. |
| `member_votes` | vote_id, member_id, position, country_code, group_code, group_short_label, national_party_id, national_party_short_label | Country, group and party **on the day of the vote**. `position` ∈ FOR, AGAINST, ABSTENTION, DID_NOT_VOTE. ~850 MB uncompressed. |
| `members` | id, first_name, last_name, country_code, date_of_birth, email, facebook, twitter | We keep only id, names, country. |
| `countries` | code, iso_alpha_2, label | 3-letter code (e.g. LUX), includes GBR (term 9). |
| `groups` | code, official_label, label, short_label | 11 codes: EPP, SD, RENEW, GREEN_EFA, GUE_NGL, ECR, ID, PFE, ESN, NI, GUE_NGL_1995_0. |
| `group_memberships` | member_id, group_code, term, start_date, end_date | |
| `national_parties` | id, label, short_label, start_date, end_date, country_code | |
| `national_party_memberships` | member_id, national_party_id, start_date, end_date | |
| `oeil_subjects` | code, label | e.g. `7.10.08` Migration policy |
| `oeil_subject_votes` | vote_id, oeil_subject_code | |
| `eurovoc_concepts` | id, label | ids are numbers or `c_…` strings: read as text |
| `eurovoc_concept_votes` | vote_id, eurovoc_concept_id | |
| `committees` | code, label, abbreviation | LIBE = Civil Liberties, Justice and Home Affairs |
| `responsible_committee_votes` | vote_id, committee_code | |
| `geo_areas` | code, label, iso_alpha_2 | |
| `geo_area_votes` | vote_id, geo_area_code | |
| `amendment_authors_votes` | vote_id, author_type, group_code, committee_code | From 2024-01-15 only. author_type ∈ GROUP, ORIGINAL_TEXT, COMMITTEE, MEMBERS, RAPPORTEUR, ORALLY. One vote can have several authors. |
| `amendment_urls` | vote_id, amendment_number, url | From 2024-01-16 only. Links to amendment PDFs. |
| `groups_required_for_majority` | vote_id, group_codes | From 2024-01-16 only. `group_codes` like `EPP+GREEN_EFA`. Derived from the result: **never a forecast input**. |

**Phase 1 check (15 Dec, `src/download.py`, release `2026-12-12`):** all 19 tables and all
columns match this table, no difference. Rows per table: votes 25,962; member_votes 18,417,130;
members 1,280; groups 11; countries 28; national_parties 530; national_party_memberships 1,875;
group_memberships 1,923; oeil_subjects 379; oeil_subject_votes 49,045; eurovoc_concepts 2,625;
eurovoc_concept_votes 163,212; committees 28; responsible_committee_votes 19,169; geo_areas 172;
geo_area_votes 9,781; amendment_authors_votes 7,755; amendment_urls 4,038;
groups_required_for_majority 29,304.
Other facts found while building: some timestamps have fractions of a second (parse as ISO 8601);
`amendment_number` holds numbers ("12", "13D", "1= 11=") but also "§" (vote on a paragraph).

### 2.2 Our tables

All written to `data/processed/` as Parquet, rebuilt by `make data` (phase 1–2) or `make analysis`
(phase 3–4). Hand-made files live in `data/manual/` and are committed.

| # | Table | One row per | Built by | Key columns |
|---|---|---|---|---|
| 1 | `mig_votes` | migration vote | `src/scope.py` | vote_id, timestamp, term, year, display_title, procedure_reference, procedure_title, is_main, is_amendment, amendment_number, amendment_subject, result, count_* (EDA only), n_oeil, n_eurovoc, match_oeil, match_eurovoc, match_libe, match_title, scope_score |
| 2 | `mig_member_votes` | MEP × migration vote | `src/scope.py` | vote_id, member_id, position, value, term, country_code, group_code, group_short_label, national_party_id, national_party_short_label |
| 3 | `group_positions` | group × vote | `src/positions.py` | vote_id, group_code, n_for, n_against, n_abst, n_absent, n_present, position, ai |
| 4 | `country_positions` | country × vote | `src/positions.py` | same, with country_code |
| 5 | `party_positions` | national party × vote | `src/positions.py` | same, with national_party_id |
| 6 | `matrix_t9` | MEP (term 9) | `src/matrix.py` | member_id, then one column per vote: +1 / −1 / 0 / NaN |
| 7 | `matrix_t10` | MEP (term 10) | `src/matrix.py` | same |
| 8 | `defections` | MEP × vote where the MEP left their group | `20_group_vs_country` | vote_id, member_id, group_code, country_code, defection_type |
| 9 | `mep_map` | MEP × term | `30_blocs_pca` | member_id, term, pc1, pc2, cluster, group_code, country_code |
| 10 | `amendments` | migration amendment vote, 2024+ | `src/amendments.py` | vote_id, timestamp, amendment_number, amendment_subject, author_types, author_groups, url, result |
| 11 | `amendment_direction` | same | **people**, `data/manual/amendment_direction.csv` | vote_id, direction, labelled_by, note |

### 2.3 Flow

```
HowTheyVote release ──download.py──▶ data/raw/*.csv.gz
                                         │
                                   scope.py (2.4 C)
                                         ▼
                         mig_votes, mig_member_votes
                          │                     │
                   positions.py             matrix.py
                          ▼                     ▼
       group/country/party_positions     matrix_t9, matrix_t10
                │        │                      │
              Q1 (20)  Q3 (40)               Q2 (30)
                                                  
       amendments.py ──▶ amendments + data/manual/amendment_direction.csv ──▶ Q4 (50)

       all of the above ──▶ export_site.py ──▶ docs/index.html (web app)  and  docs/poster/*.png
```

### 2.4 Shared definitions

Every notebook imports these from `src/`. Nobody re-implements them.

**A. Vote coding** [CHECKED values, rule fixed by the course]
FOR = +1, AGAINST = −1, ABSTENTION = 0, DID_NOT_VOTE = **NaN**.
Absent is not abstention: NaN is never replaced by 0 in any count, average or index.

**B. Terms** [CHECKED dates]
Term 9: votes before 2024-07-16. Term 10: votes from 2024-07-16. Derived from `votes.timestamp`.
MEPs and groups differ between terms (ID existed in term 9; PFE and ESN in term 10), so matrices,
PCA and clustering are always built **per term**.

**B2. Amendment vote** [PROPOSED] — lives in `src/scope.py`
`is_amendment` = not a main vote, and `amendment_number` contains a digit. A "§" alone is a vote
on a paragraph of the text, not an amendment, so it is not counted.

**C. Migration scope** [DECIDED 16 Dec, issue #2] — lives in `src/scope.py`

A vote is a migration vote if it has a migration **OEIL subject**, **or** a migration
**EuroVoc concept together with** a migration word in its title. The lists:

1. **OEIL subject** is one of [CHECKED codes]:
   `7.10` Free movement and integration of third-country nationals,
   `7.10.04` External borders crossing and controls, visas,
   `7.10.06` Asylum, refugees, displaced persons; AMIF,
   `7.10.08` Migration policy.
   Excluded on purpose: `7.10.02` Schengen (mostly internal free movement),
   `7.30.30.02` trafficking (mostly not migration), `6.50` humanitarian aid.
2. **EuroVoc concept** is one of [CHECKED ids]:
   1302 immigration, 1462 integration of migrants, 185 migration control, 1909 migration,
   1911 return migration, 1913 forced migration, 1915 illegal migration, 2509 migration policy,
   259 migratory movement, 2867 political asylum, 2986 refugee, 2991 political refugee,
   3320 migrant, 447958 European Union Agency for Asylum, 5540 border control, 5597 right of
   asylum, 5649 external border of the EU, 6541 EU migration policy, 8439 Frontex,
   c_ff638149 asylum seeker, c_0894af6b internally displaced person.
   Excluded on purpose: occupational / rural migration, migrant worker (labour mobility),
   Schengen, visa policy, aid to refugees, cross-border cooperation.

`match_title` = the title contains migr, asyl, refug, border, return, frontex, visa
(case-insensitive). It only counts together with EuroVoc. `match_libe` (responsible committee
is LIBE) is recorded but never selects a vote.

`scope_score` = number of matched OEIL codes + matched EuroVoc concepts + match_libe + match_title.
The 30 matched **titles** with the lowest score are printed for a hand check (one title often
has many amendment votes). Votes we reject by hand go into `data/manual/scope_exclusions.csv`
(vote_id, reason), which `scope.py` applies last.

**Why EuroVoc needs a title word (phase 1 check, 15 Dec).** With "OEIL or EuroVoc" we got 1,117 votes (146 titles). 749 of them are selected by EuroVoc alone, and the hand check shows
these are mostly not about migration: the 2026 budget (126 votes), CSDP annual reports (65),
the 2020 budget (36), reports on Türkiye (30), human-rights resolutions. 37 titles (503 votes)
have only one signal. Every key vote (Asylum Pact 2024-04-10, safe third country, safe countries
of origin, Return Regulation) is caught by OEIL. Options we compared, with real counts:

| Rule | Votes | Main | Amendment | Term 9 | Term 10 | Titles |
|---|---|---|---|---|---|---|
| current: OEIL or EuroVoc | 1,117 | 134 | 374 | 729 | 388 | 146 |
| A: OEIL, or EuroVoc together with LIBE or a title word | 523 | 97 | 106 | 416 | 107 | 103 |
| B: OEIL only | 368 | 77 | 62 | 280 | 88 | 86 |
| C: any 2 of the 4 signals | 500 | 95 | 102 | 393 | 107 | 101 |
| **chosen: OEIL, or EuroVoc together with a title word** | **490** | **93** | **82** | **383** | **107** | **99** |

The team chose the last rule (Adrien's, already used in his Q2 code): 0 budget votes left.
The 30 least likely titles still need the hand check.

**D. Positions** [BUILT 16 Dec] — lives in `src/positions.py`
For one unit (group, country or national party) on one vote, using present members only
(FOR, AGAINST, ABSTENTION):

- `position` = the most common choice. A tie → no position (NaN).
- Units with fewer than 2 present members get no position and no index.

**E. Agreement Index** [standard formula, Hix, Noury & Roland 2005]

```
AI = (max(Y, N, A) − ½ · (Y + N + A − max(Y, N, A))) / (Y + N + A)
```

Y, N, A = number of present members voting FOR, AGAINST, ABSTENTION. Absent members are left out.
AI = 1: everyone voted the same. AI = 0: perfectly split three ways. Averages over votes are plain
means, one vote = one observation [PROPOSED].

**F. Defection** [BUILT 16 Dec] — lives in `src/positions.py`, used by Q1
An MEP **defects** on a vote when they were present, their group has a position, and their
position differs from it (voting ABSTENTION while the group votes FOR counts).

Each defection gets one type, comparing the MEP with the **other** present members of their
national party and of their country (the MEP is left out, so a party is not "followed" just
because the MEP voted):

| Type | Meaning |
|---|---|
| `party_and_country` | same as both the rest of their national party and the rest of their country |
| `party_only` | same as the rest of their national party, not their country |
| `country_only` | same as the rest of their country, not their national party |
| `alone` | neither |
| `no_party_peer` | no other present member of their party, and not with their country |

Three choices made while building it (16 Dec, `src/config.py`):
- Non-attached MEPs (NI) have no group line: they are left out of group AI and of defections
  (they still count in their country). The notebook shows the result with NI put back.
- In `national_parties`, the independents of one country share one id ("Independent"). They
  are treated as having no party, so they fall in `no_party_peer`.
- A tie inside the rest of the party is not `no_party_peer` (there were colleagues): it is
  `country_only` or `alone`.

Main Q1 number: share of defections in each type. Plus the classic comparison: mean AI of groups
vs mean AI of countries on migration votes.

**G. Events** [DECIDED 16 Dec: only two events, to keep one story]

| Date | Event | Source of the date |
|---|---|---|
| 2022-02-24 | Russia invades Ukraine | public fact |
| 2024-06-09 | EU election (last day of voting) | public fact |
| 2024-07-16 | Term 10 starts | dataset, B above |

The 2015 refugee crisis is **not** in the data (it starts in July 2019).

**H. Confound** (must appear on the poster)
A change between term 9 and term 10 can come from new MEPs and new groups, not from events.
The cleanest event test is therefore **inside term 9**: before vs after 2022-02-24, same MEPs.

---

## 3. Repository structure

```
README.md                 how to rerun everything
Makefile                  make data / make analysis / make site / make app
requirements.txt
docs/
  PLAN.md                 this file
  TASKS.md                who does what, by when
  poster/                 poster figures, PNG 300 dpi
src/
  config.py               paths, term dates, migration codes, events (one place)
  download.py             release → data/raw/, row counts, DOWNLOADED.txt
  scope.py                mig_votes, mig_member_votes
  positions.py            group/country/party positions, Agreement Index, defection types
  matrix.py               matrix_t9, matrix_t10
  amendments.py           amendments table + empty labelling sheet
notebooks/
  10_eda.ipynb
  20_group_vs_country.ipynb
  30_blocs_pca.ipynb
  40_time_events.ipynb
  50_forecast.ipynb
docs/index.html           the web app, served by GitHub Pages
docs/site/                app.js, style.css, data.js (written by src/export_site.py)
data/
  raw/                    not in git
  processed/              not in git
  manual/                 in git: amendment_direction.csv, scope_exclusions.csv
```

`preprocessing.py` (Monday draft) is removed in phase 1 once `src/` replaces it.

---

## 4. Analysis plan

Each notebook: load from `data/processed/`, no copy of shared logic, ends with 1–2 figures in
`docs/poster/` (PNG, 300 dpi) and **one sentence of conclusion** written from the numbers.

**10_eda**
Migration votes per year and per term, main vs amendment votes, turnout (share of absent),
how many votes come from each scope signal (OEIL / EuroVoc / both).

**20_group_vs_country (Q1)**
1. Mean AI of groups vs mean AI of countries, per term.
2. Defection rate per group.
3. Defection types (2.4 F): share of each, per group and per country.
Figure: stacked bar of defection types per group; Europe map of how often each country's MEPs
leave their group.

**30_blocs_pca (Q2)** [PROPOSED details]
1. Per term, keep MEPs present in at least 50% of that term's migration votes.
2. Fill the remaining NaN with the **vote's mean** (not 0, and not the group's mean, which would
   leak the group into the test). Explained on the poster as a limitation.
3. PCA, 2 components; report explained variance.
4. k-means on the 2 PCA coordinates, k from 2 to 8, choose k with the best silhouette score.
5. Compare clusters with groups and with countries using the Adjusted Rand Index (ARI):
   higher ARI with groups → coalitions follow groups; higher with countries → geography.
Figure: MEP map coloured by group, one panel per term.

**40_time_events (Q3)** [BUILT 16 Dec, from Hanane's work]
1. Group AI and country AI per half-year (one vote = one observation), with the two event lines.
2. Inside term 9: before vs after 2022-02-24 for windows of 6, 12, 18 months and the whole term;
   95% bootstrap intervals resampling whole texts (`src/q3_temporal.py`).
3. Checks: which texts are voted, placebo test at every quarter of term 9, break rate (Q1).
Result: country AI 0.68 → 0.79 in the 12 months after, groups stable (~0.9); gone over the whole
term (0.72 → 0.70). Described as a temporary convergence, not as caused by the invasion.
Figures: `q3_timeline.png`, `q3_ukraine_before_after.png`.

**50_forecast (Q4)** [APPROVED and BUILT 17 Dec: results in README and the notebook]

*Data check (release 2026-12-12).* Authors and results exist only from 2024-01-15. Migration-only
gives **82 amendment votes** (22 adopted), and **69 of them come from two resolutions voted on
17 Sept 2026** (Ceuta hybrid attacks: 55, narco-trafficking: 14). Too few, and too concentrated, to
train and test a model on. **All topics** since 2024-01-15 give **4,534 amendment votes with a group
author** (15.1% adopted), 78 of them on migration.

- Data: all amendment votes since 2024-01-15 with a group author (`amendment_authors_votes`);
  a `migration` flag marks our 490-vote scope.
- Targets: (a) `adopted` (result = ADOPTED); (b) per group, `group_supports` (that group's
  position = FOR), one row per amendment × group.
- Inputs: author group(s), number of author groups, author type, term, `migration` flag; for (b)
  also the voting group and "voting group = author group". **Never**: vote counts, group positions,
  `groups_required_for_majority`, `result` — they are the answer.
- Split by time: oldest 70% train, newest 30% test (the test starts 2026-04-28 and holds 65 of
  the migration amendments). No random split.
- Models: majority-class baseline, decision tree (max depth 3), logistic regression.
- Metrics: accuracy **and** macro F1 on the test set, overall and on the migration amendments.
  The baseline wins accuracy (85.7%: "always rejected"), so macro F1 is the fair score.
- First check (not final): a depth-3 tree on author groups + term + migration flag gives macro F1
  0.68 vs 0.46 for the baseline (accuracy 0.81 vs 0.86); on the 65 migration test amendments,
  macro F1 0.71.
- Direction labels: not a model input (they cannot be made for 4,534 amendments). Optional: the team
  labels the 82 migration amendments by hand for one descriptive chart.
- Poster (2–3 charts): (1) adoption rate by author group, term 9 vs term 10; (2) the decision tree;
  (3) scores vs baseline, overall and migration-only.

**Direction labels** [OPTIONAL, see Q4: descriptive only]
- `restrictive`: makes entry, stay or asylum harder, or adds control, detention or returns.
- `protective`: adds rights, safeguards, reception or legal routes.
- `neutral`: technical, budgetary or procedural, or unclear.
AI may suggest a label in a separate `suggested_direction` column; a person fills `direction` and
`labelled_by`. Unclear cases go to the team, with a `note`.

---

## 5. Roles

| Role | Owns | Hands over |
|---|---|---|
| **A** data pipeline (critical path) | `src/`, Makefile, README, poster layout | tables of 2.2 #1–7 by Tue night |
| **B** analysis | notebooks 10–40 (Q1–Q3) | poster figures and conclusions, Thu 14:00 |
| **C** forecast + product | `amendments.py`, labels, notebook 50, `app/app.py` | forecast figure, working dashboard, Thu |

Group lead: [to assign]. The lead runs the morning report to the professor (done / blocking).
Names per role: see `docs/TASKS.md`.

---

## 6. Schedule

| Day | Goal |
|---|---|
| Mon 14 | Organisation, dataset, ideas |
| Tue 15 | Pitch the problematic. Phase 1–2: data ready, migration count known |
| Wed 16 | Phase 3 notebooks; phase 4 labelling starts |
| Thu 17 | Forecast + dashboard. **14:00 figures frozen.** Poster written. **Upload before Fri 08:00** |
| Fri 18 | Poster session, MS 105: ~6 min speech shared by all three, then questions |

---

## 7. Poster outline

1. Title, question, names, course.
2. Dataset: HowTheyVote.eu, what one row means, migration scope and its size.
3. Process: actors → mechanism → recorded data → our pipeline (flow of 2.3).
4. Q1 figure + one sentence. 5. Q2 figure + one sentence. 6. Q3 figure + one sentence.
7. Q4: the tree and its scores against the baseline.
8. Conclusion, limits (absent ≠ abstention, 2024 confound, scope rule, labels), how to rerun.
