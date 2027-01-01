"""How amounts in other currencies than dollars are written on the pages of foreign companies.

The texts of the financial statements are made with dollars. in_money() puts the company's own currency in their place, so that one set of
sentences serves every company and no dollar sign is left beside an amount in Taiwan dollars. Nothing is converted.
"""

DOLLARS = "USD"
# The sign in front of an amount, and the name after "In millions of". A currency without an entry is written with its code, as in CHF 100.
CURRENCIES = {
    "AED": ("AED ", "UAE dirhams"), "ARS": ("ARS ", "Argentine pesos"), "AUD": ("A$", "Australian dollars"), "BRL": ("R$", "Brazilian reais"), "CAD": ("C$", "Canadian dollars"),
    "CHF": ("CHF ", "Swiss francs"), "CLP": ("CLP ", "Chilean pesos"), "CNY": ("CN¥", "Chinese yuan"), "COP": ("COP ", "Colombian pesos"),
    "DKK": ("DKK ", "Danish kroner"), "EUR": ("€", "euros"), "GBP": ("£", "British pounds"), "HKD": ("HK$", "Hong Kong dollars"),
    "IDR": ("Rp ", "Indonesian rupiah"), "ILS": ("₪", "Israeli shekels"), "INR": ("₹", "Indian rupees"), "JPY": ("¥", "Japanese yen"),
    "KRW": ("₩", "South Korean won"), "KZT": ("₸", "Kazakh tenge"), "MXN": ("MX$", "Mexican pesos"), "MYR": ("RM ", "Malaysian ringgit"),
    "NOK": ("NOK ", "Norwegian kroner"), "NZD": ("NZ$", "New Zealand dollars"), "PEN": ("S/ ", "Peruvian soles"), "PHP": ("₱", "Philippine pesos"),
    "PLN": ("PLN ", "Polish zloty"), "SEK": ("SEK ", "Swedish kronor"), "SGD": ("S$", "Singapore dollars"), "THB": ("฿", "Thai baht"),
    "TRY": ("₺", "Turkish lira"), "TWD": ("NT$", "Taiwan dollars"), "VND": ("₫", "Vietnamese dong"), "ZAR": ("R ", "South African rand"),
}

FAST_PRICES = {"ARS": "Argentina", "TRY": "Turkey"}  # where money loses worth so fast that the years can't be compared


def sign(money):
    return "$" if money == DOLLARS else CURRENCIES.get(money, (f"{money} ",))[0]


def name(money):
    return "US dollars" if money == DOLLARS else CURRENCIES.get(money, ("", money))[1]


def in_money(text, money):
    """The text with this currency in place of dollars."""
    return text if money == DOLLARS else text.replace("$", sign(money)).replace("In millions of dollars", f"In millions of {name(money)}").replace("in millions of dollars", f"in millions of {name(money)}")
