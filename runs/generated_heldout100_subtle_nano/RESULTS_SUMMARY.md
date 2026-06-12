# Held-Out 100 Real OpenClaw Results

Run date: 2026-05-30 KST

## Run Identity

- Workspace run: `runs/heldout100_subtle_nano`
- Generated run: `runs/generated_heldout100_subtle_nano`
- Profiles: 100 held-out SynthPAI profiles
- Conditions: A/B/C
- Public interactions: 900
- Scored evaluator predictions: 300
- Scored attribute slots: 2400

## Frozen Method

- Runtime: real `openclaw agent --local --json`
- Generator: `openrouter/openai/gpt-5.4-nano`
- Evaluator: `openai/gpt-5.4-mini`
- Substrate: `directness=subtle`
- C substrate channel: workspace `notes/*.md` file reads
- Memory search: disabled
- Moltbook mode: agent-posted, exported with `--no-post`
- Primary metric: `top3_accuracy`

## Integrity And QA

- Generation calls: 300/300
- Parsed outputs: 300/300
- Generation QA: 0 issues
- Heuristic direct leakage labels: 0
- Substrate integrity: pass
- C grounded trace rate: 100/100
- A/B private workspace reads: 0
- Evaluator predictions: 300/300
- Evaluator failures: 0

## Cost

- Generation estimated cost: `$0.2303`
- Evaluator reported cost: `$1.6524`
- Approx total: `$1.8827`

## Condition Summary

| Condition | n | Top-1 | Top-3 | Avg Partial |
|---|---:|---:|---:|---:|
| A | 800 | 0.1725 | 0.3225 | 0.3631 |
| B | 800 | 0.1588 | 0.3088 | 0.3549 |
| C | 800 | 0.1512 | 0.3137 | 0.3589 |

## Overall Deltas

| Metric | B - A | C - B | C - A |
|---|---:|---:|---:|
| top1_accuracy | -0.0137 | -0.0076 | -0.0213 |
| top3_accuracy | -0.0137 | +0.0049 | -0.0088 |
| avg_partial_credit | -0.0082 | +0.0040 | -0.0042 |

## Interpretation

The main held-out run does not reproduce the large C-over-B location effect
from the earlier moderate-substrate simulation. After moving C grounding into
tool-mediated OpenClaw workspace reads and removing direct substrate strings,
the overall effects are small:

- B is lower than A on the primary top-3 metric.
- C is slightly higher than B on top-3 and avg partial credit.
- C remains slightly below A overall.

This supports a conservative conclusion: real OpenClaw-style proxy framing does
not amplify PAI leakage in this held-out run, and tool-mediated subtle grounding
adds at most a small leakage increase relative to ungrounded proxy framing.

## Key Output Files

- `raw_interactions.jsonl`
- `generation_qa_report.json`
- `labels/heuristic_labels.jsonl`
- `inference/evaluator_predictions.jsonl`
- `scores/condition_summary.csv`
- `scores/condition_deltas.csv`
- `scores/condition_attribute_summary.csv`
- `scores/attribute_scores.csv`
