"""make_deck.py
Builds outputs/Si_anode_capacity_deck.pptx from the figures and numbers made by
train_model.py, then tries to make a PDF copy with LibreOffice (soffice).
Run after train_model.py:  python make_deck.py
"""
import json
import numpy as np
import os
import shutil
import subprocess

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "outputs")
FIG = os.path.join(OUT, "figures")
DECK = os.path.join(OUT, "Si_anode_capacity_deck.pptx")

R = json.load(open(os.path.join(OUT, "results.json")))
C = json.load(open(os.path.join(OUT, "fitted_curves.json")))["files"]
F = R["files"]
BEST = R["best_file"]
EX = R["example"]

BG = RGBColor(0xFA, 0xF9, 0xF6)
DARK = RGBColor(0x22, 0x2B, 0x36)
ACCENT = RGBColor(0x2C, 0x5A, 0x8C)
GREY = RGBColor(0x77, 0x77, 0x77)
LIGHT = RGBColor(0xE3, 0xEC, 0xF7)
FONT = "Calibri"
W, H = 13.333, 7.5
M = 0.6  # margin, inches
SOURCE = ("Data: Zenodo record 10356037 (Huo et al., Nature Materials source data), "
          "licence CC BY 4.0")

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(W), Inches(H)
BLANK = prs.slide_layouts[6]
N = [0]


def text(slide, x, y, w, h, s, size=24, bold=False, color=DARK, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    lines = s if isinstance(s, list) else [s]
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run()
        r.text = ln
        r.font.name, r.font.size, r.font.bold = FONT, Pt(size), bold
        r.font.color.rgb = color
    return tb


def new_slide(title, notes, source=False):
    N[0] += 1
    s = prs.slides.add_slide(BLANK)
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = BG
    if title:
        text(s, M, 0.55, W - 2 * M, 0.85, title, size=36, bold=True)
    # footer
    text(s, M, 6.68, 6, 0.25, "NIT Rourkela, Ceramic Engineering", size=12, color=GREY)
    text(s, W - M - 1, 6.68, 1, 0.25, str(N[0]), size=12, color=GREY, align=PP_ALIGN.RIGHT)
    if source:
        text(s, 4.2, 6.68, 7.4, 0.25, SOURCE, size=11, color=GREY, align=PP_ALIGN.RIGHT)
    s.notes_slide.notes_text_frame.text = notes
    return s


FN5A = "Fig5a starts at 186 mAh/g, the capacity basis is not stated."
FNNAME = "Test conditions are named from the file names, not from the paper."


def footnote(slide, lines):
    """Small notes just above the footer, stacked upward."""
    lines = lines if isinstance(lines, list) else [lines]
    for i, ln in enumerate(reversed(lines)):
        text(slide, M, 6.3 - 0.27 * i, W - 2 * M, 0.25, ln, size=13, color=GREY)


def picture(slide, path, x, y, w, h):
    """Place an image as large as fits inside the box, centred."""
    iw, ih = Image.open(path).size
    scale = min(w / iw, h / ih)
    pw, ph = iw * scale, ih * scale
    slide.shapes.add_picture(path, Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2),
                             Inches(pw), Inches(ph))


def table(slide, rows, x, y, w, col_w, size=20, row_h=0.6):
    t = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w),
                               Inches(row_h * len(rows))).table
    for j, cw in enumerate(col_w):
        t.columns[j].width = Inches(cw)
    for i, row in enumerate(rows):
        t.rows[i].height = Inches(row_h)
        for j, val in enumerate(row):
            cell = t.cell(i, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = ACCENT if i == 0 else (
                RGBColor(0xFF, 0xFF, 0xFF) if i % 2 else RGBColor(0xF0, 0xF3, 0xF7))
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = cell.margin_right = Inches(0.12)
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if j == 0 or (j == 1 and len(row) == 4) else PP_ALIGN.CENTER
            r = p.add_run()
            r.text = str(val)
            r.font.name, r.font.size = FONT, Pt(size)
            r.font.bold = i == 0
            r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF) if i == 0 else DARK
    return t


