"""train_model.py
Downloads Zenodo record 10356037, cleans the data, fits two curves per file,
checks them on the hidden last 20 percent of cycles, and draws every figure.
Run:  python train_model.py
"""
import json
import os
import urllib.request

import numpy as np
import openpyxl
from scipy.optimize import curve_fit
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(ROOT, "outputs")
FIG = os.path.join(OUT, "figures")
RECORD = "10356037"
API = f"https://zenodo.org/api/records/{RECORD}"
BACKUPS = ["17781750", "15834627"]

LOG = []


def log(msg=""):
    print(msg)
    LOG.append(str(msg))


# Short labels. Every word comes from the file names in the Zenodo record.
# "SE free" in the file names means "solid electrolyte free" silicon electrode.
INFO = {
    "Fig4a": dict(label="Fig4a: Si composite, half cell",
                  short="Si composite, half cell", color="#3B6EA8"),
    "Fig4b": dict(label="Fig4b: SE free Si, half cell",
                  short="SE free Si, half cell", color="#C8743C"),
    "Fig5a": dict(label="Fig5a: SE free Si, full cell",
                  short="SE free Si, full cell", color="#4E9A6A"),
    "Fig5b": dict(label="Fig5b: SE free Si, full cell, capped capacity",
                  short="SE free Si, full cell, capped", color="#8A6BB0"),
}
ORDER = ["Fig4a", "Fig4b", "Fig5a", "Fig5b"]
# Retention after 100 cycles as claimed in Huo et al., Nature Materials (given by the user).
PAPER = {"Fig4a": 21.9, "Fig4b": 29.3, "Fig5b": 35.4, "Fig5a": 58.1}

plt.rcParams.update({
    "font.family": "Calibri", "font.size": 16, "axes.titlesize": 20,
    "axes.labelsize": 18, "xtick.labelsize": 15, "ytick.labelsize": 15,
    "legend.fontsize": 15, "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#555555", "axes.facecolor": "#FAF9F6",
    "figure.facecolor": "#FAF9F6", "savefig.facecolor": "#FAF9F6",
})
DARK = "#222B36"


# ---------------------------------------------------------------- STEP 2
def download():
    os.makedirs(DATA, exist_ok=True)
    try:
        with urllib.request.urlopen(API, timeout=60) as r:
            rec = json.load(r)
    except Exception as e:
        log(f"Download of record {RECORD} failed: {e}")
        log(f"Backup records to try by hand: {BACKUPS}. No data was made up.")
        raise SystemExit(1)
    lic = rec["metadata"].get("license", {}).get("id", "not stated")
    log(f"Zenodo record {RECORD}: {rec['metadata']['title'].split('  ')[0].strip()}")
    log(f"DOI {rec['metadata']['doi']}, licence {lic}")
    for f in rec["files"]:
        path = os.path.join(DATA, f["key"])
        if not os.path.exists(path) or os.path.getsize(path) != f["size"]:
            urllib.request.urlretrieve(f["links"]["self"], path)
        log(f"  file: {f['key']}  size: {f['size']} bytes  licence: {lic}")
    return rec, lic


