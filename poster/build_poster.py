"""Build poster/RoboVal_poster.pptx from the CS 193T course template (Alice Kim's poster template).

    python poster/build_poster.py [--template ~/Downloads/poster-template-alice-kim.pptx]

Copies the template (the original is never modified), then fills its existing shapes: the red
title bar + seal, the red section-header bars and the body boxes are reused and only moved,
resized and re-texted. New shapes: the System Features bullets, the results table, the figures
and the QR code. All text is Arial (the template's theme font), body >= 22 pt.

Text height is measured with the real Arial metrics, so the script reports any box whose text
would overflow before you open PowerPoint.
"""

import argparse
import copy
import json
import os
import re
import shutil

from lxml import etree
from PIL import ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "poster", "RoboVal_poster.pptx")
DEFAULT_TEMPLATE = os.path.expanduser("~/Downloads/poster-template-alice-kim.pptx")
FONT_R = "/System/Library/Fonts/Supplemental/Arial.ttf"
FONT_B = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"

BODY_PT = 22
LINE = 1.15           # line height as a multiple of font size (measured ~1.13 in the Quick Look render)
SPC_HEAD = 8          # pt before a sub-header (not the first in a box)
SPC_ITEM = 4          # pt before a bullet / paragraph
INS = 0.18            # text box left/right inset (in)
INS_TB = 0.05         # text box top/bottom inset (in)
BUL_MARL, BUL_IND = 0.30, -0.26   # bullet hanging indent (in)
RED = RGBColor(0x8C, 0x15, 0x15)
GAP = 0.28            # vertical gap between blocks (in)
BOTTOM = 23.82        # lowest allowed content edge (in)

# ----------------------------------------------------------------- content
def hypotheses():
    recs = [json.loads(l) for l in open(os.path.join(ROOT, "results", "agent_normal_run3.jsonl"))]
    h = {r["round"]: r["hypothesis"] for r in recs}
    # Exact text, shortened with "..." at a clause boundary.
    r1 = h[1].split(" during single-support phase")[0] + "..."
    r6 = h[6].split(", and it is")[0] + "..."
    assert h[1].startswith(r1[:-3]) and h[6].startswith(r6[:-3])
    return r1, r6


R1, R6 = hypotheses()

TITLE = "RoboVal: An AI Red Team for Humanoid Robot Walking"
NAME_BOLD = "Lucas Chen"
NAME_REST = "Stanford University, Department of Computer Science / CS 193T: Thinking with AI"

# ("h", text) bold sub-header · ("b", text) bullet · ("p", text) paragraph · ("n", text) numbered
# **bold** marks an inline bold label.
MOTIVATION = [
    ("h", "Humanoids are leaving the lab"),
    ("b", "Humanoid robots are moving into warehouses and factories, near people."),
    ("b", "Their walking is controlled by learned neural-network policies nobody can fully inspect."),
    ("h", "Checklists miss the unexpected"),
    ("b", "Teams test policies with fixed batteries of shoves and slippery floors, which only find failures someone already imagined."),
    ("h", "Our question"),
    ("b", "Can an AI agent search for a robot's weak spots (the gentlest push that knocks it over) better than random testing?"),
    ("h", "Who it's for"),
    ("b", "Robotics teams checking a policy before testing near people; buyers checking a vendor's claims."),
]

SYSTEM = [
    ("b", "**Simulated robot:** Unitree G1 in MuJoCo running Unitree's open-source pretrained walking policy. Disturbances: push force, direction, timing and duration."),
    ("b", "**Scenario Agent (Claude Sonnet 5.5):** each round reads all past results, states a hypothesis, and designs 5 tests just above and below the expected tipping point, changing 1–2 variables at a time."),
    ("b", "**Analyst Agent:** writes a report card (1–5 grade on a fixed scale, failure modes, what wasn't tested). It doesn't know which policy it's grading, and it must state: \"Simulation results only. Passing these tests does not show the policy is safe on a physical robot.\""),
    ("b", "**Verifier Agent + code:** the AI only extracts the report's claims; plain code re-runs them and decides pass/fail, so the AI never grades its own work."),
]

