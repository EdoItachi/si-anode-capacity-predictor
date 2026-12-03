"""Si/C vs plain silicon comparison. Run: python train_model_sic.py"""
import urllib.request, struct, zlib, os, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data_sic")
URL = "https://zenodo.org/api/records/17746470/files/raw%20data.zip/content"
ZIP_SIZE = 489560116
WANT = ["raw data/Cycle stability tests/PAN composite cell 1.xlsx",
        "raw data/Cycle stability tests/PFA composite cell 1.xlsx"]

def rng(a, b):
    for attempt in range(5):
        try:
            q = urllib.request.Request(URL, headers={"Range": f"bytes={a}-{b}"})
            with urllib.request.urlopen(q, timeout=60) as r:
                if r.status != 206:
                    sys.exit("Server did not allow range requests. Stopped.")
                return r.read()
        except OSError:
            if attempt == 4:
                raise

def zip_directory():
    t = rng(ZIP_SIZE - 200000, ZIP_SIZE - 1)
    i = t.rfind(b"PK\x05\x06")
    n, size, off = struct.unpack_from("<HLL", t, i+10)
    d = rng(off, ZIP_SIZE - 1)
    out, p = {}, 0
    while d[p:p+4] == b"PK\x01\x02":
        h = struct.unpack("<4s6H3L5H2L", d[p:p+46])
        nl, el, cl = h[10], h[11], h[12]
        name = d[p+46:p+46+nl].decode("utf8", "replace")
        out[name] = dict(method=h[4], csize=h[8], usize=h[9], off=h[16])
        p += 46 + nl + el + cl
    return out

def extract(name, e):
    if e["usize"] > 50e6 or e["csize"] > 50e6:
        sys.exit("entry over 50 MB, skipped: " + name)
    hd = rng(e["off"], e["off"] + 29)
    nl, el = struct.unpack("<HH", hd[26:30])
    raw = rng(e["off"] + 30 + nl + el, e["off"] + 30 + nl + el + e["csize"] - 1)
    data = raw if e["method"] == 0 else zlib.decompress(raw, -15)
    dst = os.path.join(DATA, os.path.basename(name))
    open(dst, "wb").write(data)
    return dst, len(data)

def get_files():
    dirn = zip_directory()
    res = []
    for w in WANT:
        dst = os.path.join(DATA, os.path.basename(w))
        if not os.path.exists(dst):
            extract(w, dirn[w])
        res.append(dst)
        print(os.path.basename(w), os.path.getsize(dst), "bytes")
    return res

# ---------------------------------------------------------------- analysis
import json, csv, warnings, zipfile
import numpy as np
from scipy.optimize import curve_fit
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
warnings.simplefilter("ignore")

OUT = os.path.join(ROOT, "outputs_sic")
FIG = os.path.join(OUT, "figures")
LOG = []

