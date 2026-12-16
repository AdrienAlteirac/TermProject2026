# Q3 findings: cohesion on migration votes over time (2019–2026)

Source of every number: `notebooks/40_time_events.ipynb` (executed 16 Dec 2026) and the tables in
`docs/q3/results/`. Main scope: `curated` (PLAN rule minus proposed exclusions, **pending team approval**),
652 votes on 109 procedures, 18 Jul 2019 – 25 Nov 2026 (term 9: 505, term 10: 147). All results were also computed
for the four other scope definitions.

## Finding 1 — Groups are far more cohesive than countries, in every period (H1, supported)

| | Term 9 | Term 10 |
|---|---:|---:|
| Migration votes | 505 | 147 |
| Mean group AI (NI excluded) | 0.887 | 0.902 |
| Mean country AI | 0.689 | 0.569 |
| Mean gap (95% bootstrap CI) | 0.198 (0.184–0.213) | 0.334 (0.311–0.356) |
| Votes with gap > 0 | 87% | 99% |

- The gap is positive in **every quarter with data** (27 of 27) and in every scope definition (Wilcoxon p < 0.001
  in both terms).
- National parties are the most cohesive unit (AI ≈ 0.95–0.97): MEPs of the same party almost always vote together.
- **What it means:** on migration, knowing an MEP's political group predicts their vote much better than knowing
  their country. **Limitation:** AI measures internal agreement of units, not why MEPs vote as they do.

## Finding 2 — What changes over time is national cohesion, not group cohesion

- Quarterly group AI stays between 0.83 and 0.95 (SD of quarterly means 0.04); country AI moves between 0.48 and 0.91
  (SD 0.11).
- 24 of 27 national delegations are less cohesive in term 10 than in term 9.
- **Term 10 has a larger gap** (0.33 vs 0.20). **Not an event effect:** term 10 has new MEPs, new groups (PfE, ESN
  replace ID), fewer and more polarised migration votes. PLAN 2.4 H: cross-term changes are descriptive only.

## Finding 3 — Activity peaks are amendments on a few texts, not crisis barometers

- The only statistical peak (Tukey rule) is **2021Q2** (110 votes, 8 procedures), mainly the climate-and-vulnerable-
  populations report (44, marked *review*), the Ceuta/Moroccan minors resolution (39) and the external migration
  policy report (17). The busiest term-10 quarter, **2026Q3**, is one resolution (Ceuta 2026, 69 votes, 80% amendments).
- The Ukraine displacement — the largest of the period — produced few roll-call votes in scope, because temporary
  protection was activated by the Council (4 March 2022), not by a Parliament vote.
- **Data artefact found:** with the raw PLAN rule, 2025 looks like a peak (245 votes); 127 are 2026-budget amendments
  tagged *migration control*.

## Finding 4 — Unusual quarters are explained by the texts on the agenda (H5, supported)

Rule: quarter's 95% CI excludes the mean of the rest of its term, and ≥ 10 votes. High-gap quarters: 2021Q2, 2021Q4,
2023Q4, 2024Q1, 2025Q2, 2026Q3; low-gap quarters: 2020Q4, 2022Q2, 2025Q4. Each is dominated by one or two procedures:
polarising resolutions and amendment-heavy reports (Ceuta minors, Frontex discharge and scrutiny, fundamental rights,
Egypt macro-financial assistance, Ceuta 2026) versus consensual texts (Ethiopian migrants in Saudi detention, Dublin
and Return implementation, Ukrainian children, Schengen evaluation, Belarusian hybrid attacks).
Amendment votes have a larger gap (0.29) than final votes (0.18); topics differ (Kruskal-Wallis p = 2.5e-08 for
country AI, H4 supported).

## Finding 5 — The Ukraine invasion (primary event test): inconclusive

Inside term 9 (same Parliament), before vs after 24 Feb 2022:

| Window | n before / after | Δ gap | 95% CI (procedure-clustered) | Δ country AI |
|---|---|---:|---|---:|
| ±6 months | 127 / 40 | −0.125 | −0.232 to −0.037 | +0.144 |
| ±12 months | 240 / 53 | −0.109 | −0.197 to −0.023 | +0.138 |
| ±18 months | 313 / 60 | −0.082 | −0.164 to −0.004 | +0.095 |
| ±24 months | 328 / 113 | −0.017 | −0.103 to +0.061 | +0.032 |
| full term | 338 / 167 | −0.004 | −0.077 to +0.065 | +0.013 |

- Within ±12 months the drop survives **every** alternative (main votes only, amendments only, all 5 scopes, NI
  included, size-weighted, one observation per procedure, without large procedures, OLS with vote-mix controls:
  −0.149, p = 0.001). Over the full term, **none** of them is significant.
- Term 9 alternates between calmer and more divided periods: gap 0.12 (Jul 2019–Feb 2021), **0.23 (year before the
  invasion)**, **0.12 (year after)**, 0.23 (Feb 2023–Jul 2024). The post-invasion level is not unprecedented.
- **Placebo test:** the same ±12-month test at 13 arbitrary quarter dates gives a "significant" change at 6 of them, in
  both directions. The Ukraine date gives the most negative change, but 2022-01-01 (before the invasion) gives almost
  the same.
- **Participation changed at the same time:** absence ≈ 2% during remote voting, back to ≈ 15% from 2022Q2.
- **Conclusion:** the data cannot show that the invasion changed the group-country balance. A temporary post-invasion
  convergence is compatible with the data but indistinguishable from the normal alternation of texts.

## Finding 6 — Other events

| Event | Result | Reading |
|---|---|---|
| E05 Pact proposed (Sep 2020) | gap +0.106 at ±12m (clustered CI +0.025 to +0.182); not significant at ±6m or full term (clustered) | only 20 "before" votes; "after" is 2021: mirror image of E09 |
| E07 Belarus crisis (Jun 2021, exploratory) | no clear change in any window (clustered) | null result |
| E21 Pact applies (Jun 2026) | group AI +0.068, gap +0.154 at ±12m | "after" = 4 procedures, 69 of 88 votes from Ceuta 2026: single-text effect |
| E22 Ceuta 2026 (data-driven) | groups very united (ECR, PfE, EPP, ESN for; S&D, Greens, Left against; Renew split) | consistent with press reports; exploratory |
| Screening of all testable events (±12m) | about half "significant", in both directions | expected when windows overlap and texts alternate |

Not testable: Assad's fall (1 term-10 vote before), Return Regulation proposal (2), 2024 election and term start
(other Parliament on the "after" side).

## Event selection (for approval)

Primary: E09 Ukraine (pre-specified in PLAN). Secondary: E05, E21. Exploratory: E07, E22. All 22 events, sources and
roles: `docs/q3/event_register.csv`. Events were researched before computing cohesion series, except E22.

## Answer to Q3

**Do crises change how MEPs vote on migration?** Not detectably. The group logic is stable across 2019–2026;
variation over time comes from national delegations and follows the agenda (which texts, how many amendments) more
than identifiable events. The term-10 increase in the gap is real but confounded with the new Parliament.

## Results files

`docs/q3/results/`: quarterly_activity, quarterly_cohesion, annual_cohesion, anomalous_quarters, event_testability,
event_screening_12m, event_comparisons, robustness_e09, mix_adjusted_e09, e09_four_periods, e09_placebo_dates,
robustness_other_events (CSV), findings_summary.md (generated).
