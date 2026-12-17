# EU storytelling: European Parliament migration voting

A two-minute, five-scene interactive presentation. It introduces the research question:

> **On migration, do Members of the European Parliament vote with their political group or with their country, and do crises change that?**

The site is plain HTML, CSS, JavaScript and SVG, with no build step and no external requests. Fonts and map data are bundled in `assets/`, so it works fully offline.

```
eu-storytelling/
├── index.html          the five scenes + sources panel
├── styles.css          visual identity, scene layouts, transitions
├── script.js           animations, interactions, navigation, auto mode
├── assets/
│   ├── map-data.js     projected SVG paths of the EU-27 (Natural Earth 1:50m)
│   └── fonts/          Fraunces + Inter (SIL Open Font License)
├── speaker_notes.md    ~235-word script synced to every click
└── README.md
```

## Launch locally

**Option A (simplest):** double-click `index.html`. It opens in your browser from the file system. Chrome, Edge, Firefox and Safari all work.

**Option B (recommended for the real talk):** serve the folder:

```bash
cd eu-storytelling
python3 -m http.server 8000
# then open http://localhost:8000
```

Test on the classroom laptop before the talk. Use the latest Chrome or Edge if you can.

## Fullscreen

Press **F**, or click **⛶** in the control bar (bottom right). Press **F** or **Esc** to leave.
The 1600×900 stage scales to any screen. On 16:10 or 4:3 projectors it letterboxes on the cream background.

## Navigation

| Action | Keys / control |
|---|---|
| Next build / next scene | **→**, **Space**, **Enter**, **Page Down** (clicker), or **›** |
| Previous | **←**, **Page Up**, **Backspace**, or **‹** |
| Jump to scene | **1**–**5** |
| Restart | **R**, **Home**, or **↺** |
| Last frame | **End** |
| Sources and notes | **S** or the **Sources** button (**Esc** closes) |

Each scene has a few builds, 14 clicks in total. The gold progress bar at the very bottom shows where you are. Each segment's width matches that scene's share of the 120 seconds.
The control bar stays faint until you move the mouse.

**Interactions during the talk**

- Scene 1: hover a country to see its name.
- Scene 3 (third build): click any seat to show that fictional MEP's three identities.
- Scene 4 (first build): click **FOR**, **AGAINST** or **ABSTAIN**. Then press **→** to continue. Space advances; it does not click the button again.

## Automatic mode (exactly 120 s)

Press **A** or click **▶ Auto 2:00**. The presentation restarts and plays the whole story by itself in 120 seconds:
Scene 1 for 15 s, Scene 2 for 20 s, Scene 3 for 25 s, Scene 4 for 35 s, Scene 5 for 25 s. Builds are spread evenly within each scene.
A countdown replaces the button label. Press **A** again, or use any manual navigation key, to stop auto mode and keep the current position. Manual mode is the default.
In auto mode, nothing is chosen in the vote. You can still click a vote option while it runs.

## Accuracy notes

- Institutional statements were checked against official sources (europarl.europa.eu, consilium.europa.eu, european-union.europa.eu, Eurostat glossary). They are listed in the Sources panel.
- **Illustrative content is labelled on screen:** all MEPs, seat counts, votes, voting patterns, the crisis scenario and the Q1–Q4 visuals are fictional. No research findings, accuracies or causal claims are shown.
- Scene 3 uses **real party → group links** for the 2024–2029 term (e.g. CDU → EPP, Fratelli d'Italia → ECR, Movimento 5 Stelle → The Left, Polska 2050 → Renew Europe). Affiliations can change during a term, so recheck them on [europarl.europa.eu/meps](https://www.europarl.europa.eu/meps/en/home) close to the talk.
- Q3 event markers are real events, shown for context only: COVID-19 (2020), Russia's full-scale invasion of Ukraine (Feb 2022), and the Parliament's April 2024 vote on the Pact on Migration and Asylum.
- Scene 5 dataset figures (25,962 roll-call votes, ≈18.4 million records, Jul 2019–Nov 2026, two terms) come from your project. They are labelled as the original dataset before migration filtering. HowTheyVote.eu's public counter changes weekly, so the site does not cross-check them.
- The map shows the EU-27 only. The UK, Switzerland and Norway are drawn as non-EU context. Overseas regions (e.g. the Canary Islands, French overseas departments) are left off for readability, and the tag on screen says so.

## Rebuilding the map (optional)

`assets/map-data.js` is pre-generated, so you don't need this. It was built from `world-atlas` (Natural Earth 1:50m) with `d3-geo` (Lambert azimuthal equal-area projection centred on Europe).
