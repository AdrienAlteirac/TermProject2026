# Data dictionary and relational schema

HowTheyVote.eu open data, release of 2026-12-12, checked on 16 Dec 2026 with DuckDB (every number below
comes from that profile). Files are plain `.csv` in `data/raw/` (the code also accepts `.csv.gz`).
17 of the release's 19 tables are present; `committees.csv` and `geo_areas.csv` are missing but not needed.

Votes run from **2019-07-15 17:09** to **2026-11-26 12:14**: 25,962 roll-call votes, of which 2,578 are main votes.

## 1. Relational schema

```
                         countries (code) ◄────────────┐
                                                        │ country_code (on the day of the vote)
 members (id) ◄── member_id ── member_votes ── vote_id ──► votes (id)  ◄── vote_id ──┬── oeil_subject_votes ──► oeil_subjects (code)
     ▲                     (vote_id, member_id)  │                                    ├── eurovoc_concept_votes ► eurovoc_concepts (id)
     │                                    group_code ─► groups (code)                 ├── responsible_committee_votes (committee_code)
     ├── group_memberships (member_id, group_code, term, start, end)                  ├── geo_area_votes (geo_area_code)
     └── national_party_memberships ─► national_parties (id)                          ├── amendment_authors_votes (2024+)
                                                                                      ├── amendment_urls (2024+)
                                                                                      └── groups_required_for_majority (2024+)
```

- `votes` ↔ `member_votes`: one-to-many (one vote, ~700 MEP rows). **Checked:** no orphan `vote_id`, no duplicate
  `(vote_id, member_id)`, and the counts of FOR/AGAINST/ABSTENTION/DID_NOT_VOTE in `member_votes` equal
  `count_*` in `votes` for all 25,962 votes.
- `votes` ↔ tag tables: one-to-many. A vote has 0–n OEIL subjects and 0–n EuroVoc concepts. **Tags are attached to
  the whole procedure**: within a procedure the tag set is identical for all votes except 8 (OEIL) and 54 (EuroVoc)
  of 2,622 procedures. Joining two tag tables directly to `member_votes` would multiply rows (many-to-many explosion):
  our pipeline reduces every tag table to one row per vote first.
- `member_votes` stores **country, group and national party on the day of the vote**; we never replace them with
  current affiliations from `members`.

## 2. Tables

| Table | Rows | One row = | Primary key | Notes |
|---|---:|---|---|---|
| votes | 25,962 | one roll-call vote | id | text fields contain line breaks: read with a real CSV parser |
| member_votes | 18,417,130 | one MEP on one vote | (vote_id, member_id) | 810 MB; filtered on disk with DuckDB |
| members | 1,280 | one MEP | id | 1,275 appear in member_votes |
| countries | 28 | one member state (incl. GBR, term 9) | code | 3-letter code |
| groups | 11 | one political group | code | EPP, SD, RENEW, GREEN_EFA, GUE_NGL, ECR, ID, PFE, ESN, NI, GUE_NGL_1995_0 |
| group_memberships | 1,923 | one MEP-group spell | (member_id, group_code, start_date) | end_date empty = ongoing |
| national_parties | 530 | one national party | id | |
| national_party_memberships | 1,875 | one MEP-party spell | | |
| oeil_subjects | 379 | one OEIL subject | code (text, e.g. `7.10.08`) | |
| oeil_subject_votes | 49,045 | vote × subject | (vote_id, code) | 24,837 votes tagged; 1,125 votes have none |
| eurovoc_concepts | 2,625 | one EuroVoc concept | id (text: numbers or `c_…`) | |
| eurovoc_concept_votes | 163,212 | vote × concept | (vote_id, id) | only 15,026 votes tagged (coverage low before 2023) |
| responsible_committee_votes | 19,169 | vote × committee | (vote_id, committee_code) | 17,896 votes; LIBE on 1,326 |
| geo_area_votes | 9,781 | vote × geographic area | | |
| amendment_authors_votes | 7,755 | vote × author | | from 2024-01-15 only |
| amendment_urls | 4,038 | vote × amendment link | | from 2024-01-16 only |
| groups_required_for_majority | 29,304 | vote × group combination | | 2024+; derived from the result: never a forecast input |

## 3. Columns of the two main tables

