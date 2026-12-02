"""Compare two alternative aggregations of the existing ATAP rank components."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata

SEED = 20261203
N_RESAMPLES = 10000
BATCH_SIZE = 250


def row_spearman(x, y):
    x = rankdata(x, axis=-1)
    y = rankdata(y, axis=-1)
    x -= x.mean(axis=-1, keepdims=True)
    y -= y.mean(axis=-1, keepdims=True)
    denom = np.linalg.norm(x, axis=-1) * np.linalg.norm(y, axis=-1)
    return (x * y).sum(axis=-1) / denom


def analyze_table(path):
    data = pd.read_csv(path).dropna()
    g = data["guardian_dependence"].to_numpy()
    e = 1 - data["executioner_availability"].to_numpy()
    y = data["r"].to_numpy()
    scores = {
        "arithmetic": (g + e) / 2,
        "minimum": np.minimum(g, e),
    }
    deltas = {name: [] for name in scores}
    rng = np.random.default_rng(SEED)
    for start in range(0, N_RESAMPLES, BATCH_SIZE):
        count = min(BATCH_SIZE, N_RESAMPLES - start)
        indices = rng.integers(0, len(y), size=(count, len(y)))
        baseline = row_spearman(g[indices], y[indices])
        for name, score in scores.items():
            deltas[name].append(row_spearman(score[indices], y[indices]) - baseline)
    observed_baseline = row_spearman(g, y)
    return {
        "n": len(y),
        "guardian_rho": float(observed_baseline),
        "variants": {
            name: {
                "rho": float(row_spearman(score, y)),
                "delta_vs_guardian": float(row_spearman(score, y) - observed_baseline),
                "ci95": np.quantile(np.concatenate(deltas[name]), [0.025, 0.975]).tolist(),
            }
            for name, score in scores.items()
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("output_dir", type=Path)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    results = {
        cohort: analyze_table(args.repo / "outputs" / "tables" / f"TIPPING_points_{cohort}.csv")
        for cohort in ("depmap", "beataml")
    }
    output = {"seed": SEED, "n_resamples": N_RESAMPLES, "cohorts": results}
    rendered = json.dumps(output, indent=2, allow_nan=False) + "\n"
    (args.output_dir / "aggregation_audit.json").write_text(rendered, encoding="utf-8")
    print(rendered, end="")


if __name__ == "__main__":
    main()
