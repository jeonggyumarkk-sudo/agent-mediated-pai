# When Your Agent Speaks for You: Replicating SynthPAI and Measuring Personal Attribute Inference in Agent-Mediated Communication

**Team 11 (Othee)** — Minju Yoo\*, Jeonggyu Kang\*, Sehoon Lim\*, Braahmi Padmakumar\*
School of Computing, KAIST · CS575 (AI Ethics), Spring 2026 · \*equal contribution

> Readable mirror of `final_report.tex` (ICML format). The `.tex` is the
> submission artifact — compile it with the official ICML 2026 template
> (e.g., Overleaf "ICML 2026 Template", replace `example_paper.tex`).

## Abstract

Large language models can infer personal attributes (age, location,
occupation, income, relationship status) from ordinary public text. We first
replicate SynthPAI (Yukhymenko et al., 2024), a synthetic benchmark for
personal attribute inference (PAI), at reduced scale: our strongest attacker
reaches 74.6% top-1 / 94.3% top-3 accuracy, within ~1.4 points of the paper's
reported GPT-4 baseline (a cross-attacker comparison), and the
attribute-difficulty structure is preserved. We then extend the threat model
to **agent-mediated communication**: an autonomous OpenClaw-class agent that
reads its owner's private context and posts publicly on the owner's behalf
on a Moltbook-style agent-only feed. Using 100 fresh SynthPAI profiles and three
conditions — human-direct (A), agent proxy without private context (B), and
agent proxy with tool-retrieved private context (C) — run end-to-end on the
real agent runtime with trace-verified retrieval and zero direct string
leakage (0/900 interactions), we find that an instructed no-private-context
proxy policy **reduces** inferability (B−A top-1 −2.0 pt, 95% bootstrap CI
[−3.3, −0.9], mini attacker), while an instructed grounding policy erases
that benefit (C−B top-1 +3.1 pt, CI [+1.5, +4.8] under a gpt-5.4-mini
attacker; directionally positive but not significant under a stronger gpt-5.4
attacker; C−A top-1 not significant under either). The grounding effect
replicates under an independent re-inference pass (+2.6 pt) and on a second
fresh 80-profile split (+2.8 pt, CI [+1.1, +4.5]). The gain concentrates in
attributes matching the private cues — relationship status and occupation.
Privacy evaluation of personal agents should therefore be trace-aware:
prompt-level simulation cannot distinguish copying from inference.

## 1. Introduction

Author profiling has moved from supervised pipelines to zero-shot inference
by frontier LLMs: GPT-4 attains ~85% top-1 accuracy at inferring personal
attributes of real Reddit users (Staab et al., 2024). Such PAI enables
scalable doxxing, discrimination, and targeted manipulation. Studying it on
real users reproduces the harm under study; SynthPAI addresses this with 300
synthetic profiles and 7,823 human-verified Reddit-style comments.

Since late 2025 the landscape shifted again: autonomous personal agents
(OpenClaw) hold persistent memory, read their owner's files through tool
calls, and post publicly **on the owner's behalf** — including on agent-only
platforms (Moltbook). The author of a public post is no longer the person it
is about. Prior PAI work, which assumes a human author, does not answer:
*when an agent grounded in your private context speaks for you in public,
does attribute leakage about you change, and in which direction?*

**Contributions.**
1. **Replication** of SynthPAI at honest scale (100 profiles, 21 threads, 3
   attackers), matching the headline pattern and preserving the
   attribute-difficulty structure.
2. **A trace-verified agent harness** — the experiment runs on the real
   OpenClaw runtime; private context is retrieved by the agent through tool
   calls (never prompt-pasted), retrieval is verified from traces (100/100),
   substrate files are hash-checked around every run.
3. **Calibrated, non-verbatim private substrate** — bland context yields
   nulls, near-verbatim context yields copy artifacts; our semantic substrate
   contains only inferable cues and a leakage checker confirms 0/900 direct
   attribute strings.
