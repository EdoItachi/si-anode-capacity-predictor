"""make_video.py
Records a short demo video of dashboard/index.html being tested, with plain
captions that explain the raw material, the input and the output.
Writes outputs/video/dashboard_demo.mp4 (1280 x 720, plays in PowerPoint).
Run after make_dashboard.py:  python make_video.py
"""
import glob
import json
import os
import pathlib
import shutil
import subprocess

import imageio_ffmpeg
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.abspath(__file__))
VID = os.path.join(ROOT, "outputs", "video")
RAW = os.path.join(VID, "raw")
URL = pathlib.Path(ROOT, "dashboard", "index.html").as_uri()
R = json.load(open(os.path.join(ROOT, "outputs", "results.json")))
F = R["files"]

CSS = """
#cap{position:fixed;left:50%;top:18px;transform:translateX(-50%);z-index:99;max-width:1400px;width:calc(100% - 80px);
 background:rgba(31,41,51,.94);color:#fff;font:600 30px/1.35 system-ui,Segoe UI,sans-serif;padding:16px 26px;
 border-radius:16px;box-shadow:0 8px 30px rgba(0,0,0,.25);transition:opacity .3s}
#cap small{display:block;font-weight:400;font-size:23px;color:#F3C9AE;margin-top:4px}
#card{position:fixed;inset:0;z-index:100;background:#F7F6F2;color:#1F2933;display:flex;flex-direction:column;
 justify-content:center;padding:0 110px;font-family:system-ui,Segoe UI,sans-serif;transition:opacity .4s}
#card h1{font-size:60px;margin:0 0 18px;color:#C2571A}
#card p{font-size:34px;line-height:1.45;margin:10px 0;max-width:1350px}
#card .s{color:#5F6B76;font-size:27px}
"""


