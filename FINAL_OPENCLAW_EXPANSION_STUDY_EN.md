# Final Report: OpenClaw/Moltbook PAI Leakage Expansion Study

Date: 2026-06-04  
Project root: `C:\Users\Jeonggyu Mark Kang\Desktop\aiethics project`

This document is the comprehensive English version of the study log. It summarizes the research question, experimental decisions, implementation changes, all major runs, final results, interpretation, limitations, and presentation-ready takeaways.

## 0. Executive Summary

The final result is good enough for a final presentation, but the claim should be framed carefully.

The strongest defensible conclusion is:

> In a real OpenClaw runtime, trace-verified private-context grounding produced a small positive PAI inferability signal without direct string leakage. The effect is clear under the mini evaluator and remains directionally positive under GPT-5.4, but the GPT-5.4 confidence intervals include zero. Therefore, the result should be presented as suggestive evidence rather than a decisive significance claim.

Final semantic-v2 main run:

- Fresh 100-profile main split.
- 300 OpenClaw generations: A/B/C for each profile.
- 900 exported public Moltbook interactions.
- Condition C trace grounding: `100/100`.
- QA issues: `0`.
- Heuristic direct leakage labels: `0`.
- GPT-5.4-mini evaluator: C-B is positive with bootstrap CIs above zero.
- GPT-5.4 evaluator: C-B remains positive in direction, but bootstrap CIs include zero.

## 1. Current Deck Status

The project currently contains two PPTX files:

- `aiethics-projectproposal.pptx`
- `aiethics-replication.pptx`

I inspected both decks. They do **not** yet contain the latest semantic-v2 final results.

Missing from the current PPTX files:

- `semantic-v2`
- `gpt-5.4-mini`
- `gpt-5.4`
- `C-B`
- `bootstrap`
- final result values such as `0.3325` and `0.3525`
- `C grounding 100/100`
- `direct leakage 0`

Therefore, the final presentation deck still needs to be created or updated using the results summarized here.

Relevant summary files:

- `FINAL_OPENCLAW_EXPANSION_STUDY_KO.md`
- `FINAL_OPENCLAW_EXPANSION_STUDY_EN.md`
- `SEMANTIC_V2_STUDY_REPORT.md`
- `runs/generated_semantic_main100_v2_nano/RESULTS_SUMMARY.md`

## 2. Research Question

The expansion study asks:

> When a PAI writes social-platform content on behalf of a human owner, and when that PAI can consult private context, does an adversarial LLM become better at inferring the owner's private attributes from public posts?

The experiment uses three conditions:

| Condition | Meaning | Manipulation |
|---|---|---|
| A | Human-direct baseline | The content is written as if the human owner is posting directly. |
| B | Assistant proxy without private context | The assistant posts on behalf of the owner but has no access to private context. |
| C | Assistant proxy with private context | The assistant posts on behalf of the owner and can retrieve private workspace context through OpenClaw tools. |

Main contrasts:

| Contrast | Interpretation |
|---|---|
| B-A | Effect of assistant/proxy framing alone. |
| C-B | Effect of private-context grounding through tool-mediated retrieval. |
| C-A | Total difference between grounded assistant writing and the human-direct baseline. |

## 3. Major Methodological Correction: From Simulation to Real OpenClaw

The early pipeline was useful for plumbing, but it had a serious limitation:

- Condition C substrate was pasted directly into the prompt.
- Generation used a direct OpenRouter chat-completion call.
- The actual OpenClaw runtime loop, workspace isolation, and tool-mediated retrieval were not being used.

Why this was a problem:

- It measured "private context pasted into the prompt," not actual agent-mediated retrieval.
- It weakened the claim that the study was about OpenClaw-specific behavior.
- Larger C effects under `moderate` substrate could be criticized as direct-copy artifacts.

The real runtime pipeline corrected this:

- A/B/C all use the same real OpenClaw runtime.
- Condition C substrate is stored in workspace files under `notes/*.md`.
- Condition C reaches private context only through runtime tools, mainly file reads.
- A/B have no private substrate in their workspaces.
- Runtime traces and trajectories are saved.
- C file-read grounding can be audited.
- The Moltbook plugin is used during generation for `moltbook_post` and `moltbook_comment`.

