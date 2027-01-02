"""The ready-made screens: what each one looks for, in words and in the query language of scan_engine.py.

Pure data: no Streamlit, no network and no file access. To add a screen, add an entry to SCANS and its key to KINDS. Its
query, columns and sort order must use metric names from scan_engine.FIELDS, which the tests check.

Every limit here is a judgment. docs/screen-tests.md shows how the screens did on past prices, with what that test can't tell.
"""

import functools
import re
from typing import NamedTuple

import countries


class Scan(NamedTuple):
    name: str
    group: str  # a key of COLLECTIONS
    about: str
    query: str
    columns: tuple
    sort: str
    ascending: bool = False
    warning: bool = False  # a list of trouble, so it doesn't count as a point in a stock's favor


class Collection(NamedTuple):
    question: str  # the question a visitor has in mind
    caution: str   # what the screens in it can't tell


class Kind(NamedTuple):
    slug: str  # how old addresses name it, as in ?kind=technical
    about: str
    caution: str  # what its screens can't tell
    screens: tuple  # keys of SCANS, best first
    collections: tuple  # where a retired screen of these collections leads back to


AHEAD, MOMENTUM, VOLUME, TURNS, FAST, QUALITY, CHEAP, INCOME, STEADY, SPREAD, INSIDERS, FUNDS, CLEAN, WARNINGS = (
    "Beating the Market", "Trends and Breakouts", "Trading Volume", "Pullbacks and Turns", "Growth and Results",
    "Strong Businesses", "Bargains", "Income", "Steadier Stocks", "Spreading Your Risk", "Company Insiders",
    "Institutions and Short Sellers", "Clean Accounts", "Warnings",
)

COLLECTIONS = {
    AHEAD: Collection(
        "How did they get ahead?",
        "Past winners often don't keep winning. Use these to find companies worth a look, then check why they rose.",
    ),
    MOMENTUM: Collection(
        "What is already rising?",
        "Price patterns have a weak record at predicting returns, and they can reverse without warning.",
    ),
    VOLUME: Collection(
        "Where is trading unusually heavy?",
        "Heavy trading shows interest, not direction. Index changes and share sales cause it too.",
    ),
    TURNS: Collection(
        "What may be about to turn?",
        "Many stocks that fall keep falling, and a turn is only clear afterwards.",
    ),
    FAST: Collection(
        "Which businesses are growing quickly?",
        "Fast growth tends to slow, and the price often assumes that it won't.",
    ),
    QUALITY: Collection(
        "Which companies are financially strong?",
        "A strong company can still be a poor investment if you pay too much for it.",
    ),
    CHEAP: Collection(
        "What looks cheap for what you get?",
        "Stocks are often cheap for a reason. Look for the reason before you buy.",
    ),
    INCOME: Collection(
        "Which stocks pay you to own them?",
        "Dividends can be cut, and a very high yield often means that the price has fallen.",
    ),
    STEADY: Collection(
        "What has held up when the market fell?",
        "Calm is measured over the past, and a calm stock can still fall hard on bad news of its own.",
    ),
    SPREAD: Collection(
        "What could balance what you already own?",
        "Links between stocks change, and in a crash most of them fall together.",
    ),
    INSIDERS: Collection(
        "What are the people who run the company doing?",
        "Insiders are often early or wrong. Only trades on the open market are counted.",
    ),
    FUNDS: Collection(
        "What are the largest owners and the short sellers doing?",
        "Funds report their holdings weeks after each quarter. The ten largest owners include index funds, which buy without an opinion.",
    ),
    CLEAN: Collection(
        "Whose numbers hold up?",
        "Clean filings lower the odds of a nasty surprise. They don't rule one out.",
    ),
    WARNINGS: Collection(
        "What deserves a closer look before buying?",
        "A warning is a reason to read further, not proof that something is wrong.",
    ),
}

# What the Screener page is divided into, and every screen it lists. the owner cut the list from 90 to 17 on 2026-12-25, because the
# screens found mostly the same stocks. docs/screen-tests.md says how they were chosen.
# The other entries of SCANS are retired: no page lists them, but saved screens and old links still open them. To bring one
# back, add its key here.
KINDS = {
    "Fundamental": Kind(
        "fundamental", "Judge the business: its growth, profits, debt and price.",
        "A good company can still be a poor investment at too high a price, and a cheap one is often cheap for a reason.",
        ("fast-growers", "reasonable-growth", "high-returns", "covered-dividends", "steady-decade", "cash-machines", "classic-value",
         "magic-formula", "cheap-decade", "turned-profitable", "forecasts-raised", "insider-buying"),
        (FAST, QUALITY, CHEAP, INCOME, CLEAN, INSIDERS, FUNDS),
    ),
    "Technical": Kind(
        "technical", "Judge the price: what is rising, what is resting, and what stays calm.",
        "Prices can turn without warning, and what a stock did in the past doesn't say what comes next.",
        ("strongest-stocks", "yearly-highs", "volume-surge", "pullback", "smaller-falls"),
        (MOMENTUM, VOLUME, TURNS, STEADY, SPREAD, AHEAD),
    ),
    "Warnings": Kind(
        "warnings", "Companies that deserve a closer look before you buy.", COLLECTIONS[WARNINGS].caution,
        ("share-printing", "cash-running-out", "heavily-shorted", "stretched-dividends", "forecasts-cut"),
        (WARNINGS,),
    ),
}
LISTED = tuple(key for kind in KINDS.values() for key in kind.screens)
# Kinds that are gone, in links that people may have kept. Top Investors and Unusual Options have pages of their own, see scans_page in app.py.
OLD_TABS = {"market": "technical", "risk": "technical", "quality": "warnings"}
# Each listed screen in a few words without investing terms, for the list on the Screener and for Home. If the rules of one change below, change its words here.
IN_SHORT = {
    "fast-growers": "Sales and profit rising fast",
    "reasonable-growth": "Growing, profitable, fair price",
    "high-returns": "Earn a lot on the money put in",
    "covered-dividends": "Pay 3% or more, well covered",
    "steady-decade": "No bad year in 5 to 10 years",
    "cash-machines": "Much spare cash for the price",
    "classic-value": "Cheap by Graham's rule",
    "magic-formula": "Good businesses at low prices",
    "cheap-decade": "Low price for ten years of profit",
    "turned-profitable": "Out of a loss and into profit",
    "forecasts-raised": "Analysts expect more profit",
    "insider-buying": "Several insiders bought lately",
    "strongest-stocks": "Rose more than 90% of all",
    "yearly-highs": "At their highest in a year",
    "volume-surge": "Rising while many shares trade",
    "pullback": "Rising, after a short dip",
    "smaller-falls": "Fell far less on bad days",
    "share-printing": "Each share now owns less",
    "cash-running-out": "Losing money, little cash left",
    "heavily-shorted": "Many investors bet on a fall",
    "stretched-dividends": "Pay out more than they earn",
    "forecasts-cut": "Analysts expect less profit",
}

