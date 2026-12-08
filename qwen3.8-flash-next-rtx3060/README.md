# Strata on a budget box: RTX 3060 12 GB + 62 GB RAM

Benchmarks of [Strata](https://github.com/niko1221/strata) serving **Qwen3.8-Flash-Next** (512-expert MoE,
GSQ-RCO GGUFs by [ISTA-DASLab](https://huggingface.co/ISTA-DASLab/Qwen3.8-Flash-Next-GSQ-RCO-GGUF)) on
low-cost consumer hardware. All runs use Strata's own `strata bench run --suite standard-v1`; the raw
reports, results and logs are in [`runs/`](runs/).

## Hardware / software

| | |
|---|---|
| GPU | NVIDIA GeForce RTX 3060, 12 GB, 170 W limit (Ampere, sm_86) |
| CPU | AMD Ryzen 5 7600X (6 cores) |
| RAM | 64 GB DDR5 (62 GiB usable: 0.5 GiB iGPU carve-out, firmware, kernel), 2 GB swap |
| Storage | Kingston FURY Renegade NVMe, 2 TB (SFYRD2000G, PCIe 4.0) |
| OS | Linux Mint 22.3, kernel 7.0.0-42, NVIDIA driver 580.178.04, CUDA 13.0 |
| Strata | 0.2.15 (engine 0.1.60) → 0.2.20 (engine 0.1.66) |

## Results (2026-11-23)

Median of 3 runs, tok/s. Decode is the engine's own timing; prompts are ~80 tokens (short), 4k and 16k.
"Cold" = engine freshly started right before the run; "warm" = engine had been serving real traffic
(run 01: hours; run 07: 12 unrelated generation requests, ~4.5k tokens, so no benchmark prompt is cached).

| Run | Quant | Engine | Context | State | Decode short | Decode 4k | Decode 16k | Prefill 4k | Prefill 16k | Sanity |
|---|---|---|---|---|---|---|---|---|---|---|
| 01 | IQ3_S (83.6 GB) | 0.1.60 | 131k | **warm** | 50.0 | 47.6 | 45.8 | 994 | 1020 | 12/12 |
| 02 | IQ3_S | 0.1.60 | 131k | cold | 35.8 | 34.7 | 34.9 | 788 | 942 | 12/12 |
| 03 | IQ3_S | 0.1.66 | 131k | cold | 40.0 | 37.5 | 36.6 | 867 | 1019 | 12/12 |
| 04 | IQ3_S | 0.1.66, `STRATA_PCIE_FRAC_DEFAULT=old` | 131k | cold | 37.1 | 36.1 | 37.3 | 861 | 1017 | 12/12 |
| 05 | IQ3_S | 0.1.66, `STRATA_SM86_PERF=0` | 131k | cold | 35.9 | 33.6 | 35.2 | 864 | 1015 | 12/12 |
| 06 | **IQ2_XS** (68.0 GB) | 0.1.66, `--kv-resident 32768` | **262k** | cold | **52.4** | **46.6** | **50.0** | **1011** | 929 | 12/12 |
| 07 | **IQ2_XS** | 0.1.66, `--kv-resident 32768` | **262k** | **warm** | **57.1** | **50.5** | **55.7** | **1033** | 978 | 12/12 |

Sanity = Strata's 12 built-in checks (4 instruction, 4 retrieval, 4 tool calls).

## Findings

1. **Compare cold against cold.** A warm engine (expert cache filled by real use) decodes ~25 % faster than a
   fresh one (run 01 vs 02). Our first "before vs after update" comparison looked like a 20 % regression for
   that reason alone.
2. **Engine 0.1.66 is a real gain on Ampere:** +5–12 % decode, +8–10 % prefill vs 0.1.60, cold vs cold
   (02 vs 03). Its new sm_86 defaults matter: switching them off loses ~10 % (05). The new PCIe rule is neutral (04).
3. **On 12 GB, IQ2_XS beats IQ3_S on speed by ~25–37 % decode** (03 vs 06), because the smaller experts
   let ~3× more of them live in VRAM (3,369 vs 1,119 cache slots, ~14 % vs 4.6 % of all 24,576 experts).
   Quality cost according to the quantizer's model card: task average 89.16 vs 93.26
   (AIME25 96.67 vs 100, GPQA-D 87.37 vs 92.93, LCB v6 83.43 vs 86.86) — not measured here.
4. **Large context needs `--kv-resident`.** At 262k without it, the KV cache sits in VRAM and the expert
   cache shrinks to 1,354 slots. With `--kv-resident 32768` only 32k cells per layer stay in VRAM, the rest
   (3.1 GB) goes to pinned RAM, and the expert cache gets 3,369 slots.
5. **RAM is the tight resource.** The IQ3_S engine reached 50.8 GB RSS after ~12 h and was OOM-killed
   (62 GB RAM, 2 GB swap). IQ2_XS at 262k starts at ~40 GB RSS and peaked at 49.4 GB with a full 258k prompt
   (6.8 GB of RAM still available).
6. **Full 262k context works with IQ2_XS on 12 GB VRAM** (another RTX 3060 report could not complete it, engine 0.1.41).
   See the long-context table below.
7. **No parallelism.** Strata reports a server capacity of 1: four requests released together got 48.5–53.5 tok/s
   in total, i.e. they are served one after another.

## Long context (run 08)

[`tools/longctx.py`](tools/longctx.py): synthetic filler text (unique seed per request, 0 cached tokens),
one fact hidden at 10 / 50 / 90 % depth, question at the end, thinking off. Decode is measured on a
256-token follow-up turn over the same (then cached) context. Engine warm, IQ2_XS, 262k, `--kv-resident 32768`.

| Prompt tokens | Depth | Found | Prefill tok/s | Time to answer | Decode tok/s | Peak engine RSS | Min RAM available |
|---|---|---|---|---|---|---|---|
| 131,657 | 10 % | yes | 1004 | 131 s | 50.8 | 42.5 GiB | 13.8 GiB |
| 131,477 | 50 % | yes | 933 | 141 s | 49.1 | 43.7 GiB | 12.6 GiB |
| 131,551 | 90 % | yes | 920 | 143 s | 48.3 | 45.9 GiB | 10.4 GiB |
| 257,995 | 10 % | yes | 855 | 302 s | 47.3 | 48.0 GiB | 8.1 GiB |
| 257,465 | 50 % | yes | 859 | 300 s | 48.4 | 49.4 GiB | 6.8 GiB |
| 258,038 | 90 % | yes | 863 | 299 s | 51.0 | 48.6 GiB | 7.6 GiB |

A needle test only shows that one fact can be retrieved; it says little about reasoning over long input.

## Engine flags

All runs: `--expert-cache auto --prefill auto --spec 4 --spec-min-p 0.5 --mtp <mtp/rt> --kv int8 --vision`,
plus `--max-context` as listed and, for runs 06–08, `--kv-resident 32768`. The bench report itself records
"engine options are not exposed" because the server was already running, so they are listed here.

## Method

- Engine started on demand via systemd socket activation; for each cold run the engine was stopped,
  woken by one `/v1/models` request, then benchmarked immediately.
- Variants were set through environment variables in the service's env file ([`tools/variant.sh`](tools/variant.sh)).
- [`tools/collect.py`](tools/collect.py) copies the runs and strips local paths/addresses.
- Each run folder holds Strata's `README.md`, `results.json`, `config.json`, `outputs.jsonl`, `provenance/`
  and the console log `bench.log`.

## Not covered yet

- IQ3_S at 262k with `--kv-resident` (fully like-for-like with run 06).
- IQ3_XXS (75.8 GB) and Q2_0 (66.4 GB, said to be much faster in prefill).
- Warm-state numbers for IQ3_S on engine 0.1.66.
- The concurrency stage as a stored run: its first attempt was invalid (benchmark prompts still cached
  from run 06) and the folder was replaced by the clean rerun 07; only its totals are quoted above.