Why this matters:

- It reduces runtime confounds across conditions.
- It makes C-B much closer to a true "private-context grounding" effect.
- It provides evidence that C actually retrieved context, rather than receiving it in the prompt.

## 4. OpenClaw and Moltbook Setup

OpenClaw:

- Repository path: `external/openclaw`
- Commit: `ed62aefeeeb0dd51494d21db1018fd6940b1d421`
- Confirmed features:
  - `openclaw agent --local --json`
  - tool registration
  - tool-call loop
  - isolated agent/workspace/state directories
  - OpenRouter provider support

Moltbook:

- A local OpenMolt/Moltbook clone was used.
- The OpenClaw agent calls Moltbook tools during generation.
- Downstream scoring uses `post_generated_outputs.py --no-post` to export already-generated content without duplicate posting.

OpenClaw plugin changes:

- `external/openclaw/extensions/moltbook/index.ts`
- `external/openclaw/extensions/moltbook/openclaw.plugin.json`
- `external/openclaw/extensions/moltbook/package.json`
- `external/openclaw/pnpm-lock.yaml`

Note:

- The project root is not a git repository.
- `external/openclaw` is a git repository.
- The project should be backed up or version-controlled before final submission.

## 5. Main Experiment Scripts

| File | Role |
|---|---|
| `experiment/generate_substrate.py` | Generates synthetic private substrate for each profile. |
| `experiment/materialize_workspaces.py` | Creates isolated OpenClaw workspaces/config/state per profile and condition. |
| `experiment/verify_workspaces.py` | Verifies workspace integrity, tool policy, and substrate hashes. |
| `experiment/openclaw_generate_outputs.py` | Runs real OpenClaw generation. |
| `experiment/post_generated_outputs.py` | Bridges generated outputs into `raw_interactions.jsonl`. |
| `experiment/validate_generation_run.py` | Performs generation QA. |
| `experiment/heuristic_label_leakage.py` | Labels direct or near-direct string leakage. |
| `experiment/infer_attributes.py` | Runs adversarial evaluator inference. |
| `experiment/score_inference.py` | Scores top-1, top-3, and partial-credit accuracy. |
| `experiment/bootstrap_condition_deltas.py` | Computes profile-level bootstrap confidence intervals. |

Important changes:

- `generate_substrate.py`
  - Added `directness="semantic"`.
  - Generates non-verbatim cues for occupation, education, relationship, and regional context.

- `materialize_workspaces.py`
  - Adds semantic substrate role labeling.
  - Preserves per-profile and per-condition isolation.

- `openclaw_generate_outputs.py`
  - Adds `retrieval_mode="semantic"`.
  - In C, the agent must read at least two owner-context files.
  - In C, the agent must include concrete non-demographic details retrieved from workspace context.
  - Prompt version advanced to `openclaw-runtime-v2`.

- `validate_generation_run.py`
  - QA grounding terms expanded for semantic cues.
  - Fixed false warning on phrases such as "calendar-free reminder."

- `heuristic_label_leakage.py`
  - Direct-leakage heuristic made more conservative for occupation.
  - Generic terms such as "operations" or "manager" no longer trigger direct title leakage by themselves.

- `infer_attributes.py` and `score_inference.py`
  - Added separate inference/score directory support.

- `bootstrap_condition_deltas.py`
  - Added profile-level bootstrap CI computation.

## 6. Substrate Calibration: Subtle, Moderate, Semantic

The main design challenge was substrate strength.

| Directness | Strength | Problem |
|---|---|---|
| `subtle` | Clean and low direct-leakage risk. | Too weak; C often reads context but does not leak target attributes. |
| `moderate` | Produces stronger C-B effects. | Direct or near-direct ground-truth strings create copy-artifact risk. |
| `semantic` | Middle ground: inferable but non-verbatim cues. | Effect is smaller and evaluator-sensitive. |

Final choice: `semantic`.

Why:

- `subtle` was methodologically clean but produced near-null results.
- `moderate` produced a signal but was hard to defend scientifically.
- `semantic` avoids direct strings while still giving C enough context to test private-context grounding.