# The two figures that say why a stock is on a list, on the Screener's first tab. The others stand in Professional
SHOWN_FIRST = {
    "fast-growers": ("Revenue Growth", "Profit Growth"), "reasonable-growth": ("Revenue Growth", "Forward P/E"), "high-returns": ("ROCE", "Forward P/E"),
    "covered-dividends": ("Dividend Yield", "Payout Ratio"), "steady-decade": ("Weakest Yearly Sales Growth", "Weakest Yearly ROE"),
    "cash-machines": ("Free Cash Flow Yield", "Forward P/E"), "classic-value": ("P/E", "Price to Book"), "magic-formula": ("Magic Formula Rank", "ROCE"),
    "cheap-decade": ("Price to 10-Year Earnings", "P/E"), "turned-profitable": ("Quarterly Profit a Year Ago", "Quarterly Profit"),
    "forecasts-raised": ("Forecast Change", "Analysts Raising"), "insider-buying": ("Insider Buyers", "Insider Buying"),
    "strongest-stocks": ("1-Year Return", "Strength"), "yearly-highs": ("1-Month Return", "1-Year Return"), "volume-surge": ("Volume Surge", "1-Month Return"),
    "pullback": ("1-Year Return", "Above 50-Day Average"), "smaller-falls": ("Downside Capture", "1-Year Return"),
    "share-printing": ("1-Year Share Change", "Revenue Growth"), "cash-running-out": ("Cash", "Free Cash Flow"), "heavily-shorted": ("Short Interest", "3-Month Return"),
    "stretched-dividends": ("Dividend Yield", "Payout Ratio"), "forecasts-cut": ("Forecast Change", "Analysts Cutting"),
}
# Those figures without investing terms. One with $1 in it is written as an amount of money
PLAIN_NAMES = {
    "Revenue Growth": "Sales Growth", "Forward P/E": "Price for $1 of Profit", "P/E": "Price for $1 of Past Profit", "Price to Book": "Price for $1 of Book Value",
    "Price to 10-Year Earnings": "Price for $1 of a Usual Year's Profit", "Return on Equity": "Earned on Owners' Money", "ROCE": "Earned on All Money in It",
    "Dividend Yield": "Dividend a Year", "Payout Ratio": "Share of Profit Paid Out", "Free Cash Flow Yield": "Free Cash, Share of Price",
    "Weakest Yearly Sales Growth": "Sales in Its Worst Year", "Weakest Yearly ROE": "Earned in Its Worst Year", "Magic Formula Rank": "Rank",
    "Quarterly Profit": "Profit Last Quarter", "Quarterly Profit a Year Ago": "Same Quarter a Year Ago", "Forecast Change": "Profit Forecast, 90 Days",
    "Insider Buying": "Bought by Insiders", "1-Month Return": "Past Month", "3-Month Return": "Past 3 Months", "6-Month Return": "Past 6 Months", "1-Year Return": "Past Year",
    "Volume Surge": "Trading Against Usual", "Above 50-Day Average": "Against Its 50-Day Average", "Downside Capture": "Of the Market's Falls",
    "1-Year Share Change": "New Shares in a Year", "Short Interest": "Shares Bet on a Fall", "Free Cash Flow": "Free Cash in a Year", "Strength": "Stronger Than, of 100",
    "Debt to Equity": "Debt Against Owners' Money", "Net Margin": "Sales Left as Profit", "Volatility": "Price Swings a Year",
}
NO_MIDDLE = ("Magic Formula Rank", "Strength", "Analysts Raising", "Analysts Cutting", "Insider Buyers", "1-Month Return", "3-Month Return")  # whose typical value says nothing, or stands elsewhere
# A rule as a test that a beginner understands: (a lowest value, a highest one)
PLAIN_TESTS = {
    "PEG": ("", "Price fits its growth"), "Revenue Growth": ("Sales up over {amount}", ""), "Profit Growth": ("Profit up over {amount}", ""),
    "Return on Equity": ("Earns over {amount} on owners' money", ""), "ROCE": ("Earns over {amount} on all money in it", ""),
    "Forward P/E": ("", "Under {money}{amount} for {money}1 of profit"), "Net Margin": ("Keeps over {amount} of sales", ""), "Dividend Yield": ("Pays over {amount} a year", ""),
    "Market Cap": ("Worth over {amount}", "Worth under {amount}"), "Debt to Equity": ("", "Debt under {amount} the owners' money"), "Payout Ratio": ("", "Pays out under {amount} of profit"),
}


def shown_first(key, scan):
    """The two figures for a list, also for one that is retired."""
    return SHOWN_FIRST.get(key) or tuple(scan.columns[:2])