EVALUATION = [
    ("h", "How we tested the tester"),
    ("b", "**Planted weakness:** same policy with a hidden 50 ms delay (falls from 100 N vs 150 N)."),
    ("b", "**Baseline:** random search, same budget (30 runs, 3 seeds)."),
    ("b", "**Answer key:** a hand-designed push sweep; success criteria set in advance."),
    ("h", "Quantitative"),
    ("b", "**Better than random:** gentler knockdowns in every comparison; tipping point narrowed to 27–28.5 N·s."),
    ("b", "**Caught the planted weakness:** graded 2/5 vs 3/5 without knowing which."),
    ("b", "Random finds more falls overall (11.7 vs 9), mostly hard, uninformative shoves. The agent is an edge-finder, not a fall-counter."),
    ("b", "**Report accuracy:** all 126 quoted numbers matched the logs; 10/11 claimed causes confirmed; 11/11 testable claims held slightly above the tipping point, but only 1/16 held when nudged ±10% at it; 5/16 claims too vague to test."),
    ("h", "Qualitative"),
    ("b", f"**How the agent narrowed in.** Round 1: \"{R1}\" → Round 6: \"{R6}\" It found on its own that pushes ~3.0–3.15 s into the walk topple it; half a step later, they don't."),
    ("b", "**AI error caught:** a report blamed a slippery floor, but the robot also fell on a normal floor. The failure was real; the cause was wrong."),
    ("b", "**AI error missed:** the analyst called its grade a \"floor\" when it's a \"ceiling.\" Our verifier doesn't check wording."),
    ("h", "Main takeaways"),
    ("b", "The agent beats random search at finding the gentlest knockdown."),
    ("b", "Its reports are factually accurate, but its explanations need checking."),
    ("b", "Exact tipping points are fragile, so one run isn't enough."),
]

DESIGN = [
    ("p", "Built with Claude Code; every step committed to git with a check before moving on."),
    ("h", "Iterations driven by flaws in the test design, not by results:"),
    ("n", "The agent could cheat by adding the same delay we planted → removed that knob."),
    ("n", "The weakened robot fell with no push → delay reduced from 60 to 50 ms; weight and friction capped."),
    ("n", "Both policies got 2/5 → added a fixed numeric grading scale."),
    ("n", "Our metric only counted normal friction, which random search never hit → separate push-only experiment (Run 3)."),
    ("n", "Verifying claims exactly at the tipping point was ill-posed → added v2 (+15% push); both versions reported."),
    ("p", "**Principle:** fix flawed tests; never tweak until the AI wins. Every run is reported."),
    ("p", "Built on Unitree's open-source unitree_rl_gym (BSD-3), MuJoCo and the Claude API (~14 calls per experiment)."),
]

ETHICS = [
    ("b", "**False confidence → mandatory warning:** a good simulation grade could be mistaken for real-world safety, so every report says \"simulation only,\" and the analyst never calls a policy safe."),
    ("b", "**Who is responsible?** If a robot that \"passed\" injures someone, responsibility stays with the deploying team. RoboVal gives evidence, not certification; humans make the final call."),
    ("b", "**AI explanations can be wrong:** the verifier caught one wrong cause but missed a wording error, so the AI only extracts claims and code does the judging."),
    ("b", "**Gaming fixed tests:** teams can train a policy to pass a known checklist. Adaptive search is harder to game but less standardized, a real tradeoff."),
    ("b", "**Our own integrity:** an AI tester could be tuned until it \"wins.\" We set success criteria in advance and report every run, including failures."),
    ("b", "**Wider impact:** better safety testing speeds up humanoid deployment, including in physical jobs people do today. Stakeholders: workers near robots, builders, buyers and the public."),
]

FUTURE = [
    ("b", "Repeat runs with randomness (\"fell 7 of 10\"), since tipping points are fragile."),
    ("b", "Harsher conditions: slopes, rough ground, worn motors, noisy sensors."),
    ("b", "More real policies, compared against fixed test batteries like athlete2humanoid."),
    ("b", "A second simulator, then a real G1, to check whether failures transfer."),
    ("b", "Failure diagnosis (when the trouble starts, which joint goes first), testable analyst claims, and several agent runs to measure consistency."),
]

TABLE = [
    ("Mildest falling push (N·s)", "Normal", "Weakened"),
    ("Claude agent", "28.5", "15.0"),
    ("Random (mean of 3)", "41.0", "24.2"),
    ("Answer-key sweep", "30.0", "20.0"),
]
TABLE_NOTE = "Lower = gentler knockdown = better. Run 3, push-only."
QR_CAPTION = "See the AI think: 26lucasc.github.io/roboval"

# ----------------------------------------------------------------- measuring
_fonts = {}


