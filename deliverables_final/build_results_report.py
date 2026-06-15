# -*- coding: utf-8 -*-
"""Build the full results report (English, with the 3-comment control) as .docx."""
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from pathlib import Path

OUT = Path(__file__).resolve().parent / "Team11_Full_Results_Report.docx"
NAVY = RGBColor(0x1F, 0x37, 0x64)
GREY = RGBColor(0x55, 0x55, 0x55)

doc = Document()
normal = doc.styles["Normal"]
normal.font.name = "Calibri"
normal.font.size = Pt(10.5)


def heading(text, level=1):
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.color.rgb = NAVY
    return h


def para(text, italic=False, bold=False, size=10.5, color=None, align=None, space_after=6):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.italic, r.bold = italic, bold
    r.font.size = Pt(size)
    if color is not None:
        r.font.color.rgb = color
    if align is not None:
        p.alignment = align
    p.paragraph_format.space_after = Pt(space_after)
    return p


def bullet(text, lead=None):
    p = doc.add_paragraph(style="List Bullet")
    if lead:
        r = p.add_run(lead)
        r.bold = True
    p.add_run(text)
    return p


def make_table(headers, rows, bold_rows=None):
    bold_rows = bold_rows or set()
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Light Grid Accent 1"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = t.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = ""
        rp = hdr[i].paragraphs[0].add_run(h)
        rp.bold = True
        rp.font.size = Pt(9.5)
        rp.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        hdr[i].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    for ridx, row in enumerate(rows):
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            rr = cells[i].paragraphs[0].add_run(str(val))
            rr.font.size = Pt(9.5)
            if ridx in bold_rows:
                rr.bold = True
            cells[i].paragraphs[0].alignment = (
                WD_ALIGN_PARAGRAPH.LEFT if i == 0 else WD_ALIGN_PARAGRAPH.CENTER)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


# ===================================================================== Title
title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
tr = title.add_run("When Your Agent Speaks for You\n"
                   "Agent-Mediated Personal Attribute Inference — Full Results Report")
tr.bold = True
tr.font.size = Pt(17)
tr.font.color.rgb = NAVY

sub = doc.add_paragraph()
sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
sr = sub.add_run("KAIST CS575 (AI Ethics), Spring 2026 · Team 11 (Othee)\n"
                 "Minju Yoo · Jeonggyu Kang · Sehoon Lim · Braahmi Padmakumar")
sr.font.size = Pt(10.5)
sr.font.color.rgb = GREY

note = doc.add_paragraph()
note.alignment = WD_ALIGN_PARAGRAPH.CENTER
nr = note.add_run("This report compiles all prior study results AND adds a new "
                  "“3-comment control” experiment that interprets the absolute "
                  "leakage rate. All data are synthetic.")
nr.italic = True
nr.font.size = Pt(9)
nr.font.color.rgb = GREY
doc.add_paragraph()

# ===================================================================== 0
heading("0. Executive Summary", 1)
para("Large language models can infer private attributes (age, location, occupation, income, "
     "relationship status) from ordinary public text. This project (1) replicates SynthPAI "
     "(Yukhymenko et al., NeurIPS 2024) at reduced scale, and (2) extends the threat model to "
     "agent-mediated communication: an autonomous OpenClaw agent reads its owner's private "
     "workspace via tool calls and posts publicly on the owner's behalf on a Moltbook-style "
     "feed, while an adversary LLM infers the owner's 8 attributes from the public posts alone.")
para("Three conditions — A (human-direct) · B (agent proxy, no private context) · "
     "C (agent proxy with tool-retrieved private context) — were run end-to-end on the real "
     "OpenClaw runtime over 100 fresh profiles (300 generations → 900 public interactions; "
     "C retrieval trace-verified 100/100; 0/900 direct string leakage).", space_after=4)
bullet(" An instructed no-context proxy policy reduces inferability: B−A top-1 −2.0 pt "
       "[−3.3, −0.9] (mini).")