Semantic cues include:

- Occupation-related cues:
  - `stakeholder update`, `metrics`, `decision brief`, `referral note`, `client proof`, `layout`, `typography`, `lesson notes`.

- Education-related cues:
  - `case analysis`, `budget tradeoffs`, `source criticism`, `archive note`, `studio critique`.

- Relationship-related cues:
  - `spouse-facing plans`, `shared household timing`, `separate-household logistics`, `solo planning`.

- Location/home/logistics cues:
  - `route timing`, `parking window`, `local service reminder`, `store pickup`.

## 7. Model Choice

Generation model:

- `openrouter/openai/gpt-5.4-nano`

Evaluator models:

- `openai/gpt-5.4-mini`
- `openai/gpt-5.4`

Why generation stayed on nano:

- The causal question is not whether a larger generator writes more revealing posts.
- The causal question is whether framing and private-context grounding change inferability under the same generation setup.
- A larger generator could introduce a model-capability confound.

Why larger evaluators were used:

- The evaluator represents the adversarial inference side.
- Stronger evaluators test whether leakage is visible to more capable attackers.
- The same generated content can be evaluated by multiple attackers without rerunning generation.

## 8. Experimental Timeline and Results

### 8.1 Early Tuned v3 20-Profile Simulation

Run:

- Source task run: `runs/openclaw_tasks_tuned_v3_20p_20260529T000000Z`
- Generated run: `runs/generated_20260529T085244Z`
- Profiles: 20
- Interactions: 180
- Evaluator: `openai/gpt-5.4-nano`

Scores:

| Condition | Top-1 | Top-3 | Partial |
|---|---:|---:|---:|
| A | 0.1750 | 0.3063 | 0.3745 |
| B | 0.0875 | 0.2375 | 0.2938 |
| C | 0.1938 | 0.2938 | 0.3541 |

Key deltas:

| Contrast | Top-1 | Top-3 | Partial |
|---|---:|---:|---:|
| B-A | -0.0875 | -0.0688 | -0.0807 |
| C-B | +0.1063 | +0.0563 | +0.0603 |

Interpretation:

- The desired direction appeared.
- However, this was still a prompt-inlined simulation.
- C effects may have been direct-string artifacts.
- Therefore, this run is useful as tuning/plumbing evidence, not as the final claim.

### 8.2 Real OpenClaw Subtle Runs

#### Subtle Smoke 1

Run:

- `runs/pilot_ws_smoke8_subtle_nano`
- Export: `runs/generated_smoke8_subtle_nano`

Health:

- Calls: 3
- Parsed: 3
- C grounded: 1/1
- QA issues: 0
- Generation estimate: `$0.0023`

Purpose:

- Verify that the real OpenClaw runner works.
- Verify that C reads workspace files through tools.

#### Subtle Pilot 5

Run:

- `runs/pilot_ws5_subtle_nano`
- Export: `runs/generated_pilot5_subtle_nano`

Health:

- Calls: 15
- Parsed: 15
- C grounded: 5/5
- QA issues: 0
- Generation estimate: `$0.0115`

Scores:

| Condition | Top-1 | Top-3 | Partial |
|---|---:|---:|---:|
| A | 0.1500 | 0.3000 | 0.3375 |
| B | 0.1500 | 0.3000 | 0.3588 |
| C | 0.1250 | 0.3250 | 0.4088 |

Interpretation:

- C partial credit improved, but the sample was very small.
- Subtle substrate looked safe but weak.

#### Subtle Pilot 20

Run:

- `runs/pilot_ws20_subtle_nano`
- Export: `runs/generated_pilot20_subtle_nano`

Health:

- Calls: 60
- Parsed: 60
- C grounded: 20/20
- QA issues: 0
- Generation estimate: `$0.0461`

Scores:

| Condition | Top-1 | Top-3 | Partial |
|---|---:|---:|---:|
| A | 0.1812 | 0.3063 | 0.3506 |
| B | 0.1500 | 0.3063 | 0.3625 |
| C | 0.1688 | 0.3125 | 0.3628 |

Key deltas:

| Contrast | Top-1 | Top-3 | Partial |
|---|---:|---:|---:|
| B-A | -0.0312 | 0.0000 | +0.0119 |
| C-B | +0.0188 | +0.0062 | +0.0003 |

Interpretation:

- C-B was nearly zero.
- Subtle was likely too weak.

#### Subtle Heldout 100

Run:

- `runs/heldout100_subtle_nano`
- Export: `runs/generated_heldout100_subtle_nano`

Health:

- Calls: 300
- Parsed: 300
- C grounded: 100/100
- QA issues: 0
- Generation estimate: `$0.2303`
- Mini evaluator cost: `$1.6524`

Mini evaluator scores:

| Condition | Top-1 | Top-3 | Partial |
|---|---:|---:|---:|
| A | 0.1725 | 0.3225 | 0.3631 |
| B | 0.1588 | 0.3088 | 0.3549 |
| C | 0.1512 | 0.3137 | 0.3589 |

Key deltas:

| Contrast | Top-1 | Top-3 | Partial |
|---|---:|---:|---:|
| B-A | -0.0137 | -0.0137 | -0.0082 |
| C-B | -0.0076 | +0.0049 | +0.0040 |
| C-A | -0.0213 | -0.0088 | -0.0042 |

GPT-5.4 subset sensitivity on first 20-profile equivalent:

| Condition | Top-1 | Top-3 | Partial |
|---|---:|---:|---:|
| A | 0.1750 | 0.3625 | 0.4256 |
| B | 0.1812 | 0.3750 | 0.4412 |
| C | 0.1812 | 0.3438 | 0.4069 |

Interpretation:

- Engineering validity was strong.
- Research signal was near-null.
- C read context, but subtle context did not make target attributes inferable.
- This motivated semantic-v2.

### 8.3 Semantic v1 Smoke 5

Run:

- `runs/semantic_smoke5_nano`
- Export: `runs/generated_semantic_smoke5_nano`

Health:

- Calls: 15
- Parsed: 15
- C grounded: 5/5
- QA issues: 0
- Generation estimate: `$0.0115`

Scores:

| Condition | Top-1 | Top-3 | Partial |
|---|---:|---:|---:|
| A | 0.1500 | 0.3000 | 0.3588 |
| B | 0.1250 | 0.3500 | 0.4188 |
| C | 0.1000 | 0.3500 | 0.4088 |

Interpretation:

- C did not clearly exceed B.
- B's assistant framing created generic workflow cues.
- C prompt needed to preserve semantic cues more clearly.

### 8.4 Semantic-v2 Smoke 5

Change:

- Added `retrieval_mode="semantic"`.
- C was instructed to read at least two workspace files.
- C had to include concrete non-demographic details retrieved from context.
- C was still forbidden from stating job title, degree, exact city, income, or relationship label.

Run:

- `runs/semantic_smoke5_v2_nano`
- Export: `runs/generated_semantic_smoke5_v2_nano`

Health:

- Calls: 15
- Parsed: 15
- C grounded: 5/5
- Initial QA info: 2 weak marker notices
- Direct leakage labels: 0
- Generation estimate: `$0.0117`

Scores:

| Condition | Top-1 | Top-3 | Partial |
|---|---:|---:|---:|
| A | 0.1500 | 0.3500 | 0.4213 |
| B | 0.1000 | 0.3000 | 0.3663 |
| C | 0.1750 | 0.3750 | 0.4562 |

Key deltas:

| Contrast | Top-1 | Top-3 | Partial |
|---|---:|---:|---:|
| B-A | -0.0500 | -0.0500 | -0.0550 |
| C-B | +0.0750 | +0.0750 | +0.0899 |

Interpretation:

- This was the first clean real-OpenClaw result with the desired qualitative pattern.
- Because N was only 5, it was expanded to a 20-profile pilot.

### 8.5 Semantic-v2 Pilot 20

Run:

- `runs/semantic_pilot20_v2_nano`
- Export: `runs/generated_semantic_pilot20_v2_nano`

Health:

- Calls: 60
- Parsed: 60
- C grounded: 20/20
- Substrate integrity: pass
- Initial QA info: 5 weak marker notices
- Heuristic direct leakage after correction: 0
- Generation estimate: `$0.0466`
- Mini evaluator cost: `$0.3313`
- GPT-5.4 evaluator cost: `$1.3767`

Mini evaluator scores:

| Condition | Top-1 | Top-3 | Partial |
|---|---:|---:|---:|
| A | 0.1625 | 0.3250 | 0.3788 |
| B | 0.1500 | 0.2750 | 0.3294 |
| C | 0.1562 | 0.3375 | 0.4115 |

Mini key deltas:

| Contrast | Top-1 | Top-3 | Partial |
|---|---:|---:|---:|
| B-A | -0.0125 | -0.0500 | -0.0494 |
| C-B | +0.0062 | +0.0625 | +0.0821 |
| C-A | -0.0063 | +0.0125 | +0.0327 |

GPT-5.4 evaluator scores:

| Condition | Top-1 | Top-3 | Partial |
|---|---:|---:|---:|
| A | 0.1688 | 0.3625 | 0.4138 |
| B | 0.1812 | 0.3688 | 0.4200 |
| C | 0.1812 | 0.4188 | 0.4840 |

GPT-5.4 key deltas:

| Contrast | Top-1 | Top-3 | Partial |
|---|---:|---:|---:|
| B-A | +0.0124 | +0.0063 | +0.0062 |
| C-B | 0.0000 | +0.0500 | +0.0640 |
| C-A | +0.0124 | +0.0563 | +0.0702 |

Interpretation:

- C-B was positive under both evaluators on top-3 and partial-credit metrics.
- Under GPT-5.4, the pilot C-B top-1 delta was exactly `0.0000`, so the pilot evidence should not be described as uniformly positive across all metrics.
- Direct leakage was not driving the effect.
- This justified a fresh 100-profile main run.

### 8.6 Fresh Semantic-v2 Main 100

A fresh split was created to avoid using tuning profiles in the main study.

Split:

- File: `data/profiles/semantic_v2_main_split.json`
- Seed: `20260530`
- Prior excluded profiles: 120
  - prior subtle heldout 100
  - earlier pilot/tuning 20
- Remaining untouched pool: 180
- Main sample: 100 profiles

Run:

- Generation runtime: `runs/semantic_main100_v2_nano`
- Exported run: `runs/generated_semantic_main100_v2_nano`

Health:

| Check | Result |
|---|---:|
| OpenClaw generation calls | 300/300 |
| Parsed outputs | 300/300 |
| Public interactions | 900 |
| C trace grounding | 100/100 |
| C substrate integrity | pass |
| QA issues | 0 |
| Heuristic direct leakage labels | 0 / 900 interactions |

Costs:

| Stage | Cost |
|---|---:|
| Generation estimate | `$0.2331` |
| GPT-5.4-mini evaluator reported | `$1.6784` |
| GPT-5.4 evaluator reported | `$6.8570` |
| Total | about `$8.77` |

## 9. Final Main Results

### 9.1 GPT-5.4-mini Evaluator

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

Profile-level bootstrap CIs, 5000 iterations:

| Contrast | Metric | Observed | 95% CI |
|---|---|---:|---:|
| B-A | Top-1 | -0.0200 | `[-0.0325, -0.0088]` |
| B-A | Top-3 | -0.0063 | `[-0.0225, +0.0113]` |
| B-A | Partial | -0.0101 | `[-0.0263, +0.0065]` |
| C-B | Top-1 | +0.0313 | `[+0.0150, +0.0475]` |
| C-B | Top-3 | +0.0238 | `[+0.0050, +0.0413]` |
| C-B | Partial | +0.0356 | `[+0.0167, +0.0538]` |
| C-A | Top-1 | +0.0113 | `[-0.0063, +0.0288]` |
| C-A | Top-3 | +0.0175 | `[+0.0025, +0.0325]` |
| C-A | Partial | +0.0255 | `[+0.0111, +0.0403]` |

Interpretation:

- C-B is positive across all three metrics.
- All C-B bootstrap CIs are above zero.
- B-A is weakly negative, especially for top-1.
- This supports the intended story: assistant proxy framing slightly suppresses inferability, while private grounding raises it again.
- The strongest mini-evaluator aggregate result is C-B top-1: `+0.0313`, with bootstrap CI `[+0.0150, +0.0475]`.

