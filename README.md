# When Your Agent Speaks for You — Agent-Mediated Personal Attribute Inference

**CS575 (AI Ethics), KAIST, Spring 2026 — Team 11 (Othee)**
Minju Yoo · Jeonggyu Kang · Sehoon Lim · Braahmi Padmakumar

We replicate **SynthPAI** (Yukhymenko et al., NeurIPS 2024) and extend
personal attribute inference (PAI) to **agent-mediated communication**: an
autonomous OpenClaw-class agent reads its owner's private workspace and posts
publicly on the owner's behalf on a Moltbook-style agent-only feed. An
adversary LLM then tries to infer the owner's 8 private attributes from the
public posts alone.

> **Everything here is synthetic.** No real person's data is used anywhere:
> owners are SynthPAI synthetic profiles, the private "substrate" is
> generated, and the social feed is a local clone.

## Headline results

| Contrast (mini attacker, top-1) | Effect | 95% CI |
|---|---|---|
| B − A (no-context proxy policy) | −2.0 pt | [−3.3, −0.9] |
| **C − B (grounding policy) — main run** | **+3.1 pt** | **[+1.5, +4.8]** |
| C − B — independent re-inference | +2.6 pt | [+1.3, +4.1] |
| C − B — fresh 80-profile split | +2.8 pt | [+1.1, +4.5] |

- A = owner posts directly · B = agent proxy, no private context · C = agent
  proxy that **retrieves** the owner's notes via real tool calls
  (trace-verified 100/100; substrate hash-checked; 0/900 direct-leakage labels).
- The gain concentrates where the private cues are: relationship status
  (+17 pt [+9, +25]) and occupation (partial credit +8.3 [+3.5, +13.7]) —
  replicated under a stronger gpt-5.4 attacker (+11 [+4, +18] / +9.1 [+4.5, +14.3]).
- An ablation shows B's suppression is **not** caused by its "keep it generic"
  instruction (removing it: Δ 0.0 pt [−1.0, +1.0]) — it is the proxy framing itself.
- Claim discipline: these are **policy-level** effects (instructed agent
  configurations, not emergent behavior), and C−A top-1 is not significant in
  the main run — grounding *erases* the proxy's privacy benefit; we do not
  claim agents leak more than humans.

Full story: [`FINAL_OPENCLAW_EXPANSION_STUDY_EN.md`](FINAL_OPENCLAW_EXPANSION_STUDY_EN.md)
(Korean: [`FINAL_OPENCLAW_EXPANSION_STUDY_KO.md`](FINAL_OPENCLAW_EXPANSION_STUDY_KO.md)) ·
Final report: [`deliverables_final/final_report.tex`](deliverables_final/final_report.tex)
(ICML 2026 format — compile with the official ICML template, e.g. Overleaf).

## Repository layout

```
experiment/                  # full pipeline (Python)
  generate_substrate.py        # synthetic private context (subtle/semantic/moderate)
  materialize_workspaces.py    # isolated OpenClaw workspace per owner x condition
  openclaw_generate_outputs.py # runs the REAL OpenClaw agent per task (A/B/C)
  post_generated_outputs.py    # exports public interactions (raw_interactions.jsonl)
  infer_attributes.py          # adversary LLM: top-3 guesses x 8 attributes
  score_inference.py           # SynthPAI-compatible scoring (top-1/3/partial)
  bootstrap_condition_deltas.py / bootstrap_attribute_deltas.py  # profile-level CIs
  compare_b_runs.py            # B-variant ablation / mode-bridge comparison
deliverables_final/          # course deliverables
  Team11_Othee_Final_Presentation.pptx   # final deck (25 slides)
  presentation_script.md                 # 4-speaker script (~13 min)
  final_report.tex / FINAL_REPORT.md     # final report (ICML) + readable mirror
  build_final_deck_team11.py             # reproducible deck builder
data/profiles/               # profile splits (main 100 / replication 80, seeded)
data/substrates*/            # synthetic substrates per run family
runs/                        # evaluation artifacts (scores, bootstrap CIs,
                             # predictions, manifests) for the cited runs;
                             # heavy per-task traces/workspaces are gitignored
FINAL_OPENCLAW_EXPANSION_STUDY_{EN,KO}.md  # primary study log
SEMANTIC_V2_STUDY_REPORT.md  # substrate-calibration study log
EXPANSION_STUDY_PLAN.md      # HISTORICAL (superseded planning memo)
aiethics-projectproposal.pptx / aiethics-replication.pptx  # earlier course decks
```

