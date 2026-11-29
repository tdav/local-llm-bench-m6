# Model comparison results

MacBook Pro M6, 32 GB. Method: [TEST_PLAN.md](TEST_PLAN.md). Raw data: `results/`, model answers: `outputs/`. Русская версия: [RESULTS.ru.md](RESULTS.ru.md).

## Overall ranking

Each model's best-informed result: steps repeated in the re-run (more time) replace the first run. Quality score = 30% task A + 50% task B + 20% long context. Sorted by score, then by decode speed.

| # | Model | Decode, tok/s | Prefill ~10K, tok/s | Long context | Task A (44 tests) | Task B (52 tests) | Score | Data |
|---|---|---|---|---|---|---|---|---|
| 1 | ThinkingCap Qwen3.8 27B (Q4_K_M + MTP, LM Studio llama.cpp) | 18.8 | 207 | 3/3 (32K) | 44/44, 1.1 min | 48/52, 2.5 min | **96** | first run |
| 2 | Qwen3.8 27B Pi (Q4_K_M, LM Studio llama.cpp) | 8.4 | 214 | 3/3 (32K) | 41/44, 1.7 min | 48/52, 8.1 min | **94** | re-run: B |
| 3 | Inkling 2 Mini, tuned (4-bit, LM Studio MLX 1.15.2) | 28.6 | 514 | 3/3 (10K) | 42/44, 0.5 min | 19/52, 8.1 min | **67** | first run |
| 4 | Qwen3.8 27B (ANEMLL Forge, Neural Engine only, script) | 47.1 | 290 | 3/3 (32K) | 42/44, 0.3 min | 14/52, 2.4 min | **62** | re-run: B |
| 5 | Inkling 2 Mini, tuned (UD-Q4_K_XL, LM Studio llama.cpp) | 25.0 | 211 | 3/3 (32K) | 43/44, 0.7 min | 11/52, 9.6 min | **60** | first run |
| 6 | ThinkingCap Qwen3.8 27B (Splash GPU+ANE + DFlash2, script) | 48.5 | 609 | 3/3 (32K) | 42/44, 0.3 min | 3/52, 1.5 min | **52** | first run |
| 7 | Inkling 2 Mini (UD-Q4_K_XL, LM Studio llama.cpp) | 24.5 | 209 | 3/3 (32K) | 42/44, 6.3 min | 0 (no code in answer), 23.3 min | **49** | re-run: speed, long context, A, B |
| 8 | LFM-3 Coder Claude Distill 1.7B (Q8_0, LM Studio llama.cpp) | 65.4 | 3553 | 3/3 (32K) | 27/44, 0.5 min | 4/52, 0.8 min | **42** | first run |
| 9 | Qwen3.8 27B MLX 4-bit (LM Studio MLX) | 9.1 | 295 | 3/3 (32K) | 0 (no code in answer), 15.0 min | 0 (no code in answer), 30.4 min | **20** | re-run: speed, long context, A, B |
| 10 | Inkling 2 Mini (safetensors, LM Studio MLX) | — | — | — | engine crashed | | — | re-run: speed |
| 11 | Qwen3.6 35B-A3B (Splash/yuzu engine in LM Studio) | — | — | — | did not load | | — | first run |

## Speed

