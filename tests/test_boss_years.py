"""Five years of bosses' pay beside what shareholders got: data/boss_pay_years.json.gz, boss_years_view.py and visitor_tools/boss_years.js."""

import json
import re
import subprocess

import pytest

import boss_years_view as view


@pytest.fixture(scope="module")
def companies():
    return view.load()["companies"]


def test_every_company_has_full_and_plausible_years(companies):
    assert len(companies) > 2800
    for ticker, one in companies.items():
        years = one["years"]
        assert 2 <= len(years) <= 5, ticker
        assert [year[0] for year in years] == sorted({year[0] for year in years}), ticker
        assert all(0 <= year[1] < 20000 for year in years) or ticker == "TSLA", ticker  # millions. Tesla promised $158 billion
        assert all(year[3] is None or year[3] > -100 for year in years), ticker
        assert all(0 <= place < len(years) for place in one["changed"]), ticker
        assert re.fullmatch(r"\d{10}-\d\d-\d{6}", one["number"]) and one["document"] and one["filed"], ticker


def test_yearly_returns_lead_to_what_100_dollars_became(companies):
    """Two sources: the yearly returns are from our prices, the $100 from the company's letter."""
    apart = []
    for one in companies.values():
        if one["five"] and all(year[3] is not None for year in one["years"]):
            grown = 100
            for year in one["years"]:
                grown *= 1 + year[3] / 100
            apart.append(abs(grown / one["five"][0] - 1))
    assert len(apart) > 1500 and sorted(apart)[len(apart) // 2] < 0.01 and sorted(apart)[int(len(apart) * 0.9)] < 0.06


def test_figures_read_by_hand(companies):
    """Apple's letter of January 2026 and Nike's of July 2026."""
    apple, nike = companies["AAPL"], companies["NKE"]
    assert [round(year[1], 1) for year in apple["years"]] == [98.7, 99.4, 63.2, 74.6, 74.3]
    assert [round(value) for value in apple["five"]] == [234, 280]
    assert [round(value) for value in nike["five"]] == [36, 48] and nike["changed"] == [3]


def test_three_companies_typed_in_by_hand(companies):
    """Their letters have no usable tags. Three people led Intel in 2024 and 2025, and all are counted."""
    assert [round(sum(year[1] for year in companies[ticker]["years"])) for ticker in ("INTC", "BLK", "TSLA")] == [404, 161, 158359]


def test_headline_names_pay_and_return():
    assert view.headline("AAPL", "Apple") == "Apple promised its boss $410M over five years. $100 in the shares became $234, against $280 at its rivals."


def test_big_picture_counts_what_the_data_holds():
    said, found = view.big_html(), view.full()
    assert f"{len(view.lost(found)):,} of {len(found):,} companies" in said
    names = re.findall(r'data-company="([^"]+)"', said)
    assert len(names) == 2 * view.LISTED
    assert all(found[ticker]["five"][0] < 100 for ticker in names[:view.LISTED]) and all(found[ticker]["five"][0] >= view.GAINED for ticker in names[view.LISTED:])


def _script(code):
    source = (view.ROOT / "visitor_tools" / "boss_years.js").read_text().replace("export default ", "const page = ")
    return subprocess.run(["node", "-e", f"{source}\n{code}"], capture_output=True, text=True, check=True).stdout


def test_script_finds_companies_in_the_same_file(companies):
    rule = re.search(r"const drawer = .*", (view.ROOT / "visitor_tools" / "boss_years.js").read_text()).group()
    names = sorted(companies)[::50]
    assert json.loads(_script(f"{rule} console.log(JSON.stringify({json.dumps(names)}.map(drawer)))")) == [view.drawer(name) for name in names]


def test_script_can_draw_every_company(companies):
    code = f"const all = {json.dumps(companies)}; for (const [ticker, one] of Object.entries(all)) {{ const text = cardOf(ticker, one, {{ site: '' }}).replace(/<[^>]*>/g, ' '); if (/NaN|undefined|null|Infinity/.test(text)) console.log(ticker, text.match(/.{{0,60}}(NaN|undefined|null|Infinity).{{0,20}}/)[0]); }}"
    source = (view.ROOT / "visitor_tools" / "boss_years.js").read_text().replace("export default ", "const page = ")
    assert subprocess.run(["node"], input=f"{source}\n{code}", capture_output=True, text=True, check=True).stdout == ""


@pytest.mark.parametrize("five, said", [
    ([36, 48], "Shareholders lost more than half of their money. The rivals that Test names lost less."),
    ([80, 60], "Shareholders lost money. The rivals that Test names lost more."),
    ([80, 120], "Shareholders lost money. The rivals that Test names gained."),
    ([234, 280], "Shareholders more than doubled their money. The rivals that Test names gained more."),
    ([150, 90], "Shareholders gained. The rivals that Test names lost money."),
    ([150, None], "Shareholders gained."),
])
def test_sentence_fits_the_figures(companies, five, said):
    one = companies["AAPL"] | {"name": "Test", "five": five}
    assert f'<p class="by-say">{said}</p>' in _script(f"console.log(cardOf('T', {json.dumps(one)}, {{ site: '' }}))")