### votes

| Column | Type | Missing | Meaning |
|---|---|---:|---|
| id | int | 0 | vote identifier |
| timestamp | datetime | 0 | date and time of the vote (two formats, with/without microseconds: parse as ISO 8601) |
| display_title | text | 21 | title shown on HowTheyVote |
| reference | text | 642 | document reference (e.g. `A9-0123/2021`) |
| description | text (French) | 657 | what was voted: `Am 12` (amendment), `§ 5/2` (split vote on paragraph 5), `Proposition de résolution` (main) |
| amendment_subject | text | 18,619 | part of the text amended (filled 2024+) |
| amendment_number | text | 18,662 | amendment number, `§` for original-text votes (2024+) |
| is_main | bool | 0 | final vote on the text (2,578 True) |
| procedure_reference | text | 987 | legislative procedure (e.g. `2020/0279(COD)`) |
| procedure_title | text | 726 | title of the procedure |
| procedure_type | text | 987 | COD, INI, RSP, BUD, DEC, NLE, … (16 values) |
| procedure_stage | text | 24,397 | OLP reading, 2024+ only |
| majority_type | text | 9,000 | majority required |
| count_for / count_against / count_abstention / count_did_not_vote | int | 0 | official counts |
| result | text | 17,591 | ADOPTED / REJECTED, **from 2024-01-15 only** |
| texts_adopted_reference | text | 3,478 | reference of the adopted text |

Missing values are structural (fields introduced in 2024, or not applicable), not errors. We never impute them.

### member_votes

| Column | Type | Missing | Meaning |
|---|---|---:|---|
| vote_id | int | 0 | → votes.id |
| member_id | int | 0 | → members.id |
| position | text | 0 | FOR (9,133,657), AGAINST (6,733,317), ABSTENTION (921,825), DID_NOT_VOTE (1,628,331) |
| country_code | text | 0 | country on the day of the vote |
| group_code | text | 0 | group on the day of the vote |
| group_short_label | text | 0 | |
| national_party_id | int | 1,017 | party on the day of the vote (missing = no party recorded) |
| national_party_short_label | text | 1,017 | |

## 4. Processed tables (`data/processed/`, built by `src/scope.py` and `src/positions.py`)

| Table | Rows | One row = | Key columns |
|---|---:|---|---|
| mig_votes | 1,117 | migration vote (PLAN rule) | vote_id, timestamp, date, year, month, quarter, year_month, year_quarter, term, is_main, is_amendment, vote_type, result, match_oeil, match_eurovoc, match_libe, match_title, n_oeil, n_eurovoc, scope_score, oeil_codes, eurovoc_codes, topics, topic_*, topic_primary, procedure_family, in_scope_strict, in_scope_oeil_only, n_present, absence_rate |
| mig_member_votes | 794,580 | MEP × migration vote | vote_id, member_id, term, position, value (+1/−1/0/NaN), present, country_code, group_code, national_party_id |
| group_positions | 9,369 | group × vote | vote_id, group_code, n_for, n_against, n_abst, n_absent, n_present, n_members, eligible, position, ai |
| country_positions | 30,204 | country × vote | same with country_code |
| party_positions | 241,125 | national party × vote | same with national_party_id (+ country_code) |

### Derived features and their role in Q3

| Feature | Definition | Why Q3 needs it |
|---|---|---|
| term | 9 before 2024-07-16, 10 from that day | never mix parliaments |
| year / quarter / year_month / year_quarter | from timestamp | time axes |
| vote_type | main / amendment / separate_vote / other (from `is_main` and `description`) | the vote mix confound (H5) |
| is_amendment | vote_type == amendment (**proposed** definition, valid in all years) | idem |
| topic_primary, topic_* | migration sub-topic from the matched OEIL/EuroVoc codes | topic confound (H4) |
| procedure_family | legislative / resolution / budget_discharge | vote mix |
| absence_rate | count_did_not_vote / all MEPs | participation |
| ai (per unit) | Agreement Index of present members | cohesion |
| group_ai / country_ai / party_ai (per vote, in the notebook) | mean AI over eligible units (NI excluded for groups) | cohesion per vote |
| gap | group_ai − country_ai | group vs country |
| n_group / n_country | eligible units per vote | data adequacy |
