#!/usr/bin/env python3
"""Long-context test for a Strata server (OpenAI-compatible API).

For each target length and depth: build a unique synthetic filler text (seeded,
so no prompt-cache reuse between requests), hide one fact ("needle") at the
given depth, ask for it at the end, and record the engine's own timings plus
the peak RAM of the engine process and the minimum MemAvailable.

usage: STRATA_API_KEY=... longctx.py --url http://127.0.0.1:8080 --model NAME \
         --out DIR [--targets 128000,250000] [--depths 10,50,90]
"""
import argparse, json, os, random, re, subprocess, threading, time, urllib.request

WORDS = ("archive signal river copper lantern harbor meadow circuit ledger orbit "
         "granite velvet compass thunder pepper falcon marble canyon whisper engine "
         "harvest beacon timber crystal saddle quartz glacier ribbon anchor violet "
         "summit pigment rocket cedar canvas magnet tundra cobalt walnut prism").split()
NAMES = ["Falke", "Birke", "Kranich", "Basalt", "Otter", "Lerche", "Ahorn", "Wiesel", "Kiesel"]


def filler(rng, n_chars):
    out, i = [], 0
    while sum(map(len, out)) < n_chars:
        i += 1
        s = " ".join(rng.choice(WORDS) for _ in range(rng.randint(8, 16)))
        out.append(f"Record {i}: {s.capitalize()}. Value {rng.randint(100, 99999)}.\n")
    return "".join(out)


def post(url, key, body, timeout):
    req = urllib.request.Request(url + "/v1/chat/completions", json.dumps(body).encode(),
                                 {"Content-Type": "application/json", "Authorization": "Bearer " + key})
    t = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.load(r)
    return d, time.time() - t


def engine_pid():
    p = subprocess.run(["pgrep", "-f", "[s]trata( --serve|-q4-lite)"], capture_output=True, text=True).stdout.split()
    return int(p[0]) if p else None


class Mem(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True); self.stop = False; self.peak_rss = 0; self.min_avail = 1 << 62
    def run(self):
        while not self.stop:
            pid = engine_pid()
            try:
                if pid:
                    m = re.search(r"VmRSS:\s+(\d+)", open(f"/proc/{pid}/status").read())
                    self.peak_rss = max(self.peak_rss, int(m.group(1)) * 1024)
                a = re.search(r"MemAvailable:\s+(\d+)", open("/proc/meminfo").read())
                self.min_avail = min(self.min_avail, int(a.group(1)) * 1024)
            except (OSError, AttributeError):
                pass
            time.sleep(1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True); ap.add_argument("--model", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--targets", default="128000,250000"); ap.add_argument("--depths", default="10,50,90")
    ap.add_argument("--timeout", type=int, default=1500)
    a = ap.parse_args(); key = os.environ["STRATA_API_KEY"]
    os.makedirs(a.out, exist_ok=False)
    base = {"model": a.model, "max_tokens": 32, "temperature": 0,
            "chat_template_kwargs": {"enable_thinking": False}}

    # calibrate characters per token on this tokenizer (one ~6k-token request)
    rng = random.Random(0); cal = filler(rng, 24000)
    d, _ = post(a.url, key, {**base, "max_tokens": 1, "messages": [{"role": "user", "content": cal}]}, a.timeout)
    cpt = len(cal) / d["usage"]["prompt_tokens"]
    print(f"calibration: {cpt:.3f} chars/token", flush=True)

    res = open(os.path.join(a.out, "results.jsonl"), "w"); n = 0
    for target in map(int, a.targets.split(",")):
        for depth in map(int, a.depths.split(",")):
            n += 1; rng = random.Random(1000 + n)
            name, code = rng.choice(NAMES), str(rng.randint(10000, 99999))
            needle = f"\nImportant note: the access code for warehouse {name} is {code}.\n"
            q = f"\n\nWhat is the access code for warehouse {name}? Answer with the number only."
            text = filler(rng, int((target - 60) * cpt))
            cut = text.rfind("\n", 0, int(len(text) * depth / 100)) + 1
            prompt = text[:cut] + needle + text[cut:] + q
            mem = Mem(); mem.start(); err = None
            try:
                d, wall = post(a.url, key, {**base, "messages": [{"role": "user", "content": prompt}]}, a.timeout)
            except Exception as e:  # keep going: an engine crash is a result too
                body = e.read().decode(errors="replace")[:300] if hasattr(e, "read") else ""
                d, wall, err = {}, None, repr(e) + (" " + body if body else "")
            t, u = d.get("timings", {}), d.get("usage", {})
            ans = (d.get("choices") or [{}])[0].get("message", {}).get("content", "")
            # decode speed at this context: follow-up turn on the (now cached) prompt
            dec = {}
            if not err:
                try:
                    d2, _ = post(a.url, key, {**base, "max_tokens": 256, "messages": [
                        {"role": "user", "content": prompt}, {"role": "assistant", "content": ans},
                        {"role": "user", "content": "Now write about 200 words describing a warehouse."}]}, a.timeout)
                    dec = d2.get("timings", {})
                except Exception as e:
                    err = "follow-up: " + repr(e)
            mem.stop = True; mem.join()
            row = {"target": target, "depth_pct": depth, "prompt_tokens": u.get("prompt_tokens"),
                   "cached_tokens": (u.get("prompt_tokens_details") or {}).get("cached_tokens"),
                   "prompt_tok_s": t.get("prompt_per_second"), "decode_tok_s": dec.get("predicted_per_second"), "decode_n": dec.get("predicted_n"),
                   "followup_cached": dec.get("cache_n"),
                   "prompt_s": (t.get("prompt_ms") or 0) / 1000 or None, "wall_s": wall,
                   "answer": ans.strip(), "expected": code, "found": code in ans,
                   "peak_engine_rss_gib": round(mem.peak_rss / 2**30, 2),
                   "min_mem_available_gib": round(mem.min_avail / 2**30, 2), "error": err}
            res.write(json.dumps(row) + "\n"); res.flush()
            print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main()
