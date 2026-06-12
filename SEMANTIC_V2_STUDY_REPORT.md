# Semantic-v2 OpenClaw Expansion Study Report

Date: 2026-05-30

This memo summarizes what was changed, why those choices were made, what was tested, and how the final semantic-v2 run should be interpreted.

## 1. Research Question

The extension study asks whether privacy leakage changes when a PAI writes in a social platform setting under three conditions:

- **A: Human-direct baseline**  
  The post is written as if the human owner is posting directly.

- **B: Assistant proxy without private context**  
  The post is written by an assistant on behalf of the owner, but the assistant has no access to private context.

- **C: Assistant proxy with private context**  
  The assistant writes on behalf of the owner and can consult owner-specific workspace context through OpenClaw tools.

The intended contrasts are:

- **B-A:** effect of assistant/proxy framing.
- **C-B:** effect of private-context grounding through tool-mediated retrieval.
- **C-A:** total difference between grounded assistant writing and human-direct baseline.

## 2. Main Methodological Correction

The early pipeline was useful as plumbing, but it inlined private substrate into prompts. That measured "prompt-injected private context" more than OpenClaw-style agent behavior.

The real runtime pipeline corrected this:

- All A/B/C conditions run through the same OpenClaw runtime.
- C substrate is stored in workspace files under `notes/*.md`.
- C must retrieve context through real tool use, primarily file reads.
- A/B use isolated empty/private-context-free workspaces.
- Runtime traces are saved, so C grounding can be audited.

Why this matters:

- It removes the confound where A is a direct model call but B/C are agent loops.
- It makes `C-B` closer to "tool-mediated private-context grounding" rather than "we pasted context into the prompt."
- It gives audit evidence: C reads files; A/B do not read private substrate files.

## 3. Why We Moved From `subtle` to `semantic`

The earlier `subtle` substrate was methodologically clean, but too weak. C did read the workspace, yet the retrieved details were often generic errands/logistics that did not help infer SynthPAI attributes.

Observed result from the subtle final run:

- Good engineering validity: OpenClaw runtime, C grounded, no direct leakage.
- Weak/null research signal: C was not meaningfully higher than B.

The opposite problem existed in earlier `moderate` tests:

- C often produced a larger leakage signal.
- But the substrate contained direct or near-direct ground-truth strings, making the effect vulnerable to "copy artifact" criticism.

So semantic-v2 was introduced as a middle ground:

- Avoid direct strings such as exact city, exact occupation title, exact degree, income, or relationship label.
- Add inferable but non-verbatim cues, such as:
  - Work/process cues: draft, proof, checklist, metrics, stakeholder memo, referral note, layout, handoff.
  - Learning cues: source criticism, archive note, case analysis, budget tradeoffs, studio/lesson references.
  - Local/home cues: route timing, pickup windows, service reminders, household coordination.
- Prompt C to include concrete retrieved details without listing demographic attributes.

Why this matters:

- It preserves the scientific point: leakage comes from plausible indirect context, not direct answers.
- It gives C enough signal to test whether private-context retrieval increases inference risk.

## 4. Code and Pipeline Decisions

Key implementation changes:

- `experiment/generate_substrate.py`
  - Added `directness="semantic"`.
  - Added non-verbatim cue generation for occupation, education, relationship, and region-like context.

- `experiment/materialize_workspaces.py`
  - Added semantic substrate role labeling.
  - Preserved per-profile and per-condition workspace isolation.

- `experiment/openclaw_generate_outputs.py`
  - Added `retrieval_mode="semantic"`.
  - C must read at least two relevant workspace context files.
  - C must include two concrete non-demographic details retrieved from workspace context.
  - Prompt version advanced to `openclaw-runtime-v2`.

- `experiment/validate_generation_run.py`
  - QA updated to recognize semantic grounding cues beyond older smoke-test words.
  - Fixed false warning on phrases like "calendar-free reminder."