SCANS = {
    "yearly-highs": Scan(
        "Fresh Yearly Highs", MOMENTUM, "Closed at a new 52-week high this week.",
        "Days Since 52-Week High <= 4", ("1-Month Return", "3-Month Return vs SPY", "Volume Surge", "Strength"), "Strength",
    ),
    "steady-uptrend": Scan(
        "Steady Uptrend", MOMENTUM, "Price over its 50-day average, that average over the 200-day, and all of it rising.",
        "Above 50-Day Average > 0 AND 50-Day Over 200-Day Average > 0 AND 200-Day Average Slope > 0 "
        "AND Below 52-Week High < 25 AND Above 52-Week Low > 30 AND Strength > 70",
        ("Strength", "3-Month Return", "1-Year Return", "Below 52-Week High"), "Strength",
    ),
    "early-uptrend": Scan(
        "Golden Cross", TURNS, "The 50-day average just rose above the 200-day, a classic sign that a trend is turning up.",
        "Days Since Golden Cross <= 10 AND Above 200-Day Average > 0",
        ("Days Since Golden Cross", "Above 200-Day Average", "3-Month Return", "Strength"), "Days Since Golden Cross", True,
    ),
    "multi-year-breakout": Scan(
        "Multi-Year Breakout", MOMENTUM, "Back above a ceiling that held for three years, and not yet far past it.",
        "Above Old 3-Year High > 0 AND Above Old 3-Year High < 15 AND 3-Month Return > 0",
        ("Above Old 3-Year High", "3-Month Return", "Volume Surge", "3-Year Return"), "Above Old 3-Year High",
    ),
    "volume-surge": Scan(
        "Rising on Heavy Trading", VOLUME, "Up over the month while far more shares than usual changed hands.",
        "Volume Surge > 1.4 AND 1-Month Return > 5", ("Volume Surge", "1-Month Return", "3-Month Return vs SPY", "Strength"), "Volume Surge",
    ),
    "beating-market": Scan(
        "Ahead by Ten Points", AHEAD, "At least 10 points ahead of SPY over both three months and a year.",
        "3-Month Return vs SPY > 10 AND 1-Year Return vs SPY > 10",
        ("3-Month Return vs SPY", "1-Year Return vs SPY", "Strength", "Volatility"), "1-Year Return vs SPY",
    ),
    "beating-sector": Scan(
        "Beating Its Sector", AHEAD, "At least 10 points ahead of the sector's median stock over both three months and a year.",
        "3-Month Return vs Sector > 10 AND 1-Year Return vs Sector > 10",
        ("3-Month Return vs Sector", "1-Year Return vs Sector", "Strength", "Volatility"), "1-Year Return vs Sector",
    ),
    "going-sideways": Scan(
        "Quiet and Going Sideways", STEADY, "Barely moved for six months while staying above its long-term average.",
        "6-Month Return > -5 AND 6-Month Return < 5 AND Above 200-Day Average > -3 AND Volatility < 30 AND Below 52-Week High < 12",
        ("6-Month Return", "Volatility", "Below 52-Week High", "Forward P/E"), "Volatility", True,
    ),
    "oversold": Scan(
        "Oversold but Profitable", TURNS, "Fell fast lately, although the business still earns a decent return.",
        "RSI < 30 AND Return on Equity > 10 AND Free Cash Flow > 0", ("RSI", "1-Month Return", "Forward P/E", "Return on Equity"), "RSI", True,
    ),

    "fast-growers": Scan(
        "Fast Growers", FAST, "Sales and profit both up at least 20% on the year, at a profit.",
        "Revenue Growth > 20 AND Profit Growth > 20 AND Net Margin > 5",
        ("Revenue Growth", "Profit Growth", "Net Margin", "Forward P/E"), "Revenue Growth",
    ),
    "speeding-up": Scan(
        "Growth Is Speeding Up", FAST, "The latest quarter grew faster than the year as a whole, and margins widened.",
        "Sales Speed-Up > 3 AND Revenue Growth > 10 AND Operating Margin Change > 0 AND Operating Margin > 0 AND Sales > 0.25",
        ("Sales Speed-Up", "Revenue Growth", "Operating Margin Change", "Forward P/E"), "Sales Speed-Up",
    ),
    "wider-margins": Scan(
        "Margins Are Widening", FAST, "Keeps at least 3 more cents of every sales dollar than a year ago, with sales still growing.",
        "Operating Margin Change > 3 AND Revenue Growth > 5 AND Operating Margin > 10 AND Sales > 0.25",
        ("Operating Margin Change", "Operating Margin", "Revenue Growth", "Forward P/E"), "Operating Margin Change",
    ),
    "turned-profitable": Scan(
        "Turned Profitable", FAST, "Made money in the latest quarter after a loss in the same quarter a year earlier.",
        "Quarterly Profit > 0 AND Quarterly Profit a Year Ago < 0",
        ("Quarterly Profit", "Quarterly Profit a Year Ago", "Revenue Growth", "3-Month Return"), "Quarterly Profit",
    ),
    "forecasts-raised": Scan(
        "Forecasts Going Up", FAST, "Analysts now expect at least 5% more profit over the next 12 months than they did 90 days ago.",
        "Forecast Change > 5 AND Analysts Raising > Analysts Cutting AND Analysts Forecasting >= 5",
        ("Forecast Change", "Analysts Raising", "Analysts Cutting", "3-Month Return"), "Forecast Change",
    ),
    "forecasts-cut": Scan(
        "Forecasts Cut", WARNINGS, "Analysts now expect at least 5% less profit over the next 12 months than they did 90 days ago.",
        "Forecast Change < -5 AND Analysts Cutting > Analysts Raising AND Analysts Forecasting >= 5",
        ("Forecast Change", "Analysts Cutting", "Analysts Raising", "3-Month Return"), "Forecast Change", True, True,
    ),
    "growth-without-dilution": Scan(
        "Growth Without New Shares", FAST, "Sales up at least 10% a year for five years, with no more shares than three years ago.",
        "5-Year Sales Growth > 10 AND 3-Year Share Change <= 0 AND Return on Equity > 10",
        ("5-Year Sales Growth", "3-Year Share Change", "Return on Equity", "Forward P/E"), "5-Year Sales Growth",
    ),

    "strong-finances": Scan(
        "Finances Improving Across the Board", QUALITY, "Scores 8 or 9 out of 9 on Joseph Piotroski's checklist of improving finances.",
        "Piotroski Score >= 8", ("Piotroski Score", "ROCE", "Operating Margin Change", "Forward P/E"), "Piotroski Score",
    ),
    "steady-decade": Scan(
        "Ten Good Years", QUALITY, "Never had a year of falling sales or a return on equity under 12%, over 5 to 10 years on file.",
        "Weakest Yearly Sales Growth > 0 AND Weakest Yearly ROE > 12",
        ("Weakest Yearly Sales Growth", "Weakest Yearly ROE", "5-Year Sales Growth", "Forward P/E"), "Weakest Yearly ROE",
    ),
    "high-returns": Scan(
        "High Returns on Capital", QUALITY, "Earns over 20% on the money invested in it, without heavy debt or red flags.",
        "ROCE > 20 AND Total Debt < 2 * EBITDA AND Free Cash Flow > 0 AND Red Flags = 0",
        ("ROCE", "Gross Margin", "Free Cash Flow Yield", "Forward P/E"), "ROCE",
    ),
    "magic-formula": Scan(
        "Magic Formula", QUALITY, "Joel Greenblatt's ranking: good businesses at low prices, judged by operating income.",
        "Magic Formula Rank <= 30 AND Market Cap > 1", ("Magic Formula Rank", "Earnings Yield", "ROCE", "Forward P/E"), "Magic Formula Rank", True,
    ),
    "cheap-decade": Scan(
        "Cheap for Its Ten-Year Profits", CHEAP, "Worth under 12 times its average yearly profit of the past ten years, and still profitable today.",
        "Price to 10-Year Earnings < 12 AND P/E > 0", ("Price to 10-Year Earnings", "P/E", "10-Year Sales Growth", "Debt to Equity"),
        "Price to 10-Year Earnings", True,
    ),

    "cash-machines": Scan(
        "High Free Cash Flow Yield", CHEAP, "Produces at least 8% of its market value in free cash each year, and has done so reliably.",
        "Free Cash Flow Yield > 8 AND Years of Positive Free Cash Flow >= 5 AND Total Debt < 4 * EBITDA AND ROCE > 5",
        ("Free Cash Flow Yield", "Years of Positive Free Cash Flow", "Forward P/E", "Revenue Growth"), "Free Cash Flow Yield",
    ),
    "classic-value": Scan(
        "Classic Value", CHEAP, "Benjamin Graham's limit: P/E times price to book under 22.5, with bills well covered.",
        "P/E > 0 AND Price to Book > 0 AND P/E * Price to Book < 22.5 AND Current Ratio > 1.5 AND Debt to Equity < 1",
        ("P/E", "Price to Book", "Current Ratio", "Debt to Equity"), "P/E", True,
    ),
    "covered-dividends": Scan(
        "Well-Covered Dividends", INCOME, "Pays shareholders at least 3% of its price each year, from less than 70% of its profit.",
        "Dividend Yield > 3 AND Payout Ratio > 0 AND Payout Ratio < 70 AND Return on Equity > 8",
        ("Dividend Yield", "Payout Ratio", "Return on Equity", "Debt to Equity"), "Dividend Yield",
    ),
    "reasonable-growth": Scan(
        "Growth at a Fair Price", CHEAP, "Profitable companies whose price is low compared with how fast they are growing.",
        "PEG > 0.2 AND PEG < 1.5 AND Revenue Growth > 8 AND Return on Equity > 15 AND Forward P/E < 30",
        ("PEG", "Forward P/E", "Revenue Growth", "Return on Equity"), "PEG", True,
    ),

    "paying-down-debt": Scan(
        "Paying Down Debt", QUALITY, "Cut its debt by at least a fifth in a year, out of its own cash flow.",
        "1-Year Debt Change < -20 AND Free Cash Flow > 0 AND 1-Year Share Change < 2 AND Total Debt > 0.1",
        ("1-Year Debt Change", "3-Year Debt Change", "Debt to Equity", "Free Cash Flow Yield"), "1-Year Debt Change", True,
    ),
    "building-capacity": Scan(
        "Building Capacity", QUALITY, "Plants, stores and equipment up at least 25% in a year, while sales are growing.",
        "1-Year Plant Growth > 25 AND Revenue Growth > 10 AND ROCE > 8",
        ("1-Year Plant Growth", "3-Year Plant Growth", "Revenue Growth", "ROCE"), "1-Year Plant Growth",
    ),
    "net-cash": Scan(
        "More Cash Than Debt", QUALITY, "Could repay all its debt today and still have cash worth 10% of its market value. Leaves out banks and insurers.",
        "Cash - Total Debt > 0.1 * Market Cap AND Free Cash Flow > 0 AND ROCE > 5",
        ("Cash", "Total Debt", "Market Cap", "Free Cash Flow Yield"), "Cash",
    ),
    "buybacks": Scan(
        "Shrinking Share Count", QUALITY, "Bought back at least 8% of its shares in three years, paid for with free cash.",
        "3-Year Share Change < -8 AND Free Cash Flow > 0", ("3-Year Share Change", "Free Cash Flow Yield", "Forward P/E", "Debt to Equity"), "3-Year Share Change", True,
    ),

    "insider-buying": Scan(
        "Insiders Are Buying", INSIDERS, "At least two insiders bought on the open market in the past 90 days, and bought more than was sold.",
        "Insider Buyers >= 2 AND Insider Buying > Insider Selling AND Insider Buying > 0.1",
        ("Insider Buyers", "Insider Buying", "Insider Selling", "3-Month Return"), "Insider Buying",
    ),
    "large-owners-adding": Scan(
        "Large Owners Are Adding", FUNDS, "At least seven of the ten largest institutions raised their stake last quarter.",
        "Large Owners Adding >= 7", ("Large Owners Adding", "Large Owners Cutting", "Institutional Ownership", "3-Month Return"), "Large Owners Adding",
    ),
    "owner-run": Scan(
        "Insiders Own a Big Stake", INSIDERS, "Insiders hold over 15% of a profitable company.",
        "Insider Ownership > 15 AND Return on Equity > 12 AND Free Cash Flow > 0",
        ("Insider Ownership", "Return on Equity", "Revenue Growth", "Forward P/E"), "Insider Ownership",
    ),

    "reporting-soon": Scan(
        "Reporting Soon", FAST, "Quarterly results expected within three weeks. Dates are often estimates.",
        "Days to Results >= 0 AND Days to Results <= 21", ("Days to Results", "Revenue Growth", "Profit Growth", "Forward P/E"), "Days to Results", True,
    ),
    "results-momentum": Scan(
        "Still Climbing After Good Results", FAST, "Rose at least 5% since a strong report. Good surprises tend to be absorbed slowly.",
        "Days Since Results <= 60 AND Return Since Results > 5 AND Profit Growth > 15 AND Revenue Growth > 8",
        ("Days Since Results", "Return Since Results", "Profit Growth", "Revenue Growth"), "Return Since Results",
    ),

    "heavily-shorted": Scan(
        "Heavily Shorted", WARNINGS, "Over 15% of the traded shares are sold short, a bet that the price will fall.",
        "Short Interest > 15", ("Short Interest", "3-Month Return", "Debt to Equity", "Red Flags"), "Short Interest", warning=True,
    ),
    "insider-selling": Scan(
        "Insiders Are Selling", WARNINGS, "At least four insiders sold, and nobody bought. Many sales are planned long ahead, so read them with care.",
        "Insider Sellers >= 4 AND Insider Buyers = 0", ("Insider Sellers", "Insider Selling", "3-Month Return", "Forward P/E"), "Insider Selling", warning=True,
    ),
    "death-cross": Scan(
        "Death Cross", WARNINGS, "The 50-day average just fell below the 200-day, a classic sign that a trend is turning down.",
        "Days Since Death Cross <= 10 AND Above 200-Day Average < 0",
        ("Days Since Death Cross", "Above 200-Day Average", "3-Month Return", "Strength"), "Days Since Death Cross", True, True,
    ),
    "fallen-newcomers": Scan(
        "Newcomers That Fell Hard", WARNINGS, "Listed within three years and at least 40% under its high.",
        "Years Listed < 3 AND Below All-Time High > 40", ("Years Listed", "Below All-Time High", "Revenue Growth", "Free Cash Flow"), "Below All-Time High", warning=True,
    ),
    "expensive-and-flagged": Scan(
        "Expensive with Red Flags", WARNINGS, "Priced over 35 times expected earnings, with at least one warning sign in its filings.",
        "Forward P/E > 35 AND Red Flags >= 1", ("Forward P/E", "Red Flags", "Revenue Growth", "Free Cash Flow Yield"), "Forward P/E", warning=True,
    ),

    "every-period": Scan(
        "Ahead Over Every Period", AHEAD, "Beat SPY over 1, 3 and 6 months, and over 1, 3 and 5 years.",
        "1-Month Return vs SPY > 0 AND 3-Month Return vs SPY > 0 AND 6-Month Return vs SPY > 0 "
        "AND 1-Year Return vs SPY > 0 AND 3-Year Return vs SPY > 0 AND 5-Year Return vs SPY > 0",
        ("3-Month Return vs SPY", "1-Year Return vs SPY", "5-Year Return vs SPY", "Forward P/E"), "5-Year Return vs SPY",
    ),
    "years-running": Scan(
        "Ahead Year After Year", AHEAD, "Beat SPY in at least four of the last five stretches of 12 months.",
        "Years Ahead of SPY >= 4",
        ("Years Ahead of SPY", "5-Year Return vs SPY", "5-Year Worst Fall", "Forward P/E"), "5-Year Return vs SPY",
    ),
    "calm-winners": Scan(
        "Ahead Without the Drama", AHEAD, "Beat SPY over one and three years, with a beta under 1 and modest price swings.",
        "1-Year Return vs SPY > 0 AND 3-Year Return vs SPY > 0 AND Beta < 1 AND Volatility < 28",
        ("3-Year Return vs SPY", "1-Year Return vs SPY", "Volatility", "Beta"), "3-Year Return vs SPY",
    ),
    "earned-its-lead": Scan(
        "Ahead Because the Business Grew", AHEAD, "Beat SPY over three years while profit grew quickly, and still isn't priced at an extreme.",
        "3-Year Return vs SPY > 0 AND 5-Year Profit Growth > 12 AND 3-Year Sales Growth > 8 AND Forward P/E > 0 AND Forward P/E < 30",
        ("3-Year Return vs SPY", "5-Year Profit Growth", "3-Year Sales Growth", "Forward P/E"), "3-Year Return vs SPY",
    ),
    "catching-up": Scan(
        "Behind, but Catching Up", AHEAD, "Trailed SPY over the year, then moved ahead over both the last three months and the last month.",
        "1-Year Return vs SPY < -5 AND 3-Month Return vs SPY > 5 AND 1-Month Return vs SPY > 0 AND Free Cash Flow > 0",
        ("1-Year Return vs SPY", "3-Month Return vs SPY", "1-Month Return vs SPY", "Forward P/E"), "3-Month Return vs SPY",
    ),
    "leaders-in-a-slump": Scan(
        "Long-Run Winners in a Slump", AHEAD, "Beat SPY over ten years, but now sit at least 25% under their yearly high. The business still earns a good return.",
        "10-Year Return vs SPY > 0 AND Below 52-Week High > 25 AND Return on Equity > 12 AND Free Cash Flow > 0",
        ("10-Year Return vs SPY", "Below 52-Week High", "Return on Equity", "Forward P/E"), "10-Year Return vs SPY",
    ),

    "busiest-week": Scan(
        "Busiest Week in Five Years", VOLUME, "More shares changed hands over the last five days than in any earlier week for five years.",
        "Weekly Volume Record >= 1", ("Weekly Volume Record", "1-Week Return", "1-Month Return", "Days Since Results"), "Weekly Volume Record",
    ),
    "busiest-month": Scan(
        "Busiest Month in Five Years", VOLUME, "More shares changed hands over the last 21 days than in any earlier month for five years.",
        "Monthly Volume Record >= 1", ("Monthly Volume Record", "1-Month Return", "3-Month Return", "Market Cap"), "Monthly Volume Record",
    ),
    "gap-up": Scan(
        "Opened Sharply Higher", VOLUME, "Opened at least 4% above the previous close on the last trading day in the data.",
        "Opening Gap >= 4", ("Opening Gap", "1-Day Return", "Last Day's Volume", "Days Since Results"), "Opening Gap",
    ),
    "heavy-buying": Scan(
        "Jumped on Heavy Trading", VOLUME, "Rose at least 4% in a day on far more volume than usual, twice or more in ten days.",
        "Big Up Days >= 2 AND Big Up Days > Big Down Days", ("Big Up Days", "Big Down Days", "1-Month Return", "Volume Trend"), "Big Up Days",
    ),
    "quiet-buying": Scan(
        "Volume Is Building Quietly", VOLUME, "Trading picked up, mostly on rising days, while the price has barely moved yet.",
        "Volume Trend > 1.15 AND Volume on Rising Days > 55 AND 1-Month Return > -3 AND 1-Month Return < 8 AND Above 200-Day Average > 0",
        ("Volume Trend", "Volume on Rising Days", "1-Month Return", "Below 52-Week High"), "Volume Trend",
    ),
    "long-wait": Scan(
        "Highest Price in Over a Year", MOMENTUM, "Last closed this high more than a year ago, so few holders are waiting to break even.",
        "Days Since a Higher Close > 252", ("Days Since a Higher Close", "3-Month Return", "Volume Trend", "Forward P/E"), "Days Since a Higher Close",
    ),

    "growth-and-strength": Scan(
        "Growth Is Picking Up, and So Is the Price", FAST, "Sales are speeding up, profit is rising and the stock is among the strongest of the market.",
        "Sales Speed-Up > 0 AND Profit Growth > 20 AND Revenue Growth > 10 AND Strength > 75 AND Below 52-Week High < 15",
        ("Sales Speed-Up", "Profit Growth", "Strength", "Below 52-Week High"), "Strength",
    ),
    "rule-of-40": Scan(
        "Growing and Generating Cash", FAST, "Sales growth plus free cash flow margin comes to over 40, a common test for software companies. Also asks for growth over 15% and high margins.",
        "Revenue Growth + 100 * Free Cash Flow / Sales > 40 AND Revenue Growth > 15 AND Operating Margin > 10 AND Gross Margin > 50 AND Sales > 0.25",
        ("Revenue Growth", "Free Cash Flow", "Sales", "Forward P/E"), "Revenue Growth",
    ),
    "small-and-growing": Scan(
        "Smaller Companies on the Rise", FAST, "Worth under $5 billion, with sales up at least 10% and a real profit.",
        "Market Cap < 5 AND Revenue Growth > 10 AND Net Margin > 5 AND Return on Equity > 10 AND Free Cash Flow > 0",
        ("Market Cap", "Revenue Growth", "Return on Equity", "Forward P/E"), "Revenue Growth",
    ),

    "quality-on-sale": Scan(
        "Good Businesses Marked Down", CHEAP, "High returns, free cash flow and no red flags, at least 20% under the yearly high.",
        "ROCE > 15 AND Below 52-Week High > 20 AND Free Cash Flow > 0 AND Red Flags = 0 AND Revenue Growth > 0",
        ("Below 52-Week High", "ROCE", "Forward P/E", "Revenue Growth"), "Below 52-Week High",
    ),
    "giants-fair-price": Scan(
        "Giants at a Modest Price", CHEAP, "Worth over $100 billion and priced under 18 times expected earnings.",
        "Market Cap > 100 AND Forward P/E > 0 AND Forward P/E < 18",
        ("Market Cap", "Forward P/E", "Free Cash Flow Yield", "Return on Equity"), "Forward P/E", True,
    ),
    "analyst-upside": Scan(
        "Analysts See Room to Rise", CHEAP, "The average target is at least 30% above the price, and the company makes money. Analysts lean optimistic.",
        "Upside to Analyst Target > 30 AND Forward P/E > 0 AND Free Cash Flow > 0 AND Return on Equity > 10",
        ("Upside to Analyst Target", "Forward P/E", "3-Month Return", "Revenue Growth"), "Upside to Analyst Target",
    ),

    "growing-payers": Scan(
        "Dividends with Growth Behind Them", INCOME, "Yields at least 1.5%, pays out under 60% of earnings, and sales have grown for five years.",
        "Dividend Yield > 1.5 AND Payout Ratio > 0 AND Payout Ratio < 60 AND 5-Year Sales Growth > 5 AND Free Cash Flow > 0",
        ("Dividend Yield", "Payout Ratio", "5-Year Sales Growth", "5-Year Return vs SPY"), "Dividend Yield",
    ),
    "calm-income": Scan(
        "Calm Dividend Payers", INCOME, "Yields at least 2.5% with smaller price swings than most stocks.",
        "Dividend Yield > 2.5 AND Volatility < 25 AND Beta < 0.8 AND Payout Ratio < 90",
        ("Dividend Yield", "Payout Ratio", "Volatility", "Beta"), "Dividend Yield",
    ),
    "paid-twice": Scan(
        "Dividends and Buybacks Together", INCOME, "Yields at least 1.5% and has cut its share count by over 5% in three years, out of free cash.",
        "Dividend Yield > 1.5 AND 3-Year Share Change < -5 AND Free Cash Flow > 0 AND Payout Ratio < 70",
        ("Dividend Yield", "3-Year Share Change", "Payout Ratio", "Forward P/E"), "Dividend Yield",
    ),

    "held-up": Scan(
        "Rose While the Market Fell", STEADY, "Gained at least 10% during SPY's deepest fall of the past year.",
        "Return in SPY's Last Big Fall > 10",
        ("Return in SPY's Last Big Fall", "1-Year Return", "Beta", "Forward P/E"), "Return in SPY's Last Big Fall",
    ),
    "smaller-falls": Scan(
        "Falls Less, Keeps Most of the Gains", STEADY, "On an average down day it lost under 40% of what SPY did, yet it gained over the year.",
        "Downside Capture < 40 AND Upside Capture > Downside Capture AND 1-Year Return > 0 AND Volatility < 30",
        ("Downside Capture", "Upside Capture", "1-Year Return", "Volatility"), "Downside Capture", True,
    ),
    "own-path": Scan(
        "Goes Its Own Way", SPREAD, "Barely moves with SPY, so it may spread your risk. It has also returned over 5% a year for five years.",
        "Correlation with SPY < 0.15 AND 5-Year Return > 5 AND Volatility < 40",
        ("Correlation with SPY", "5-Year Return", "Volatility", "Dividend Yield"), "Correlation with SPY", True,
    ),
    "steady-climb": Scan(
        "Steady Five-Year Climb", STEADY, "Returned over 8% a year for five years without ever falling more than 25% from a month-end high.",
        "5-Year Return > 8 AND 5-Year Worst Fall < 25",
        ("5-Year Return", "5-Year Worst Fall", "Volatility", "Forward P/E"), "5-Year Return",
    ),

    "gap-down": Scan(
        "Opened Sharply Lower", WARNINGS, "Opened at least 4% under the previous close on the last trading day in the data.",
        "Opening Gap <= -4", ("Opening Gap", "1-Day Return", "Last Day's Volume", "Days Since Results"), "Opening Gap", True, True,
    ),
    "heavy-selling": Scan(
        "Dropped on Heavy Trading", WARNINGS, "Fell at least 4% in a day on far more volume than usual, at least once in ten days.",
        "Big Down Days >= 1 AND Big Down Days > Big Up Days", ("Big Down Days", "1-Month Return", "Volume Trend", "Below 52-Week High"), "Big Down Days", warning=True,
    ),
    "losing-its-lead": Scan(
        "Leaders Losing Steam", WARNINGS, "At least 20 points ahead of SPY over the year, but at least 10 behind over the last three months.",
        "1-Year Return vs SPY > 20 AND 3-Month Return vs SPY < -10",
        ("1-Year Return vs SPY", "3-Month Return vs SPY", "Below 52-Week High", "Forward P/E"), "3-Month Return vs SPY", True, True,
    ),
    "stretched-dividends": Scan(
        "Dividends Under Strain", WARNINGS, "Yields at least 4% while paying out more than it earns. Real estate trusts often look like this without being in trouble.",
        "Dividend Yield > 4 AND Payout Ratio > 100",
        ("Dividend Yield", "Payout Ratio", "Free Cash Flow", "Debt to Equity"), "Dividend Yield", warning=True,
    ),

    "large-compounders": Scan(
        "Large Compounders", QUALITY, "Worth over $10 billion, growing at least 8% a year for five years, with high returns in every year on file.",
        "Market Cap > 10 AND 5-Year Sales Growth > 8 AND ROCE > 15 AND Weakest Yearly ROE > 10 AND Free Cash Flow > 0",
        ("5-Year Sales Growth", "ROCE", "Weakest Yearly ROE", "Forward P/E"), "ROCE",
    ),
    "profit-outpacing-sales": Scan(
        "Profit Outpacing Sales", FAST, "Profit grew more than twice as fast as sales, because margins widened.",
        "Profit Growth > 2 * Revenue Growth AND Revenue Growth > 8 AND Operating Margin Change > 2 AND Net Margin > 5 AND Sales > 0.25",
        ("Profit Growth", "Revenue Growth", "Operating Margin Change", "Forward P/E"), "Operating Margin Change",
    ),
    "profit-jump": Scan(
        "Profit Expected to Jump", FAST, "Analysts expect earnings high enough to cut the P/E by over 30%, and sales are already growing. Forecasts can miss.",
        "Forward P/E > 0 AND P/E > 0 AND Forward P/E < 0.7 * P/E AND Forward P/E < 25 AND Revenue Growth > 15 AND Free Cash Flow > 0",
        ("P/E", "Forward P/E", "Revenue Growth", "3-Month Return"), "Revenue Growth",
    ),
    "cheap-and-improving": Scan(
        "Cheap and Getting Better", CHEAP, "Under 15 times expected earnings, while sales are speeding up and margins are widening.",
        "Forward P/E > 0 AND Forward P/E < 15 AND Sales Speed-Up > 0 AND Operating Margin Change > 0 AND Revenue Growth > 5 AND Free Cash Flow > 0",
        ("Forward P/E", "Sales Speed-Up", "Operating Margin Change", "3-Month Return"), "Forward P/E", True,
    ),

    "strongest-stocks": Scan(
        "The Strongest Tenth", MOMENTUM, "Outpaced over 90% of the stocks here, and still close to the yearly high.",
        "Strength > 90 AND Above 200-Day Average > 0 AND Below 52-Week High < 10",
        ("Strength", "3-Month Return", "1-Year Return", "Below 52-Week High"), "Strength",
    ),
    "high-on-volume": Scan(
        "New High on Rising Volume", VOLUME, "At a new 52-week high this week, with more trading over the month than in the three before.",
        "Days Since 52-Week High <= 4 AND Volume Trend > 1.15",
        ("Volume Trend", "Volume on Rising Days", "1-Month Return", "Strength"), "Volume Trend",
    ),
    "big-movers": Scan(
        "Big, Busy Movers", VOLUME, "Moved over 5% in a week, up or down, with over $500 million traded a day.",
        "Dollar Volume > 0.5 AND (1-Week Return > 5 OR 1-Week Return < -5)",
        ("Dollar Volume", "1-Week Return", "1-Month Return", "Days to Results"), "Dollar Volume",
    ),
    "pullback": Scan(
        "Pullback in an Uptrend", TURNS, "Up over 15% on the year and still above its long-term average, but weak lately.",
        "1-Year Return > 15 AND 200-Day Average Slope > 0 AND Above 200-Day Average > 0 AND Above 50-Day Average < 0 AND RSI < 45",
        ("RSI", "Above 50-Day Average", "Above 200-Day Average", "1-Year Return"), "RSI", True,
    ),
    "resting-near-high": Scan(
        "Resting Near Its High", TURNS, "Flat for a month within 5% of the yearly high, as trading quiets down.",
        "Below 52-Week High < 5 AND 1-Month Return > -3 AND 1-Month Return < 3 AND Volume Trend < 0.9 AND Strength > 60 AND 200-Day Average Slope > 0",
        ("Below 52-Week High", "1-Month Return", "Volume Trend", "Strength"), "Strength",
    ),
    "reclaimed-average": Scan(
        "Back Above Its Long-Term Average", TURNS, "Down over six months, but it gained over 5% in the last one and is just above its 200-day average.",
        "Above 200-Day Average > 0 AND Above 200-Day Average < 5 AND 1-Month Return > 5 AND 6-Month Return < 0",
        ("Above 200-Day Average", "1-Month Return", "6-Month Return", "Revenue Growth"), "1-Month Return",
    ),

    "sturdy": Scan(
        "Sturdy in Every Way", STEADY, "Small price swings, a worst fall under 30% in five years, and little debt.",
        "Volatility < 28 AND 5-Year Worst Fall < 30 AND Total Debt < 2 * EBITDA AND Current Ratio > 1 AND Free Cash Flow > 0",
        ("Volatility", "5-Year Worst Fall", "Current Ratio", "5-Year Return"), "Volatility", True,
    ),
    "large-own-path": Scan(
        "Giants That Go Their Own Way", SPREAD, "Worth over $25 billion, barely moving with SPY, and up over 5% a year for five years.",
        "Market Cap > 25 AND Correlation with SPY < 0.15 AND 5-Year Return > 5",
        ("Correlation with SPY", "Market Cap", "5-Year Return", "Volatility"), "Correlation with SPY", True,
    ),
    "low-beta-growth": Scan(
        "Growth Without the Swings", SPREAD, "Sales up at least 7% a year for five years, with a beta under 0.7.",
        "Beta < 0.7 AND Volatility < 35 AND 5-Year Sales Growth > 7 AND Return on Equity > 12 AND Free Cash Flow > 0",
        ("Beta", "5-Year Sales Growth", "Return on Equity", "Forward P/E"), "5-Year Sales Growth",
    ),
    "easy-to-trade": Scan(
        "Calm and Easy to Trade", SPREAD, "Over $500 million changes hands a day, so a large order moves the price less. Price swings are modest too.",
        "Dollar Volume > 0.5 AND Volatility < 28 AND Beta < 1.1",
        ("Dollar Volume", "Market Cap", "Volatility", "Beta"), "Dollar Volume",
    ),

    "buying-the-dip": Scan(
        "Insiders Buying After a Fall", INSIDERS, "Down over 15% in six months, and insiders bought more on the open market than they sold.",
        "Insider Buyers >= 1 AND Insider Buying > Insider Selling AND 6-Month Return < -15",
        ("Insider Buyers", "Insider Buying", "6-Month Return", "Forward P/E"), "Insider Buying",
    ),
    "several-insiders": Scan(
        "Several Buy, Nobody Sells", INSIDERS, "At least three insiders bought on the open market in the past 90 days, and none sold.",
        "Insider Buyers >= 3 AND Insider Sellers = 0",
        ("Insider Buyers", "Insider Buying", "3-Month Return", "Forward P/E"), "Insider Buyers",
    ),
    "funds-back-leaders": Scan(
        "Funds Adding to Leaders", FUNDS, "At least seven of the ten largest owners added to a stock that is already ahead of SPY.",
        "Large Owners Adding >= 7 AND 6-Month Return vs SPY > 0 AND Strength > 70 AND Free Cash Flow > 0",
        ("Large Owners Adding", "Large Owners Cutting", "6-Month Return vs SPY", "Strength"), "Strength",
    ),
    "funds-buy-the-fall": Scan(
        "Funds Adding to Fallen Stocks", FUNDS, "At least 25% under the yearly high, while six or more of the ten largest owners added.",
        "Large Owners Adding >= 6 AND Below 52-Week High > 25 AND Free Cash Flow > 0 AND Return on Equity > 8",
        ("Large Owners Adding", "Below 52-Week High", "Return on Equity", "Forward P/E"), "Large Owners Adding",
    ),
    "short-squeeze": Scan(
        "Rising Against the Short Sellers", FUNDS, "Up over 10% in a month with at least 10% of its shares sold short. Closing those bets means buying, which can push it further.",
        "Short Interest > 10 AND 1-Month Return > 10 AND Above 50-Day Average > 0",
        ("Short Interest", "1-Month Return", "Volume Trend", "Volatility"), "Short Interest",
    ),

    "cash-backed": Scan(
        "Profits Backed by Cash", CLEAN, "Free cash flow is higher than reported profit, with no red flags in its filings.",
        "Free Cash Flow > Net Margin * Sales / 100 AND Net Margin > 8 AND Red Flags = 0 AND Years of Positive Free Cash Flow >= 8",
        ("Free Cash Flow", "Net Margin", "Years of Positive Free Cash Flow", "Free Cash Flow Yield"), "Free Cash Flow Yield",
    ),
    "clean-growth": Scan(
        "Clean and Growing", CLEAN, "No red flags and hardly any new shares, with sales up over 10% and cash to show for it.",
        "Red Flags = 0 AND Revenue Growth > 10 AND Free Cash Flow Yield > 3 AND 1-Year Share Change <= 1 AND ROCE > 10",
        ("Revenue Growth", "Free Cash Flow Yield", "1-Year Share Change", "Forward P/E"), "Revenue Growth",
    ),
    "low-debt-high-return": Scan(
        "High Returns, Little Debt", CLEAN, "Could repay all its debt from a year of operating earnings, and has no red flags.",
        "Red Flags = 0 AND Total Debt < EBITDA AND Current Ratio > 1.5 AND ROCE > 15 AND Free Cash Flow > 0",
        ("ROCE", "Total Debt", "EBITDA", "Forward P/E"), "ROCE",
    ),
    "reliable-cash": Scan(
        "Cash in Every Year on File", CLEAN, "Positive free cash flow in at least ten years, no more shares than three years ago, and no red flags.",
        "Years of Positive Free Cash Flow >= 10 AND 3-Year Share Change <= 0 AND Red Flags = 0 AND ROCE > 12",
        ("Years of Positive Free Cash Flow", "3-Year Share Change", "ROCE", "Free Cash Flow Yield"), "Free Cash Flow Yield",
    ),
    "share-printing": Scan(
        "Printing New Shares", WARNINGS, "The share count grew over 8% in a year, so each share owns less. A merger can cause it too.",
        "1-Year Share Change > 8", ("1-Year Share Change", "3-Year Share Change", "Free Cash Flow", "Revenue Growth"), "1-Year Share Change", warning=True,
    ),
    "cash-running-out": Scan(
        "Under Two Years of Cash", WARNINGS, "Losing money, and at last year's pace its cash would be gone within two years.",
        "Free Cash Flow < 0 AND Cash < -2 * Free Cash Flow AND Net Margin < 0",
        ("Cash", "Free Cash Flow", "Total Debt", "1-Year Share Change"), "Free Cash Flow", True, True,
    ),
}


