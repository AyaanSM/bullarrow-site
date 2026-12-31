"""The dark boxes, and how a visitor makes the chart dark. No Streamlit page is drawn."""

import types

import pytest

import browser_store
import look
import page_look


@pytest.fixture
def drawn(monkeypatch):
    drawn = types.SimpleNamespace(styles=[], keys=[], buttons=[])
    monkeypatch.setattr(page_look, "st", types.SimpleNamespace(
        html=drawn.styles.append, container=lambda key: drawn.keys.append(key) or key,
        button=lambda label, on_click, args, **_: drawn.buttons.append((label, on_click, args)),
    ))
    return drawn


def test_a_box_is_dark_and_only_its_own(drawn):
    box, colors = page_look.dark_box("trades")
    assert colors["surface"] == look.DARK["surface"] and box == "dark_box_trades"
    assert f".st-key-{box} {{background: {look.DARK['surface']}" in drawn.styles[0] and ":root" not in drawn.styles[0]
    assert page_look.dark_box("chart", dark=False)[1]["surface"] == look.LIGHT["surface"]


def test_a_visitors_pick_for_the_chart_is_kept(drawn, monkeypatch):
    saved = {}
    monkeypatch.setattr(browser_store, "read", saved.get)
    monkeypatch.setattr(browser_store, "write", lambda name, value: saved.update({name: value}))
    for label, dark_after in (("Dark Chart", True), ("Light Chart", False)):
        page_look.draw_switch(page_look.chart_is_dark())
        name, press, args = drawn.buttons[-1]
        assert name == label
        press(*args)
        assert page_look.chart_is_dark() == dark_after