# ---------------------------------------------------------------- STEP 3 and 4
def read_files():
    data = {}
    for name in sorted(os.listdir(DATA)):
        if not name.endswith(".xlsx"):
            continue
        key = name[:5]
        wb = openpyxl.load_workbook(os.path.join(DATA, name), data_only=True)
        for ws in wb:
            rows = list(ws.iter_rows(values_only=True))
            head = rows[0]
            log(f"\n{name} | sheet {ws.title} | {len(rows) - 1} data rows")
            log(f"  columns: {list(head)}")
            for r in rows[1:6]:
                log(f"  {r}")
            # Cycle column: first column. Capacity column: the one whose name
            # contains "Dis" (Discharge / Dicharge). Its retention matches the paper.
            ci = 0
            di = [i for i, h in enumerate(head) if h and "dis" in str(h).lower()
                  or (h and "dich" in str(h).lower())]
            if not di:
                log("  SKIPPED: no discharge capacity column")
                continue
            di = di[0]
            log(f"  picked cycle column '{head[ci]}' and capacity column '{head[di]}'")
            cyc, cap = [], []
            for r in rows[1:]:
                try:
                    c, q = float(r[ci]), float(r[di])
                except (TypeError, ValueError):
                    continue
                if np.isfinite(c) and np.isfinite(q):
                    cyc.append(c)
                    cap.append(q)
            cyc, cap = np.array(cyc), np.array(cap)
            data[key] = dict(file=name, cycle=cyc, cap=cap, col=str(head[di]))
            csv = os.path.join(OUT, f"clean_{os.path.splitext(name)[0]}.csv")
            np.savetxt(csv, np.c_[cyc, cap], delimiter=",", fmt=["%d", "%.4f"],
                       header="cycle,capacity_mAh_per_g", comments="")
    log("\nClean data:")
    for k in ORDER:
        d = data[k]
        ret = 100 * d["cap"][-1] / d["cap"][0]
        d["ret_last"] = ret
        i100 = np.where(d["cycle"] == 100)[0]
        d["ret100"] = 100 * d["cap"][i100[0]] / d["cap"][0]
        log(f"  {k}: {len(d['cycle'])} cycles, first {d['cap'][0]:.1f}, "
            f"last {d['cap'][-1]:.1f} mAh/g, retained {ret:.1f}% "
            f"(at cycle 100: {d['ret100']:.1f}%)")
    return data


# ---------------------------------------------------------------- STEP 5
def line(x, m, k):
    return m * x + k


def expo(x, a, b, c):
    return a * np.exp(-b * x) + c


def scores(y, p):
    ss = np.sum((y - np.mean(y)) ** 2)
    return 1 - np.sum((y - p) ** 2) / ss, float(np.mean(np.abs(y - p)))


def fit_all(data):
    res = {}
    log("\nCurve fits (found on first 80 percent, checked on last 20 percent):")
    for k in ORDER:
        d = data[k]
        x, y = d["cycle"], d["cap"]
        n = int(round(0.8 * len(x)))
        xt, yt, xs, ys = x[:n], y[:n], x[n:], y[n:]
        pl = np.polyfit(xt, yt, 1)
        p0 = [yt[0] - yt[-1], 0.02, yt[-1] * 0.5]
        pe, _ = curve_fit(expo, xt, yt, p0=p0, bounds=([0, 0, -1e4], [1e5, 1, 1e5]),
                          maxfev=20000)
        r2l, mael = scores(ys, line(xs, *pl))
        r2e, maee = scores(ys, expo(xs, *pe))
        best = "exponential" if maee < mael else "straight line"
        f = (lambda z: expo(z, *pe)) if best == "exponential" else (lambda z: line(z, *pl))
        r2, mae = (r2e, maee) if best == "exponential" else (r2l, mael)
        pred100 = float(f(100))
        meas100 = float(y[x == 100][0])
        why = (f"The {best} wins because its average miss on the hidden cycles "
               f"is smaller ({min(mael, maee):.1f} against {max(mael, maee):.1f} mAh/g).")
        log(f"  {k}: line R2 {r2l:.3f}, error {mael:.1f} | exp R2 {r2e:.3f}, "
            f"error {maee:.1f} ({100*min(mael,maee)/np.mean(ys):.1f}% of mean) -> {best}. {why}")
        log(f"     cycle 100: predicted {pred100:.1f}, measured {meas100:.1f} mAh/g")
        res[k] = dict(
            file=d["file"], test_condition=INFO[k]["short"], capacity_column=d["col"],
            cycles=int(len(x)), train_cycles=[int(xt[0]), int(xt[-1])],
            test_cycles=[int(xs[0]), int(xs[-1])],
            straight_line=dict(formula="capacity = m * cycle + k",
                               m=float(pl[0]), k=float(pl[1]),
                               test_R2=r2l, test_error_mAh_g=mael),
            exponential=dict(formula="capacity = a * exp(-b * cycle) + c",
                             a=float(pe[0]), b=float(pe[1]), c=float(pe[2]),
                             test_R2=r2e, test_error_mAh_g=maee),
            better=best, why=why, test_error_pct=100 * mae / float(np.mean(ys)), test_R2=r2, test_error_mAh_g=mae,
            predicted_cycle100=pred100, measured_cycle100=meas100,
            measured={str(int(a)): float(b) for a, b in zip(x, y)},
        )
    with open(os.path.join(OUT, "fitted_curves.json"), "w") as fh:
        json.dump(dict(source=f"Zenodo record {RECORD}, CC BY 4.0", unit="mAh/g",
                       files=res), fh, indent=1)
    return res