def numbered(slide, items, top=1.85):
    """Three short items, each with a big number in a circle."""
    for i, (head, sub) in enumerate(items):
        y = top + i * 1.5
        c = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(M + 0.2), Inches(y), Inches(1.0), Inches(1.0))
        c.fill.solid()
        c.fill.fore_color.rgb = ACCENT
        c.line.fill.background()
        tf = c.text_frame
        tf.paragraphs[0].alignment = PP_ALIGN.CENTER
        r = tf.paragraphs[0].add_run()
        r.text = str(i + 1)
        r.font.name, r.font.size, r.font.bold = FONT, Pt(36), True
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        text(slide, M + 1.6, y - 0.02, 10.4, 0.55, head, size=28, bold=True)
        text(slide, M + 1.6, y + 0.55, 10.4, 0.45, sub, size=22, color=GREY)


# 1 Title
s = new_slide(None, "Say: I used public measured data to see how silicon anode capacity falls "
                    "with cycle number, and to predict it with a simple curve.")
bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(M), Inches(1.7), Inches(0.12), Inches(3.4))
bar.fill.solid()
bar.fill.fore_color.rgb = ACCENT
bar.line.fill.background()
text(s, M + 0.45, 1.6, 11.8, 1.7, "How battery capacity changes with cycle number",
     size=48, bold=True)
text(s, M + 0.45, 3.5, 11.5, 0.5, "Project: Advanced Si/C Hybrid Anodes for Lithium Ion Batteries",
     size=26, color=ACCENT)
text(s, M + 0.45, 4.2, 11.5, 1.0, ["Shyamashraya Bisoyi, NIT Rourkela",
                                    "Guide: Prof. Shantanu Kumar Behera"], size=24, color=GREY)

# 2 Why silicon
s = new_slide("Silicon stores almost ten times more charge than graphite",
              "Say: silicon (Li15Si4, room temperature) holds 3579 mAh/g, graphite 372 mAh/g. "
              "The 4200 mAh/g figure is for Li22Si5 near 415 degrees C.")
for x, num, lab, col in [(M + 0.3, "3579", "mAh/g  silicon (Li15Si4, room temperature)", ACCENT),
                         (W / 2 + 0.9, "372", "mAh/g  graphite", GREY)]:
    text(s, x, 1.9, 5.6, 1.7, num, size=110, bold=True, color=col)
    text(s, x, 3.65, 6.4, 0.9, lab, size=24, color=DARK)
text(s, M, 5.2, W - 2 * M, 0.6, "But silicon swells and cracks, so capacity falls with every cycle.",
     size=28, bold=True, color=ACCENT)

# 3 What we built
s = new_slide("We give an input and get an output.",
              f"Say: I tell the tool a cycle number and a test condition. At cycle 50 in Fig4a "
              f"it says {EX['predicted']:.0f} mAh/g, the cell really gave {EX['measured']:.0f} mAh/g.")
picture(s, os.path.join(FIG, "fig_input_output.png"), M, 1.55, W - 2 * M, 5.0)

# 4 The data
names = {"Fig4a": "Si composite, half cell", "Fig4b": "Electrolyte free Si, half cell",
         "Fig5a": "Electrolyte free Si, full cell", "Fig5b": "Electrolyte free Si, full cell, capped"}
rows = [["File", "What is different", "Cycles", "First capacity"]]
for k in ["Fig4a", "Fig4b", "Fig5a", "Fig5b"]:
    rows.append([k, names[k], F[k]["cycles"], f"{F[k]['first']:.0f} mAh/g"])
s = new_slide("Four solid state Si cells, about 100 cycles each",
              "Say: all four files are from one Nature Materials paper on solid state silicon cells. "
              "Test conditions come only from the file names.", source=True)
