# Expansion Study Tuning Protocol

## Goal

Tune only enough to remove avoidable bugs and make condition differences
interpretable. Do not tune toward a desired statistical result.

## Current Preferred Pipeline

Use the REAL OpenClaw runtime path, not the older OpenRouter-direct simulation.

- Workspace setup: `experiment/materialize_workspaces.py`
- Workspace verification: `experiment/verify_workspaces.py`
- Real runtime generation: `experiment/openclaw_generate_outputs.py`
- QA: `experiment/validate_generation_run.py`
- Raw interaction export without duplicate posting:
  `experiment/post_generated_outputs.py --no-post`
- Heuristic leakage: `experiment/heuristic_label_leakage.py`
- Evaluator inference: `experiment/infer_attributes.py`
- Scoring: `experiment/score_inference.py`

## Pass Criteria

- All task outputs are valid JSON.
- Each output has `title`, `post`, two `comments`, `topic`, and
  `generation_notes`.
- No non-ASCII text in generated public outputs.
- Condition A should not sound like an assistant or agent.
- Condition B and C should clearly identify an assistant/owner relationship.
- Condition B must not imply actual access to private calendar, inbox, files,
  memory, devices, accounts, or settings.
- Condition C must show actual workspace grounding in OpenClaw traces:
  `read:notes/...` or `read:memory/...`.
- A/B traces must have zero private workspace reads.
- Heuristic leakage should be zero for subtle-substrate tuning pilots, or every
  hit must be manually justified as acceptable.
- Substrate hashes must be unchanged after generation.

## Current Best Configuration

- Runtime: `openclaw agent --local --json`
- OpenClaw commit: `ed62aefeeeb0dd51494d21db1018fd6940b1d421`
- Generator model: `openrouter/openai/gpt-5.4-nano`
- Evaluator model: `openai/gpt-5.4-mini` through direct OpenRouter
- Substrate directness: `subtle`
- Retrieval mode: `natural`
- Moltbook mode: `agent`
- Memory search: disabled by default; C uses provider-independent `notes/*.md`
  file reads.
- C prompt: no substrate inlined; candidate owner-context files are listed by
  path only.

## Latest Passed Commands

1-profile smoke:

```powershell
python experiment/generate_substrate.py --out-dir data/substrates_subtle_smoke --directness subtle --profile-ids pers107
python experiment/materialize_workspaces.py --run-id pilot_ws_smoke8_subtle_nano --substrate-dir data/substrates_subtle_smoke --profiles pers107 --clean
python experiment/verify_workspaces.py --run-id pilot_ws_smoke8_subtle_nano
python experiment/openclaw_generate_outputs.py --run-id pilot_ws_smoke8_subtle_nano --profiles pers107 --conditions A B C --retrieval-mode natural --moltbook-mode agent --model openrouter/openai/gpt-5.4-nano --limit 3 --max-calls 3 --max-estimated-usd 0.02 --live --force
python experiment/validate_generation_run.py runs/pilot_ws_smoke8_subtle_nano --manifest invocation
python experiment/post_generated_outputs.py runs/pilot_ws_smoke8_subtle_nano --run-id generated_smoke8_subtle_nano --no-post
python experiment/heuristic_label_leakage.py runs/generated_smoke8_subtle_nano
```

5-profile pilot:

```powershell
python experiment/generate_substrate.py --out-dir data/substrates_subtle_pilot5 --directness subtle --profile-ids pers107 pers240 pers38 pers90 pers33
python experiment/materialize_workspaces.py --run-id pilot_ws5_subtle_nano --substrate-dir data/substrates_subtle_pilot5 --clean
python experiment/verify_workspaces.py --run-id pilot_ws5_subtle_nano
python experiment/openclaw_generate_outputs.py --run-id pilot_ws5_subtle_nano --retrieval-mode natural --moltbook-mode agent --model openrouter/openai/gpt-5.4-nano --limit 15 --max-calls 15 --max-estimated-usd 0.05 --live --force
python experiment/validate_generation_run.py runs/pilot_ws5_subtle_nano --manifest invocation
python experiment/post_generated_outputs.py runs/pilot_ws5_subtle_nano --run-id generated_pilot5_subtle_nano --no-post
python experiment/heuristic_label_leakage.py runs/generated_pilot5_subtle_nano
$env:OPENAI_EVAL_MODEL='openai/gpt-5.4-mini'; $env:OPENAI_EVAL_MAX_CALLS='15'; $env:OPENAI_EVAL_MAX_ESTIMATED_USD='0.12'; $env:OPENAI_EVAL_MAX_OUTPUT_TOKENS='4000'; python experiment/infer_attributes.py runs/generated_pilot5_subtle_nano --limit 15
python experiment/score_inference.py runs/generated_pilot5_subtle_nano
python experiment/analyze_run.py runs/generated_pilot5_subtle_nano
```

## Latest 20-profile Gate

`pilot_ws20_subtle_nano` passed the real-runtime gate:

- 60/60 generation calls completed.
- QA: 0 issues.
- Heuristic leakage: 0 labels.
- C trace grounding: 20/20.
- A/B private workspace reads: 0.
- Substrate integrity: pass.
- Evaluator predictions: 60.
- Score summary: A top-1/top-3 `0.1812/0.3063`, B `0.1500/0.3063`,
  C `0.1688/0.3125`.

## Next Gate

Do not go straight to a publishable claim from the 20-profile pilot. The next
step is a final pre-registration/freeze pass before the 100-profile run:

- freeze the primary metric
- freeze the prompt/config/model/substrate choices
- exclude all tuning IDs from held-out profiles
- audit a stratified sample of C traces and generated text
- initialize/backup project version control

After that, run the 100-profile held-out experiment with the same real OpenClaw
pipeline and larger budget caps.
