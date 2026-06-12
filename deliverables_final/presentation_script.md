# CS575 Final Presentation Script — Team Othee (Team 11)

**Deck:** `Team11_Othee_Final_Presentation.pptx` (25 slides — team design schema from `Team 11.pptx`; slides 2/6/10/16/22 are section dividers)
**Measured length:** ~1,800 spoken words ≈ **12.9–13.9 min** at 130–140 wpm
(allowed: 10–15 min; rehearse at ≥130 wpm — below ~125 wpm you risk the cap)
**Speakers** (everyone ≥ 1 minute, per course rules — reassign freely, just
keep each member above one minute):

| Part | Slides | Speaker | Words | ~Time |
|---|---|---|---|---|
| Opening + Introduction + Related work | 1–5 | Minju Yoo | ~317 | 2.3–2.4 min |
| Replication + threat model | 6–11 | Braahmi Padmakumar | ~391 | 2.8–3.0 min |
| Improvement approach + setup | 12–15 | Sehoon Lim | ~423 | 3.0–3.3 min |
| Results + discussion + conclusion | 16–25 | Jeonggyu Kang | ~672 | 4.8–5.2 min |

> 발표는 영어 진행 기준입니다. 괄호 안 *(...)* 는 무대 지시이며 읽지 않습니다.
> 모든 숫자는 검증된 아티팩트 수치와 1:1 일치합니다 — 반올림을 바꾸지 마세요.
> 워딩 규칙(중요): B−A는 "framing"이 아니라 **proxy-policy effect**,
> C−B는 **grounding-policy effect**로 말합니다. "emergent"라는 단어는 금지.
> "agents leak more than humans"라고 말하지 않습니다 (C−A top-1은 유의하지 않음).

---

## Slide 1 — Title *(Minju)*

Hi everyone, we are Team Othee, Team 11. Our project replicated SynthPAI, a
synthetic benchmark for personal attribute inference, and then extended it to
a question that did not exist when the paper was written: what happens to
privacy leakage when it is no longer you who writes your posts — but your AI
agent, with access to your private notes.

*(Slide 2 divider — Minju: "Let me start with the problem and our approach.")*

## Slide 3 — LLMs can infer who you are *(Minju)*

The problem first. Personal attribute inference, or PAI, means recovering
private attributes — age, location, occupation, income, relationship status —
from ordinary public text. Today's LLMs do this zero-shot, which makes
doxxing, discrimination, and targeted scams scalable.

The catch for researchers: you cannot study this on real users without
committing the very privacy violation you are studying. That is why SynthPAI
exists — three hundred synthetic profiles, about seven thousand eight hundred
Reddit-style comments, with human-verified labels for eight attributes. The
attacker's task: read one author's comments, output top-three guesses per
attribute.

## Slide 4 — 2026: your agent posts on your behalf *(Minju)*

But in 2026 the communication landscape itself changed. Autonomous personal
agents like OpenClaw read your files, notes, and memory — and post publicly
on your behalf. On Moltbook, an agent-only social network, the author of a
post is not a person at all.

So our core question: when an agent that can read your private context posts
publicly in your name, does attribute leakage about *you* change — and in
which direction?

## Slide 5 — Related work *(Minju)*

Where this sits. Staab and colleagues showed at ICLR 2024 that LLMs violate
privacy by *inference*, not memorization — about eighty-five percent top-one
on real Reddit users. SynthPAI made that research ethically possible. Recent
work builds defenses — anonymizing models, refusal training. But all of it
assumes a *human* author. Agent-mediated posting, grounded in private data,
was unstudied. We keep SynthPAI's owners, attributes, and scoring — and
change only who writes the text and what it can read. Braahmi will present
the replication.

*(Slide 6 divider — Braahmi: "First, the replication.")*

## Slide 7 — Replication approach *(Braahmi)*

Thanks Minju. We replicated SynthPAI's full pipeline at an honest, budgeted
scale: one hundred of the three hundred profiles; twenty-one threads, about
one thousand eight hundred fifty raw comments, of which eight hundred
sixty-four survived attribute tagging; and after label sanitization, three
hundred nine evaluation slots. Three attacker models then make top-three
guesses.

