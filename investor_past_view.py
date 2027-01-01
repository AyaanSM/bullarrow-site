"""What ten years of reports say about one investor on Top Investors: what became of the large new buys, and how long the largest stocks have been
held. Only drawing happens here. investor_past.py has the rules and docs/investor-past.md the limits."""

import functools
import html
from pathlib import Path

import pandas as pd
import streamlit as st

import blocks

FOLDER = Path(__file__).resolve().parent / ".cache" / "investor-past"  # private: see build_investor_past.py
FEWEST = 20  # buys from which a rate is shown and not only a count
SHOWN = 8  # buys before the rest


@functools.cache
def load():
    """(totals, buys, owned, shares, {any: (cases, beat), all: (cases, beat)}, quarters) with the investor's number as the index, or None without the files."""
    if not (FOLDER / "buys.parquet").exists():
        return None
    totals, buys, owned, shares = (pd.read_parquet(FOLDER / f"{name}.parquet").set_index("investor").sort_index(kind="stable") for name in ("totals", "buys", "owned", "shares"))
    chance = pd.read_csv(FOLDER / "chance.csv").set_index("what").loc["any stock"]
    done = buys.dropna(subset=["moved", "market"])
    return totals, buys, owned, shares, {"any": (chance["cases"], chance["beat"]), "all": (len(done), int((done["moved"] > done["market"]).sum()))}, sorted(totals["quarter"].unique())


def of(table, investor):
    return table.loc[[investor]] if investor in table.index else table.iloc[:0]


def quarter_name(day):
    """2026-09-30 as Q3 2026."""
    day = pd.Timestamp(day)
    return f"Q{day.quarter} {day.year}"


def month_name(day):
    return f"{pd.Timestamp(day):%b %Y}"


def percent(value):
    if pd.isna(value):
        return "n/a"
    text = f"{abs(value):,.0%}"
    return text if text == "0%" else f"{'+' if value > 0 else '−'}{text}"


def draw_styles(c):
    st.html(f"""<style>
.ip {{line-height: 1.5;}} .ip p {{margin: 0;}} .ip .ip-few {{font-weight: 600; margin: 0 !important;}} .ip-big {{font-size: var(--number); font-weight: 700; line-height: 1.25; margin: .2rem 0 .35rem;}} .ip small, .ip .ip-calm {{color: {c["muted"]}; font-size: var(--small);}}
.ip-top {{display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 1.2rem 3.5rem; align-items: center; padding: .3rem 0 1rem;}}
.ip-rates {{display: grid; gap: .5rem;}} .ip-rates div {{display: grid; grid-template-columns: 13rem minmax(0, 1fr) 4.6rem; gap: .8rem; align-items: center; color: {c["muted"]};}} .ip-rates .own {{color: {c["ink"]}; font-weight: 600;}}
.ip-rates i {{display: block; height: 10px; border-radius: 3px; background: {c["muted"]}; opacity: .45;}} .ip-rates .own i {{background: {c["mark"]}; opacity: 1;}} .ip-rates b {{font-weight: inherit; text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums;}}
.ip table {{width: 100%; border-collapse: collapse; font-size: var(--table);}} .ip :is(th, td) {{border: 0; border-bottom: 1px solid {c["line"]}; padding: .55rem 0 .55rem .8rem; text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums; vertical-align: middle;}}
.ip th {{color: {c["muted"]}; font-size: var(--small); font-weight: 400;}} .ip :is(th, td):first-child {{text-align: left; padding-left: 0; width: 34%; max-width: 0; white-space: normal;}} .ip td b {{font-weight: 600;}} .ip td.beat b {{color: {c["up"]};}}
.ip .ti-who b {{font-weight: 500;}} .ip .ti-who {{color: {c["link"]}; text-decoration: none;}} .ip .ti-who small {{display: none;}} .ip .ti-who .logo {{width: 26px; height: 26px;}}
.ip details > summary {{cursor: pointer; font-weight: 600; min-height: 2.75rem; line-height: 2.75rem;}}
.ip-cols {{display: flex; align-items: end; gap: 1px; height: 34px;}} .ip-cols i {{flex: 1; background: {c["mark"]};}} .ip :is(th, td).line {{width: 38%; padding-left: 1.6rem; text-align: left;}}
.ip .narrow {{display: none;}}
@media (max-width: 640px) {{.ip-top {{grid-template-columns: minmax(0, 1fr);}} .ip-rates div {{grid-template-columns: 9.4rem minmax(0, 1fr) 4.9rem; gap: .6rem;}} .ip .wide {{display: none;}} .ip .narrow {{display: inline;}} .ip .ti-who small {{display: block;}} .ip :is(th, td).line {{width: 32%; padding-left: .8rem;}} .ip :is(th, td):first-child {{width: 40%;}} .ip-long table {{table-layout: fixed;}} .ip-long :is(th, td).line {{width: 35%;}} .ip-long :is(th, td):first-child {{width: 38%;}} .ip-long td:nth-child(3) {{font-size: var(--small);}} .ip-cols {{gap: 0;}}}}
</style>""")