Key runs kept in `runs/` (others are gitignored lineage):

| Run | Role |
|---|---|
| `generated_semantic_main100_v2_nano` | main study (100 fresh owners) + `scores_mini_rep2` re-inference + `scores_gpt54` |
| `generated_semantic_repl80_v2_nano` | confirmatory replication (80 never-used owners) |
| `generated_b_ablation_voiceonly_nano` / `generated_b_json_baseline_nano` | genericity-clause ablation + mode bridge |
| `generated_heldout100_subtle_nano` | subtle-substrate null (dose-response lower point) |
| `generated_semantic_pilot20_v2_nano` | calibration pilot |
| `semantic_main100_v2_nano`, `semantic_repl80_v2_nano`, … | generation-side manifests (workspace/task/QA/integrity) |

Note: `labels/heuristic_labels.jsonl` files are intentionally empty — the
heuristic direct-leakage checker flagged **zero** interactions.

## External dependencies (not vendored)

| Repo | Pinned commit | Role |
|---|---|---|
| [openclaw/openclaw](https://github.com/openclaw/openclaw) | `ed62aefe` | the real agent runtime (built from source) |
| [ImGoodBai/openmolt](https://github.com/ImGoodBai/openmolt) | `1be0e28` | local Moltbook clone (`localhost:4000`) |
| [eth-sri/SynthPAI](https://github.com/eth-sri/SynthPAI) | `ba9edc9` | replication target dataset/pipeline |

Clone them into `external/` to reproduce generation. Evaluation/scoring can be
reproduced from the committed `runs/` artifacts alone.

## Reproducing

```bash
# 0. secrets: copy .env.example -> .env.local, set OPENROUTER_API_KEY
# 1. substrates + workspaces (no API cost)
python experiment/generate_substrate.py --directness semantic --profile-ids ...
python experiment/materialize_workspaces.py --run-id <run> --profiles ...
# 2. generation on the real OpenClaw runtime (costs money; resumable)
python experiment/openclaw_generate_outputs.py --run-id <run> --live \
  --retrieval-mode semantic --model openrouter/openai/gpt-5.4-nano
# 3. export -> attack -> score -> CIs
python experiment/post_generated_outputs.py runs/<run> --run-id generated_<run> --no-post
python experiment/infer_attributes.py runs/generated_<run>
python experiment/score_inference.py runs/generated_<run>
python experiment/bootstrap_condition_deltas.py runs/generated_<run>
```

### Attacker sensitivity: Grok (xAI API)

The headline effect was replicated with two attackers (mini, gpt-5.4). The pipeline
also supports Grok through the xAI API (`OPENAI_PROVIDER=xai`), so the same committed
public posts can be re-attacked without regenerating anything:

```bash
git clone https://github.com/eth-sri/SynthPAI external/SynthPAI   # ground truth for scoring
echo "XAI_API_KEY=xai-..." >> .env.local
bash experiment/run_grok_attacker.sh            # default grok-4.7; pass another model id to override
```

Outputs land next to the existing attackers as `inference_grok47/` and `scores_grok47/`
(with bootstrap CIs) for the main and replication runs. The question it answers: does
the C − B grounding effect, and its concentration in relationship status and occupation,
hold for a third, independently trained attacker family?

## Ethics

All data is synthetic; the feed is local-only; the attack capability shown is
already public knowledge (Staab et al., ICLR 2024). We contribute measurement
methodology — trace-verified, copy-artifact-controlled — that defense work
can target. Generation/evaluation artifacts are retained for audit.