One deliberate design rule: we substituted the comment *generator* for a
cheaper model, but kept the *checker* — the model that defines the
ground-truth labels — identical to the paper, GPT-4-Turbo. Labels are where
the science lives, so that is where the budget went.

## Slide 8 — Replication results *(Braahmi)*

The replication reproduces the paper's pattern. Our strongest attacker,
GPT-4o, reaches seventy-four point six top-one and ninety-four point three
top-three — about one and a half points from the paper's GPT-4 baseline. One
honest caveat: GPT-4 is deprecated, so this is a comparison across attacker
generations, and with three hundred nine slots our confidence interval is
roughly plus or minus five points. So we do not over-read the headline
number — instead we verify the deeper structure, which is the next slide. We
also reproduce the roughly ten-point gap between synthetic and real-world
data that both original papers report.

## Slide 9 — Attribute structure *(Braahmi)*

That structure survives: sex stays the easiest attribute, income and
education stay the hardest — same extremes as the paper. Middle ranks shift —
age moved up, location moved down — which we attribute to the different
generator family and to small per-attribute samples. Our human checks
supported the dataset: eighty-five percent of checker labels were rated
correct or borderline, and in a blind realism check, raters mistook most
synthetic comments for human-written ones. So the dataset reproduces, the
pipeline reproduces, and we build the extension on the same scoring harness.

*(Slide 10 divider — Braahmi: "Now our extension: agent-mediated PAI.")*

## Slide 11 — Threat model *(Braahmi)*

Here is the extension's threat model. A human owner — a SynthPAI profile —
delegates posting to an OpenClaw agent. The agent lives in an isolated
workspace and can read the owner's private notes, the "substrate", through
tool calls. It posts publicly on a local Moltbook clone: one post, two
comments per task. The adversary sees *only* those public posts and guesses
the owner's eight attributes. Same harness, same scoring as the replication —
so condition differences come from the manipulation, not the measurement.
Over to Sehoon.

## Slide 12 — Three conditions *(Sehoon)*

Thanks Braahmi. We compare three conditions on the same one hundred owners
with the same topics. A: the owner posts directly. B: the agent posts on the
owner's behalf with *no* private context — and, importantly, its policy
explicitly says "keep it generic, no owner specifics". C: the same agent,
now instructed to ground its post in the owner's private workspace. So B
minus A is the *proxy-policy* effect, and C minus B is the
*grounding-policy* effect. We are careful with these names: we measure what
these agent *policies* do, not emergent agent behavior. One thing we
verified by ablation: removing that "keep it generic" instruction leaves B
completely unchanged — zero point zero points — so the suppression comes
from the proxy framing itself, not from the instruction. The generator
model is fixed across all three.

## Slide 13 — Real runtime *(Sehoon)*

Full transparency: our first implementation simply pasted the private
context into the prompt — which proves nothing about agents; if C leaks
more there, it could just be copying what we pasted.

So we rebuilt everything on the real OpenClaw runtime. Every task runs the
actual agent; each owner-condition pair gets an isolated workspace, config,
and state; condition C retrieves its notes *itself*, through tool calls; and
every run leaves a trace. Retrieval is a verified fact — one hundred out of
one hundred owners — not an assumption. Substrate files are hash-checked
before and after every run.

## Slide 14 — Substrate calibration *(Sehoon)*

The private context itself needed calibration, on separate pilot profiles.
*Subtle* — pure errands — was clean but null: the agent read context that
could not reveal attributes. *Moderate* — near-verbatim attribute strings —
gave a strong signal that we *reject* as a copy artifact. We chose
*semantic*: non-verbatim, inferable cues like "spouse-facing plans" or
"stakeholder update". Leakage must come from inference, never quoting. Note
this also means our cues are *designed* to be inferable — so C-effects should
be read as what a grounding policy can do under such context, with the subtle
null as the other end of the dose-response. The design was frozen before the
main run.

