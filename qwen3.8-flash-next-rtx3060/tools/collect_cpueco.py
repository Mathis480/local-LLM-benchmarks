#!/usr/bin/env python3
"""Copy the CPU Eco Mode runs (2026-12-10) into runs/, strip private data, print a summary table."""
import re, shutil, socket
from pathlib import Path
SRC = Path.home()/"bench-results"
DST = Path(__file__).resolve().parent.parent/"runs"
RUNS = [  # (source dir, new name, CPU setting)
 ("2026-12-10-standard-rtx-3060-0e6823b3", "12-iq2xs-e0.1.73-cold-262k-150w-cpu-default", "default (105 W TDP, 142 W PPT)"),
 ("2026-12-10-standard-rtx-3060-ad4106f1", "13-iq2xs-e0.1.73-cold-262k-150w-cpu-eco65", "Eco 65 W (88 W PPT, 75 A TDC, 150 A EDC)"),
]
PRIV = [(re.compile(r"/home/[^/\"\s]+"), "~"), (re.compile(r"192\.168\.\d+\.\d+"), "<lan-ip>"),
        (re.compile(re.escape(socket.gethostname())), "<host>")]
def clean(t):
    for r, s in PRIV: t = r.sub(s, t)
    return t
for src, name, _ in RUNS:
    d = DST/name
    if d.exists(): shutil.rmtree(d)
    shutil.copytree(SRC/src, d)
    (d/"label.txt").unlink(missing_ok=True)  # local German note, setting is in the README table
    for f in d.rglob("*"):
        if f.is_file():
            try: f.write_text(clean(f.read_text()))
            except UnicodeDecodeError: pass
bad = [str(f) for f in DST.rglob("*") if f.is_file() and re.search(r'/home/|192\.168\.|DESKTOP-|"api_key"\s*:\s*"|Bearer [A-Za-z0-9]', f.read_text(errors="ignore"))]
print("private leftovers:", bad or "none")
def tele(d):  # samples with GPU above 20 W = under load
    rows = [l.split(",") for l in (d/"telemetry.csv").read_text().splitlines()[1:]]
    load = [[float(x) for x in r] for r in rows if float(r[6]) > 20]
    avg = lambda i: sum(r[i] for r in load)/len(load)
    return (f"{avg(1):.0f}", f"{max(r[1] for r in load):.0f}", f"{avg(2):.0f}", f"{avg(3)/1000:.2f}",
            f"{avg(5):.0f}", f"{avg(6):.0f}")
cell = lambda s: s.split(" (")[0]
for _, name, cpu in RUNS:
    rep = (DST/name/"README.md").read_text()
    v = {m[1]: (m[2], m[3]) for m in re.finditer(r"^\| (short|prompt-4k|prompt-16k) \| ([^|]+) \| ([^|]+) \|", rep, re.M)}
    san = re.search(r"Sanity checks: \*\*(\d+ of \d+)", rep)
    ta, tm, busy, ghz, gt, gw = tele(DST/name)
    print(f"| {name[:2]} | {cpu} | {cell(v['short'][1])} | {cell(v['prompt-4k'][1])} | {cell(v['prompt-16k'][1])} | "
          f"{cell(v['prompt-4k'][0])} | {cell(v['prompt-16k'][0])} | {ta} / {tm} | {busy} | {ghz} | {gt} | {gw} | "
          f"{san[1].replace(' of ', '/') if san else '?'} |")
