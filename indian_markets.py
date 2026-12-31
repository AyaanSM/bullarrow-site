"""India's indexes and funds that have price bars, with plain names. No Streamlit and no Yahoo.

The counterpart of chart_symbols.py. Every symbol was checked to have daily prices at Yahoo on 2026-12-25.
"""

import re

INDEXES = {
    "^NSEI": "Nifty 50 Index", "^BSESN": "Sensex Index", "^CRSLDX": "Nifty 500 Index", "NIFTYMIDCAP150.NS": "Nifty Midcap 150 Index, Medium Companies",
    "^INDIAVIX": "Fear Gauge (India VIX)",
}
SECTORS = {
    "^NSEBANK": "Banks (Nifty Bank Index)", "NIFTY_FIN_SERVICE.NS": "Financial Services (Nifty Index)", "^CNXIT": "Technology (Nifty IT Index)",
    "^CNXPHARMA": "Medicines (Nifty Pharma Index)", "^CNXAUTO": "Cars and Motorbikes (Nifty Auto Index)", "^CNXFMCG": "Everyday Goods (Nifty FMCG Index)",
    "^CNXMETAL": "Metals (Nifty Metal Index)", "^CNXENERGY": "Energy (Nifty Energy Index)", "^CNXREALTY": "Property (Nifty Realty Index)",
    "^CNXINFRA": "Infrastructure (Nifty Index)", "^CNXPSUBANK": "Government-Owned Banks (Nifty PSU Bank Index)",
}
FUNDS = {"NIFTYBEES.NS": "Nifty 50 (Nippon India Fund)", "GOLDBEES.NS": "Gold in Rupees (Nippon India Fund)"}
CURRENCIES = {"INR=X": "Indian Rupees for One US Dollar"}
NAMES = {**INDEXES, **SECTORS, **FUNDS, **CURRENCIES}

# ---------------------------------------------------------------- names of companies

ENDING = re.compile(r"[ ,]+(limited|ltd)\.?$", re.IGNORECASE)
CUT = re.compile(r" L$")  # Yahoo's names of new companies stop after so many letters
LETTERS = {"HEG", "SS", "LCC", "ESDS", "TMC", "F&B", "(I)"}  # the words that stay in capitals in a name that is all capitals


def plain_name(name):
    """Tata Consultancy Services for Tata Consultancy Services Limited, and Shukra Medtech for SHUKRA MEDTECH LIMITED."""
    name = " ".join(str(name).split())
    loud = name.upper() == name
    short = ENDING.sub("", name)
    if loud:
        short = " ".join(word if word in LETTERS or not re.search("[A-Z]", word) else word.capitalize() if word[0] != "(" else f"({word[1:].capitalize()}" for word in CUT.sub("", short).split())
    return short.removeprefix("The ") or name
