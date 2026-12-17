"""Every number printed in README.md is recomputed here from docs/site/data.js, the file the
pipeline writes for the web app. If the data or a rule changes, these tests say which
sentence of the README is no longer true. They need no download."""

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
DATA = json.loads((ROOT / "docs/site/data.js").read_text(encoding="utf-8").split("window.DATA = ")[1].rstrip(";\n"))


def row(*cells) -> str:
    return "| " + " | ".join(cells) + " |"


def in_readme(text: str) -> None:
    plain = README.replace("**", "")
    assert text in plain, f"README.md should contain: {text}"


def breaks(periods, country=None) -> dict:
    """Breaks from the group over some periods, for all MEPs or for one country."""
    rows = [r for r in DATA["breaks"]["countries"] if r["period"] in periods and country in (None, r["code"])]
    total = sum(r["breaks"] for r in rows)
    kinds = {k: sum(r["types"].get(k, 0) for r in rows) / total for k in ("party_and_country", "party_only", "country_only")}
    return {"rate": total / sum(r["judged"] for r in rows),
            "party": kinds["party_and_country"] + kinds["party_only"], "country": kinds["country_only"]}


TERMS = (["before", "after"], ["term10"])      # 2019-2024, then 2024-now


def test_size_of_the_study():
    votes = DATA["counts"]
    assert len(DATA["votes"]) == votes["votes"] == votes["term9"] + votes["term10"]
    in_readme(f"{votes['votes']} migration votes")
    in_readme(f"{DATA['totals']['votes']:,} roll-call votes")
    in_readme(f"{DATA['totals']['mep_votes'] / 1e6:.1f} million")
    in_readme(f"{votes['term9']} in 2019–2024, {votes['term10']} since 2024")


def test_q1_groups_and_countries():
    mean = [DATA["unity"]["mean"][t] for t in ("9", "10")]
    in_readme(row("Agreement inside a political group", *(f"{m['groups']:.2f}" for m in mean)))
    in_readme(row("Agreement inside a country", *(f"{m['countries']:.2f}" for m in mean)))
    people = [round(100 * (2 * DATA["unity"]["mean"]["10"][k] + 1) / 3) for k in ("groups", "countries")]
    in_readme(f"{people[0]} vote the same way")
    in_readme(f"only {people[1]} do")


def test_q1_breaks():
    both = [breaks(t) for t in TERMS]
    in_readme(row("Votes that break from the group", *(f"{b['rate']:.1%}" for b in both)))
    in_readme(row("… of which follow the national party", *(f"{b['party']:.0%}" for b in both)))
    in_readme(row("… of which follow the country against the party", *(f"{b['country']:.0%}" for b in both)))


def test_q2_coalitions():
    cells = {"knowing nothing (the biggest coalition)": [], "knowing the country": [], "knowing the political group": []}
    for term in ("9", "10"):
        meps = [m for m in DATA["map"][term] if m["g"] != "NI"]
        for label, key in zip(cells, (None, "c", "g")):
            groups = {}
            for m in meps:
                groups.setdefault(m.get(key), []).append(m["k"])
            right = sum(max(ks.count(k) for k in set(ks)) for ks in groups.values())
            cells[label].append(f"{right / len(meps):.0%}")
    for label, shares in cells.items():
        in_readme(row(label, *shares))
    assert [len(DATA["coalitions"][t]) for t in ("9", "10")] == [2, 3]


def test_q3_invasion_and_poland():
    for label, key in (("Agreement inside a political group", "groups"), ("Agreement inside a country", "countries")):
        numbers = DATA["invasion"]["year"][key] + DATA["invasion"]["term"][key]
        in_readme(row(label, *(f"{n:.2f}" for n in numbers)))
    in_readme(row("Number of votes", *map(str, DATA["invasion"]["year"]["votes"] + DATA["invasion"]["term"]["votes"])))
    before, after = (breaks([p], "POL")["rate"] for p in ("before", "after"))
    in_readme(f"from {before:.1%} to {after:.1%}")


@pytest.mark.parametrize("label, target, subset", [
    ("Does it pass? All topics", "(a)", "all"), ("Does it pass? Migration only", "(a)", "migration"),
    ("Does a group back it? All topics", "(b)", "all"), ("Does a group back it? Migration only", "(b)", "migration"),
])
def test_q4_scores(label, target, subset):
    rows = [s for s in DATA["amendments"]["scores"] if s["target"].startswith(target) and s["subset"].startswith(subset)]
    score = {s["model"].split()[0]: s["macro_f1"] for s in rows}
    in_readme(row(label, f"{rows[0]['n']:,}", *(f"{score[m]:.2f}" for m in ("baseline", "decision", "logistic"))))


def test_q4_number_of_amendments():
    migration = sum(v["kind"] == "amendment" for v in DATA["votes"])
    in_readme(f"{DATA['amendments']['total']:,} amendments")
    in_readme(f"{migration} are about migration")


def test_which_data_answers_which_question():
    in_readme(f"{DATA['counts']['mep_votes']:,} individual records")
    in_readme(f"{len(DATA['map']['9'])} in 2019–2024, {len(DATA['map']['10'])} since 2024")
    in_readme(f"the {DATA['counts']['term9']} votes of 2019–2024")


def test_links_to_files_exist():
    """No dead link inside the repository, in the README and the documents."""
    for page in [ROOT / "README.md", *(ROOT / "docs").glob("*.md"), ROOT / "docs/poster/README.md"]:
        for link in re.findall(r"(?:\]\(|src=\")([^)\"#]+)", page.read_text(encoding="utf-8")):
            if not link.startswith(("http", "mailto")):
                assert (page.parent / link).exists(), f"{page.name} links to a missing file: {link}"
