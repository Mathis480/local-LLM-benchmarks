#!/usr/bin/env python3
"""Copy Strata bench runs into runs/, strip private paths, print a summary table."""
import json, re, shutil, sys
from pathlib import Path
SRC = Path.home()/".local/share/strata-backup-2026-11-23"
DST = Path(__file__).resolve().parent.parent/"runs"
RUNS = [  # (source dir, new name)
 ("bench-vorher",     "01-iq3s-e0.1.60-warm-131k"),
 ("bench-alt-kalt",   "02-iq3s-e0.1.60-cold-131k"),
 ("bench-nachher",    "03-iq3s-e0.1.66-cold-131k"),
 ("bench-pcie-old",   "04-iq3s-e0.1.66-cold-131k-pcie-frac-old"),
 ("bench-sm86-off",   "05-iq3s-e0.1.66-cold-131k-sm86-perf-off"),
 ("bench-iq2xs-262k", "06-iq2xs-e0.1.66-cold-262k-kvres32k"),
 ("bench-iq2xs-262k-warm", "07-iq2xs-e0.1.66-warm-262k-kvres32k"),
]
PRIV = [(re.compile(r"/home/[^/\"\s]+"), "~"), (re.compile(r"192\.168\.\d+\.\d+"), "<lan-ip>")]
def clean(t):
    for r, s in PRIV: t = r.sub(s, t)
    return t
for src, name in RUNS:
    d = DST/name
    if d.exists(): shutil.rmtree(d)
    shutil.copytree(SRC/src, d)
    shutil.copy(SRC/f"{src}.log", d/"bench.log")
    for f in d.rglob("*"):
        if f.is_file():
            try: f.write_text(clean(f.read_text()))
            except UnicodeDecodeError: pass
# long-context test (tools/longctx.py), not a bench dir
lc = DST/"08-iq2xs-e0.1.66-longctx-262k"
if lc.exists(): shutil.rmtree(lc)
shutil.copytree(SRC/"longctx-iq2xs-262k", lc)
# check
bad = [str(f) for f in DST.rglob("*") if f.is_file() and re.search(r'/home/|192\.168\.|WS-X600|DESKTOP-|"api_key"\s*:\s*"|Bearer [A-Za-z0-9]', f.read_text(errors="ignore"))]
print("private leftovers:", bad or "none")
row = re.compile(r"^\s+(short|prompt-4k|prompt-16k)\s+(\S+).*?\s{2}([\d.]+) \(")
for _, name in RUNS:
    log = (DST/name/"bench.log").read_text()
    vals = {}
    for line in log.splitlines():
        m = re.match(r"^\s+(short|prompt-4k|prompt-16k)\s+(n/a|[\d.]+)[^\n]*?\s([\d.]+) \([\d.\-]+\) n=\d\s+[\d.]+ \(", line)
        if m: vals[m[1]] = (m[2], m[3])
    san = re.search(r"Sanity checks: (\d+ of \d+)", log)
    print(f"| {name} | {vals['short'][1]} | {vals['prompt-4k'][1]} | {vals['prompt-16k'][1]} | {vals['prompt-4k'][0]} | {vals['prompt-16k'][0]} | {san[1] if san else '?'} |")
