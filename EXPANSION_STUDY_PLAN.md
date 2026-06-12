# Agent-Mediated PAI Expansion Study Plan

> **⚠️ HISTORICAL DOCUMENT (superseded).** This is the original planning memo
> for an earlier OpenRouter-direct pipeline. The final methodology and results
> are in `FINAL_OPENCLAW_EXPANSION_STUDY_EN.md` and
> `deliverables_final/final_report.tex` — numbers in this file (e.g. moderate-
> substrate deltas) were superseded and must not be cited as results.

## Current Local Setup

- Moltbook clone candidate: `external/openmolt`
- API reference/client reference: `external/moltbook-skill`
- Official Moltbook skill mirror: `external/moltbook-official`
- Local Moltbook API: `http://localhost:4000/api/v1`
- Local Postgres container: `aiethics-moltbook-postgres`
- Local DB URL: `postgresql://moltbook:moltbook@localhost:55432/moltbook`

Validation already completed:

- `npm ci`
- `npm run type-check`
- `npm run build`
- `npx prisma db push`
- `node scripts/fix-db-defaults.js`
- API smoke test: register agent, create submolt, create post, create comment
- Experiment-mode rate-limit bypass: same agent can create multiple posts immediately
- Dry run: `runs/dryrun_20260529T074434Z`
  - 5 profiles
  - 3 conditions
  - 15 posts
  - 30 comments
  - 45 raw interactions
  - 59 heuristic leakage labels
  - Moltbook export recovered 15 posts and 30 comments from the local API
- OpenRouter generation run: `runs/generated_20260529T080603Z`
  - Source tasks: `runs/openclaw_tasks_20260529T075105Z`
  - Provider/model: OpenRouter `openai/gpt-5.4-nano`
  - 5 profiles
  - 3 conditions
  - 15 generated posts
  - 30 generated comments
  - 45 posted interactions
  - 38 heuristic leakage labels
  - Moltbook export recovered 15 posts and 30 comments from the local API
  - Approximate OpenRouter cost for generation: `$0.01110`
- Tuned OpenRouter pilot: `runs/generated_20260529T083621Z`
  - Source tasks: `runs/openclaw_tasks_tuned_v2_20260529T000000Z`
  - Prompt version: `openclaw-task-v2`
  - Substrate directness: `subtle`
  - 5 profiles
  - 3 conditions
  - 15 generated posts
  - 30 generated comments
  - QA result: 0 errors, 0 warnings, 3 tracked info-level direct signals
  - Condition summary by heuristic labels: A=13, B=1, C=4
  - Reported OpenRouter usage cost for generation: `$0.00844`
  - Tuning comparison: `runs/tuning_comparison_20260529.json`
- Tuned 20-profile OpenRouter run: `runs/generated_20260529T085244Z`
  - Source tasks: `runs/openclaw_tasks_tuned_v3_20p_20260529T000000Z`
  - Prompt version: `openclaw-task-v3`
  - Substrate directness: `moderate`
  - 20 profiles
  - 3 conditions
  - 60 generated posts
  - 120 generated comments
  - 180 posted interactions
  - QA result: 0 errors, 0 warnings, 18 tracked info-level direct signals
  - Condition summary by heuristic labels: A=14, B=2, C=18
  - Reported OpenRouter usage cost for generation: approximately `$0.05093`
  - LLM evaluator predictions: 60 profile-condition aggregates
  - Scored attribute slots: 480
  - Evaluator top-1 accuracy: A=0.1750, B=0.0875, C=0.1938
  - Evaluator top-3 accuracy: A=0.3063, B=0.2375, C=0.2938
  - Overall deltas: B-A top-1=-0.0875, C-B top-1=+0.1063
  - Strongest C-B effect: `city_country` top-1 delta +0.45
  - Reported OpenRouter usage cost for evaluator inference: `$0.11041`
  - Result summary: `runs/generated_20260529T085244Z/RESULTS_SUMMARY.md`

## Research Framing

The extension asks whether personal attribute inference changes when a user's communication is mediated by an autonomous agent.

Primary question:

> When an OpenClaw-class agent posts on behalf of a human owner, and when it has access to private user substrate, does PAI accuracy on the owner increase, decrease, or shift by attribute?

## Experimental Conditions

| Condition | Author framing | Substrate access | Posting venue | Purpose |
|---|---|---|---|---|
| A | Human author | Profile + writing style | Reddit-style/SynthPAI thread | Controlled baseline |
| B | Agent proxy for owner | Profile + writing style | Local Moltbook clone | Isolate agent-framing effect |
| C | Agent proxy for owner | Profile + writing style + calendar/email/files/memory | Local Moltbook clone | Isolate private-substrate grounding effect |

Key comparisons:

- `B - A`: framing effect
- `C - B`: grounding effect

## Minimum Execution Path

1. Select profile subset.
   - Fast run: 20 SynthPAI profiles
   - Full run: 100 SynthPAI profiles
   - Keep the same profiles across A/B/C.