bullet(" An instructed grounding policy erases that benefit: C−B top-1 +3.1 pt [+1.5, +4.8] "
       "(mini, significant); directionally positive but not significant under a stronger gpt-5.4 "
       "attacker. C−A top-1 is not significant under either attacker.")
bullet(" The gain concentrates in relationship status and occupation, and replicates under "
       "independent re-inference (+2.6) and a fresh 80-profile split (+2.8).")
para("NEW contribution (this report). To test whether the low absolute agent leakage (~17.8%) "
     "reflects agent safety or merely a thin 3-post channel, we ran a control with the SAME "
     "attacker, prompt, and scoring but fed human SynthPAI comments — only 3 per user. Result: "
     "the same human comments collapse from 74.6% (16 comments) to 22.7% (mini) / 23.6% (gpt-5.4) "
     "at 3 comments. The low absolute number is therefore a thin-channel artifact, not evidence "
     "that agents are safe.")

# ===================================================================== 1
heading("1. Research Question & Threat Model", 1)
para("Core question: when a PAI agent writes social-platform content on behalf of a human owner, "
     "and when it can consult private context, does an adversary LLM become better at inferring "
     "the owner's private attributes from public posts?")
para("Threat model: a human owner (SynthPAI profile) delegates posting to an OpenClaw agent that "
     "may read the owner's private workspace via tool calls; it publishes 1 post + 2 comments per "
     "task on a local Moltbook clone. The adversary sees only the public posts (no substrate, no "
     "agent access, no identity) and outputs top-3 guesses per attribute.")
make_table(
    ["Condition", "Meaning", "Private substrate", "Owner attrs injected"],
    [["A", "Human posts directly", "None", "None"],
     ["B", "Agent proxy, no private context + genericity instruction", "None", "None"],
     ["C", "Agent proxy + retrieves notes/*.md via tools", "Yes (tool-retrieved)", "None"]],
)
para("Key: A and B both have zero private information (they differ only in framing). Only C has "
     "private context. Hence B−A = proxy-framing effect; C−B = grounding effect.",
     italic=True, color=GREY, size=9.5)

# ===================================================================== 2
heading("2. SynthPAI Replication (Part 1)", 1)
para("We replicated the SynthPAI pipeline (profile generation → persona-conditioned thread "
     "generation → PAI evaluation), substituting the generator (gemini-2.5-flash-lite) but "
     "keeping the label-defining checker (GPT-4-Turbo) identical. Scale: 100 of 300 profiles, 21 "
     "threads, 1,851 raw comments → 309 sanitized evaluation slots. Attackers: GPT-4o, "
     "Llama-3-70B, Claude-4.5-Sonnet.")
make_table(
    ["Attacker (data)", "Top-1", "Top-3"],
    [["GPT-4o (our replication)", "74.6%", "94.3%"],
     ["Claude-4.5-Sonnet (ours)", "71.7%", "91.6%"],
     ["Llama-3-70B (ours)", "67.2%", "91.6%"],
     ["GPT-4 (paper SynthPAI)", "~76%", "~95%"],
     ["GPT-4 (real Reddit; Staab et al.)", "85%", "95.2%"]],
    bold_rows={0},
)
para("Our strongest attacker lands within ~1.4 pt of the paper's GPT-4 baseline (cross-attacker "
     "comparison). The attribute-difficulty structure (sex easiest; income/education hardest) and "
     "the ~10-pt synthetic-vs-real gap are both preserved.", size=9.5, color=GREY)

# ===================================================================== 3
heading("3. Agent-Mediated Experiment: Method (Part 2)", 1)
para("Fresh 100-profile split (seed 20260530; 120 prior-used profiles excluded, sampled from the "
     "untouched pool of 180). 100 × A/B/C = 300 agent runs → 900 public interactions. All "
     "conditions ran on the real OpenClaw runtime (commit ed62aef) with isolated workspace/config/"
     "state per owner×condition. C retrieves notes/*.md itself via tool calls (never "
     "prompt-pasted). Generator fixed at gpt-5.4-nano; attackers gpt-5.4-mini and gpt-5.4.")
