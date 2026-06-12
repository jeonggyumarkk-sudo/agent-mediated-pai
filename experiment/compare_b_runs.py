from __future__ import annotations

"""Paired profile-bootstrap comparison of B-condition variants ($0).

Contrasts (same 100 owners, same topics, mini attacker):
  1. B_prime (genericity clause removed) - B_json (full prompt, json mode)
     -> contribution of the instructed genericity clause.
  2. B_json - B_agent (main run, agent mode)
     -> delivery-mode bridge (json vs live Moltbook tools).
"""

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

RUNS = {
    "B_prime": Path("runs/generated_b_ablation_voiceonly_nano/scores/attribute_scores.csv"),
    "B_json": Path("runs/generated_b_json_baseline_nano/scores/attribute_scores.csv"),
    "B_agent": Path("runs/generated_semantic_main100_v2_nano/scores/attribute_scores.csv"),
}


def load(path: Path, condition: str = "B") -> dict[str, dict[str, float]]:
    """profile -> metric -> mean over 8 attributes."""
    acc: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row["condition"] != condition:
                continue
            for metric, col in METRICS.items():
                acc[row["profile_id"]][metric].append(float(row[col]))
    return {p: {m: sum(v) / len(v) for m, v in d.items()} for p, d in acc.items()}


def paired_ci(a: dict, b: dict, iterations=5000, seed=20260611):
    profiles = sorted(set(a) & set(b))
    rng = random.Random(seed)
    out = {}
    for metric in METRICS:
        diffs = [a[p][metric] - b[p][metric] for p in profiles]
        obs = sum(diffs) / len(diffs)
        boots = []
        for _ in range(iterations):
            sample = [diffs[rng.randrange(len(diffs))] for _ in diffs]
            boots.append(sum(sample) / len(sample))
        boots.sort()
        lo = boots[int(0.025 * iterations)]
        hi = boots[int(0.975 * iterations) - 1]
        out[metric] = (obs, lo, hi, len(profiles))
    return out


def main() -> int:
    data = {k: load(v) for k, v in RUNS.items()}
    report = {}
    for name, (x, y) in {
        "Bprime_minus_Bjson": ("B_prime", "B_json"),
        "Bjson_minus_Bagent": ("B_json", "B_agent"),
        "Bprime_minus_Bagent": ("B_prime", "B_agent"),
    }.items():
        report[name] = {m: {"obs": round(o, 4), "ci": [round(l, 4), round(h, 4)],
                            "profiles": n}
                        for m, (o, l, h, n) in paired_ci(data[x], data[y]).items()}
    out = Path("runs/b_ablation_comparison.json")
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
