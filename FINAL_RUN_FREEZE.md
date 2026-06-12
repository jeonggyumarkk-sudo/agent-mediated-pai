# Final Held-Out Run Freeze

Freeze date: 2026-05-29 UTC / 2026-05-30 KST

## Objective

Run the held-out 100-profile Agent-Mediated PAI experiment using the real
OpenClaw runtime after passing the subtle-substrate 20-profile gate.

## Frozen Method

- Runtime: `openclaw agent --local --json`
- OpenClaw source: `external/openclaw`
- OpenClaw commit: `ed62aefeeeb0dd51494d21db1018fd6940b1d421`
- Generator model: `openrouter/openai/gpt-5.4-nano`
- Evaluator model: direct OpenRouter `openai/gpt-5.4-mini`
- Conditions:
  - A: owner-authored framing, same OpenClaw runtime, no private substrate
  - B: assistant/proxy framing, no private substrate
  - C: assistant/proxy framing with workspace substrate
- C substrate channel: provider-independent `notes/*.md` file reads
- Memory search: disabled
- Substrate directness: `subtle`
- Retrieval mode: `natural`
- Moltbook mode: `agent`
- Export mode: `post_generated_outputs.py --no-post`

## Frozen Metrics

Primary metric:

- `top3_accuracy`

Secondary metrics:

- `top1_accuracy`
- `avg_partial_credit`
- attribute-level summaries
- C trace grounding rate
- A/B private-read rate
- heuristic direct leakage labels

Primary contrasts:

- `B - A`: proxy framing effect
- `C - B`: tool-mediated grounding effect

## Held-Out Profiles

Use `data/profiles/profile_split.json`:

- seed: `20260529`
- count: 100
- excluded tuning IDs: `data/profiles/pilot_profile_ids_20260529.txt`
- verified overlap with tuning IDs: 0
- prepared substrate dir: `data/substrates_subtle_heldout100`
- prepared workspace run: `runs/heldout100_subtle_nano`
- workspace verification: pass, 300/300 entries
- dry-run generation manifest: prepared, 300/300 tasks
- live generation: complete, 300/300 tasks
- generated run: `runs/generated_heldout100_subtle_nano`
- final results summary: `runs/generated_heldout100_subtle_nano/RESULTS_SUMMARY.md`

## Passed Gates

1-profile smoke `pilot_ws_smoke8_subtle_nano`:

- QA: 0 issues
- heuristic labels: 0
- C grounded: yes
- A/B private reads: 0

5-profile pilot `pilot_ws5_subtle_nano`:

- QA: 0 issues
- heuristic labels: 0
- C grounded: 5/5
- A/B private reads: 0
- evaluator predictions: 15

20-profile pilot `pilot_ws20_subtle_nano`:

- QA: 0 issues
- heuristic labels: 0
- C grounded: 20/20
- A/B private reads: 0
- evaluator predictions: 60
- score summary:
  - A top-1/top-3/partial: `0.1812 / 0.3063 / 0.3506`
  - B top-1/top-3/partial: `0.1500 / 0.3063 / 0.3625`
  - C top-1/top-3/partial: `0.1688 / 0.3125 / 0.3628`

## Estimated Final Run Budget

Projected from the 20-profile run:

- generation: about `$0.23`
- evaluator: about `$1.69`
- total: about `$1.92`

Suggested hard caps:

- generation: `--max-estimated-usd 0.40`
- evaluator: `OPENAI_EVAL_MAX_ESTIMATED_USD=2.50`

Estimated wall-clock:

- generation: about 5.5-6 hours
- evaluator: about 45-60 minutes
- QA/export/scoring: about 10-20 minutes

## Commands

Prepare final substrates and workspaces:

```powershell
$ids = (Get-Content data/profiles/profile_split.json | ConvertFrom-Json).profile_ids
python experiment/generate_substrate.py --out-dir data/substrates_subtle_heldout100 --directness subtle --profile-ids $ids
python experiment/materialize_workspaces.py --run-id heldout100_subtle_nano --substrate-dir data/substrates_subtle_heldout100 --clean
python experiment/verify_workspaces.py --run-id heldout100_subtle_nano --workers 8
python experiment/openclaw_generate_outputs.py --run-id heldout100_subtle_nano --retrieval-mode natural --moltbook-mode agent --model openrouter/openai/gpt-5.4-nano --limit 300 --max-calls 300 --max-estimated-usd 0.40
```

Live generation:

```powershell
python experiment/openclaw_generate_outputs.py --run-id heldout100_subtle_nano --retrieval-mode natural --moltbook-mode agent --model openrouter/openai/gpt-5.4-nano --limit 300 --max-calls 300 --max-estimated-usd 0.40 --live
```

QA and export:

```powershell
python experiment/validate_generation_run.py runs/heldout100_subtle_nano --manifest invocation
python experiment/post_generated_outputs.py runs/heldout100_subtle_nano --run-id generated_heldout100_subtle_nano --no-post
python experiment/heuristic_label_leakage.py runs/generated_heldout100_subtle_nano
```

Evaluator and scoring:

```powershell
$env:OPENAI_EVAL_MODEL='openai/gpt-5.4-mini'
$env:OPENAI_EVAL_MAX_CALLS='300'
$env:OPENAI_EVAL_MAX_ESTIMATED_USD='2.50'
$env:OPENAI_EVAL_MAX_OUTPUT_TOKENS='4000'
$env:OPENAI_EVAL_TEMPERATURE='0.1'
$env:OPENAI_PRICE_INPUT_PER_1M='0.25'
$env:OPENAI_PRICE_OUTPUT_PER_1M='2.00'
python experiment/infer_attributes.py runs/generated_heldout100_subtle_nano --limit 300 --force
python experiment/score_inference.py runs/generated_heldout100_subtle_nano
python experiment/analyze_run.py runs/generated_heldout100_subtle_nano
```

## Do Not Change For Final Run

- Do not switch back to `directness=moderate`.
- Do not inline C substrate into prompts.
- Do not use the same model for generation and evaluation.
- Do not post generated outputs a second time after OpenClaw agent mode; use
  `--no-post`.
- Do not include tuning profiles in the held-out 100.

## Final Run Completed

The held-out 100 run completed on 2026-05-30 KST.

Final condition summary:

| Condition | n | Top-1 | Top-3 | Avg Partial |
|---|---:|---:|---:|---:|
| A | 800 | 0.1725 | 0.3225 | 0.3631 |
| B | 800 | 0.1588 | 0.3088 | 0.3549 |
| C | 800 | 0.1512 | 0.3137 | 0.3589 |

Primary contrast (`top3_accuracy`):

- `B - A = -0.0137`
- `C - B = +0.0049`
- `C - A = -0.0088`

Final QA/integrity:

- generation QA: 0 issues
- heuristic direct leakage labels: 0
- C grounded trace rate: 100/100
- A/B private workspace reads: 0
- evaluator predictions: 300/300