def rates_html(name, own, chance):
    """own is (cases, how many beat the index), or None with too few cases for a rate."""
    rows = [("own", name, own)] if own else []
    rows += [("", "All investors' buys", chance["all"]), ("", "Any stock they own", chance["any"])]
    return '<div class="ip-rates">' + "".join(f'<div class="{kind}"><span>{html.escape(text)}</span><i style="width: {beat / cases * 100:.0f}%"></i><b>{beat / cases * 100:.0f} in 100</b></div>' for kind, text, (cases, beat) in rows) + "</div>"


def buys_html(rows, stock):
    """The buys, one line each. stock writes a company from its ticker, name and a small line."""
    lines = ""
    for row in rows.itertuples():
        if pd.isna(row.moved) or pd.isna(row.market):
            result = '<td colspan="3"><small>No full year yet</small></td>' if row.waits else '<td colspan="3"><small>No price a year later</small></td>'
        else:
            result = f'<td{" class=beat" if row.moved > row.market else ""}><b>{percent(row.moved)}</b></td><td>{percent(row.market)}</td><td class="wide">{"Yes" if row.moved > row.market else "No"}</td>'
        lines += f'<tr><td>{stock(row.ticker, row.name, quarter_name(row.quarter))}</td><td class="wide">{quarter_name(row.quarter)}</td><td class="wide">{row.part:.1%}</td>{result}</tr>'
    return f'<table><thead><tr><th>Stock</th><th class="wide">First Reported</th><th class="wide">Part of Portfolio</th><th>Stock, a Year Later</th><th>S&amp;P 500</th><th class="wide">Beat It?</th></tr></thead><tbody>{lines}</tbody></table>'


def columns_html(values):
    """One small column per quarter, from the first to the last of all quarters. None leaves a gap."""
    most = max((value for value in values if value), default=1)
    return '<span class="ip-cols" aria-hidden="true">' + "".join(f'<i style="height: {max(value / most * 100, 4):.0f}%"></i>' if value else "<i></i>" for value in values) + "</span>"


def since_text(row, quarters):
    if row.whole and row.first == quarters[0]:
        return f"Before {pd.Timestamp(quarters[0]).year + 1}"
    return f"{'By ' if row.whole else ''}{quarter_name(row.first)}"


