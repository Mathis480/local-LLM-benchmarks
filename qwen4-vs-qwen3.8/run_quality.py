#!/usr/bin/env python3
"""Quality round: send every task to an OpenAI-compatible server one at a time, grade it, write JSONL + summary.

usage: STRATA_API_KEY=... run_quality.py --url http://127.0.0.1:8080 --label qwen4-balanced --out runs/q-... [--repeat 2]
"""
import argparse
import json
import os
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tasks import code_tasks, instruct_tasks, logic_tasks, math_tasks, tool_tasks  # noqa: E402

ALL = math_tasks.TASKS + logic_tasks.TASKS + code_tasks.TASKS + instruct_tasks.TASKS + tool_tasks.TASKS

# Qwen's recommended sampling for thinking mode, identical for every model in the comparison.
SAMPLING = {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "presence_penalty": 0.0}


def ask(url, key, task, max_tokens, timeout):
    body = {"model": "default", "messages": task.get("messages") or [{"role": "user", "content": task["prompt"]}],
            "max_tokens": max_tokens, "stream": False, **SAMPLING}
    if task.get("tools"):
        body["tools"] = task["tools"]
    req = urllib.request.Request(url.rstrip("/") + "/v1/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.load(r)
    return data, time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8080")
    ap.add_argument("--label", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--max-tokens", type=int, default=16384)
    ap.add_argument("--timeout", type=int, default=1200)
    ap.add_argument("--only", help="comma-separated task ids")
    a = ap.parse_args()
    key = os.environ["STRATA_API_KEY"]
    tasks = [t for t in ALL if not a.only or t["id"] in a.only.split(",")]
    os.makedirs(a.out, exist_ok=True)
    path = os.path.join(a.out, "results.jsonl")
    done = set()
    if os.path.exists(path):                       # resume after an interruption
        for ln in open(path):
            r = json.loads(ln)
            done.add((r["id"], r["rep"]))
    with open(path, "a") as f:
        for rep in range(a.repeat):
            for t in tasks:
                if (t["id"], rep) in done:
                    continue
                rec = {"label": a.label, "id": t["id"], "cat": t["cat"], "rep": rep}
                try:
                    data, secs = ask(a.url, key, t, a.max_tokens, a.timeout)
                    ch = data["choices"][0]
                    msg = ch["message"]
                    ok, note = t["check"]({"content": msg.get("content") or "", "tool_calls": msg.get("tool_calls")})
                    rec.update(ok=bool(ok), note=note, finish=ch.get("finish_reason"), seconds=round(secs, 1),
                               model=data.get("model"), usage=data.get("usage"), content=msg.get("content"),
                               tool_calls=msg.get("tool_calls"),
                               reasoning=msg.get("reasoning_content") or msg.get("reasoning"))
                except Exception as e:  # noqa: BLE001 - a failed request counts as a failed task
                    rec.update(ok=False, note=f"Fehler: {type(e).__name__}: {e}"[:300], seconds=None)
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                f.flush()
                u = rec.get("usage") or {}
                print(f"[{a.label} r{rep}] {t['id']:4} {'OK ' if rec['ok'] else 'NEIN'} "
                      f"{rec.get('seconds')}s {u.get('completion_tokens')} tok  {str(rec.get('note'))[:90]}", flush=True)


if __name__ == "__main__":
    main()
