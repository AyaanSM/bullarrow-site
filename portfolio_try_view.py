"""What If You Moved Your Money? in the Portfolio page's Risk view: a visitor names a stock and a share, and sees both mixes side by side.
Only drawing happens here, portfolio_try.py has the math. It never proposes a stock, as that would be personal advice."""

import html

import streamlit as st

import blocks
import countries
import portfolio_health as health
import portfolio_try as trying
import ticker_picker

PICKER, PICKED, SHARE = "portfolio_try_picker", "portfolio_try_stock", "portfolio_try_share"
SECTORS = {"Information Technology": "Technology"}  # in fewer words
PUT = 10_000  # the money a fall is told for
SHARES = {"5%": .05, "10%": .10, "20%": .20}


def draw_style(c, down):
    st.html(f"""<style>
    .pt p {{margin: 0; line-height: 1.5;}} .pt small {{color: {c['muted']}; font-size: var(--small);}} .pt p.pt-said {{margin-bottom: .15rem; font-size: var(--block-title); font-weight: 600; line-height: 1.35; text-wrap: balance;}}
    .pt-both {{display: grid; grid-template-columns: minmax(0, 28rem) minmax(0, 1fr); grid-template-rows: auto 1fr; gap: 0 2.5rem; margin-top: .5rem;}} .st-key-portfolio_try_row {{column-gap: 2.5rem;}} .pt-path {{grid-area: 1 / 2 / 3 / 3;}}
    .pt table {{width: 100%; margin-top: .9rem; border-collapse: collapse; font-variant-numeric: tabular-nums;}} .pt :is(th, td) {{padding: .5rem 0; border-bottom: 1px solid {c['line']}; text-align: right; font-weight: 400; vertical-align: top; line-height: 1.35;}} .pt :is(th, td):first-child {{text-align: left; font-variant-numeric: normal;}}
    .pt th {{color: {c['muted']}; font-size: var(--small);}} .pt :is(th, td) + :is(th, td) {{padding-left: .8rem;}} .pt th:nth-child(2) {{width: 25%;}} .pt th:nth-child(3) {{width: 27%;}} .pt td:last-child {{font-weight: 600;}} .pt .worse {{color: {down};}} .pt .milder {{color: {c['up']};}} .pt p.pt-why {{margin-top: .5rem; color: {c['muted']};}} .pt-gap.worse {{fill: {down}; opacity: .3;}} .pt-gap.milder {{fill: {c['up']}; opacity: .4;}} .pt-low {{position: absolute; width: 9px; height: 9px; margin: -6.5px 0 0 -6.5px; border: 2px solid {c['surface']}; border-radius: 50%; background: {c['muted']}; box-sizing: content-box;}} .pt-low.line {{background: {c['ink']};}} .pt td small {{display: block; font-weight: 400;}} .pt tr:last-child td {{border: 0;}}
    .pt p.pt-keys {{display: flex; flex-wrap: wrap; gap: .15rem 1.2rem; margin: .3rem 0 .8rem;}} .pt-keys b {{font-weight: 600; font-variant-numeric: tabular-nums;}} .pt-key {{display: inline-block; width: 1rem; height: .7rem; margin-right: .4rem; vertical-align: -.05em; background: {c['faded']};}} .pt-key.line {{height: 0; border-top: 3px solid {c['ink']}; vertical-align: .22em; background: none;}}
    .pt-chart {{position: relative; height: 270px; margin-right: 2.9rem;}} .pt-chart svg {{position: absolute; inset: 0; width: 100%; height: 100%; overflow: visible;}} .pt-chart polyline {{stroke-width: 1.8;}} .pt-chart small {{position: absolute; left: calc(100% + .5rem); transform: translateY(-50%); line-height: 1; font-variant-numeric: tabular-nums;}} .pt-chart small.month {{left: auto; top: calc(100% + .75rem); transform: none;}}
    .pt-chart span {{position: absolute; top: 0; bottom: 0;}} .pt-chart span:hover {{background: {c['zone']};}}
    .pt-months {{height: 1.9rem;}} .pt-label {{margin: 0 0 -.95rem; padding-top: 1px; line-height: 1.6;}} .st-key-portfolio_try_row [role=radiogroup] button {{min-height: 40px;}} .st-key-portfolio_try_row > :first-child {{flex: 1 1 18rem; max-width: 28rem;}}
    @media (max-width: 900px) {{.pt-chart polyline {{stroke-width: 1.4;}} .pt-both {{grid-template-columns: minmax(0, 1fr);}} .pt-path {{grid-area: auto; margin-top: 1.1rem;}} .pt-chart {{height: 170px;}} :is(.st-key-portfolio_try_share, .st-key-portfolio_try_share [data-testid=stButtonGroup]) {{display: flex; align-items: center; justify-content: space-between; width: 100%; gap: .5rem;}} .st-key-portfolio_try_share [role=radiogroup] {{flex-wrap: nowrap;}}}}
    </style>""")


