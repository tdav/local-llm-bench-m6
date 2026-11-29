# Local model test plan

MacBook Pro M6, 32 GB of memory, macOS 27.0. Goal: compare every installed model on quality and speed
using the same tasks, and pick the best settings for each one.

Русская версия: [TEST_PLAN.ru.md](TEST_PLAN.ru.md). Results: [RESULTS.md](RESULTS.md).

## Models under test

Models run one at a time: everything else is unloaded before each one.

| # | Model | Runtime | Context |
|---|---|---|---|
| 1 | LFM-3 Coder Claude Distill 1.7B, Q8_0 | LM Studio, llama.cpp | 64K |
| 2 | Qwen3.8 27B Pi, Q4_K_M | LM Studio, llama.cpp | 64K |
| 3 | ThinkingCap Qwen3.8 27B, Q4_K_M + MTP | LM Studio, llama.cpp | 64K |
| 4 | Qwen3.8 27B MLX 4-bit | LM Studio, MLX | 64K |
| 5 | Inkling 2 Mini, UD-Q4_K_XL | LM Studio, llama.cpp | 64K |
| 6 | Inkling 2 Mini, safetensors | LM Studio, MLX | 64K |
| 7 | Qwen3.6 35B-A3B Splash | LM Studio, Splash (yuzu) | 64K |
| 8 | ThinkingCap Qwen3.8 27B | Splash GPU + Neural Engine, DFlash2, `~/Documents/AI/splash` | 64K |
| 9 | Qwen3.8 27B | ANEMLL Forge, Neural Engine only, `~/Documents/AI/anemll-forge` | 64K |

Not tested:

- The `llama.cpp` Inkling build in `~/Documents/AI/llama-cpp`: its model files were deleted (the script would
  download about 19 GB again). It is the same GGUF as model #5, only on an older llama.cpp.
- The nomic-embed embedding model: it does not generate text.

All models use the same 64K context (65,536 tokens; Forge uses 65,472 because that is how its build is compiled).
The same context keeps the comparison fair. If an MLX or Splash (yuzu) model does not load with 64K, the bench
tries 32K, then 16K. The tables show the context each model actually ran with.

## What is measured

The whole run fits into **2 hours** (a 115-minute budget, about 8–12 minutes per model). If time runs out,
the remaining models are skipped and marked in the table.

For each model in turn:

1. **Load and warm-up**: load time and the time of the first short answer.
2. **Speed** (`speed`): a prompt of about 8K tokens and a short question about it.
   - **Prefill** (prompt reading speed) = prompt tokens / time to first token.
   - **Decode** = answer tokens / generation time.
3. **Long context** (`needle`): a prompt of about 32K tokens with 3 hidden facts: a code, a city and a name.
   The question requires linking all three. Score 0 to 3. Prefill on a long prompt is measured as well.
4. **Task A** (short): the `parse_duration` and `format_duration` functions from a precise spec,
   `tasks/task_a.md`. Checked by 44 hidden tests.
5. **Task B** (long, about 3× more code): a spreadsheet engine with formulas, ranges, errors, cycles and
   recalculation of a 5,000-cell chain, `tasks/task_b.md`. Checked by 52 hidden tests.

Both tasks are validated by reference solutions (`tasks/ref_a.py`, `tasks/ref_b.py`): they pass 100% of the tests.

During every step the bench records GPU, Neural Engine and whole-chip power once a second (`macmon`),
and used memory and swap every 5 seconds.

Per-step limits:

| Step | Time | Answer tokens |
|---|---|---|
| Speed | 3 min | 256 |
| Long context | 6 min | 512 |
| Task A | 5 min | 6,144 |
| Task B | 9 min | 12,288 |

If a model does not finish in time, whatever it has produced so far is scored.

**The test runs without reasoning (thinking off).** With reasoning, the 27B models spend 10–20K tokens per task
and the run would take 5–8 hours. Without reasoning all models are on equal terms, but their quality on the
hard task B may be lower than in normal work with reasoning.

- Reasoning is turned off with `reasoning_effort: "none"` (LM Studio and Splash), and with
  `enable_thinking: false` for Forge. The parameter was verified on Qwen3.8 Pi and on Splash.
- Sampling during the test: Qwen uses 0.7 / 0.8 / top_k 20 (the official non-thinking mode),
  Inkling and LFM use the values from the table below.
- The LM Studio presets stay in reasoning mode: models work better that way in Pi and OpenCode.

## Chosen parameters

Sources: model cards on Hugging Face, the Splash and ANEMLL Forge READMEs,
Unsloth and community discussions (searched 29.11.2026).

