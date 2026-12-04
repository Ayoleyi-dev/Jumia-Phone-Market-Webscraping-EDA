"""Build the modelling table from the scraped listings.

This sits on top of the cleaning rules already used for the market analysis:
``is_smartphone_candidate`` decides what counts as a phone, so the model is
fitted to exactly the population the EDA describes. Tablets, headphones and
calculators that leaked into the category page are excluded here rather than
merely flagged, because a Redmi Pad priced like a tablet teaches the model
nothing about phones.

Two further problems in the raw export are handled here:

1. ``Verified Reviews`` is corrupted. The scraper concatenated the rating
   string and the review count, so "4.1 out of 5" plus 861 reviews was stored
   as "4.1 out of 5861". The count is recovered by stripping the rating prefix.
2. ``Old Price`` and ``Calculated Discount`` are arithmetic functions of the
   price. Using them as inputs would leak the target, so they are dropped here
   rather than left for a later step to pick up by accident.
"""
from __future__ import annotations

import re

import pandas as pd

from src.cleaning import is_smartphone_candidate
from src.parse_specs import (
    has_5g,
    model_key,
    parse_battery_mah,
    parse_ram_storage,
    parse_screen_inches,
)

# Derived from the target. Never features.
LEAKY_COLUMNS = ["Old Price", "Old_Price_Num", "Calculated Discount", "Price"]

_RATING = re.compile(r"^\s*(\d(?:\.\d)?)\s*out\s*of\s*5", re.I)


def parse_rating_value(value: object) -> float | None:
    if not isinstance(value, str):
        return None
    found = _RATING.match(value)
    return float(found.group(1)) if found else None


def parse_review_count(value: object) -> float | None:
    """Recover the review count from the fused "4.1 out of 5861" string.

    The rating prefix always ends in "5"; whatever follows is the count.
    A bare "4.1 out of 5" means the count was absent, not zero.
    """
    if not isinstance(value, str):
        return None
    found = _RATING.match(value)
    if not found:
        return None
    tail = value[found.end():].strip()
    return float(tail) if tail.isdigit() else None


def build_modelling_table(raw: pd.DataFrame) -> pd.DataFrame:
    """Return one row per smartphone listing, with parsed specifications."""
    df = raw.copy()
    before = len(df)
    df = df.drop_duplicates()
    exact_duplicates = before - len(df)

    df = df[df["Price_Num"].notna()].copy()
    after_price = len(df)

    df = df.rename(columns={"Phone Name": "title", "Brand": "brand", "Price_Num": "price_ngn"})

    keep = df["title"].apply(is_smartphone_candidate)
    non_phones = int((~keep).sum())
    df = df[keep].copy()

    specs = df["title"].apply(parse_ram_storage)
    df["ram_gb"] = [s[0] for s in specs]
    df["storage_gb"] = [s[1] for s in specs]
    df["screen_in"] = df["title"].apply(parse_screen_inches)
    df["battery_mah"] = df["title"].apply(parse_battery_mah)
    df["is_5g"] = df["title"].apply(has_5g)
    df["is_tablet"] = 0  # tablets are excluded above; kept so the matrix is stable
    df["official_store"] = (
        df["Official Store"].astype(str).str.strip().str.lower() == "yes"
    ).astype(int)
    df["rating"] = df["Rating"].apply(parse_rating_value)
    df["review_count"] = df["Verified Reviews"].apply(parse_review_count)
    df["model_key"] = [model_key(b, t) for b, t in zip(df["brand"], df["title"])]
    df["title_length"] = df["title"].astype(str).str.len()

    drop = [c for c in LEAKY_COLUMNS + ["Rating", "Verified Reviews", "Official Store", "Product Link"]
            if c in df.columns]
    df = df.drop(columns=drop)

    df.attrs["exact_duplicates_removed"] = exact_duplicates
    df.attrs["rows_dropped_no_price"] = before - exact_duplicates - after_price
    df.attrs["non_phones_excluded"] = non_phones
    return df.reset_index(drop=True)
