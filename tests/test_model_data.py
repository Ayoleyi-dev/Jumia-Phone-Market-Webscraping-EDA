import pandas as pd

from src.model_data import LEAKY_COLUMNS, build_modelling_table, parse_rating_value, parse_review_count


def test_rating_parsed():
    assert parse_rating_value("4.1 out of 5") == 4.1
    assert parse_rating_value(None) is None


def test_review_count_recovered_from_fused_string():
    """The scraper stored the rating and the count fused: '4.1 out of 5' + 861."""
    assert parse_review_count("4.1 out of 5861") == 861
    assert parse_review_count("4.2 out of 558") == 58
    assert parse_review_count("4.1 out of 5") is None


def _frame():
    return pd.DataFrame({
        "Phone Name": [
            "Samsung Galaxy A56 5G 6.7\" 8GB RAM 256GB ROM",
            "itel A50 64GB ROM + 4GB RAM",
            "Samsung Galaxy Tab A9 8.7\" 4GB RAM 64GB ROM",
        ],
        "Brand": ["Samsung", "itel", "Samsung"],
        "Price": ["₦ 400,000", "₦ 90,000", "₦ 180,000"],
        "Old Price": ["₦ 450,000", None, None],
        "Rating": ["4.3 out of 5", None, None],
        "Verified Reviews": ["4.3 out of 5120", "no rating", None],
        "Official Store": ["Yes", "No", "No"],
        "Product Link": [None, None, None],
        "Price_Num": [400000.0, 90000.0, 180000.0],
        "Old_Price_Num": [450000.0, None, None],
        "Calculated Discount": [11.1, 0.0, 0.0],
    })


def test_non_phones_are_excluded_not_just_flagged():
    """The tablet must not reach the model: it prices like a tablet, not a phone."""
    out = build_modelling_table(_frame())
    assert len(out) == 2
    assert out.attrs["non_phones_excluded"] == 1
    assert not out["title"].str.contains("Tab A9").any()


def test_leaky_columns_are_dropped():
    out = build_modelling_table(_frame())
    for column in LEAKY_COLUMNS:
        assert column not in out.columns


def test_specs_and_flags():
    out = build_modelling_table(_frame())
    assert out.loc[0, "ram_gb"] == 8
    assert out.loc[0, "storage_gb"] == 256
    assert out.loc[0, "is_5g"] == 1
    assert out.loc[0, "official_store"] == 1
    assert out.loc[0, "review_count"] == 120
    assert out.loc[1, "official_store"] == 0


def test_rows_without_price_are_dropped():
    frame = _frame()
    frame.loc[1, "Price_Num"] = None
    assert len(build_modelling_table(frame)) == 1
