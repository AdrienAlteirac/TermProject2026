# Term Project 2026: How the European Parliament votes

Data Science for Collective Decision Making, term project by Adrien, Hanane and Ali.

We study roll-call votes of the European Parliament in **Term 10** (from 16 July 2024) on three topics,
using the [HowTheyVote.eu](https://howtheyvote.eu) open data export:

| Topic | OEIL subject codes |
|---|---|
| Climate and energy | 3.60, 3.70 |
| Social policy | 4.10, 4.15, 1.20.02 |
| Migration | 7.10 |

Plan: data analysis, then a simple dashboard (Streamlit), then a poster.

## Setup (Windows, VS Code)

You need [Git](https://git-scm.com/download/win) and [Python 3.14](https://www.python.org/downloads/) (64-bit).

```powershell
git clone https://github.com/<owner>/TermProject2026.git
cd TermProject2026
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Open the folder in VS Code. It picks up `.venv` automatically (see `.vscode/settings.json`).
If it does not, press `Ctrl+Shift+P`, run **Python: Select Interpreter** and choose `.venv`.

If PowerShell refuses to activate the venv, run this once:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

## Data

The data is **not** in git (`member_votes.csv` alone is about 850 MB).

1. Download `export.zip` from the [latest HowTheyVote release](https://github.com/HowTheyVote/data/releases/latest).
2. Unzip the CSV files into `data/raw/` (so you have `data/raw/votes.csv`, `data/raw/member_votes.csv`, ...).
3. Run the preprocessing:

```powershell
.\.venv\Scripts\python.exe preprocessing.py
```

It writes clean Parquet files to `data/processed/`:

- `member_votes_term10_topics.parquet`: one row per MEP per selected vote, with group, country,
  topic and a numeric `vote_value` (FOR = 1, AGAINST = -1, ABSTENTION = 0, DID_NOT_VOTE = empty)
- `votes_term10_topics.parquet`: one row per selected vote, with counts, margin, amendment authors
  and the groups required for a majority
- `members`, `groups`, `countries`, `group_memberships`, `national_parties`: reference tables

The big `member_votes.csv` is filtered with DuckDB directly on disk, so it never has to fit in memory.

## Repository layout

```
preprocessing.py     load, filter, join, clean, save
requirements.txt     pinned packages (tested on Windows, Python 3.14)
data/raw/            HowTheyVote CSVs (ignored by git)
data/processed/      Parquet output (ignored by git)
```

## Working together

- Pull before you start: `git pull`
- Work on a branch for bigger changes: `git switch -c my-feature`
- Never commit data files; `.gitignore` already blocks them.
