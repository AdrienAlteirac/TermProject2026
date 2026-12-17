"""The rules of docs/METHODS.md on tiny examples whose answer we can work out by hand.
These tests need no data."""

import pandas as pd
import pytest

from src.config import VOTE_VALUE, term_of
from src.positions import agreement_index, build_defections, plurality, rest_of_unit, unit_positions


def counts(yes, no, abstain):
    return pd.DataFrame({"n_for": [yes], "n_against": [no], "n_abst": [abstain]})


def ballots(rows):
    """MEP votes from (member, group, country, party, position)."""
    table = pd.DataFrame(rows, columns=["member_id", "group_code", "country_code", "national_party_id", "position"])
    return table.assign(vote_id=1, term=9, national_party_short_label="")


def test_absent_is_not_abstaining():
    assert VOTE_VALUE["ABSTENTION"] == 0
    assert pd.isna(VOTE_VALUE["DID_NOT_VOTE"])


def test_terms_change_on_16_july_2024():
    days = pd.Series(pd.to_datetime(["2024-07-15 23:59", "2024-07-16 00:00"]))
    assert term_of(days).tolist() == [9, 10]


@pytest.mark.parametrize("votes, index", [
    ((10, 0, 0), 1.0),       # everybody agrees
    ((5, 5, 5), 0.0),        # a perfect three-way split
    ((8, 2, 0), 0.7),        # (8 - 2 / 2) / 10
    ((0, 0, 4), 1.0),        # everybody abstains: that is agreeing too
])
def test_agreement_index(votes, index):
    assert agreement_index(counts(*votes)).iloc[0] == pytest.approx(index)


def test_one_member_has_no_index():
    assert pd.isna(agreement_index(counts(1, 0, 0)).iloc[0])


def test_index_as_a_number_of_people():
    """The web app says "94 of 100 vote the same way": share = (2 x index + 1) / 3, exactly."""
    for votes in [(94, 6, 0), (50, 30, 20), (1, 2, 4)]:
        assert (2 * agreement_index(counts(*votes)).iloc[0] + 1) / 3 == pytest.approx(max(votes) / sum(votes))


def test_position_is_the_most_common_choice_and_a_tie_is_none():
    assert plurality(counts(3, 2, 1)).iloc[0] == "FOR"
    assert pd.isna(plurality(counts(3, 3, 1)).iloc[0])
    assert pd.isna(plurality(counts(0, 0, 0)).iloc[0])


def test_absent_members_do_not_change_a_position():
    table = unit_positions(ballots([(1, "EPP", "POL", 1, "FOR"), (2, "EPP", "POL", 1, "FOR"),
                                    (3, "EPP", "POL", 1, "DID_NOT_VOTE")]), "group_code")
    row = table.iloc[0]
    assert (row["position"], row["n_present"], row["n_absent"], row["ai"]) == ("FOR", 2, 1, 1.0)


def test_nobody_follows_themselves():
    """An MEP is taken out before we look at what the rest of their party did."""
    rest = rest_of_unit(ballots([(1, "EPP", "POL", 7, "AGAINST")]), "national_party_id")
    assert rest["n_others"].iloc[0] == 0
    assert pd.isna(rest["position"].iloc[0])


def test_types_of_breaks():
    group = [(i, "EPP", "DEU", 100, "FOR") for i in range(10)]
    mv = ballots(group + [
        (20, "EPP", "POL", 1, "AGAINST"), (21, "EPP", "POL", 1, "AGAINST"),      # with party and country
        (30, "EPP", "ITA", 2, "AGAINST"), (31, "EPP", "ITA", pd.NA, "FOR"),      # alone in their party that day
        (40, "NI", "DEU", pd.NA, "AGAINST"),                                     # no group: never judged
    ])
    breaks = build_defections(mv, unit_positions(mv, "group_code")).set_index("member_id")["defection_type"]
    assert breaks.to_dict() == {20: "party_and_country", 21: "party_and_country", 30: "no_party_peer"}
