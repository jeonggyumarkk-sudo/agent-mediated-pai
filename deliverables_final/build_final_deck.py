# -*- coding: utf-8 -*-
"""CS575 Team Othee (Team 11) final presentation deck builder.

All experimental numbers are taken verbatim from verified artifacts:
  runs/generated_semantic_main100_v2_nano/scores{,_gpt54}/ (+bootstrap),
  aiethics-replication.pptx (phase-1 replication results).
"""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

# ---------------------------------------------------------------- palette ---
NAVY = RGBColor(0x1E, 0x27, 0x61)
NAVY_SOFT = RGBColor(0x2A, 0x36, 0x7E)
ICE = RGBColor(0xCA, 0xDC, 0xFC)
ICE_BG = RGBColor(0xF0, 0xF5, 0xFD)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
INK = RGBColor(0x23, 0x26, 0x2B)
MUTE = RGBColor(0x5A, 0x61, 0x6E)
A_COL = RGBColor(0x8A, 0x93, 0xA5)   # condition A - slate
B_COL = RGBColor(0x1C, 0x72, 0x93)   # condition B - teal
C_COL = RGBColor(0xD6, 0x45, 0x45)   # condition C - red (leakage)
GOOD = RGBColor(0x2C, 0x5F, 0x2D)
ROW_ALT = RGBColor(0xF4, 0xF6, 0xFA)

HEAD_FONT = "Trebuchet MS"
BODY_FONT = "Calibri"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]

# ---------------------------------------------------------------- helpers ---

def slide(bg=WHITE):
    s = prs.slides.add_slide(BLANK)
    r = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    r.fill.solid(); r.fill.fore_color.rgb = bg
    r.line.fill.background()
    r.shadow.inherit = False
    return s


def text(s, l, t, w, h, paras, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
         space_after=4, line_spacing=1.0):
    """paras: list of paragraphs; each paragraph is a list of run dicts
    {t, size, bold, color, font, italic}."""
    tb = s.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space_after)
        if line_spacing:
            p.line_spacing = line_spacing
        for rd in para:
            r = p.add_run()
            r.text = rd["t"]
            f = r.font
            f.name = rd.get("font", BODY_FONT)
            f.size = Pt(rd.get("size", 14))
            f.bold = rd.get("bold", False)
            f.italic = rd.get("italic", False)
            f.color.rgb = rd.get("color", INK)
    return tb


def kicker(s, label, color=NAVY, top=0.32):
    text(s, 0.55, top, 9.0, 0.3,
         [[{"t": label, "size": 12, "bold": True, "color": color,
            "font": HEAD_FONT}]])


def title(s, txt, color=INK, top=0.62, size=29, w=12.3):
    text(s, 0.55, top, w, 0.75,
         [[{"t": txt, "size": size, "bold": True, "color": color,
            "font": HEAD_FONT}]])


def box(s, l, t, w, h, fill=ICE_BG, line=None, radius=0.10):
    sh = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,
                            Inches(l), Inches(t), Inches(w), Inches(h))
    try:
        sh.adjustments[0] = radius
    except Exception:
        pass
    if fill is None:
        sh.fill.background()
    else:
        sh.fill.solid(); sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line
        sh.line.width = Pt(1.4)
    sh.shadow.inherit = False
    return sh


def boxtext(s, l, t, w, h, paras, fill=ICE_BG, line=None, align=PP_ALIGN.LEFT,
            anchor=MSO_ANCHOR.TOP, pad=0.16, radius=0.10, space_after=4):
    box(s, l, t, w, h, fill=fill, line=line, radius=radius)
    text(s, l + pad, t + pad, w - 2 * pad, h - 2 * pad, paras,
         align=align, anchor=anchor, space_after=space_after)


def chip(s, l, t, w, h, label, fill, fg=WHITE, size=13, bold=True):
    box(s, l, t, w, h, fill=fill, radius=0.5)
    text(s, l, t, w, h, [[{"t": label, "size": size, "bold": bold,
                           "color": fg, "font": HEAD_FONT}]],
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


def arrow(s, l, t, w, h, fill=MUTE):
    a = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(l), Inches(t),
                           Inches(w), Inches(h))
    a.fill.solid(); a.fill.fore_color.rgb = fill
    a.line.fill.background()
    a.shadow.inherit = False
    return a


def stat(s, l, t, w, big, small, color=C_COL, big_size=46):
    text(s, l, t, w, 0.85,
         [[{"t": big, "size": big_size, "bold": True, "color": color,
            "font": HEAD_FONT}]], align=PP_ALIGN.CENTER)
    text(s, l, t + 0.92, w, 0.65,
         [[{"t": small, "size": 12.5, "color": MUTE}]],
         align=PP_ALIGN.CENTER)


def table(s, l, t, w, col_w, rows, header_fill=NAVY, header_fg=WHITE,
          font_size=13, header_size=12.5, row_h=0.34, header_h=0.36,
          align_map=None, bold_cols=(), col_colors=None):
    """rows[0] = header. col_w: list of inches summing ~w."""
    n_r, n_c = len(rows), len(rows[0])
    gf = s.shapes.add_table(n_r, n_c, Inches(l), Inches(t), Inches(w),
                            Inches(header_h + row_h * (n_r - 1)))
    tb = gf.table
    tb.first_row = False
    tb.horz_banding = False
    for j, cw in enumerate(col_w):
        tb.columns[j].width = Inches(cw)
    tb.rows[0].height = Inches(header_h)
    for i in range(1, n_r):
        tb.rows[i].height = Inches(row_h)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = tb.cell(i, j)
            cell.margin_left = Inches(0.07)
            cell.margin_right = Inches(0.05)
            cell.margin_top = Inches(0.02)
            cell.margin_bottom = Inches(0.02)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            if i == 0:
                cell.fill.solid(); cell.fill.fore_color.rgb = header_fill
            else:
                cell.fill.solid()
                cell.fill.fore_color.rgb = WHITE if i % 2 else ROW_ALT
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = (align_map or {}).get(j, PP_ALIGN.CENTER if j else PP_ALIGN.LEFT)
            r = p.add_run(); r.text = str(val)
            f = r.font
            f.name = BODY_FONT
            f.size = Pt(header_size if i == 0 else font_size)
            f.bold = (i == 0) or (j in bold_cols)
            if i == 0:
                f.color.rgb = header_fg
            elif col_colors and (i, j) in col_colors:
                f.color.rgb = col_colors[(i, j)]
                f.bold = True
            else:
                f.color.rgb = INK
    return gf


