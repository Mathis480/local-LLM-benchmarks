# Qwen4-35B-A3B vs Qwen3.8-Flash-Next on an RTX 3060 12 GB

Both models served by [Strata](https://github.com/niko1221/strata) on the same budget box as in
[`../qwen3.8-flash-next-rtx3060`](../qwen3.8-flash-next-rtx3060) (RTX 3060 12 GB, Ryzen 5 7600X, 64 GB DDR5,
Linux Mint 22.3). Three parts per model: Strata's speed benchmark, a long-context needle test and a
quality round of 44 own tasks, each run twice.

| | Qwen3.8-Flash-Next IQ2_XS | Qwen4-35B-A3B Balanced |
|---|---|---|
| Engine | Strata 0.1.73 | Strata q4-lite 0.1.74 |
| Weights | IQ2_XS GGUF (68.0 GB) | Balanced tier: trunk 2.3 GiB + experts 18.2 GiB, PLE Q8_0 |
| Context | 262k, `--kv int8 --kv-resident 32768` | 131k (speed, quality), 262k (long context), `--kv int8` |
| MTP / speculation | `--spec 4 --mtp` | MTP on (speed, quality), **off** (262k long context) |
| Experts in VRAM | ~14 % (measured on engine 0.1.66) | 30.9 % (7.1 of 18.6 GB) |

Dates: 2026-12-05; Qwen4's quality round was interrupted after 71 of 88 tasks and finished on 2026-12-08
after a cold restart (the runner resumes from `results.jsonl`), Qwen4's long-context run is from 2026-12-08.

## Results

| | Qwen3.8 IQ2_XS | Qwen4 Balanced |
|---|---|---|
| Decode short / 4k / 16k (tok/s) | **57.4 / 51.7 / 49.5** | 30.7 / 29.2 / 26.5 |
| Prefill 4k / 16k (tok/s) | **1026 / 980** | 271 / 273 |
| Strata sanity checks | **12/12** | 10/12 |
| Quality, 44 tasks × 2 | 77/88 | **78/88** |
| – math (15) | 28/30 | **29/30** |
| – logic (3) | **6/6** | 4/6 |
| – code (12) | 19/24 | 19/24 |
| – instructions (8) | **15/16** | 14/16 |
| – tool calls (6) | 9/12 | **12/12** |
| Quality round: wall time / output tokens | **1.35 h** / 275k | 1.94 h / **174k** |
| Needle at 128k / 250k | 3/3 / 3/3 | 3/3 / 3/3 |
| Prefill at 128k / 250k (tok/s) | **~980 / ~925** | ~255 / ~225 |
| Time per 250k prompt | **~4.7 min** | ~19 min |
| Decode after 128k / 250k (tok/s) | **~52 / ~50** | ~33 / ~28 |
| Peak engine RSS | 42–45 GiB | **14.7 GiB** |

Speed numbers are medians of 3 (Strata `standard-v1`, cold engine). Qwen4's speed run is marked
*nonconforming* by Strata only because it could not hash the model file; its two failed sanity checks
(I2, R4) returned text instead of one strict JSON value.

## Findings

1. **Quality is a tie.** 78 vs 77 of 88 is one task, well within the noise of two runs at temperature 1.0.
   Qwen4 was perfect on tool calls, Qwen3.8 on logic. Both failed c06 (a code task) in both runs.
2. **Qwen3.8 IQ2_XS is much faster on this card:** ~2× decode, ~4× prefill. Qwen4 has to stream 69 % of its
   experts from RAM, and at long context the growing KV cache takes further VRAM away from the experts
   (prefill drops from ~255 to ~225 tok/s between 128k and 250k).
3. **Qwen3.8 thinks longer but still finishes first.** It wrote 58 % more tokens in the quality round and
   was done in 70 % of the time.
4. **Qwen4 needs a third of the RAM** (14.7 vs 42–45 GiB). On a 64 GB machine that leaves room for other
   work; Qwen3.8 at 262k leaves only 5–9 GiB available.
5. **Qwen4's 131k profile cannot take a 128k needle prompt:** the prompts are ~131.3–131.7k tokens and the
   engine answered HTTP 400 ([`runs/longctx-qwen4-balanced`](runs/longctx-qwen4-balanced.log)). The test was
   repeated with a 262k profile, in which MTP is switched off, so its decode numbers are not directly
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
  Thinking on, Qwen's recommended sampling for thinking mode for both models
  (temperature 1.0, top_p 0.95, top_k 20), max 16,384 output tokens, every task run twice.
  Answers are graded automatically; one line per task is in `runs/quality-*.log`, the full replies
  including reasoning in `runs/quality-*/results.jsonl`.

## Not covered yet

- Qwen4's *Compact* tier.
- Qwen4 long context with MTP on (would need a profile between 131k and 262k).
- More than two runs per task, which a difference of one or two tasks would need.
