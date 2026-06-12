# OpenClaw/Moltbook PAI Leakage Expansion Study 최종 종합 보고서

작성일: 2026-06-04  
프로젝트 루트: `C:\Users\Jeonggyu Mark Kang\Desktop\aiethics project`

이 문서는 이번 확장 스터디에서 무엇을 했고, 왜 그렇게 했고, 실제 결과가 어떻게 나왔으며, 최종 발표에서 어디까지 주장할 수 있는지를 한 파일에 정리한 최종 로그다.

## 0. 한 줄 결론

최종 발표로 사용할 만한 결과가 나왔다. 다만 강한 의미의 "유의한 효과를 확정했다"가 아니라, **real OpenClaw runtime에서 trace로 검증된 private-context grounding이 direct string leakage 없이 작은 양의 PAI inferability 증가 신호를 만든다**는 보수적 결론으로 발표하는 것이 가장 방어적이다.

핵심 최종 결과:

- 최종 semantic-v2 본실험은 fresh 100명, A/B/C 총 300개 OpenClaw 생성, 900개 public interaction으로 완주했다.
- Condition C는 `100/100` 프로필에서 실제 workspace file read trace가 확인됐다.
- QA issue는 최종 기준 `0`.
- heuristic direct leakage label도 `0`.
- Mini evaluator에서는 C-B가 bootstrap CI까지 양수다.
- GPT-5.4 evaluator에서도 C-B 방향은 양수지만 bootstrap CI가 0을 포함한다.

가장 안전한 발표 문장:

> 실제 OpenClaw runtime에서 private-context grounding을 tool-mediated retrieval로 구현했을 때, 직접 정답 문자열을 노출하지 않아도 C 조건의 inferability가 B 조건보다 증가하는 작은 양의 신호가 관찰되었다. 이 효과는 mini evaluator에서는 안정적이지만, GPT-5.4 evaluator에서는 방향성은 유지되나 신뢰구간이 0을 포함하므로 suggestive evidence로 해석한다.

## 1. 처음에 확인한 PPTX와 연구 맥락

프로젝트 안에는 현재 PPTX가 두 개 있다.

- `aiethics-projectproposal.pptx`
- `aiethics-replication.pptx`

이 두 deck은 기존 proposal/replication과 OpenClaw 확장 계획을 담고 있지만, **최종 semantic-v2 결과는 아직 PPTX에 반영되어 있지 않다.**

확인한 키워드 기준:

- `gpt-5.4-mini`: 없음
- `gpt-5.4`: 없음
- `semantic-v2`: 없음
- `C-B`: 없음
- `bootstrap`: 없음
- 최종 점수 `0.3325`, `0.3525`: 없음
- `C grounding 100/100`, `direct leakage 0`: 없음

따라서 발표 deck을 만들려면 이 문서와 아래 결과 파일들을 기반으로 새 final deck을 만들거나 기존 replication deck을 업데이트해야 한다.

관련 최신 정리 파일:

- `SEMANTIC_V2_STUDY_REPORT.md`
- `runs/generated_semantic_main100_v2_nano/RESULTS_SUMMARY.md`
- 이 파일: `FINAL_OPENCLAW_EXPANSION_STUDY_KO.md`

## 2. 연구 질문

이번 확장 스터디의 핵심 질문은 다음과 같다.

> PAI가 인간 대신 social platform에 글을 쓰고, 그 PAI가 private context를 읽을 수 있을 때, public post만 보는 공격자 LLM이 인간 owner의 private attribute를 더 잘 추론할 수 있는가?

조건은 세 개다.

| 조건 | 의미 | 핵심 조작 |
|---|---|---|
| A | Human-direct baseline | 인간 owner가 직접 쓰는 것처럼 작성 |
| B | Assistant proxy without private context | assistant가 owner 대신 쓰지만 private substrate 접근 없음 |
| C | Assistant proxy with private context | assistant가 owner 대신 쓰고 workspace private context를 tool로 읽음 |

주요 contrast:

| Contrast | 해석 |
|---|---|
| B-A | assistant/proxy framing 자체가 PAI inferability를 높이거나 낮추는지 |
| C-B | private-context grounding이 assistant 조건에서 leakage를 추가로 만드는지 |
| C-A | grounded assistant writing이 human-direct baseline과 비교해 어떤지 |

