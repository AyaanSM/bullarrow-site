"""The title and the short text of every page as a search engine lists it, in the words that people type.

    words("top-investors", {"investor": "buffett"})      (title, text), or None for a page whose own heading says it all

Only what the page really shows. No promises, and no figure that is wrong by the time somebody reads the result.
"""

import countries
import fund_report_view
import investor_list
import market_names
import option_strategies
import relative_returns
import scan_library
import settings
import site_chart
import tool_data
from writing import Site

US = {
    "markets": ("US stock market today: indexes, sectors and what moved", "How the S&P 500 and its sectors did today, this week and this month, which stocks moved the market, and what is coming up."),
    "screener": ("Stock screener: ready-made lists of US stocks", "Ready-made lists such as fast growers, cash machines, insider buying and warning signs. Pick one to see which US stocks fit it today, or write your own rules."),
    "strategies": ("Stock strategies tested against the S&P 500", "Ten fixed rules that pick 20 stocks every quarter, with how each did in tests against the S&P 500, bad years included, and the days they buy and sell."),
    "top-investors": ("What top investors own: Buffett, Ackman, Burry and more", "The stocks that well-known investors own, and what they bought and sold last quarter, from their reports to the SEC. Free, with a search for thousands of other funds."),
    "options": ("Unusual options activity: contracts that traded far more than usual", "The option contracts that traded far more than usual, one finished day at a time, and what their prices did next."),
    "portfolio": ("Free portfolio checker: hidden risks in the stocks you own", "Add your stocks to see how much depends on one company or sector, which of them move together, and which have warning signs."),
    "watchlist": ("Stock watchlist: what changed since your last visit", "Follow stocks and see what is new about them each time you come back: results, forecasts, insider trades and warning signs."),
    "over-the-years": ("Compare companies over the years: sales, profits, cash and buybacks", "What up to six US companies earned, spent and owed in each year since about 2009 and in each quarter, from their own reports to the SEC, with a link to every report."),
    "funds": ("Compare ETFs and funds: costs, returns and holdings", "What popular funds cost each year, how they did, and which stocks they hold, side by side."),
    "listings": ("New stocks: recent IPOs and how they did since", "Companies that just joined the US stock market, and how they did since their first day."),
    "stories": ("US stock market stories: what happened and why it matters", "Short stories about what happened in the US stock market: big moves, warnings, well-known investors and new highs. New ones every trading day, and every old one by date."),
    "what-happens-next": ("Risk Monitor: market, economy and company warning signs today", "Which warning signs are on today in the US stock market and economy, how often a big fall or a recession followed since 1962, and which companies warned the SEC. Check any US stock and your own."),
    "realistic-growth": ("Is this growth realistic? What a stock's price expects", "How fast a US company has to grow to be worth its share price, how many of 100 companies like it did that, and what came of such prices before, counted in reports to the SEC since 2009."),
    "insights": ("Stock market insights: what our own research found", "One finding from each part of BullArrow's own research: what large companies fear, which offers investors doubt, what Apple's price expects, and which industries grow."),
    "industry-sales": ("Industry sales: which US industries grow and which shrink", "How many companies in each of 31 US industries sold more than a year before, every quarter since 2011, with the largest companies of each, from reports to the SEC."),
    "fund-reports": ("Fund reports: fees, holdings and returns of 2,700 US stock funds", "Look up a mutual fund or ETF: how it did against its index, every company it owns, its yearly fee, and a cheaper fund that owns much of the same. From SEC filings."),
    "boss-pay": ("CEO pay and shareholder returns at 2,900 US companies", "Five years of a chief executive's pay beside what $100 in the shares became, sales and profit, for almost every US company, and the goals behind bonuses at well-known ones. From each company's letter to shareholders at the SEC."),
    "takeovers": ("Companies being bought: open takeover offers and today's gap", "US companies with a takeover offer: what holders get for each share, how far the price is from it, and what comes next, with a link to each SEC filing."),
    "private-loans": ("Private market today: private loans, private equity and startups", "Which private loans lose value, how fast private equity grows, and who raises money, next to the Fed's interest rate. Look up a fund or a loan. From reports to the SEC."),
    "share-dilution-risk": ("Share dilution risk of every US stock: cash runway, offerings and warrants", "A tool for the risk of new shares at 2,400 US companies: cash left, past sales, plans to sell and warrants from SEC filings, a what-if, and how often our ratings were right since 2017."),
    "company-worries": ("Search company risk factors: who names tariffs, AI or any word", "What US companies fear, from the risks in their yearly reports to the SEC: who names tariffs, Iran or AI, what each company added this year, and its own words."),
}
BOTH = {
    "market": ("Gold, oil, Bitcoin, currencies and indexes: price, chart and history", "Every coin, commodity, currency, stock index and interest rate on BullArrow, with its price today. Open one to see how far it fell before and what buyers got."),
    "compare": ("Compare stocks side by side", "Put up to ten stocks side by side, and see which is best on each number: price, growth, profits and debt."),
    "returns": ("Compare stock returns with the market", "Did your picks beat the market? Compare their returns, or weigh them into an index of your own."),
    "charts": ("Free stock charts with indicators and company figures", "Charts of stocks, funds and indexes with their full price history, indicators and the company's own figures."),
    "calculators": ("Stock valuation calculators", "Test what a stock's price assumes about its future, using the company's own numbers as the starting point."),
    "backtest": ("31 stock strategies tested against the S&P 500", "How 31 strategies would have done against the S&P 500, including the ones that failed."),
    "methodology": ("How BullArrow works: every formula and its limits", "Every formula behind the numbers on BullArrow, where the data comes from, and where it falls short."),
}
INDIA = {
    "stories": ("Indian stock market stories: what happened and why it matters", "Short stories about what happened in the Indian stock market: big moves, warnings, well-known investors and new highs. New ones every trading day, and every old one by date."),
    "markets": ("Indian stock market today: Nifty 50, sectors and what moved", "How the Nifty 50 and its sectors did today, this week and this month, and which stocks moved the market."),
    "screener": ("Stock screener for India: ready-made lists of NSE stocks", "Ready-made lists such as fast growers, high returns and warning signs. Pick one to see which Indian stocks fit it today, or write your own rules."),
    "strategies": ("Stock strategies for India: the stocks each rule picks", "Fixed rules for picking stocks, explained in plain words, and the Indian stocks that each one picks today. The rules were tested on US stocks only."),
    "top-investors": ("What India's top investors own", "The larger stakes that well-known investors hold in Indian companies, as far as the news reported them."),
    "options": ("Option strategies explained, with examples", "Option strategies in plain words, grouped by what you think a share will do, each with an example of what it earns or loses."),
    "portfolio": ("Free portfolio checker for Indian stocks", "Add your stocks to see how much depends on one company or sector, and which of them move together."),
    "watchlist": ("Watchlist for Indian stocks", "Follow Indian stocks and see what is new about them each time you come back."),
}
MARKETS = {  # by the last word of the address. The other views have a heading of their own
    "Movers": ("Biggest stock gainers and losers today", "The stocks that rose and fell the most today, the most traded ones, and the news behind the moves."),
    "Gainers": ("Top stock gainers today", "The stocks that rose the most today, how unusual the move is for each, and how much was traded."),
    "Losers": ("Biggest stock losers today", "The stocks that fell the most today, how unusual the move is for each, and how much was traded."),
    "Most Traded": ("Most traded stocks today", "The stocks with the most money changing hands today, and how their prices moved."),
    "Unusual Volume": ("Stocks with unusual volume today", "The stocks that traded far more than they usually do, and how their prices moved."),
    "Yearly Highs": ("Stocks at 52-week highs", "The stocks that just reached their highest price in a year."),
    "Yearly Lows": ("Stocks at 52-week lows", "The stocks that just fell to their lowest price in a year."),
    "Market Pulse": ("Market Pulse: new company warnings, insider purchases and mergers", "Which US companies gave the SEC a warning this week, how often such companies went bankrupt before, and where insiders bought the most."),
    "News": ("Stock market news today", "The newest headlines about the largest companies."),
    "Calendar": ("Stock market calendar: results and economic reports ahead", "Three weeks on one page: which companies report, when inflation and jobs come out, and what is expected of each."),
    "Company Results": ("Earnings calendar: which companies report next", "Which companies report their results next, and how far each stock usually moves afterwards."),
    "Dividends and Splits": ("Dividend calendar: ex-dividend dates and stock splits", "Coming dividends with the last day to buy the stock and still get them, and coming stock splits."),
    "Economic Reports": ("Economic calendar: the reports that move stocks", "When the next jobs, inflation and other reports come out, and how much stocks usually move on those days."),
    "How Our Estimates Did": ("How BullArrow's estimates did, misses included", "Every estimate we saved before an economic report or a company's results, beside the real figure, whether it was close or not."),
    "New Companies": ("New stocks: companies that just joined the market", "Companies that just joined the stock market, and how they did since."),
    "What Moves What": ("What moves stocks: rates, oil, the dollar and more", "What stocks and sectors usually did in the days after a big move in oil, gold, interest rates or the dollar, and how often."),
    "Prices": ("Stock indexes, gold, oil, bonds and currencies today", "Indexes, countries, rates, gold, oil and Bitcoin in one table, with how each did over a day, months and a year, and how far it is below its high."),
    "US Stocks": ("US stock indexes and kinds of stocks", "How the main US indexes and kinds of stocks did over a day, months and a year, and what each returned a year over up to ten years."),
    "Sectors": ("Stock market sectors today", "How each sector of the stock market did over a day, a month, three months and a year, with its chart."),
    "Industries": ("Industry map: which industries rise and fall", "Every industry on one map, by price, sales growth, warnings and insider purchases."),
    "World": ("World stock markets today", "What an American earned in each country's stock market, over a day, a month and a year, next to each country's own index."),
    "Economies": ("World economies side by side", "Growth, inflation, unemployment and size of economies around the world, side by side."),
    "Market Health": ("Stock market health: how many stocks are rising", "How many stocks trade above their 200-day average, how many are at yearly highs and lows, and how that has changed."),
    "Currencies": ("Currency prices: the dollar against 20 others", "What the dollar is worth in other money today, and how that changed over a month and a year."),
    "Gold, Oil and Crypto": ("Gold, oil and Bitcoin prices today", "Prices of metals, energy, farm goods and coins, with how each did over a day, months and a year."),
    "Rates and Bonds": ("US Treasury yields and interest rates today", "What the US government pays to borrow for months or for 30 years, and how that has changed."),
}