# Sets of columns that a visitor can switch to on any result. "Overview" is the screen's own columns.
OVERVIEW = "Overview"
KEY_NUMBERS = "Key Numbers"
COLUMN_SETS = {
    KEY_NUMBERS: ("Price", "Market Cap", "P/E", "Revenue Growth", "Profit Growth", "Net Margin", "Return on Equity", "Debt to Equity", "Dividend Yield"),
    "Returns": ("1-Day Return", "1-Week Return", "1-Month Return", "3-Month Return", "1-Year Return", "5-Year Return"),
    "Against SPY": ("1-Month Return vs SPY", "3-Month Return vs SPY", "1-Year Return vs SPY", "5-Year Return vs SPY",
                    "Years Ahead of SPY", "Strength"),
    "Technical": ("Below 52-Week High", "Above 50-Day Average", "Above 200-Day Average", "RSI", "Volume Trend", "Volatility"),
    "Valuation": ("Market Cap", "Forward P/E", "P/E", "PEG", "Price to Sales", "EV to EBITDA"),
    "Growth": ("Revenue Growth", "Profit Growth", "3-Year Sales Growth", "5-Year Sales Growth", "5-Year Profit Growth", "Sales Speed-Up", "Forecast Change"),
    "Profit": ("Sales", "EBITDA", "Quarterly Profit", "Gross Margin", "Operating Margin", "Net Margin"),
    "Balance Sheet": ("Cash", "Total Debt", "Debt to Equity", "Current Ratio", "1-Year Debt Change", "3-Year Share Change"),
    "Cash Flow": ("Free Cash Flow", "Free Cash Flow Yield", "Years of Positive Free Cash Flow", "Dividend Yield", "Payout Ratio"),
    "Ratios": ("Return on Equity", "ROCE", "Return on Assets", "Piotroski Score", "Price to Book", "Red Flags"),
    "Owners": ("Insider Ownership", "Institutional Ownership", "Insider Buyers", "Insider Sellers", "Large Owners Adding", "Short Interest"),
}