| Model | Context | Load | Prefill ~10K, tok/s | Prefill long, tok/s (tokens) | Decode, tok/s | GPU, W | ANE, W | Chip, W | Memory, GB |
|---|---|---|---|---|---|---|---|---|---|
| LFM-3 Coder Claude Distill 1.7B (Q8_0, LM Studio llama.cpp) | 64K | 1 s | 3553 | 2686 (32014) | 65.4 | 8.1 | 0.0 (peak) | 19.1 | 8.3 |
| Qwen3.8 27B Pi (Q4_K_M, LM Studio llama.cpp) | 64K | 4 s | 214 | 184 (32202) | 8.4 | 9.2 | 0.5 (peak) | 20.7 | 28.8 |
| ThinkingCap Qwen3.8 27B (Q4_K_M + MTP, LM Studio llama.cpp) | 64K | 6 s | 207 | 179 (32202) | 18.8 | 16.7 | 0.0 (peak) | 27.0 | 29.1 |
| Qwen3.8 27B MLX 4-bit (LM Studio MLX) | 64K | 66 s | 301 | 271 (32125) | 4.7 | 7.2 | 0.0 (peak) | 19.6 | 23.7 |
| Inkling 2 Mini (UD-Q4_K_XL, LM Studio llama.cpp) | 64K | 8 s | 204 | 149 (31975) | 23.4 | 10.5 | 0.7 (peak) | 23.5 | 30.7 |
| Inkling 2 Mini (safetensors, LM Studio MLX) | — | did not load | | | | | | | |
| Inkling 2 Mini, tuned (UD-Q4_K_XL, LM Studio llama.cpp) | 64K | 6 s | 211 | 152 (31977) | 25.0 | 10.7 | 0.5 (peak) | 22.5 | 30.7 |
| Inkling 2 Mini, tuned (4-bit, LM Studio MLX 1.15.2) | 32K | 7 s | 514 | 347 (10139) | 28.6 | 9.2 | 0.0 (peak) | 22.9 | 29.4 |
| Qwen3.6 35B-A3B (Splash/yuzu engine in LM Studio) | — | did not load | | | | | | | |
| ThinkingCap Qwen3.8 27B (Splash GPU+ANE + DFlash2, script) | 64K | 18 s | 609 | 529 (32202) | 48.5 | 17.3 | 9.0 (peak) | 27.2 | 26.2 |
| Qwen3.8 27B (ANEMLL Forge, Neural Engine only, script) | 63K | 8 s | 290 | 257 (32202) | 51.4 | — | 12.9 (peak) | 15.8 | 20.2 |

## Quality and task time

| Model | Long context (3 facts) | Task A: tests | Task A: time, tokens | Task B: tests | Task B: time, tokens | Quality score |
|---|---|---|---|---|---|---|
| LFM-3 Coder Claude Distill 1.7B (Q8_0, LM Studio llama.cpp) | 3/3 | 27/44 | 0.5 min, 2015 | 4/52 | 0.8 min, 3253 | 42 / 100 |
| Qwen3.8 27B Pi (Q4_K_M, LM Studio llama.cpp) | 3/3 | 41/44 | 1.7 min, 812 | 0 (code does not run) | 9.0 min, 4552 (hit limit) | 48 / 100 |
| ThinkingCap Qwen3.8 27B (Q4_K_M + MTP, LM Studio llama.cpp) | 3/3 | 44/44 | 1.1 min, 1116 | 48/52 | 2.5 min, 2699 | 96 / 100 |
| Qwen3.8 27B MLX 4-bit (LM Studio MLX) | 3/3 | 0 (no code in answer) | 5.0 min, 1410 (hit limit) | 0 (no code in answer) | 9.0 min, 2529 (hit limit) | 20 / 100 |
| Inkling 2 Mini (UD-Q4_K_XL, LM Studio llama.cpp) | 3/3 | 0 (no code in answer) | 4.4 min, 6144 (hit limit) | 0 (no code in answer) | 8.9 min, 12288 (hit limit) | 20 / 100 |
| Inkling 2 Mini, tuned (UD-Q4_K_XL, LM Studio llama.cpp) | 3/3 | 43/44 | 0.7 min, 1076 | 11/52 | 9.6 min, 13483 | 60 / 100 |
| Inkling 2 Mini, tuned (4-bit, LM Studio MLX 1.15.2) | 3/3 | 42/44 | 0.5 min, 878 | 19/52 | 8.1 min, 13577 | 67 / 100 |
| ThinkingCap Qwen3.8 27B (Splash GPU+ANE + DFlash2, script) | 3/3 | 42/44 | 0.3 min, 820 | 3/52 | 1.5 min, 4361 | 52 / 100 |
| Qwen3.8 27B (ANEMLL Forge, Neural Engine only, script) | 3/3 | 42/44 | 0.3 min, 737 | 0 (code hung in tests) | 1.1 min, 3106 | 49 / 100 |

Quality score = 30% task A + 50% task B + 20% long context.

## Re-run with more time

Qwen3.8 MLX solved the tasks with raised limits (up to 20 and 45 minutes, 8,192 and 16,384 tokens) on the MLX 1.15.2 engine instead of oMLX. Its real time, rounded up, became the limit for the others: task A 16.0 min, task B 31.0 min, answers up to 32,768 tokens. Inkling used `reasoning_effort: minimal`. Forge and Qwen3.8 Pi repeated task B only.