def font(bold, size):
    k = (bold, size)
    if k not in _fonts:
        _fonts[k] = ImageFont.truetype(FONT_B if bold else FONT_R, size * 10)  # 10x for precision
    return _fonts[k]


def runs_of(kind, text):
    """Split '**bold** rest' into [(text, bold)]."""
    parts = re.split(r"(\*\*.+?\*\*)", text)
    out = []
    for p in parts:
        if not p:
            continue
        if p.startswith("**"):
            out.append((p[2:-2], True))
        else:
            out.append((p, kind == "h"))
    return out


def n_lines(runs, width_pt, size):
    words = []
    for t, b in runs:
        for i, w in enumerate(re.split(r"(\s+)", t)):
            if w:
                words.append((w, b))
    lines, cur = 1, 0.0
    for w, b in words:
        wl = font(b, size).getlength(w) / 10
        if w.isspace():
            cur += wl
            continue
        if cur + wl > width_pt and cur > 0:
            lines += 1
            cur = wl
        else:
            cur += wl
    return lines


def text_height(paras, box_w_in, size=BODY_PT):
    """Height in inches of a list of paragraphs in a box of width box_w_in."""
    h = 2 * INS_TB
    for i, (kind, text) in enumerate(paras):
        indent = BUL_MARL if kind in ("b", "n") else 0.0
        width_pt = (box_w_in - 2 * INS - indent) * 72
        lines = n_lines(runs_of(kind, text), width_pt, size)
        spc = 0 if i == 0 else (SPC_HEAD if kind == "h" else SPC_ITEM)
        h += (lines * size * LINE + spc) / 72
    return h


# ----------------------------------------------------------------- xml helpers
A = "http://schemas.openxmlformats.org/drawingml/2006/main"


def E(tag, **attrs):
    el = etree.Element(qn(tag))
    for k, v in attrs.items():
        el.set(k, str(v))
    return el


def make_para(kind, text, first, size=BODY_PT, align="l", color=None):
    p = E("a:p")
    ppr = E("a:pPr", algn=align, rtl="0", lvl="0")
    if kind in ("b", "n"):
        ppr.set("marL", str(Emu(Inches(BUL_MARL))))
        ppr.set("indent", str(Emu(Inches(BUL_IND))))
    else:
        ppr.set("marL", "0"); ppr.set("indent", "0")
    ln = E("a:lnSpc"); ln.append(E("a:spcPct", val="100000")); ppr.append(ln)
    sb = E("a:spcBef"); sb.append(E("a:spcPts", val=str(0 if first else (SPC_HEAD if kind == "h" else SPC_ITEM) * 100)))
    ppr.append(sb)
    sa = E("a:spcAft"); sa.append(E("a:spcPts", val="0")); ppr.append(sa)
    if kind == "b":
        ppr.append(E("a:buSzPct", val="100000"))
        ppr.append(E("a:buFont", typeface="Arial"))
        ppr.append(E("a:buChar", char="●"))
    elif kind == "n":
        ppr.append(E("a:buSzPct", val="100000"))
        ppr.append(E("a:buFont", typeface="+mj-lt"))
        ppr.append(E("a:buAutoNum", type="arabicPeriod"))
    else:
        ppr.append(E("a:buNone"))
    p.append(ppr)
    for t, b in runs_of(kind, text):
        r = E("a:r")
        rpr = E("a:rPr", lang="en-US", sz=str(size * 100), dirty="0")
        if b:
            rpr.set("b", "1")
        if color:
            sf = E("a:solidFill"); sf.append(E("a:srgbClr", val=color)); rpr.append(sf)
        r.append(rpr)
        tt = E("a:t"); tt.text = t; r.append(tt)
        p.append(r)
    p.append(E("a:endParaRPr", lang="en-US", sz=str(size * 100), dirty="0"))
    return p


def fill_body(shape, paras, size=BODY_PT, align="l"):
    tb = shape.text_frame._txBody
    for p in tb.findall(qn("a:p")):
        tb.remove(p)
    for i, (kind, text) in enumerate(paras):
        tb.append(make_para(kind, text, i == 0, size, align))
    bp = tb.find(qn("a:bodyPr"))
    for k, v in (("lIns", INS), ("rIns", INS), ("tIns", INS_TB), ("bIns", INS_TB)):
        bp.set(k, str(Emu(Inches(v))))
    bp.set("wrap", "square"); bp.set("anchor", "t")


