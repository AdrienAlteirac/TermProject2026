"""One place for paths, term dates, vote coding and migration codes (docs/PLAN.md 2.4).

Every script and notebook imports from here, so a rule changes in one place only.
Items marked PROPOSED still need team approval (see docs/PLAN.md).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

# --------------------------------------------------------------------------- #
# Paths (relative to the repository root, whatever the current directory is)
# --------------------------------------------------------------------------- #
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
MANUAL = ROOT / "data" / "manual"
POSTER = ROOT / "docs" / "poster"

# --------------------------------------------------------------------------- #
# Terms (PLAN 2.4 B, CHECKED)
# --------------------------------------------------------------------------- #
TERM_10_START = pd.Timestamp("2024-07-16")


def term_of(ts: pd.Series) -> pd.Series:
    """Term 9 before 2024-07-16, term 10 from that day."""
    return pd.Series(np.where(ts >= TERM_10_START, 10, 9), index=ts.index, dtype="int8")


# --------------------------------------------------------------------------- #
# Vote coding (PLAN 2.4 A, fixed by the course). DID_NOT_VOTE -> NaN, never 0.
# --------------------------------------------------------------------------- #
POSITIONS = ["FOR", "AGAINST", "ABSTENTION", "DID_NOT_VOTE"]
VALUE = {"FOR": 1.0, "AGAINST": -1.0, "ABSTENTION": 0.0, "DID_NOT_VOTE": np.nan}

# --------------------------------------------------------------------------- #
# Migration scope (PLAN 2.4 C, PROPOSED). Codes are text: read them as str.
# --------------------------------------------------------------------------- #
OEIL_CODES = ["7.10", "7.10.04", "7.10.06", "7.10.08"]
EUROVOC_IDS = [
    "1302", "1462", "185", "1909", "1911", "1913", "1915", "2509", "259", "2867", "2986",
    "2991", "3320", "447958", "5540", "5597", "5649", "6541", "8439",
    "c_ff638149", "c_0894af6b",
]
LIBE = "LIBE"
TITLE_PATTERN = r"migr|asyl|refug|border|return|frontex|visa"

# Migration sub-topic of each selected code (used to describe votes, never to select them).
# PROPOSED grouping, built from the code labels in oeil_subjects / eurovoc_concepts.
TOPIC_OF_OEIL = {
    "7.10": "integration_legal",        # free movement and integration of third-country nationals
    "7.10.04": "borders_visas",         # external borders crossing and controls, visas
    "7.10.06": "asylum_refugees",       # asylum, refugees, displaced persons, AMIF
    "7.10.08": "migration_policy",      # migration policy
}
TOPIC_OF_EUROVOC = {
    "1462": "integration_legal",        # integration of migrants
    "5540": "borders_visas", "5649": "borders_visas", "8439": "borders_visas",
    "2867": "asylum_refugees", "2986": "asylum_refugees", "2991": "asylum_refugees",
    "5597": "asylum_refugees", "447958": "asylum_refugees", "c_ff638149": "asylum_refugees",
    "1913": "asylum_refugees", "c_0894af6b": "asylum_refugees",
    "1302": "migration_policy", "185": "migration_policy", "1909": "migration_policy",
    "1911": "migration_policy", "1915": "migration_policy", "2509": "migration_policy",
    "259": "migration_policy", "3320": "migration_policy", "6541": "migration_policy",
}
TOPICS = ["asylum_refugees", "borders_visas", "migration_policy", "integration_legal"]

# --------------------------------------------------------------------------- #
# Vote type (PROPOSED definition of is_amendment, works for all years).
# `amendment_number` exists only from 2024, but `description` carries "Am 12" in every year.
# --------------------------------------------------------------------------- #
AMENDMENT_PATTERN = r"(?i)\bam\s*\d"

# Procedure families, to describe the mix of votes in a period.
PROCEDURE_FAMILY = {
    "COD": "legislative", "CNS": "legislative", "NLE": "legislative", "APP": "legislative",
    "REG": "legislative", "DEA": "legislative", "RPS": "legislative", "ACI": "legislative",
    "RSP": "resolution", "INI": "resolution", "INL": "resolution", "RSO": "resolution",
    "INS": "resolution",
    "BUD": "budget_discharge", "DEC": "budget_discharge", "BUI": "budget_discharge",
}

# --------------------------------------------------------------------------- #
# Collective positions (PLAN 2.4 D, PROPOSED)
# --------------------------------------------------------------------------- #
MIN_PRESENT = 2   # units with fewer present members get no position and no Agreement Index
NON_ATTACHED = "NI"  # not a political group: kept in the tables, left out of group means in Q3

SEED = 2026