| Model | Context | Prefill, tok/s | Decode, tok/s | Long context | Task A: tests | Task A: time, tokens | Task B: tests | Task B: time, tokens |
|---|---|---|---|---|---|---|---|---|
| Qwen3.8 27B Pi (Q4_K_M, LM Studio llama.cpp) | 64K | — | 8.5 | — | — | — | 48/52 | 8.1 min, 4114 |
| Qwen3.8 27B MLX 4-bit (LM Studio MLX) | 64K | 295 | 9.1 | 3/3 | 0 (no code in answer) | 15.0 min, 8192 (hit limit) | 0 (no code in answer) | 30.4 min, 16384 (hit limit) |
| Inkling 2 Mini (UD-Q4_K_XL, LM Studio llama.cpp) | 64K | 209 | 24.5 | 3/3 | 42/44 | 6.3 min, 9502 | 0 (no code in answer) | 23.3 min, 32768 (hit limit) |
| Inkling 2 Mini (safetensors, LM Studio MLX) | 64K | 480 | 28.7 | engine crashed | 0 (engine crashed) | — | 0 (engine crashed) | — |
| Qwen3.8 27B (ANEMLL Forge, Neural Engine only, script) | 63K | — | 42.9 | — | — | — | 14/52 | 2.4 min, 6081 |


## Conclusions

### Summary table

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

Run on 29.11.2026, 00:46–01:57 (71 minutes). All models ran with a 64K context and without reasoning
(thinking off), one run of each task per model.

**Best quality: ThinkingCap Qwen3.8 27B in LM Studio (llama.cpp + MTP), 96/100.** The only model that
almost fully solved the long task (48/52) and passed every test of the short one (44/44). Decode 19 tok/s.

**Fastest 27B runtimes: Splash and Forge.** Decode 48–51 tok/s, 2.5× faster than LM Studio.
- **Splash:** prefill 530–610 tok/s, 3× faster than the rest.
- **Forge:** runs on the Neural Engine alone, the GPU stays free, the whole chip draws 16 W versus 27 W for Splash.
- **Quality:** both solved the short task at 42/44. Without reasoning both failed the long task because of
  gross bugs in their code:
  - Splash's `get` returns `None`;
  - Forge returns an internal status `'visiting'` instead of values.

  It is the same Qwen3.8 27B model as in LM Studio, so the failure is most likely the randomness of a single
  non-reasoning run. For hard tasks in Splash and Forge, turn reasoning on.

**Qwen3.8 27B Pi (LM Studio):** good quality (41/44) but only 8.4 tok/s decode. It did not finish the long task
within 9 minutes. Without the MTP draft it is 2.2× slower than ThinkingCap.

**Not suited to this Mac:**
- **Qwen3.8 27B MLX:** 4.7 tok/s decode, did not fit into any task limit.
- **Inkling 2 Mini GGUF:** 23 tok/s, but it cannot turn reasoning off: on every task it reasoned up to the
  token limit and produced no code. This is a known trait of the model, see its model card.
- **Inkling 2 Mini MLX:** does not load: the oMLX runtime crashes on start.
- **Qwen3.6 35B-A3B Splash:** does not load. The current Splash in LM Studio (1.7.3) accepts only GGUF or MLX,
  and this model is in the old Splash format. Officially it also needs 36 GB of memory or more.
- **LFM-3 Coder 1.7B:** very fast (65 tok/s, prefill 2,700–3,500) but too weak for these tasks (27/44 and 4/52).

**All 7 models that loaded scored 3/3 on the 32K long-context test.**

### Re-run (29.11.2026, 02:09–03:45)

- **Qwen3.8 27B MLX** on the MLX 1.15.2 engine is twice as fast as on oMLX: 9 tok/s instead of 4.7, loads in 7 s
  instead of 66 s. But this engine does not turn reasoning off: the model reasoned up to the token limit
  (8,192 and 16,384 tokens, 15 and 30 minutes) and never produced code. On a 32 GB Mac it is useless for coding:
  the same model as GGUF (ThinkingCap) is twice as fast and solves the tasks.
- **Inkling 2 Mini GGUF** with `reasoning_effort: minimal` solved task A at 42/44 in 6 minutes (9.5K tokens).
  It did not solve task B: it reasoned through all 32,768 tokens, 23 minutes. Not suited to long tasks.
- **Inkling 2 Mini MLX** now loads on the MLX 1.15.2 engine (it crashed on oMLX), but on a 32K-token prompt the
  GPU ran out of memory and the engine crashed. Short prompts work: prefill 480 tok/s, decode 29 tok/s.
  Keep its context at 16K or less.
- **Qwen3.8 27B Pi** with a 31-minute limit solved task B at **48/52** in 8 minutes, on par with ThinkingCap.
  In the first run it simply ran out of its 9 minutes. Its quality matches ThinkingCap, but it is 2.2× slower.
