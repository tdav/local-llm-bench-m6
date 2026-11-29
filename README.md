# Local LLM benchmark on a MacBook Pro M6 (32 GB)

**English** | [Русский](README.ru.md)

A reproducible benchmark of local coding models on Apple Silicon: LM Studio (llama.cpp and MLX),
Splash (GPU + Neural Engine) and ANEMLL Forge (Neural Engine only). Every model gets the same 64K context,
the same prompts and the same hidden tests, and is scored on both quality and speed.

## Documents

| | English | Русский |
|---|---|---|
| Results and conclusions | [RESULTS.md](RESULTS.md) | [RESULTS.ru.md](RESULTS.ru.md) |
| Test plan, method and tuned parameters | [TEST_PLAN.md](TEST_PLAN.md) | [TEST_PLAN.ru.md](TEST_PLAN.ru.md) |

## Headline results

Non-thinking mode, 64K context. Quality score = 30% task A + 50% task B + 20% long context.

| Model | Runtime | Decode, tok/s | Prefill ~10K, tok/s | Task A (44 tests) | Task B (52 tests) | Score |
|---|---|---|---|---|---|---|
| ThinkingCap Qwen3.8 27B Q4_K_M + MTP | LM Studio, llama.cpp | 18.8 | 207 | 44/44 | 48/52 | **96** |
| Qwen3.8 27B Pi Q4_K_M | LM Studio, llama.cpp | 8.4 | 214 | 41/44 | 48/52 (re-run, 8 min) | 94* |
| ThinkingCap Qwen3.8 27B | Splash GPU + ANE, DFlash2 | 48.5 | 609 | 42/44 | 3/52 | 52 |
| Qwen3.8 27B | ANEMLL Forge, ANE only | 51.4 | 290 | 42/44 | 0, re-run 14/52 | 49 |
| LFM-3 Coder 1.7B Q8_0 | LM Studio, llama.cpp | 65.4 | 3553 | 27/44 | 4/52 | 42 |
| Qwen3.8 27B MLX 4-bit | LM Studio, MLX | 4.7 / 9.1 (MLX 1.15.2) | 301 | no code | no code | 20 |
| Inkling 2 Mini UD-Q4_K_XL | LM Studio, llama.cpp | 23.4 | 204 | 42/44 (re-run) | no code | 20 |
| Inkling 2 Mini UD-Q4_K_XL, tuned** | LM Studio, llama.cpp | 25.0 | 211 | 43/44 | 11/52 (11–37 across runs) | 60 |
| Inkling 2 Mini MLX 4-bit, tuned** | LM Studio, MLX 1.15.2 | 28.6 | 514 | 42/44 | 19/52 (14–19 across runs) | 67 |
| Inkling 2 Mini MLX | LM Studio, MLX | 28.7 | 480 | engine crashed (out of GPU memory at 32K) | | — |
| Qwen3.6 35B-A3B Splash | LM Studio, Splash | — | — | did not load (old format) | | — |

\* Score recomputed with the re-run task B result; in the first run it hit the 9-minute limit (48/100).

\*\* Answers right away on short tasks, task B with an 8K thinking budget; MLX only up to an ~11K prompt. See [RESULTS.md](RESULTS.md).

All loaded models found all 3 facts in the 32K long-context test.

## Repository layout

| Path | What |
|---|---|
| `run_all.py` | Orchestrator: loads each model, runs the steps, records power and memory, scores the answers |
| `tuned_inkling.sh` | Full bench of the tuned Inkling 2 Mini modes |
| `rerun.sh` | Re-run with raised time limits for selected models |
| `report.py` | Builds `RESULTS.md` (English, default) or `RESULTS.ru.md` (`--lang ru`, or `--all` for both) |
| `configure_presets.py` | Writes tuned LM Studio presets and binds them as per-model defaults |
| `models.json` | Models, runtimes, contexts, sampling and load settings |
| `tasks/` | Task specs, reference solutions and hidden tests |
| `results/` | Raw measurements per model (JSON) |
| `outputs/` | Full model answers (reasoning and content) and extracted code |
| `run_all.log` | Run log |

## Running

Requires macOS on Apple Silicon, LM Studio with the `lms` CLI, Python 3 and [`macmon`](https://github.com/vladkens/macmon).
Splash and Forge models are started by their own `start-*.sh` scripts (paths in `run_all.py`).

```bash
caffeinate -is python3 run_all.py          # all models, about 2 hours
python3 run_all.py qwen3.8-27b-pi          # one model
python3 report.py --all                    # rebuild the tables
```