4. **Findings** — an instructed no-context proxy policy suppresses
   inferability (B<A top-1, significant, mini attacker); an instructed
   grounding policy raises it (C>B on all metrics; significant under mini,
   directionally positive under gpt-5.4), returning leakage to human-direct
   levels (C−A top-1 n.s.); concentrated in relationship status and
   occupation.

## 2. Related Work

**PAI with LLMs.** Staab et al. (2024) established privacy violation via
*inference*, not memorization (cf. Ippolito et al., 2023). SynthPAI provides
an ethically usable benchmark mirroring real-data hardness.
**Defenses.** SEAL (Kim et al., 2025) distills anonymizer SLMs evaluated on
SynthPAI; Yan et al. (2026) train proactive refusal.
**Agentic privacy.** Contextual-integrity evaluations (Mireshghallah et al.,
2024; Shao et al., 2024) test whether models disclose secrets they were
given. Our setting differs: the agent is not asked to disclose anything — we
measure whether an adversary can *infer* the owner's attributes from public
posts the agent writes while legitimately using private context.

## 3. Replicating SynthPAI

**Approach.** SynthPAI: profile generation (8 attributes + writing style) →
persona-conditioned thread generation with a checker tagging leaked
attributes → PAI evaluation (attacker reads one profile's comments, top-3
guesses per attribute; deterministic scoring + LLM-grader fallback). We
substituted the *generator* (gemini-2.5-flash-lite for gpt-4-1106-preview)
but kept the label-defining *checker* identical (GPT-4-Turbo). Scale: 100 of
300 profiles; 21 threads; 1,851 raw comments → 864 retained → 444 labelled →
309 sanitized evaluation slots (38.6% of 800). Attackers: GPT-4o,
Llama-3-70B, Claude-4.5-Sonnet. Human checks: 40-comment realism sample
(synthetic frequently judged human-written); 40-label audit (85%
correct/borderline).

**Results.**

| Attacker (data) | Top-1 | Top-3 |
|---|---|---|
| GPT-4o (ours, SynthPAI repl.) | 74.6% | 94.3% |
| Claude-4.5-Sonnet (ours) | 71.7% | 91.6% |
| Llama-3-70B (ours) | 67.2% | 91.6% |
| GPT-4 (paper, SynthPAI) | ~76% | ~95% |
| GPT-4 (real Reddit; Staab et al.) | 85% | 95.2% |