INDIAN_MARKETS = {
    "Prices": ("Nifty 50, Sensex, gold and the rupee: prices today", "Indian indexes, other countries, gold, oil and the dollar in one table, with how each did over a day, months and a year, and how far it is below its high."),
    "Indian Stocks": ("Indian stock indexes: Nifty 50, Sensex and more", "How the main Indian indexes did over a day, months and a year, and what each returned a year over up to ten years."),
    "Market Pulse": ("Market Pulse India: best industries, bonus shares and dividends", "Which Indian industries rose and fell the most in a month, which companies gave bonus shares or split them, and which dividends new buyers just missed."),
}


def _markets(asked):
    if "pulse" in asked:  # each has a heading and a text of its own
        return None
    name = list(asked.values())[-1]
    return INDIAN_MARKETS.get(name) if Site.country is not countries.US and name in INDIAN_MARKETS else MARKETS.get(name)


def _screener(asked):
    where = f"{Site.country.people} stocks"
    if scan := scan_library.for_country(Site.country).get(asked.get("scan")):
        return f"{scan.name}: {where} that fit today", f"{scan.about} See which {where} fit today, with their figures."
    if period := relative_returns.PERIODS.get(asked.get("beat")):
        return f"Stocks that beat the market over {period.title}", f"{where} that earned more than the market as a whole over {period.title}, with how far ahead each one is."
    return {
        "build": (f"Create your own list of {where} with a few questions", f"Answer a few questions on growth, profit, price and debt, and see how many {where} fit and what to look out for in each one."),
        "match": (f"The {where} that are on the most lists", f"Which {where} several ready-made lists find at once, and which warning lists they are on too."),
        "pro": (f"Professional screener for {where}: every rule, limit and proof", f"Set limits for up to 120 measures, see what each rule costs, which {where} just missed it, and the proof for each one that fits."),
    }.get(asked.get("view"))


