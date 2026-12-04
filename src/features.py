"""Feature matrix for the price model."""
from __future__ import annotations

import numpy as np
import pandas as pd

NUMERIC = ["ram_gb", "storage_gb", "screen_in", "battery_mah", "rating", "review_count", "title_length"]
BINARY = ["is_5g", "is_tablet", "official_store"]
# Brands with enough listings to carry their own coefficient.
MIN_BRAND_ROWS = 10


def brand_vocabulary(df: pd.DataFrame, min_rows: int = MIN_BRAND_ROWS) -> list[str]:
    counts = df["brand"].value_counts()
    return sorted(counts[counts >= min_rows].index.tolist())


def build_features(df: pd.DataFrame, brands: list[str]) -> pd.DataFrame:
    """Return the model matrix. Missing specs become explicit flags.

    Missing values are not imputed away silently: each spec gets a
    ``*_missing`` indicator so the model can learn that an unparseable title
    is itself a signal about the listing.
    """
    out = pd.DataFrame(index=df.index)
    for column in NUMERIC:
        values = pd.to_numeric(df[column], errors="coerce")
        out[f"{column}_missing"] = values.isna().astype(int)
        out[column] = values
    for column in BINARY:
        out[column] = df[column].astype(int)
    # log storage and RAM: price responds to doublings, not to absolute GB
    out["log_storage"] = np.log2(pd.to_numeric(df["storage_gb"], errors="coerce"))
    out["log_ram"] = np.log2(pd.to_numeric(df["ram_gb"], errors="coerce"))
    for brand in brands:
        out[f"brand_{brand}"] = (df["brand"] == brand).astype(int)
    out["brand_other"] = (~df["brand"].isin(brands)).astype(int)
    return out


def target(df: pd.DataFrame) -> pd.Series:
    """Model log price. Naira prices span two orders of magnitude."""
    return np.log(df["price_ngn"].astype(float))
