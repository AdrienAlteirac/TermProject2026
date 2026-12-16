# Q3 methodological decisions and limitations

Each decision says whether it is a **shared PLAN rule** (applied as written), a **proposal needing team approval**,
or a **Q3-only choice**.

## Decisions

| # | Decision | Status | Where |
|---|---|---|---|
| 1 | Vote coding FOR +1, AGAINST −1, ABSTENTION 0, DID_NOT_VOTE NaN; absences never counted | PLAN (fixed) | `src/config.py`, `src/scope.py` |
| 2 | Term 9 < 2024-07-16 ≤ term 10; affiliations on the day of the vote | PLAN (checked) | `src/config.py` |
| 3 | Migration rule: OEIL (4 codes) OR EuroVoc (21 ids); LIBE and title are signals only | PLAN, proposed | `src/scope.py` |
| 4 | Manual exclusions of 33 procedures (465 votes) | **proposal** | `data/manual/scope_review_procedures_proposed.csv` |
| 5 | `is_amendment` = description contains `Am <n>`, works 2019–2026; `vote_type` main/amendment/separate_vote/other | **proposal** | `src/scope.py::vote_type` |
| 6 | Collective position = most common present choice; tie → none; < 2 present → no position, no AI | PLAN, proposed | `src/positions.py` |
| 7 | Agreement Index (Hix, Noury & Roland 2005); a tie with ≥ 2 present still has an AI | PLAN | `src/positions.py` |
| 8 | Per-vote mean over eligible units, then mean over votes (one vote = one observation) | PLAN, proposed | `src/q3_temporal.py` |
| 9 | NI (non-attached) excluded from group means (not a political group); sensitivity with NI | **Q3 choice, to confirm** | `build_vote_table(include_ni=)` |
| 10 | Topic of a vote = union of sub-topics of its matched codes; `topic_primary` if only one | **proposal** | `src/config.py` |
| 11 | Quarter as main period; year and month as complements; empty periods shown as gaps | Q3 | notebook §5–6 |
| 12 | Activity peaks: Tukey rule (> Q3 + 1.5 IQR) over all quarters incl. empty ones | Q3, fixed in advance | `activity_outliers` |
| 13 | Unusual cohesion quarter: 95% bootstrap CI excludes the rest-of-term mean, ≥ 10 votes | Q3, fixed in advance | `cohesion_outliers` |
| 14 | Event comparisons inside one term; ±6/12/18/24 months and full term all reported | Q3 | `compare_windows` |
| 15 | Bootstrap: 5,000 resamples, seed 2026; unit = vote (PLAN) and procedure (cluster robustness) | PLAN + Q3 | `bootstrap_diff` |
| 16 | Effect size: Hedges' g; vote-mix adjustment: OLS with vote type, topic, procedure family, SE clustered by procedure | Q3 | `hedges_g`, `mix_adjusted_effect` |
| 17 | Placebo-in-time test at every term-9 quarter start (2020Q3–2023Q3) | Q3 (added after the window split was seen) | notebook §12 |

## Why these choices

- **Clustered bootstrap.** A report can generate 40 amendment votes; they are not 40 independent observations.
  Resampling whole procedures gives wider, more honest intervals.
- **Within-term comparisons.** Between terms, the MEPs and groups change: any difference mixes composition and events.
- **All windows reported.** Choosing the window after seeing results is a classic way to manufacture findings; we
  show the full set and the forest plot.
- **Placebo test.** If arbitrary dates produce "significant" changes as often as real events, a significant event
  result is not informative. Here 6 of 13 placebo dates did.

## Limitations

1. Scope rule and exclusions not yet approved; results reported for 5 scopes.
2. Tag coverage improves over time (EuroVoc, committees), affecting vote counts more than cohesion.
3. Small and clustered samples: many quarters < 10 votes; 10–40 procedures per window.
4. Roll-call votes are a selected subset of EP decisions, often requested to expose divisions.
5. AI treats abstention as a third option; small delegations move in big steps; equal unit weights (size-weighted
   check done).
6. No causal identification: agenda, participation (remote voting 2020–2022) and composition change together with events.
7. Even within a term MEPs are replaced and some switch group; we use day-of-vote affiliations, so group membership
   is correct but the people are not constant.
8. Incomplete years 2019 and 2026; 2015 crisis outside the data; end of remote voting inferred from data only.
9. Several events × windows × metrics examined: isolated significant results are expected by chance.
10. Stray group code `GUE_NGL_1995_0` (3 MEPs) left as in the source.