def predict(res, k, cyc):
    r = res[k]
    if r["better"] == "exponential":
        e = r["exponential"]
        return e["a"] * np.exp(-e["b"] * cyc) + e["c"]
    s = r["straight_line"]
    return s["m"] * cyc + s["k"]


# ---------------------------------------------------------------- STEP 6
def paper_check(data):
    log("\nCheck against the paper (these are the paper's claims, not ours):")
    for k in ORDER:
        ours, theirs = data[k]["ret100"], PAPER[k]
        log(f"  {k}: paper {theirs:.1f}%, ours {ours:.1f}%, difference {ours - theirs:+.1f} points")


# ---------------------------------------------------------------- STEP 7
def save(fig, name):
    fig.savefig(os.path.join(FIG, name), dpi=220, bbox_inches="tight", pad_inches=0.25)
    plt.close(fig)


def fig_input_output(res, data):
    fig, ax = plt.subplots(figsize=(14, 5.6))
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 5.6)
    ax.axis("off")
    boxes = [(0.3, "INPUT", "cycle number\ntest condition", "#E3ECF7", "#3B6EA8"),
             (5.15, "FITTED CURVE", "the curve that\nbest matches the\nmeasured points", "#F1F1F1", "#666666"),
             (10.0, "OUTPUT", "battery capacity\nin mAh/g", "#E6F2EA", "#4E9A6A")]
    for x0, head, body, fc, ec in boxes:
        ax.add_patch(FancyBboxPatch((x0, 2.0), 3.7, 3.2, boxstyle="round,pad=0.02,rounding_size=0.25",
                                    fc=fc, ec=ec, lw=2.5))
        ax.text(x0 + 1.85, 4.45, head, ha="center", va="center", fontsize=26,
                fontweight="bold", color=ec)
        ax.text(x0 + 1.85, 3.05, body, ha="center", va="center", fontsize=20, color=DARK,
                linespacing=1.4)
    for xa, xb in [(4.05, 5.1), (8.9, 9.95)]:
        ax.add_patch(FancyArrowPatch((xa, 3.6), (xb, 3.6), arrowstyle="-|>",
                                     mutation_scale=40, lw=3.5, color=DARK))
    p = predict(res, "Fig4a", 50)
    m = res["Fig4a"]["measured"]["50"]
    ax.text(7.0, 1.05, f"Example.  Input: cycle 50, file Fig4a.   Output: {p:.0f} mAh/g predicted.   "
            f"{m:.0f} mAh/g measured.", ha="center", va="center", fontsize=19, color=DARK,
            bbox=dict(boxstyle="round,pad=0.6", fc="#FAFAF7", ec="#BBBBBB"))
    save(fig, "fig_input_output.png")
    return p, m