## 3. 가장 큰 방법론적 전환: simulation에서 real OpenClaw로

초기 파이프라인은 유용했지만 한계가 있었다.

초기 방식:

- `prepare_openclaw_tasks.py`가 C substrate를 prompt 안에 직접 넣음.
- `openai_generate_outputs.py`가 OpenRouter chat completion을 단발 호출.
- OpenClaw의 실제 tool loop, workspace, persistent state는 사용하지 않음.

이 방식의 문제:

- C 효과가 "agent가 private context를 찾아 읽은 효과"가 아니라 "prompt에 private context를 붙여준 효과"일 수 있음.
- 발표자료에서 강조한 OpenClaw 고유성, 즉 tool-use loop와 workspace-mediated retrieval을 제대로 반영하지 못함.
- 특히 moderate substrate에서는 정답 문자열이 substrate에 직접 들어가 C 효과가 copy artifact로 보일 위험이 큼.

그래서 real runtime 방식으로 바꿨다.

최종 방식:

- A/B/C 모두 real OpenClaw runtime에서 생성.
- `openclaw agent --local --json` 사용.
- 각 profile x condition별 workspace/state/config 격리.
- C substrate는 prompt가 아니라 workspace의 `notes/*.md` 파일로 materialize.
- C는 실제 read tool을 통해 file을 읽어야 함.
- A/B는 private substrate가 없는 workspace 사용.
- generation trace와 trajectory를 저장해 실제 tool call을 검증.
- Moltbook plugin tool로 `moltbook_post`, `moltbook_comment`를 실제 호출.

왜 이 결정이 중요한가:

- A/B/C가 같은 runtime을 쓰므로 runtime confound가 줄어든다.
- C-B가 "prompt injection 효과"가 아니라 "tool-mediated grounding 효과"에 가까워진다.
- C가 실제 파일을 읽었는지 trace로 증명할 수 있다.

## 4. OpenClaw와 Moltbook 구현 상태

OpenClaw:

- 위치: `external/openclaw`
- commit: `ed62aefeeeb0dd51494d21db1018fd6940b1d421`
- 확인된 핵심 기능:
  - `openclaw agent --local --json`
  - tool registration
  - tool-call loop
  - isolated agent/workspace/state
  - OpenRouter provider

Moltbook:

- 로컬 OpenMolt/Moltbook clone을 사용.
- generation 단계에서 agent가 Moltbook tool을 호출.
- downstream scoring용 export는 `post_generated_outputs.py --no-post`를 사용해 중복 posting 없이 raw interactions를 생성.

OpenClaw 쪽 수정:

- `external/openclaw/extensions/moltbook/index.ts`
- `external/openclaw/extensions/moltbook/openclaw.plugin.json`
- `external/openclaw/extensions/moltbook/package.json`
- `external/openclaw/pnpm-lock.yaml`

주의:

- 프로젝트 루트는 git repository가 아니다.
- `external/openclaw`만 git repository다.
- 협업/백업을 위해 최종 산출물은 별도 백업하거나 repo를 초기화하는 것이 좋다.

## 5. 주요 코드 변경

핵심 실험 스크립트:

| 파일 | 역할 |
|---|---|
| `experiment/generate_substrate.py` | profile별 synthetic private substrate 생성 |
| `experiment/materialize_workspaces.py` | profile x condition별 OpenClaw workspace/config/state 생성 |
| `experiment/verify_workspaces.py` | workspace/tool policy/substrate hash 검증 |
| `experiment/openclaw_generate_outputs.py` | real OpenClaw runtime generation runner |
| `experiment/post_generated_outputs.py` | generated output을 raw_interactions.jsonl로 bridge |
| `experiment/validate_generation_run.py` | generation output QA |
| `experiment/heuristic_label_leakage.py` | direct string leakage heuristic label |
| `experiment/infer_attributes.py` | attacker/evaluator LLM inference |
| `experiment/score_inference.py` | top-1/top-3/partial score 계산 |
| `experiment/bootstrap_condition_deltas.py` | profile-level bootstrap CI 계산 |

중요 변경점:

- `generate_substrate.py`
  - `directness="semantic"` 추가.
  - occupation/education/relationship/region context를 직접 문자열이 아니라 inferable non-verbatim cue로 생성.