def draw_buys(name, investor, stock):
    """What became of the large new buys."""
    _, buys, _, _, chance, quarters = load()
    own = of(buys, investor).sort_values(["quarter", "part"], ascending=[False, False])
    if own.empty:
        return
    own = own.assign(waits=own["quarter"] > quarters[-6]).reset_index(drop=True)
    done = own.dropna(subset=["moved", "market"])
    beat = int((done["moved"] > done["market"]).sum())
    with blocks.block("past-buys", "Did Their Large New Buys Beat the S&P 500?", "Stocks that weren't in the report before and made up 2% or more of the new one.", grows="past"):
        enough, open_yet = len(done) >= FEWEST, own.drop(done.index)
        said = f"{beat} of {len(done)} Did" if enough else "Too Few Buys to Judge" if len(done) else "Too Early to Tell"
        about = "We follow each buy for a year from the day everyone could know of it. A buy of January to March counts from the end of June." if len(done) else "None of them is a year old yet."
        few = "" if enough or not len(done) else f"<p>{beat} of {len(done)} beat it a year later. It takes at least {FEWEST} to say something about skill.</p>"
        about, few = (about, few) if enough else (few or f"<p>{about}</p>", f'<p class="ip-calm">{about}</p>' if few else "")
        about = about if about.startswith("<p>") else f"<p>{about}</p>"
        st.html(f'<div class="ip ip-top"><div>{f'<p class="ip-big">{said}</p>' if enough else "" if len(done) else f'<p class="ip-few">{said}</p>'}{about}{few}</div>{rates_html(name, (len(done), beat) if enough else None, chance)}</div>'
                f'<div class="ip">{buys_html(done.head(SHOWN), stock) if enough else f"<details><summary>The {len(done)} with a Result</summary>{buys_html(done, stock)}</details>" if len(done) else ""}'
                + (f'<details><summary>Show {len(done) - SHOWN} More</summary>{buys_html(done.iloc[SHOWN:], stock)}</details>' if enough and len(done) > SHOWN else "")
                + (f'<details{"" if len(done) else " open"}><summary>{len(open_yet)} Without a Result Yet</summary>{buys_html(open_yet, stock)}</details>' if len(open_yet) else "")
                + '<p class="ip-calm" style="margin-top: .7rem">' + ("Green beat the S&amp;P 500. " if own["moved"].gt(own["market"]).any() else "") + 'Changes of the share price, without dividends, not what the investor earned. We can\'t see what they paid or when they sold. Past results don\'t tell what the next buy will do.</p></div>')


def draw_years(investor, stock):
    """How much they reported in each quarter, and since when they have held the largest stocks."""
    totals, _, owned, shares, _, quarters = load()
    own, held = of(totals, investor).set_index("quarter")["value"].reindex(quarters), of(owned, investor).sort_values("value", ascending=False)
    if own.notna().sum() < 4 or held.empty:
        return
    past = of(shares, investor)
    long = int((held["first"] <= quarters[-21]).sum())
    with blocks.block("past-years", "How Long Have They Held Their Largest Stocks?", f"{long} of the {len(held)} largest for five years or more." if len(own.dropna()) > 20 else "", grows="past"):
        rows = ""
        for row in held.itertuples():
            each = past[past["id"].eq(row.id)].set_index("quarter")["shares"].reindex(quarters)
            rows += f'<tr><td>{stock(row.ticker, row.name, f"{row.part:.1%}")}</td><td class="wide">{row.part:.1%}</td><td>{since_text(row, quarters)}</td><td class="line">{columns_html([None if pd.isna(value) else value for value in each])}</td></tr>'
        first, last = pd.Timestamp(quarters[0]).year + 1, pd.Timestamp(quarters[-1]).year
        st.html(f'<div class="ip ip-long"><table><thead><tr><th>Stock</th><th class="wide">Part of Portfolio</th><th><span class="wide">In Every Report</span> Since</th><th class="line"><span class="wide">Number of </span>Shares, <span class="wide">{first} to {last}</span><span class="narrow">{first}–{last % 100}</span></th></tr></thead><tbody>{rows}</tbody></table>'
                f'<p class="ip-calm" style="margin-top: .7rem">Each column is one quarter, corrected for splits. Every row has its own scale, so its tallest column is the most shares they held of that stock. Our records start in December 2016.</p></div>')


def draw(name, investor, stock, c, years=True):
    """Both blocks, or only the buys where the page has shown the years already. Nothing without the private files. investor is the number at the SEC, stock writes a company as smart_money_view does."""
    if load():
        draw_styles(c)
        buys = lambda: draw_buys(name, investor, stock)  # noqa: E731
        long = lambda: draw_years(investor, stock)  # noqa: E731
        few = of(load()[1], investor)["moved"].notna().sum() < FEWEST
        for block in ((long, buys) if few else (buys, long)) if years else (buys,):  # the one that says more about this investor comes first
            block()