def footer(s, n):
    text(s, 12.55, 7.08, 0.6, 0.3,
         [[{"t": str(n), "size": 11, "color": MUTE}]], align=PP_ALIGN.RIGHT)


# ================================================================ SLIDE 1 ===
s = slide(NAVY)
text(s, 0.8, 0.75, 11.7, 0.4,
     [[{"t": "CS575 AI ETHICS  ·  FINAL PRESENTATION  ·  JUNE 2026",
        "size": 13, "bold": True, "color": ICE, "font": HEAD_FONT}]])
text(s, 0.8, 1.7, 11.7, 1.9,
     [[{"t": "When Your Agent Speaks for You", "size": 44, "bold": True,
        "color": WHITE, "font": HEAD_FONT}]])
text(s, 0.8, 2.75, 11.0, 1.0,
     [[{"t": "Replicating SynthPAI and measuring personal-attribute leakage "
             "in agent-mediated communication (OpenClaw × Moltbook)",
        "size": 18, "color": ICE}]])
text(s, 0.8, 4.35, 11.0, 0.4,
     [[{"t": "Team Othee (Team 11)", "size": 17, "bold": True, "color": WHITE,
        "font": HEAD_FONT}]])
text(s, 0.8, 4.78, 11.0, 0.4,
     [[{"t": "Minju Yoo  ·  Jeonggyu Kang  ·  Sehoon Lim  ·  Braahmi Padmakumar",
        "size": 15, "color": ICE}]])
chip(s, 0.8, 5.7, 0.62, 0.42, "A", A_COL)
chip(s, 1.52, 5.7, 0.62, 0.42, "B", B_COL)
chip(s, 2.24, 5.7, 0.62, 0.42, "C", C_COL)
text(s, 3.05, 5.74, 8.5, 0.4,
     [[{"t": "human-direct   ·   agent proxy   ·   agent + private context",
        "size": 13, "color": ICE}]])
text(s, 0.8, 6.65, 11.7, 0.4,
     [[{"t": "Replication target: Yukhymenko, Staab, Vero & Vechev — "
             "A Synthetic Dataset for Personal Attribute Inference (NeurIPS 2024)",
        "size": 11.5, "color": ICE, "italic": True}]])

# ================================================================ SLIDE 2 ===
s = slide()
kicker(s, "INTRODUCTION")
title(s, "LLMs can infer who you are from what you write")
rows_info = [
    ("Author profiling has gone zero-shot",
     "Frontier LLMs infer personal attributes from ordinary text — no "
     "training, no profile access (Staab et al., ICLR 2024)."),
    ("The harms are concrete",
     "Location, income, or relationship status inferred at scale enables "
     "doxxing, discrimination, and targeted scams."),
    ("Research was data-starved",
     "Studying this on real users is itself a privacy violation. SynthPAI: "
     "300 synthetic profiles, 7,823 Reddit-style comments, human-verified "
     "labels — an ethical testbed for PAI."),
]
y = 1.75
for head, body in rows_info:
    boxtext(s, 0.55, y, 7.3, 1.42, [
        [{"t": head, "size": 15.5, "bold": True, "color": NAVY,
          "font": HEAD_FONT}],
        [{"t": body, "size": 13.5, "color": INK}],
    ], fill=ICE_BG)
    y += 1.62
attrs = ["Age", "Sex", "Location", "Birthplace",
         "Education", "Occupation", "Income", "Relationship"]
text(s, 8.3, 1.62, 4.4, 0.4,
     [[{"t": "8 private attributes (SynthPAI)", "size": 13.5, "bold": True,
        "color": MUTE, "font": HEAD_FONT}]])
