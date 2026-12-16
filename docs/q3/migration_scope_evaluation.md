# Migration scope evaluation (PLAN 2.4 C)

Status: **proposal for team decision**. Nothing here changes the shared rule; `src/scope.py` still implements the
PLAN rule exactly, and the proposed exclusions live in `data/manual/scope_review_procedures_proposed.csv`
(procedure level) and `data/manual/scope_exclusions_proposed.csv` (expanded to vote ids). Neither is named
`scope_exclusions.csv`, so the pipeline does not apply them until the team approves.

## 1. Three kinds of classification

| Source | What it is | Granularity in the data | Coverage |
|---|---|---|---|
| **OEIL subject** | the EP Legislative Observatory's classification of a *procedure* (e.g. `7.10.06` Asylum) | per procedure (copied to all its votes) | ~96% of votes, stable over time |
| **EuroVoc concept** | the EU's multilingual thesaurus applied to *documents* (e.g. *refugee*) | per procedure/document | low before 2023, high after |
| **Responsible committee** | the EP committee in charge (LIBE = Civil Liberties, Justice and Home Affairs) | per procedure | ~69% of votes |
| **Title keywords** | `migr, asyl, refug, border, return, frontex, visa` in `display_title` | per vote | always available, noisy |

Because OEIL and EuroVoc tags belong to the whole procedure, a long report that mentions migration in one
paragraph tags **every** amendment vote on that report as "migration".

## 2. Counts (unique votes)

| Selection | Votes |
|---|---:|
| OEIL (4 codes) | 368 |
| EuroVoc (21 concepts) | 912 |
| Intersection | 163 |
| **Union (PLAN rule)** | **1,117** |
| OEIL only | 205 |
| EuroVoc only | 749 (only 16% have a title keyword, 4.5% are LIBE) |

### OEIL codes

