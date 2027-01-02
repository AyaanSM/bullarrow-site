"""The new page Company Fears, visitor_tools/fears.js, which worries.js starts at ?new=1."""

import re
from pathlib import Path

import company_worries_view

TOOLS = Path(__file__).resolve().parents[1] / "visitor_tools"


def test_the_styles_are_in_the_script():
    script = company_worries_view.script()
    assert "/* fears.css */" not in script and "--bar-full" in script


def test_worries_hands_over_all_that_the_new_page_reads_with():
    given = re.search(r"^const TOOLS = \{(.*?)\};", (TOOLS / "worries.js").read_text(), re.M)[1]
    used = re.search(r"const \{([^}]*)\} = tools;", (TOOLS / "fears.js").read_text())[1]
    names = lambda text: {name.split(":")[0].strip() for name in text.split(",")}  # noqa: E731
    assert names(used) <= names(given)


def test_it_never_says_what_to_do_with_a_share():
    script = (TOOLS / "fears.js").read_text()
    assert not re.search(r"(?i)\b(?:should (?:buy|sell)|buy now|sell now|safe (?:stock|investment))\b", script)