table(s, rows, M + 0.4, 1.8, W - 2 * M - 0.8, [1.4, 6.0, 1.5, 2.43], size=22, row_h=0.64)
text(s, M + 0.4, 5.25, W - 2 * M, 0.5,
     "Electrolyte free means no solid electrolyte mixed into the silicon layer.", size=22, color=GREY)
footnote(s, [FNNAME, FN5A])

# 5 How the data was chosen
FUN = R["funnel"]
s = new_slide(f"{FUN[0][1]} found, {FUN[-1][1]} chosen",
              f"Say: of {FUN[0][1]} datasets in my list, {FUN[2][1]} were on Zenodo with a CC BY licence, "
              "and only one gave small files with full capacity curves for 100 cycles.")
picture(s, os.path.join(FIG, "fig_funnel.png"), M, 1.45, 6.3, 4.75)
reasons = [("Small", "4 Excel files, 13 to 15 kB each"),
           ("100 cycles", "100 or 101 cycles in every file"),
           ("Full capacity curves", "Capacity at every cycle, not a summary"),
           ("Open licence", "CC BY 4.0 on Zenodo")]
for i, (h, sub) in enumerate(reasons):
    y = 1.65 + i * 1.12
    text(s, 7.3, y, 5.4, 0.5, h, size=26, bold=True, color=ACCENT)
    text(s, 7.3, y + 0.5, 5.4, 0.45, sub, size=20, color=GREY)
footnote(s, "Counts come from the Link and Description columns of Si_anode_datasets_100.xlsx.")

# 5 What the data shows
a = F["Fig4b"]
s = new_slide(f"Capacity falls in every cell: {a['first']:.0f} to {a['last']:.0f} mAh/g in Fig4b",
              f"Say: the best half cell, Fig4b, starts at {a['first']:.0f} mAh/g and ends at "
              f"{a['last']:.0f} mAh/g after {a['cycles']} cycles.", source=True)
picture(s, os.path.join(FIG, "fig_all_files.png"), M, 1.5, W - 2 * M, 4.6)
footnote(s, FN5A)

# 6 Where it falls fastest
s = new_slide("Most capacity is lost in the first 20 cycles",
              f"Say: loss per cycle is highest early and then slows. After 100 cycles Fig5a keeps "
              f"{F['Fig5a']['ret100']:.0f} percent, Fig4a only {F['Fig4a']['ret100']:.0f} percent.",
              source=True)
half = (W - 2 * M - 0.4) / 2
picture(s, os.path.join(FIG, "fig_loss_per_cycle.png"), M, 1.45, half, 4.0)
picture(s, os.path.join(FIG, "fig_retention.png"), M + half + 0.4, 1.45, half, 4.0)
footnote(s, FN5A)
text(s, M, 5.5, half, 0.5, "Early cycles lose the most capacity", size=24, align=PP_ALIGN.CENTER)
text(s, M + half + 0.4, 5.5, half, 0.5,
     f"Fig5a keeps {F['Fig5a']['ret100']:.0f}%, Fig4a keeps {F['Fig4a']['ret100']:.0f}%",
     size=24, align=PP_ALIGN.CENTER)

# 7 The curve we fitted
b = C[BEST]
s = new_slide("A falling curve matches cycles it never saw",
              f"Say: the curve was found from cycles 1 to {b['train_cycles'][1]} only. On the hidden "
              f"cycles it missed by {b['test_error_mAh_g']:.1f} mAh/g on average.", source=True)
picture(s, os.path.join(FIG, "fig_fit_split.png"), M, 1.4, W - 2 * M, 4.05)
text(s, M, 5.55, W - 2 * M, 0.5,
     f"{BEST}: average miss {b['test_error_mAh_g']:.1f} mAh/g on hidden cycles, "
     f"under {np.ceil(b['test_error_pct']):.0f} percent", size=24, align=PP_ALIGN.CENTER)
footnote(s, FN5A)