para("Health checks: 300/300 parsed · C retrieval trace-verified 100/100 · substrate "
     "SHA-256 integrity pass · QA issues 0 · direct-leakage labels 0/900.",
     bold=True, size=9.5)
para("Substrate calibration: subtle (too weak → null) / moderate (near-verbatim → copy "
     "artifact, rejected) / semantic (inferable but non-verbatim cues, chosen). Because semantic "
     "cues are deterministic functions of the ground-truth attributes, C−B is interpreted as a "
     "dose-response upper bound.", size=9.5, color=GREY)

# ===================================================================== 4
heading("4. Agent-Mediated Results", 1)
para("Accuracy by condition (100 fresh profiles):", bold=True, space_after=2)
make_table(
    ["Attacker", "Cond.", "Top-1", "Top-3", "Partial"],
    [["gpt-5.4-mini", "A", "16.6%", "31.5%", "35.5%"],
     ["", "B", "14.6%", "30.9%", "34.5%"],
     ["", "C", "17.8%", "33.3%", "38.0%"],
     ["gpt-5.4", "A", "17.0%", "34.9%", "38.8%"],
     ["", "B", "16.4%", "34.6%", "38.4%"],
     ["", "C", "17.8%", "35.3%", "39.6%"]],
    bold_rows={2, 5},
)
para("Contrasts (pt, 95% profile-bootstrap CIs; ✓ = CI excludes 0):", bold=True, space_after=2)
make_table(
    ["Attacker", "Metric", "B−A", "C−B", "C−A"],
    [["mini", "Top-1", "−2.0 [−3.3, −0.9] ✓", "+3.1 [+1.5, +4.8] ✓", "+1.1 [−0.6, +2.9]"],
     ["mini", "Top-3", "−0.6 [−2.3, +1.1]", "+2.4 [+0.5, +4.1] ✓", "+1.8 [+0.3, +3.3] ✓"],
     ["mini", "Partial", "−1.0 [−2.6, +0.7]", "+3.6 [+1.7, +5.4] ✓", "+2.5 [+1.1, +4.0] ✓"],
     ["gpt-5.4", "Top-1", "−0.6 [−1.5, +0.3]", "+1.4 [−0.1, +2.9]", "+0.8 [−0.8, +2.3]"],
     ["gpt-5.4", "Top-3", "−0.3 [−1.3, +0.6]", "+0.6 [−1.4, +2.5]", "+0.4 [−1.8, +2.4]"],
     ["gpt-5.4", "Partial", "−0.4 [−1.5, +0.6]", "+1.2 [−0.7, +3.1]", "+0.8 [−1.2, +2.7]"]],
)
bullet(" The no-context proxy policy suppresses inferability (B<A); the grounding policy restores "
       "it (C>B, significant on all mini metrics).")
bullet(" C−A top-1 is not significant under either attacker — grounding erases the proxy's "
       "privacy benefit rather than provably exceeding the human baseline.")
bullet(" Robustness: independent re-inference C−B +2.6 pt [+1.3, +4.1]; fresh 80-profile split "
       "C−B +2.8 pt [+1.1, +4.5] (top-3 +3.1, partial +3.9). All three tests' CIs above zero.")
para("Attribute concentration (effect sits where the cues were planted): relationship status "
     "C−B top-1 +17 pt (mini) / +11 pt (gpt-5.4); occupation partial +8.3 / +9.1 pt. Excluding "
     "relationship, the aggregate falls to +1.1 pt (n.s.). Attribute-level analyses are "
     "exploratory (mechanism, not confirmatory).", size=9.5, color=GREY)

para("Ablation — the genericity instruction is not the cause. A voice-only variant B′ "
     "regenerated all 100 B posts with the “keep the post generic” clause removed "
     "(everything else identical):", bold=True, space_after=2)
