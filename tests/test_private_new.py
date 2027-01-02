"""The new page Private Market, visitor_tools/private.js, which private_loans.js starts."""

import json
import re
import subprocess

import pytest

import private_loans_view as view
import tool_data as data

TOOLS = data.DATA_DIR.parent / "visitor_tools"
SCRIPT = (TOOLS / "private.js").read_text()


def _run(code, given=None):
    source = SCRIPT.replace("export default ", "const page = ")
    return json.loads(subprocess.run(["node"], input=f"{source}\nconst given = {json.dumps(given)};\nconsole.log(JSON.stringify({code}));", capture_output=True, text=True, check=True).stdout)


@pytest.fixture(scope="module")
def found():
    return json.loads(data.PRIVATE_LOANS_FILE.read_text())


def test_style_is_part_of_the_script():
    assert "/* private.css */" not in view.script() and ".hero" in view.script() and "--bar-full" in view.script()


def test_older_page_starts_it_and_hands_over_what_it_uses():
    given = re.search(r"tools: \{(.*?)\} \}\)", (TOOLS / "private_loans.js").read_text())[1]
    names = {part.split(":")[0].strip() for part in given.split(",")}
    used = {name.strip() for name in re.search(r"const \{([^}]*)\} = tools", SCRIPT)[1].split(",")} | set(re.findall(r"\btools\.(\w+)", SCRIPT))
    assert used == names


def test_opening_is_the_largest_loan_that_fits_the_rule(found):
    first = _run("findings(given.loans.map((loan, at) => ready(loan, at, given.managers))).map((loan) => [loan.name, loan.count, loan.low, loan.high, loan.gap, loan.jump, loan.par])", found)
    assert 1 <= len(first) <= 5 and [row[6] for row in first] == sorted((row[6] for row in first), reverse=True)
    for _, count, low, high, gap, jump, _ in first:
        assert count >= 5 and gap >= 5 and high <= 101 and jump <= 15 and gap == pytest.approx(high - low, abs=0.01)


def test_a_sudden_jump_is_held_back():
    loan = {"n": "Jump", "par": 900, "v": {str(at): [100, 100] for at in range(4)} | {"4": [100, 70]}}
    assert _run("findings([ready(given, 0, ['a', 'b', 'c', 'd', 'e'])]).length", loan) == 0
    loan["v"]["4"] = [95, 93]
    assert _run("findings([ready(given, 0, ['a', 'b', 'c', 'd', 'e'])]).length", loan) == 1


def test_one_loan_from_its_values():
    loan = {"n": "Denali Intermediate", "k": "Dun & Bradstreet", "par": 1, "v": {"0": [100, 98], "1": [99, 92], "2": [97, None], "3": [None, 94]}}
    read = _run("(({ name, legal, count, high, low, gap, middle, change, above }) => ({ name, legal, count, high, low, gap, middle, change, above }))(ready(given, 0, ['a', 'b', 'c', 'd']))", loan)
    assert read == {"name": "Dun & Bradstreet", "legal": "Denali Intermediate", "count": 3, "high": 98, "low": 92, "gap": 6, "middle": 94, "change": -4.5, "above": 5}


@pytest.mark.parametrize("high, above, group", [(94, 9, "low"), (100, 5, "far"), (98, 2.5, "two"), (99, 0.4, "same"), (99, 1.5, "between")])
def test_group_that_a_loan_is_held_beside(high, above, group):
    assert _run(f"followed({{ high: {high}, above: {above} }})") == group


def test_small_rules():
    assert _run("[per(100), per(92.5), range([11, 51]), part([11, 51]), part([63, 1118]), quarterName('2026-09-30')]") == ["$100", "$92.50", [12, 35], 22, 6, "Sep 2026"]
    assert _run("['Databricks, Inc.', 'Tenstorrent Holdings Inc.', 'Harvey AI Corp', 'Oxide Computer Co'].map(neat)") == ["Databricks", "Tenstorrent", "Harvey AI", "Oxide Computer"]
    assert _run("[yearOf([1, 2, 3, 4, 5]), bestYear([9, 9, 9, 9, 1, 1, 1, 1]), yearBefore([5, 5, 5, 5, 9, 9, 9, 9])]") == [14, 36, 20]


def test_companies_without_a_second_value_have_what_the_page_reads():
    rows = json.loads(data.PRIVATE_COMPANIES_FILE.read_text())["rows"]
    assert all(len(row) == 10 for row in rows)


def test_links_to_the_tabs_of_the_page_before_still_open_one():
    before = re.search(r"const VIEWS = (\[.*\]);", (TOOLS / "private_market.js").read_text())[1]
    assert {key for key, *_ in json.loads(before) if key} == set(_run("Object.keys(OLDER)"))
    assert set(_run("Object.values(OLDER)")) <= set(_run("TABS.map(([key]) => key)"))
