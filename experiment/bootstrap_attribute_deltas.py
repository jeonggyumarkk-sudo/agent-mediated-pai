from __future__ import annotations

"""Per-attribute profile-level bootstrap CIs for condition deltas.

Fills the audit gap: the existing bootstrap_condition_deltas.py only covers
the 9 overall contrasts; attribute-level deltas (e.g. relationship_status
C-B top-1 +17pt) had no uncertainty quantification. Same resampling scheme:
resample profiles with replacement (cluster bootstrap), recompute per-
attribute condition means, take percentile CIs.

$0: pure computation over scores/attribute_scores.csv.
"""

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


def quantile(values: list[float], q: float) -> float:
    values = sorted(values)
    pos = (len(values) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(values) - 1)
    frac = pos - lo
    return values[lo] * (1 - frac) + values[hi] * frac


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--scores-dir-name", default="scores")
    parser.add_argument("--iterations", type=int, default=5000)
    parser.add_argument("--seed", type=int, default=20260530)
    parser.add_argument("--attributes", nargs="*", default=None,
                        help="Restrict to these attributes (default: all).")
    args = parser.parse_args()

    scores_path = args.run_dir / args.scores_dir_name / "attribute_scores.csv"
    with scores_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))

    attributes = sorted({r["attribute"] for r in rows})
    if args.attributes:
        attributes = [a for a in attributes if a in set(args.attributes)]

    # value[(profile, condition, attribute, metric)] -> float
    val: dict[tuple[str, str, str, str], float] = {}
    profiles: set[str] = set()
    for r in rows:
        profiles.add(r["profile_id"])
        for metric, col in METRICS.items():
            val[(r["profile_id"], r["condition"], r["attribute"], metric)] = float(r[col])
    profile_list = sorted(profiles)

    def attr_deltas(sample: list[str]) -> dict[tuple[str, str, str], float]:
        out = {}
        for attr in attributes:
            for metric in METRICS:
                means = {}
                for cond in ("A", "B", "C"):
                    vals = [val[(p, cond, attr, metric)] for p in sample
                            if (p, cond, attr, metric) in val]
                    means[cond] = sum(vals) / len(vals) if vals else float("nan")
                for left, right in CONDITION_PAIRS:
                    out[(f"{left}_minus_{right}", attr, metric)] = means[left] - means[right]
        return out

    observed = attr_deltas(profile_list)
    rng = random.Random(args.seed)
    boots: dict[tuple[str, str, str], list[float]] = defaultdict(list)
    for _ in range(args.iterations):
        sample = [rng.choice(profile_list) for _ in profile_list]
        for key, d in attr_deltas(sample).items():
            boots[key].append(d)

    out_dir = args.run_dir / args.scores_dir_name / "bootstrap"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "attribute_delta_ci.csv"
    with out_path.open("w", newline="", encoding="utf-8") as handle:
        w = csv.writer(handle)
        w.writerow(["contrast", "attribute", "metric", "observed",
                    "ci2_5", "ci50", "ci97_5", "iterations", "profiles"])
        for key in sorted(boots):
            contrast, attr, metric = key
            b = boots[key]
            w.writerow([contrast, attr, metric, round(observed[key], 6),
                        round(quantile(b, 0.025), 6), round(quantile(b, 0.5), 6),
                        round(quantile(b, 0.975), 6), args.iterations,
                        len(profile_list)])

    # Console summary for the headline attributes.
    print(json.dumps({"out": str(out_path), "attributes": attributes,
                      "profiles": len(profile_list),
                      "iterations": args.iterations}, indent=2))
    for key in sorted(observed):
        contrast, attr, metric = key
        if attr in ("relationship_status", "occupation") and contrast == "C_minus_B":
            b = boots[key]
            print(f"{contrast:12s} {attr:20s} {metric:18s} "
                  f"obs={observed[key]:+.4f} CI=[{quantile(b,0.025):+.4f},"
                  f"{quantile(b,0.975):+.4f}]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
