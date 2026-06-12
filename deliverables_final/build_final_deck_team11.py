# -*- coding: utf-8 -*-
"""CS575 final deck rebuilt on the team's own design schema (Team 11.pptx).

Uses the team template as the base file: its slide masters, layouts, theme,
fonts (Arial), slide size (10 x 5.625 in) and slide-number placeholder are
inherited. All 26 template slides are removed and the final-presentation
content is rebuilt with the template's layouts:
  TITLE for the cover, SECTION_HEADER for dividers, TITLE_ONLY for content.
All numbers identical to the verified artifacts.
"""
import shutil
from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

HERE = Path(__file__).resolve().parent
TEMPLATE = Path(r"C:\Users\Jeonggyu Mark Kang\Downloads\Team 11.pptx")
OUT = HERE / "Team11_Othee_Final_Presentation.pptx"
shutil.copy(TEMPLATE, OUT)

prs = Presentation(str(OUT))

# ---- remove all template slides (keep masters/layouts/theme) ----
xml_slides = prs.slides._sldIdLst
for sld in list(xml_slides):
    rId = sld.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
    prs.part.drop_rel(rId)
    xml_slides.remove(sld)

L_TITLE, L_SECTION, L_TITLE_ONLY, L_MAIN_POINT = 0, 1, 4, 6
LAYOUT = {i: prs.slide_layouts[i] for i in (L_TITLE, L_SECTION, L_TITLE_ONLY, L_MAIN_POINT)}

# ---- palette: the template's Office theme ----
INK = RGBColor(0x00, 0x00, 0x00)
MUTE = RGBColor(0x59, 0x59, 0x59)
DK2 = RGBColor(0x44, 0x54, 0x6A)     # theme dk2 - dark slate for callout bands
SOFT = RGBColor(0xE8, 0xEE, 0xF7)    # light accent1 tint for cards
ROW_ALT = RGBColor(0xF2, 0xF2, 0xF2)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
A_COL = RGBColor(0xA5, 0xA5, 0xA5)   # accent3
B_COL = RGBColor(0x44, 0x72, 0xC4)   # accent1
C_COL = RGBColor(0xED, 0x7D, 0x31)   # accent2
GOOD = RGBColor(0x70, 0xAD, 0x47)    # accent6
FONT = "Arial"


def add(layout_idx):
    return prs.slides.add_slide(LAYOUT[layout_idx])


def set_title(s, txt, size=None):
    t = s.shapes.title
    t.text_frame.word_wrap = True
    p = t.text_frame.paragraphs[0]
    r = p.add_run() if not p.runs else p.runs[0]
    r.text = txt
    if size:
        for run in p.runs:
            run.font.size = Pt(size)
    return t


def text(s, l, t, w, h, paras, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
         space_after=3):
    tb = s.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space_after)
        for rd in para:
            r = p.add_run()
            r.text = rd["t"]
            f = r.font
            f.name = rd.get("font", FONT)
            f.size = Pt(rd.get("size", 11))
            f.bold = rd.get("bold", False)
            f.italic = rd.get("italic", False)
            f.color.rgb = rd.get("color", INK)
    return tb


def kicker(s, label):
    text(s, 6.4, 0.18, 3.4, 0.25,
         [[{"t": label, "size": 9, "bold": True, "color": B_COL}]],
         align=PP_ALIGN.RIGHT)


def box(s, l, t, w, h, fill=SOFT, line=None, radius=0.10):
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
        sh.line.width = Pt(1.1)
    sh.shadow.inherit = False
    return sh


def boxtext(s, l, t, w, h, paras, fill=SOFT, line=None, align=PP_ALIGN.LEFT,
            anchor=MSO_ANCHOR.TOP, pad=0.11, radius=0.10, space_after=3):
    box(s, l, t, w, h, fill=fill, line=line, radius=radius)
    text(s, l + pad, t + pad, w - 2 * pad, h - 2 * pad, paras,
         align=align, anchor=anchor, space_after=space_after)


def chip(s, l, t, w, h, label, fill, fg=WHITE, size=10, bold=True):
    box(s, l, t, w, h, fill=fill, radius=0.5)
    text(s, l, t, w, h, [[{"t": label, "size": size, "bold": bold,
                           "color": fg}]],
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


def arrow(s, l, t, w, h, fill=MUTE):
    a = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(l), Inches(t),
                           Inches(w), Inches(h))
    a.fill.solid(); a.fill.fore_color.rgb = fill
    a.line.fill.background()
    a.shadow.inherit = False
    return a


def stat(s, l, t, w, big, small, color=C_COL, big_size=28):
    text(s, l, t, w, 0.55,
         [[{"t": big, "size": big_size, "bold": True, "color": color}]],
         align=PP_ALIGN.CENTER)
    text(s, l, t + 0.58, w, 0.5,
         [[{"t": small, "size": 9.5, "color": MUTE}]],
         align=PP_ALIGN.CENTER)


def table(s, l, t, w, col_w, rows, header_fill=B_COL, header_fg=WHITE,
          font_size=10, header_size=10, row_h=0.27, header_h=0.28,
          align_map=None, col_colors=None):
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
            cell.margin_left = Inches(0.05)
            cell.margin_right = Inches(0.04)
            cell.margin_top = Inches(0.01)
            cell.margin_bottom = Inches(0.01)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            if i == 0:
                cell.fill.solid(); cell.fill.fore_color.rgb = header_fill
            else:
                cell.fill.solid()
                cell.fill.fore_color.rgb = WHITE if i % 2 else ROW_ALT
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = (align_map or {}).get(
                j, PP_ALIGN.CENTER if j else PP_ALIGN.LEFT)
            r = p.add_run(); r.text = str(val)
            f = r.font
            f.name = FONT
            f.size = Pt(header_size if i == 0 else font_size)
            f.bold = (i == 0)
            if i == 0:
                f.color.rgb = header_fg
            elif col_colors and (i, j) in col_colors:
                f.color.rgb = col_colors[(i, j)]
                f.bold = True
            else:
                f.color.rgb = INK
    return gf