| Model | temperature | top_p | top_k | min_p | Other | Load |
|---|---|---|---|---|---|---|
| Qwen3.8 27B Pi | 1.0 | 0.95 | 20 | 0 | presence 0 | 64K, flash attention, K/V cache q8_0, 1 slot |
| ThinkingCap 27B | 1.0 | 0.95 | 20 | 0 | — | 64K, flash attention, K/V cache q8_0, MTP |
| Qwen3.8 27B MLX | 1.0 | 0.95 | 20 | 0 | — | 64K, 1 slot |
| Inkling 2 Mini (GGUF and MLX) | 1.0 | 1.0 | 0 (off) | 0 | — | 64K, flash attention, K/V cache q8_0 |
| Qwen3.6 35B-A3B Splash | 0.6 | 0.95 | 20 | 0 | presence 0 ("precise code" mode) | 64K, 1 slot |
| LFM-3 Coder 1.7B | 0.1 | — | 50 | 0 | repeat penalty 1.1 | 64K, flash attention |
| Splash ThinkingCap | 1.0 | 0.95 | 20 | 0 | DFlash2 | 64K, `SPLASH_CTX=65536 start-splash.sh` |
| Forge Qwen3.8 | 1.0 | 0.95 | 20 | 0 | thinking is enabled per request | 64K, `start-forge.sh` |

Why:

- **Qwen3.8 27B on 32 GB.** Only 16 of its 64 layers keep a context cache, about 64 KB per token.
  A q8_0 cache halves it without a noticeable quality loss and, according to user reports, also stops looping.
- **Inkling 2 Mini.** Only temperature 1.0 is official. Unsloth recommends top_p 1.0 and top_k 0.
  The model tends to long reasoning loops, so answers are capped at 32K tokens.
- **Qwen3.6 35B-A3B Splash.** Officially needs 36 GB or more. On 32 GB we check whether it fits with a 64K context.
- **LFM-3 Coder.** For code the LFM3 base recommends temperature 0.1, top_k 50 and repeat penalty 1.1.
  The distill was trained on a 4K context, so a strong long-context result is not expected.

Where the settings are saved:

- LM Studio presets: `~/.lmstudio/config-presets/*.preset.json`. Each preset is bound to its model as the
  default. The exception is Qwen3.6 Splash: it keeps the user's own "Qwen3.6 Splash · Coding" preset,
  and the new "Qwen3.6 Splash · 64K" (file `qwen3-6-splash-32gb.preset.json`) sits next to it.
- Previous versions of the files are kept alongside with a `.bak-<date>` suffix.
- Splash and Forge: parameters in the `start-splash.sh` / `start-forge.sh` scripts and in the Pi and OpenCode configs.
- All settings in one place: [`models.json`](models.json).

After the test the presets are updated to the context each model actually loaded with:

```bash
python3 ~/Documents/AI/bench/configure_presets.py ~/Documents/AI/bench/results/loaded_ctx.json
```

## Re-run

Qwen3.8 MLX, Inkling GGUF and MLX, plus task B for Forge and Qwen3.8 Pi, were run again (`rerun.sh`):

- The LM Studio MLX engine is switched to MLX 1.15.2 for the test (oMLX is slow and cannot start Inkling MLX),
  and back to oMLX 0.6.0 afterwards.
- Qwen3.8 MLX gets raised limits: 5 / 15 / 20 / 45 minutes, answers up to 8,192 and 16,384 tokens.
- Its real task time, rounded up to whole minutes, becomes the limit for the others
  (`results/rerun_limits.json`), answers up to 32,768 tokens.
- Inkling ignores `reasoning_effort: "none"`, so it gets `reasoning_effort: "minimal"`, the shortest reasoning.
- Qwen3.6 Splash is left out: the current LM Studio does not accept its format.
- Results: `results/*.rerun.json`, answers: `outputs/<model>.rerun/`.

```bash
cd ~/Documents/AI/bench && caffeinate -is ./rerun.sh
```

## Inkling 2 Mini, tuned

Inkling ignores `reasoning_effort` as a switch, so two bench-only variants render its prompt themselves
(`inkling-2-mini-gguf-tuned`, `inkling-2-mini-mlx-tuned` in `models.json`, script `tuned_inkling.sh`):

- Speed, long context and task A: the model's turn is opened as an answer, so it answers without reasoning.
- Task B: up to 8,192 tokens of reasoning (effort low), then the answer is forced.
- Sampling: temperature 1.0, top_p 1.0, top_k 0 (chosen over 0.6 / 0.95 / 20 on task A).
- Limits: task A 10 min / 8,192 tokens, task B 30 min / 24,576 tokens.
- MLX: engine MLX 1.15.2, context 32K, long-context test at 10K tokens (longer prompts run out of GPU memory).

```bash
cd ~/Documents/AI/bench && ./tuned_inkling.sh
```

## How to run again

```bash
cd ~/Documents/AI/bench
caffeinate -is python3 run_all.py                    # all models, up to 2 hours
python3 run_all.py qwen3.8-27b-pi                    # one model
python3 run_all.py --quick lfm-3-coder-1.7b          # quick bench check
python3 report.py --all                              # tables, README ranking and docs/quality_vs_speed*.png
```

Progress: `tail -f ~/Documents/AI/bench/run_all.log`.

Close Pi and OpenCode before starting: the bench unloads all models and stops Splash and Forge.