- **Forge** failed task B again: 14/52 in 2.4 minutes. The bug is in the model's code: `get` returns `None`
  for plain numbers. Without reasoning Forge is unreliable for complex code.
- **Qwen3.6 35B-A3B Splash** was not re-run: the current LM Studio does not accept its format.
  To test it, download a GGUF or MLX build; officially it needs 36 GB or more.

After the test the LM Studio MLX engine was switched back to oMLX 0.6.0. For Qwen3.8 MLX and Inkling MLX the
MLX 1.15.2 engine is faster: select it in LM Studio → Runtime.

### Inkling 2 Mini, tuned (29.11.2026, 12:45–13:10)

Inkling 2 Mini treats `reasoning_effort` only as a hint: with any value, `none` included, it keeps reasoning.
Its chat template has no generation prompt, the model opens its own turn. So the bench renders the prompt
itself and opens the turn for the model (`inkling_raw` in `models.json`, `ink_chat()` in `run_all.py`):

- **Answer right away** (`<|message_model|><|content_text|>`): no reasoning at all, like Qwen in this test.
  Used for speed, long context and task A.
- **Thinking budget** for task B: the model thinks up to 8,192 tokens, then the thinking block is closed and
  the answer is forced. Without reasoning, Inkling gives up on task B and writes stubs (`raise NotImplementedError`).

Parameter search (GGUF):

| Setting | Task A | Task B |
|---|---|---|
| Answer right away, temperature 1.0 (official) | 44/44, 43/44 | stubs, 0/52 |
| Answer right away, temperature 0.6, top_p 0.95, top_k 20 | 34/44, 42/44 | stubs, 0/52 |
| Thinking 4K, effort low / high | 42/44 / 40/44, 2–4× slower | — |
| Thinking 8K, effort low | — | 37/52 and 11/52 (two runs) |
| Thinking 16K, effort low | — | 25/52 |

Chosen: temperature 1.0, top_p 1.0, top_k 0; answer right away for short tasks, an 8K thinking budget for task B.

**Inkling MLX** works only on the MLX 1.15.2 engine (oMLX crashes) and only with prompts up to about 11K tokens:
at 15K and more the GPU runs out of memory. The model goes through the engine's vision path, where the context
cache cannot be quantized. It ran with a 32K context and a 10K long-context test.

**Inkling versus Qwen3.8 27B:**

| | ThinkingCap 27B, LM Studio | Qwen3.8 27B Pi, LM Studio | Inkling GGUF, tuned | Inkling MLX, tuned |
|---|---|---|---|---|
| Decode, tok/s | 18.8 | 8.4 | 25.0 | 28.6 |
| Prefill ~10K, tok/s | 207 | 214 | 211 | 514 |
| Long context | 32K, 3/3 | 32K, 3/3 | 32K, 3/3 | 10K only, 3/3 |
| Task A | 44/44, 1.1 min | 41/44, 1.7 min | 43/44, 0.7 min | 42/44, 0.5 min |
| Task B | 48/52, 2.5 min, 2.7K tokens | 48/52, 8.1 min | 11–37/52, about 10 min, 13.5K tokens | 14–19/52, 8 min, 13.6K tokens |
| Memory peak, GB | 29.1 | 28.8 | 30.7 | 29.4 |

- **Short tasks:** Inkling is as accurate as Qwen (42–44 of 44) and faster: 25–29 tok/s versus 19, and the
  MLX build reads prompts 2.5× faster. For quick edits, questions and short functions it is a good choice.
- **Long, complex code:** Qwen is clearly better. ThinkingCap solves 92% of task B without reasoning in
  2.5 minutes; Inkling needs reasoning, spends 5× more tokens and still passes only 20–70% of the tests,
  with a large spread between runs. Its typical failure is calling helper methods it never wrote.
- **In everyday clients** (Pi, OpenCode, LM Studio chat) the "answer right away" trick is not available: they use
  the chat API, where Inkling always reasons. There, set Reasoning Effort to Low in LM Studio and expect long answers.

### What to choose

| Use case | Model |
|---|---|
| Best code quality | ThinkingCap 27B in LM Studio (MTP) |
| Fast, long files | ThinkingCap on Splash, `start-splash.sh` |
| ThinkingCap-level quality, slower | Qwen3.8 27B Pi in LM Studio |
| Quiet and cool, GPU free | Qwen3.8 on Forge, `start-forge.sh` |
| Short tasks, fastest answers | Inkling 2 Mini GGUF (answer right away) |
| Instant small tasks | LFM-3 Coder 1.7B |
