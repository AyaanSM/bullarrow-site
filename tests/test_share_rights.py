"""Warrants and notes that can turn into shares, read from the data of a report. The numbers are those of real reports."""

import share_rights

END = "2026-09-30"


def fact(name, value, when, **names):
    return name, str(value), None, when, {f"{axis}Axis": f"{member}Member" for axis, member in names.items()}


def series(member, shares, price, until=None, when=END):
    of = {"ClassOfWarrantOrRight": member}
    return [fact(share_rights.NUMBER[0], shares, when, **of), fact(share_rights.PRICE[0], price, when, **of)] + ([fact(share_rights.UNTIL[0], until, when, **of)] if until else [])


def total(shares, kind="Warrant"):
    return share_rights.TABLE, str(shares), "2026-07-01", END, {"AntidilutiveSecuritiesExcludedFromComputationOfEarningsPerShareByAntidilutiveSecuritiesAxis": f"{kind}Member"}


def test_each_series_and_whether_they_add_up():
    rows = series("July2026Offering", 44_795_314, 1.1, "2031-07-19") + series("AprilSeriesA", 12_500_000, 1.4, "2027-04-01") + [total(57_295_314)]
    told = share_rights.told(rows, END, 187_000_000)
    assert told["lines"] == [["warrants", "July 2026 Offering", 44_795_314, 1.1, "2031-07-19", END, None], ["warrants", "April Series A", 12_500_000, 1.4, "2027-04-01", END, None]]
    assert told["checked"] and told["totals"] == {"warrants": 57_295_314}


def test_what_has_ended_or_is_too_much_is_left_out():
    rows = series("Old", 5_000_000, 2, "2026-05-01") + series("New", 4_000_000, 3, "2028-05-01") + series("Issued", 9_000_000, 4, "2030-05-01", "2025-11-01") + [total(4_000_000)]
    assert [line[1] for line in share_rights.told(rows, END, 50_000_000)["lines"]] == ["New"]


def test_a_list_with_a_gap_is_not_called_checked():
    assert not share_rights.told(series("New", 4_000_000, 3) + [total(9_000_000)], END, 50_000_000)["checked"]


def test_what_was_paid_for_a_prefunded_warrant_is_not_its_price():
    assert share_rights.told(series("PreFundedWarrant", 12_681_337, 1.049), END, 187_000_000)["lines"][0][3] is None


def test_notes_from_a_price_or_from_shares_for_each_dollar():
    of = {"DebtInstrument": "ConvertibleSeniorNotesDue2030", "LongtermDebtType": "ConvertibleDebt"}
    rows = [fact("DebtInstrumentCarryingAmount", 161_000_000, END, **of), fact("DebtInstrumentConvertibleConversionRatio1", .1443001, "2025-12-16", **of)]
    (line,) = share_rights.told(rows, END, 300_000_000)["lines"]
    assert line[:2] == ["notes", "Convertible Senior Notes Due 2030"] and line[3] == 6.93 and line[6] == 161_000_000 and abs(line[2] / 23_232_323 - 1) < .001


def test_paid_back_notes_and_mistakes_are_left_out():
    convert = lambda member, owed, price: [fact("DebtInstrumentCarryingAmount", owed, END, DebtInstrument=member), fact("DebtInstrumentConvertibleConversionPrice1", price, END, DebtInstrument=member)]
    assert not share_rights.notes(convert("ConvertibleNote", 0, 2), END, 1_000_000)
    assert not share_rights.notes(convert("ConvertibleNote", 9_000_000, .01), END, 7_500_000)  # the price is the value printed on a share
    assert not share_rights.notes(convert("SeniorNote", 600_000_000, 1.017), END, 90_000_000)  # a plain bond


def test_kinds():
    assert [share_rights.kind(name) for name in ("WarrantMember", "ConvertibleNotesMember", "SeriesAPreferredStockMember", "EmployeeStockOptionMember", "RestrictedStockUnitsRSUMember")] == ["warrants", "notes", "preferred", "options", "awards"]


def test_the_same_number_under_two_names_counts_once():
    assert share_rights.told([total(47_980_596), total(47_980_596, "EmployeeStockOption")], END, 20_000_000)["totals"] == {"warrants": 47_980_596}


def test_a_sum_of_two_series_is_no_third_one():
    rows = series("SeriesA", 8_400_000, 3) + series("SeriesB", 8_000_000, 3.5) + series("WarrantsActivity", 16_400_000, 3)
    assert len(share_rights.told(rows, END, 50_000_000)["lines"]) == 2


def inovio():  # the table of its report for September 30, 2026
    head = [[0, 3, "Issued in Connection With:"], [6, 3, "Exercise Price"], [12, 3, "ExpirationDate"], [18, 3, "Number ofWarrants"], [24, 3, "Common Stock Warrant Liability"], [30, 3, "Number ofWarrants"]]
    line = lambda name, price, until, now, then: [[0, 3, name], [6, 1, "$"], [7, 1, price], [12, 3, until], [18, 2, now], [24, 1, "$"], [25, 1, "4,760,867"], [30, 2, then]]
    return [[[18, 9, "As of September 30, 2026"], [30, 9, "As of December 31, 2025"]], head, line("December 2024 Offering", "3.76", "December 16, 2029", "10,000,000", "10,000,000"), line("July 2025 Offering - Series A", "1.75", "(1)", "\u2014", "13,564,288"),
            line("April 2026 Offering - Series A (2)", "1.40", "April 6, 2027", "12,500,000", "\u2014"), [[0, 3, "Total"], [18, 2, "22,500,000"], [24, 1, "$"], [25, 1, "9,521,734"], [30, 2, "23,564,288"]]]