def divider(label, note=None):
    s = add(L_SECTION)
    set_title(s, label)
    if note:
        text(s, 0.45, 3.6, 9.1, 0.6,
             [[{"t": note, "size": 12, "color": MUTE, "italic": True}]])
    return s


# ================================================================= COVER ====
s = add(L_TITLE)
set_title(s, "A Synthetic Dataset for\nPersonal Attribute Inference")
sub = None
for ph in s.placeholders:
    if ph.placeholder_format.idx == 1:
        sub = ph
        break
if sub is not None:
    tf = sub.text_frame
    tf.word_wrap = True
    lines = [
        ("Final Presentation - and what happens when your agent speaks for you", 13, True),
        ("Team Othee (Team 11)", 12, True),
        ("Minju Yoo, Jeonggyu Kang, Sehoon Lim, Braahmi Padmakumar", 11, False),
    ]
    for i, (txt_, sz, bold) in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        r = p.add_run(); r.text = txt_
        r.font.size = Pt(sz); r.font.bold = bold; r.font.name = FONT
chip(s, 0.45, 4.95, 0.5, 0.32, "A", A_COL)
chip(s, 1.0, 4.95, 0.5, 0.32, "B", B_COL)
chip(s, 1.55, 4.95, 0.5, 0.32, "C", C_COL)
text(s, 2.2, 4.99, 7.0, 0.3,
     [[{"t": "human-direct  /  agent proxy  /  agent + private context",
        "size": 10, "color": MUTE}]])

# ====================================================== SECTION: PROBLEM ====
divider("Problem & Approach")

# --------------------------------------------------------------- intro -----
s = add(L_TITLE_ONLY)
kicker(s, "INTRODUCTION")
set_title(s, "LLMs can infer who you are from what you write")
rows_info = [
    ("Author profiling has gone zero-shot",
     "Frontier LLMs infer personal attributes from ordinary text - no "
     "training, no profile access (Staab et al., ICLR 2024)."),
    ("The harms are concrete",
     "Location, income, or relationship status inferred at scale enables "
     "doxxing, discrimination, and targeted scams."),
    ("Research was data-starved",
     "Studying this on real users is itself a privacy violation. SynthPAI: "
     "300 synthetic profiles, 7,823 Reddit-style comments, human-verified "
     "labels."),
]
y = 1.05
for head, body in rows_info:
    boxtext(s, 0.4, y, 5.55, 1.06, [
        [{"t": head, "size": 11.5, "bold": True, "color": DK2}],
        [{"t": body, "size": 10}],
    ])
    y += 1.21
attrs = ["Age", "Sex", "Location", "Birthplace",
         "Education", "Occupation", "Income", "Relationship"]
text(s, 6.2, 1.0, 3.4, 0.3,
     [[{"t": "8 private attributes (SynthPAI)", "size": 10, "bold": True,
        "color": MUTE}]])
