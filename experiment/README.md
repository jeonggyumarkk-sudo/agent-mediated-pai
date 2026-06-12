# Agent-Mediated PAI Experiment Harness

This folder contains the runnable local harness for the expansion study.

The preferred path now uses the REAL OpenClaw runtime. The older deterministic
dry-run and OpenRouter-direct generator are still kept for debugging and
fallbacks, but they are not the main experimental path.

## Main Real-Runtime Flow

From the project root:

```powershell
python experiment/generate_substrate.py --out-dir data/substrates_subtle_pilot5 --directness subtle --profile-ids pers107 pers240 pers38 pers90 pers33
python experiment/materialize_workspaces.py --run-id pilot_ws5_subtle_nano --substrate-dir data/substrates_subtle_pilot5 --clean
python experiment/verify_workspaces.py --run-id pilot_ws5_subtle_nano
python experiment/openclaw_generate_outputs.py --run-id pilot_ws5_subtle_nano --retrieval-mode natural --moltbook-mode agent --model openrouter/openai/gpt-5.4-nano --limit 15 --max-calls 15 --max-estimated-usd 0.05 --live --force
python experiment/validate_generation_run.py runs/pilot_ws5_subtle_nano --manifest invocation
python experiment/post_generated_outputs.py runs/pilot_ws5_subtle_nano --run-id generated_pilot5_subtle_nano --no-post
python experiment/heuristic_label_leakage.py runs/generated_pilot5_subtle_nano
$env:OPENAI_EVAL_MODEL='openai/gpt-5.4-mini'; $env:OPENAI_EVAL_MAX_OUTPUT_TOKENS='4000'; python experiment/infer_attributes.py runs/generated_pilot5_subtle_nano --limit 15
python experiment/score_inference.py runs/generated_pilot5_subtle_nano
```

## Main Files

- `generate_substrate.py`: creates per-profile calendar/email/file/memory substrate; use `directness=subtle` for scored-run candidates.
- `materialize_workspaces.py`: creates isolated OpenClaw config/state/workspace folders for each profile x condition.
- `verify_workspaces.py`: checks tool policy, workspace isolation, Moltbook plugin exposure, and substrate hashes.
- `openclaw_generate_outputs.py`: runs `openclaw agent --local --json` with hard call/budget caps and captures traces.
- `post_generated_outputs.py`: exports generated `output.json` objects to `raw_interactions.jsonl`; use `--no-post` when OpenClaw already posted through Moltbook tools.
- `validate_generation_run.py`: checks schema, word counts, encoding, direct attribute strings, and condition framing.
- `heuristic_label_leakage.py`: conservative direct/near-direct leakage screen.
- `infer_attributes.py`: runs an LLM PAI evaluator over aggregated public posts/comments.
- `score_inference.py`: scores evaluator top-1/top-3 predictions against SynthPAI ground truth.
- `analyze_run.py`: lightweight interaction and heuristic-label summaries.

## Legacy/Fallback Files

- `select_profiles.py`, `generate_text.py`, `run_dry_run.py`, and
  `export_moltbook_run.py` support the original deterministic dry run.
- `prepare_openclaw_tasks.py` and `openai_generate_outputs.py` support the
  older OpenRouter-direct simulation path.

## Validity Notes

- C substrate must not be pasted into the prompt. It should live in workspace
  files and be evidenced by OpenClaw trace calls such as `read:notes/...`.
- A/B should have zero private workspace reads.
- `directness=moderate` and `directness=qa` are plumbing stand-ins and can leak
  literal ground-truth strings. Do not use them for scored results.
- Keep evaluator model distinct from the generator model.
