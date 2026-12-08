# Local LLM benchmarks on a budget box

Measurements of large MoE models served locally by [Strata](https://github.com/niko1221/strata) on an
NVIDIA RTX 3060 12 GB with a Ryzen 5 7600X and 64 GB DDR5 RAM (Linux Mint 22.3).
Raw reports, results and logs are kept next to each write-up.

| Folder | What |
|---|---|
| [`qwen3.8-flash-next-rtx3060`](qwen3.8-flash-next-rtx3060) | Qwen3.8-Flash-Next IQ3_S vs IQ2_XS, engine updates, cold vs warm, 262k context (2026-11) |
| [`qwen4-vs-qwen3.8`](qwen4-vs-qwen3.8) | Qwen4-35B-A3B Compact and Balanced vs Qwen3.8-Flash-Next IQ2_XS: speed, long context, 44-task quality round (2026-12) |

Code and data are under the [MIT license](LICENSE).
