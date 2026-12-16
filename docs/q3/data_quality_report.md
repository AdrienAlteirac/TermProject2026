# Data quality report

Release 2026-12-12, checked 16 Dec 2026. Scripts: `src/scope.py` (validations run on every build), notebook
`40_time_events.ipynb` section 3.

## Passed checks

| Check | Result |
|---|---|
| `votes.id` unique | yes (25,962) |
| `(vote_id, member_id)` unique in member_votes | yes (0 duplicates in 18.4 M rows) |
| member_votes → votes referential integrity | 0 orphan vote ids |
| Tag tables → dictionaries | 0 orphan OEIL codes, 0 orphan EuroVoc ids, 0 duplicate rows |
| Individual records = official counts | FOR/AGAINST/ABSTENTION/DID_NOT_VOTE match `count_*` for all 25,962 votes |
| `position` values | only FOR, AGAINST, ABSTENTION, DID_NOT_VOTE |
| MEPs per vote | 696 to 751 (median 705), consistent with the size of Parliament |
| All 4 proposed OEIL codes and 21 EuroVoc ids exist | yes |
| AI recomputed from member records | identical on 300 random group × vote cells |

## Findings that affect the analysis

1. **Fields that only exist from 2024.** `result` (first value 2024-01-15), `procedure_stage`, `amendment_number`,
   `amendment_subject`, amendment authors and URLs. They are missing for structural reasons; we do not impute them
   and do not need them for cohesion. The Q3 analysis keeps 2019–2026.
2. **Amendments before 2024.** Not identifiable from `amendment_number`, but the French `description` field has
   `Am <n>` in every year. Our proposed `is_amendment` uses it; on 2024+ migration votes it agrees with
   `amendment_number` in every case (votes with `amendment_number = "§"` are separate votes on the original text).
3. **Tagging coverage drifts over time** (share of all votes with at least one tag):

   | Year | no EuroVoc | no responsible committee | no OEIL |
   |---|---:|---:|---:|
   | 2020 | 60% | 34% | 6% |
   | 2021 | 63% | 32% | 4% |
   | 2022 | 56% | 32% | 3% |
   | 2023 | 26% | 33% | 8% |
   | 2024 | 5% | 31% | 4% |
   | 2026 | 28% | 21% | 2% |

   A EuroVoc-based selection finds relatively more votes in recent years. `match_libe` is unknown (not "no") for
   votes without committee information (`has_committee_info` column).
4. **Tags are per procedure, not per vote.** Every amendment of a long report inherits the report's tags. This is the
   main source of false positives (2026 EU budget: 127 votes tagged *migration control*).
5. **Stray group code `GUE_NGL_1995_0`.** 3 MEPs (ids 113959, 124986, 197434), 135 records on migration votes in
   term 9. Too small to receive an AI, so it never enters group means. Reported, not recoded (shared data decision).
6. **Missing national party** on 1,017 member_votes rows (out of 18.4 M): those MEPs are left out of party positions only.
7. **Timestamps** have two formats (with and without microseconds): parsed with `format="ISO8601"`.
8. **Participation regime change.** Average absence on all votes: about 20% in 2019Q3, about 2% from 2020Q2 to
   2022Q1 (remote voting introduced 26 March 2020), 12–20% from 2022Q2. The end date of remote voting is inferred
   from the data; we did not find an official source for it.
9. **Missing tables.** `committees.csv` and `geo_areas.csv` are not in `data/raw/`; not needed (LIBE is a code).
10. **Environment.** Python 3.15.3 (README says 3.14; the pinned requirements install and work). Windows Application
    Control blocks some compiled files of scikit-learn and nbconvert on this machine; neither is needed for Q3
    (notebooks are executed with `nbclient`).

## Memory-efficient processing

`member_votes.csv` (810 MB, 18.4 M rows) is never loaded whole. DuckDB scans it on disk and returns only the
794,580 rows of the 1,117 migration votes (a join on a registered table of vote ids). All profiling of the full file
was done with DuckDB aggregate queries.
