"""Marks that say which market or company a price on a page belongs to, for fast_site/prices.js.

A marked price lights up when it changes, on bullarrow.com. The Streamlit site leaves the marks alone.

    price(symbol)          the text is its newest price, which the browser may renew by itself
    move(symbol)           the same for today's change. Its class ends with up, down or flat
    move(symbol, True)     for a change that has no price beside it, so it lights up itself
    when(symbol)           a sentence that says when the price is from
    figure(name)           a number that something else renews, such as a holding's value. It only lights up
"""

import html


def _mark(name, value):
    return f' {name}="{html.escape(str(value), quote=True)}"'


def price(symbol):
    return _mark("data-tick", symbol)


def move(symbol, alone=False):
    return _mark("data-move", symbol) + (" data-alone" if alone else "")


def when(symbol):
    """The text says when a company's price is from, and the browser may write it again with a newer time."""
    return _mark("data-when", symbol)


def last(symbol, close, day):
    """The last close that a page knows, for a market whose change of today isn't in the prices that come at night."""
    return _mark("data-of", symbol) + _mark("data-last", close) + _mark("data-day", day)


def worth(symbol, supply):
    """What all coins of one kind are worth, which moves with the price."""
    return _mark("data-worth", symbol) + _mark("data-supply", supply)


def gap(symbol, before):
    """How far the price is from an older one, such as the highest close, which changes with the price."""
    return _mark("data-gap", symbol) + _mark("data-before", before)


def figure(name):
    return _mark("data-lit", name)