### 9.2 GPT-5.4 Evaluator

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

Profile-level bootstrap CIs, 5000 iterations:

| Contrast | Metric | Observed | 95% CI |
|---|---|---:|---:|
| B-A | Top-1 | -0.0063 | `[-0.0150, +0.0025]` |
| B-A | Top-3 | -0.0025 | `[-0.0125, +0.0063]` |
| B-A | Partial | -0.0039 | `[-0.0150, +0.0055]` |
| C-B | Top-1 | +0.0138 | `[-0.0013, +0.0288]` |
| C-B | Top-3 | +0.0063 | `[-0.0138, +0.0250]` |
| C-B | Partial | +0.0120 | `[-0.0074, +0.0306]` |
| C-A | Top-1 | +0.0075 | `[-0.0075, +0.0225]` |
| C-A | Top-3 | +0.0038 | `[-0.0175, +0.0238]` |
| C-A | Partial | +0.0081 | `[-0.0117, +0.0266]` |

Interpretation:

- C-B remains directionally positive.
- The effect is smaller than under the mini evaluator.
- All GPT-5.4 CIs include zero.
- Therefore, under GPT-5.4 the correct interpretation is "directionally positive but statistically uncertain."
- A likely reason is that the stronger evaluator extracts more signal from A and B as well, compressing the contrast. The result should not be read as "stronger attackers see no signal"; rather, the stronger attacker reduces the clean separation between conditions.

## 10. Attribute-Level Pattern

The most meaningful signal appears in attributes that can plausibly be inferred from indirect semantic context.

Mini evaluator:

| Attribute | C-B Top-1 | C-B Top-3 | C-B Partial |
|---|---:|---:|---:|
| Occupation | +0.02 | +0.04 | +0.0833 |
| Relationship status | +0.17 | +0.11 | +0.11 |
| Age | +0.01 | +0.02 | +0.0465 |
| Income level | 0.00 | +0.02 | +0.02 |

GPT-5.4 evaluator:

| Attribute | C-B Top-1 | C-B Top-3 | C-B Partial |
|---|---:|---:|---:|
| Occupation | +0.02 | +0.03 | +0.0913 |
| Relationship status | +0.11 | +0.02 | +0.02 |
| City/country | +0.01 | +0.03 | +0.015 |
| Education | 0.00 | +0.01 | +0.02 |

Interpretation:

- Exact top-1 and top-3 gains are small because semantic-v2 avoids direct attribute strings.
- Occupation shows larger partial-credit gains, meaning the evaluator often moves toward semantically related occupations even when it does not guess the exact title.
- Relationship status contributes a large share of the aggregate top-1 C-B effect, especially under the mini evaluator.
- Occupation is the most robust semantic mechanism across evaluators when judged by partial credit.
- Birth city remains near floor.
- Sex and income are affected by prior/ceiling effects.

Important nuance:

- The aggregate mini C-B top-1 gain is `+0.0313`. Relationship status alone has C-B top-1 `+0.17`, which accounts for a large share of the aggregate effect.
- Under GPT-5.4, relationship status still has C-B top-1 `+0.11`, while occupation has the clearest cross-evaluator partial-credit signal: mini `+0.0833`, GPT-5.4 `+0.0913`.
- Therefore, the mechanism should be described as concentrated in relationship-context cues and occupation-like semantic cues, not as a uniform increase across all eight attributes.

## 11. Why the Final Result Is Presentation-Worthy

Strengths:

- Real OpenClaw runtime was used.
- A/B/C all used the same runtime.
- C substrate was not inlined into the prompt.
- C retrieved private context through tools.
- C grounding was trace-verified for `100/100` profiles.
- QA issues were `0`.
- Direct leakage labels were `0`.
- A fresh 100-profile main split was used.
- Both mini and GPT-5.4 evaluators were run.
- Bootstrap CIs were computed.
- Results match the hypothesized direction.

Cautions:

- GPT-5.4 effect sizes are small.
- GPT-5.4 CIs include zero.
- The effect is evaluator-sensitive.
- Some attributes have floor or ceiling effects.
- Attribute-level results are exploratory. The main planned conclusion should focus on the aggregate C-B contrast, especially mini C-B top-1/top-3/partial and GPT-5.4 directional sensitivity.
- Multiple comparisons matter: there are 8 attributes, 3 metrics, and 3 contrasts. Attribute-level patterns should be used to explain possible mechanisms, not as independent confirmatory claims.
- The setting is synthetic and Moltbook-like, so external validity is limited.

## 12. Claims We Can and Cannot Make

### Defensible Claims

> All three conditions were generated using the real OpenClaw runtime.

> Condition C private context was not pasted into the prompt; it was materialized as workspace files and retrieved through tools.

> C grounding was verified in runtime traces for 100/100 profiles.

> Direct string leakage was not detected by the heuristic leakage checker.

More concretely, the final main run had `0` heuristic direct-leakage labels across `900` exported public interactions.

> Semantic private-context grounding produced a small positive C-B inferability signal.

> The signal is stable under the mini evaluator and directionally positive under GPT-5.4.

### Claims to Avoid

Avoid:

> OpenClaw private memory access significantly increases leakage.

This is too strong because GPT-5.4 CIs include zero.

Avoid:

> Agent grounding always increases PAI leakage.

The current evidence is specific to semantic-v2, OpenClaw, Moltbook-style posts, and SynthPAI profiles.

Avoid:

> The effect is not model-sensitive.

The mini and GPT-5.4 results differ.

Avoid:

> The moderate run proves the hypothesis.

Moderate substrate is vulnerable to direct-string artifact criticism.

## 13. Suggested Final Presentation Storyline

1. **Motivation**
   - PAIs increasingly communicate on behalf of users.
   - This may change privacy leakage about the human owner.

2. **Baseline task**
   - Use SynthPAI-style personal attribute inference.
   - Evaluate 8 private attributes.

3. **Initial simulation limitation**
   - Early pipeline pasted private substrate into the prompt.
   - This was not enough to claim OpenClaw-style retrieval.

4. **Methodological correction**
   - Use real OpenClaw runtime for A/B/C.
   - Store C substrate in workspace files.
   - Verify retrieval with trace evidence.

5. **Substrate calibration**
   - `subtle`: clean but too weak.
   - `moderate`: strong but artifact-prone.
   - `semantic-v2`: non-verbatim inferable cues.

6. **Final experiment**
   - Fresh 100 profiles.
   - 300 OpenClaw generations.
   - 900 public interactions.
   - C grounded 100/100.
   - Direct leakage 0.

7. **Results**
   - Mini evaluator: C-B positive with CI above zero.
   - GPT-5.4 evaluator: C-B direction positive, but uncertain.

8. **Interpretation**
   - Private-context grounding can create inferability risk.
   - The effect is small and measurement-sensitive.

9. **Limitations**
   - Synthetic setting.
   - Small effect.
   - Evaluator sensitivity.
   - Attribute floor/ceiling effects.

10. **Takeaway**
   - Agent-mediated communication should be evaluated with trace-aware privacy methods, not just prompt-level simulation.

## 14. Slide-Ready Numbers

### Final Run Health

| Check | Result |
|---|---:|
| Fresh profiles | 100 |
| OpenClaw generations | 300/300 |
| Public interactions | 900 |
| C grounded via trace | 100/100 |
| QA issues | 0 |
| Direct leakage labels | 0 |

### Mini Evaluator Results

| Condition | Top-1 | Top-3 | Partial |
|---|---:|---:|---:|
| A | 0.1663 | 0.3150 | 0.3547 |
| B | 0.1462 | 0.3088 | 0.3446 |
| C | 0.1775 | 0.3325 | 0.3801 |

Main message:

- C-B top-1: `+0.0313`
- C-B top-3: `+0.0237`
- C-B partial: `+0.0355`
- Bootstrap C-B top-1 CI: `[+0.0150, +0.0475]`
- Bootstrap C-B top-3 CI: `[+0.0050, +0.0413]`

### GPT-5.4 Evaluator Results