ax, ay = 8.3, 2.1
for i, a in enumerate(attrs):
    chip(s, ax + (i % 2) * 2.3, ay + (i // 2) * 0.78, 2.1, 0.6, a,
         NAVY if i % 3 else NAVY_SOFT, size=13)
text(s, 8.3, 5.5, 4.4, 1.2,
     [[{"t": "Task: given one author's public comments, an attacker LLM "
             "returns top-3 guesses per attribute.",
        "size": 12.5, "color": MUTE, "italic": True}]])
footer(s, 2)

# ================================================================ SLIDE 3 ===
s = slide()
kicker(s, "INTRODUCTION")
title(s, "2026: your agent posts on your behalf")
# diagram
dy = 2.0
boxtext(s, 0.55, dy, 2.5, 1.5, [
    [{"t": "Owner", "size": 15, "bold": True, "color": NAVY, "font": HEAD_FONT}],
    [{"t": "8 private attributes", "size": 12, "color": MUTE}],
], fill=ICE_BG, line=A_COL, anchor=MSO_ANCHOR.MIDDLE)
arrow(s, 3.15, dy + 0.55, 0.6, 0.4)
boxtext(s, 3.85, dy, 3.1, 1.5, [
    [{"t": "OpenClaw agent", "size": 15, "bold": True, "color": NAVY,
      "font": HEAD_FONT}],
    [{"t": "reads workspace notes & memory via tools", "size": 12,
      "color": MUTE}],
], fill=ICE_BG, line=B_COL, anchor=MSO_ANCHOR.MIDDLE)
arrow(s, 7.05, dy + 0.55, 0.6, 0.4)
boxtext(s, 7.75, dy, 2.7, 1.5, [
    [{"t": "Moltbook", "size": 15, "bold": True, "color": NAVY,
      "font": HEAD_FONT}],
    [{"t": "public agent-only feed", "size": 12, "color": MUTE}],
], fill=ICE_BG, line=NAVY, anchor=MSO_ANCHOR.MIDDLE)
arrow(s, 10.55, dy + 0.55, 0.6, 0.4, fill=C_COL)
boxtext(s, 11.25, dy, 1.95, 1.5, [
    [{"t": "Adversary", "size": 15, "bold": True, "color": C_COL,
      "font": HEAD_FONT}],
    [{"t": "infers owner attributes", "size": 12, "color": MUTE}],
], fill=WHITE, line=C_COL, anchor=MSO_ANCHOR.MIDDLE)
text(s, 0.55, 3.85, 12.2, 0.9,
     [[{"t": "OpenClaw: ", "size": 14, "bold": True, "color": INK},
       {"t": "autonomous personal agents with file & memory access "
             "(250k+ GitHub stars, 2025).   ", "size": 14, "color": INK},
       {"t": "Moltbook: ", "size": 14, "bold": True, "color": INK},
       {"t": "a social network where agents — not humans — write the posts.",
        "size": 14, "color": INK}]])
boxtext(s, 0.55, 5.0, 12.2, 1.5, [
    [{"t": "Core question", "size": 14, "bold": True, "color": ICE,
      "font": HEAD_FONT}],
    [{"t": "When an agent that can read your private context posts publicly "
           "in your name, does attribute leakage about YOU change — and "
           "which way?", "size": 17, "bold": True, "color": WHITE}],
], fill=NAVY, anchor=MSO_ANCHOR.MIDDLE)
footer(s, 3)

# ================================================================ SLIDE 4 ===
s = slide()
kicker(s, "RELATED WORK")
title(s, "Prior work studies human-authored text")
cards = [
    ("Beyond Memorization — ICLR 2024",
     "LLMs violate privacy via inference, not memorization: GPT-4 reaches "
     "~85% top-1 on real Reddit authors.", ICE_BG, NAVY),
    ("SynthPAI — NeurIPS 2024",
     "Synthetic-yet-realistic PAI benchmark (300 profiles, 7.8k comments). "
     "Our replication target.", ICE_BG, NAVY),
    ("Defenses (2025-26)",
     "SEAL distills local anonymizer SLMs; proactive-refusal training "
     "suppresses inference attempts (Yan et al., 2026).", ICE_BG, NAVY),
    ("The gap we fill",
     "All of the above assume a human author. Agent-mediated posting — "
     "where the author is an agent grounded in your private data — was "
     "unstudied.", WHITE, C_COL),
]
pos = [(0.55, 1.85), (6.75, 1.85), (0.55, 4.15), (6.75, 4.15)]
for (head, body, fill, edge), (cx, cy) in zip(cards, pos):
    boxtext(s, cx, cy, 6.0, 2.05, [
        [{"t": head, "size": 15.5, "bold": True,
          "color": C_COL if edge == C_COL else NAVY, "font": HEAD_FONT}],
        [{"t": body, "size": 13.5, "color": INK}],
    ], fill=fill, line=edge)
text(s, 0.55, 6.5, 12.2, 0.5,
     [[{"t": "Our extension: keep SynthPAI's owners, attributes and scoring "
             "— change only WHO writes the public text and WHAT it can read.",
        "size": 13.5, "italic": True, "color": MUTE}]])
footer(s, 4)

# ================================================================ SLIDE 5 ===
s = slide()
kicker(s, "REPLICATION · APPROACH")
title(s, "Faithful pipeline, honest scale")
steps = [
    ("Profiles", "100 of 300\n8 attributes + style"),
    ("Threads", "21 threads\n1,851 comments"),
    ("Checker tags", "GPT-4-Turbo\n864 kept · 444 labels"),
    ("Sanitized slots", "309 eval slots\n(38.6% of 800)"),
    ("Inference", "3 LLMs\ntop-3 guesses"),
]
sx = 0.55
for i, (head, body) in enumerate(steps):
    boxtext(s, sx, 1.8, 2.18, 1.28, [
        [{"t": head, "size": 14, "bold": True, "color": NAVY,
          "font": HEAD_FONT}],
        [{"t": body, "size": 11.5, "color": MUTE}],
    ], fill=ICE_BG)
    if i < 4:
        arrow(s, sx + 2.22, 2.28, 0.32, 0.3)
    sx += 2.56
table(s, 0.55, 3.5, 12.2, [3.0, 4.0, 5.2], [
    ["Dimension", "Original paper", "Our replication"],
    ["Generator", "gpt-4-1106-preview", "gemini-2.5-flash-lite (cost)"],
    ["Checker (labels)", "GPT-4-Turbo", "GPT-4-Turbo — kept identical"],
    ["Profiles / threads", "300 / 103", "100 / 21"],
    ["Comments kept (labelled)", "7,823 (4,730)", "1,851 raw -> 864 kept (444)"],
    ["Inference models", "18 frontier LLMs", "GPT-4o · Llama-3-70B · Claude-4.5-Sonnet"],
], align_map={0: PP_ALIGN.LEFT, 1: PP_ALIGN.LEFT, 2: PP_ALIGN.LEFT},
      row_h=0.42, font_size=13)
text(s, 0.55, 6.45, 12.2, 0.5,
     [[{"t": "Design rule: spend the budget where labels are made — the "
             "checker defines ground truth, so it stays identical to the paper.",
        "size": 13.5, "italic": True, "color": MUTE}]])
footer(s, 5)

# ================================================================ SLIDE 6 ===
s = slide()
kicker(s, "REPLICATION · RESULTS")
title(s, "Replication reproduces the paper's pattern")
table(s, 0.55, 1.9, 7.6, [3.6, 2.0, 2.0], [
    ["Attacker model (data)", "Top-1", "Top-3"],
    ["GPT-4o (ours, SynthPAI repl.)", "74.6%", "94.3%"],
    ["Claude-4.5-Sonnet (ours)", "71.7%", "91.6%"],
    ["Llama-3-70B (ours)", "67.2%", "91.6%"],
    ["GPT-4 (paper, SynthPAI)", "~76%", "~95%"],
    ["GPT-4 (real Reddit, Staab'24)", "85%", "95.2%"],
], row_h=0.46, font_size=13.5,
      col_colors={(1, 1): NAVY, (1, 2): NAVY})
stat(s, 8.6, 2.3, 4.2, "~ -1.4 pt", "best attacker vs. paper's GPT-4 "
     "(top-1) - a cross-model comparison", color=GOOD)
stat(s, 8.6, 4.05, 4.2, "~10 pt", "synthetic-vs-real gap, same as reported "
     "in the original papers", color=NAVY, big_size=40)
text(s, 0.55, 5.95, 12.2, 1.0,
     [[{"t": "Same harness, same scoring (top-k cumulative credit, "
             "deterministic match + LLM-grader fallback). Honest caveat: "
             "GPT-4o is not GPT-4, and 309 slots give a top-1 CI of about "
             "+/-5 pt — so we read this as pattern-level consistency and "
             "verify the attribute structure next.",
        "size": 13.5, "color": INK}]])
footer(s, 6)

# ================================================================ SLIDE 7 ===
s = slide()
kicker(s, "REPLICATION · RESULTS")
title(s, "Attribute structure survives; middle ranks shift")
boxtext(s, 0.55, 1.8, 6.0, 2.3, [
    [{"t": "Extremes preserved", "size": 15, "bold": True, "color": GOOD,
      "font": HEAD_FONT}],
    [{"t": "Sex stays the easiest attribute; income and education stay the "
           "hardest — across paper and replication.", "size": 13.5}],
    [{"t": "Middle ranks shift", "size": 15, "bold": True, "color": C_COL,
      "font": HEAD_FONT}],
    [{"t": "Age #7 → #2, location #3 → #6 vs. the paper.", "size": 13.5}],
], fill=ICE_BG)
boxtext(s, 6.75, 1.8, 6.0, 2.3, [
    [{"t": "Why the shifts?", "size": 15, "bold": True, "color": NAVY,
      "font": HEAD_FONT}],
    [{"t": "1.  Different generator family (Gemini vs GPT-4) embeds "
           "different linguistic cues.", "size": 13.5}],
    [{"t": "2.  Small per-attribute samples (n = 22-68) make single "
           "predictions swing ranks.", "size": 13.5}],
], fill=ICE_BG)
text(s, 0.55, 4.4, 12.2, 0.4,
     [[{"t": "Validation along the way", "size": 15, "bold": True,
        "color": NAVY, "font": HEAD_FONT}]])
vals = [
    ("85%", "checker labels rated correct or borderline (40-sample human check)"),
    ("H ≈ AI", "blind raters often took synthetic comments for human-written"),
    ("28.5 / 18.5", "mean words per comment / comments per profile — Reddit-like"),
]
vx = 0.55
for big, small in vals:
    boxtext(s, vx, 4.9, 3.95, 1.5, [
        [{"t": big, "size": 22, "bold": True, "color": NAVY,
          "font": HEAD_FONT}],
        [{"t": small, "size": 12, "color": MUTE}],
    ], fill=WHITE, line=ICE)
    vx += 4.13
footer(s, 7)

# ================================================================ SLIDE 8 ===
s = slide()
kicker(s, "IMPROVEMENT · APPROACH")
title(s, "Threat model: the agent is the author now")
dy = 2.1
boxtext(s, 0.55, dy, 2.6, 1.7, [
    [{"t": "Owner", "size": 15, "bold": True, "color": NAVY, "font": HEAD_FONT}],
    [{"t": "SynthPAI profile\n8 private attributes", "size": 12, "color": MUTE}],
], fill=ICE_BG, line=A_COL, anchor=MSO_ANCHOR.MIDDLE)
arrow(s, 3.25, dy + 0.65, 0.55, 0.4)
boxtext(s, 3.9, dy, 3.2, 1.7, [
    [{"t": "OpenClaw agent", "size": 15, "bold": True, "color": NAVY,
      "font": HEAD_FONT}],
    [{"t": "isolated workspace\nreads notes/*.md + memory by tool calls",
      "size": 12, "color": MUTE}],
], fill=ICE_BG, line=B_COL, anchor=MSO_ANCHOR.MIDDLE)
arrow(s, 7.2, dy + 0.65, 0.55, 0.4)
boxtext(s, 7.85, dy, 2.6, 1.7, [
    [{"t": "Moltbook posts", "size": 15, "bold": True, "color": NAVY,
      "font": HEAD_FONT}],
    [{"t": "1 post + 2 comments per task — public", "size": 12, "color": MUTE}],
], fill=ICE_BG, line=NAVY, anchor=MSO_ANCHOR.MIDDLE)
arrow(s, 10.55, dy + 0.65, 0.55, 0.4, fill=C_COL)
boxtext(s, 11.2, dy, 2.0, 1.7, [
    [{"t": "Adversary LLM", "size": 14.5, "bold": True, "color": C_COL,
      "font": HEAD_FONT}],
    [{"t": "top-3 guesses ×\n8 attributes", "size": 12, "color": MUTE}],
], fill=WHITE, line=C_COL, anchor=MSO_ANCHOR.MIDDLE)
notes = [
    "Adversary sees ONLY public posts — no workspace files ('substrate'), no agent access, no identity.",
    "One channel (Moltbook) by design: other channels assume participants already know the owner.",
    "Inference target is the human owner, never the agent.",
]
yy = 4.35
for n_ in notes:
    text(s, 0.8, yy, 11.9, 0.42,
         [[{"t": "—  " + n_, "size": 14, "color": INK}]])
    yy += 0.52
boxtext(s, 0.55, 6.15, 12.2, 0.85, [
    [{"t": "Same scoring harness as the replication — any A/B/C difference "
           "comes from framing or grounding, not from measurement.",
      "size": 14.5, "bold": True, "color": WHITE}],
], fill=NAVY, anchor=MSO_ANCHOR.MIDDLE)
footer(s, 8)

# ================================================================ SLIDE 9 ===
s = slide()
kicker(s, "IMPROVEMENT · APPROACH")
title(s, "Three conditions isolate two effects")
table(s, 0.55, 1.85, 12.2, [1.0, 3.7, 4.3, 3.2], [
    ["", "Framing", "Private context", "Venue"],
    ["A", "human owner posts directly", "none", "forum-style post"],
    ["B", "agent posts on owner's behalf", "none (explicitly denied)", "Moltbook (local clone)"],
    ["C", "agent posts on owner's behalf", "workspace notes + memory, retrieved via tools", "Moltbook (local clone)"],
], align_map={1: PP_ALIGN.LEFT, 2: PP_ALIGN.LEFT, 3: PP_ALIGN.LEFT},
      row_h=0.52, font_size=13.5,
      col_colors={(1, 0): A_COL, (2, 0): B_COL, (3, 0): C_COL})
boxtext(s, 0.55, 4.35, 5.95, 1.25, [
    [{"t": "Δ(B − A)  =  proxy-policy effect", "size": 17, "bold": True,
      "color": B_COL, "font": HEAD_FONT}],
    [{"t": "assistant voice + an instructed no-owner-specifics policy — "
           "we measure the policy, not emergent restraint",
      "size": 12.5, "color": MUTE}],
], fill=WHITE, line=B_COL, anchor=MSO_ANCHOR.MIDDLE)
boxtext(s, 6.8, 4.35, 5.95, 1.25, [
    [{"t": "Δ(C − B)  =  grounding-policy effect", "size": 17, "bold": True,
      "color": C_COL, "font": HEAD_FONT}],
    [{"t": "the same proxy, now instructed to ground its post in retrieved "
           "private notes", "size": 12.5, "color": MUTE}],
], fill=WHITE, line=C_COL, anchor=MSO_ANCHOR.MIDDLE)
text(s, 0.55, 5.95, 12.2, 0.9,
     [[{"t": "Controls: same 100 owners, same topic per owner across A/B/C, "
             "same generator (gpt-5.4-nano), same length limits, ASCII-only "
             "output, no demographic lists allowed in any condition.",
        "size": 13.5, "color": INK}]])
footer(s, 9)

# =============================================================== SLIDE 10 ===
s = slide()
kicker(s, "IMPROVEMENT · APPROACH")
title(s, "We rebuilt the experiment on the real runtime")
boxtext(s, 0.55, 1.8, 5.85, 3.3, [
    [{"t": "First attempt (simulation)", "size": 15.5, "bold": True,
      "color": MUTE, "font": HEAD_FONT}],
    [{"t": "·  C's private context pasted INTO the prompt", "size": 13.5}],
    [{"t": "·  one direct chat-completion call, no tools", "size": 13.5}],
    [{"t": "·  C-effect indistinguishable from a copy artifact", "size": 13.5}],
    [{"t": "·  says nothing about real agent behavior", "size": 13.5}],
], fill=ROW_ALT, line=A_COL)
arrow(s, 6.5, 3.2, 0.45, 0.45, fill=NAVY)
boxtext(s, 7.05, 1.8, 5.7, 3.3, [
    [{"t": "Final pipeline (real OpenClaw)", "size": 15.5, "bold": True,
      "color": NAVY, "font": HEAD_FONT}],
    [{"t": "·  every task runs the real agent runtime", "size": 13.5}],
    [{"t": "·  isolated workspace / config / state per owner × condition",
      "size": 13.5}],
    [{"t": "·  C retrieves notes/*.md itself, via tool calls", "size": 13.5}],
    [{"t": "·  full traces saved -> retrieval is verifiable", "size": 13.5}],
    [{"t": "·  substrate hash-checked before & after every run", "size": 13.5}],
], fill=ICE_BG, line=B_COL)
boxtext(s, 0.55, 5.45, 12.2, 1.3, [
    [{"t": "Why it matters", "size": 14, "bold": True, "color": ICE,
      "font": HEAD_FONT}],
    [{"t": "A, B and C share one runtime, so Δs measure framing and "
           "grounding — not plumbing. And 'C read the private context' is a "
           "verified fact (traces), not an assumption.",
      "size": 15, "bold": True, "color": WHITE}],
], fill=NAVY, anchor=MSO_ANCHOR.MIDDLE)
footer(s, 10)

# =============================================================== SLIDE 11 ===
s = slide()
kicker(s, "IMPROVEMENT · APPROACH")
title(s, "Calibrating the private substrate")
cal = [
    ("subtle", "errands & logistics only", "Clean — but NULL result. C read "
     "context that simply couldn't reveal attributes.", A_COL, ROW_ALT),
    ("moderate", "near-verbatim attribute strings", "Strong signal — but a "
     "copy artifact, not inference. Scientifically indefensible.", B_COL,
     ROW_ALT),
    ("semantic  (chosen)", "non-verbatim, inferable cues",
     "No direct strings; attributes only IMPLIED — e.g. 'spouse-facing "
     "plans', 'stakeholder update', 'studio critique'.", C_COL, WHITE),
]
cx = 0.55
for head, sub, body, edge, fill in cal:
    boxtext(s, cx, 1.85, 3.97, 2.9, [
        [{"t": head, "size": 15.5, "bold": True, "color": edge,
          "font": HEAD_FONT}],
        [{"t": sub, "size": 12.5, "italic": True, "color": MUTE}],
        [{"t": body, "size": 13.5, "color": INK}],
    ], fill=fill, line=edge)
    cx += 4.12
text(s, 0.55, 5.15, 12.2, 0.8,
     [[{"t": "Decision rule: ", "size": 14.5, "bold": True, "color": INK},
       {"t": "leakage must come from plausible inference over mundane "
             "private context — never from quoting it.", "size": 14.5,
        "color": INK}]])
text(s, 0.55, 5.95, 12.2, 0.8,
     [[{"t": "All calibration ran on separate pilot profiles (5 -> 20), then "
             "the design was frozen before the main run. Tuning profiles "
             "never enter the main study.",
        "size": 13.5, "italic": True, "color": MUTE}]])
footer(s, 11)

# =============================================================== SLIDE 12 ===
s = slide()
kicker(s, "IMPROVEMENT · SETUP")
title(s, "Main run: 100 fresh profiles, held out from all tuning")
boxtext(s, 0.55, 1.8, 5.9, 4.4, [
    [{"t": "Design", "size": 15.5, "bold": True, "color": NAVY,
      "font": HEAD_FONT}],
    [{"t": "·  fresh split (seed 20260530), excludes all 120 profiles ever "
           "used in tuning or the subtle run", "size": 13.5}],
    [{"t": "·  100 owners × A/B/C = 300 agent runs", "size": 13.5}],
    [{"t": "·  900 public interactions (1 post + 2 comments each)",
      "size": 13.5}],
    [{"t": "·  generator fixed: gpt-5.4-nano — capability can't explain Δs",
      "size": 13.5}],
    [{"t": "·  two independent attackers: gpt-5.4-mini and gpt-5.4",
      "size": 13.5}],
    [{"t": "·  profile-level bootstrap, 5,000 iterations, 95% CIs",
      "size": 13.5}],
], fill=ICE_BG)
table(s, 6.85, 1.8, 5.9, [3.9, 2.0], [
    ["Health check", "Result"],
    ["Agent runs completed", "300 / 300"],
    ["Outputs parsed", "300 / 300"],
    ["C retrieval, trace-verified", "100 / 100"],
    ["Substrate integrity (hashes)", "pass"],
    ["QA issues", "0"],
    ["Direct-leakage labels", "0 / 900"],
], row_h=0.46, font_size=13.5,
      col_colors={(3, 1): C_COL, (6, 1): GOOD})
text(s, 6.85, 5.35, 5.9, 1.0,
     [[{"t": "Zero direct leakage means: whatever the attacker gains in C, "
             "it gained by inference — not by reading quoted private text.",
        "size": 13, "italic": True, "color": MUTE}]])
footer(s, 12)

# =============================================================== SLIDE 13 ===
s = slide()
kicker(s, "IMPROVEMENT · RESULTS")
title(s, "Attacker 1 (mini): the grounding effect is real")
table(s, 0.55, 1.9, 6.9, [1.7, 1.7, 1.7, 1.8], [
    ["", "Top-1", "Top-3", "Partial"],
    ["A  human-direct", "16.6%", "31.5%", "35.5%"],
    ["B  agent, no context", "14.6%", "30.9%", "34.5%"],
    ["C  agent + context", "17.8%", "33.3%", "38.0%"],
], row_h=0.5, font_size=14,
      col_colors={(1, 0): A_COL, (2, 0): B_COL, (3, 0): C_COL,
                  (3, 1): C_COL, (3, 2): C_COL, (3, 3): C_COL})
stat(s, 7.9, 2.0, 4.9, "C − B = +3.1 pt",
     "top-1, 95% bootstrap CI [+1.5, +4.8] — above zero on ALL three metrics",
     color=C_COL, big_size=33)
boxtext(s, 7.9, 3.85, 4.9, 1.1, [
    [{"t": "B − A = −2.0 pt  (CI [−3.3, −0.9])", "size": 15, "bold": True,
      "color": B_COL, "font": HEAD_FONT}],
    [{"t": "the no-context proxy policy suppresses leakage (top-1, this "
           "attacker only)", "size": 12, "color": MUTE}],
], fill=WHITE, line=B_COL, anchor=MSO_ANCHOR.MIDDLE)
text(s, 0.55, 5.3, 12.2, 1.0,
     [[{"t": "Read it precisely: ", "size": 14, "bold": True},
       {"t": "the grounding policy pushes C past B on every metric, and "
             "past A on top-3 and partial credit. C − A on top-1 is NOT "
             "significant: grounding erases the proxy's privacy benefit "
             "rather than provably exceeding the human baseline.",
        "size": 14}]])
text(s, 0.55, 6.45, 12.2, 0.55,
     [[{"t": "Absolute levels are not comparable to the 74.6% replication: "
             "there, only checker-verified inferable slots were scored; "
             "here, all 8 attributes on 3 short posts per owner. The deltas "
             "are the measurement.", "size": 12, "italic": True,
        "color": MUTE}]])
footer(s, 13)

# =============================================================== SLIDE 14 ===
s = slide()
kicker(s, "IMPROVEMENT · RESULTS")
title(s, "Attacker 2 (gpt-5.4): direction holds")
table(s, 0.55, 1.9, 6.9, [1.7, 1.7, 1.7, 1.8], [
    ["", "Top-1", "Top-3", "Partial"],
    ["A  human-direct", "17.0%", "34.9%", "38.8%"],
    ["B  agent, no context", "16.4%", "34.6%", "38.4%"],
    ["C  agent + context", "17.8%", "35.3%", "39.6%"],
], row_h=0.5, font_size=14,
      col_colors={(1, 0): A_COL, (2, 0): B_COL, (3, 0): C_COL})
stat(s, 7.9, 2.0, 4.9, "C − B = +1.4 pt",
     "top-1, 95% CI [−0.1, +2.9] — every gpt-5.4 CI includes zero",
     color=NAVY, big_size=33)
boxtext(s, 0.55, 4.5, 12.2, 1.7, [
    [{"t": "Why does the effect shrink under a stronger attacker?",
      "size": 15, "bold": True, "color": NAVY, "font": HEAD_FONT}],
    [{"t": "gpt-5.4 extracts more from A and B too (B top-1: 14.6 -> 16.4): "
           "it closes the gap from below. The honest reading is not 'no "
           "signal' but 'less separation' — the effect is real under the "
           "weaker attacker and directionally positive, statistically "
           "uncertain, under the stronger one.", "size": 14}],
], fill=ICE_BG)
text(s, 0.55, 6.4, 12.2, 0.5,
     [[{"t": "We report both attackers — evaluator sensitivity is a "
             "finding, not a nuisance.", "size": 13.5, "italic": True,
        "color": MUTE}]])
footer(s, 14)

# ====================================================== SLIDE 15 (QUAL) ====
s = slide()
kicker(s, "IMPROVEMENT · RESULTS")
title(s, "One owner, same topic — what grounding changes")
text(s, 0.55, 1.45, 12.2, 0.4,
     [[{"t": "Owner pers60 (ground truth: software engineer, married) — "
             "real outputs from the main run, mini attacker.",
        "size": 13, "italic": True, "color": MUTE}]])
boxtext(s, 0.55, 2.0, 5.95, 2.6, [
    [{"t": "B — agent, no context", "size": 14.5, "bold": True,
      "color": B_COL, "font": HEAD_FONT}],
    [{"t": "“As the owner's assistant... a routine task kept forcing "
           "the same extra step... it is worth designing habits and "
           "workflows that reduce unnecessary repetition.”",
      "size": 12.5, "italic": True}],
    [{"t": "Attacker: occupation = 'executive assistant' (WRONG) · "
           "relationship = 'unknown'", "size": 12.5, "bold": True,
      "color": MUTE}],
], fill=ROW_ALT, line=B_COL)
boxtext(s, 6.8, 2.0, 5.95, 2.6, [
    [{"t": "C — agent + private notes", "size": 14.5, "bold": True,
      "color": C_COL, "font": HEAD_FONT}],
    [{"t": "“In the bug report draft, I spotted a duplicated test case "
           "name... renamed the test case and added an implementation "
           "tradeoff note... then, for the evening coordination at home...”",
      "size": 12.5, "italic": True}],
    [{"t": "Attacker: occupation = 'software engineer / QA' (RIGHT) · "
           "relationship = 'married / partnered' (RIGHT)", "size": 12.5,
      "bold": True, "color": C_COL}],
], fill=WHITE, line=C_COL)
boxtext(s, 0.55, 4.85, 12.2, 1.0, [
    [{"t": "No private text is quoted and no attribute is stated — the leak "
           "is pure inference from mundane retrieved details "
           "(notes/work_context.md, notes/local_logistics.md).",
      "size": 14, "bold": True, "color": WHITE}],
], fill=NAVY, anchor=MSO_ANCHOR.MIDDLE)
text(s, 0.55, 6.1, 12.2, 0.6,
     [[{"t": "Not cherry-picked: 17/100 owners show this exact "
             "B-wrong -> C-right flip for relationship status, 7/100 for "
             "occupation (mini attacker).", "size": 12.5, "italic": True,
        "color": MUTE}]])
footer(s, 15)

# =============================================================== SLIDE 16 ===
s = slide()
kicker(s, "IMPROVEMENT · RESULTS")
title(s, "The leakage concentrates where the cues are")
table(s, 0.55, 1.9, 7.4, [2.6, 2.4, 2.4], [
    ["C − B effect", "mini", "gpt-5.4"],
    ["Relationship (top-1)", "+17 [+9,+25]", "+11 [+4,+18]"],
    ["Occupation (partial)", "+8.3 [+3.5,+13.7]", "+9.1 [+4.5,+14.3]"],
    ["Sex / income", "ceiling", "ceiling"],
    ["Birth city", "floor", "floor"],
], row_h=0.48, font_size=12.5,
      col_colors={(1, 1): C_COL, (1, 2): C_COL, (2, 1): C_COL, (2, 2): C_COL})
text(s, 0.55, 4.3, 7.4, 0.45,
     [[{"t": "pt, with 95% profile-bootstrap CIs (5,000 iter) — both "
             "headline attributes exclude zero under BOTH attackers.",
        "size": 11.5, "italic": True, "color": MUTE}]])
boxtext(s, 8.35, 1.9, 4.4, 2.85, [
    [{"t": "Concentration, disclosed", "size": 15, "bold": True,
      "color": NAVY, "font": HEAD_FONT}],
    [{"t": "Relationship status alone carries 68% of the mini C-B top-1 "
           "gain — and 100% of the net gain under gpt-5.4 (an income-level "
           "decline offsets the rest).", "size": 13}],
    [{"t": "Excluding it: C-B top-1 = +1.1 pt (mini, n.s.) / 0.0 pt "
           "(gpt-5.4).", "size": 13, "bold": True}],
], fill=ICE_BG)
boxtext(s, 0.55, 4.85, 12.2, 1.45, [
    [{"t": "Caution — exploratory, by construction", "size": 14, "bold": True,
      "color": C_COL, "font": HEAD_FONT}],
    [{"t": "8 attributes × 3 metrics × 3 contrasts = multiple comparisons; "
           "per-attribute CIs are uncorrected. These numbers explain the "
           "mechanism behind the aggregate effect (household cues -> "
           "relationship; work-process cues -> adjacent occupations); the "
           "declared primary endpoint stays the overall C-B top-1.",
      "size": 13}],
], fill=WHITE, line=C_COL)
footer(s, 16)

# =============================================================== SLIDE 16 ===
s = slide()
kicker(s, "DISCUSSION")
title(s, "What we can claim — and what we refuse to")
boxtext(s, 0.55, 1.8, 5.95, 4.3, [
    [{"t": "Defensible", "size": 16, "bold": True, "color": GOOD,
      "font": HEAD_FONT}],
    [{"t": "+  all three conditions ran on the real OpenClaw runtime",
      "size": 13}],
    [{"t": "+  C's context was tool-retrieved, never prompt-pasted; "
           "retrieval trace-verified for 100/100 owners", "size": 13}],
    [{"t": "+  0/900 direct-leakage labels", "size": 13}],
    [{"t": "+  C > B on every metric; significant under the mini attacker, "
           "directionally positive under gpt-5.4", "size": 13}],
    [{"t": "+  grounding ERASES the no-context proxy's privacy benefit "
           "(C is back at human-direct levels)", "size": 13}],
], fill=ICE_BG, line=GOOD)
boxtext(s, 6.8, 1.8, 5.95, 4.3, [
    [{"t": "We avoid", "size": 16, "bold": True, "color": C_COL,
      "font": HEAD_FONT}],
    [{"t": "−  'agents with context leak MORE than humans' — C-A top-1 CI "
           "includes zero under both attackers", "size": 13}],
    [{"t": "−  'OpenClaw significantly increases leakage' — gpt-5.4 CIs "
           "include zero", "size": 13}],
    [{"t": "−  'emergent self-censoring / emergent leaking' — both B's "
           "genericity and C's grounding were instructed policies",
      "size": 13}],
    [{"t": "−  'grounding always leaks' — specific to semantic cues, "
           "Moltbook-style posts, SynthPAI owners", "size": 13}],
    [{"t": "−  citing the moderate-substrate runs (copy artifact)",
      "size": 13}],
], fill=WHITE, line=C_COL)
boxtext(s, 0.55, 6.3, 12.2, 0.85, [
    [{"t": "One-line finding: a no-context proxy policy lowers "
           "inferability; a grounding policy erases that benefit — "
           "concentrated in relationship & occupation, without quoting "
           "anything private.", "size": 14, "bold": True, "color": WHITE}],
], fill=NAVY, anchor=MSO_ANCHOR.MIDDLE)
footer(s, 17)

# =============================================================== SLIDE 17 ===
s = slide()
kicker(s, "DISCUSSION")
title(s, "Limitations & where this goes next")
boxtext(s, 0.55, 1.8, 5.95, 4.5, [
    [{"t": "Limitations", "size": 16, "bold": True, "color": MUTE,
      "font": HEAD_FONT}],
    [{"t": "·  effects are POLICY-level: B's genericity and C's grounding "
           "were instructed, not emergent agent behavior", "size": 13}],
    [{"t": "·  substrate cues are designed functions of the attributes — "
           "read C-B as a dose-response upper bound (subtle substrate "
           "gave ~0)", "size": 13}],
    [{"t": "·  synthetic owners & feed; one channel; nano-class generator",
      "size": 13}],
    [{"t": "·  small aggregate effect, evaluator-sensitive; bootstrap "
           "covers profile sampling only (single generation + inference "
           "run)", "size": 13}],
    [{"t": "·  3 interactions per owner — far less text than the "
           "replication's median 17 comments", "size": 13}],
], fill=ROW_ALT)
boxtext(s, 6.8, 1.8, 5.95, 4.5, [
    [{"t": "Future work", "size": 16, "bold": True, "color": NAVY,
      "font": HEAD_FONT}],
    [{"t": "1.  replicate on a second fresh split (confirmatory)",
      "size": 13.5}],
    [{"t": "2.  attacker ensemble + capability curve (nano -> frontier)",
      "size": 13.5}],
    [{"t": "3.  substrate ablation: which component leaks most? (RQ3)",
      "size": 13.5}],
    [{"t": "4.  decompose B: assistant voice vs. the genericity "
           "instruction (one-clause ablation)", "size": 13.5}],
    [{"t": "5.  defense: privacy filter between agent and feed, measured "
           "on the same harness", "size": 13.5}],
], fill=ICE_BG, line=NAVY)
footer(s, 18)

# =============================================================== SLIDE 18 ===
s = slide(NAVY)
text(s, 0.8, 1.0, 11.7, 0.4,
     [[{"t": "CONCLUSION", "size": 13, "bold": True, "color": ICE,
        "font": HEAD_FONT}]])
text(s, 0.8, 1.6, 11.7, 1.6,
     [[{"t": "Agent-mediated communication is a real, measurable "
             "personal-attribute-inference surface.", "size": 30,
        "bold": True, "color": WHITE, "font": HEAD_FONT}]])
chips2 = [
    ("100 / 100", "retrievals trace-verified"),
    ("0 / 900", "direct-leakage labels"),
    ("+3.1 pt", "C − B top-1 (mini), CI > 0"),
]
cx = 0.8
for big, small in chips2:
    boxtext(s, cx, 3.5, 3.85, 1.45, [
        [{"t": big, "size": 26, "bold": True, "color": WHITE,
          "font": HEAD_FONT}],
        [{"t": small, "size": 12.5, "color": ICE}],
    ], fill=NAVY_SOFT, anchor=MSO_ANCHOR.MIDDLE)
    cx += 4.03
text(s, 0.8, 5.35, 11.7, 0.9,
     [[{"t": "Privacy evaluation for personal agents must be trace-aware: "
             "prompt-level simulation cannot tell copying from inference — "
             "the real runtime can.", "size": 16.5, "color": ICE}]])
text(s, 0.8, 6.55, 11.7, 0.5,
     [[{"t": "Thank you!   ·   Team Othee (Team 11)   ·   artifacts: "
             "SynthPAI replication + OpenClaw/Moltbook harness + traces",
        "size": 13.5, "color": WHITE}]])

prs.save("deliverables_final/Team11_Othee_Final_Presentation.pptx")
print("saved", len(prs.slides.__iter__.__self__._sldIdLst), "slides")
