"""The map of the day's largest unusual trades: a tile for each stock or fund, as large as the money in its largest contract.

It is laid out like company_map.py's map of the largest companies. A call is blue and a put orange, never green or red: nobody knows
who bought and who sold, so neither is good or bad news.
"""

import html
from urllib.parse import quote

import company_map
import countries
import home_stories
import option_activity as activity

SIZE = company_map.Size((9, 366, 236), (18, 1112, 260))
FEWEST = 5  # with fewer there is no map
ROOM = 3200  # square pixels


def largest(table):
    """The largest contract of each stock or fund, most money first."""
    return table.sort_values("money", ascending=False, kind="stable").drop_duplicates("ticker").head(SIZE.wide[0])


def _fit(sizes, most, width, height):
    """How many of these have room for a word on such a map: a tile too small for one says nothing."""
    count = min(most, len(sizes))
    while count > 3 and sizes[count - 1] / sum(sizes[:count]) * width * height < ROOM:
        count -= 1
    return count, width, height


def tiles_html(rows, known, named=home_stories.short_name):
    """Each opens its stock or fund, if that has a page."""
    sizes = rows["money"].tolist()
    phone, wide = company_map.places(sizes, *_fit(sizes, *SIZE.phone)), company_map.places(sizes, *_fit(sizes, *SIZE.wide))
    out = ""
    for at, row in enumerate(rows.head(len(wide)).itertuples()):
        spots = "".join(f"{name}: {value:.2f}%; " for names, found in (("xywh", phone), ("XYWH", wide)) if at < len(found) for name, value in zip((f"--{letter}" for letter in names), found[at]))
        name, ticker = html.escape(named(row.company), quote=True), html.escape(row.ticker, quote=True)
        contract = f"{f'${row.strike:,.2f}'.removesuffix('.00')} {row.kind}"
        paid = f"${row.money / 1000:.0f}K" if row.money < 999_500 else countries.money(row.money)
        stock = row.type == activity.STOCK  # many funds have the same logo, that of their seller, so they have their ticker instead
        opens = f'a data-plain href="stock?stock={quote(row.ticker)}" target="_self"' if row.ticker in known else "div"
        out += (
            f'<{opens} class="om-{row.kind.lower()}{"" if stock else " om-fund"}{"" if at < len(phone) else " om-more"}" title="{name}" aria-label="{name}, {contract}, {paid}" style="{spots}"><span class="cm-in">{f'<span class="cm-logo" data-logo="{ticker}"></span>' if stock else ""}'
            f'<b class="cm-ticker">{ticker}</b><span class="cm-name">{name}</span><span class="cm-change">{paid}</span><span class="om-what">{contract}</span></span></{opens.split(" ")[0]}>')
    return f'<div class="cm-map om-map" style="--phone: {SIZE.phone[2]}px; --wide: {SIZE.wide[2]}px">{out}</div>'


def map_html(table, known, day, named=home_stories.short_name):
    """The map with its title and what its colors mean, or nothing when there are few trades."""
    rows = largest(table)
    if len(rows) < FEWEST:
        return ""
    key = "".join(f'<span><i class="om-{kind.lower()}"></i><b>{kind}</b> gains if <span class="om-far">the share</span><span class="om-near">it</span> {way}</span>' for kind, way in ((activity.CALL, "rises"), (activity.PUT, "falls")))
    return f'<section class="cm om"><h2>Where the Most Money Went, {day}</h2><p class="om-key">{key}</p>{tiles_html(rows, known, named)}</section>'


def styles(c):
    return f"""{company_map.styles(c)}
.om .cm-in {{padding: 0 .3rem; box-sizing: border-box;}} .om .cm-name {{line-height: 1.3; flex-shrink: 0;}} .om h2 {{font-size: var(--block-title); font-weight: 600; margin: 0; padding: 0;}} .om-call {{background: {c["map_call"]};}} .om-put {{background: {c["map_put"]};}}
.om-map > div {{position: absolute; left: var(--x); top: var(--y); width: var(--w); height: var(--h); box-sizing: border-box; border: 1px solid {c["surface"]}; container-type: size; overflow: hidden;}}
.om-map > :nth-child(n) {{display: block;}} .om-map > .om-more:nth-child(n) {{display: none;}}
.om-far, .om-what {{display: none;}} .om-what {{ font-size: var(--small); font-weight: 500;}}
@container (min-width: 84px) and (min-height: 118px) {{.om-map .om-what {{display: block;}}}}
@container (max-width: 160px) or (max-height: 119px) {{.om-map .cm-in .cm-name {{font-size: var(--small);}}}}
@container (min-width: 84px) and (min-height: 104px) and (max-height: 170px) {{.om-map .cm-in {{gap: .15rem;}} .om-map .cm-in .logo {{width: min(3rem, 34cqmin); height: min(3rem, 34cqmin);}}}}
@container (min-width: 84px) and (max-height: 57px) {{.om-map .cm-in {{flex-direction: row; gap: .4rem;}} .om-map .cm-in .cm-change {{display: block;}}}} /* a low tile has both on one line */
.om-fund .cm-in .cm-name {{display: none;}} @container (min-width: 180px) and (min-height: 104px) {{.om-fund .cm-in .cm-name {{display: block;}}}}
@container (min-width: 60px) and (min-height: 70px) {{.om-fund .cm-ticker {{font-size: var(--block-title);}}}} @container (min-width: 120px) and (min-height: 120px) {{.om-fund .cm-ticker {{font-size: var(--page-title);}}}}
@container (max-width: 33px) or (max-height: 18px) {{.om-fund .cm-in {{display: none;}}}}
@container (max-width: 62px) {{.om .cm-in {{padding: 0;}}}}
.om-key {{display: flex; flex-wrap: wrap; gap: .1rem 1.1rem; margin: .25rem 0 .7rem !important; font-size: var(--small); color: {c["muted"]};}} .om-key b {{color: {c["ink"]}; font-weight: 600;}} .om-key i {{display: inline-block; width: .75rem; height: .75rem; border-radius: 3px; margin-right: .35rem; vertical-align: -1px;}}
@media (min-width: 641px) {{.om-far {{display: inline;}} .om-near {{display: none;}} .om-map > div {{left: var(--X); top: var(--Y); width: var(--W); height: var(--H);}} .om-map > .om-more:nth-child(n) {{display: block;}}}}
"""
