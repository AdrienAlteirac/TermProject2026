# Data and methods

The exact rules behind every number of the project: which data we use, how we choose the migration
votes, and how each measure is computed. For the results and how to run the code, see the
[README](../README.md).

- [1. Source data](#1-source-data)
- [2. Tables we build](#2-tables-we-build)
- [3. Rules](#3-rules): A vote coding · B terms · C migration votes · D positions · E Agreement Index · F breaks from the group
- [4. The four analyses](#4-the-four-analyses)

## 1. Source data

[HowTheyVote.eu](https://howtheyvote.eu), release `2026-12-12`: 19 tables, one `.csv.gz` each. The
release is fixed in `src/config.py`, because a new one comes out every week. Votes run from
15 July 2019 to 26 November 2026: 25,962 roll-call votes (2,578 of them final votes) and 18,417,130 rows of
individual votes.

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

Two details that matter when reading the files: some timestamps have fractions of a second (parse them as
ISO 8601), and `amendment_number` holds numbers ("12", "13D", "1= 11=") but also "§", a vote on a paragraph.

Country borders: Natural Earth (downloaded) and `assets/europe.geojson` (in the repository).

## 2. Tables we build

Written to `data/processed/` as Parquet. "AI" is the Agreement Index (rule E).

| Table | One row per | Built by |
|---|---|---|
| `mig_votes` | migration vote (490) | `src/scope.py` |
| `mig_member_votes` | MEP × migration vote | `src/scope.py` |
| `group_positions`, `country_positions`, `party_positions` | group, country or national party × vote: counts, position, AI | `src/positions.py` |
| `defections` | MEP × vote where the MEP broke from their group | `src/positions.py` |
| `amendments` | amendment since January 2024, all topics (5,180) | `src/amendments.py` |
| `amendment_group_support` | amendment × political group: did the group back it? | `src/amendments.py` |
| `q2_meps_t9`, `q2_meps_t10` | MEP on the map, one table per term | `30_blocs_pca` |
| `q2_matrix_t9`, `q2_matrix_t10` | MEP, one column per vote | `30_blocs_pca` |
| `q2_map_t9`, `q2_map_t10` | MEP: place on the map and coalition | `30_blocs_pca` |
| `q4_scores` | model × target × test set | `50_forecast` |

```
HowTheyVote release
   │ download.py
data/raw/
   │ scope.py ─────────► mig_votes, mig_member_votes
   │                        │ positions.py
   │                        ▼
   │                     positions, defections ──► notebooks 20 (Q1), 30 (Q2), 40 (Q3)
   │ amendments.py
   └───────────────────► amendments, support ────► notebook 50 (Q4)
                                                      │
                         export_site.py ◄─────────────┤
                         poster_figures.py ◄──────────┘
```

## 3. Rules

Each rule is written once in the code. The notebooks import it and never redo it.

### A. Vote coding

FOR = +1, AGAINST = −1, ABSTENTION = 0, absent (DID_NOT_VOTE) = missing. **Absent is not abstaining**: a missing
value is never replaced by 0 in a count, an average or an index.

### B. Terms

Votes before 16 July 2024 belong to the 9th Parliament (2019–2024), the others to the 10th. MEPs and groups
differ (ID only in the 9th, PfE and ESN only in the 10th), so tables, maps and coalitions are always built
per term. A change between the two can come from new MEPs, not from events: the clean test of an event is
**inside** one term.

### C. Migration votes (`src/scope.py`)

A vote is about migration if it has a migration **OEIL subject**, **or** a migration **EuroVoc concept together
with** a migration word in its title.

1. **OEIL subject** is one of:
   `7.10` Free movement and integration of third-country nationals,
   `7.10.04` External borders crossing and controls, visas,
   `7.10.06` Asylum, refugees, displaced persons; AMIF,
   `7.10.08` Migration policy.
   Excluded on purpose: `7.10.02` Schengen (mostly internal free movement),
   `7.30.30.02` trafficking (mostly not migration), `6.50` humanitarian aid.
2. **EuroVoc concept** is one of:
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

**Why EuroVoc needs a title word.** Alone, it is too broad: it selects whole EU budgets and reports on
Türkiye. We compared five rules on the real data:

| Rule | Votes | Final votes | Amendments | 2019–2024 | 2024–now | Titles |
|---|---|---|---|---|---|---|
| OEIL or EuroVoc | 1,117 | 134 | 374 | 729 | 388 | 146 |
| OEIL, or EuroVoc with LIBE or a title word | 523 | 97 | 106 | 416 | 107 | 103 |
| OEIL only | 368 | 77 | 62 | 280 | 88 | 86 |
| any 2 of the 4 signals | 500 | 95 | 102 | 393 | 107 | 101 |
| **OEIL, or EuroVoc with a title word (chosen)** | **490** | **93** | **82** | **383** | **107** | **99** |

`scope_score` counts the signals of each vote, and `python -m src.scope` prints the 30 least certain titles.
A vote can be removed by hand in `data/manual/scope_exclusions.csv` (vote_id, reason). **That file is empty:**
the list was not checked title by title, so a few selected texts are only partly about migration (for example a
European social security pass, 18 votes).

### D. Position of a group, a country or a party (`src/positions.py`)

The most common choice among the members who took part. A tie, or fewer than 2 members present, means no position.

### E. Agreement Index (`src/positions.py`)

Hix, Noury and Roland (2005). With Y, N and A the members voting for, against and abstaining:

```
AI = (max(Y, N, A) − ½ · (Y + N + A − max(Y, N, A))) / (Y + N + A)
```

1 = everybody chose the same, 0 = a perfect three-way split. Absent members are left out. Averages over votes
are plain means: one vote counts once.

The web app writes it as people: the share of members on the most common side is exactly **(2 × AI + 1) ÷ 3**,
so an index of 0.92 means 94 members out of 100.

### F. Breaks from the group (`src/positions.py`)

An MEP breaks when they took part, their group has a position, and they chose something else (abstaining while
the group votes for also counts). We then compare them with the **other** members of their national party and
of their country. The MEP is taken out first, so nobody "follows" themselves.

| Type | The MEP voted like |
|---|---|
| `party_and_country` | the rest of their national party and the rest of their country |
| `party_only` | the rest of their party, not their country |
| `country_only` | the rest of their country, not their party |
| `no_party_peer` | not their country, and no colleague of their party was there |
| `alone` | nobody |

Non-attached MEPs are not a political group: they are left out of everything about groups, but count in their
country. Independents of one country share one party id in the source, so we treat them as having no party.

## 4. The four analyses

**Q1. Group or country** (`20_group_vs_country`). Average index of groups and of countries per term; share of
MEP votes that break from the group; types of breaks. Checked on final votes only, and with non-attached MEPs
put back.

**Q2. Coalitions** (`30_blocs_pca`). Per term, we keep MEPs present in at least 50% of the votes and fill their
absences with the **average of that vote** (not the group's average, which would give the answer away). PCA
reduces the table to two axes, which keep 62% of the differences between MEPs in 2019–2024 and 75% since 2024.
K-means on those two axes finds the coalitions; their number, from 2 to 8, is the one with the best silhouette
score (2, then 3). We named them after looking at who is inside.

**Q3. The invasion of Ukraine** (`40_time_events`, `src/q3_temporal.py`). Index per half-year, then before and after
24 February 2022 inside the 2019–2024 term, for windows of 6, 12 and 18 months and the whole term. The 95% intervals
come from a bootstrap that redraws whole texts, because votes on the same text are not independent. A placebo
test repeats the comparison at the start of every quarter.

**Q4. Amendments** (`50_forecast`, `src/amendments.py`). Authors are known only since 15 January 2024, and only
82 amendments with an author are about migration, 69 of them from two resolutions voted on the same day. That is
too few to learn from, so we use all 5,180 amendments and report the migration ones separately.

- *We predict* whether the amendment passes, and whether each group backs it (its position is FOR).
- *The models know* the author groups and how many they are, the type of author, the type of procedure, the
  term and whether it is about migration. **Never** the vote counts or the group positions: they are the answer.
- *Test*: the oldest 70% train the models, the newest 30% (from 28 April 2026) test them.
- *Models*: always the most common answer, a decision tree of depth 3, a logistic regression.
- *Score*: macro F1, because answering "rejected" every time is already right 83% of the time.
