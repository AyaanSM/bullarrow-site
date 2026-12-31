import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import option_greeks as greeks


def test_the_textbook_example():
    """Hull, Options, Futures and Other Derivatives: share 49, strike 50, 5% interest, 20% volatility, 20 weeks."""
    years = 20 / 52
    price = greeks.value("Call", 49, 50, years, .05, 0, .2)
    assert price == pytest.approx(2.40, abs=.005)
    found = greeks.estimate("Call", 49, 50, years * 365, price, .05)
    assert found.swing == pytest.approx(.2, abs=1e-6)
    assert found.delta == pytest.approx(.522, abs=.001)
    assert found.theta * 365 == pytest.approx(-4.31, abs=.01)
    assert found.vega * 100 == pytest.approx(12.1, abs=.05)


@pytest.mark.parametrize("kind", ["Call", "Put"])
def test_each_number_is_what_the_price_really_does(kind):
    share, strike, days, rate, payout, swing = 100, 110, 200, .045, .02, .5
    at = lambda share=share, days=days, swing=swing: greeks.value(kind, share, strike, days / 365, rate, payout, swing)
    found = greeks.estimate(kind, share, strike, days, at(), rate, payout)
    assert found.delta == pytest.approx((at(share=100.01) - at(share=99.99)) / .02, abs=1e-4)
    assert found.theta == pytest.approx((at(days=199.9) - at(days=200.1)) / .2, abs=1e-4)
    assert found.vega == pytest.approx((at(swing=.501) - at(swing=.499)) / .2, abs=1e-4)


def test_a_price_that_cannot_be_right_gives_nothing():
    assert greeks.estimate("Call", 100, 90, 30, 5, .04) is None  # worth more than 10 at once
    assert greeks.estimate("Call", 100, 90, 30, 101, .04) is None
    assert greeks.estimate("Call", 100, 90, 0, 12, .04) is None
    assert greeks.estimate("Call", float("nan"), 90, 30, 12, .04) is None
    assert greeks.estimate("Call", 100, 90, 30, 12, math.nan) is None


def test_rate_between_two_lengths():
    rates = {.5: 4.0, 1: 5.0}
    assert greeks.rate_for(rates, 365 * .75) == pytest.approx(math.log(1.045))
    assert greeks.rate_for(rates, 7) == pytest.approx(math.log(1.04))
    assert greeks.rate_for(rates, 3650) == pytest.approx(math.log(1.05))
    assert math.isnan(greeks.rate_for({}, 30))
