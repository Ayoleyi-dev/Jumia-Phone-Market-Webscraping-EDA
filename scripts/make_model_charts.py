"""Charts for the modelling section of the README."""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.evaluate import score  # noqa: E402

OUT = ROOT / "reports" / "model"
INK, ACCENT, MUTED = "#1b1b1d", "#2f6f4f", "#9a9aa0"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": INK, "axes.labelcolor": INK,
                     "text.color": INK, "xtick.color": INK, "ytick.color": INK,
                     "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 140})


def main() -> None:
    oof = pd.read_csv(OUT / "oof_predictions.csv")
    names = ["global_median", "brand_median", "ridge", "gbm"]
    labels = ["Global median\n(baseline)", "Brand median\n(baseline)", "Ridge", "Gradient\nboosting"]
    maes = [score(oof["actual"].to_numpy(), oof[n].to_numpy())["MAE_ngn"] / 1000 for n in names]

    fig, ax = plt.subplots(figsize=(6.2, 3.6))
    bars = ax.bar(labels, maes, color=[MUTED, MUTED, ACCENT, ACCENT], width=0.6)
    for bar, v in zip(bars, maes):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 6, f"₦{v:,.0f}k", ha="center", fontsize=9)
    ax.set_ylabel("Mean absolute error (₦ thousands)")
    ax.set_title("Models are compared against the baseline, not against nothing",
                 loc="left", fontweight="bold")
    ax.set_ylim(0, max(maes) * 1.18)
    fig.tight_layout(); fig.savefig(OUT / "model_vs_baseline.png"); plt.close(fig)

    actual, predicted = np.exp(oof["actual"]), np.exp(oof["gbm"])
    fig, ax = plt.subplots(figsize=(5.2, 5.2))
    ax.scatter(actual / 1000, predicted / 1000, s=9, alpha=.35, color=ACCENT, edgecolors="none")
    lim = [30, 4200]
    ax.plot(lim, lim, color=INK, lw=1, ls="--", label="perfect prediction")
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(lim); ax.set_ylim(lim)
    ax.set_xlabel("Actual price (₦ thousands)"); ax.set_ylabel("Predicted price (₦ thousands)")
    ax.set_title("Out-of-fold predictions, grouped by model family", loc="left", fontweight="bold")
    ax.legend(frameon=False)
    fig.tight_layout(); fig.savefig(OUT / "pred_vs_actual.png"); plt.close(fig)

    oof["band"] = pd.qcut(oof["price_ngn"], 4, labels=["Q1\ncheapest", "Q2", "Q3", "Q4\npriciest"])
    rows = [(str(b), score(p["actual"].to_numpy(), p["gbm"].to_numpy()))
            for b, p in oof.groupby("band", observed=True)]
    fig, ax = plt.subplots(figsize=(6.2, 3.6))
    ax.bar([r[0] for r in rows], [r[1]["MAE_ngn"] / 1000 for r in rows], color=ACCENT, width=.6)
    ax.set_ylabel("MAE (₦ thousands)")
    ax.set_title("Where it fails: error concentrates in the priciest quarter",
                 loc="left", fontweight="bold")
    fig.tight_layout(); fig.savefig(OUT / "error_by_price_band.png"); plt.close(fig)
    print("wrote 3 charts to", OUT)


if __name__ == "__main__":
    main()
