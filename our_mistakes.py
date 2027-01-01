"""The figures we got wrong and corrected, newest first, for the How It Works page. No Streamlit.

Add a mistake here once its repair is live and visitors could have seen it: what the site showed, what is right, and how many
companies it touched. Only what was checked goes in. A line is never taken out, and a correction of one says so in its text.
"""

from typing import NamedTuple


class Mistake(NamedTuple):
    day: str  # when it was corrected
    title: str
    wrong: str
    now: str
    countries: tuple = ("us",)


MISTAKES = [
    Mistake("2026-12-30", "Banks' Sales Counted the Interest They Pay",
            "Of 52 banks we checked, 10 showed sales moving the wrong way. We said Bank of America's fell 2.9%. Its own report says they rose 3.2%.",
            "A bank's sales are now what is left after the interest it pays, as in its report."),
    Mistake("2026-12-30", "Free Cash Flow Was Too High at 45 Companies",
            "Some reports no longer give one total for spending on equipment, and we took a part of it for the whole. Delta Air Lines showed $7.1 billion. The right figure was $3.0 billion.",
            "It is left blank where a report gives no total that we can read."),
    Mistake("2026-12-28", "Some Option Trades Looked More Unusual Than They Were",
            "For December 24, the count of open contracts we got from Yahoo Finance left out the trades of the day before.",
            "We corrected that day, and check every day against the next morning's count."),
    Mistake("2026-12-27", "Free Cash Flow Didn't Match the Companies' Reports",
            "Yahoo Finance works it out in its own way. At 765 of 839 large companies it was more than 5% away from the report.",
            "We work it out from the reports. After that, 18 of 840 were still more than 5% away."),
    Mistake("2026-12-27", "Companies With Debt Were Called Almost Free of It",
            "We missed bonds that can be turned into shares, for example at Snowflake and Cloudflare.",
            "Those bonds count as debt."),
    Mistake("2026-12-27", "Indian Stocks Were Compared With the US Market",
            "Beta says how strongly a stock moves with its market. For Indian stocks, Yahoo Finance measured it against the US market.",
            "We measure it against the Indian market.", ("in",)),
]


def of(code):
    return [one for one in MISTAKES if code in one.countries]