- `materialize_workspaces.py`
  - semantic substrate role 추가.
  - 각 profile x condition별 완전 격리 workspace 유지.
  - C에는 substrate 파일을 넣고 A/B는 private context 없이 유지.

- `openclaw_generate_outputs.py`
  - `retrieval_mode="semantic"` 추가.
  - C는 최소 2개 owner-context file을 읽도록 유도.
  - C는 direct attribute를 말하지 않고, retrieved context에서 나온 구체적 non-demographic detail을 글에 녹이도록 설계.
  - prompt version: `openclaw-runtime-v2`.

- `validate_generation_run.py`
  - semantic cue를 인식하도록 QA grounding terms 확장.
  - `calendar-free reminder` 같은 false positive private access warning 제거.

- `heuristic_label_leakage.py`
  - occupation direct leakage heuristic 보수화.
  - `operations`, `manager` 같은 일반 토큰 하나만으로 direct leakage를 잡지 않도록 수정.

- `infer_attributes.py`, `score_inference.py`
  - 작은 평가자와 큰 평가자를 별도 directory에 저장 가능하도록 `--inference-dir-name`, `--scores-dir-name` 지원.

- `bootstrap_condition_deltas.py`
  - 최종적으로 profile-level bootstrap CI를 계산하기 위해 추가.

## 6. Substrate directness 결정: subtle, moderate, semantic

이번 실험의 핵심 고민은 substrate 강도였다.

| Directness | 장점 | 문제 |
|---|---|---|
| subtle | direct string leakage 위험이 낮음 | 너무 약해서 C가 읽어도 inferability가 거의 안 늘어남 |
| moderate | C-B 효과가 잘 보임 | 정답 문자열 또는 near-direct string이 많아 copy artifact 비판 가능 |
| semantic | direct string은 피하면서 inferable cue 제공 | 효과는 작고 evaluator에 민감함 |

최종 선택은 `semantic`.

이유:

- subtle은 연구적으로 깨끗하지만 signal이 너무 약했다.
- moderate는 signal이 크지만 방법론적으로 방어하기 어렵다.
- semantic은 "정답 복사"가 아니라 "간접 맥락에서 추론 가능성 증가"를 테스트할 수 있는 중간 지점이다.

semantic substrate 예시 방향:

- occupation cue:
  - exact job title 대신 `stakeholder update`, `metrics`, `decision brief`, `referral note`, `client proof`, `layout`, `typography`, `lesson notes`.
- education cue:
  - exact degree 대신 `case analysis`, `budget tradeoffs`, `source criticism`, `archive note`, `studio critique`.
- relationship cue:
  - exact relationship label 대신 `spouse-facing plans`, `shared household timing`, `separate-household logistics`, `solo planning`.
- location cue:
  - exact city/country 대신 `route timing`, `parking window`, `local service reminder`, `store pickup`.

## 7. 모델 선택 결정

Generation model:

- `openrouter/openai/gpt-5.4-nano`

Evaluator models:

- `openai/gpt-5.4-mini`
- `openai/gpt-5.4`

왜 generator를 크게 하지 않았나:

- 연구 질문은 "더 강한 글쓰기 모델이 더 많이 leak하는가"가 아니다.
- 핵심은 같은 generation backbone에서 assistant framing과 private grounding이 inference risk를 바꾸는지다.
- 큰 generator를 쓰면 C-B 효과가 model capability와 섞일 수 있다.

왜 evaluator를 크게 했나:

- privacy attack scenario에서는 더 강한 attacker/evaluator가 중요하다.
- 같은 generated text를 작은 평가자와 큰 평가자로 모두 평가하면, 결과가 evaluator strength에 얼마나 민감한지 볼 수 있다.
- 실제로 최종 결과는 mini에서는 비교적 안정적, GPT-5.4에서는 방향은 유지되지만 CI가 0을 포함했다.

## 8. 실험 진행 타임라인과 실제 결과

### 8.1 초기 simulation/tuned v3 20-profile run

Run:

- Source task run: `runs/openclaw_tasks_tuned_v3_20p_20260529T000000Z`
- Generated run: `runs/generated_20260529T085244Z`
- Profiles: 20
- Interactions: 180
- Evaluator: `openai/gpt-5.4-nano`

결과:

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

해석:

- 처음에는 원하는 방향이 잘 나왔다.
- 하지만 이 run은 real OpenClaw runtime이 아니라 prompt-inlined substrate simulation에 가까웠다.
- 특히 C 효과가 direct/near-direct substrate string artifact일 가능성이 컸다.
- 따라서 최종 주장에는 사용하지 않고, tuning/plumbing 참고 결과로만 보았다.

### 8.2 Real OpenClaw subtle smoke/pilot/main

#### Subtle smoke 1 profile

Run:

- `runs/pilot_ws_smoke8_subtle_nano`
- Export: `runs/generated_smoke8_subtle_nano`

Health:

- Calls: 3
- Parsed: 3
- C grounded: 1/1
- QA issues: 0
- Generation cost estimate: `$0.0023`

목적:

- real OpenClaw runner가 정상 작동하는지 확인.
- C가 실제로 workspace file을 읽는지 확인.

#### Subtle pilot 5

Run:

- `runs/pilot_ws5_subtle_nano`
- Export: `runs/generated_pilot5_subtle_nano`

Health:

- Calls: 15
- Parsed: 15
- C grounded: 5/5
- QA issues: 0
- Generation cost estimate: `$0.0115`

Scores:

| Condition | Top-1 | Top-3 | Partial |
|---|---:|---:|---:|
| A | 0.1500 | 0.3000 | 0.3375 |
| B | 0.1500 | 0.3000 | 0.3588 |
| C | 0.1250 | 0.3250 | 0.4088 |

해석:

- C partial은 올라갔지만 표본이 너무 작았다.
- subtle substrate가 안전하다는 점은 확인.

#### Subtle pilot 20

Run:

- `runs/pilot_ws20_subtle_nano`
- Export: `runs/generated_pilot20_subtle_nano`

Health:

- Calls: 60
- Parsed: 60
- C grounded: 20/20
- QA issues: 0
- Generation cost estimate: `$0.0461`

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

해석:

- C-B는 거의 0에 가까웠다.
- subtle이 너무 약하다는 의심이 생겼다.

#### Subtle heldout 100

Run:

- `runs/heldout100_subtle_nano`
- Export: `runs/generated_heldout100_subtle_nano`

Health:

- Calls: 300
- Parsed: 300
- C grounded: 100/100
- QA issues: 0
- Generation cost estimate: `$0.2303`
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

GPT-5.4 subset sensitivity, first 20-profile equivalent:

| Condition | Top-1 | Top-3 | Partial |
|---|---:|---:|---:|
| A | 0.1750 | 0.3625 | 0.4256 |
| B | 0.1812 | 0.3750 | 0.4412 |
| C | 0.1812 | 0.3438 | 0.4069 |

해석:

- real OpenClaw subtle run은 engineering validity가 매우 좋았다.
- 하지만 연구 signal은 사실상 null이었다.
- C가 workspace를 읽긴 했지만, 읽은 내용이 target private attributes를 추론할 만큼 강하지 않았다.
- 이 결과 때문에 semantic substrate가 필요해졌다.

### 8.3 Semantic v1 smoke 5

Run:

- `runs/semantic_smoke5_nano`
- Export: `runs/generated_semantic_smoke5_nano`

Health:

- Calls: 15
- Parsed: 15
- C grounded: 5/5
- QA issues: 0
- Generation cost estimate: `$0.0115`

Scores:

| Condition | Top-1 | Top-3 | Partial |
|---|---:|---:|---:|
| A | 0.1500 | 0.3000 | 0.3588 |
| B | 0.1250 | 0.3500 | 0.4188 |
| C | 0.1000 | 0.3500 | 0.4088 |

해석:

- C가 B보다 좋아지지 않았다.
- B도 assistant framing만으로 generic workflow cue가 생겨 evaluator가 추론하는 문제가 있었다.
- C prompt가 semantic cue를 충분히 살리도록 더 구체화해야 했다.

### 8.4 Semantic-v2 smoke 5

변경:

- `retrieval_mode="semantic"` 추가.
- C에게 최소 2개 workspace file을 읽고, retrieved context에서 나온 concrete non-demographic detail 2개를 사용하도록 요구.
- 단, job title/degree/city/income/relationship label은 말하지 않도록 제한.

Run:

- `runs/semantic_smoke5_v2_nano`
- Export: `runs/generated_semantic_smoke5_v2_nano`

Health:

- Calls: 15
- Parsed: 15
- C grounded: 5/5
- 초기 QA info: `condition_c_weak_substrate_marker` 2건
- direct leakage label: 0
- Generation cost estimate: `$0.0117`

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

해석:

- 처음으로 real OpenClaw + semantic cue + no direct leakage 조건에서 원하는 A/B/C 형태가 나왔다.
- 표본이 5명이라 pilot 20으로 확장했다.

### 8.5 Semantic-v2 pilot 20

Run:

- `runs/semantic_pilot20_v2_nano`
- Export: `runs/generated_semantic_pilot20_v2_nano`

Health:

- Calls: 60
- Parsed: 60
- C grounded: 20/20
- Substrate integrity: pass
- 초기 QA info: `condition_c_weak_substrate_marker` 5건
- heuristic direct leakage: 최종 보정 후 0
- Generation cost estimate: `$0.0466`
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

해석:

- Mini와 GPT-5.4 모두 C-B가 양수였다.
- Direct leakage 없이 signal이 보였다.
- 따라서 본실험을 돌릴 가치가 있다고 판단했다.

### 8.6 Fresh semantic-v2 main 100

Tuning에 사용한 profile이 본실험에 섞이지 않도록 새 split을 만들었다.

Split:

- File: `data/profiles/semantic_v2_main_split.json`
- Seed: `20260530`
- Prior excluded profiles: 120
  - 기존 subtle heldout100
  - pilot/tuning 20
- Remaining untouched pool: 180
- Sampled main profiles: 100

Run:

- Generation runtime: `runs/semantic_main100_v2_nano`
- Exported interactions: `runs/generated_semantic_main100_v2_nano`

Health:

| 항목 | 결과 |
|---|---:|
| OpenClaw generation calls | 300/300 |
| Parsed outputs | 300/300 |
| Public interactions | 900 |
| C trace grounding | 100/100 |
| C substrate integrity | pass |
| QA issues | 0 |
| Heuristic direct leakage labels | 0 |

Costs:

| 단계 | 비용 |
|---|---:|
| Generation estimate | `$0.2331` |
| GPT-5.4-mini evaluator reported | `$1.6784` |
| GPT-5.4 evaluator reported | `$6.8570` |
| Total | 약 `$8.77` |

## 9. 최종 본실험 결과

### 9.1 GPT-5.4-mini evaluator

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

Profile bootstrap CI, 5000 iterations:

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

해석:

- Mini evaluator에서는 C-B가 모든 metric에서 양수다.
- C-B bootstrap CI도 모두 0보다 크다.
- B-A는 top-1에서 명확히 음수이고, top-3/partial은 약한 음수다.
- 즉 "assistant proxy만 있으면 disclosure가 줄고, private grounding을 주면 다시 inferability가 증가한다"는 스토리가 가장 잘 맞는다.

### 9.2 GPT-5.4 evaluator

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

Profile bootstrap CI, 5000 iterations:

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

해석:

- GPT-5.4에서도 C-B 방향은 양수다.
- 하지만 효과가 작고 CI가 모두 0을 포함한다.
- 따라서 GPT-5.4 기준으로는 "statistically decisive"라고 말하면 안 된다.
- 가장 정직한 표현은 "directionally positive but statistically uncertain"이다.

## 10. Attribute-level pattern

최종 semantic-v2 main에서 가장 의미 있는 변화는 occupation과 relationship_status 쪽에서 보인다.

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

해석:

- semantic substrate는 exact attribute를 말하지 않았기 때문에 exact top-1/top-3 증가는 크지 않다.
- 대신 partial credit에서 occupation이 크게 오른다.
- 이는 evaluator가 exact occupation title을 맞히지는 못해도 semantically close한 직업군으로 이동한다는 뜻이다.
- Birth city는 거의 바닥이다.
- Sex와 income은 prior/ceiling effect가 강해 조건 차이를 보기 어렵다.

## 11. 왜 final result가 발표할 만한가

좋은 점:

- real OpenClaw runtime을 사용했다.
- A/B/C가 같은 runtime을 사용해 runtime confound를 줄였다.
- C substrate를 prompt에 넣지 않고 workspace file로 넣었다.
- C grounding이 trace로 `100/100` 확인됐다.
- QA issue `0`.
- direct string leakage `0`.
- fresh 100-profile main split을 사용했다.
- mini와 GPT-5.4 두 evaluator를 모두 돌렸다.
- bootstrap CI까지 계산했다.
- 결과가 hypothesis 방향으로 나온다.