def run():
    shutil.rmtree(RAW, ignore_errors=True)
    os.makedirs(RAW, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(channel="msedge")
        ctx = b.new_context(viewport={"width": 1600, "height": 900}, color_scheme="light",
                            record_video_dir=RAW, record_video_size={"width": 1600, "height": 900})
        pg = ctx.new_page()
        pg.goto(URL)
        pg.add_style_tag(content=CSS)
        pg.evaluate("document.body.insertAdjacentHTML('beforeend','<div id=\"card\"></div><div id=\"cap\" style=\"opacity:0\"></div>')")
        wait = pg.wait_for_timeout

        def card(html, ms):
            pg.evaluate("h => {const c=document.getElementById('card'); c.innerHTML=h; c.style.display='flex'; c.style.opacity=1}", html)
            wait(ms)

        def hide_card():
            pg.evaluate("() => {const c=document.getElementById('card'); c.style.opacity=0; setTimeout(()=>c.style.display='none',400)}")
            wait(500)

        def cap(text, sub="", ms=0):
            pg.evaluate("([t,s]) => {const c=document.getElementById('cap'); c.innerHTML=t+(s?'<small>'+s+'</small>':''); c.style.opacity=1}", [text, sub])
            wait(ms)

        def slide(frm, to, step_ms=45):
            step = 1 if to > frm else -1
            for v in range(frm, to + step, step):
                pg.evaluate("v => {const s=document.getElementById('cycle'); s.value=v; s.dispatchEvent(new Event('input'))}", v)
                wait(step_ms)

        def ask(q):
            pg.fill("#qin", "")
            pg.type("#qin", q, delay=45)
            wait(400)
            pg.press("#qin", "Enter")
            wait(300)

        # 1 title
        card("<h1>Silicon anode capacity explorer</h1><p>A live test of the dashboard: what goes in, what comes out, and why.</p>"
             "<p class='s'>Shyamashraya Bisoyi, NIT Rourkela, Ceramic Engineering</p>", 3500)
        # 2 raw material
        card("<h1>The raw material</h1>"
             "<p>Silicon anodes in solid state lithium cells, measured by Huo et al., Nature Materials. "
             "Source data: Zenodo record 10356037, CC BY 4.0.</p>"
             "<p>Four cells: Si composite half cell, SE free Si half cell, SE free Si full cell, and SE free Si full cell with capped capacity. "
             "SE free means no solid electrolyte mixed into the silicon layer.</p>"
             "<p class='s'>Cell names come from the file names. These are not my liquid electrolyte coin cells.</p>", 9500)
        # 3 why input
        card("<h1>Why this input?</h1>"
             "<p><b>Cycle number.</b> Silicon swells and cracks, so capacity falls with every cycle. "
             "Every file records capacity at every cycle, 100 or 101 cycles each.</p>"
             "<p><b>Cell type.</b> It is the only other thing that differs between the four files.</p>"
             "<p class='s'>Nothing else (current, silicon percent, binder) is given for every cycle, so nothing else can go in yet.</p>", 9000)
        # 4 why output
        card("<h1>Why this output?</h1>"
             "<p><b>Discharge capacity in mAh/g.</b> It is the number every file reports at every cycle, "
             "and it is what tells us if the anode is any good.</p>"
             f"<p>Check: capacity kept after 100 cycles from the files is {F['Fig4a']['ret100']:.1f}, {F['Fig4b']['ret100']:.1f}, "
             f"{F['Fig5b']['ret100']:.1f} and {F['Fig5a']['ret100']:.1f} percent. The paper claims {F['Fig4a']['paper']}, "
             f"{F['Fig4b']['paper']}, {F['Fig5b']['paper']} and {F['Fig5a']['paper']}.</p>", 9000)
        hide_card()

        # 5 live test
        cap("INPUT: choose a cell and a cycle. OUTPUT: capacity in mAh/g.", "The equation in the middle shows the real numbers.", 3500)
        pg.select_option("#cell", "Fig4a")
        wait(1200)
        cap("Moving the cycle number: capacity falls along the fitted curve.", "Fig4a, Si composite half cell", 600)
        slide(50, 1, 25)
        slide(1, 50, 40)
        cap("Cycle 50: the curve predicts 721 mAh/g, the file measured 736 mAh/g.", "The tiles below show predicted, measured and the difference.", 2500)
        pg.mouse.wheel(0, 380)
        wait(3000)
        pg.mouse.wheel(0, -380)
        wait(800)
        cap("Past the last measured cycle the page warns: treat it as a rough guess.", "", 400)
        slide(50, 130, 30)
        wait(2600)
        cap("Change the other input: the cell type.", "Fig4b, SE free Si half cell, at cycle 100", 400)
        slide(130, 100, 25)
        pg.select_option("#cell", "Fig4b")
        wait(2500)
        cap("Blue part was used to find the curve. Grey part was hidden and used to check it.", "", 3500)
        pg.check("#all")
        cap("All four cells together, each with its own fitted curve.", "", 3200)
        pg.uncheck("#all")

        # 6 question box
        cap("The question box answers in plain sentences and says if a number is predicted or measured.", "", 1500)
        ask("What is the capacity of Fig4a at cycle 50?")
        wait(3000)
        cap("Cycle life, read straight from the measured data.", "", 300)
        ask("At which cycle does Fig4b fall to 50 percent?")
        wait(3200)
        cap("Compare all cells at one cycle.", "", 300)
        pg.click("text=Compare all cells at cycle 100")
        wait(3800)
        cap("It does not guess. A question it cannot answer gets an honest reply.", "", 300)
        ask("Which binder is best?")
        wait(3500)

        # 7 paper tab and limits
        cap("Check against the paper: our numbers against the paper's claims.", "All four within 0.5 points.", 300)
        pg.click("#t2")
        wait(4500)
        cap("The limits are always on the page.", "Solid state cells only. Inputs are cycle number and cell type.", 300)
        pg.mouse.wheel(0, 500)
        wait(4500)

        # 8 end
        card("<h1>Summary</h1><p><b>Input:</b> cycle number and cell type.</p><p><b>Output:</b> capacity in mAh/g from a fitted curve.</p>"
             "<p><b>Check:</b> hidden cycles missed by 0.7 to 76 mAh/g; retention matches the paper within 0.5 points.</p>"
             "<p class='s'>Next: add current density, silicon percent, binder, additive and temperature, and test on my own coin cells.</p>", 6000)
        raw = pg.video.path()
        ctx.close()
        b.close()
    out = os.path.join(VID, "dashboard_demo.mp4")
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", raw, "-c:v", "libx264", "-vf", "scale=1280:720:flags=lanczos", "-pix_fmt", "yuv420p",
                    "-r", "30", "-crf", "20", "-movflags", "+faststart", out], check=True)
    print("Saved", out)


if __name__ == "__main__":
    run()
