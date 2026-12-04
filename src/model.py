"""Baselines, models and grouped cross-validation for the price model.

The validation design is the point of this project. Listings repeat: the same
handset appears under many colours, sellers and bundles. A random split puts
near-identical rows on both sides and flatters every model. Folds are
therefore grouped by model family, so a handset seen in training never
appears in the test fold.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

N_SPLITS = 5
RANDOM_STATE = 0


def make_ridge() -> Pipeline:
    return Pipeline([
        ("impute", SimpleImputer(strategy="median")),
        ("scale", StandardScaler()),
        ("model", Ridge(alpha=1.0, random_state=RANDOM_STATE)),
    ])


def make_gbm() -> HistGradientBoostingRegressor:
    return HistGradientBoostingRegressor(
        max_depth=4,
        learning_rate=0.06,
        max_iter=400,
        min_samples_leaf=20,
        l2_regularization=1.0,
        random_state=RANDOM_STATE,
    )


def _global_median_baseline(y_train: np.ndarray, n_test: int) -> np.ndarray:
    return np.full(n_test, np.median(y_train))


def _brand_median_baseline(brand_train: pd.Series, y_train: np.ndarray, brand_test: pd.Series) -> np.ndarray:
    """Predict each listing's brand median, falling back to the global median.

    This is the honest bar. Anyone can look up a brand's typical price.
    """
    lookup = pd.Series(y_train).groupby(brand_train.reset_index(drop=True)).median()
    fallback = float(np.median(y_train))
    return brand_test.map(lookup).fillna(fallback).to_numpy()


def cross_validate(X: pd.DataFrame, y: pd.Series, groups: pd.Series, brand: pd.Series) -> pd.DataFrame:
    """Return out-of-fold log-price predictions for every approach."""
    splitter = GroupKFold(n_splits=N_SPLITS)
    y_values = y.to_numpy()
    out = pd.DataFrame(index=X.index, columns=
                       ["fold", "actual", "global_median", "brand_median", "ridge", "gbm"], dtype=float)
    out["actual"] = y_values

    for fold, (train_idx, test_idx) in enumerate(splitter.split(X, y_values, groups=groups)):
        X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
        y_train = y_values[train_idx]

        out.iloc[test_idx, out.columns.get_loc("fold")] = fold
        out.iloc[test_idx, out.columns.get_loc("global_median")] = _global_median_baseline(y_train, len(test_idx))
        out.iloc[test_idx, out.columns.get_loc("brand_median")] = _brand_median_baseline(
            brand.iloc[train_idx], y_train, brand.iloc[test_idx])

        ridge = make_ridge().fit(X_train, y_train)
        out.iloc[test_idx, out.columns.get_loc("ridge")] = ridge.predict(X_test)

        gbm = make_gbm().fit(X_train, y_train)
        out.iloc[test_idx, out.columns.get_loc("gbm")] = gbm.predict(X_test)

    return out
