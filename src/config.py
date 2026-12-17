"""
Shared settings for the whole project (docs/PLAN.md, section 2.4).

Every script and notebook imports from here, so a rule is written once.
If you change a value here, rerun `make data`.
"""

from pathlib import Path

import pandas as pd

# --------------------------------------------------------------------------- #
# Paths
# --------------------------------------------------------------------------- #

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"              # HowTheyVote CSVs (not in git)
PROCESSED_DIR = ROOT / "data" / "processed"  # tables we build (not in git)
MANUAL_DIR = ROOT / "data" / "manual"        # hand-made files (in git)
POSTER_DIR = ROOT / "docs" / "poster"        # poster figures

# --------------------------------------------------------------------------- #
# Source data
# --------------------------------------------------------------------------- #

# GitHub API address of the newest HowTheyVote data release
RELEASE_API = "https://api.github.com/repos/HowTheyVote/data/releases/latest"

# Country shapes for the maps: Natural Earth, 1:50m, public domain (naturalearthdata.com)
SHAPES_URL = "https://naciscdn.org/naturalearth/50m/cultural/ne_50m_admin_0_countries.zip"
SHAPES_FILE = RAW_DIR / "ne_50m_admin_0_countries.zip"

# --------------------------------------------------------------------------- #
# 2.4 A - Vote coding. Absent (DID_NOT_VOTE) is NOT abstention: it becomes NaN.
# --------------------------------------------------------------------------- #

VOTE_VALUE = {
    "FOR": 1.0,
    "AGAINST": -1.0,
    "ABSTENTION": 0.0,
    "DID_NOT_VOTE": float("nan"),
}

# --------------------------------------------------------------------------- #
# 2.4 B - Terms. Term 10 starts on 16 July 2024.
# --------------------------------------------------------------------------- #

TERM10_START = pd.Timestamp("2024-07-16")


def term_of(timestamp: pd.Series) -> pd.Series:
    """Return 9 or 10 for each vote date."""
    return (timestamp >= TERM10_START).map({True: 10, False: 9})


# --------------------------------------------------------------------------- #
# 2.4 C - Migration scope
# --------------------------------------------------------------------------- #

# OEIL subject codes (Legislative Observatory). Exact codes, not prefixes.
MIGRATION_OEIL = {
    "7.10": "Free movement and integration of third-country nationals",
    "7.10.04": "External borders crossing and controls, visas",
    "7.10.06": "Asylum, refugees, displaced persons; AMIF",
    "7.10.08": "Migration policy",
}

# EuroVoc concept ids (kept as text: some ids look like "c_ff638149").
MIGRATION_EUROVOC = {
    "1302": "immigration",
    "1462": "integration of migrants",
    "185": "migration control",
    "1909": "migration",
    "1911": "return migration",
    "1913": "forced migration",
    "1915": "illegal migration",
    "2509": "migration policy",
    "259": "migratory movement",
    "2867": "political asylum",
    "2986": "refugee",
    "2991": "political refugee",
    "3320": "migrant",
    "447958": "European Union Agency for Asylum",
    "5540": "border control",
    "5597": "right of asylum",
    "5649": "external border of the EU",
    "6541": "EU migration policy",
    "8439": "Frontex",
    "c_ff638149": "asylum seeker",
    "c_0894af6b": "internally displaced person",
}

# Title words: they select a vote only together with a EuroVoc concept.
# LIBE committee: recorded, but never selects a vote.
MIGRATION_COMMITTEE = "LIBE"
MIGRATION_TITLE_WORDS = r"migr|asyl|refug|border|return|frontex|visa"

# --------------------------------------------------------------------------- #
# 2.4 D / F - Groups and parties
# --------------------------------------------------------------------------- #

# One old code for The Left appears on a single vote (3 MEPs): same group.
GROUP_CODE_FIX = {"GUE_NGL_1995_0": "GUE_NGL"}

# Non-attached members (NI) are not a group with a common line, so they have no
# "group position" to follow or leave. They are left out of the group measures of Q1
# (they still count in their country). Decided by Ali for Q1, 16 Dec.
NO_GROUP_LINE = {"NI"}

# In national_parties, independents of one country share one id ("Independent").
# They are not a party: we treat them as having no national party.
NO_PARTY_LABELS = {"Independent", "Indépendant", "Indépendent", "Independiente", "-"}

# --------------------------------------------------------------------------- #
# 2.4 G - Events drawn on the timelines
# --------------------------------------------------------------------------- #

EVENTS = {
    "2022-02-24": "Russia invades Ukraine",
    "2024-04-10": "Asylum and Migration Pact adopted",
    "2024-06-09": "EU election",
    "2024-07-16": "Term 10 starts",
}
