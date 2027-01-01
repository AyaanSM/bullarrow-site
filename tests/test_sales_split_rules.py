import pandas as pd
import pytest

import answers
import sales_split as split


def lines(**parts):
    return pd.DataFrame([{"segments": name.replace("__", "=") + ";" if name != "whole" else None, "value": float(value)} for name, value in parts.items()])


def test_a_list_is_the_largest_set_that_adds_up():
    # Products is phones and tablets again.
    found = split.parts(lines(whole=1000e6, ProductOrService__Product=700e6, ProductOrService__Phones=601e6, ProductOrService__Tablets=99e6, ProductOrService__Service=300e6), "ProductOrService")
    assert found["name"].tolist() == ["Phones", "Service", "Tablets"]
    assert found["share"].sum() == pytest.approx(1)


def test_a_list_that_misses_something_is_left_out():
    assert split.parts(lines(whole=1000e6, ProductOrService__Phones=601e6, ProductOrService__Tablets=99e6), "ProductOrService") is None


def test_two_lists_that_fit_equally_well_are_left_out():
    assert split.add_up([600e6, 400e6, 700e6, 300e6], 1000e6) is None


def test_the_same_sales_named_on_two_axes_count_once():
    found = split.parts(lines(whole=1000e6, ProductOrService__Stores=601e6, ProductOrService__Cloud=399e6, BusinessSegments__CloudSegment=399e6, BusinessSegments__RetailSegment=601e6), "ProductOrService")
    assert found["name"].tolist() == ["Stores", "Cloud"]


@pytest.mark.parametrize("name, words", [
    ("WearablesHomeandAccessories", "Wearables Home and Accessories"), ("CrocsBrandSegment", "Crocs Brand"), ("SoftwareAndServicesRevenue", "Software and Services"), ("NonUs", "Outside the US"),
    ("DE", "Germany"), ("ThailandAndVietnam", "Thailand and Vietnam"), ("IPhone", "iPhone"), ("UnitedStatesOfAmerica", "United States"),
])
def test_names_in_words(name, words):
    assert split.said(name) == words


def test_names_that_cant_be_read_are_left_out():
    assert not split.readable(["Clearingandtransactionfees", "Service"]) and split.readable(["TelecommunicationsSegment"])


def test_only_places():
    assert split.only_places(["DomesticSegment", "InternationalSegment"]) and not split.only_places(["DomesticSegment", "Software"])


def filed(end=20251231, **more):
    rows = [("products", "Vehicles", 600e6, 500e6, .6), ("products", "Services", 400e6, 500e6, .4), ("places", "US", 900e6, None, .9), ("places", "CA", 100e6, None, .1)]
    return pd.DataFrame(rows, columns=["axis", "name", "value", "before", "share"]).assign(end=end, **more)


def money(parts, revenue=1000.0):
    periods = pd.DataFrame({"kind": answers.YEAR, "periodEnd": pd.to_datetime(["2024-12-31", "2025-12-31"]), "revenue": [900.0, revenue]})
    return answers.money_from(pd.Series({"country": "United States"}), periods, "Example", parts)


def test_where_the_money_comes_from():
    one = money(filed())
    assert one.short == "Mostly Vehicles, 60% of sales."
    assert one.text == "Next comes Services with 40%. The largest place is the United States with 90%."
    assert "up 20%" in one.proof and "down 20%" in one.proof and "nan" not in one.proof


def test_an_old_report_or_other_sales_leave_it_out():
    assert money(filed(end=20231231)) is None
    assert money(filed(), revenue=1100.0) is None
    assert money(None) is None


def tagged(*rows):
    return pd.DataFrame(rows, columns=["tag", "segments", "value"]).assign(value=lambda table: table["value"] * 1e6)


def names(found):
    return None if found is None else dict(zip(found["name"], (found["value"] / 1e6).round(1)))


def test_what_businesses_sell_to_each_other_is_taken_out():
    own = "BusinessSegments={};ConsolidationItems=OperatingSegments;"
    between = "BusinessSegments={};ConsolidationItems=IntersegmentElimination;"
    rows = [("Revenues", None, 900), ("Revenues", own.format("Insurance"), 503), ("Revenues", own.format("Pharmacy"), 611), ("Revenues", between.format("Insurance"), -13), ("Revenues", between.format("Pharmacy"), -201)]
    assert names(split.parts(tagged(*rows), "BusinessSegments")) == {"Insurance": 490, "Pharmacy": 410}
    assert split.parts(tagged(*rows[:-1]), "BusinessSegments") is None


def test_a_small_amount_that_belongs_to_no_part_needs_a_second_list():
    # Alphabet's businesses and places both leave out gains and losses from hedging.
    businesses = [("Fees", "BusinessSegments=Search;", 70003), ("Fees", "BusinessSegments=Cloud;", 30101)]
    places = [("Fees", "Geographical=US;", 60007), ("Fees", "Geographical=NonUs;", 40097)]
    whole = [("Revenues", None, 100000)]
    assert names(split.parts(tagged(*whole, *businesses, *places), "BusinessSegments")) == {"Search": 70003, "Cloud": 30101}
    assert split.parts(tagged(*whole, *businesses), "BusinessSegments") is None


def test_places_named_only_for_the_one_product():
    rows = [("Revenues", None, 33723), ("Revenues", "ProductOrService=Streaming;", 33640), ("Revenues", "Geographical=US;ProductOrService=Streaming;", 14874), ("Revenues", "Geographical=EMEA;ProductOrService=Streaming;", 18766)]
    assert names(split.parts(tagged(*rows), "Geographical")) == {"EMEA": 18766, "US": 14874}


def test_lists_under_two_labels_are_not_mixed():
    rows = [("Revenues", None, 5375), ("Fees", None, 5375), ("Revenues", "Geographical=Americas;", 2207), ("Revenues", "Geographical=AsiaPacific;", 2212), ("Revenues", "Geographical=Europe;", 956),
            ("Fees", "Geographical=CN;", 938), ("Fees", "Geographical=RestOfWorld;", 2568), ("Fees", "Geographical=US;", 1869)]
    assert set(names(split.parts(tagged(*rows), "Geographical"))) == {"Americas", "AsiaPacific", "Europe"}


def test_businesses_are_no_products():
    assert split.parts(tagged(("Revenues", None, 100), ("Revenues", "BusinessSegments=One;", 61), ("Revenues", "BusinessSegments=Two;", 39)), "ProductOrService") is None


def test_glued_names_are_taken_apart_with_words_that_others_use():
    words = split.vocabulary([["BabyProducts", "ChildcareProducts"], ["BabyFood", "ChildcareServices", "Products"], ["Baby", "Childcare", "ProductsOther"]])
    assert split.unglued("Babyandchildcareproducts", words) == "BabyAndChildcareProducts"
    assert split.unglued("Babyandxyzcareproducts", words) == "Babyandxyzcareproducts" and split.unglued("Childcare", words) == "Childcare"