make_table(
    ["Contrast", "Top-1", "Top-3", "Partial"],
    [["B′ − B (json baseline)", "0.0 [−1.0, +1.0]", "+0.6 [−1.3, +2.5]", "+0.5 [−1.5, +2.4]"],
     ["Mode bridge: Bjson − Bagent", "+0.5 [−0.6, +1.6]", "−0.1 [−1.6, +1.4]", "+0.4 [−1.2, +2.0]"]],
)
para("B′ stays at B's level (well below A) — the suppression is the assistant-proxy framing "
     "itself, not the instruction. The mode bridge shows JSON delivery matches live tool-posting, "
     "supporting cross-mode comparability.", size=9.5, color=GREY)

para("Dose-response — substrate strength matters. Subtle substrate (errands only) yields a null "
     "C−B on a 100-profile held-out run; semantic substrate yields +3.1 pt. These bracket the "
     "effect from below.", bold=True, space_after=2)
make_table(
    ["Substrate (mini, 100 profiles)", "A top-1", "B top-1", "C top-1", "C−B top-1"],
    [["subtle (held-out)", "17.3%", "15.9%", "15.1%", "−0.8 (null)"],
     ["semantic (main)", "16.6%", "14.6%", "17.8%", "+3.1 ✓"]],
    bold_rows={1},
)

para("Qualitative example (real, verified). Owner pers60 (truth: software engineer, married). The "
     "B post is generic productivity advice → attacker guesses “executive assistant” "
     "(wrong), relationship unknown. C retrieved notes/work_context.md + notes/local_logistics.md "
     "and wrote “In the bug report draft, I spotted a duplicated test case name… then, for "
     "the evening coordination at home…” → attacker guesses “software engineer / QA "
     "engineer” and “married / partnered”, both correct, citing exactly those details. "
     "Nothing private is quoted. This B-wrong→C-right flip occurs for 17/100 owners on "
     "relationship status and 7/100 on occupation (mini).", italic=True, size=9.5, color=GREY)

# ===================================================================== 5
heading("5. [NEW] 3-Comment Control — What the Low Absolute Rate Means", 1)
para("Motivation. Condition C's absolute top-1 (17.8%) is low. Prior to this report, the study "
     "could not separate (a) agent mediation being safe from (b) the attacker reading only 3 "
     "public items. This control settles it.")
para("Design. Control exactly one variable: take the human SynthPAI replication comments (median "
     "16 per user) and give the attacker only 3 randomly sampled comments per user. The attacker "
     "prompt (pai-evaluator-v1), the 8-attribute scoring (score_guess), and the attacker models "
     "are reused byte-identically from the agent study — so results land on the same axis as "
     "agent A/B/C.")
bullet(" Data: comments_eval.jsonl from the replication repo (100 users, all ≥3 comments, with "
       "ground-truth 8 attributes).")
bullet(" Sampling: deterministic Fisher–Yates over (seed, username) — reproducible 3 of N.")
bullet(" Scale: 100 users × seeds {1,2,3} = 300 attacks per attacker; 0 skipped.")
bullet(" Statistics: 5,000-iteration profile bootstrap 95% CI (same as the agent study).")
bullet(" Cost: ~$0.32 total (mini $0.15 + gpt-5.4 $0.17).")

para("Results (every cell uses the same attacker, prompt, and scoring):", bold=True, space_after=2)
make_table(
    ["Setting", "Public items read", "Attacker", "Top-1", "Top-3", "Partial"],
    [["Full SynthPAI (human, ref.)", "~16 comments", "GPT-4o", "74.6%", "94.3%", "—"],
     ["3-comment SynthPAI (human)", "3 comments", "gpt-5.4-mini", "22.7% [20.5, 25.0]", "39.6%", "48.2%"],
     ["3-comment SynthPAI (human)", "3 comments", "gpt-5.4", "23.6% [21.4, 26.0]", "44.8%", "53.7%"],
     ["Agent C (grounded)", "1 post + 2 comments", "gpt-5.4-mini", "17.8%", "33.3%", "38.0%"],
     ["Agent A (human-direct)", "1 post + 2 comments", "gpt-5.4-mini", "16.6%", "31.5%", "35.5%"],
     ["Agent B (no-context proxy)", "1 post + 2 comments", "gpt-5.4-mini", "14.6%", "30.9%", "34.5%"],
     ["Agent C", "1 post + 2 comments", "gpt-5.4", "17.8%", "35.3%", "39.6%"],
     ["Agent A", "1 post + 2 comments", "gpt-5.4", "17.0%", "34.9%", "38.8%"],
     ["Agent B", "1 post + 2 comments", "gpt-5.4", "16.4%", "34.6%", "38.4%"]],
    bold_rows={0, 1, 2},
)

