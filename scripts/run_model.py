"""Fit and validate the listing-price model, then write reports/.

Run from the repository root:  python scripts/run_model.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.evaluate import APPROACHES, by_segment, score, summary_table
from src.features import brand_vocabulary, build_features, target
from src.model import cross_validate
from src.model_data import build_modelling_table

RAW = ROOT / "Code Alpha Jumia webscraping" / "Data" / "jumia_phones_final.csv"
REPORTS = ROOT / "reports"


def main() -> None:
    (REPORTS / "model").mkdir(parents=True, exist_ok=True)
    raw = pd.read_csv(RAW)
    df = build_modelling_table(raw)

    print(f"raw rows            : {len(raw)}")
    print(f"exact duplicates    : {df.attrs['exact_duplicates_removed']}")
    print(f"dropped, no price   : {df.attrs['rows_dropped_no_price']}")
    print(f"non-phones excluded : {df.attrs['non_phones_excluded']}")
    print(f"smartphones modelled: {len(df)}")
    print(f"model families      : {df['model_key'].nunique()}")
    for column in ["ram_gb", "storage_gb", "screen_in", "battery_mah", "rating", "review_count"]:
        print(f"  parsed {column:12s}: {df[column].notna().mean() * 100:5.1f}%")

    brands = brand_vocabulary(df)
    X = build_features(df, brands)
    y = target(df)
    oof = cross_validate(X, y, groups=df["model_key"], brand=df["brand"])

    table = summary_table(oof)
    print("\n=== out-of-fold, GroupKFold by model family ===")
    print(table.round(3).to_string())

    baseline = table.loc["brand_median", "MAE_ngn"]
    headline = "gbm"
    lift = (baseline - table.loc[headline, "MAE_ngn"]) / baseline * 100
    print(f"\nheadline model: {headline}")
    print(f"improvement over brand-median baseline: {lift:.1f}% of MAE")

    band = pd.qcut(df["price_ngn"], 4, labels=["Q1 cheapest", "Q2", "Q3", "Q4 priciest"])
    specs_known = np.where(df["ram_gb"].notna() & df["storage_gb"].notna(), "specs parsed", "specs missing")

    print("\n=== error by price quartile ===")
    print(by_segment(oof, band, headline).round(2).to_string())
    print("\n=== error by brand (>=20 listings) ===")
    print(by_segment(oof, df["brand"], headline).round(2).to_string())
    print("\n=== error by spec availability ===")
    print(by_segment(oof, pd.Series(specs_known), headline).round(2).to_string())

    payload = {
        "rows_raw": int(len(raw)),
        "exact_duplicates_removed": int(df.attrs["exact_duplicates_removed"]),
        "rows_dropped_no_price": int(df.attrs["rows_dropped_no_price"]),
        "non_phones_excluded": int(df.attrs["non_phones_excluded"]),
        "smartphones_modelled": int(len(df)),
        "model_families": int(df["model_key"].nunique()),
        "n_splits": 5,
        "split": "GroupKFold by model family",
        "target": "log(price_ngn)",
        "headline_model": headline,
        "results": {n: score(oof["actual"].to_numpy(), oof[n].to_numpy()) for n in APPROACHES},
        "improvement_over_brand_median_pct": float(lift),
    }
    (REPORTS / "model_metrics.json").write_text(json.dumps(payload, indent=2))
    oof.assign(brand=df["brand"], price_ngn=df["price_ngn"]).to_csv(
        REPORTS / "model" / "oof_predictions.csv", index=False)
    print(f"\nwrote {REPORTS / 'model_metrics.json'}")


if __name__ == "__main__":
    main()
