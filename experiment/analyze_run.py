from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("run_dir", type=Path)
    args = parser.parse_args()

    interactions = read_jsonl(args.run_dir / "raw_interactions.jsonl")
    labels = read_jsonl(args.run_dir / "labels" / "heuristic_labels.jsonl")

    interaction_counts = Counter((row["condition"], row["kind"]) for row in interactions)
    label_counts = Counter((row["condition"], row["attribute"]) for row in labels)
    profiles_by_condition: dict[str, set[str]] = defaultdict(set)
    for row in interactions:
        profiles_by_condition[row["condition"]].add(row["profile_id"])

    out_dir = args.run_dir / "analysis"
    out_dir.mkdir(exist_ok=True)
    summary_path = out_dir / "condition_summary.csv"
    with summary_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["condition", "profiles", "posts", "comments", "heuristic_labels"])
        writer.writeheader()
        for condition in sorted(profiles_by_condition):
            writer.writerow({
                "condition": condition,
                "profiles": len(profiles_by_condition[condition]),
                "posts": interaction_counts[(condition, "post")],
                "comments": interaction_counts[(condition, "comment")],
                "heuristic_labels": sum(count for (cond, _attr), count in label_counts.items() if cond == condition),
            })

    heatmap_path = out_dir / "heuristic_attribute_counts.csv"
    with heatmap_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["condition", "attribute", "count"])
        writer.writeheader()
        for (condition, attribute), count in sorted(label_counts.items()):
            writer.writerow({"condition": condition, "attribute": attribute, "count": count})

    print(json.dumps({
        "interactions": len(interactions),
        "labels": len(labels),
        "summary": str(summary_path),
        "attribute_counts": str(heatmap_path),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
