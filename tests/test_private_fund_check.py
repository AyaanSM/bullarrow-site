import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
CHECKS = json.loads((ROOT / "data" / "private_fund_checks.json").read_text())


def counted(what):
    """What visitor_tools/private_fund_check.js works out for the first fund."""
    code = "\n".join((ROOT / "visitor_tools" / f"{name}.js").read_text().replace("export default function", "function drawn") for name in ("private_loans", "private_fund_check"))
    check = json.dumps(next(iter(CHECKS.values())))
    done = subprocess.run(["node", "-e", f"{code}\nconst check = {check};\nconsole.log(JSON.stringify({what}));"], capture_output=True, text=True, check=True)
    return json.loads(done.stdout)


def test_the_saved_figures():
    loans = json.loads((ROOT / "data" / "private_loans.json").read_text())
    for name, check in CHECKS.items():
        assert name in {fund["id"] for fund in loans["funds"]}
        months = len(check["values"]) - 1
        assert len(check["cash"]) == months and all(len(paid) == months for paid in check["payouts"].values())
        for one in check["rounds"]:
            assert one["report"].startswith("https://www.sec.gov/Archives/edgar/data/") and one["closed"] < check["checked"]
            assert 0 < one["part"] < 1 if "part" in one else 0 < one["paid"] <= one["asked"]


def test_money_out_in_three_rounds():
    steps = counted("pfSteps(check)")
    assert [round(step["got"] * 10000) for step in steps] == [4854, 2566, 1418] and round(steps[-1]["left"] * 100) == 12  # the fund says nearly 90% came back


def test_what_it_became_and_costs():
    worth = counted("pfWorth(check, 'I')")
    assert round(worth["fund"][-1] * 10000) == 10238 and round(worth["cash"][-1] * 10000) == 10348 and round(worth["shares"] * 10000) == 9391
    assert round(counted("pfWorth(check, 'S')")["fund"][-1] * 10000) == 10163
    assert [round(counted(f"pfCosts(check, '{kind}').all") * 10000) for kind in "IS"] == [278, 365]


def test_a_visitors_own_amount():
    page = counted("pfDraw(check, 250000, 'S')")
    assert "$121,362" in page and "$9,125 a year" in page and "undefined" not in page and "NaN" not in page