LISTS = {  # on Top Investors
    "together": ("Stocks that top investors own, bought and sold most", "The stocks that the most well-known investors own, and the ones that several of them bought or sold in the same quarter."),
    "owners": ("Who owns a stock: find the top investors behind it", "Pick a stock to see which well-known investors own it, and which of them bought or sold."),
}


def _investor(asked):
    if asked.get("list") == "all" and not Site.country.filings:
        return "Every reported stake of India's top investors", "The stakes that well-known investors hold in Indian companies, as far as the news reported them, in one table."
    if "list" in asked:
        return LISTS.get(asked["list"])
    found = investor_list.of_country(Site.country.code).get(asked.get("investor"))
    if not found:
        return None
    firm = f" ({found.firm})" if found.person and found.firm else ""
    source = "from the latest report to the SEC" if Site.country.filings else "as far as the news reported them"
    return f"{found.name} portfolio{firm}: stocks owned, bought and sold", f"The stocks that {found.name}{firm} owns, with the newest buys and sales, {source}."


def _options(asked):
    if way := option_strategies.STRATEGIES.get(asked.get("strategy")):
        also = way.also.split(",")[0]
        return f"{way.name}{f' ({also})' if also else ''}: how it works, with an example", f"{way.what} {way.when} See what it earns or loses, with a chart."
    return INDIA["options"]  # the strategies are the same everywhere