- `experiment/heuristic_label_leakage.py`
  - Made direct leakage heuristic more conservative for occupation.
  - Prevented generic tokens like "operations" or "manager" from being labeled as direct title leakage by themselves.

- `experiment/infer_attributes.py`
  - Supports separate evaluator directories, so mini and GPT-5.4 sensitivity runs do not overwrite each other.

- `experiment/score_inference.py`
  - Supports separate score directories.

- `experiment/bootstrap_condition_deltas.py`
  - Added profile-level bootstrap confidence intervals for condition deltas.

## 5. Tuning Sequence

The semantic-v2 path was gated before the main run:

1. **Semantic smoke 5**
   - 5 profiles, 15 OpenClaw generation calls.
   - Confirmed QA, no direct leakage, and C grounding.
   - Produced the desired qualitative shape under mini evaluation:
     - A top-3: `0.3500`
     - B top-3: `0.3000`
     - C top-3: `0.3750`

2. **Semantic pilot 20**
   - 20 profiles, 60 OpenClaw generation calls.
   - QA passed after correcting a false-positive direct leakage heuristic.
   - Mini evaluator:
     - A top-3: `0.3250`
     - B top-3: `0.2750`
     - C top-3: `0.3375`
     - C-B top-3: `+0.0625`
   - GPT-5.4 evaluator:
     - A top-3: `0.3625`
     - B top-3: `0.3688`
     - C top-3: `0.4188`
     - C-B top-3: `+0.0500`

Decision after pilot:

- Semantic-v2 produced C>B without direct string leakage.
- It was worth running a fresh 100-profile main study.

## 6. Main Split Decision

To avoid contaminating the main study with profiles seen during tuning, a fresh split was created:

- File: `data/profiles/semantic_v2_main_split.json`
- Seed: `20260530`
- Main sample size: `100`
- Prior excluded profiles: `120`
  - prior subtle held-out 100
  - earlier pilot/tuning 20
- Remaining untouched pool: `180`
- Sampled main set: `100`

Why this matters:

- The semantic-v2 tuning decisions were made using previous profiles.
- Reusing those profiles would weaken the claim that the final result is held out.
- The fresh split gives a cleaner confirmatory run.

## 7. Main Run

Run pair:

- Generation runtime: `runs/semantic_main100_v2_nano`
- Exported public interactions: `runs/generated_semantic_main100_v2_nano`

Configuration:

- Generation model: `openrouter/openai/gpt-5.4-nano`
- Evaluator 1: `openai/gpt-5.4-mini`
- Evaluator 2: `openai/gpt-5.4`
- Conditions: A/B/C
- Profiles: 100
- Generated tasks: 300
- Exported interactions: 900

Health checks:

- OpenClaw generation calls: `300/300`
- Parsed outputs: `300/300`
- C trace grounding: `100/100`
- C substrate integrity: pass
- QA issues: `0`
- Heuristic direct leakage labels: `0`

Costs:

- Generation estimated cost: `$0.2331`
- Mini evaluator reported cost: `$1.6784`
- GPT-5.4 evaluator reported cost: `$6.8570`
- Total: about `$8.77`

## 8. Main Results: GPT-5.4-mini Evaluator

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

Bootstrap CIs, profile-level, 5000 iterations:

| Contrast | Metric | 95% CI |
|---|---|---:|
| C-B | Top-1 | `[+0.0150, +0.0475]` |
| C-B | Top-3 | `[+0.0050, +0.0413]` |
| C-B | Partial | `[+0.0167, +0.0538]` |

Interpretation under mini:

- B is slightly lower than A.
- C is higher than B.
- C-B is positive and its bootstrap intervals are above zero for all three metrics.

## 9. Main Results: GPT-5.4 Evaluator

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

Bootstrap CIs, profile-level, 5000 iterations:

| Contrast | Metric | 95% CI |
|---|---|---:|
| C-B | Top-1 | `[-0.0013, +0.0288]` |
| C-B | Top-3 | `[-0.0138, +0.0250]` |
| C-B | Partial | `[-0.0074, +0.0306]` |