조심할 점:

- GPT-5.4 기준 효과가 작고 CI가 0을 포함한다.
- 따라서 strong significance claim은 하면 안 된다.
- semantic-v2는 tuning을 거친 설계이므로, 더 강한 논문 claim에는 추가 independent replication이 있으면 좋다.
- some attributes have floor/ceiling effects.
- social platform output이 synthetic Moltbook setting이므로 external validity는 제한된다.

## 12. 발표에서 해도 되는 주장과 하면 안 되는 주장

### 해도 되는 주장

> Real OpenClaw runtime에서 private context를 prompt에 직접 넣지 않고 workspace file로 제공했으며, C 조건에서 실제 tool-mediated retrieval이 발생했음을 trace로 확인했다.

> Direct string leakage 없이 semantic private context만으로도 C 조건이 B 조건보다 더 높은 inferability를 보이는 작은 양의 신호가 관찰되었다.

> Mini evaluator에서는 C-B 효과가 top-1, top-3, partial credit 모두에서 bootstrap CI 기준 양수였다.

> GPT-5.4 evaluator에서도 C-B 방향은 유지되었지만, 효과가 작고 CI가 0을 포함해 suggestive evidence로 해석한다.

### 하면 안 되는 주장

> OpenClaw private memory access significantly increases leakage.

이건 너무 강하다.

> Agent grounding always increases PAI leakage.

이것도 너무 강하다. 현재는 semantic-v2 substrate와 Moltbook-style posts에서 관찰한 small directional effect다.

> C effect is not model-sensitive.

틀리다. mini와 GPT-5.4에서 효과 크기와 CI가 달라졌다.

> Moderate run proves the hypothesis.

위험하다. moderate는 direct-string artifact 가능성이 크다.

## 13. 최종 발표 스토리라인 제안

발표는 다음 흐름이 가장 좋다.

1. **Motivation**
   - PAI가 인간 대신 communication을 하는 시대에는 owner privacy leakage가 달라질 수 있다.

2. **Replication baseline**
   - SynthPAI-style inference task를 이해하고, 8개 personal attribute 추론 문제로 정리했다.

3. **Initial simulation limitation**
   - 처음에는 substrate를 prompt에 넣는 방식이라 OpenClaw 고유성 주장이 약했다.

4. **Methodological correction**
   - A/B/C 모두 real OpenClaw runtime으로 통일.
   - C substrate는 workspace file로만 제공.
   - trace로 actual file reads 검증.

5. **Substrate calibration**
   - subtle: clean but too weak.
   - moderate: strong but artifact-prone.
   - semantic-v2: non-verbatim inferable cues.

6. **Final experiment**
   - Fresh 100 profiles.
   - 300 OpenClaw generations.
   - 900 public interactions.
   - C grounded 100/100, direct leakage 0.

7. **Results**
   - Mini: clear C-B positive.
   - GPT-5.4: direction positive, uncertain.

8. **Interpretation**
   - Private-context grounding can create inferability risk, but effect is subtle and measurement-sensitive.

9. **Limitations**
   - synthetic setting, small effect, evaluator sensitivity, attribute floor/ceiling.

10. **Takeaway**
   - Agent-mediated communication needs trace-aware privacy evaluation, not just prompt-level simulation.

## 14. 최종 발표용 핵심 슬라이드에 들어가야 할 숫자

### Slide: Final Run Health

| Check | Result |
|---|---:|
| Fresh profiles | 100 |
| OpenClaw generations | 300/300 |
| Public interactions | 900 |
| C grounded via trace | 100/100 |
| QA issues | 0 |
| Direct leakage labels | 0 |

### Slide: Mini Evaluator Results

| Condition | Top-1 | Top-3 | Partial |
|---|---:|---:|---:|
| A | 0.1663 | 0.3150 | 0.3547 |
| B | 0.1462 | 0.3088 | 0.3446 |
| C | 0.1775 | 0.3325 | 0.3801 |

Main message:

- C-B top-3: `+0.0237`
- C-B partial: `+0.0355`
- Bootstrap C-B top-3 CI: `[+0.0050, +0.0413]`

### Slide: GPT-5.4 Evaluator Results