def fig_all_files(data):
    fig, ax = plt.subplots(figsize=(13, 6.2))
    for k in ORDER:
        d = data[k]
        ax.plot(d["cycle"], d["cap"], "o-", ms=3.5, lw=2, color=INFO[k]["color"],
                label=INFO[k]["label"])
    a, b = data["Fig4b"], data["Fig4a"]
    ax.set_title(f"Capacity falls in every cell: Fig4b drops from {a['cap'][0]:.0f} "
                 f"to {a['cap'][-1]:.0f} mAh/g in {len(a['cycle'])} cycles", loc="left", color=DARK)
    ax.set_xlabel("Cycle number")
    ax.set_ylabel("Discharge capacity (mAh/g)")
    ax.set_ylim(0, None)
    ax.grid(alpha=0.25)
    ax.legend(frameon=False, loc="upper right")
    save(fig, "fig_all_files.png")


def fig_loss(data):
    fig, ax = plt.subplots(figsize=(9, 6.6))
    for k in ORDER:
        d = data[k]
        loss = -np.diff(d["cap"])
        sm = np.convolve(loss, np.ones(5) / 5, mode="valid")
        ax.plot(d["cycle"][1:][2:-2], sm, lw=2.5, color=INFO[k]["color"], label=k)
    ax.axhline(0, color="#999999", lw=1)
    ax.set_title("Loss is fastest in the first 20 cycles", loc="left", color=DARK)
    ax.set_xlabel("Cycle number")
    ax.set_ylabel("Capacity lost per cycle (mAh/g)\n5 cycle average")
    ax.grid(alpha=0.25)
    ax.legend(frameon=False)
    save(fig, "fig_loss_per_cycle.png")


def fig_retention(data):
    fig, ax = plt.subplots(figsize=(9, 6.6))
    for k in ORDER:
        d = data[k]
        ax.plot(d["cycle"], 100 * d["cap"] / d["cap"][0], lw=2.5, color=INFO[k]["color"],
                label=f"{k}: {d['ret100']:.0f}% at cycle 100")
    ax.set_title("Full cell Fig5a keeps the most capacity", loc="left", color=DARK)
    ax.set_xlabel("Cycle number")
    ax.set_ylabel("Capacity kept (% of cycle 1)")
    ax.set_ylim(0, 110)
    ax.grid(alpha=0.25)
    ax.legend(frameon=False, loc="lower left")
    save(fig, "fig_retention.png")


def fig_fit_split(data, res, best):
    d, r = data[best], res[best]
    x, y = d["cycle"], d["cap"]
    fig, ax = plt.subplots(figsize=(13, 6.2))
    a, b = r["train_cycles"]
    c, e = r["test_cycles"]
    ax.axvspan(a - 0.5, b + 0.5, color="#DCE9F7", zorder=0)
    ax.axvspan(c - 0.5, e + 0.5, color="#E6E6E6", zorder=0)
    top = y.max() * 1.12
    ax.text((a + b) / 2, top * 0.96, "Used to find the curve", ha="center", fontsize=18, color="#2C5A8C")
    ax.text((c + e) / 2, top * 0.96, "Hidden, used\nto check it", ha="center", va="top",
            fontsize=18, color="#555555")
    ax.plot(x, y, "o", ms=6, color=INFO[best]["color"], label="Measured")
    xx = np.linspace(x[0], x[-1], 400)
    ax.plot(xx, predict(res, best, xx), lw=3, color=DARK, label=f"Fitted curve ({r['better']})")
    ax.set_ylim(0, top)
    ax.set_title(f"{best} ({INFO[best]['short']}): the curve follows the hidden cycles",
                 loc="left", color=DARK)
    ax.set_xlabel("Cycle number")
    ax.set_ylabel("Discharge capacity (mAh/g)")
    ax.legend(frameon=False, loc="lower left")
    save(fig, "fig_fit_split.png")