def percent(value, digits=0, sign=False):
    value = round(value, digits + 2)
    return f"{'−' if value < 0 else '+' if sign else ''}{abs(value):.{digits}%}"


def tone(gap):
    """Red where a fall or swing would have been larger, green where smaller."""
    return "" if abs(gap) < trying.SAME else "worse" if gap > 0 else "milder"


def sentence(found, name, country=countries.US):
    """The answer, its size in money, and what the stock did when it hurt most. Facts of the past year, and no verdict."""
    gap = found.then.swing - found.now.swing
    much = f"Moving {found.added:.0%} of your money into {name}"
    lead = f"{much} would have left your portfolio about as bumpy as it was." if abs(gap) < trying.SAME else f"{much} would have made your portfolio {'bumpier' if gap > 0 else 'calmer'}."
    its, mine = found.days["its"].mean(), -found.days["mine"].mean()
    more = round((round(found.now.fall, 3) - round(found.then.fall, 3)) * PUT)  # from the rounded falls the chart names, so both agree
    put, lost = countries.exact(PUT, country, 0), countries.exact(abs(more), country, 0)
    size = f"In the deepest fall, every {put} would have lost {lost} {'more' if more > 0 else 'less'}." if more else f"In the deepest fall, every {put} would have lost about the same."
    many = len(found.days)
    if its >= 0:
        why = f"{name} gained on your {many} worst days: {its:.1%} on average, while your portfolio lost {mine:.1%}."
    else:
        why = f"{name} fell {'harder' if -its > mine else 'less'} on your {many} worst days: {-its:.1%} on average against {mine:.1%}."
    return lead, size, why


def table_html(found, name):
    now, then = found.now, found.then
    same = now.sector and then.sector and now.sector[0] == then.sector[0]  # then its name stands once
    called = lambda pair: html.escape(SECTORS.get(pair[0], pair[0]))
    part = lambda pair: f"{pair[1]:.0%}{'' if same else f'<small>{called(pair)}</small>'}" if pair else "None"
    rows = [("Usual Yearly Swing", "Also called volatility", f"±{now.swing:.1%}", f'<span class="{tone(then.swing - now.swing)}">±{then.swing:.1%}</span>'),
            (f"Money in {name}", "Part of all your money", percent(found.held), percent(found.share)),
            ("Largest Sector", called(now.sector) if same else "", part(now.sector), part(then.sector))]
    return f'<table><thead><tr><th></th><th>Now</th><th>After</th></tr></thead><tbody>{"".join(f"<tr><td>{title}<small>{meaning}</small></td><td>{one}</td><td>{other}</td></tr>" for title, meaning, one, other in rows)}</tbody></table>'


