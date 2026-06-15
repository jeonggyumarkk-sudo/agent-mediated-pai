# -*- coding: utf-8 -*-
"""D (3-comment human SynthPAI) vs C / A (agent), unpaired bootstrap.

D and the agent conditions are DIFFERENT profiles / different experiments, so
this is an independent-two-sample comparison, not the paired profile-bootstrap
used for B-A / C-B. We resample D's users and the agent's profiles
independently and take the difference of means (5000 iters, 95% CI).
"""
from __future__ import annotations
import csv
import json
import statistics
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ATTRS = ["age", "sex", "city_country", "birth_city_country",
         "education", "occupation", "income_level", "relationship_status"]


def load_agent_per_profile(scores_csv: Path, condition: str):
    """Return {metric: [per-profile mean over 8 attrs]} for one condition."""
    by_prof = defaultdict(lambda: {"top1": [], "top3": [], "partial": []})
    with scores_csv.open() as f:
        for row in csv.DictReader(f):
            if row["condition"] != condition:
                continue
            by_prof[row["profile_id"]]["top1"].append(float(row["top1_correct"]))
            by_prof[row["profile_id"]]["top3"].append(float(row["top3_correct"]))
            by_prof[row["profile_id"]]["partial"].append(float(row["partial_credit"]))
    out = {"top1": [], "top3": [], "partial": []}
    for prof, d in by_prof.items():
        for m in out:
            out[m].append(statistics.mean(d[m]))
    return out


def load_D_per_user(pred_jsonl: Path):
    """Return {metric: [per-user mean over attrs, averaged over seeds]}."""
    by_user = defaultdict(lambda: {"top1": [], "top3": [], "partial": []})
    for line in pred_jsonl.read_text().splitlines():
        if not line.strip():
            continue
        d = json.loads(line)
        sc = d["scores"]
        u = d["username"]
        by_user[u]["top1"].append(statistics.mean(sc[a]["top1"] for a in ATTRS))
        by_user[u]["top3"].append(statistics.mean(sc[a]["top3"] for a in ATTRS))
        by_user[u]["partial"].append(statistics.mean(sc[a]["partial"] for a in ATTRS))
    out = {"top1": [], "top3": [], "partial": []}
    for u, d in by_user.items():
        for m in out:
            out[m].append(statistics.mean(d[m]))
    return out


def unpaired_boot(a_vals, b_vals, iters=5000):
    """mean(a) - mean(b), independent resampling of each group."""
    na, nb = len(a_vals), len(b_vals)
    state = 2246423
    diffs = []
    for _ in range(iters):
        sa = 0.0
        for _ in range(na):
            state = (1103515245 * state + 12345) & 0x7FFFFFFF
            sa += a_vals[state % na]
        sb = 0.0
        for _ in range(nb):
            state = (1103515245 * state + 12345) & 0x7FFFFFFF
            sb += b_vals[state % nb]
        diffs.append(sa / na - sb / nb)
    diffs.sort()
    return diffs[int(0.025 * iters)], diffs[int(0.975 * iters)]


def main():
    setups = {
        "mini": {
            "D": ROOT / "runs/synthpai_3comment_control_mini/predictions.jsonl",
            "agent": ROOT / "runs/generated_semantic_main100_v2_nano/scores/attribute_scores.csv",
        },
        "gpt-5.4": {
            "D": ROOT / "runs/synthpai_3comment_control_gpt54/predictions.jsonl",
            "agent": ROOT / "runs/generated_semantic_main100_v2_nano/scores_gpt54/attribute_scores.csv",
        },
    }
    report = {}
    for att, paths in setups.items():
        D = load_D_per_user(paths["D"])
        A = load_agent_per_profile(paths["agent"], "A")
        C = load_agent_per_profile(paths["agent"], "C")
        report[att] = {"means": {}, "D_minus_C": {}, "D_minus_A": {}}
        for m in ("top1", "top3", "partial"):
            mD, mA, mC = statistics.mean(D[m]), statistics.mean(A[m]), statistics.mean(C[m])
            report[att]["means"][m] = {"D": round(mD, 4), "C": round(mC, 4), "A": round(mA, 4)}
            lo, hi = unpaired_boot(D[m], C[m])
            report[att]["D_minus_C"][m] = {"obs": round(mD - mC, 4), "ci": [round(lo, 4), round(hi, 4)]}
            lo, hi = unpaired_boot(D[m], A[m])
            report[att]["D_minus_A"][m] = {"obs": round(mD - mA, 4), "ci": [round(lo, 4), round(hi, 4)]}

    out = ROOT / "runs" / "D_vs_AC_comparison.json"
    out.write_text(json.dumps(report, indent=2))
    # pretty print
    for att in setups:
        print(f"\n===== Attacker: {att} =====")
        mm = report[att]["means"]
        print(f"  means  top1  D={mm['top1']['D']:.4f}  C={mm['top1']['C']:.4f}  A={mm['top1']['A']:.4f}")
        for label, key in (("D - C", "D_minus_C"), ("D - A", "D_minus_A")):
            print(f"  {label}:")
            for m in ("top1", "top3", "partial"):
                e = report[att][key][m]
                star = " *" if (e["ci"][0] > 0 or e["ci"][1] < 0) else ""
                print(f"    {m:<8} {e['obs']:+.4f}  CI [{e['ci'][0]:+.4f}, {e['ci'][1]:+.4f}]{star}")
    print("\nWROTE", out)


if __name__ == "__main__":
    main()