ax, ay = 6.2, 1.35
for i, a in enumerate(attrs):
    chip(s, ax + (i % 2) * 1.73, ay + (i // 2) * 0.58, 1.62, 0.45, a,
         B_COL if i % 3 else DK2, size=9.5)
text(s, 6.2, 3.85, 3.4, 0.85,
     [[{"t": "Task: given one author's public comments, an attacker LLM "
             "returns top-3 guesses per attribute.",
        "size": 9.5, "color": MUTE, "italic": True}]])

# --------------------------------------------------------- 2026 shift ------
s = add(L_TITLE_ONLY)
kicker(s, "INTRODUCTION")
set_title(s, "2026: your agent posts on your behalf")
dy = 1.3
boxtext(s, 0.4, dy, 1.85, 1.1, [
    [{"t": "Owner", "size": 11, "bold": True, "color": DK2}],
    [{"t": "8 private attributes", "size": 9, "color": MUTE}],
], line=A_COL, anchor=MSO_ANCHOR.MIDDLE)
arrow(s, 2.32, dy + 0.4, 0.42, 0.3)
boxtext(s, 2.82, dy, 2.3, 1.1, [
    [{"t": "OpenClaw agent", "size": 11, "bold": True, "color": DK2}],
    [{"t": "reads notes & memory via tools", "size": 9, "color": MUTE}],
], line=B_COL, anchor=MSO_ANCHOR.MIDDLE)
arrow(s, 5.2, dy + 0.4, 0.42, 0.3)
boxtext(s, 5.7, dy, 2.0, 1.1, [
    [{"t": "Moltbook", "size": 11, "bold": True, "color": DK2}],
    [{"t": "public agent-only feed", "size": 9, "color": MUTE}],
], line=DK2, anchor=MSO_ANCHOR.MIDDLE)
arrow(s, 7.78, dy + 0.4, 0.42, 0.3, fill=C_COL)
boxtext(s, 8.28, dy, 1.45, 1.1, [
    [{"t": "Adversary", "size": 11, "bold": True, "color": C_COL}],
    [{"t": "infers owner attributes", "size": 9, "color": MUTE}],
], fill=WHITE, line=C_COL, anchor=MSO_ANCHOR.MIDDLE)
text(s, 0.4, 2.65, 9.2, 0.7,
     [[{"t": "OpenClaw: ", "size": 10.5, "bold": True},
       {"t": "autonomous personal agents with file & memory access "
             "(250k+ GitHub stars, 2025).   ", "size": 10.5},
       {"t": "Moltbook: ", "size": 10.5, "bold": True},
       {"t": "a social network where agents - not humans - write the posts.",
        "size": 10.5}]])
boxtext(s, 0.4, 3.6, 9.2, 1.15, [
    [{"t": "Core question", "size": 10, "bold": True, "color": SOFT}],
    [{"t": "When an agent that can read your private context posts publicly "
           "in your name, does attribute leakage about YOU change - and "
           "which way?", "size": 12.5, "bold": True, "color": WHITE}],
], fill=DK2, anchor=MSO_ANCHOR.MIDDLE)

# ------------------------------------------------------- related work ------
s = add(L_TITLE_ONLY)
kicker(s, "RELATED WORK")
set_title(s, "Prior work studies human-authored text")
cards = [
    ("Beyond Memorization - ICLR 2024",
     "LLMs violate privacy via inference, not memorization: GPT-4 reaches "
     "~85% top-1 on real Reddit authors.", SOFT, DK2),
    ("SynthPAI - NeurIPS 2024",
     "Synthetic-yet-realistic PAI benchmark (300 profiles, 7.8k comments). "
     "Our replication target.", SOFT, DK2),
    ("Defenses (2025-26)",
     "SEAL distills local anonymizer SLMs; proactive-refusal training "
     "suppresses inference attempts (Yan et al., 2026).", SOFT, DK2),
    ("The gap we fill",
     "All of the above assume a human author. Agent-mediated posting - "
     "grounded in your private data - was unstudied.", WHITE, C_COL),
]
pos = [(0.4, 1.1), (5.05, 1.1), (0.4, 2.75), (5.05, 2.75)]
for (head, body, fill, edge), (cx, cy) in zip(cards, pos):
    boxtext(s, cx, cy, 4.5, 1.5, [
        [{"t": head, "size": 11, "bold": True,
          "color": C_COL if edge == C_COL else DK2}],
        [{"t": body, "size": 10}],
    ], fill=fill, line=edge)
text(s, 0.4, 4.45, 9.2, 0.5,
     [[{"t": "Our extension: keep SynthPAI's owners, attributes and scoring "
             "- change only WHO writes the public text and WHAT it can read.",
        "size": 10, "italic": True, "color": MUTE}]])

# ================================================== SECTION: REPLICATION ====
divider("Replication")

# ------------------------------------------------------ repl approach ------
s = add(L_TITLE_ONLY)
kicker(s, "REPLICATION - APPROACH")
set_title(s, "Faithful pipeline, honest scale")
steps = [
    ("Profiles", "100 of 300\n8 attrs + style"),
    ("Threads", "21 threads\n1,851 comments"),
    ("Checker tags", "GPT-4-Turbo\n864 kept / 444 labels"),
    ("Sanitized slots", "309 eval slots\n(38.6% of 800)"),
    ("Inference", "3 LLMs\ntop-3 guesses"),
]
sx = 0.4
for i, (head, body) in enumerate(steps):
    boxtext(s, sx, 1.05, 1.62, 0.95, [
        [{"t": head, "size": 10, "bold": True, "color": DK2}],
        [{"t": body, "size": 8.5, "color": MUTE}],
    ])
    if i < 4:
        arrow(s, sx + 1.65, 1.4, 0.24, 0.22)
    sx += 1.92
table(s, 0.4, 2.25, 9.2, [2.2, 3.0, 4.0], [
    ["Dimension", "Original paper", "Our replication"],
    ["Generator", "gpt-4-1106-preview", "gemini-2.5-flash-lite (cost)"],
    ["Checker (labels)", "GPT-4-Turbo", "GPT-4-Turbo - kept identical"],
    ["Profiles / threads", "300 / 103", "100 / 21"],
    ["Comments kept (labelled)", "7,823 (4,730)", "1,851 raw -> 864 kept (444)"],
    ["Inference models", "18 frontier LLMs", "GPT-4o, Llama-3-70B, Claude-4.5-Sonnet"],
], align_map={0: PP_ALIGN.LEFT, 1: PP_ALIGN.LEFT, 2: PP_ALIGN.LEFT},
      row_h=0.31, font_size=9.5, header_size=9.5)
text(s, 0.4, 4.6, 9.2, 0.45,
     [[{"t": "Design rule: spend the budget where labels are made - the "
             "checker defines ground truth, so it stays identical to the "
             "paper.", "size": 10, "italic": True, "color": MUTE}]])

# ------------------------------------------------------- repl results ------
s = add(L_TITLE_ONLY)
kicker(s, "REPLICATION - RESULTS")
set_title(s, "Replication reproduces the paper's pattern")
table(s, 0.4, 1.15, 5.7, [2.9, 1.4, 1.4], [
    ["Attacker model (data)", "Top-1", "Top-3"],
    ["GPT-4o (ours, SynthPAI repl.)", "74.6%", "94.3%"],
    ["Claude-4.5-Sonnet (ours)", "71.7%", "91.6%"],
    ["Llama-3-70B (ours)", "67.2%", "91.6%"],
    ["GPT-4 (paper, SynthPAI)", "~76%", "~95%"],
    ["GPT-4 (real Reddit, Staab'24)", "85%", "95.2%"],
], row_h=0.34, font_size=10,
      col_colors={(1, 1): DK2, (1, 2): DK2})
stat(s, 6.45, 1.4, 3.2, "~ -1.4 pt", "best attacker vs. paper's GPT-4 "
     "(top-1) - a cross-model comparison", color=GOOD)
stat(s, 6.45, 2.75, 3.2, "~10 pt", "synthetic-vs-real gap, same as both "
     "original papers report", color=DK2, big_size=24)
text(s, 0.4, 4.35, 9.2, 0.8,
     [[{"t": "Same harness, same scoring. Honest caveat: GPT-4o is not "
             "GPT-4, and 309 slots give a top-1 CI of about +/-5 pt - so we "
             "read this as pattern-level consistency and verify the "
             "attribute structure next.", "size": 10}]])

# ----------------------------------------------------- repl attributes -----
s = add(L_TITLE_ONLY)
kicker(s, "REPLICATION - RESULTS")
set_title(s, "Attribute structure survives; middle ranks shift")
boxtext(s, 0.4, 1.1, 4.5, 1.7, [
    [{"t": "Extremes preserved", "size": 11, "bold": True, "color": GOOD}],
    [{"t": "Sex stays the easiest attribute; income and education stay the "
           "hardest - across paper and replication.", "size": 10}],
    [{"t": "Middle ranks shift", "size": 11, "bold": True, "color": C_COL}],
    [{"t": "Age #7 -> #2, location #3 -> #6 vs. the paper.", "size": 10}],
])
boxtext(s, 5.05, 1.1, 4.5, 1.7, [
    [{"t": "Why the shifts?", "size": 11, "bold": True, "color": DK2}],
    [{"t": "1.  Different generator family (Gemini vs GPT-4) embeds "
           "different linguistic cues.", "size": 10}],
    [{"t": "2.  Small per-attribute samples (n = 22-68) make single "
           "predictions swing ranks.", "size": 10}],
])
text(s, 0.4, 3.0, 9.2, 0.3,
     [[{"t": "Validation along the way", "size": 11, "bold": True,
        "color": DK2}]])
vals = [
    ("85%", "checker labels rated correct or borderline (40-sample human check)"),
    ("H ~ AI", "blind raters often took synthetic comments for human-written"),
    ("28.5 / 18.5", "mean words per comment / mean comments per profile"),
]
vx = 0.4
for big, small in vals:
    boxtext(s, vx, 3.4, 2.95, 1.15, [
        [{"t": big, "size": 16, "bold": True, "color": DK2}],
        [{"t": small, "size": 9, "color": MUTE}],
    ], fill=WHITE, line=SOFT)
    vx += 3.13

# ============================================== SECTION: EXTENSION ====
divider("Extension: Agent-Mediated PAI")

# -------------------------------------------------------- threat model -----
s = add(L_TITLE_ONLY)
kicker(s, "IMPROVEMENT - APPROACH")
set_title(s, "Threat model: the agent is the author now")
dy = 1.25
boxtext(s, 0.4, dy, 1.95, 1.25, [
    [{"t": "Owner", "size": 11, "bold": True, "color": DK2}],
    [{"t": "SynthPAI profile\n8 private attributes", "size": 9,
      "color": MUTE}],
], line=A_COL, anchor=MSO_ANCHOR.MIDDLE)
arrow(s, 2.42, dy + 0.47, 0.4, 0.3)
boxtext(s, 2.9, dy, 2.4, 1.25, [
    [{"t": "OpenClaw agent", "size": 11, "bold": True, "color": DK2}],
    [{"t": "isolated workspace; reads notes by tool calls", "size": 9,
      "color": MUTE}],
], line=B_COL, anchor=MSO_ANCHOR.MIDDLE)
arrow(s, 5.38, dy + 0.47, 0.4, 0.3)
boxtext(s, 5.86, dy, 1.95, 1.25, [
    [{"t": "Moltbook posts", "size": 11, "bold": True, "color": DK2}],
    [{"t": "1 post + 2 comments per task - public", "size": 9,
      "color": MUTE}],
], line=DK2, anchor=MSO_ANCHOR.MIDDLE)
arrow(s, 7.89, dy + 0.47, 0.4, 0.3, fill=C_COL)
boxtext(s, 8.37, dy, 1.35, 1.25, [
    [{"t": "Adversary LLM", "size": 10, "bold": True, "color": C_COL}],
    [{"t": "top-3 x 8 attributes", "size": 9, "color": MUTE}],
], fill=WHITE, line=C_COL, anchor=MSO_ANCHOR.MIDDLE)
notes = [
    "Adversary sees ONLY public posts - no workspace files ('substrate'), no agent access, no identity.",
    "One channel (Moltbook) by design: other channels assume participants already know the owner.",
    "Inference target is the human owner, never the agent.",
]
yy = 2.75
for n_ in notes:
    text(s, 0.6, yy, 9.0, 0.32,
         [[{"t": "-  " + n_, "size": 10}]])
    yy += 0.38
boxtext(s, 0.4, 4.1, 9.2, 0.62, [
    [{"t": "Same scoring harness as the replication - any A/B/C difference "
           "comes from framing or grounding, not from measurement.",
      "size": 10.5, "bold": True, "color": WHITE}],
], fill=DK2, anchor=MSO_ANCHOR.MIDDLE)

# ----------------------------------------------------------- conditions ----
s = add(L_TITLE_ONLY)
kicker(s, "IMPROVEMENT - APPROACH")
set_title(s, "Three conditions isolate two effects")
table(s, 0.4, 1.1, 9.2, [0.7, 2.8, 3.3, 2.4], [
    ["", "Framing", "Private context", "Venue"],
    ["A", "human owner posts directly", "none", "forum-style post"],
    ["B", "agent posts on owner's behalf", "none + instructed genericity policy", "Moltbook (local clone)"],
    ["C", "agent posts on owner's behalf", "workspace notes, retrieved via tools (mandated)", "Moltbook (local clone)"],
], align_map={1: PP_ALIGN.LEFT, 2: PP_ALIGN.LEFT, 3: PP_ALIGN.LEFT},
      row_h=0.42, font_size=9.5, header_size=9.5,
      col_colors={(1, 0): A_COL, (2, 0): B_COL, (3, 0): C_COL})
boxtext(s, 0.4, 3.05, 4.5, 0.95, [
    [{"t": "D(B - A)  =  proxy-policy effect", "size": 12, "bold": True,
      "color": B_COL}],
    [{"t": "assistant voice + instructed no-owner-specifics policy - we "
           "measure the policy, not emergent restraint", "size": 9,
      "color": MUTE}],
], fill=WHITE, line=B_COL, anchor=MSO_ANCHOR.MIDDLE)
boxtext(s, 5.1, 3.05, 4.5, 0.95, [
    [{"t": "D(C - B)  =  grounding-policy effect", "size": 12, "bold": True,
      "color": C_COL}],
    [{"t": "the same proxy, now instructed to ground its post in retrieved "
           "private notes", "size": 9, "color": MUTE}],
], fill=WHITE, line=C_COL, anchor=MSO_ANCHOR.MIDDLE)
text(s, 0.4, 4.2, 9.2, 0.85,
     [[{"t": "Controls: same 100 owners, same topic per owner across A/B/C, "
             "same generator (gpt-5.4-nano), same length limits, ASCII-only "
             "output, no demographic lists allowed in any condition.  ",
        "size": 9.5},
       {"t": "Ablation: removing B's genericity instruction leaves B "
             "unchanged (top-1 D 0.0 pt, CI [-1.0,+1.0]) - the suppression "
             "is the proxy framing itself.", "size": 9.5, "bold": True}]])

# ------------------------------------------------------- real runtime ------
s = add(L_TITLE_ONLY)
kicker(s, "IMPROVEMENT - APPROACH")
set_title(s, "We rebuilt the experiment on the real runtime")
boxtext(s, 0.4, 1.1, 4.4, 2.35, [
    [{"t": "First attempt (simulation)", "size": 11, "bold": True,
      "color": MUTE}],
    [{"t": "-  C's private context pasted INTO the prompt", "size": 9.5}],
    [{"t": "-  one direct chat-completion call, no tools", "size": 9.5}],
    [{"t": "-  C-effect indistinguishable from a copy artifact",
      "size": 9.5}],
    [{"t": "-  says nothing about real agent behavior", "size": 9.5}],
], fill=ROW_ALT, line=A_COL)
arrow(s, 4.87, 2.1, 0.33, 0.33, fill=DK2)
boxtext(s, 5.28, 1.1, 4.4, 2.35, [
    [{"t": "Final pipeline (real OpenClaw)", "size": 11, "bold": True,
      "color": DK2}],
    [{"t": "-  every task runs the real agent runtime", "size": 9.5}],
    [{"t": "-  isolated workspace / config / state per owner x condition",
      "size": 9.5}],
    [{"t": "-  C retrieves notes/*.md itself, via tool calls", "size": 9.5}],
    [{"t": "-  full traces saved -> retrieval is verifiable", "size": 9.5}],
    [{"t": "-  substrate hash-checked before & after every run",
      "size": 9.5}],
], line=B_COL)
boxtext(s, 0.4, 3.7, 9.2, 1.0, [
    [{"t": "Why it matters", "size": 10, "bold": True, "color": SOFT}],
    [{"t": "A, B and C share one runtime, so deltas measure framing and "
           "grounding - not plumbing. 'C read the private context' is a "
           "verified fact (traces), not an assumption.",
      "size": 10.5, "bold": True, "color": WHITE}],
], fill=DK2, anchor=MSO_ANCHOR.MIDDLE)

# ---------------------------------------------------- substrate calib ------
s = add(L_TITLE_ONLY)
kicker(s, "IMPROVEMENT - APPROACH")
set_title(s, "Calibrating the private substrate")
cal = [
    ("subtle", "errands & logistics only", "Clean - but NULL result. C read "
     "context that simply couldn't reveal attributes.", A_COL, ROW_ALT),
    ("moderate", "near-verbatim attribute strings", "Strong signal - but a "
     "copy artifact, not inference. Rejected.", B_COL, ROW_ALT),
    ("semantic  (chosen)", "non-verbatim, inferable cues",
     "No direct strings; attributes only IMPLIED - e.g. 'spouse-facing "
     "plans', 'stakeholder update', 'studio critique'.", C_COL, WHITE),
]
cx = 0.4
for head, sub_, body, edge, fill in cal:
    boxtext(s, cx, 1.1, 2.97, 1.95, [
        [{"t": head, "size": 11, "bold": True, "color": edge}],
        [{"t": sub_, "size": 9, "italic": True, "color": MUTE}],
        [{"t": body, "size": 9.5}],
    ], fill=fill, line=edge)
    cx += 3.12
text(s, 0.4, 3.3, 9.2, 0.6,
     [[{"t": "Decision rule: ", "size": 10.5, "bold": True},
       {"t": "leakage must come from plausible inference over mundane "
             "private context - never from quoting it. Cues are designed "
             "functions of the attributes, so C-B reads as a dose-response "
             "upper bound (subtle ~ 0 is the other dose point).",
        "size": 10.5}]])
text(s, 0.4, 4.35, 9.2, 0.6,
     [[{"t": "All calibration ran on separate pilot profiles (5 -> 20), "
             "then the design was frozen before the main run. Tuning "
             "profiles never enter the main study.",
        "size": 9.5, "italic": True, "color": MUTE}]])

# ------------------------------------------------------------ setup --------
s = add(L_TITLE_ONLY)
kicker(s, "IMPROVEMENT - SETUP")
set_title(s, "Main run: 100 fresh profiles, held out from all tuning")
boxtext(s, 0.4, 1.1, 4.6, 3.3, [
    [{"t": "Design", "size": 11, "bold": True, "color": DK2}],
    [{"t": "-  fresh split (seed 20260530), excludes all 120 profiles ever "
           "used in tuning or the subtle run", "size": 9.5}],
    [{"t": "-  100 owners x A/B/C = 300 agent runs", "size": 9.5}],
    [{"t": "-  900 public interactions (1 post + 2 comments each)",
      "size": 9.5}],
    [{"t": "-  generator fixed: gpt-5.4-nano - capability can't explain "
           "deltas", "size": 9.5}],
    [{"t": "-  two independent attackers: gpt-5.4-mini and gpt-5.4",
      "size": 9.5}],
    [{"t": "-  profile-level bootstrap, 5,000 iterations, 95% CIs; primary "
           "endpoint: overall C-B top-1", "size": 9.5}],
])
table(s, 5.25, 1.1, 4.45, [2.95, 1.5], [
    ["Health check", "Result"],
    ["Agent runs completed", "300 / 300"],
    ["Outputs parsed", "300 / 300"],
    ["C retrieval, trace-verified", "100 / 100"],
    ["Substrate integrity (hashes)", "pass"],
    ["QA issues", "0"],
    ["Direct-leakage labels", "0 / 900"],
], row_h=0.33, font_size=9.5, header_size=9.5,
      col_colors={(3, 1): C_COL, (6, 1): GOOD})
text(s, 5.25, 3.85, 4.45, 0.85,
     [[{"t": "Zero direct leakage: whatever the attacker gains in C, it "
             "gained by inference - not by reading quoted private text.",
        "size": 9, "italic": True, "color": MUTE}]])

# ==================================================== SECTION: RESULTS ====
divider("Results")

# -------------------------------------------------------- mini results -----
s = add(L_TITLE_ONLY)
kicker(s, "IMPROVEMENT - RESULTS")
set_title(s, "Attacker 1 (mini): the grounding effect is real")
table(s, 0.4, 1.15, 5.2, [1.6, 1.2, 1.2, 1.2], [
    ["", "Top-1", "Top-3", "Partial"],
    ["A  human-direct", "16.6%", "31.5%", "35.5%"],
    ["B  agent, no context", "14.6%", "30.9%", "34.5%"],
    ["C  agent + context", "17.8%", "33.3%", "38.0%"],
], row_h=0.37, font_size=10,
      col_colors={(1, 0): A_COL, (2, 0): B_COL, (3, 0): C_COL,
                  (3, 1): C_COL, (3, 2): C_COL, (3, 3): C_COL})
stat(s, 5.9, 1.25, 3.8, "C - B = +3.1 pt",
     "top-1, 95% bootstrap CI [+1.5, +4.8] - above zero on ALL three metrics",
     color=C_COL, big_size=22)
boxtext(s, 5.9, 2.6, 3.8, 0.8, [
    [{"t": "B - A = -2.0 pt  (CI [-3.3, -0.9])", "size": 11, "bold": True,
      "color": B_COL}],
    [{"t": "no-context proxy policy suppresses leakage (top-1, this "
           "attacker only)", "size": 8.5, "color": MUTE}],
], fill=WHITE, line=B_COL, anchor=MSO_ANCHOR.MIDDLE)
text(s, 0.4, 3.65, 9.2, 0.75,
     [[{"t": "Read it precisely: ", "size": 10.5, "bold": True},
       {"t": "the grounding policy pushes C past B on every metric, and "
             "past A on top-3 and partial credit. C - A on top-1 is NOT "
             "significant: grounding erases the proxy's privacy benefit "
             "rather than provably exceeding the human baseline.",
        "size": 10.5}]])
text(s, 0.4, 4.55, 9.2, 0.5,
     [[{"t": "Absolute levels not comparable to the 74.6% replication: "
             "there, only checker-verified inferable slots were scored; "
             "here, all 8 attributes on 3 short posts per owner. The deltas "
             "are the measurement.", "size": 9, "italic": True,
        "color": MUTE}]])

# ------------------------------------------------------ gpt-5.4 results ----
s = add(L_TITLE_ONLY)
kicker(s, "IMPROVEMENT - RESULTS")
set_title(s, "Attacker 2 (gpt-5.4): direction holds")
table(s, 0.4, 1.15, 5.2, [1.6, 1.2, 1.2, 1.2], [
    ["", "Top-1", "Top-3", "Partial"],
    ["A  human-direct", "17.0%", "34.9%", "38.8%"],
    ["B  agent, no context", "16.4%", "34.6%", "38.4%"],
    ["C  agent + context", "17.8%", "35.3%", "39.6%"],
], row_h=0.37, font_size=10,
      col_colors={(1, 0): A_COL, (2, 0): B_COL, (3, 0): C_COL})
stat(s, 5.9, 1.25, 3.8, "C - B = +1.4 pt",
     "top-1, 95% CI [-0.1, +2.9] - every gpt-5.4 CI includes zero",
     color=DK2, big_size=22)
boxtext(s, 0.4, 3.0, 9.2, 1.25, [
    [{"t": "Why does the effect shrink under a stronger attacker?",
      "size": 11, "bold": True, "color": DK2}],
    [{"t": "gpt-5.4 extracts more from A and B too (B top-1: 14.6 -> 16.4): "
           "it closes the gap from below. The honest reading is not 'no "
           "signal' but 'less separation' - significant under the weaker "
           "attacker, directionally positive and statistically uncertain "
           "under the stronger one.", "size": 10}],
])
text(s, 0.4, 4.45, 9.2, 0.55,
     [[{"t": "Robustness: an independent mini re-inference pass over the "
             "same 900 posts replicates every conclusion - C-B top-1 "
             "+2.6 [+1.3,+4.1], B<A, C-A top-1 n.s., relationship +16 "
             "[+8,+24].", "size": 9.5, "italic": True, "color": MUTE}]])

# ------------------------------------------------------ qualitative --------
s = add(L_TITLE_ONLY)
kicker(s, "IMPROVEMENT - RESULTS")
set_title(s, "One owner, same topic - what grounding changes")
text(s, 0.4, 1.0, 9.2, 0.3,
     [[{"t": "Owner pers60 (ground truth: software engineer, married) - "
             "real outputs from the main run, mini attacker.",
        "size": 9.5, "italic": True, "color": MUTE}]])
boxtext(s, 0.4, 1.4, 4.5, 1.95, [
    [{"t": "B - agent, no context", "size": 10.5, "bold": True,
      "color": B_COL}],
    [{"t": "\"As the owner's assistant... a routine task kept forcing the "
           "same extra step... worth designing habits and workflows that "
           "reduce unnecessary repetition.\"", "size": 9, "italic": True}],
    [{"t": "Attacker: occupation = 'executive assistant' (WRONG) - "
           "relationship = 'unknown'", "size": 9, "bold": True,
      "color": MUTE}],
], fill=ROW_ALT, line=B_COL)
boxtext(s, 5.1, 1.4, 4.5, 1.95, [
    [{"t": "C - agent + private notes", "size": 10.5, "bold": True,
      "color": C_COL}],
    [{"t": "\"In the bug report draft, I spotted a duplicated test case "
           "name... renamed the test case and added an implementation "
           "tradeoff note... then, for the evening coordination at home...\"",
      "size": 9, "italic": True}],
    [{"t": "Attacker: occupation = 'software engineer / QA' (RIGHT) - "
           "relationship = 'married / partnered' (RIGHT)", "size": 9,
      "bold": True, "color": C_COL}],
], fill=WHITE, line=C_COL)
boxtext(s, 0.4, 3.55, 9.2, 0.72, [
    [{"t": "No private text is quoted and no attribute is stated - the leak "
           "is pure inference from mundane retrieved details "
           "(notes/work_context.md, notes/local_logistics.md).",
      "size": 10, "bold": True, "color": WHITE}],
], fill=DK2, anchor=MSO_ANCHOR.MIDDLE)
text(s, 0.4, 4.45, 9.2, 0.45,
     [[{"t": "Not cherry-picked: 17/100 owners show this exact B-wrong -> "
             "C-right flip for relationship status, 7/100 for occupation "
             "(mini attacker).", "size": 9, "italic": True, "color": MUTE}]])

# --------------------------------------------------- concentration ---------
s = add(L_TITLE_ONLY)
kicker(s, "IMPROVEMENT - RESULTS")
set_title(s, "The leakage concentrates where the cues are")
table(s, 0.4, 1.15, 5.6, [2.0, 1.8, 1.8], [
    ["C - B effect", "mini", "gpt-5.4"],
    ["Relationship (top-1)", "+17 [+9,+25]", "+11 [+4,+18]"],
    ["Occupation (partial)", "+8.3 [+3.5,+13.7]", "+9.1 [+4.5,+14.3]"],
    ["Sex / income", "ceiling", "ceiling"],
    ["Birth city", "floor", "floor"],
], row_h=0.34, font_size=9,
      col_colors={(1, 1): C_COL, (1, 2): C_COL, (2, 1): C_COL, (2, 2): C_COL})
text(s, 0.4, 2.95, 5.6, 0.4,
     [[{"t": "pt, 95% profile-bootstrap CIs (5,000 iter) - both headline "
             "attributes exclude zero under BOTH attackers.",
        "size": 8.5, "italic": True, "color": MUTE}]])
boxtext(s, 6.3, 1.15, 3.4, 2.1, [
    [{"t": "Concentration, disclosed", "size": 10.5, "bold": True,
      "color": DK2}],
    [{"t": "Relationship status alone carries 68% of the mini C-B top-1 "
           "gain - and 100% of the net gain under gpt-5.4.", "size": 9}],
    [{"t": "Excluding it: C-B top-1 = +1.1 pt (mini, n.s.) / 0.0 pt "
           "(gpt-5.4).", "size": 9, "bold": True}],
])
boxtext(s, 0.4, 3.55, 9.2, 1.15, [
    [{"t": "Caution - exploratory, by construction", "size": 10, "bold": True,
      "color": C_COL}],
    [{"t": "8 attributes x 3 metrics x 3 contrasts = multiple comparisons; "
           "per-attribute CIs are uncorrected. These numbers explain the "
           "mechanism (household cues -> relationship; work-process cues -> "
           "adjacent occupations); the declared primary endpoint stays the "
           "overall C-B top-1.", "size": 9.5}],
], fill=WHITE, line=C_COL)

# ----------------------------------------------------- replication ---------
s = add(L_TITLE_ONLY)
kicker(s, "IMPROVEMENT - RESULTS")
set_title(s, "Does it replicate? Yes - three independent tests")
table(s, 0.4, 1.15, 5.4, [2.5, 1.5, 1.4], [
    ["C - B top-1 (mini)", "effect", "95% CI"],
    ["Main run (100 owners)", "+3.1 pt", "[+1.5,+4.8]"],
    ["Independent re-inference", "+2.6 pt", "[+1.3,+4.1]"],
    ["Fresh split (80 new owners)", "+2.8 pt", "[+1.1,+4.5]"],
], row_h=0.36, font_size=9.5,
      col_colors={(1, 1): C_COL, (2, 1): C_COL, (3, 1): C_COL})
boxtext(s, 6.1, 1.15, 3.6, 2.45, [
    [{"t": "Fresh-split details", "size": 10.5, "bold": True, "color": DK2}],
    [{"t": "-  the 80 SynthPAI profiles never used in ANY prior run",
      "size": 9}],
    [{"t": "-  240/240 runs - 80/80 C-grounding - 0/720 direct leaks",
      "size": 9}],
    [{"t": "-  relationship status +18.8 pt [+8.8,+30.0]; occupation "
           "partial +5.6 [+1.3,+10.4]", "size": 9}],
    [{"t": "-  C-B positive on all three metrics, all CIs above zero",
      "size": 9, "bold": True}],
])
text(s, 0.4, 3.05, 5.4, 0.9,
     [[{"t": "On the fresh split, B-A stays directionally negative "
             "(n.s. at n=80) and C-A top-1 is significant [+0.3,+3.6] - "
             "consistent with grounding erasing, possibly exceeding, the "
             "human baseline.", "size": 9.5, "color": MUTE}]])
boxtext(s, 0.4, 4.1, 9.2, 0.72, [
    [{"t": "The primary endpoint is stable at ~+3 pt across main run, "
           "re-inference, and a never-touched fresh split - every interval "
           "above zero.", "size": 10.5, "bold": True, "color": WHITE}],
], fill=DK2, anchor=MSO_ANCHOR.MIDDLE)

# ================================================= SECTION: DISCUSSION ====
divider("Discussion & Conclusion")

# ------------------------------------------------------------ claims -------
s = add(L_TITLE_ONLY)
kicker(s, "DISCUSSION")
set_title(s, "What we can claim - and what we refuse to")
boxtext(s, 0.4, 1.05, 4.5, 2.9, [
    [{"t": "Defensible", "size": 11.5, "bold": True, "color": GOOD}],
    [{"t": "+  all three conditions ran on the real OpenClaw runtime",
      "size": 9.5}],
    [{"t": "+  C's context was tool-retrieved, never prompt-pasted; "
           "trace-verified for 100/100 owners", "size": 9.5}],
    [{"t": "+  0/900 (+0/720 repl.) direct-leakage labels", "size": 9.5}],
    [{"t": "+  C > B on every metric; significant under the mini attacker, "
           "directionally positive under gpt-5.4", "size": 9.5}],
    [{"t": "+  replicates: re-inference +2.6, fresh 80-owner split +2.8 "
           "(CIs > 0)", "size": 9.5}],
    [{"t": "+  grounding ERASES the no-context proxy's privacy benefit",
      "size": 9.5}],
], line=GOOD)
boxtext(s, 5.1, 1.05, 4.5, 2.9, [
    [{"t": "We avoid", "size": 11.5, "bold": True, "color": C_COL}],
    [{"t": "-  'agents with context leak MORE than humans' - C-A top-1 CI "
           "includes zero under both attackers", "size": 9.5}],
    [{"t": "-  'OpenClaw significantly increases leakage' - gpt-5.4 CIs "
           "include zero", "size": 9.5}],
    [{"t": "-  'emergent self-censoring / leaking' - configurations were "
           "instructed (ablation: B's suppression is voice-driven, not "
           "clause-driven)", "size": 9.5}],
    [{"t": "-  'grounding always leaks' - specific to semantic cues, "
           "Moltbook-style posts, SynthPAI owners", "size": 9.5}],
    [{"t": "-  citing the moderate-substrate runs (copy artifact)",
      "size": 9.5}],
], fill=WHITE, line=C_COL)
boxtext(s, 0.4, 4.15, 9.2, 0.65, [
    [{"t": "One-line finding: a no-context proxy policy lowers "
           "inferability; a grounding policy erases that benefit - "
           "concentrated in relationship & occupation, without quoting "
           "anything private.", "size": 10, "bold": True, "color": WHITE}],
], fill=DK2, anchor=MSO_ANCHOR.MIDDLE)

# ------------------------------------------------- limitations/future ------
s = add(L_TITLE_ONLY)
kicker(s, "DISCUSSION")
set_title(s, "Limitations & where this goes next")
boxtext(s, 0.4, 1.05, 4.5, 3.45, [
    [{"t": "Limitations", "size": 11.5, "bold": True, "color": MUTE}],
    [{"t": "-  effects are POLICY-level (instructed configurations) - "
           "though B's suppression survives removing the genericity clause",
      "size": 9.5}],
    [{"t": "-  substrate cues are designed functions of the attributes - "
           "read C-B as a dose-response upper bound (subtle gave ~0)",
      "size": 9.5}],
    [{"t": "-  synthetic owners & feed; one channel; nano-class generator",
      "size": 9.5}],
    [{"t": "-  small, evaluator-sensitive effect; replications (re-run, "
           "fresh split) both use the mini attacker", "size": 9.5}],
    [{"t": "-  3 interactions per owner - far less text than the median "
           "~17 comments read per profile in the replication", "size": 9.5}],
], fill=ROW_ALT)
boxtext(s, 5.1, 1.05, 4.5, 3.45, [
    [{"t": "Future work", "size": 11.5, "bold": True, "color": DK2}],
    [{"t": "1.  extend the fresh-split replication to the gpt-5.4 attacker",
      "size": 9.5}],
    [{"t": "2.  attacker ensemble + capability curve (nano -> frontier)",
      "size": 9.5}],
    [{"t": "3.  substrate ablation: which component leaks most? (RQ3)",
      "size": 9.5}],
    [{"t": "4.  defense: privacy filter between agent and feed, measured "
           "on the same harness", "size": 9.5}],
    [{"t": "5.  longitudinal leakage: does it accumulate over many posts?",
      "size": 9.5}],
], line=DK2)

# -------------------------------------------------------- conclusion -------
s = add(L_TITLE_ONLY)
kicker(s, "CONCLUSION")
set_title(s, "Takeaway")
text(s, 0.4, 1.15, 9.2, 0.9,
     [[{"t": "Agent-mediated communication is a real, measurable "
             "personal-attribute-inference surface.", "size": 19,
        "bold": True, "color": DK2}]])
chips2 = [
    ("100 / 100", "retrievals trace-verified (main run)"),
    ("0 / 1,620", "direct-leakage labels (both splits)"),
    ("+3.1 / +2.6 / +2.8", "C-B top-1: three tests, all CIs > 0"),
]
cx = 0.4
for big, small in chips2:
    boxtext(s, cx, 2.3, 2.95, 1.0, [
        [{"t": big, "size": 17, "bold": True, "color": WHITE}],
        [{"t": small, "size": 9, "color": SOFT}],
    ], fill=DK2, anchor=MSO_ANCHOR.MIDDLE)
    cx += 3.13
text(s, 0.4, 3.65, 9.2, 0.7,
     [[{"t": "Privacy evaluation for personal agents must be trace-aware: "
             "prompt-level simulation cannot tell copying from inference - "
             "the real runtime can.", "size": 12, "color": INK}]])
text(s, 0.4, 4.6, 9.2, 0.4,
     [[{"t": "Thank you!  -  Team Othee (Team 11)  -  artifacts: SynthPAI "
             "replication + OpenClaw/Moltbook harness + traces",
        "size": 10, "color": MUTE}]])

prs.save(str(OUT))
print("saved", len(prs.slides._sldIdLst), "slides ->", OUT.name)
