# Poster and charts

| Files | What they are |
|---|---|
| [`rebuilt/poster_A0_print.pdf`](rebuilt/poster_A0_print.pdf) | the poster, ready to print: A0 portrait, one page |
| `a0/brief_1_cohesion.png`, `a0/brief_4_poland_epp.png` | its two charts, drawn at their printed size (`make poster`) |
| `a0/p1` to `a0/p8` | a fuller set at print size, to answer questions (`make poster`) |
| `q1_` to `q4_` | the charts of the notebooks, one prefix per question (`make analysis`) |

## Numbers: all recomputed from the repository data

Every number on the poster was recomputed from `data/processed/` with the project's own code before layout.

- **Section 1:**
  - **Agreement Index:** 0.89 / 0.71 (383 roll calls) and 0.92 / 0.58 (107).
  - **Two resolutions = 86 of 107 votes:** Ceuta 69 and narco-trafficking 17.
- **Section 2:**
  - **Cluster assignment rates:** 78/79/98 and 42/49/97.
  - **Members:** 665 and 588 without non-attached members; the maps show 701 and 610.
- **Section 3:**
  - **12-month window:** 161 / 47 roll calls, 20 / 13 procedures.
    - National delegations 0.68 → 0.79; political groups 0.89 → 0.91.
    - Change +0.11, procedure-clustered 95% interval +0.05 to +0.20.
  - **Full term split at the invasion:** 259 / 124 roll calls. Delegations 0.72 → 0.70; groups 0.89 → 0.90.
- **Section 4:**
  - **EPP, nine final Asylum Pact votes:** Polish 3 of 119, German 259 of 259, all EPP 1,140 of 1,372. All EPP also includes 42 abstentions.
  - **Departure rates:** Polish 2.4% → 7.0%; others 6.4% → 6.2%.
- **Section 5:**
  - **Data:** 82 of 5,180 amendments concern migration. The test set has 1,555 amendments (69 on migration) and 12,108 pairs (552 on migration).
  - **Macro F1:** 0.76 is 0.765; 0.42 is 0.415.
  - **The 69 migration test amendments** all come from two resolutions on 17 Sep 2026.

## What was checked in the exported PDF

- **Page:** A0 portrait (2384 × 3370 pt), one page. Margins are 30 mm, with two 380 mm columns and a 21 mm gutter.
- **Text size:** at least 26 pt everywhere. Title 92 pt, headings 44 pt, body 32 pt, secondary text 26 pt. Chart text is drawn at 26–42 pt.
- **Images:** placed at 298–300 ppi at final size and not stretched. Canva trims about 1 mm at the chart edges; nothing is cut.
- **Fonts:** Arial, embedded. The selectable-text reading order starts with the title, then scope, byline and section 1.
- **Contrast on white:**
  - Body ink 14.3:1, grey text 7.5:1.
  - Blue bars 7.2:1, orange bars 6.2:1, grey bar 4.5:1.
- **Grayscale:** in grayscale the blue and orange bars become almost the same grey, so the national-delegation bars carry a light hatching. Every bar also has its own written label.

## Not tested

- **Physical print:** no 100% print of the densest section, no 1 m and 2 m viewing test, no grayscale print.
- **Screen reader:** the PDF's reading order was not tested with one.
- **Reader tests:** can somebody who has never seen the poster name its main point in 5 seconds, and say what 0.76 measures?
