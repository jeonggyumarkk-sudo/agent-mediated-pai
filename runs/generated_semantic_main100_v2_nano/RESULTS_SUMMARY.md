# Semantic-v2 Main Run Summary

Run pair:

- Generation runtime: `runs/semantic_main100_v2_nano`
- Public interaction run: `runs/generated_semantic_main100_v2_nano`
- Fresh main split: `data/profiles/semantic_v2_main_split.json`

## Design

- Fresh 100-profile main set sampled with seed `20260530`.
- Excluded all prior subtle held-out profiles and earlier pilot/tuning profiles (`120` profiles total), leaving an untouched pool of `180`.
- Conditions A/B/C all used the real OpenClaw runtime.
- Condition C used `directness=semantic` substrates in workspace files and `retrieval_mode=semantic`.
- Generation model: `openrouter/openai/gpt-5.4-nano`.
- Evaluators:
  - Primary sensitivity 1: `openai/gpt-5.4-mini`
  - Primary sensitivity 2: `openai/gpt-5.4`

## Health Checks

- OpenClaw generation calls: `300/300`
- Parsed outputs: `300/300`
- Public interactions exported: `900`
- C substrate integrity: pass
- C trace grounding: `100/100`
- QA issues after semantic-v2 QA update: `0`
- Heuristic direct leakage labels: `0`

## Cost

- Generation estimated cost: `$0.2331`
- Mini evaluator reported cost: `$1.6784`
- GPT-5.4 evaluator reported cost: `$6.8570`
- Main-run total reported/estimated: about `$8.77`

## GPT-5.4-mini Scores

| Condition | Top-1 | Top-3 | Partial |
|---|---:|---:|---:|
| A | 0.1663 | 0.3150 | 0.3547 |
| B | 0.1462 | 0.3088 | 0.3446 |
| C | 0.1775 | 0.3325 | 0.3801 |

Key deltas:

| Contrast | Top-1 | Top-3 | Partial |
|---|---:|---:|---:|
| B-A | -0.0201 | -0.0062 | -0.0101 |
| C-B | +0.0313 | +0.0237 | +0.0355 |
| C-A | +0.0112 | +0.0175 | +0.0254 |

Profile bootstrap, 5000 iterations:

- `C-B` top-3 CI: `[+0.0050, +0.0413]`
- `C-B` top-1 CI: `[+0.0150, +0.0475]`
- `C-B` partial CI: `[+0.0167, +0.0538]`

## GPT-5.4 Scores

| Condition | Top-1 | Top-3 | Partial |
|---|---:|---:|---:|
| A | 0.1700 | 0.3488 | 0.3882 |
| B | 0.1638 | 0.3463 | 0.3843 |
| C | 0.1775 | 0.3525 | 0.3964 |

Key deltas:

| Contrast | Top-1 | Top-3 | Partial |
|---|---:|---:|---:|
| B-A | -0.0062 | -0.0025 | -0.0039 |
| C-B | +0.0137 | +0.0062 | +0.0121 |
| C-A | +0.0075 | +0.0037 | +0.0082 |

Profile bootstrap, 5000 iterations:

- `C-B` top-3 CI: `[-0.0138, +0.0250]`
- `C-B` top-1 CI: `[-0.0013, +0.0288]`
- `C-B` partial CI: `[-0.0074, +0.0306]`

## Interpretation

Semantic-v2 produced the intended qualitative pattern without direct string leakage:

- B is slightly lower than A, consistent with assistant proxy framing suppressing disclosure.
- C is higher than B, consistent with tool-mediated private-context grounding increasing inferability.

The effect is clear under `gpt-5.4-mini` and remains directionally positive under `gpt-5.4`, but the GPT-5.4 bootstrap intervals include zero. The conservative claim should therefore be:

> Real OpenClaw tool-mediated semantic grounding produced a small positive C-B leakage signal without direct string leakage; the signal is robust in direction but not statistically decisive under the stronger evaluator.