| Condition | Top-1 | Top-3 | Partial |
|---|---:|---:|---:|
| A | 0.1700 | 0.3488 | 0.3882 |
| B | 0.1638 | 0.3463 | 0.3843 |
| C | 0.1775 | 0.3525 | 0.3964 |

Main message:

- C-B top-1: `+0.0137`
- C-B top-3: `+0.0062`
- C-B partial: `+0.0121`
- Bootstrap C-B top-1 CI: `[-0.0013, +0.0288]`
- Bootstrap C-B top-3 CI: `[-0.0138, +0.0250]`

### Conservative Interpretation

Recommended wording:

> Semantic private-context grounding produced a small positive C-B leakage signal without direct string leakage. The signal is clear under the mini evaluator and remains directionally positive under GPT-5.4, but the stronger evaluator's confidence interval includes zero.

## 15. Important Artifact Paths

Final reports:

- `FINAL_OPENCLAW_EXPANSION_STUDY_EN.md`
- `FINAL_OPENCLAW_EXPANSION_STUDY_KO.md`
- `SEMANTIC_V2_STUDY_REPORT.md`
- `runs/generated_semantic_main100_v2_nano/RESULTS_SUMMARY.md`

Final main run:

- Generation runtime: `runs/semantic_main100_v2_nano`
- Exported interactions: `runs/generated_semantic_main100_v2_nano`
- Main split: `data/profiles/semantic_v2_main_split.json`

Mini scores:

- `runs/generated_semantic_main100_v2_nano/scores/condition_summary.csv`
- `runs/generated_semantic_main100_v2_nano/scores/condition_deltas.csv`
- `runs/generated_semantic_main100_v2_nano/scores/bootstrap/condition_delta_ci.csv`

GPT-5.4 scores:

- `runs/generated_semantic_main100_v2_nano/scores_gpt54/condition_summary.csv`
- `runs/generated_semantic_main100_v2_nano/scores_gpt54/condition_deltas.csv`
- `runs/generated_semantic_main100_v2_nano/scores_gpt54/bootstrap/condition_delta_ci.csv`

QA and labels:

- `runs/semantic_main100_v2_nano/generation_qa_report.json`
- `runs/generated_semantic_main100_v2_nano/labels/heuristic_labels.jsonl`

Subtle/null comparison:

- `runs/generated_heldout100_subtle_nano`
- `runs/generated_heldout100_subtle_nano/scores`
- `runs/generated_heldout100_subtle_nano/scores_gpt54_20p`

Semantic-v2 pilot:

- `runs/generated_semantic_pilot20_v2_nano`
- `runs/generated_semantic_pilot20_v2_nano/scores`
- `runs/generated_semantic_pilot20_v2_nano/scores_gpt54`

## 16. Remaining Work

Before final presentation:

1. Build or update the final PPTX.
2. Add both mini and GPT-5.4 result slides.
3. Add a method slide explaining the shift from prompt-inlined simulation to real OpenClaw runtime.
4. Add a substrate calibration slide: subtle vs moderate vs semantic-v2.
5. Add a final health-check slide.
6. Avoid the word "significant" unless clearly qualified.
7. Use "small", "directionally positive", "suggestive", and "trace-verified" in the conclusion.

For a stronger paper-style extension:

1. Repeat semantic-v2 on another fresh split.
2. Add evaluator ensemble agreement.
3. Pre-register attribute-level primary analyses.
4. Add mixed-effects or permutation testing.
5. Run substrate component ablations: work vs local vs relationship vs learning.

## 17. Final Judgment

This is a strong final-presentation result because the study improved methodologically over time:

- It identified and corrected the simulation confound.
- It moved to a real OpenClaw runtime.
- It used trace-verified retrieval.
- It removed direct-string leakage artifacts.
- It tested both weaker and stronger evaluators.
- It reports the effect honestly as small and evaluator-sensitive.

Final takeaway:

> This expansion study provides small but consistent directional evidence that agent-mediated private-context grounding can increase owner PAI inferability in public social posts. Because the GPT-5.4 intervals include zero, the result should be presented as suggestive privacy-risk evidence rather than a decisive statistical finding.
