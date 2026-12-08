# Qwen4-35B-A3B vs Qwen3.8-Flash-Next on an RTX 3060 12 GB

Models served by [Strata](https://github.com/niko1221/strata) on the same budget box as in
[`../qwen3.8-flash-next-rtx3060`](../qwen3.8-flash-next-rtx3060) (RTX 3060 12 GB, Ryzen 5 7600X, 64 GB DDR5,
Linux Mint 22.3). Three parts per model: Strata's speed benchmark, a long-context needle test and a
quality round of 44 own tasks, each run twice.

Strata ships Qwen4-35B-A3B in two tiers: **Compact** (11.5 GB file, meant for 12 GB cards) and
**Balanced** (22.6 GB, meant for 24 GB cards). Both were measured; Compact is the tier intended for this card,
Balanced shows what the larger tier costs when two thirds of its experts have to live in RAM.

| | Qwen3.8-Flash-Next IQ2_XS | Qwen4 Compact | Qwen4 Balanced |
|---|---|---|---|
| Engine | Strata 0.1.73 | Strata q4-lite 0.1.74 | Strata q4-lite 0.1.74 |
| Weights | IQ2_XS GGUF (68.0 GB) | experts ~2.1 bit (8.2 GiB) + trunk, PLE Q8_0 | experts ~4.9 bit (18.2 GiB) + trunk 2.3 GiB, PLE Q8_0 |
| Context | 262k, `--kv int8 --kv-resident 32768` | 131k / 262k, `--kv int8` | 131k / 262k, `--kv int8` |
| MTP / speculation | `--spec 4 --mtp` | MTP on at 131k, **off** at 262k | MTP on at 131k, **off** at 262k |
| Experts in VRAM | ~14 % (measured on engine 0.1.66) | **83.7 %** | 30.9 % |

The 131k profiles were used for speed and quality, the 262k profiles (MTP off) for the long-context test.
Dates: Qwen3.8 2026-12-05; Qwen4 Balanced 2026-12-05 and 2026-12-08 (its quality round was interrupted
after 71 of 88 tasks and resumed after a cold restart); Qwen4 Compact 2026-12-08.

## Results

| | Qwen3.8 IQ2_XS | Qwen4 Compact | Qwen4 Balanced |
|---|---|---|---|
| Decode short / 4k / 16k (tok/s) | **57.4 / 51.7 / 49.5** | 47.0 / 45.6 / 45.8 | 30.7 / 29.2 / 26.5 |
| Prefill 4k / 16k (tok/s) | **1026 / 980** | 402 / 391 | 271 / 273 |
| Strata sanity checks | **12/12** | 9/12 | 10/12 |
| Quality, 44 tasks × 2 | 77/88 | 53/88 | **78/88** |
| – math (15) | 28/30 | 18/30 | **29/30** |
| – logic (3) | **6/6** | 5/6 | 4/6 |
| – code (12) | **19/24** | 10/24 | **19/24** |
| – instructions (8) | **15/16** | 9/16 | 14/16 |
| – tool calls (6) | 9/12 | 11/12 | **12/12** |
| Quality round: wall time / output tokens | **1.35 h** / 275k | 2.34 h / 370k | 1.94 h / **174k** |
| Needle at 128k / 250k | 3/3 / 3/3 | 3/3 / 3/3 | 3/3 / 3/3 |
| Prefill at 128k / 250k (tok/s) | **~980 / ~925** | ~490 / ~440 | ~255 / ~225 |
| Time per 250k prompt | **~4.7 min** | ~9.8 min | ~19 min |
| Decode after 128k / 250k (tok/s) | ~52 / ~50 | ~56 / ~45 (MTP off) | ~33 / ~28 (MTP off) |
| Peak engine RSS | 42–45 GiB | **4.1 GiB** | 14.7 GiB |

Speed numbers are medians of 3 (Strata `standard-v1`, cold engine). Both Qwen4 speed runs are marked
*nonconforming* by Strata only because it could not hash the model file; their failed sanity checks
(I2, I3, R4) returned text that is not one strict JSON value.

## Findings

1. **Qwen4 Balanced and Qwen3.8 IQ2_XS are tied on quality** (78 vs 77 of 88, one task, well within the
   noise of two runs at temperature 1.0). Balanced was perfect on tool calls, Qwen3.8 on logic.
2. **Qwen4 Compact loses a lot of quality in this setup: 53 of 88.** The failures are mostly not wrong
   reasoning but broken tokens: 8 of 14 failed code answers are `SyntaxError`s from a wrong or missing
   bracket or quote (e.g. `list[tuple[int, int]) -> ...`), JSON answers have mismatched closing brackets,
   and several arithmetic results are slightly off (4565 instead of 4571). It also thinks longer than
   both other models (370k output tokens). Whether this comes from the ~2.1-bit experts or from MTP
   drafting in the q4-lite engine (on during the quality round) has not been tested yet.
3. **Qwen3.8 IQ2_XS is the fastest on this card:** ahead of Compact by ~5–20 % in decode and ~2.5× in
   prefill, ahead of Balanced by ~2× and ~4×. Qwen3.8 thinks longer than Balanced (58 % more output tokens)
   and still finishes the quality round in 70 % of the time.
4. **The tier matters more than the model:** Compact keeps 84 % of its experts on the card and is ~1.5–1.7×
   faster in decode and ~1.5–2× faster in prefill than Balanced, which streams 69 % of its experts from RAM.
   At long context the growing KV cache takes further VRAM from the experts (Balanced: prefill ~255 → ~225
   tok/s between 128k and 250k).
5. **Qwen4 needs far less RAM:** 4.1 GiB (Compact) or 14.7 GiB (Balanced) engine RSS against 42–45 GiB for
   Qwen3.8 at 262k, which leaves only 5–9 GiB available on a 64 GB machine.
6. **A 131k Qwen4 profile cannot take a 128k needle prompt:** the prompts are ~131.3–131.7k tokens and the
   engine answered HTTP 400 ([`runs/longctx-qwen4-balanced.log`](runs/longctx-qwen4-balanced.log)). The test was
   repeated with 262k profiles, in which MTP is switched off, so their decode numbers are not directly
   comparable with the speed benchmark.

## Method

- **Speed:** `strata bench run --suite standard-v1` against the running server
  ([`tools/run_model.sh`](tools/run_model.sh)); each model is started cold through systemd socket activation
  after the previous engine has released the card.
- **Long context:** [`tools/longctx.py`](tools/longctx.py), synthetic filler with a unique seed per request
  (0 cached tokens), one fact at 10 / 50 / 90 % depth, thinking off; decode is measured on a 256-token
  follow-up turn over the cached context.
- **Quality:** [`run_quality.py`](run_quality.py) with the tasks in [`tasks/`](tasks/) (prompts in German):
  15 math, 3 logic, 12 code (graded by running unit tests), 8 instruction-following, 6 tool-call tasks.
  Thinking on, Qwen's recommended sampling for thinking mode for all models
  (temperature 1.0, top_p 0.95, top_k 20), max 16,384 output tokens, every task run twice.
  Answers are graded automatically; one line per task is in `runs/quality-*.log`, the full replies
  including reasoning in `runs/quality-*/results.jsonl`.

## Not covered yet

- Qwen4 Compact with MTP off on the code and JSON tasks, to separate quantization damage from a possible
  drafting problem.
- Qwen4 long context with MTP on (would need a profile between 131k and 262k).
- More than two runs per task, which a difference of one or two tasks would need.
