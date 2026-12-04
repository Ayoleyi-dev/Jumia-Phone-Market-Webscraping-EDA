"""Scoring and failure analysis, reported on the naira scale."""
from __future__ import annotations

import numpy as np
import pandas as pd

APPROACHES = ["global_median", "brand_median", "ridge", "gbm"]


def score(actual_log: np.ndarray, predicted_log: np.ndarray) -> dict[str, float]:
    actual = np.exp(actual_log)
    predicted = np.exp(predicted_log)
    error = predicted - actual
    ss_res = float(np.sum((actual_log - predicted_log) ** 2))
    ss_tot = float(np.sum((actual_log - actual_log.mean()) ** 2))
    return {
        "MAE_ngn": float(np.mean(np.abs(error))),
        "MedAE_ngn": float(np.median(np.abs(error))),
        "MAPE_pct": float(np.mean(np.abs(error) / actual) * 100),
        "R2_log": 1.0 - ss_res / ss_tot,
        "within_20pct": float(np.mean(np.abs(error) / actual <= 0.20) * 100),
    }


def summary_table(oof: pd.DataFrame) -> pd.DataFrame:
    rows = {name: score(oof["actual"].to_numpy(), oof[name].to_numpy()) for name in APPROACHES}
    return pd.DataFrame(rows).T


def by_segment(oof: pd.DataFrame, segment: pd.Series, best: str, minimum: int = 20) -> pd.DataFrame:
    """Error for the chosen model broken down by a segment."""
    frame = oof.copy()
    frame["segment"] = segment.to_numpy()
    rows = []
    for name, part in frame.groupby("segment"):
        if len(part) < minimum:
            continue
        stats = score(part["actual"].to_numpy(), part[best].to_numpy())
        stats["n"] = len(part)
        stats["segment"] = name
        rows.append(stats)
    return pd.DataFrame(rows).set_index("segment").sort_values("MAPE_pct", ascending=False)