def test_a_table_of_the_notes_that_adds_up():
    told = share_rights.told([total(22_500_000)], END, 187_000_000, [inovio()])
    assert told["lines"] == [["warrants", "April 2026 Offering - Series A", 12_500_000, 1.4, "2027-04-06", END, None], ["warrants", "December 2024 Offering", 10_000_000, 3.76, "2029-12-16", END, None]] and told["checked"]


def test_all_warrants_with_their_average_price():
    rows = [[[2, 2, "Number of Warrants"], [6, 2, "Weighted Average Remaining Life (Years)"], [10, 2, "Weighted Average Exercise Price"]], [[0, 1, "Outstanding at December 31, 2025"], [3, 1, "41,622,504"], [7, 1, "2.86"], [10, 1, "$"], [11, 1, "1.52"]],
            [[0, 1, "Exercised"], [3, 1, "(2,662,500"], [4, 1, ")"], [11, 1, "0.57"]], [[0, 1, "Exercisable at September 30, 2026"], [3, 1, "38,960,004"], [7, 1, "2.37"], [10, 1, "$"], [11, 1, "0.60"]]]
    assert share_rights.told([total(38_960_004)], END, 60_000_000, [rows])["lines"] == [["warrants", share_rights.AVERAGE, 38_960_004, .6, None, END, None]]


def test_tables_are_read_from_the_page():
    reader = share_rights.Tables()
    reader.feed('<div><table><tr><td colspan="3">Warrants</td><td><span>Price</span></td></tr><tr><td></td></tr><tr><td colspan="3">A &amp; B</td><td>1.40</td></tr></table></div>')
    assert reader.done == [[[[0, 3, "Warrants"], [3, 1, "Price"]], [[0, 3, "A & B"], [3, 1, "1.40"]]]]


def test_what_the_report_says_is_gone():
    """T1 Energy, September 30, 2026: no warrants outstanding, and its table still names those of the last year's end. Virgin Galactic: paid-up warrants, all used in the quarter that ends the report."""
    none = (share_rights.NUMBER[0], "0", None, END, {})
    period = ("ProceedsFromWarrantExercises", "70000", "2026-01-01", END, {})
    assert share_rights.told([*series("PublicWarrants", 14_700_000, 11.5, when="2025-12-31"), none, period], END, 300_000_000)["lines"] == []
    used = ("StockIssuedDuringPeriodShareStockWarrantsExercised", "10300000", "2026-01-01", END, {"ClassOfWarrantOrRightAxis": "PreFundedWarrantsMember", "DebtInstrumentAxis": "A2027NotesMember"})
    assert share_rights.told([*series("PreFunded", 10_300_000, .0001, when="2026-06-30"), used], END, 150_000_000)["lines"] == []


def test_a_price_in_the_name():
    assert share_rights.told([fact(share_rights.NUMBER[0], 185_430_464, END, ClassOfWarrantOrRight="Warrants7.75")], END, 1_400_000_000)["lines"][0][3] == 7.75


def test_a_note_mostly_turned_into_shares_counts_with_its_rest():  # Rocket Lab names the sum from before next to what is left
    of = {"DebtInstrument": "ConvertibleSeniorNotesDue2029"}
    rows = [fact("DebtInstrumentFaceAmount", 154_000_000, END, **of), fact("DebtInstrumentCarryingAmount", 1_310_000, END, **of), fact("DebtInstrumentConvertibleConversionPrice1", 5.13, END, **of)]
    assert [round(one[4]) for one in share_rights.notes(rows, END)] == [round(1_310_000 / 5.13)]


def test_the_term_of_an_old_warrant_is_not_counted_from_the_end_of_the_report():
    """Eve tagged "five years" on September 30, 2026 for warrants of May 2022. What is left of a term, such as 3.6 years, still counts."""
    of = {"ClassOfWarrantOrRight": "Public"}
    line = lambda years: share_rights.told(series("Public", 12_478_852, 11.5) + [fact(share_rights.TERM[0], years, END, **of)], END, 300_000_000)["lines"][0]
    assert line("P5Y")[4] is None and line("P3Y7M")[4][:7] == "2030-05"
    issued = series("Lender", 1_000_000, 2, when="2026-07-15") + [fact(share_rights.TERM[0], "P5Y", "2026-07-15", ClassOfWarrantOrRight="Lender")]
    assert share_rights.told(issued, END, 300_000_000)["lines"][0][4][:7] == "2031-07"


def test_a_warrant_that_would_run_for_decades_has_no_last_day():
    rows = series("A", 11_326_364, 2.05, when="2026-07-03") + [fact(share_rights.TERM[0], "P24Y", "2026-07-03", ClassOfWarrantOrRight="A")]
    assert share_rights.told(rows, END, 100_000_000)["lines"][0][4] is None
