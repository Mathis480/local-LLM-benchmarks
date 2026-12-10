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

## GPU power limit (runs 09–11, 2026-12-10)

Why: the box is a small DeskMeet X600 case and the 3060 at 170 W heats everything else (CPU, RAM).
Limit set with `nvidia-smi -pl <W>`; IQ2_XS, 262k, `--kv-resident 32768`, engine 0.1.73, driver 580.196.07,
all cold. GPU telemetry sampled every 2 s during the run (`gpu-telemetry.csv`; only samples above 20 W
counted). Run 09 was recorded without telemetry; at its end the GPU read 84 °C.

| Run | Limit | Decode short | Decode 4k | Decode 16k | Prefill 4k | Prefill 16k | Max GPU °C | Avg GPU W | Max fan % | Sanity |
|---|---|---|---|---|---|---|---|---|---|---|
| 09 | 170 W (default) | 52.5 | 49.2 | 47.1 | 968 | 905 | – | – | – | 12/12 |
| 10 | 130 W | 45.7 | 46.8 | 41.7 | 819 | 792 | 83 | 105 | 88 | 12/12 |
| 11 | 150 W | 56.6 | 49.4 | 54.3 | 978 | 935 | 87 | 135 | 91 | 12/12 |

- **130 W costs real speed:** prefill −12 to −15 % with tight min–max ranges, decode −5 to −13 %.
- **150 W shows no loss** against 170 W; its decode numbers are even higher, which is within the run-to-run
  spread of a cold engine (16k decode ranges 45.5–52.4 at 170 W and 46.1–60.1 at 150 W), not a gain.
- **The GPU temperature hardly moves:** the card's fan curve targets a temperature, so a lower limit shows up as
  less fan and less heat in the case, not as a cooler GPU.

## CPU Eco Mode (runs 12–13, 2026-12-10)

Same case reason as above: the DeskMeet X600 is rated by ASRock for 65 W CPUs, the 7600X is a 105 W part.
GPU at 150 W, otherwise identical to run 11. Eco Mode was set by hand in the BIOS (PPT 88 W, TDC 75 A,
EDC 150 A, AMD's 65 W values); the actual package power was not measured. CPU and GPU telemetry every 2 s
([`tools/telemetry.sh`](tools/telemetry.sh), `telemetry.csv`, samples with GPU above 20 W);
both runs made with [`tools/coldbench.sh`](tools/coldbench.sh). CPU cooler: Thermalright AXP90-X47 Full (47 mm).

| Run | CPU | Decode short | Decode 4k | Decode 16k | Prefill 4k | Prefill 16k | CPU Tctl avg / max °C | CPU busy % | CPU GHz | GPU °C | GPU W | Sanity |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 12 | default (105 W TDP, 142 W PPT) | 46.9 | 46.9 | 48.1 | 916 | 992 | 84 / 91 | 32 | 4.80 | 79 | 126 | 12/12 |
| 13 | Eco 65 W (88 W PPT) | 51.1 | 43.6 | 46.4 | 868 | 834 | 83 / 88 | 30 | 4.68 | 80 | 134 | 12/12 |

- **The CPU does take part:** about 30 % busy (roughly two of six cores) at ~84 °C during inference.
- **Eco Mode changes little here:** decode is within the run-to-run spread; prefill is 5–16 % lower in run 13,
  which needs a repeat before reading it as a real cost. The CPU runs only ~1–3 °C cooler, because two busy
  cores stay below the 88 W limit anyway.
- **Run-to-run spread is large:** run 12 repeats run 11's settings and decoded short prompts at 46.9 instead of
  56.6 tok/s. Single runs only support big differences, not 5 % ones.
- With Eco Mode, a 30 s all-core load (not stored) held Tctl at 90 °C at ~4.9 GHz: under full load the small
  cooler, not the power limit, sets the clock.

## Engine flags

All runs: `--expert-cache auto --prefill auto --spec 4 --spec-min-p 0.5 --mtp <mtp/rt> --kv int8 --vision`,
plus `--max-context` as listed and, for runs 06–13, `--kv-resident 32768`. The bench report itself records
"engine options are not exposed" because the server was already running, so they are listed here.

## Method

- Engine started on demand via systemd socket activation; for each cold run the engine was stopped,
  woken by one `/v1/models` request, then benchmarked immediately.
- Variants were set through environment variables in the service's env file ([`tools/variant.sh`](tools/variant.sh)).
- [`tools/collect.py`](tools/collect.py) copies the runs and strips local paths/addresses;
  [`tools/collect_powerlimit.py`](tools/collect_powerlimit.py) does the same for runs 09–11,
  [`tools/collect_cpueco.py`](tools/collect_cpueco.py) for runs 12–13.
- Runs 09–11 have no `bench.log` (the console output was not saved); their numbers come from Strata's `README.md`.
- Each run folder holds Strata's `README.md`, `results.json`, `config.json`, `outputs.jsonl`, `provenance/`
  and the console log `bench.log`.

## Not covered yet

- IQ3_S at 262k with `--kv-resident` (fully like-for-like with run 06).
- IQ3_XXS (75.8 GB) and Q2_0 (66.4 GB, said to be much faster in prefill).
- Warm-state numbers for IQ3_S on engine 0.1.66.
- The concurrency stage as a stored run: its first attempt was invalid (benchmark prompts still cached
  from run 06) and the folder was replaced by the clean rerun 07; only its totals are quoted above.
