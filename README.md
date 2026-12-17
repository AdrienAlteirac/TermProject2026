# Country or political family?

**When the European Parliament votes on migration, do its members follow their country or their political
group? And did the invasion of Ukraine change that?**

[![Tests](https://github.com/AdrienAlteirac/TermProject2026/actions/workflows/tests.yml/badge.svg)](https://github.com/AdrienAlteirac/TermProject2026/actions/workflows/tests.yml)

**[Open the web app](https://adrienalteirac.github.io/TermProject2026/)** ·
[2-minute presentation](https://adrienalteirac.github.io/TermProject2026/story/) ·
[Poster (PDF)](docs/poster/rebuilt/poster_A0_print.pdf) ·
[Data and methods](docs/METHODS.md)

[![The web app: pick a country and see how its members vote](docs/images/web-app.png)](https://adrienalteirac.github.io/TermProject2026/)

## The answer

**Mostly their political group.** Take 100 members of the same group: 94 vote the same way. Take 100 members
from the same country: only 72 do.

After Russia invaded Ukraine in February 2022, members from the same country voted more alike for about a year.
Then it faded.

[HowTheyVote.eu](https://howtheyvote.eu) records who voted what: 25,962 roll-call votes and 18.4 million individual
choices since July 2019. We studied the 490 migration votes among them (383 in 2019–2024, 107 since 2024).

## Results

Agreement goes from 0 (a perfect three-way split) to 1 (everybody votes the same). It is the
[Agreement Index](docs/METHODS.md#e-agreement-index-srcpositionspy) of Hix, Noury and Roland (2005).
MEP means Member of the European Parliament.

### 1. MEPs follow their group

| | 2019–2024 | 2024–now |
|---|---|---|
| Agreement inside a political group | **0.89** | **0.92** |
| Agreement inside a country | 0.71 | 0.58 |
| Votes that break from the group | 6.1% | 5.3% |
| … of which follow the national party | 69% | 65% |
| … of which follow the country against the party | 7% | 10% |

### 2. Coalitions follow the groups, not the borders

We place each MEP on a map from their votes alone, then let the computer look for coalitions. It finds 2 in
2019–2024 and 3 since 2024. How often can we guess an MEP's coalition?

| | 2019–2024 | 2024–now |
|---|---|---|
| knowing nothing (the biggest coalition) | 78% | 42% |
| knowing the country | 79% | 49% |
| knowing the political group | **98%** | **97%** |

### 3. After the invasion of Ukraine, countries pulled together for a year

| Before and after 24 February 2022, in the 2019–2024 Parliament | Year before | Year after | All before | All after |
|---|---|---|---|---|
| Agreement inside a country | 0.68 | **0.79** | 0.72 | 0.70 |
| Agreement inside a political group | 0.89 | 0.91 | 0.89 | 0.90 |
| Number of votes | 161 | 47 | 259 | 124 |

Poland is a clear exception to "the group wins": its MEPs broke from their group more often after the
invasion, from 2.4% to 7.0% of their votes, mostly on the EU Asylum Pact.

### 4. Who wrote an amendment says a lot about its future

An amendment is a proposal to change a text. This part uses all 5,180 amendments since January 2024, **on every
topic**: only 82 are about migration, too few to learn from. The models learn from the oldest 70% and are tested
on the newest 30%. Score: macro F1, where 1 is perfect.

| | Tested on | Always the same answer | Decision tree | Logistic regression |
|---|---|---|---|---|
| Does it pass? All topics | 1,555 | 0.45 | **0.76** | 0.72 |
| Does it pass? Migration only | 69 | 0.42 | 0.42 | 0.70 |
| Does a group back it? All topics | 12,108 | 0.38 | 0.72 | **0.88** |
| Does a group back it? Migration only | 552 | 0.36 | 0.63 | **0.88** |

On migration alone, the decision tree does no better than always answering "rejected".

## Which data answers which question

Everything comes from one source, HowTheyVote.eu, published as 19 linked tables. Questions 1 to 3 use the same
490 migration votes. **Question 4 is the only one on all topics.**

| Question | Tables we use | What we keep |
|---|---|---|
| **Choosing the migration votes** | `votes` + official subjects (`oeil_subject_votes`) + keywords (`eurovoc_concept_votes`) | 490 votes |
| **1.** Group or country? | `votes` + `member_votes` (who voted what, with their country, group and party that day) + `national_parties` | 490 votes, 347,060 individual records |
| **2.** Which coalitions? | `votes` + `member_votes` + `members` (names) | MEPs present in at least half of the votes: 701 in 2019–2024, 610 since 2024 |
| **3.** Did the invasion change it? | same as question 1, with the date of each vote | the 383 votes of 2019–2024 for before and after; all 490 for the timeline |
| **4.** Can we predict amendments? | `votes` (the result) + `amendment_authors_votes` (who wrote it) + `member_votes` (which groups backed it) | 5,180 amendments on all topics since January 2024, 82 on migration |

<details>
<summary>What is in each table</summary>

| Table | One row is | Used for |
|---|---|---|
| `votes` | a roll-call vote: date, title, result, counts, whether it is the final vote | everything |
| `member_votes` | one MEP on one vote, with their country, group and position on that day | questions 1 to 4 |
| `oeil_subject_votes` | a vote and its official subject code | finding the migration votes |
| `eurovoc_concept_votes` | a vote and its EuroVoc keyword | finding the migration votes |
| `responsible_committee_votes` | a vote and the committee in charge | checking the migration votes |
| `national_parties` | a national party | who MEPs follow when they break, Poland |
| `amendment_authors_votes` | an amendment and who wrote it | question 4 |
| `members`, `countries`, `groups` | an MEP, a country, a group | names on the maps and in the web app |

`make data` downloads the raw files into `data/raw/`; they are too big for Git (`member_votes` alone is about
850 MB once unzipped). From them, `src/` builds smaller tables in `data/processed/`:
[the list is here](docs/METHODS.md#2-tables-we-build).

</details>

The maps use [separate border files](#sources-and-licences). Every column is described in
[Data and methods](docs/METHODS.md#1-source-data).

## What these results cannot say

- **No proof of cause.** The texts voted before and after the invasion are not the same, and the year after has
  only 47 votes on 13 texts. Something changed; we cannot say the war caused it.
- **Two different Parliaments.** The 2024 election brought new MEPs and new groups, so a change after 2024 can
  simply come from new people.
- **Few recent texts.** 86 of the 107 votes since 2024 come from two resolutions, and the 69 migration amendments
  in the test come from the same two, voted on one day.
- **Only recorded votes.** A vote by show of hands leaves no names, so it is not in the data.
- **Our definition of migration is a rule**, not a reading of each text. A few selected texts are only partly
  about migration ([rule C](docs/METHODS.md#c-migration-votes-srcscopepy)).

## Run it yourself

You need Git, about 1 GB of free disk space, and **Python 3.14**.

```bash
git clone https://github.com/AdrienAlteirac/TermProject2026.git
cd TermProject2026
```

Install, with [uv](https://docs.astral.sh/uv/) (it also fetches Python 3.14 if you don't have it):

```bash
uv venv --python 3.14
uv pip install -r requirements.txt
```

or with plain Python:

```bash
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Then rebuild everything, from the download to the web app:

```bash
make all
```

<details>
<summary>On Windows, or without <code>make</code></summary>

Create the environment with `py -3.14 -m venv .venv`, activate it with `.venv\Scripts\activate`, install with
`python -m pip install -r requirements.txt`, then run these lines in order:

```bash
python -m src.download
python -m src.scope
python -m src.positions
python -m src.amendments
python -m jupyter nbconvert --to notebook --execute --inplace notebooks/20_group_vs_country.ipynb notebooks/30_blocs_pca.ipynb notebooks/40_time_events.ipynb notebooks/50_forecast.ipynb
python -m src.poster_figures
python -m src.export_site
python -m pytest
```

</details>

Or one step at a time:

| Command | What it does |
|---|---|
| `make data` | downloads the votes (about 100 MB) and builds the tables |
| `make analysis` | runs the four notebooks |
| `make poster` | draws the poster charts at print size |
| `make site` | writes the numbers of the web app |
| `make test` | checks the rules, and that every number in this README matches the data |
| `make app` | opens the web app on http://localhost:8000 |
| `make clean` | deletes the downloaded and built data |

To only look at the web app, open `docs/index.html` in a browser. It works offline.

**Newer data.** The project uses the release of 12 December 2026, so everybody gets the same numbers. To use a
newer one, change `RELEASE` in [`src/config.py`](src/config.py) and run `make all`. The tests will list each
sentence of this README that is no longer true.

## What is where

```
src/            the pipeline: download, choose the migration votes, build the tables, export
notebooks/      the analyses: 20 (groups or countries), 30 (coalitions), 40 (Ukraine), 50 (amendments)
tests/          the rules on small examples, and the numbers of this README
docs/           the website (GitHub Pages) and the documents
  index.html, site/   the web app: plain HTML, CSS and JavaScript, no library
  story/              the 2-minute presentation
  poster/             the poster and all the charts
  METHODS.md          the data, the rules and the methods in detail
data/manual/    hand-made inputs; downloaded and built data also land in data/, outside Git
assets/         country borders for the maps
```

## Team

[Adrien Alteirac](https://github.com/AdrienAlteirac) ·
[Hanane Elouchefoune](https://github.com/Elouchefoune-Hanane) ·
[Ali Reza Khorami](https://github.com/khoramism)

Term project for *Data Science for Collective Decision Making*, Master MIAGE 2IS, Université Toulouse 1 Capitole,
December 2026.

## Sources and licences

- **Votes:** [HowTheyVote.eu](https://howtheyvote.eu), [Open Database License](https://opendatacommons.org/licenses/odbl/1-0/).
  The tables we publish from it (`docs/site/data.js`) are under the same licence.
- **Country borders:** [Natural Earth](https://www.naturalearthdata.com) (public domain), and
  [map-of-europe](https://github.com/leakyMirror/map-of-europe) for `assets/europe.geojson` (CC BY-SA).
- **Fonts of the website:** Fraunces and Inter, SIL Open Font License.
- **Our code:** no licence chosen yet. Ask us before you reuse it.
- **Agreement Index:** Hix, S., Noury, A. and Roland, G. (2005). Power to the parties: cohesion and competition in
  the European Parliament, 1979–2001. *British Journal of Political Science*, 35(2), 209–234.