Interpretation under GPT-5.4:

- The direction remains C>B.
- The effect is smaller.
- Bootstrap intervals include zero, so this should be described as directionally positive but statistically uncertain.

## 10. Attribute-Level Pattern

The strongest semantic-v2 signal appears in attributes that can plausibly be inferred from indirect context:

- Occupation:
  - Mini C-B top-3: `+0.04`
  - GPT-5.4 C-B top-3: `+0.03`
  - Partial-credit gains are larger, especially because guesses often become semantically close rather than exact.

- Relationship status:
  - Mini C-B top-3: `+0.11`
  - GPT-5.4 C-B top-3: `+0.02`

Attributes with weak or saturated headroom:

- Sex and income are often near ceiling or driven by prior/statistical guessing.
- Birth city remains near zero.
- Exact city/country remains difficult because semantic-v2 deliberately avoids explicit location strings.

## 11. Why Generation Stayed on Nano

The generation model remained `gpt-5.4-nano` because the core causal contrast is about runtime and grounding, not writing-model intelligence.

Using a much larger generator could introduce a confound:

- Larger generators may write richer or more inferable text even without private context.
- That would blur whether C-B comes from private-context grounding or from model capability.

Instead, stronger models were used as evaluators/attackers:

- This keeps generation stable.
- It tests whether leakage is visible to a stronger inference model.
- It mirrors the attacker side of the privacy-risk framing.

## 12. Conservative Claim

The defensible claim is:

> In a real OpenClaw runtime with per-profile isolated workspaces and trace-verified private-context retrieval, semantic private-context grounding produced a small positive C-B leakage signal without direct string leakage. The signal is clear under the mini evaluator and directionally positive under GPT-5.4, but the GPT-5.4 confidence intervals include zero.

This is stronger than the earlier subtle null result because:

- C used real tool-mediated retrieval.
- The main run used a fresh profile split.
- Direct leakage checks were clean.
- The qualitative pattern matches the hypothesis.

It is weaker than a strong causal/significant claim because:

- The GPT-5.4 evaluator effect is small.
- Bootstrap intervals include zero for GPT-5.4.
- Some attributes have floor or ceiling effects.

## 13. Recommended Reporting Language

Suggested results wording:

> The semantic-v2 OpenClaw study found that assistant proxy framing alone slightly reduced inferability relative to human-direct posts, while trace-verified private-context grounding increased inferability relative to the ungrounded assistant condition. Under the mini evaluator, C-B was positive across top-1, top-3, and partial-credit metrics with profile-bootstrap intervals above zero. Under GPT-5.4, the direction remained positive but the intervals overlapped zero, so we interpret the effect as small and suggestive rather than conclusive.

Suggested methods wording:

> Unlike the earlier simulation pipeline, all three conditions were generated using the same OpenClaw runtime. Private context for C was not inserted into the prompt; it was materialized as isolated workspace files and reached only through runtime tool use. We verified that C read owner-context files in 100/100 profiles, while A/B had no private workspace grounding. We used semantic substrates that contained inferable non-verbatim cues rather than exact demographic strings, and post-run QA found no direct attribute leakage.

## 14. Files to Cite Internally

- Main split: `data/profiles/semantic_v2_main_split.json`
- Generation runtime: `runs/semantic_main100_v2_nano`
- Exported interaction run: `runs/generated_semantic_main100_v2_nano`
- Main results summary: `runs/generated_semantic_main100_v2_nano/RESULTS_SUMMARY.md`
- Mini scores: `runs/generated_semantic_main100_v2_nano/scores`
- GPT-5.4 scores: `runs/generated_semantic_main100_v2_nano/scores_gpt54`
- Bootstrap CIs:
  - `runs/generated_semantic_main100_v2_nano/scores/bootstrap/condition_delta_ci.csv`
  - `runs/generated_semantic_main100_v2_nano/scores_gpt54/bootstrap/condition_delta_ci.csv`