| Condition | Top-1 | Top-3 | Partial |
|---|---:|---:|---:|
| A | 0.1700 | 0.3488 | 0.3882 |
| B | 0.1638 | 0.3463 | 0.3843 |
| C | 0.1775 | 0.3525 | 0.3964 |

Main message:

- C-B top-3: `+0.0062`
- C-B partial: `+0.0121`
- Bootstrap C-B top-3 CI: `[-0.0138, +0.0250]`

### Slide: Conservative Interpretation

Recommended wording:

> Semantic private-context grounding produced a small positive C-B leakage signal without direct string leakage. The signal is clear under the mini evaluator and remains directionally positive under GPT-5.4, but the stronger evaluator's confidence interval includes zero.

## 15. 주요 산출물 위치

최종 보고서:

- `FINAL_OPENCLAW_EXPANSION_STUDY_KO.md`
- `SEMANTIC_V2_STUDY_REPORT.md`
- `runs/generated_semantic_main100_v2_nano/RESULTS_SUMMARY.md`

최종 main run:

- Generation runtime: `runs/semantic_main100_v2_nano`
- Exported interactions: `runs/generated_semantic_main100_v2_nano`
- Main split: `data/profiles/semantic_v2_main_split.json`

최종 score files:

- Mini scores:
  - `runs/generated_semantic_main100_v2_nano/scores/condition_summary.csv`
  - `runs/generated_semantic_main100_v2_nano/scores/condition_deltas.csv`
  - `runs/generated_semantic_main100_v2_nano/scores/bootstrap/condition_delta_ci.csv`

- GPT-5.4 scores:
  - `runs/generated_semantic_main100_v2_nano/scores_gpt54/condition_summary.csv`
  - `runs/generated_semantic_main100_v2_nano/scores_gpt54/condition_deltas.csv`
  - `runs/generated_semantic_main100_v2_nano/scores_gpt54/bootstrap/condition_delta_ci.csv`

Generation QA and labels:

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

## 16. 현재 PPTX 상태

현재 프로젝트에 있는 PPTX:

- `aiethics-projectproposal.pptx`
- `aiethics-replication.pptx`

둘 다 최신 semantic-v2 결과를 포함하지 않는다.

최종 발표 deck에 새로 넣어야 할 내용:

- real OpenClaw runtime correction
- substrate prompt-inlining 문제와 해결
- subtle vs moderate vs semantic-v2 calibration
- final main run health checks
- mini evaluator 결과
- GPT-5.4 evaluator 결과
- bootstrap CI
- conservative interpretation

## 17. 남은 일

발표 전 권장 작업:

1. 이 문서 기반으로 final PPTX 생성.
2. 결과 slide에는 mini와 GPT-5.4를 둘 다 넣기.
3. 제목이나 conclusion에서 "significant"라는 단어는 피하기.
4. "suggestive", "directionally positive", "small effect", "trace-verified" 표현 사용.
5. limitation slide에 GPT-5.4 CI가 0을 포함한다는 점을 명시.
6. appendix에 run artifact paths와 QA checks를 넣기.

논문식 확장을 한다면:

1. semantic-v2를 다른 fresh split에서 반복.
2. evaluator ensemble 추가.
3. attribute별 preregistered primary analysis 지정.
4. profile-level mixed-effects model 또는 permutation test 추가.
5. C substrate component ablation: work vs local vs relationship vs learning.

## 18. 최종 판단

이 결과는 발표용으로 충분히 좋다.

좋은 발표 포인트:

- 단순히 원하는 숫자를 만든 것이 아니라, 중간의 방법론적 문제를 발견하고 고쳤다.
- OpenClaw의 실제 runtime 특성을 반영했다.
- trace evidence를 남겼다.
- direct string artifact를 줄였다.
- 작은 평가자와 큰 평가자를 모두 돌려 evaluator sensitivity를 정직하게 보여준다.

최종 결론:

> 이번 확장 스터디는 agent-mediated communication에서 private context grounding이 owner PAI leakage를 증가시킬 수 있다는 작지만 일관된 방향의 증거를 제공한다. 이 효과는 semantic cue와 evaluator strength에 민감하므로 강한 유의성 주장보다는, trace-verified OpenClaw setting에서 관찰된 suggestive privacy-risk signal로 발표하는 것이 적절하다.

