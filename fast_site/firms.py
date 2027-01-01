"""The thousands of investors that only the search on Top Investors leads to.

A finished page for each would take hours and more files than the host allows. So the page is saved once, with a gap
where the firm goes, and each firm is one small file with what belongs there. page.js puts the two together:

    firms/page.gz        {html, styles} of Top Investors, with GAP in it
    firms/1067983.gz     what the page shows of the firm, by its number at the SEC
"""

import json
import multiprocessing

import page_writer
import writing  # first, as it puts page_writer in place of Streamlit
import look
import smart_money_view
import visits

ADDRESS = "top-investors"
GAP = "<!--firm-->"


def part(key):
    page = page_writer.new_page(ADDRESS, {smart_money_view.FIRM: key})
    smart_money_view.draw_firm(key, smart_money_view.load_firms(), look.colors(False))
    return "".join(piece if isinstance(piece, str) else piece.html() for piece in page.body.inside)


def _save_some(keys):
    page_writer.FIRST_ROWS = smart_money_view.smart.KEPT_OF_EVERYONE  # a long table's rows stay with it, as that is one file less
    failed = []
    for key in keys:
        try:
            writing.save(f"firms/{key}.gz", writing.packed(writing.finished(part(key))))
        except Exception as error:  # one odd report must not stop the others
            failed.append((key, f"{type(error).__name__}: {error}"))
    return failed


def save_all(workers):
    """How many firms were saved, and which failed. The page's caches are filled by now, and the workers share them."""
    keys = list(smart_money_view.load_firms().index)
    if not keys:
        return 0, []
    page_writer.FIRST_ROWS, usual = smart_money_view.smart.KEPT_OF_EVERYONE, page_writer.FIRST_ROWS
    page = visits.open(ADDRESS, {smart_money_view.FIRM: keys[0]}).page
    whole, inside = writing.below_the_bar(page), part(keys[0])
    page_writer.FIRST_ROWS = usual
    if whole.count(inside) != 1:
        raise RuntimeError("A firm looks different by itself than on its page")
    writing.save("firms/page.gz", writing.packed(json.dumps({"html": writing.finished(whole.replace(inside, GAP)), "styles": writing.styles_only(page)}, ensure_ascii=False)))
    with multiprocessing.get_context("fork").Pool(workers) as pool:
        failed = [each for some in pool.imap_unordered(_save_some, [keys[start::workers * 8] for start in range(workers * 8)]) for each in some]
    return len(keys) - len(failed), failed