def log(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    LOG.append(s)

PLAIN_ZIP = os.path.join(DATA, "plain_si.zip")
PLAIN_URL = "https://zenodo.org/api/records/15834627/files/VZ1_025_021_VSCHT_D_v1.zip/content"
PLAIN_FILES = {  # file name in the zip: sample name written inside the file
    "VZ1_025_021_VSCHT_D_0016_v1.txt": "PPy/SiNC100",
    "VZ1_025_021_VSCHT_D_0017_v1.txt": "PPy/SiNC20",
    "VZ1_025_021_VSCHT_D_0018_v1.txt": "PPy/SiNC55",
    "VZ1_025_021_VSCHT_D_0019_v1.txt": "PPy/SiNC6",
}
SIC = {
    "PAN composite cell 1": "PAN composite cell 1.xlsx",
    "PFA composite cell 1": "PFA composite cell 1.xlsx",
}
COL = {  # one colour per material, same on every plot
    "PAN composite cell 1": "#1b6ca8", "PFA composite cell 1": "#17a589",
    "PPy/SiNC100": "#d35400", "PPy/SiNC55": "#e67e22",
    "PPy/SiNC20": "#c0392b", "PPy/SiNC6": "#8e44ad",
}

def read_sic_cycle(fname):
    """Cycle sheet: Cycle Index, Chg. Cap.(Ah). Cached as a small csv."""
    cache = os.path.join(DATA, fname.replace(".xlsx", "_cycle_sheet.csv"))
    if not os.path.exists(cache):
        import openpyxl
        ws = openpyxl.load_workbook(os.path.join(DATA, fname), read_only=True)["cycle"]
        ws.reset_dimensions()
        with open(cache, "w", newline="") as f:
            w = csv.writer(f)
            for r in ws.iter_rows(values_only=True):
                w.writerow(r)
    rows = list(csv.reader(open(cache)))
    return rows

def num(x):
    try:
        v = float(str(x).replace(",", "."))
        return v if np.isfinite(v) else None
    except ValueError:
        return None

def clean_sic(name, fname):
    rows = read_sic_cycle(fname)
    hdr = rows[0]
    ic, icap, idis, ieff = hdr.index("Cycle Index"), hdr.index("Chg. Cap.(Ah)"), hdr.index("DChg. Cap.(Ah)"), hdr.index("Chg.-DChg. Eff(%)")
    log(f"[{fname}] cycle sheet columns: {hdr}; rows: {len(rows)-1}")
    log("  first 5 rows:", [r[:4] for r in rows[1:6]])
    pts, dropped = [], []
    for r in rows[1:]:
        c, q, e = num(r[ic]), num(r[icap]), num(r[ieff])
        if c is None or q is None or q <= 0:
            dropped.append(r[ic]); continue
        pts.append((c, q * 1000.0, e))   # Ah to mAh for the whole cell
    # stop at the first cycle after cycle 1 whose efficiency leaves 95 to 110 percent
    keep = []
    for c, q, e in pts:
        if c > 1 and (e is None or e < 95 or e > 110):
            dropped.append(f"{int(c)}+")
            break
        keep.append((c, q))
    log(f"  removed (empty, zero or unreliable end of test): {dropped}")
    return np.array(keep)

def clean_plain(zname, sample):
    if not os.path.exists(PLAIN_ZIP):
        import subprocess
        subprocess.run(["curl", "-sL", "-C", "-", "--retry", "5", PLAIN_URL, "-o", PLAIN_ZIP], check=True)
    z = zipfile.ZipFile(PLAIN_ZIP)
    txt = z.read(zname).decode("utf8", "replace").splitlines()
    log(f"[{zname}] columns: {txt[0].split(chr(9))}; rows: {len(txt)-1}")
    log("  first 5 rows:", [l for l in txt[1:6]])
    pts = []
    for l in txt[1:]:
        p = l.split("\t")
        c, q = (num(p[0]), num(p[1])) if len(p) >= 2 else (None, None)
        if c is None or q is None:
            continue
        pts.append((c, q))
    return np.array(pts)

def stats(name, a):
    first, last = a[0, 1], a[-1, 1]
    log(f"  {name}: cycles {int(a[0,0])} to {int(a[-1,0])} ({len(a)} points), first {first:.4g}, last {last:.4g}, retained {100*last/first:.1f} percent")

def line(x, m, k): return m * x + k
def expo(x, a, b, c): return a * np.exp(-b * x) + c

def fit(a):
    x, y = a[:, 0], a[:, 1]
    n = len(x); nt = int(round(0.8 * n))
    xt, yt, xv, yv = x[:nt], y[:nt], x[nt:], y[nt:]
    pl, _ = curve_fit(line, xt, yt)
    el = float(np.mean(np.abs(line(xv, *pl) - yv)))
    best = None
    for b0 in (0.001, 0.01, 0.05, 0.2):
        try:
            p, _ = curve_fit(expo, xt, yt, p0=[yt[0] - yt[-1], b0, yt[-1]], maxfev=20000)
            err = float(np.sum((expo(xt, *p) - yt) ** 2))
            if best is None or err < best[0]:
                best = (err, p)
        except Exception:
            pass
    pe = best[1]
    ee = float(np.mean(np.abs(expo(xv, *pe) - yv)))
    win = "exponential" if ee < el else "straight line"
    pred = float(expo(x[-1], *pe) if win == "exponential" else line(x[-1], *pl))
    return dict(pl=pl, pe=pe, el=el, ee=ee, win=win, pred=pred, nt=nt)

def first_below(a, frac, base=0):
    lim = frac * a[base, 1]
    for c, q in a[base:]:
        if q <= lim:
            return int(c)
    return "not reached"

def main():
    os.makedirs(FIG, exist_ok=True)
    log("STEP 1: Si/C record 17746470, licence CC BY 4.0, one file raw data.zip (489,560,116 bytes, not downloaded whole).")
    cache = os.path.join(DATA, "zip_entries.json")
    try:
        dirn = zip_directory()
        json.dump(dirn, open(cache, "w"), indent=1)
    except OSError:
        dirn = json.load(open(cache)) if os.path.exists(cache) else None
        log("Network not reachable this run; using the saved zip entry list." if dirn else "Network not reachable and no saved list.")
    if dirn:
        log("Zip entries read with range requests (name, bytes):")
        for k, e in dirn.items():
            log("  ", k, e["usize"])
    if all(os.path.exists(os.path.join(DATA, os.path.basename(w))) or os.path.exists(os.path.join(DATA, os.path.basename(w).replace(".xlsx", "_cycle_sheet.csv"))) for w in WANT):
        log("Extracted already:", [os.path.basename(w) for w in WANT])
    else:
        get_files()
    data, meta = {}, {}
    for name, f in SIC.items():
        data[name] = clean_sic(name, f)
        meta[name] = dict(file=f, group="Si/C", unit="mAh per cell (whole cell, not per gram)")
    z = zipfile.ZipFile(PLAIN_ZIP) if os.path.exists(PLAIN_ZIP) else None
    for zn, sample in PLAIN_FILES.items():
        data[sample] = clean_plain(zn, sample)
        meta[sample] = dict(file=zn, group="Plain Si", unit="mAh/g (per gram of Si)")
    log("STEP 3: cleaned data")
    for n, a in data.items():
        np.savetxt(os.path.join(OUT, "clean_" + n.replace("/", "_") + ".csv"), a, delimiter=",",
                   header="cycle,capacity_" + ("mAh_per_cell" if meta[n]["group"] == "Si/C" else "mAh_per_g"), comments="")
        stats(n, a)
    log("STEP 4: fits (first 80 percent to find the curve, last 20 percent to check)")
    fits, js = {}, {}
    for n, a in data.items():
        r = fit(a); fits[n] = r
        pl, pe = r["pl"], r["pe"]
        log(f"  {n}: straight line miss {r['el']:.4g}, exponential miss {r['ee']:.4g}, better: {r['win']}, predicted last {r['pred']:.4g}, measured last {a[-1,1]:.4g}")
        js[n] = dict(file=meta[n]["file"], group=meta[n]["group"], capacity_unit=meta[n]["unit"],
                     capacity_column="Chg. Cap.(Ah) times 1000" if meta[n]["group"] == "Si/C" else "Specific Capacity-Chg(mAh/g)",
                     cycles=len(a), train_cycles=[int(a[0, 0]), int(a[r["nt"] - 1, 0])], test_cycles=[int(a[r["nt"], 0]), int(a[-1, 0])],
                     straight_line=dict(formula="capacity = m * cycle + k", m=float(pl[0]), k=float(pl[1]), test_error=r["el"]),
                     exponential=dict(formula="capacity = a * exp(-b * cycle) + c", a=float(pe[0]), b=float(pe[1]), c=float(pe[2]), test_error=r["ee"]),
                     better=r["win"],
                     why=f"The {r['win']} wins because its average miss on the checked cycles is smaller ({min(r['el'],r['ee']):.4g} against {max(r['el'],r['ee']):.4g}).",
                     test_error_pct=100 * min(r["el"], r["ee"]) / float(np.mean(a[r["nt"]:, 1])),
                     predicted_last_cycle=r["pred"], measured_last_cycle=float(a[-1, 1]),
                     measured=dict(cycle=[int(c) for c in a[:, 0]], capacity=[float(q) for q in a[:, 1]]))
    json.dump(dict(source="Si/C: Zenodo 17746470 (CC BY 4.0). Plain silicon: Zenodo 15834627 (CC BY 4.0).", files=js),
              open(os.path.join(OUT, "fitted_curves.json"), "w"), indent=1)
    res = {}
    for n, a in data.items():
        res[n] = dict(group=meta[n]["group"], cycles=len(a), first_capacity=float(a[0, 1]), last_capacity=float(a[-1, 1]),
                      retention_last_pct=float(100 * a[-1, 1] / a[0, 1]),
                      retention_last_from_cycle2_pct=float(100 * a[-1, 1] / a[1, 1]),
                      cycle_to_80pct=first_below(a, 0.8), cycle_to_50pct=first_below(a, 0.5),
                      cycle_to_80pct_from_cycle2=first_below(a, 0.8, 1), cycle_to_50pct_from_cycle2=first_below(a, 0.5, 1),
                      better_curve=fits[n]["win"], avg_miss_line=fits[n]["el"], avg_miss_exp=fits[n]["ee"])
    json.dump(res, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    make_figs(data, meta, fits, res)
    open(os.path.join(OUT, "log.txt"), "w", encoding="utf8").write("\n".join(LOG) + "\n")

# ---------------------------------------------------------------- figures
plt.rcParams.update({"font.size": 15, "axes.titlesize": 19, "axes.labelsize": 16, "legend.fontsize": 13,
                     "figure.facecolor": "white", "axes.facecolor": "#fcfcfc", "axes.grid": True, "grid.alpha": .25})

def howto(fig, text):
    fig.text(0.01, 0.01, "How to read this plot: " + text, fontsize=12, color="#333", ha="left", va="bottom", wrap=True)

def smooth_curve(r, x):
    return expo(x, *r["pe"]) if r["win"] == "exponential" else line(x, *r["pl"])

def make_figs(data, meta, fits, res):
    sic = [n for n in data if meta[n]["group"] == "Si/C"]
    pl = [n for n in data if meta[n]["group"] != "Si/C"]
    # 1
    fig, axs = plt.subplots(1, len(sic), figsize=(15, 7.5))
    for ax, n in zip(np.atleast_1d(axs), sic):
        a = data[n]; r = fits[n]
        ax.plot(a[:, 0], a[:, 1], "o", ms=4, color=COL[n], label="measured")
        x = np.linspace(a[0, 0], a[-1, 0], 300)
        ax.plot(x, smooth_curve(r, x), "-", lw=3, color="k", label=f"fitted curve ({r['win']})")
        ax.axvline(a[r["nt"], 0], ls="--", color="grey"); ax.set_title(n)
        ax.set_xlabel("Cycle number"); ax.set_ylabel("Capacity (mAh per cell)"); ax.legend()
    fig.suptitle("Si/C cells: capacity as the cycles go on", fontsize=21)
    fig.tight_layout(rect=(0, .08, 1, .95))
    howto(fig, "each dot is one measured cycle. The black line is the best fit. Left of the dashed line was used to find it, right of it was used to check it.")
    fig.savefig(os.path.join(FIG, "fig_sic_capacity.png"), dpi=150); plt.close(fig)
    # 2
    fig, axs = plt.subplots(1, 2, figsize=(17, 7.5), sharey=False)
    for ax, base in zip(axs, (0, 1)):
        for n in data:
            a = data[n][base:]
            ax.plot(a[:, 0], 100 * a[:, 1] / a[0, 1], "-" if meta[n]["group"] == "Si/C" else "--", lw=2.5, color=COL[n],
                    label=("Si/C: " if meta[n]["group"] == "Si/C" else "Plain Si: ") + n)
        ax.set_xlabel("Cycle number"); ax.set_ylabel(f"Capacity kept (percent of cycle {base+1})")
        ax.set_title(f"Cycle {base+1} set to 100 percent")
    axs[0].legend(loc="upper right", fontsize=11)
    fig.suptitle("How much capacity each material keeps", fontsize=21)
    fig.tight_layout(rect=(0, .1, 1, .95))
    howto(fig, "each curve is set to 100 percent at its start cycle, so different capacity units can be compared. Lower means more capacity lost. The Si/C files show a big drop from cycle 1 to 2, so the right side starts at cycle 2.")
    fig.savefig(os.path.join(FIG, "fig_compare_retention.png"), dpi=150); plt.close(fig)    # 3
    fig, axs = plt.subplots(1, 2, figsize=(16, 7.5))
    for n in sic: axs[0].plot(data[n][:, 0], data[n][:, 1], "o-", ms=3, color=COL[n], label=n)
    for n in pl: axs[1].plot(data[n][:, 0], data[n][:, 1], "-", lw=2, color=COL[n], label=n)
    axs[0].set_title("Si/C cells"); axs[0].set_ylabel("Capacity (mAh per cell)")
    axs[1].set_title("Plain silicon"); axs[1].set_ylabel("Capacity (mAh per gram of Si)")
    for ax in axs: ax.set_xlabel("Cycle number"); ax.legend()
    fig.suptitle("Capacity of both materials (different units)", fontsize=21)
    fig.tight_layout(rect=(0, .1, 1, .95))
    howto(fig, "the two sides use different capacity units. Si/C is the whole cell in mAh, because the file does not give a usable mass. Plain silicon is per gram of Si (record readme). Do not compare heights.")
    fig.savefig(os.path.join(FIG, "fig_compare_capacity.png"), dpi=150); plt.close(fig)
    # 4
    fig, axs = plt.subplots(1, 2, figsize=(16, 7.5))
    for ax, names, ul in ((axs[0], sic, "mAh per cell"), (axs[1], pl, "mAh per gram of Si")):
        for n in names:
            a = data[n][1:]; d = a[:-1, 1] - a[1:, 1]
            w = 10; sm = np.convolve(d, np.ones(w) / w, mode="valid")
            ax.plot(a[1:, 0], d, ".", ms=3, color=COL[n], alpha=.35)
            ax.plot(a[1:, 0][w // 2:w // 2 + len(sm)], sm, "-", lw=2.5, color=COL[n], label=n)
        ax.axhline(0, color="k", lw=1); ax.set_xlabel("Cycle number"); ax.set_ylabel(f"Capacity lost per cycle ({ul})"); ax.legend()
    axs[0].set_title("Si/C cells"); axs[1].set_title("Plain silicon")
    fig.suptitle("Capacity lost in each cycle", fontsize=21)
    fig.tight_layout(rect=(0, .09, 1, .95))
    howto(fig, "dots are the loss from one cycle to the next, lines are a 10 cycle average. The drop from cycle 1 to 2 is left out. Above zero means capacity fell. The two sides use different units.")
    fig.savefig(os.path.join(FIG, "fig_compare_loss_per_cycle.png"), dpi=150); plt.close(fig)
    # 5 table
    head = ["Sample", "Group", "a", "b", "c", "Kept at last cycle (%)", "Cycle at 80% of first", "Cycle at 50% of first", "Kept at last cycle from cycle 2 (%)", "Cycle at 80% of cycle 2", "Cycle at 50% of cycle 2"]
    rows = []
    for n in data:
        pe = fits[n]["pe"]
        rows.append([n, meta[n]["group"], f"{pe[0]:.4g}", f"{pe[1]:.4g}", f"{pe[2]:.4g}", f"{res[n]['retention_last_pct']:.1f}",
                     str(res[n]["cycle_to_80pct"]), str(res[n]["cycle_to_50pct"]), "%.1f" % res[n]["retention_last_from_cycle2_pct"], str(res[n]["cycle_to_80pct_from_cycle2"]), str(res[n]["cycle_to_50pct_from_cycle2"])])
    with open(os.path.join(OUT, "table_fit_summary.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(head); w.writerows(rows)
    fig, ax = plt.subplots(figsize=(22, 4.4)); ax.axis("off")
    t = ax.table(cellText=rows, colLabels=["Sample","Group","a","b","c","Kept at last\ncycle (%)","Cycle at 80%\nof cycle 1","Cycle at 50%\nof cycle 1","Kept, counted\nfrom cycle 2 (%)","Cycle at 80%\nof cycle 2","Cycle at 50%\nof cycle 2"], loc="center", cellLoc="center")
    t.auto_set_font_size(False); t.set_fontsize(11); t.scale(1, 2.8)
    for j in range(len(head)): t[0, j].set_facecolor("#dfe9f3")
    fig.suptitle("Fitted curve numbers and retention", fontsize=18, y=1.08)
    fig.text(0.01, 0.02, "How to read this table: a, b and c are from capacity = a * exp(-b * cycle) + c. Si/C a and c are in mAh per cell, plain silicon in mAh/g.", fontsize=11)
    fig.savefig(os.path.join(FIG, "table_fit_summary.png"), dpi=150, bbox_inches="tight"); plt.close(fig)

if __name__ == "__main__":
    main()







