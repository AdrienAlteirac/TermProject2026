# Q3 handover — do events change how MEPs vote on migration?

For: Adrien and Ali. Everything is local on branch `feature/q3-time-events` (not committed yet).

## Question and method

*On migration, do MEPs vote with their group or their country, and do crises change that?* Q3 tracks the
**Agreement Index** (AI: 1 = unanimous, 0 = three-way split) of political groups and of national delegations on
each migration vote, and the **gap** = group AI − country AI, per quarter from July 2019 to November 2026, separately
for term 9 and term 10. Events are tested with before/after comparisons inside one term, vote-level and
procedure-clustered bootstrap CIs, robustness checks and a placebo-in-time test.

## Data sizes

- 25,962 roll-call votes, 18,417,130 MEP-vote records (2019-07-15 → 2026-11-26).
- PLAN migration rule: **1,117 votes** (OEIL 368, EuroVoc 912, both 163); 794,580 MEP-vote records.
- After the proposed exclusions (`curated`): **652 votes**, 109 procedures (term 9: 505, term 10: 147).

## Key findings (numbers from the notebook)

1. **Groups beat countries everywhere.** Group AI 0.89 vs country AI 0.69 (term 9) and 0.90 vs 0.57 (term 10); gap
   positive in all 27 quarters with data and in 90% of votes.
2. **Change over time = national delegations.** Group AI stays 0.83–0.95; country AI ranges 0.48–0.91.
3. **Term 10 gap larger** (0.33 vs 0.20), but confounded with the new Parliament.
4. **Ukraine (primary test) inconclusive.** Gap −0.11 within ±12 months (robust to every check), ≈ 0 over the full
   term; 6 of 13 placebo dates also "significant"; remote voting ended at the same time.
5. **Peaks and anomalies come from a few amendment-heavy texts** (2021Q2; Ceuta 2026), not from crisis intensity.

## Decisions needed from the team

1. **Migration scope**: approve/edit `data/manual/scope_review_procedures_proposed.csv` (33 exclude, 12 review). If
   approved, save the "exclude" rows as `data/manual/scope_exclusions.csv` (vote_id, reason) and `src/scope.py` applies
   them automatically. 42% of PLAN-rule votes are clear false positives (2026 budget alone = 127).
2. **One scope for all notebooks**: the Q2 branch uses OEIL OR (EuroVoc AND title), PLAN uses OEIL OR EuroVoc.
3. `is_amendment` definition (description `Am <n>`, all years) and NI excluded from group means.
4. Event list (`docs/q3/event_register.csv`): primary E09 Ukraine; secondary E05, E21.

## Links with Q1 and Q2

- **Q1**: national parties are the most cohesive unit (AI ≈ 0.96) → defections from groups should mostly be
  `party_and_country` or `party_only`. Q3's anomalous quarters (2021Q2, 2025Q2, 2026Q3) are where Q1 should find
  most defections; Q1 can use `docs/q3/results/anomalous_quarters.csv`. The country AI drop in term 10 suggests more
  cross-national splits there.
- **Q2**: a large and stable gap predicts that PCA clusters align with groups rather than countries (higher ARI with
  groups), more so in term 10. Q2's stricter scope (490 votes) gives the same Q3 conclusions (checked).
- What we need from you: Q1's defection table by vote (to plot defection rates on the Q3 timeline), Q2's ARI per term.

## For Q4 (suggestions, not implemented)

Usable features, all computed **only from votes before the target vote**: a group's rolling mean AI on previous
migration votes; its previous position on the same procedure; country-level historical cohesion; topic; vote type;
term; days since the last related event. **Never**: current-vote counts, current group positions, `result`,
`groups_required_for_majority`, or quarterly means that include the target vote.

## Reproduce

```powershell
py -3.15 -m venv .venv                     # README says 3.14; 3.15 also works
.\.venv\Scripts\python.exe -m pip install -r requirements.txt nbclient
.\.venv\Scripts\python.exe -m src.scope       # data/processed/mig_votes, mig_member_votes (+ proposed exclusions file)
.\.venv\Scripts\python.exe -m src.positions   # group/country/party_positions
# then open notebooks/40_time_events.ipynb and Run All (≈ 30 s), or headless:
.\.venv\Scripts\python.exe -c "import nbformat; from nbclient import NotebookClient as C; p='notebooks/40_time_events.ipynb'; nb=nbformat.read(p,4); C(nb, timeout=1800, resources={'metadata':{'path':'notebooks'}}).execute(); nbformat.write(nb,p)"
```

Outputs: `docs/poster/q3_cohesion_timeline.png`, `docs/poster/q3_ukraine_robustness.png` (300 dpi), all figures in
`docs/q3/figures/`, tables in `docs/q3/results/`. Details: `docs/q3/q3_findings.md`, `methods_and_limitations.md`,
`migration_scope_evaluation.md`, `data_dictionary.md`, `data_quality_report.md`.
