"""make_dashboard.py
Reads the files in outputs and writes dashboard/index.html, one page that opens
by double clicking, with no server and no internet.
Run:  python make_dashboard.py
"""
import csv
import glob
import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "outputs")
DASH = os.path.join(ROOT, "dashboard")

curves = json.load(open(os.path.join(OUT, "fitted_curves.json")))
results = json.load(open(os.path.join(OUT, "results.json")))
ORDER = ["Fig4a", "Fig4b", "Fig5a", "Fig5b"]


def read_clean(key):
    path = [p for p in glob.glob(os.path.join(OUT, "clean_*.csv"))
            if os.path.basename(p).startswith("clean_" + key)][0]
    with open(path) as fh:
        rows = list(csv.DictReader(fh))
    return {int(float(r["cycle"])): float(r["capacity_mAh_per_g"]) for r in rows}


def life(meas, frac):
    first = meas[min(meas)]
    for c in sorted(meas):
        if meas[c] <= frac * first:
            return c
    return None


cells = {}
for k in ORDER:
    cv, rs = curves["files"][k], results["files"][k]
    meas = read_clean(k)
    e, s = cv["exponential"], cv["straight_line"]
    cells[k] = dict(
        name=k, label=rs["label"], color=rs["color"], better=cv["better"],
        a=e["a"], b=e["b"], c=e["c"], m=s["m"], k=s["k"],
        meas={str(c): v for c, v in meas.items()},
        first=meas[min(meas)], lastCycle=max(meas),
        train=cv["train_cycles"], test=cv["test_cycles"],
        miss=cv["test_error_mAh_g"], ret100=rs["ret100"], paper=rs["paper"],
        life80=life(meas, 0.8), life50=life(meas, 0.5),
    )
    print(f"{k}: falls to 80% at cycle {cells[k]['life80']}, to 50% at cycle {cells[k]['life50']}")

DATA = dict(order=ORDER, cells=cells,
            source="Zenodo record 10356037, Huo et al., Nature Materials, CC BY 4.0")

TEMPLATE = open(os.path.join(ROOT, "dashboard_template.html"), encoding="utf8").read()
LOGIC = open(os.path.join(ROOT, "dashboard_logic.js"), encoding="utf8").read()
html = (TEMPLATE.replace("/*__DATA__*/", "const D = " + json.dumps(DATA) + ";")
        .replace("/*__LOGIC__*/", LOGIC))
os.makedirs(DASH, exist_ok=True)
with open(os.path.join(DASH, "index.html"), "w", encoding="utf8", newline="\n") as fh:
    fh.write(html)
print("Saved dashboard/index.html")
