# -*- coding: utf-8 -*-
"""Heuristic overflow/QA check for the generated deck (no LibreOffice here).
Estimates rendered text height per textbox vs. box height and flags overflow.
"""
import sys
from pptx import Presentation
from pptx.util import Emu

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

CHAR_W = 0.0078   # avg char width in inches per pt of font size (Calibri-ish)
LINE_H = 0.0182   # line height in inches per pt of font size (~1.31x)

prs = Presentation(sys.argv[1] if len(sys.argv) > 1 else
                   "deliverables_final/Team11_Othee_Final_Presentation.pptx")
issues = 0
for si, s in enumerate(prs.slides, 1):
    for sh in s.shapes:
        if not sh.has_text_frame:
            continue
        tf = sh.text_frame
        w_in = Emu(sh.width).inches
        h_in = Emu(sh.height).inches
        if w_in <= 0.01:
            continue
        est = 0.0
        for p in tf.paragraphs:
            txt = "".join(r.text for r in p.runs)
            if not txt.strip():
                est += 0.08
                continue
            size = max((r.font.size.pt if r.font.size else 14)
                       for r in p.runs)
            cpl = max(8, w_in / (CHAR_W * size))
            # account for explicit newlines
            lines = 0
            for seg in txt.split("\n"):
                lines += max(1, -(-len(seg) // int(cpl)))
            est += lines * size * LINE_H + 0.055  # space_after
        if est > h_in + 0.06:
            issues += 1
            head = "".join(r.text for r in tf.paragraphs[0].runs)[:55]
            print(f"S{si:>2}  OVERFLOW  box {w_in:.2f}x{h_in:.2f}in "
                  f"est {est:.2f}in  | {head}")
print(f"\n{issues} potential overflow(s) across {len(prs.slides._sldIdLst)} slides")