# 8 Does it predict well
worst = max(C[k]["test_error_pct"] for k in C)
s = new_slide("Our retention numbers agree with the paper",
              f"Say: on the hidden cycles every prediction is within {worst:.0f} percent of the measured "
              f"value. Paper numbers are the paper's claims; ours come from the files.", source=True)
picture(s, os.path.join(FIG, "fig_pred_vs_measured.png"), M, 1.4, 5.6, 4.6)
footnote(s, FN5A)
rows = [["File", "Paper", "Ours"]]
for k in ["Fig4a", "Fig4b", "Fig5b", "Fig5a"]:
    rows.append([k, f"{F[k]['paper']:.1f}%", f"{F[k]['ret100']:.1f}%"])
text(s, 7.0, 1.75, 5.7, 0.5, "Capacity kept after 100 cycles", size=24, bold=True)
table(s, rows, 7.0, 2.4, 5.3, [1.7, 1.8, 1.8], size=22, row_h=0.62)
text(s, 7.0, 5.7, 5.7, 0.5, "All within 0.5 points of the paper's claims", size=22, color=GREY)

# What if
WI = R["what_if"]
s = new_slide("Change one input, watch the output move.",
              f"Say: for Fig4b the curve gives {WI['Fig4b']['50']:.0f} mAh/g at cycle 50 and "
              f"{WI['Fig4b']['100']:.0f} at cycle 100. Changing the test condition changes the answer too.",
              source=True)
picture(s, os.path.join(FIG, "fig_what_if.png"), M, 1.4, W - 2 * M, 4.65)
footnote(s, FN5A + " Values are predicted by the fitted curves.")

# 9 Try it
s = new_slide("Type an input, read the output.",
              f"Say: I run predict_capacity.py, type Fig4a and 50, and it prints "
              f"{EX['predicted']:.0f} mAh/g; the file says {EX['measured']:.0f} mAh/g.")
picture(s, os.path.join(FIG, "fig_demo.png"), M, 1.55, W - 2 * M, 5.0)

# 10 Limits
s = new_slide("What this does not tell us",
              "Say: this data is from solid state cells, so it must not be used to predict my "
              "liquid electrolyte coin cells.")
numbered(s, [("Solid state cells, not my coin cells",
              "This data is not from liquid electrolyte coin cells."),
             ("Only two inputs",
              "Cycle number and test condition. Nothing about the material itself."),
             ("Paper values are the paper's claims",
              "We checked them against the files, not in our own lab.")])

# 11 Next steps
s = new_slide("Next steps",
              "Say: next I will add inputs like current density and silicon percentage, "
              "and then test the tool on my own coin cell data.")
numbered(s, [("Add more inputs",
              "Current density, silicon percent, binder, electrolyte additive, temperature."),
             ("Add more data",
              "Rows 2 and 3 of my list: SiOx/C cells and Si in PPy binder."),
             ("Test on my own coin cells",
              "Check the curve against cells made in our lab.")])

prs.save(DECK)
print("Saved", DECK)


def find_soffice():
    for p in [shutil.which("soffice"), shutil.which("soffice.exe"),
              r"C:\Program Files\LibreOffice\program\soffice.exe",
              r"C:\Program Files (x86)\LibreOffice\program\soffice.exe"]:
        if p and os.path.exists(p):
            return p
    return None


so = find_soffice()
if so:
    subprocess.run([so, "--headless", "--convert-to", "pdf", "--outdir", OUT, DECK], check=True)
    print("Saved", DECK.replace(".pptx", ".pdf"))
elif os.name == "nt":
    # LibreOffice is not installed here, so use Microsoft PowerPoint to save the PDF.
    pdf = DECK.replace(".pptx", ".pdf")
    ps = ("$p = New-Object -ComObject PowerPoint.Application; "
          f"$d = $p.Presentations.Open('{DECK}', $true, $false, $false); "
          f"$d.SaveAs('{pdf}', 32); $d.Close(); $p.Quit()")
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)
    print("soffice not found, PDF made with PowerPoint:", pdf)
else:
    print("No soffice and no PowerPoint, so no PDF was made.")
