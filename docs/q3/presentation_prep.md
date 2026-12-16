# Q3 poster presentation — what to say and how to answer questions

## 1. Two-minute explanation (my part)

> "My part asks whether crises change how MEPs vote on migration. For every migration vote, I measure how united
> each political group is and how united each national delegation is, with the Agreement Index: 1 means everyone
> present voted the same, 0 means a perfect three-way split. The difference is the group-versus-country gap.
>
> [Point at the timeline] The blue line, political groups, stays near 0.9 for seven years. The orange line, national
> delegations, is much lower and moves a lot. In every single quarter, groups are more united than countries. So on
> migration MEPs vote with their group.
>
> Do crises change that? The cleanest test is the Russian invasion of Ukraine, inside the same Parliament. [Point at
> the forest plot] If I compare one year before with one year after, countries look more united after the invasion.
> But with the whole term, the change disappears. And when I run the same test on arbitrary dates without any event,
> about half of them also look 'significant'. So the data do not show that the war changed the balance. What really
> moves cohesion is which texts are on the agenda: a polarising resolution with dozens of amendments, like Ceuta,
> pulls countries apart.
>
> One more caution: the gap is larger since 2024, but that is a new Parliament with new groups, so we cannot call it
> an election effect."

## 2. Key terms in one sentence each

- **Roll-call vote**: a vote where each MEP's choice is recorded by name (not all EP votes are roll-call).
- **Political group**: a cross-national alliance of parties in the EP (EPP, S&D, Renew, Greens, ECR, PfE, …).
- **National delegation**: all MEPs from one country, whatever their group.
- **Non-attached (NI)**: MEPs in no group; not a group, so left out of group averages.
- **OEIL / EuroVoc**: two official tagging systems for the subject of a procedure / document.
- **Procedure**: one legislative file or report; it can produce many votes (one per amendment).
- **Amendment vote vs main vote**: a vote on a change to the text vs the final vote on the whole text.
- **Bootstrap confidence interval**: we resample our votes thousands of times to see how much the result could vary;
  if the 95% interval excludes 0, the difference is unlikely to be pure chance.
- **Clustered bootstrap**: we resample whole procedures instead of single votes, because amendments to the same text
  are related.
- **Placebo test**: run the same test on dates where nothing happened; if it often "finds" effects, the test cannot
  tell events from noise.
- **Confound**: something that changes at the same time as the event and could explain the result.

## 3. Likely questions and answers

**Q: Why the Agreement Index and not just "% voting with the majority"?**
It is the standard measure in EP research (Hix, Noury & Roland 2005), it treats abstention as a real choice, and it
ranges from 0 to 1 whatever the number of options. Absent MEPs are excluded, so absence is never mistaken for
disagreement.

**Q: How did you select migration votes? Isn't the scope arbitrary?**
The team rule uses official tags (OEIL subjects and EuroVoc concepts). I found that tags are attached to whole
procedures, so a budget with a "migration control" tag brings 127 off-topic amendment votes. I reviewed all 142
procedures and proposed excluding 33 clear false positives. Every result is repeated with five scope definitions;
the conclusions are the same.

**Q: How many votes do you have?**
1,117 with the team rule, 652 after the proposed exclusions, from July 2019 to November 2026: 505 in term 9 and 147
in term 10. Behind them, about 800,000 individual MEP votes.

**Q: Is the gap difference statistically significant?**
Yes, very: the 95% bootstrap interval is 0.18–0.21 in term 9 and 0.31–0.36 in term 10, far from 0; groups are more
cohesive in 87% (term 9) and 99% (term 10) of votes.

**Q: Why not compare before and after the 2024 election?**
Because the "after" side is a different Parliament: different MEPs, ID dissolved, PfE and ESN created. Any difference
mixes composition and events. Our main event test is inside term 9.

**Q: The Ukraine result is significant at ±12 months. Why do you say inconclusive?**
Because it depends on the window: at ±24 months and over the full term it is zero. The year before the invasion
(2021) was unusually divided, the year after looks like 2019–2020, and the same test on arbitrary dates is
significant about half the time. Also, remote voting ended at the same moment, which changed who was present.

**Q: Did you choose windows to get significant results?**
No: we report ±6, 12, 18, 24 months and the full term together, plus every robustness variant in one plot. The text
explicitly says the notebook was run once before the interpretation was written.

**Q: Why are some quarters missing on the timeline?**
No migration roll-call vote happened then (e.g. summer recess quarters). We show gaps, never zeros, because no vote
does not mean zero cohesion.

**Q: Why does country cohesion move so much?**
Countries contain MEPs from opposite groups, so every polarising text splits them; and small delegations (6 MEPs)
jump in large steps. Group cohesion is stable because groups whip their members.

**Q: Could you prove an event caused a change?**
No. Our design is observational: agenda, participation and composition change together with events. We report
associations and test how fragile they are.

**Q: What about the 2015 refugee crisis?**
It is outside the data, which start in July 2019.

**Q: What does this mean for the forecast (Q4)?**
Group membership is the strongest and most stable signal, so past group positions are better predictors than
country. Any feature must use only information available before the vote (no current-vote counts or results).

**Q: How do you handle absent MEPs?**
Coded as missing, never as abstention or 0. They are excluded from the AI and from positions; absence is analysed
separately (it was about 2% during COVID remote voting and about 15% otherwise).

**Q: What is the biggest limitation?**
Few votes per period and strong clustering in a few texts: one resolution (Ceuta 2026, 69 votes) can be a whole quarter.
And the migration scope still needs team approval.

## 4. If I have only one sentence

"Across 2019–2026, MEPs vote on migration with their political group far more than with their country; what moves over
time is how divided national delegations are, and that follows the agenda more than any identifiable crisis."