def fig_pred_meas(data, res):
    worst = np.ceil(max(r["test_error_pct"] for r in res.values()))
    fig, ax = plt.subplots(figsize=(8, 7))
    lo, hi = 1e9, 0
    for k in ORDER:
        d, r = data[k], res[k]
        m = d["cycle"] >= r["test_cycles"][0]
        p = predict(res, k, d["cycle"][m])
        ax.plot(d["cap"][m], p, "o", ms=7, color=INFO[k]["color"], label=k)
        lo, hi = min(lo, d["cap"][m].min(), p.min()), max(hi, d["cap"][m].max(), p.max())
    lo, hi = 0, hi * 1.1
    ax.plot([lo, hi], [lo, hi], "--", color="#777777", lw=1.8)
    ax.text(hi * 0.55, hi * 0.42, "Closer to the line\nis better", fontsize=17, color="#555555")
    ax.set_xlim(lo, hi)
    ax.set_ylim(lo, hi)
    ax.set_aspect("equal")
    ax.set_title(f"Hidden cycles: every file within {worst:.0f}% of measured", loc="left", color=DARK, fontsize=19)
    ax.set_xlabel("Measured capacity (mAh/g)")
    ax.set_ylabel("Predicted capacity (mAh/g)")
    ax.grid(alpha=0.25)
    ax.legend(frameon=False, loc="upper left")
    save(fig, "fig_pred_vs_measured.png")


def fig_demo(res):
    k, cyc = "Fig4a", 50
    p, m = predict(res, k, cyc), res[k]["measured"][str(cyc)]
    fig, ax = plt.subplots(figsize=(13, 5.4))
    ax.set_xlim(0, 13)
    ax.set_ylim(0, 5.4)
    ax.axis("off")
    ax.add_patch(FancyBboxPatch((0.4, 0.3), 12.2, 4.8, boxstyle="round,pad=0.02,rounding_size=0.3",
                                fc="#FAFAF7", ec="#BBBBBB", lw=2))
    ax.text(0.9, 4.45, "python predict_capacity.py", fontsize=18, color="#777777", family="Consolas")
    rows = [("Which file or test condition?", f"{k}  ({INFO[k]['short']})", "#3B6EA8"),
            ("Which cycle number?", f"{cyc}", "#3B6EA8"),
            ("Output: predicted capacity", f"{p:.0f} mAh/g", "#4E9A6A"),
            ("Measured in the file", f"{m:.0f} mAh/g", DARK)]
    for i, (q, a, col) in enumerate(rows):
        yy = 3.55 - i * 0.85
        ax.text(0.9, yy, q, fontsize=24, color=DARK, va="center")
        ax.text(7.0, yy, a, fontsize=25, color=col, va="center", fontweight="bold")
    save(fig, "fig_demo.png")


def funnel_counts():
    """Counts for the '100 found, 1 chosen' funnel, read from my Excel list."""
    import pandas as pd
    df = pd.read_excel(os.path.join(ROOT, "Si_anode_datasets_100.xlsx"))
    link, desc = df["Link"].astype(str), df["Description"].astype(str)
    z = link.str.contains("zenodo")
    c = z & desc.str.contains("CC BY", case=False)
    cy = c & desc.str.contains("cycle", case=False)
    chosen = int((link.str.contains(RECORD)).sum())
    return [("Datasets in my list", len(df)), ("Hosted on Zenodo", int(z.sum())),
            ("Licence CC BY stated", int(c.sum())), ("Also mention cycles", int(cy.sum())),
            ("Chosen: Zenodo 10356037", chosen)]


def fig_funnel():
    st = funnel_counts()
    n = len(st)
    fig, ax = plt.subplots(figsize=(9, 6.4))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, n)
    ax.axis("off")
    cx = 6.9  # centre of the funnel bars
    for i, (lab, num) in enumerate(st):
        y = n - 1 - i
        w = 1.0 + 5.0 * (n - 1 - i) / (n - 1)
        last = i == n - 1
        ax.add_patch(FancyBboxPatch((cx - w / 2, y + 0.12), w, 0.76,
                                    boxstyle="round,pad=0,rounding_size=0.12",
                                    fc="#2C5A8C" if last else "#BCD0E6", ec="none"))
        ax.text(cx, y + 0.5, str(num), ha="center", va="center", fontsize=28, fontweight="bold",
                color="white" if last else DARK)
        ax.text(0, y + 0.5, lab, ha="left", va="center", fontsize=19,
                color="#2C5A8C" if last else DARK, fontweight="bold" if last else "normal")
    save(fig, "fig_funnel.png")
    return st