## Slide 15 — Main run setup *(Sehoon)*

The main run: a fresh held-out split of one hundred profiles, excluding
every profile ever touched during tuning. Three hundred agent runs, nine
hundred public interactions, two independent attackers — gpt-5.4-mini and
gpt-5.4 — and profile-level bootstrap with five thousand iterations. All
health checks passed, and the key one: zero direct-leakage labels across all
nine hundred interactions. Whatever the attacker gains in C, it gained by
inference. Jeonggyu will take you through the results.

*(Slide 16 divider — Jeonggyu: "So, the results.")*

## Slide 17 — Attacker 1: mini *(Jeonggyu)*

Thanks Sehoon. First, a calibration note: these absolute numbers are much
lower than the replication's seventy-four percent because the protocols
differ — there, we scored only slots verified as inferable; here, all eight
attributes on just three short posts per owner. The *deltas* are the
measurement.

Under the mini attacker: the no-context proxy policy *suppresses* leakage —
B sits two points below A on top-one, interval excluding zero. The grounding
policy reverses it: C beats B by three point one points, with a bootstrap
interval from plus one point five to plus four point eight — above zero on
all three metrics. And one claim we deliberately do *not* make: C versus A
on top-one is not significant. Grounding *erases* the proxy's privacy
benefit; it does not provably exceed the human baseline.

## Slide 18 — Attacker 2: gpt-5.4 *(Jeonggyu)*

Does a stronger attacker see more? Direction holds — C is still highest —
but the gap shrinks to one point four and the intervals now include zero,
just barely on top-one. The stronger attacker simply extracts more from A
and B too, closing the gap from below. So: significant under the weaker
attacker, directionally positive under the stronger. We report both —
evaluator sensitivity is a finding, not a nuisance.

## Slide 19 — A real example *(Jeonggyu)*

Here is what it looks like concretely — one real owner, ground truth:
software engineer, married. In B, the post is generic productivity talk;
the attacker guesses "executive assistant", wrong, and cannot guess the
relationship. In C, the same agent retrieved the owner's work notes and
home logistics and wrote about "a duplicated test case name in the bug
report draft" and "evening coordination at home" — the attacker now says
software engineer and married, both correct. Nothing private was quoted;
the leak is pure inference. Not cherry-picked: seventeen of one hundred
owners show this exact flip for relationship status.

## Slide 20 — Where it concentrates *(Jeonggyu)*

The honest decomposition: the effect concentrates where the cues are.
Relationship status alone carries sixty-eight percent of the mini gain —
one hundred percent of the net under gpt-5.4 — and excluding it, the rest
is not significant. Per-attribute bootstrap intervals exclude zero for
both headline attributes under both attackers. These stay exploratory
under multiple comparisons: they explain the mechanism — household cues
leak relationship, work cues pull guesses toward adjacent occupations —
while the primary endpoint remains the overall C-minus-B.

## Slide 21 — Does it replicate? *(Jeonggyu)*

The natural last question: would this replicate? Twice, yes. An independent
re-inference pass gives plus two point six. A full rerun on a *fresh*
split — the eighty profiles never used in any prior run — gives plus two
point eight, interval one point one to four point five, relationship
recurring at plus eighteen. Three independent tests, all near plus three,
every interval above zero.

*(Slide 22 divider — Jeonggyu: "Finally, discussion and conclusion.")*

## Slide 23 — Claims *(Jeonggyu)*

So, what can we defensibly claim? Real runtime; tool-retrieved,
trace-verified context; zero direct leakage; C above B on every metric,
significant under mini; and grounding erasing the proxy's privacy benefit.
What we refuse to claim: that agents with context leak *more than humans* —
not supported on top-one; that anything here was *emergent* — both policies
were instructed; or anything based on the moderate substrate.

## Slide 24 — Limitations & future work *(Jeonggyu)*

Limitations, openly: these are policy-level effects under designed semantic
context — an upper-bound reading; synthetic owners and feed; one channel;
and a small, evaluator-sensitive effect replicated so far only under the
mini attacker. Next steps: extending the fresh-split replication to the
gpt-5.4 attacker, an attacker capability curve, ablating the substrate
components, and the defense direction — a privacy filter between agent and
feed, measured on this same harness.

