# Local LLM benchmark: MacBook Pro M6, 32 GB

Русская версия: [README.ru.md](README.ru.md)

Nine local models (LM Studio, Splash, ANEMLL Forge) compared on speed and coding quality,
all at 64K context, thinking off.

## Summary

Best result of each model across both runs. Score = 30% task A + 50% task B + 20% long context.

| Model | Prefill, tok/s | Decode, tok/s | Long context | Task A | Task B | Score |
|---|---|---|---|---|---|---|
| ThinkingCap 27B, LM Studio + MTP | 179–207 | 19 | 3/3 | 44/44 | 48/52 | **96** |
| Qwen3.8 27B Pi, LM Studio | 184–214 | 8.4 | 3/3 | 41/44 | 48/52 (re-run, 8 min) | 94 |
| Qwen3.8 27B, Forge (Neural Engine) | 257–290 | 51 | 3/3 | 42/44 | 14/52 (re-run) | 62 |
| ThinkingCap 27B, Splash | 529–609 | 48 | 3/3 | 42/44 | 3/52 | 52 |
| Inkling 2 Mini, GGUF | 149–209 | 24 | 3/3 | 42/44 (re-run) | 0 (reasoned to the limit) | 49 |
| LFM-3 Coder 1.7B | 2686–3553 | 65 | 3/3 | 27/44 | 4/52 | 42 |
| Qwen3.8 27B MLX | 271–301 | 9 | 3/3 | 0 (reasoned to the limit) | 0 (reasoned to the limit) | 20 |
| Inkling 2 Mini, MLX | 480 | 29 | engine crashed | — | — | 0 |
| Qwen3.6 35B-A3B Splash | — | — | did not load | — | — | — |

## Documents

- [RESULTS.md](RESULTS.md) — full tables and conclusions ([RESULTS.ru.md](RESULTS.ru.md) in Russian)
- [TEST_PLAN.ru.md](TEST_PLAN.ru.md) — test plan and tuned parameters (Russian)
- `models.json` — per-model settings; `results/` — raw data; `outputs/` — model answers

## Run

```bash
python3 run_all.py          # all models, up to 2 hours
python3 report.py --all     # rebuild RESULTS.md and RESULTS.ru.md
```