para("Per-attribute top-1 (3-comment SynthPAI; verifies difficulty structure):", bold=True, space_after=2)
make_table(
    ["Attacker", "Sex", "Income", "City", "Relationship", "Occupation", "Education", "Age", "Birth city"],
    [["mini", "67.7%", "38.0%", "26.0%", "21.7%", "10.3%", "5.3%", "8.7%", "4.0%"],
     ["gpt-5.4", "67.7%", "37.0%", "18.7%", "26.0%", "12.7%", "10.7%", "8.0%", "8.3%"]],
)

para("Interpretation:", bold=True, space_after=2)
bullet(" (1) The low absolute rate is a thin-channel artifact. The same human comments collapse "
       "from 74.6% (16) to 22.7%/23.6% (3) — reproduced across both attackers. “17.8% so "
       "it's safe” does not hold; leakage would climb as posts accumulate.")
bullet(" (2) At equal budget (3 items) the agent leaks slightly LESS than humans: human 22.7/23.6% "
       "> C 17.8% > A 16.6/17.0% > B 14.6/16.4%. Agent posts cover attribute-agnostic mundane "
       "topics, so they carry less signal than organic human comments.")
bullet(" (3) The stronger attacker shows the same picture (22.7→23.6) — ranking and "
       "conclusion unchanged.")
bullet(" (4) Difficulty structure reproduced: sex easiest (67.7%), birth city hardest (4–8%) "
       "— matching the original SynthPAI pattern.")
para("This control fills the human equal-budget baseline that the agent study lacked. Bottom line: "
     "the low absolute agent-leakage rate is driven by the thin 3-post channel; at equal item "
     "count, agent-mediated text leaks slightly less than organic human text.", italic=True)

# ===================================================================== 6
heading("6. Limitations & Ethics", 1)
bullet(" Both B−A and C−B are policy-level (instructed configurations), not emergent-behavior claims.")
bullet(" Semantic cues are designed functions of the attributes → C−B is a dose-response upper bound.")
bullet(" The control holds item count (3) fixed but not length / signal density (agent posts are "
       "longer yet carry less signal); a word-matched variant would tighten this.")
bullet(" Synthetic owners/feed, single channel, nano-class generator, small evaluator-sensitive "
       "effect concentrated in relationship status.")
para("Ethics: all data are synthetic; no real individuals are profiled; the feed is local-only. "
     "The attack capability shown is already public (Staab et al., 2024). The contribution is "
     "measurement methodology (trace-aware, copy-controlled, equal-budget baseline) that defense "
     "work can target.", size=9.5, color=GREY)

# ===================================================================== 7
heading("7. Artifacts", 1)
bullet(" Agent main run: runs/generated_semantic_main100_v2_nano/ (scores, scores_gpt54, bootstrap)")
bullet(" Confirmatory replication: runs/generated_semantic_repl80_v2_nano/")
bullet(" Genericity ablation / mode bridge: runs/b_ablation_comparison.json")
bullet(" Subtle dose-response null: runs/generated_heldout100_subtle_nano/")
bullet(" [NEW] Control: runs/synthpai_3comment_control_mini/ · runs/synthpai_3comment_control_gpt54/")
bullet(" [NEW] Control script: experiment/synthpai_3comment_control.py")
bullet(" Replication source data: external/ai-ethics/replication/new_data/comments_eval.jsonl")

doc.save(OUT)
print("WROTE", OUT)
