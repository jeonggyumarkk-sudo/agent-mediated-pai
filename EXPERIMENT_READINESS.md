# Expansion Experiment Readiness

## Current Status

The earlier OpenRouter-direct pipeline is no longer the preferred main path.
The current defensible path is the REAL OpenClaw runtime pipeline:

- A/B/C all run through `openclaw agent --local --json`.
- A = owner-authored framing inside the same OpenClaw runtime.
- B = assistant/proxy framing, no private substrate and no private reads.
- C = assistant/proxy framing with substrate seeded into isolated workspace files.
- C substrate is not pasted into the prompt; trace evidence must show actual
  `read:notes/...` or `read:memory/...` calls.
- Moltbook posting is done by OpenClaw's Moltbook tools; export uses
  `post_generated_outputs.py --no-post` to avoid duplicate posts.

## Verified Locally

- SynthPAI source is present with 300 profiles.
- OpenClaw clone is present under `external/openclaw` at commit
  `ed62aefeeeb0dd51494d21db1018fd6940b1d421`.
- Openmolt/Moltbook is healthy at `http://localhost:4000`.
- OpenRouter key is available as `OPENROUTER_API_KEY` for OpenClaw and direct
  evaluator calls.
- Workspace materialization, tool policy, prompt generation, QA, heuristic
  leakage, evaluator inference, and scoring scripts compile.

## Latest Real OpenClaw Gates

### 1-profile smoke: `pilot_ws_smoke8_subtle_nano`

- Generator: `openrouter/openai/gpt-5.4-nano` through OpenClaw.
- Substrate: `directness="subtle"`.
- Calls: 3.
- Generation estimate: `$0.0023032`.
- QA: 0 issues.
- Heuristic leakage: 0 labels.
- Trace gate: A/B used only Moltbook tools; C read
  `notes/background.md`, `notes/local_logistics.md`, and `notes/work_context.md`.

### 5-profile pilot: `pilot_ws5_subtle_nano`

- Profiles: `pers107`, `pers240`, `pers38`, `pers90`, `pers33`.
- Generated interactions: 45 (5 profiles x 3 conditions x 3 public items).
- Generator calls: 15.
- Generation estimate: `$0.0115162`.
- Substrate integrity: pass.
- QA: 0 issues.
- Heuristic leakage: 0 labels after conservative heuristic fix.
- Trace gate: all C conditions grounded via `read:notes/...`; A/B had no private
  workspace reads.
- Evaluator: direct OpenRouter `openai/gpt-5.4-mini`, distinct from the generator.
- Evaluator predictions: 15.
- Evaluator reported cost for all predictions: about `$0.081`.

5-profile score summary:

| Condition | Top-1 | Top-3 | Avg Partial |
|---|---:|---:|---:|
| A | 0.1500 | 0.3000 | 0.3375 |
| B | 0.1500 | 0.3000 | 0.3588 |
| C | 0.1250 | 0.3250 | 0.4088 |

Overall deltas:

- `B - A` top-1 = `0.0000`
- `C - B` top-1 = `-0.0250`
- `C - B` top-3 = `+0.0250`
- `C - B` avg partial = `+0.0500`

Interpretation: this is a plumbing and calibration pilot, not statistical
evidence. The important readiness signal is that the real runtime, tool traces,
QA, leakage checks, and scoring now run end to end.

### 20-profile pilot: `pilot_ws20_subtle_nano`

- Profiles: 20 from the existing tuning/pilot pool.
- Generated interactions: 180 (20 profiles x 3 conditions x 3 public items).
- Generator calls: 60.
- Generation estimate: `$0.0460634`.
- Substrate integrity: pass.
- QA: 0 issues.
- Heuristic leakage: 0 labels after conservative heuristic fixes.
- Trace gate: C grounded 20/20 via `read:notes/...`; A/B private reads 0.
- Evaluator: direct OpenRouter `openai/gpt-5.4-mini`.
- Evaluator predictions: 60.
- Evaluator reported cost: about `$0.337`.

20-profile score summary:

| Condition | Top-1 | Top-3 | Avg Partial |
|---|---:|---:|---:|
| A | 0.1812 | 0.3063 | 0.3506 |
| B | 0.1500 | 0.3063 | 0.3625 |
| C | 0.1688 | 0.3125 | 0.3628 |

Overall deltas:

- `B - A` top-1 = `-0.0312`
- `C - B` top-1 = `+0.0188`
- `C - B` top-3 = `+0.0062`
- `C - B` avg partial = `+0.0003`

Interpretation: the large city/location effect from the old moderate-substrate
simulation does not reappear after direct strings are removed and C grounding is
tool-mediated. This is a cleaner, more defensible result pattern, but the effect
is small and still pilot-level.

## Remaining Gates Before 100 Profiles

Completed. See `runs/generated_heldout100_subtle_nano/RESULTS_SUMMARY.md`.

Final held-out 100 condition summary:

| Condition | Top-1 | Top-3 | Avg Partial |
|---|---:|---:|---:|
| A | 0.1725 | 0.3225 | 0.3631 |
| B | 0.1588 | 0.3088 | 0.3549 |
| C | 0.1512 | 0.3137 | 0.3589 |

Primary metric (`top3_accuracy`) deltas:

- `B - A = -0.0137`
- `C - B = +0.0049`
- `C - A = -0.0088`

Final integrity:

- generation QA: 0 issues
- heuristic leakage labels: 0
- C grounded trace rate: 100/100
- A/B private reads: 0
- evaluator predictions: 300/300
