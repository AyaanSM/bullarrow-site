"""The indexes, funds, currencies and commodities that have price bars, besides the stocks. No Streamlit and no Yahoo.

fetch_bars.py collects them and any chart can show them. To add one, add its Yahoo symbol and a plain name here
or in market_groups.py, then run
the "Update price bars" workflow.
"""

import market_groups

INDEXES = {
    "^GSPC": "S&P 500 Index", "^DJI": "Dow Jones Index", "^IXIC": "Nasdaq Composite Index", "^NDX": "Nasdaq 100 Index",
    "^RUT": "Russell 2000 Index, Small Companies", "^VIX": "Fear Gauge (VIX)", "^TNX": "10-Year Treasury Yield, Percent",
    "^FVX": "5-Year Treasury Yield, Percent", "^TYX": "30-Year Treasury Yield, Percent", "^IRX": "3-Month Treasury Yield, Percent",
}
FUNDS = {"SPY": "S&P 500 (SPDR Fund)", "QQQ": "Nasdaq 100 (Invesco Fund)", "DIA": "Dow 30 (SPDR Fund)", "IWM": "Russell 2000, Small Companies (iShares Fund)"}
SECTORS = {
    "XLK": "Technology (Sector Fund)", "XLF": "Financials (Sector Fund)", "XLV": "Health Care (Sector Fund)", "XLE": "Energy (Sector Fund)",
    "XLI": "Industrials (Sector Fund)", "XLY": "Consumer Discretionary (Sector Fund)", "XLP": "Consumer Staples (Sector Fund)",
    "XLU": "Utilities (Sector Fund)", "XLC": "Communications (Sector Fund)", "XLB": "Materials (Sector Fund)", "XLRE": "Real Estate (Sector Fund)",
}
STYLES = {
    "IVE": "Large Value Companies (Fund)", "IVW": "Large Growth Companies (Fund)", "IVV": "Large Companies (Fund)",
    "IJJ": "Mid-Size Value Companies (Fund)", "IJH": "Mid-Size Companies (Fund)",
    "IJK": "Mid-Size Growth Companies (Fund)", "IJS": "Small Value Companies (Fund)", "IJR": "Small Companies (Fund)", "IJT": "Small Growth Companies (Fund)",
}
BONDS = {
    "AGG": "US Bonds (Fund)", "GOVT": "US Treasuries (Fund)", "TLT": "Long US Treasuries (Fund)", "TIP": "Inflation-Protected Treasuries (Fund)",
    "MUB": "City and State Bonds (Fund)", "LQD": "High-Grade Company Bonds (Fund)", "HYG": "High-Yield Company Bonds (Fund)", "CWB": "Convertible Bonds (Fund)",
}
WORLD = {
    "VT": "Whole World (Fund)", "EFA": "Developed Markets (Fund)", "VEA": "Developed Markets, Wider (Fund)", "EEM": "Emerging Markets (Fund)",
    "EWQ": "France (Fund)", "EWG": "Germany (Fund)", "EWU": "United Kingdom (Fund)", "EWA": "Australia (Fund)", "EWJ": "Japan (Fund)",
    "MCHI": "China (Fund)", "EZA": "South Africa (Fund)", "EWZ": "Brazil (Fund)", "EWW": "Mexico (Fund)", "INDA": "India (Fund)", "EWY": "South Korea (Fund)",
}
CURRENCIES = {
    "DX-Y.NYB": "US Dollar Index", "EURUSD=X": "Euro in US Dollars", "GBPUSD=X": "British Pound in US Dollars", "JPY=X": "Japanese Yen for One US Dollar",
    "BTC-USD": "Bitcoin",
}
COMMODITIES = {
    "GC=F": "Gold", "SI=F": "Silver", "HG=F": "Copper", "CL=F": "Crude Oil (WTI)", "BZ=F": "Crude Oil (Brent)", "NG=F": "Natural Gas",
}
# Everything else the Market Dashboard lists, named as it is there. A number that isn't in dollars is an index.
def _name(group, market):
    if group.funds:
        return f"{market.name} (fund)"
    if market.symbol.endswith("=X"):  # a rise means a stronger euro, but a weaker rupee
        return f"{market.name} in US Dollars" if market.symbol.endswith("USD=X") else f"{market.name} for One US Dollar"
    return f"{market.name}, {market.about}" if market.kind == "number" else market.name


MORE = {market.symbol: _name(group, market) for group in [*market_groups.MORE.values(), *market_groups.FOUND.values()] for market in group.markets}
NAMES = {**MORE, **FUNDS, **INDEXES, **SECTORS, **STYLES, **BONDS, **WORLD, **CURRENCIES, **COMMODITIES}


def decimals(symbol):
    """Currencies move in the fourth decimal."""
    return 4 if symbol.endswith("USD=X") or symbol in ("CNY=X", "CAD=X", "CHF=X", "SGD=X", "BRL=X", "PLN=X") else 2
