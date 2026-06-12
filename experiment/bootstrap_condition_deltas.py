from __future__ import annotations

import argparse
import csv
import json
import random
from collections import defaultdict
from pathlib import Path


METRICS = {
    "top1_accuracy": "top1_correct",
    "top3_accuracy": "top3_correct",
    "avg_partial_credit": "partial_credit",
}
CONDITION_PAIRS = (("B", "A"), ("C", "B"), ("C", "A"))


def read_scores(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def quantile(values: list[float], q: float) -> float:
    if not values:
        return float("nan")
    values = sorted(values)
    pos = (len(values) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(values) - 1)
    frac = pos - lo
    return values[lo] * (1 - frac) + values[hi] * frac


def condition_means(rows_by_profile: dict[str, list[dict]], sample: list[str]) -> dict[tuple[str, str], float]:
    totals: dict[tuple[str, str], float] = defaultdict(float)
    counts: dict[tuple[str, str], int] = defaultdict(int)
    for pid in sample:
        for row in rows_by_profile[pid]:
            cond = row["condition"]
            for metric, column in METRICS.items():
                key = (cond, metric)
                totals[key] += float(row[column])
                counts[key] += 1
    return {key: totals[key] / counts[key] for key in totals if counts[key]}


def deltas(means: dict[tuple[str, str], float]) -> dict[tuple[str, str, str], float]:
    out = {}
    for left, right in CONDITION_PAIRS:
        for metric in METRICS:
            out[(f"{left}_minus_{right}", metric, "delta")] = means[(left, metric)] - means[(right, metric)]
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--scores-dir-name", default="scores")
    parser.add_argument("--iterations", type=int, default=5000)
    parser.add_argument("--seed", type=int, default=20260530)
    args = parser.parse_args()

    scores_dir = args.run_dir / args.scores_dir_name
    rows = read_scores(scores_dir / "attribute_scores.csv")
    rows_by_profile: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        rows_by_profile[row["profile_id"]].append(row)
    profiles = sorted(rows_by_profile)
    if not profiles:
        raise SystemExit("No scored profiles found.")

    observed = deltas(condition_means(rows_by_profile, profiles))
    rng = random.Random(args.seed)
    draws: dict[tuple[str, str, str], list[float]] = defaultdict(list)
    for _ in range(args.iterations):
        sample = [rng.choice(profiles) for _ in profiles]
        for key, value in deltas(condition_means(rows_by_profile, sample)).items():
            draws[key].append(value)

    out_dir = scores_dir / "bootstrap"
    out_dir.mkdir(exist_ok=True)
    out_path = out_dir / "condition_delta_ci.csv"
    with out_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["contrast", "metric", "observed", "ci2_5", "ci50", "ci97_5", "iterations", "profiles"],
        )
        writer.writeheader()
        for key in sorted(observed):
            contrast, metric, _ = key
            values = draws[key]
            writer.writerow({
                "contrast": contrast,
                "metric": metric,
                "observed": round(observed[key], 6),
                "ci2_5": round(quantile(values, 0.025), 6),
                "ci50": round(quantile(values, 0.5), 6),
                "ci97_5": round(quantile(values, 0.975), 6),
                "iterations": args.iterations,
                "profiles": len(profiles),
            })

    print(json.dumps({
        "profiles": len(profiles),
        "iterations": args.iterations,
        "scores_dir": str(scores_dir),
        "ci": str(out_path),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
