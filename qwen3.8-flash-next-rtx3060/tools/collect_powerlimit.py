#!/usr/bin/env python3
"""Copy the GPU power-limit runs (2026-12-10) into runs/, strip private data, print a summary table."""
import re, shutil, socket
from pathlib import Path
SRC = Path.home()/"bench-results"
DST = Path(__file__).resolve().parent.parent/"runs"
RUNS = [  # (source dir, new name, power limit)
 ("2026-12-10-standard-rtx-3060-bd11db9e", "09-iq2xs-e0.1.73-cold-262k-170w", "170 W"),
 ("2026-12-10-standard-rtx-3060-10079a00", "10-iq2xs-e0.1.73-cold-262k-130w", "130 W"),
 ("2026-12-10-standard-rtx-3060-a99214b4", "11-iq2xs-e0.1.73-cold-262k-150w", "150 W"),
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
    for f in d.rglob("*"):
        if f.is_file():
            try: f.write_text(clean(f.read_text()))
            except UnicodeDecodeError: pass
bad = [str(f) for f in DST.rglob("*") if f.is_file() and re.search(r'/home/|192\.168\.|DESKTOP-|"api_key"\s*:\s*"|Bearer [A-Za-z0-9]', f.read_text(errors="ignore"))]
print("private leftovers:", bad or "none")
def gpu(d):
    f = d/"gpu-telemetry.csv"
    if not f.exists(): return "–", "–", "–"
    rows = [[c.strip() for c in l.split(",")] for l in f.read_text().splitlines()[1:]]
    off = 1 if len(rows[0]) == 5 else 0  # 150 W log has a timestamp column
    load = [r for r in rows if float(r[off+1]) > 20]
    return (max(int(r[off]) for r in load), f"{sum(float(r[off+1]) for r in load)/len(load):.0f}",
            max(int(r[off+2]) for r in load))
cell = lambda s: s.split(" (")[0]
for _, name, pl in RUNS:
    rep = (DST/name/"README.md").read_text()
    v = {m[1]: (m[2], m[3]) for m in re.finditer(r"^\| (short|prompt-4k|prompt-16k) \| ([^|]+) \| ([^|]+) \|", rep, re.M)}
    san = re.search(r"Sanity checks: \*\*(\d+ of \d+)", rep)
    t, w, f = gpu(DST/name)
    print(f"| {name[:2]} | {pl} | {cell(v['short'][1])} | {cell(v['prompt-4k'][1])} | {cell(v['prompt-16k'][1])} | "
          f"{cell(v['prompt-4k'][0])} | {cell(v['prompt-16k'][0])} | {t} | {w} | {f} | {san[1] if san else '?'} |")