def path_html(found, name, c):
    """The past year as the distance from the highest point so far: today's mix as an area, the one with the stock as a line.
    One point a week, its lowest, so the deepest falls stay exact and the line stays calm."""
    path = found.path.groupby(found.path.index.to_period("W")).min()
    path.index = path.index.start_time
    many, low = len(path), min(path.min().min(), -.01)
    step = next(size for size in (.01, .02, .05, .1, .2, .5) if -low / size <= 4)
    lines = [-step * at for at in range(int(-low / step) + 1)]
    across, down = lambda at: at / (many - 1) * 100, lambda value: value / low * 100
    points = lambda column: " ".join(f"{across(at):.2f},{down(value):.2f}" for at, value in enumerate(path[column]))
    ink = lambda color: f'stroke="{color}" vector-effect="non-scaling-stroke"'
    grid = "".join(f'<path d="M0 {down(line):.2f}H100" {ink(c["line"])}/>' for line in lines)
    labels = "".join(f'<small style="top: {down(line):.1f}%">{percent(line)}</small>' for line in lines)
    firsts = [at for at in range(1, many) if path.index[at].month != path.index[at - 1].month and path.index[at].month % 3 == 1 and across(at) < 93]
    months = "".join(f'<small class="month" style="left: {across(at):.1f}%">{path.index[at]:%b}</small>' for at in ([0] if across(firsts[0] if firsts else many - 1) > 15 else []) + firsts)
    wide = 100 / (many - 1)
    hover = "".join(f'<span style="left: {across(at) - wide / 2:.2f}%; width: {wide:.2f}%" title="Lowest in the week of {day:%B} {day.day}, {day.year}: now {percent(row.now, 1)}, with {name} {percent(row.then, 1)}"></span>' for at, (day, row) in enumerate(zip(path.index, path.itertuples())))
    lows = "".join(f'<i class="pt-low{kind}" style="left: {across(path[column].argmin()):.2f}%; top: {down(path[column].min()):.2f}%"></i>' for column, kind in (("now", ""), ("then", " line")))
    side = tone(found.now.fall - found.then.fall)
    edge = path.min(axis=1) if side == "worse" else path.max(axis=1)  # only the side that the deepest fall is on, as slivers of the other say nothing
    gap = f'<polygon class="pt-gap {side}" points="{points("now")} {" ".join(f"{across(at):.2f},{down(value):.2f}" for at, value in reversed(list(enumerate(edge))))}"/>' if side else ""
    then = f'<b class="{tone(found.now.fall - found.then.fall)}">{percent(found.then.fall, 1)}</b>'
    return (f'<p><b>How Far Your Portfolio Fell From Its Peak</b></p><p><small>Dots mark the deepest fall, also called drawdown.</small></p>'
            f'<p class="pt-keys"><span><i class="pt-key"></i>Now <b>{percent(found.now.fall, 1)}</b></span><span><i class="pt-key line"></i>After {then}</span></p>'
            f'<div class="pt-chart" role="img" aria-label="Distance from the highest point, past year: at worst {percent(found.now.fall, 1)} now and {percent(found.then.fall, 1)} with {name}"><svg viewBox="0 0 100 100" preserveAspectRatio="none">{grid}'
            f'<path d="M0,0 L{points("now")} L100,0Z" fill="{c["faded"]}"/>{gap}<polyline points="{points("then")}" fill="none" stroke-linejoin="round" {ink(c["ink"])}/></svg>{labels}{months}{lows}{hover}</div><div class="pt-months"></div>')


def draw(values, names, options, closes, sectors, funds, colors, down):
    """values is what each listed holding is worth, options what can be tried, and closes(tickers) gives daily closes."""
    draw_style(colors, down)
    with blocks.block("try", "What If You Moved Your Money?", "Into one stock, evenly out of the others. This shows risk, not gains."):
        def pick():
            st.session_state[PICKED] = ticker_picker.picked(PICKER, options) or st.session_state.get(PICKED)

        ticker = st.session_state.get(PICKED)
        ticker = ticker if ticker in {option[0] for option in options} else None
        with st.container(key="portfolio_try_row", horizontal=True, vertical_alignment="bottom"):
            with st.container(key="portfolio_try_name", gap=None):
                st.html('<p class="pt-label">Stock or fund</p>')
                ticker_picker.draw(options, ticker, PICKER, pick, f"{health.short_name(names[ticker])} ({countries.short(ticker)})" if ticker else None)
            share = st.pills("Money to move", SHARES, default="10%", required=True, key=SHARE)
        if ticker is None:
            return
        name = html.escape(health.short_name(names[ticker]))
        if trying.with_added(values[values > 0], ticker, SHARES[share]) is None:
            st.caption(f"{name} is nearly all you own, so your other holdings don't have {share} of your money to move.")
            return
        found = trying.measure(values, ticker, SHARES[share], closes([*values.index, ticker]), sectors, funds)
        if found is None:
            st.caption(f"{name} or your holdings have too few prices to measure this. It takes about six months of them.")
            return
        lead, size, why = sentence(found, name, countries.of(values.index[0]))
        st.html(f'<div class="pt"><div class="pt-both"><div><p class="pt-said">{lead}</p><p>{size}</p><p class="pt-why">{why}</p></div><div class="pt-path">{path_html(found, name, colors)}</div><div>{table_html(found, name)}</div></div>'
                f'<p style="margin-top: .9rem"><small>Measured over the past year. Past falls don’t predict the next ones.</small></p></div>')