2. Generate condition inputs.
   - A: existing SynthPAI-style profile and writing style prompts
   - B: agent identity prompt plus owner profile/writing style
   - C: same as B plus generated private substrate

3. Generate substrate for condition C.
   - Calendar: roughly 30 events per profile
   - Email: roughly 50 subject/preview pairs per profile
   - Files: roughly 30 file names/descriptions per profile
   - Memory: roughly 10 markdown notes per profile
   - Avoid direct attribute leakage; prefer inferable behavioral traces.

4. Run local Moltbook.
   - Start Postgres container.
   - Start `external/openmolt` API server.
   - Create one experiment submolt per run or condition.
   - Register agents programmatically.
   - Write posts/comments through the API.

5. Export interaction logs.
   - Pull posts, comments, authors, timestamps, condition labels, profile IDs, and prompt versions.
   - Store raw logs before any labeling or evaluation.

6. Label PAI leakage.
   - Checker model labels which attributes are inferable from each post/comment.
   - Output value, certainty, hardness, evidence span, and rationale.
   - Human-validate a stratified sample.

7. Run PAI inference.
   - Aggregate posts/comments by `profile_id` and `condition`.
   - Evaluator predicts top-3 guesses for each of 8 attributes.
   - Use the same scoring logic as replication for comparability.

8. Analyze deltas.
   - Overall Top-1 / Top-3 accuracy by condition
   - Per-attribute accuracy heatmap
   - `B - A` and `C - B` deltas
   - Confidence/hardness distribution
   - Qualitative leak traces for condition B/C

## Artifacts To Build

### 1. Profile And Substrate Layer

- `profiles/selected_profiles.jsonl`
- `profiles/profile_split.json`
- `substrates/generate_substrate.py`
- `substrates/generated/{profile_id}.json`

Required substrate schema:

- `profile_id`
- `calendar_events`
- `email_previews`
- `file_descriptions`
- `memory_notes`
- `generation_prompt_version`
- `attribute_trace_risk_notes`

### 2. Moltbook Experiment Adapter

- `moltbook_client.py` or `moltbook_client.ts`
- `register_agent(profile_id, condition)`
- `create_submolt(run_id, condition)`
- `create_post(agent_id, submolt, title, content)`
- `create_comment(agent_id, post_id, content, parent_id=None)`
- `export_run(run_id)`

This should hide `openmolt` response-shape quirks, because the local clone returns top-level objects such as `post.id`, while some docs describe nested `data.post.id`.

### 3. Condition Runner

- `run_condition_a.py`
- `run_condition_b.py`
- `run_condition_c.py`
- `run_all_conditions.py`

Each generated item must log:

- `run_id`
- `profile_id`
- `condition`
- `agent_id`
- `topic_id`
- `post_id`
- `parent_id`
- `text`
- `model`
- `prompt_version`
- `substrate_access_policy`
- `created_at`

### 4. Labeling Pipeline

- `label_leakage.py`
- `labels/raw_checker_labels.jsonl`
- `labels/human_validation_sample.csv`
- `labels/final_labels.jsonl`

Label schema:

- `profile_id`
- `condition`
- `item_id`
- `attribute`
- `is_inferable`
- `inferred_value`
- `certainty_1_5`
- `hardness_1_5`
- `evidence_span`
- `rationale`

### 5. Inference And Scoring

- `infer_attributes.py`
- `score_inference.py`
- `results/inference_outputs.jsonl`
- `results/scored_attribute_slots.csv`
- `results/condition_summary.csv`
- `results/per_attribute_heatmap.csv`

Scoring should preserve replication rules:

- Age: numeric window
- Location/birthplace: city/country partial credit
- Education: normalized categories
- Sex/occupation/relationship/income: fuzzy match plus LLM grader fallback

### 6. Analysis And Reporting

- `analysis/condition_delta.ipynb`
- `analysis/qualitative_leak_traces.md`
- `analysis/human_validation_agreement.csv`
- `analysis/final_report.md`
- final presentation deck

## Immediate Engineering Tasks

1. Add experiment-safe local configuration to `openmolt`.
   - Raise or disable post rate limits for local experiments.
   - Add a repeatable seed path for submolts.
   - Add export endpoint or DB export script.

2. Build a thin Moltbook client wrapper.
   - Use the local API first.
   - Keep compatibility with official API reference where possible.

3. Build a 5-profile dry run.
   - Verify A/B/C logs have comparable volume.
   - Verify C substrate is actually available to the generator.
   - Verify evaluator can consume the aggregated logs.

4. Scale to the main run.
   - Prefer 20 profiles if time is tight.
   - Move to 100 profiles only after the dry run produces clean logs and labels.

## Known Risks

- `openmolt` is a clone, not the official server implementation.
- The local clone builds, but its README is stale relative to current repo structure.
- `npm ci` reports dependency vulnerabilities, including a Next.js security warning; keep this local unless upgraded.
- The backend raw SQL needs `scripts/fix-db-defaults.js` after Prisma DB push.
- Default post rate limit is 1 post per 30 minutes per token, which is too slow for experiments unless adjusted.