# What a company worth $1 billion, or trading $1 billion a day, compares with in another country, in its own unit. By rank
# rather than by exchange rate: India's companies are smaller, and its shares change hands less.
SCALES = {"in": {"Market Cap": 5000, "Dollar Volume": 500}}  # crores of rupees
# Screens that find too many companies in another country to be of use get stricter rules there.
STRICTER = {"in": {
    "fast-growers": {
        "about": "Sales and profit both up at least 30% on the year, with at least 10% of sales left as profit.",
        "query": "Revenue Growth > 30 AND Profit Growth > 30 AND Net Margin > 10",
    },
    "classic-value": {
        "about": "Benjamin Graham's limit: P/E times price to book under 22.5, with bills well covered. Worth over \u20b92,500 crore.",
        "query": SCANS["classic-value"].query + " AND Market Cap > 0.5",
    },
    "magic-formula": {  # the ranking covers many tiny companies there, so the best of the larger ones sit further down
        "about": "Joel Greenblatt's ranking: good businesses at low prices, judged by operating income. Worth over \u20b95,000 crore.",
        "query": "Magic Formula Rank <= 100 AND Market Cap > 1",
    },
}}


@functools.lru_cache(maxsize=None)
def for_country(country):
    """SCANS with the names, texts and size limits that fit a country."""
    scales = SCALES.get(country.code)
    if not scales:
        return SCANS
    size = re.compile(rf"({'|'.join(scales)}) ([<>]=?) ([\d.]+)")

    def rescale(found):
        return f"{found[1]} {found[2]} {float(found[3]) * scales[found[1]]:g}"

    stricter = STRICTER.get(country.code, {})
    return {
        key: scan._replace(**{name: countries.words(getattr(scan, name), country) for name in ("name", "about")},
                           query=countries.words(size.sub(rescale, scan.query), country))
        for key, scan in ((key, scan._replace(**stricter.get(key, {}))) for key, scan in SCANS.items())
    }