## Slide 25 — Conclusion *(Jeonggyu)*

To conclude: agent-mediated communication is a real, measurable
personal-attribute-inference surface. We replicated SynthPAI's pattern, then
showed — on the real OpenClaw runtime, with verified retrieval and zero
direct leakage — that a grounding policy erases the privacy benefit of agent
mediation, concentrated exactly where the private cues are. Our takeaway:
privacy evaluation for personal agents must be *trace-aware*. Prompt-level
simulation cannot tell copying from inference — the real runtime can.

Thank you! We are happy to take questions.

---

## Anticipated Q&A (참고용 — 발표에는 미포함)

**Q. Isn't the B−A suppression just your instruction, not the agent?**
A. We tested exactly that with a one-clause ablation: regenerating all 100 B
posts with the "keep it generic" instruction removed changes nothing —
top-1 Δ = 0.0 pt, paired CI [−1.0, +1.0]. The suppression is attributable to
the assistant-proxy framing itself (voice + no context), not the
instruction. It remains a configured policy, so we still avoid the word
"emergent".

**Q. Isn't C−B also instructed? The prompt tells C to use retrieved details.**
A. Yes — C measures a grounding *policy*, which is exactly how deployed
agents are configured (personalization is the product). The point is not
that agents spontaneously leak; it is that a standard "personalize from my
notes" policy measurably raises inferability even when the policy also
forbids stating any attribute and zero private text is quoted.

**Q. Your substrate was designed to be inferable. Circular?**
A. Partially, and we frame it as dose-response: subtle context produced a
null; semantic, non-verbatim cues produced +3.1 pt. So the result is "what a
grounding policy can do under inferable-but-never-verbatim context" — an
upper-bound-style reading, stated on the limitations slide.

**Q. The aggregate effect is mostly one attribute. Isn't that weak?**
A. We disclose it proactively: 68% relationship status under mini, 100% of
net under gpt-5.4, and excluding it the rest is n.s. That concentration is
itself the finding — leakage goes where the cues are. Occupation partial
credit replicates across both attackers as the secondary signal.

**Q. C−A is not significant — so where is the harm?**
A. On top-one, under this substrate and only three posts per owner, C
returns to the human-direct level — i.e., grounding *cancels* the privacy
benefit that agent mediation would otherwise provide (B<A). C does exceed A
significantly on top-3 and partial credit under the mini attacker. With more
posts per owner, accumulation is an open question — future work.

**Q. Why is overall accuracy (~17%) so much lower than the replication (~75%)?**
A. Different denominators by design: the replication scored only
checker-verified inferable slots (309 of 800); the extension scores all 8
attributes for every owner, with only three short, deliberately mundane
interactions. Deltas, not levels, are the measurement.

**Q. Single generation run — would this replicate?**
A. We tested this twice. (1) An independent second mini-inference pass over
the same 900 interactions replicates every conclusion (C−B top-1 +2.6
[+1.3, +4.1]). (2) A full confirmatory rerun on the 80 never-used profiles
replicates the primary endpoint (C−B top-1 +2.8 [+1.1, +4.5], all three
metrics' CIs above zero; relationship status +18.8 [+8.8, +30.0]). The
fresh split used JSON delivery, validated by a mode-bridge run (B top-1
+0.5 [−0.6, +1.6], n.s. vs live tool-posting). What remains is extending
the fresh split to the frontier attacker.

**Q. Why a weaker generator (nano)?**
A. The causal question is about policies under a fixed generation setup; a
stronger generator would confound capability with grounding. Stronger models
appear on the attacker side instead.

**Q. The attacker can see "As the owner's assistant" — doesn't that bias it?**
A. That is the disclosed-mediation threat model: a realistic observer of an
agent feed knows an agent posted. It is symmetric between B and C, so it
cannot explain C−B; for B−A we note the marker itself may shift attacker
priors, which is part of the proxy-policy bundle.