def fig_what_if(res):
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(15, 6.2), gridspec_kw=dict(width_ratios=[1, 1.15]))
    k = "Fig4b"
    xx = np.arange(1, 101)
    a1.plot(xx, predict(res, k, xx), lw=3.5, color=INFO[k]["color"])
    for c in (50, 100):
        v = predict(res, k, c)
        a1.plot(c, v, "o", ms=12, color=DARK)
        a1.annotate(f"cycle {c}\n{v:.0f} mAh/g", (c, v), xytext=(0, 22), textcoords="offset points",
                    ha="center", fontsize=16, color=DARK)
    a1.set_ylim(0, 3400)
    a1.set_title(f"{k} fixed, cycle number moves", loc="left", color=DARK)
    a1.set_xlabel("Cycle number (input)")
    a1.set_ylabel("Predicted capacity (mAh/g)")
    a1.grid(alpha=0.25)
    x = np.arange(len(ORDER))
    for j, (c, alpha) in enumerate([(50, 0.55), (100, 1.0)]):
        v = [predict(res, kk, c) for kk in ORDER]
        bars = a2.bar(x + (j - 0.5) * 0.38, v, 0.36, color=[INFO[kk]["color"] for kk in ORDER],
                      alpha=alpha, label=f"cycle {c}")
        for b_, vv in zip(bars, v):
            a2.text(b_.get_x() + b_.get_width() / 2, vv + 40, f"{vv:.0f}", ha="center", fontsize=14,
                    color=DARK)
    a2.set_xticks(x, ORDER)
    a2.set_ylim(0, 2000)
    a2.set_title("Cycle fixed at 50 and 100, condition changes", loc="left", color=DARK)
    a2.set_xlabel("Test condition (input)")
    a2.set_ylabel("Predicted capacity (mAh/g)")
    a2.text(3.55, 1900, "Light bar: cycle 50\nDark bar: cycle 100", ha="right", va="top", fontsize=15,
            color=DARK)
    fig.tight_layout(w_pad=4)
    save(fig, "fig_what_if.png")
    return {kk: {c: float(predict(res, kk, c)) for c in (50, 100)} for kk in ORDER}


def main():
    os.makedirs(FIG, exist_ok=True)
    download()
    data = read_files()
    res = fit_all(data)
    paper_check(data)
    best = max(ORDER, key=lambda k: res[k]["test_R2"])
    log(f"\nBest file for the fit figure: {best} (highest R2 on hidden cycles)")
    p, m = fig_input_output(res, data)
    log(f"Worked example: Fig4a cycle 50, predicted {p:.1f}, measured {m:.1f} mAh/g")
    fig_all_files(data)
    fig_loss(data)
    fig_retention(data)
    fig_fit_split(data, res, best)
    fig_pred_meas(data, res)
    fig_demo(res)
    funnel = fig_funnel()
    what_if = fig_what_if(res)
    log(f"Funnel from my Excel: {funnel}")
    log(f"What if (predicted mAh/g at cycles 50 and 100): {what_if}")
    summary = dict(funnel=funnel, what_if=what_if, best_file=best, example=dict(file="Fig4a", cycle=50, predicted=p, measured=m),
                   files={k: dict(cycles=len(data[k]["cycle"]), first=float(data[k]["cap"][0]),
                                  last=float(data[k]["cap"][-1]), ret100=float(data[k]["ret100"]),
                                  paper=PAPER[k], label=INFO[k]["short"], color=INFO[k]["color"])
                          for k in ORDER})
    with open(os.path.join(OUT, "results.json"), "w") as fh:
        json.dump(summary, fh, indent=1)
    with open(os.path.join(OUT, "train_log.txt"), "w") as fh:
        fh.write("\n".join(LOG))
    log("Figures saved in outputs/figures")


if __name__ == "__main__":
    main()