def place(shape, x, y, w, h):
    shape.left, shape.top, shape.width, shape.height = Inches(x), Inches(y), Inches(w), Inches(h)


def set_bar(shape, text, x, y, w):
    place(shape, x, y, w, BAR_H)
    r = shape.text_frame.paragraphs[0].runs[0]
    r.text = text


def add_text(slide, paras, x, y, w, h, size=BODY_PT, align="l", name=None):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tb.text_frame.word_wrap = True
    fill_body(tb, paras, size, align)
    return tb


def add_image(slide, path, x, y, w, name):
    pic = slide.shapes.add_picture(path, Inches(x), Inches(y), width=Inches(w))  # height from aspect
    pic.name = name
    locks = pic._element.find(f".//{qn('a:picLocks')}")
    if locks is None:
        cnv = pic._element.find(f".//{qn('p:cNvPicPr')}")
        locks = E("a:picLocks"); cnv.append(locks)
    locks.set("noChangeAspect", "1")
    return pic


# ----------------------------------------------------------------- layout
BAR_H = 0.73
COL_L = (0.12, 11.40)
COL_C = (11.65, 14.00)
COL_R = (25.78, 10.05)
TOP = 2.51

report = []


def check(name, top, h, need=None):
    bottom = top + h
    status = "OK"
    if need is not None and need > h + 1e-6:
        status = f"OVERFLOW by {need - h:.2f} in"
    if bottom > BOTTOM + 1e-6:
        status += f" | past bottom by {bottom - BOTTOM:.2f} in"
    report.append(f"{name:28} y={top:5.2f}..{bottom:5.2f}  h={h:5.2f}" + (f" need={need:5.2f}" if need else "") + f"  {status}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", default=DEFAULT_TEMPLATE)
    args = ap.parse_args()
    shutil.copyfile(args.template, OUT)  # never edit the original
    prs = Presentation(OUT)
    s = prs.slides[0]
    sh = {shape.shape_id: shape for shape in s.shapes}

    # Title + name line: re-text the template's runs, keeping their formatting.
    tparas = sh[55].text_frame.paragraphs
    tparas[0].runs[0].text = TITLE
    runs = tparas[1].runs
    runs[0].text, runs[1].text, runs[2].text = NAME_BOLD, " — ", NAME_REST

    # ---------------- LEFT: Motivation, Evaluation (was "User Studies"), Future Work
    x, w = COL_L
    y = TOP
    set_bar(sh[56], "Motivation", x, y, w); y += BAR_H + 0.08
    h = text_height(MOTIVATION, w)
    place(sh[63], x, y, w, h); fill_body(sh[63], MOTIVATION); check("Motivation text", y, h)
    y += h + 0.12
    strip_w = 8.8
    pic = add_image(s, os.path.join(ROOT, "results/poster/fall_strip.png"), x + (w - strip_w) / 2, y, strip_w, "Fall strip")
    ph = pic.height / 914400; check("Fall strip", y, ph); y += ph + GAP

    set_bar(sh[60], "Evaluation", x, y, w); y += BAR_H + 0.08
    h = text_height(EVALUATION, w)
    place(sh[65], x, y, w, h); fill_body(sh[65], EVALUATION); check("Evaluation text", y, h)

    # ---------------- RIGHT: Design Process, Ethical Considerations
    x, w = COL_R
    y = TOP
    set_bar(sh[59], "Design Process", x, y, w); y += BAR_H + 0.08
    h = text_height(DESIGN, w)
    place(sh[66], x, y, w, h); fill_body(sh[66], DESIGN); check("Design Process text", y, h)
    y += h + GAP
    set_bar(sh[62], "Ethical Considerations", x, y, w); y += BAR_H + 0.08
    h = text_height(ETHICS, w)
    place(sh[67], x, y, w, h); fill_body(sh[67], ETHICS); check("Ethics text", y, h)
    y += h + GAP
    set_bar(sh[61], "Future Work", x, y, w); y += BAR_H + 0.08
    h = text_height(FUTURE, w)
    place(sh[64], x, y, w, h); fill_body(sh[64], FUTURE); check("Future Work text", y, h)

    # ---------------- CENTER: System Features
    x, w = COL_C
    y = TOP
    set_bar(sh[58], "System Features", x, y, w); y += BAR_H + 0.12
    dw = 13.5
    pic = add_image(s, os.path.join(ROOT, "results/poster/system_diagram.png"), x + (w - dw) / 2, y, dw, "System diagram")
    ph = pic.height / 914400; check("System diagram", y, ph); y += ph + 0.1
    h = text_height(SYSTEM, w)
    add_text(s, SYSTEM, x, y, w, h, name="System Features bullets"); check("System Features bullets", y, h)
    y += h + GAP

    # bottom block: edge finder (left) + QR (right); results table + its note underneath
    hdr_pt = BODY_PT
    c0 = max(font(True, BODY_PT).getlength(r[0]) / 10 for r in TABLE[1:]) / 72 + 0.3
    c1 = font(True, hdr_pt).getlength("Normal") / 10 / 72 + 0.35
    c2 = font(True, hdr_pt).getlength("Weakened") / 10 / 72 + 0.35
    col_w = [c0, c1, c2]
    row_h = 0.52
    hdr_lines = n_lines([(TABLE[0][0], True)], (col_w[0] - 0.16) * 72, hdr_pt)
    hdr_h = max(row_h, hdr_lines * hdr_pt * LINE / 72 + 0.14)
    th_ = hdr_h + row_h * (len(TABLE) - 1)
    url_w = font(False, BODY_PT).getlength("26lucasc.github.io/roboval") / 10 / 72 + 2 * INS + 0.1
    qr_col = max(2.25, url_w)
    # widest edge finder that leaves room for the QR column and the table below
    ew = min(w - qr_col - 0.5, (BOTTOM - y - th_ - 0.2) * 4572 / 2417)
    pic = add_image(s, os.path.join(ROOT, "results/poster/edge_finder.png"), x, y, ew, "Edge finder")
    ph = pic.height / 914400; check(f"Edge finder ({ew:.2f} in wide)", y, ph)

    qx = x + ew + 0.25
    cap = [("p", "**See the AI think:**"), ("p", "26lucasc.github.io/roboval")]
    ch = text_height(cap, qr_col)
    qy = y + max(0, (ph - 2.25 - 0.05 - ch) / 2)
    add_image(s, os.path.join(ROOT, "docs/qr.png"), qx + (qr_col - 2.25) / 2, qy, 2.25, "QR code")
    check("QR code", qy, 2.25)
    add_text(s, cap, qx, qy + 2.3, qr_col, ch, align="ctr", name="QR caption")
    check("QR caption", qy + 2.3, ch)

    ty = y + ph + 0.2
    gt = s.shapes.add_table(len(TABLE), 3, Inches(x), Inches(ty), Inches(sum(col_w)), Inches(th_))
    gt.name = "Results table"
    tbl = gt.table
    tbl.first_row = True
    from pptx.enum.text import PP_ALIGN
    for j, cw in enumerate(col_w):
        tbl.columns[j].width = Inches(cw)
    for i, row in enumerate(TABLE):
        tbl.rows[i].height = Inches(hdr_h if i == 0 else row_h)
        for j, val in enumerate(row):
            cell = tbl.cell(i, j)
            cell.margin_left = cell.margin_right = Inches(0.08)
            cell.margin_top = cell.margin_bottom = Inches(0.04)
            tf = cell.text_frame
            tf.word_wrap = True
            para = tf.paragraphs[0]
            para.text = ""
            r = para.add_run(); r.text = val
            r.font.size = Pt(hdr_pt if i == 0 else BODY_PT)
            r.font.name = "Arial"
            r.font.bold = (i == 0 or j == 0 or i == 1)
            para.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.RIGHT
            cell.fill.solid()
            if i == 0:
                cell.fill.fore_color.rgb = RED
                r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            else:
                cell.fill.fore_color.rgb = RGBColor(0xF1, 0xEE, 0xEA) if i % 2 else RGBColor(0xFF, 0xFF, 0xFF)
                r.font.color.rgb = RGBColor(0x2A, 0x78, 0xD6) if i == 1 else RGBColor(0x0B, 0x0B, 0x0B)
    check("Results table", ty, th_)
    nx = x + sum(col_w) + 0.3
    nw = x + w - nx - 0.25
    note = [("p", TABLE_NOTE)]
    nh = text_height(note, nw)
    add_text(s, note, nx, ty + (th_ - nh) / 2, nw, nh, name="Table note")
    check("Table note (beside table)", ty, nh)

    prs.save(OUT)
    print("\n".join(report))
    print(f"\nwrote {OUT}")


if __name__ == "__main__":
    main()