def _funds(asked):
    ticker = asked.get("fund")
    name = tool_data.fund_names().get(ticker)
    if ticker in fund_report_view.more():
        if "growth" not in fund_report_view.more()[ticker]:
            return f"{name} ({ticker}): cost and largest holdings", f"What {name} costs a year, what it owns and how much of it is the same as in other funds, from its own reports to the SEC."
        return f"{name} ({ticker}): cost, returns and largest holdings", f"What {name} costs a year, how it did against the market, what it owns and how much of it is the same as in other funds, from its own reports to the SEC."
    return name and (f"{name} ({ticker}): cost, returns and largest holdings", f"What the {name} fund costs a year, how it did over 1, 5 and 10 years, and which stocks and sectors it holds.")


def _charts(asked):
    symbol = asked.get("symbol")
    return f"{site_chart.names().get(symbol, symbol)} ({symbol}) chart", BOTH["charts"][1]


def _market(asked):
    symbol = next((symbol for symbol, said in market_names.slugs(Site.country).items() if said == asked.get(market_names.PARAM)), None)
    if not symbol:
        return None
    name, kind = market_names.name(symbol), market_names.kinds(Site.country)[symbol]
    if kind == market_names.CURRENCY:
        return f"{name}: rate today, chart and history", f"{name} today, what $1,000 bought 1, 5, 10 and 20 years ago, how far it usually moves in a year, and what it did when US stocks fell."
    if kind == market_names.RATE:
        return f"{name} today, chart and history", f"The {name.lower()} today, how that compares with every decade before, and which stocks usually react when rates jump."
    return f"{name} price today, chart and biggest falls", f"{name} today, its deepest falls and how long the way back took, what buyers got after 1 to 10 years, and what it did when US stocks fell."


def _strategies(asked):
    if asked.get("list") == "themes":
        return "Stock themes tested against the S&P 500", "The 10 largest companies of one kind, such as chip makers or big banks, with how each group did over 10 years against the S&P 500."
    if "live" in asked:
        return f"{settings.shown_name(asked['live'])} in the 2027 live test", "One stock strategy with $10,000 of pretend money through 2027: what it is worth, which stocks it holds and every buy and sell, beside the S&P 500."
    if "with" in asked:
        one, other = settings.shown_name(asked.get("pick")), settings.shown_name(asked["with"])
        return f"{one} and {other} compared", f"Two stock strategies side by side: what $10,000 became in each, how far they fell and how many stocks they share."
    return None  # the page itself names a strategy or a theme


VIEWS = {"strategies": _strategies, "markets": _markets, "screener": _screener, "top-investors": _investor, "options": _options, "funds": _funds, "charts": _charts, "market": _market}


def words(page, asked):
    """See above. asked is what stands in the address after the question mark."""
    if not asked:
        return ({**BOTH, **INDIA} if Site.country.folder else {**BOTH, **US}).get(page)
    return VIEWS[page](asked) if page in VIEWS else None


def heading(title, asked):
    """A page's own heading, with what it needs to be told apart from the others."""
    if "theme" in asked:
        return f"{title}: the 10 largest stocks in the S&P 500"
    if "pick" in asked:
        return f"{title}: {asked.get('size', 20)}-stock strategy and its record" if Site.country.tested_strategies else f"{title}: the Indian stocks that match"
    return title


def code(ticker):
    """A ticker as people know it, so without Yahoo's ending."""
    return ticker.removesuffix(Site.country.suffix)


def stock(company, ticker):
    trades = "insider trades, " if Site.country.filings else ""
    return (f"{company} ({code(ticker)}) stock: price, figures and red flags",
            f"{company} stock in plain words: what looks good, what to watch, warning signs in its reports, analyst estimates, {trades}owners and a chart with its full price history.")


def listed(page, asked):
    """Whether search engines are welcome to list a page. A chart of one symbol has no words of its own, and an old address of
    the Screener shows what its first page does, so those would only look like copies. So would two strategies side by side."""
    return not (page == "charts" and asked or "kind" in asked or "with" in asked)
