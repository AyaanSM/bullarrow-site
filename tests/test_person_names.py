import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from person_names import first_name_first


@pytest.mark.parametrize("filed, shown", [
    ("Olivan Javier", "Javier Olivan"), ("Cook Timothy D", "Timothy D. Cook"), ("BERKSHIRE HATHAWAY INC", "BERKSHIRE HATHAWAY INC"), ("Vanguard Group Inc", "Vanguard Group Inc"),
])
def test_the_first_name_comes_first(filed, shown):
    assert first_name_first(filed) == shown


def test_an_uncertain_name_stays_as_it_was_filed():
    assert first_name_first("Timothy Xqzt") == "Timothy Xqzt" and first_name_first("") == ""