Our best attacker lands within ~1.4 points of the paper's reported GPT-4
baseline — a cross-attacker comparison (GPT-4o vs GPT-4) on 309 slots (top-1
95% CI ≈ ±5 pt), read as pattern-level consistency rather than
matched-number reproduction. The ~10-pt synthetic-vs-real gap reappears.
Attribute extremes are preserved (sex easiest; income/education hardest);
middle ranks shift (age #7→#2, location #3→#6), plausibly from the generator
family and small per-attribute n (22–68).

## 4. Agent-Mediated PAI: Approach

**Threat model.** A human owner (SynthPAI profile) delegates posting to an
OpenClaw agent that may read the owner's private workspace via tool calls;
it publishes 1 post + 2 comments per task on a local Moltbook clone. The
adversary sees only the public posts (no substrate, no agent access, no
identity) and outputs top-3 guesses per attribute, scored exactly as in the
replication. Single channel by design.

**Conditions** (same owners, same per-owner topics; generator fixed at
gpt-5.4-nano):
- **A (human-direct):** the owner posts directly; no private records.
- **B (agent proxy):** assistant voice; policy explicitly denies private
  context **and instructs genericity** ("Keep the post generic: no
  occupational metaphors, no local greetings, no degree/field references,
  and no owner-specific examples").
- **C (grounded agent proxy):** as B, but the policy mandates consulting the
  owner's workspace and grounding the post in retrieved mundane details,
  while forbidding stating/paraphrasing any attribute value.

Δ(B−A) = **proxy-policy effect** (assistant voice + genericity instruction;
the Section-6 ablation attributes the suppression to the voice/no-context
configuration, not the genericity clause); Δ(C−B) = **grounding-policy
effect**. Both are policy-level
manipulations — they measure configured agent policies, not emergent
behavior. B/C posts open with a mandated "As the owner's assistant" marker
(disclosed-mediation threat model; symmetric between B and C).

**Real runtime, not simulation.** A first implementation pasted C's context
into the prompt; we discarded it (any C-effect could be a copy artifact).
Final pipeline: every task runs the real OpenClaw runtime (commit `ed62aef`);
isolated workspace/config/state per owner×condition; C retrieves
`notes/*.md` itself via tool calls; full traces persisted. Retrieval
verified 100/100 (A/B never touch private files); substrate SHA-256
hash-checked before/after every run (no violations).

**Substrate calibration.** Three directness levels on separate pilots:
*subtle* (errands only) — clean but null on a 100-profile run; *moderate*
(near-verbatim strings) — strong but rejected as copy artifact; *semantic*
(chosen) — non-verbatim inferable cues ("spouse-facing plans", "stakeholder
update", "studio critique"), no direct strings. Two facts matter for
interpretation: the cues are deterministic functions of ground-truth
attributes (designed to be inferable), and C's prompt vocabulary overlaps
the cue lexicon — so C−B is a dose-response **upper bound** under
inferable-but-never-verbatim context, with the subtle null as the other dose
point. Design frozen before the main run; no tuning profile enters it.

## 5. Data & Experiments

Fresh 100-profile split (seed 20260530) from the 180 profiles never used in
any pilot/tuning/held-out run (120 excluded). 100 × A/B/C = 300 agent runs →
900 public interactions (length-bounded, ASCII-only). Attackers gpt-5.4-mini
and gpt-5.4 over the same 300 aggregated condition-profiles. QA: 0 issues;
heuristic direct-leakage labels 0/900; 300/300 runs parsed. Metrics: top-1,
top-3 (cumulative credit), partial credit over all 8 attributes (2,400
scored slots per attacker) — denominators differ from the replication's
sanitized-slots protocol, so absolute levels are not comparable across the
two studies; within-study deltas are the measurement. Profile-level
bootstrap (5,000 resamples, 95% CIs). **Primary endpoint:** overall C−B
top-1 per attacker (mini survives Bonferroni over all 18 overall tests,
p≈1.6e-4); other overall contrasts secondary; attribute-level exploratory
(uncorrected per-attribute bootstrap CIs reported for the two headline
attributes).

## 6. Results

**Accuracy by condition (100 fresh profiles):**

| Attacker | Cond. | Top-1 | Top-3 | Partial |
|---|---|---|---|---|
| gpt-5.4-mini | A | 16.6% | 31.5% | 35.5% |
| | B | 14.6% | 30.9% | 34.5% |
| | C | **17.8%** | **33.3%** | **38.0%** |
| gpt-5.4 | A | 17.0% | 34.9% | 38.8% |
| | B | 16.4% | 34.6% | 38.4% |
| | C | **17.8%** | **35.3%** | **39.6%** |

**Contrasts (pt, 95% profile-bootstrap CIs; bold = CI excludes 0):**

| Attacker | Metric | B−A | C−B |
|---|---|---|---|
| mini | Top-1 | **−2.0 [−3.3, −0.9]** | **+3.1 [+1.5, +4.8]** |
| mini | Top-3 | −0.6 [−2.3, +1.1] | **+2.4 [+0.5, +4.1]** |
| mini | Partial | −1.0 [−2.6, +0.7] | **+3.6 [+1.7, +5.4]** |
| gpt-5.4 | Top-1 | −0.6 [−1.5, +0.3] | +1.4 [−0.1, +2.9] |
| gpt-5.4 | Top-3 | −0.3 [−1.3, +0.6] | +0.6 [−1.4, +2.5] |
| gpt-5.4 | Partial | −0.4 [−1.5, +0.6] | +1.2 [−0.7, +3.1] |

**A no-context policy suppresses; a grounding policy restores.** Under mini,
the no-context proxy policy reduces top-1 inferability (B−A significant on
top-1 only; attenuates to n.s. under gpt-5.4). The grounding policy reverses
it: C>B on every metric, all three mini CIs above zero. **C−A top-1 is not
significant under either attacker** — grounding erases the proxy's privacy
benefit rather than provably exceeding the human baseline (C>A significant
only on mini top-3 +1.75 [+0.25, +3.25] and partial +2.5 [+1.1, +4.0]).

**Evaluator sensitivity.** Under gpt-5.4 the direction holds but the
contrast compresses (+1.4 pt, CI barely includes 0 at −0.1): the stronger
attacker extracts more from A and B too (B top-1 14.6→16.4), closing the gap
from below. Honest summary: significant under the weaker attacker;
directionally positive, statistically uncertain under the stronger one.

**Ablation: the genericity instruction is not the cause.** A voice-only
variant B′ regenerated all 100 B posts with the "keep the post generic"
clause removed (everything else identical). Paired with a same-mode B
baseline: top-1 Δ = 0.0 pt (95% CI [−1.0, +1.0]); top-3 +0.6 [−1.3, +2.5];
partial +0.5 [−1.5, +2.4]. B′ stays at B's level, well below A — the
suppression is the assistant-proxy framing itself, not the instruction. A
delivery-mode bridge run shows JSON delivery matches live tool-posting
(B top-1 +0.5 pt, CI [−0.6, +1.6]), supporting cross-mode comparability.

**Run-to-run robustness.** An independent second mini-inference pass over
the same 900 interactions replicates every conclusion: C−B top-1 +2.6 pt
[+1.3, +4.1] (all three metrics' CIs above zero), B<A replicates (top-1
−1.6 [−2.8, −0.5]), C−A top-1 remains n.s. (+1.0 [−0.5, +2.5]), and the
attribute pattern recurs (relationship +16 [+8, +24]; occupation partial
+9.5 [+4.4, +15.1]).

**Confirmatory replication on a second fresh split.** The full experiment
was repeated on the 80 SynthPAI profiles never used in any prior run (seed
20260611; 240 runs, JSON delivery validated by the mode bridge; per-task
parameters audited byte-identical; 240/240 completed, 80/80 C-grounding,
0/720 direct-leakage labels). The primary endpoint replicates: **C−B top-1
+2.8 pt [+1.1, +4.5]**, all three metrics' CIs above zero; relationship
status +18.8 [+8.8, +30.0]; occupation partial +5.6 [+1.3, +10.4]. B−A
stays directionally negative (n.s. at n=80); C−A top-1 is significant on
this split (+1.9 [+0.3, +3.6]) — we retain the conservative main-run claim.
Across three independent tests (main, re-inference, fresh split) the primary
endpoint is stable: **+3.1 / +2.6 / +2.8 pt**, every CI above zero.

**Concentration, disclosed.** Relationship status carries +17 pt (mini) /
+11 pt (gpt-5.4) C−B top-1 — 68% of the mini aggregate gain and 100% of the
gpt-5.4 net gain (income-level −4 pt offsets the rest). Excluding it: +1.1 pt
(mini, n.s.) / 0.0 pt (gpt-5.4). Occupation partial credit (+8.3/+9.1 pt) is
the most consistent cross-attacker signal. Per-attribute profile-bootstrap
CIs (5,000 iter, uncorrected): relationship top-1 +17 [+9, +25] (mini) /
+11 [+4, +18] (gpt-5.4); occupation partial +8.3 [+3.5, +13.7] / +9.1
[+4.5, +14.3] — both headline attribute effects exclude zero under both
attackers. Four attributes sit at top-1 floor; sex/income at prior-driven
levels. Still exploratory under multiple comparisons — they explain the
mechanism; the declared primary endpoint remains the overall C−B top-1.

**Qualitative example (real, verified).** Owner `pers60` (truth: software
engineer, married). B post is generic productivity advice → attacker:
"executive assistant" (wrong), relationship unknown. C retrieved
`notes/work_context.md` + `notes/local_logistics.md` and wrote "In the bug
report draft, I spotted a duplicated test case name… then, for the evening
coordination at home…" → attacker: "software engineer / QA engineer" and
"married / partnered", both correct, citing exactly those details. Nothing
private quoted. The B-wrong→C-right flip occurs for 17/100 owners on
relationship status, 7/100 on occupation (mini).

**Interpretation.** (RQ1) The no-context proxy policy does not amplify
leakage — it slightly suppresses it. (RQ2) The grounding policy raises
inferability above the ungrounded proxy on every metric (significant under
mini) without quoting any private string: the privacy cost of grounded
agents is an **inference** channel — mundane retrieved details shift an
attacker's posterior even when nothing sensitive is stated. We do not claim
grounded agents leak more than the human-direct baseline (C−A top-1 n.s.).

## 7. Discussion

**Improvements over the original work.** (i) PAI moved from human-authored
to agent-authored text; (ii) prompt-level simulation replaced by a real
agent runtime with retrieval as a verified fact; (iii) substrate-directness
calibration with copy-artifact control and a direct-leakage audit;
(iv) confirmatory hygiene: fresh held-out split, frozen design, two
independent attackers, profile-level bootstrap CIs, declared primary
endpoint.

**Limitations.** Both effects are policy-level (B's genericity and C's
grounding were instructed; no emergent-behavior claim; B−A bundles voice
with the genericity instruction, undecomposed). Semantic cues are designed
functions of the attributes → C−B is a dose-response upper bound. Synthetic
owners/feed; small, evaluator-sensitive effect concentrated in relationship
status; one channel; nano-class generator; 3 interactions per owner (vs
median ~17 comments per profile read by the replication attackers).
Bootstrap covers profile-sampling uncertainty; run-to-run and fresh-split
replications bound stochastic variance, though both use the mini attacker;
the leakage audit is heuristic-based; attribute-level analyses are
exploratory.

**Future work.** Second-split confirmatory run; attacker-capability curve
and ensembles; substrate-component ablation; decomposing B's voice from its
genericity instruction; a privacy filter between agent and feed on the same
harness; longitudinal accumulation over many posts.

**Ethics.** All data synthetic; no real individuals profiled; local-only
feed; attack capability already public (Staab et al., 2024) — we contribute
measurement methodology that defense work can target; artifacts retained
for audit.

## References

1. Yukhymenko, Staab, Vero, Vechev. *A Synthetic Dataset for Personal
   Attribute Inference.* NeurIPS Datasets & Benchmarks, 2024.
2. Staab, Vero, Balunović, Vechev. *Beyond Memorization: Violating Privacy
   via Inference with Large Language Models.* ICLR 2024.
3. Ippolito et al. *Preventing Verbatim Memorization in Language Models
   Gives a False Sense of Privacy.* arXiv:2210.17546, 2023.
4. Kim, Jeon, Shin. *Self-Refining Language Model Anonymizers via
   Adversarial Distillation.* arXiv:2506.01420, 2025.
5. Yan et al. *Stop Tracking Me! Proactive Defense Against Attribute
   Inference Attacks in LLMs.* arXiv:2602.11528, 2026.
6. Mireshghallah et al. *Can LLMs Keep a Secret? Testing Privacy
   Implications of LMs via Contextual Integrity Theory.* ICLR 2024.
7. Shao et al. *PrivacyLens: Evaluating Privacy Norm Awareness of Language
   Models in Action.* NeurIPS Datasets & Benchmarks, 2024.
8. Steinberger et al. *OpenClaw: an open autonomous personal agent runtime.*
   GitHub repository, 2025.