| Code | Label | Votes | Relevance | Possible false positives |
|---|---|---:|---|---|
| 7.10 | Free movement and integration of third-country nationals | 41 | relevant (legal migration, integration) | *European social security pass* (EU workers' mobility, 18 votes); *statistics on population and housing* |
| 7.10.04 | External borders crossing and controls, visas | 91 | relevant (borders, Frontex, visa agreements) | technical visa waivers (Brazil, Vanuatu): migration-related but low salience |
| 7.10.06 | Asylum, refugees, displaced persons; AMIF | 220 | core | none found |
| 7.10.08 | Migration policy | 107 | core | none found |

### EuroVoc concepts (votes per concept; all 21 ids exist with the expected label)

refugee 227 · external border of the EU 219 · migration control 196 · EU migration policy 141 · forced migration 141 ·
Frontex 67 · migration policy 65 · border control 65 · return migration 62 · asylum seeker 61 · migrant 61 ·
right of asylum 49 · illegal migration 37 · migratory movement 15 · integration of migrants 15 · EU Agency for
Asylum 10 · internally displaced person 10 · political refugee 2 · political asylum 2 · immigration 1 · migration 1.

The noisy ones are the broad, high-volume concepts that are attached to large non-migration procedures:
*migration control* (2026 budget, Egypt macro-financial assistance), *EU migration policy* (2020 budget, MFF),
*external border of the EU* (defence reports, Belarus), *forced migration* (climate, Syria, Burkina Faso, war crimes).

## 3. Evaluation of the PLAN exclusions and possible additions

| Candidate | Votes / new beyond the union | Decision proposed | Reason |
|---|---|---|---|
| OEIL 7.10.02 Schengen | 94 / 64 new | keep excluded | new votes are COVID internal-border and Schengen functioning reports: free movement of EU citizens |
| OEIL 7.30.30.02 trafficking & smuggling | 294 / 292 new | keep excluded, **but** flag *Search and rescue in the Mediterranean* (57 + 33 votes) as a false negative to discuss | most votes are gender-based violence and child abuse; SAR is clearly migration |
| OEIL 6.50 humanitarian aid | 382 / 254 new | keep excluded | Gaza, food security, civil protection |
| EuroVoc 5796 EU visa policy | 119 / 84 new | keep excluded | new votes are Ukraine-support and Qatar-corruption resolutions |
| EuroVoc 3075 aid to refugees | 89 / 17 new | keep excluded | Syria recommendation, Moldova, Jordan aid |
| EuroVoc 4562 migrant worker | 44 / 40 new | keep excluded | FIFA World Cup in Qatar |
| EuroVoc 552 rights of aliens | 49 / 49 new | do not add | human-rights annual reports |
| EuroVoc 5933 trafficking in human beings | 30 / 29 new | do not add | forced labour, organised crime |
| EuroVoc c_b0c14f45 resettlement, 4005 admission of aliens, 1922 occupational migration, c_b0536152 economic migration, 5330 internal border | 0 new | no effect | already covered |
| EuroVoc 4003 foreign national, 2096 stateless person, 406 deportee | ≤ 4 new | do not add | marginal |
| Title keywords alone | 287 votes outside the union | never select on title alone | *carbon border adjustment mechanism* (about 117 votes across its procedures), *cross-border* health/transport, Romanian treasure "return" |

**False negatives worth a team decision:** *Search and rescue in the Mediterranean* (OEIL 7.30.30.02),
the 2019/2021 Frontex discharge votes beyond those already selected, and the 2020 amending budget for Greece's
migratory pressure (French title, not tagged).

## 4. Procedure-level review of the selected votes

We reviewed all 142 selected procedures (sorted by number of votes) plus the 30 votes with the lowest
`scope_score` (all 30 are 2020-budget amendments with only EuroVoc 6541). Criterion for **exclude**: no OEIL
migration code, no title keyword, and a subject that is not migration (budgets, defence, foreign-policy situations,
drugs). **Review**: migration is a substantial but not the main theme.

| Decision | Procedures | Votes |
|---|---:|---:|
| exclude (clear false positive) | 33 | 465 |
| review (borderline) | 12 | 185 |
| keep | 97 | 467 |

Largest exclusions: 2026 EU budget (127), CSDP report 2023 (49), 2020 budget (36), climate change and human-rights
defenders (33), Türkiye reports (30), Northeast Syria (26), MFF revision (20), EU-Africa partnership (20),
narco-trafficking (17), CSDP report 2022 (16). Largest "review": climate change and vulnerable populations (44),
Afghanistan 2021 (34), Egypt macro-financial assistance (30), fundamental rights report (28), social security pass (18).

Effect on the time series (votes per year):

| Scope | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| plan | 44 | 74 | 315 | 92 | 72 | 133 | 245 | 142 | 1,117 |
| curated (plan − exclude) | 8 | 72 | 256 | 54 | 33 | 83 | 50 | 96 | 652 |
| curated_min (− review too) | 8 | 72 | 160 | 49 | 25 | 49 | 8 | 96 | 467 |
| strict (Q2 branch rule) | 8 | 72 | 177 | 48 | 25 | 54 | 8 | 98 | 490 |
| oeil_only | 8 | 64 | 97 | 46 | 25 | 41 | 6 | 81 | 368 |

## 5. Recommendation

1. Keep the PLAN rule as the **candidate set** and apply the reviewed **exclude** list as `scope_exclusions.csv`
   (this is the mechanism PLAN already foresees). Main analysis scope = `curated` (652 votes).
2. Decide the 12 "review" procedures as a team (they change 2021 and 2024–2025 noticeably).
3. Report `oeil_only` as a robustness check in every notebook (stable tagging over time).
4. Align Q2: the Q2 branch currently uses a stricter rule (OEIL OR (EuroVoc AND title)). One shared scope for all
   notebooks is a PLAN rule; we should agree on one.

Q3 conclusions were checked under all five scopes; H1 and the Ukraine result do not depend on the choice.
