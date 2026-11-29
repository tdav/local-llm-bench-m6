# Models: where they come from

**English** | [Русский](MODELS.ru.md) · Back to [README](README.md) · Results: [RESULTS.md](RESULTS.md)

Every model in the benchmark, the exact repository it was downloaded from, and a short card. Licenses and base
models are taken from the Hugging Face model cards (checked 29.11.2026). Sizes are the files on disk.
"Score" is the quality score from the [overall ranking](RESULTS.md) (30% task A + 50% task B + 20% long context).

## Summary

| Model | Download | Format | Size | License | Runtime in the bench | Score |
|---|---|---|---|---|---|---|
| ThinkingCap Qwen3.8 27B | [bottlecapai/ThinkingCap-Qwen3.8-27B-GGUF](https://huggingface.co/bottlecapai/ThinkingCap-Qwen3.8-27B-GGUF) | GGUF Q4_K_M | 18.4 GB | other (gated base) | LM Studio llama.cpp + MTP; Splash | 96 / 52 |
| Qwen3.8 27B Pi | [bytkim/Qwen3.8-27B-pi-GGUF](https://huggingface.co/bytkim/Qwen3.8-27B-pi-GGUF) | GGUF Q4_K_M | 17.5 GB | Apache-2.0 | LM Studio llama.cpp | 94 |
| Inkling 2 Mini (MLX) | [lmstudio-community/Inkling-2-Mini-MLX-4bit](https://huggingface.co/lmstudio-community/Inkling-2-Mini-MLX-4bit) | MLX, NVFP4 4-bit | 17.3 GB | Apache-2.0 | LM Studio MLX 1.15.2 | 67 (tuned) |
| Qwen3.8 27B (Forge) | [anemll/anemll-forge-qwen3.8-27B-192K](https://huggingface.co/anemll/anemll-forge-qwen3.8-27B-192K) | Core AI package for the ANE | 14 GB | Apache-2.0 | ANEMLL Forge 0.2.1 | 62 |
| Inkling 2 Mini (GGUF) | [unsloth/Inkling-2-Mini-GGUF](https://huggingface.co/unsloth/Inkling-2-Mini-GGUF) | GGUF UD-Q4_K_XL | 18.3 GB | Apache-2.0 | LM Studio llama.cpp | 60 (tuned) / 49 |
| LFM-3 Coder Claude Distill 1.7B | [mradermacher/LFM-3-Coder-Claude-Distill-GGUF](https://huggingface.co/mradermacher/LFM-3-Coder-Claude-Distill-GGUF) | GGUF Q8_0 | 1.8 GB | Apache-2.0 | LM Studio llama.cpp | 42 |
| Qwen3.8 27B (MLX) | [lmstudio-community/Qwen3.8-27B-MLX-4bit](https://huggingface.co/lmstudio-community/Qwen3.8-27B-MLX-4bit) | MLX 4-bit | 16.1 GB | Apache-2.0 | LM Studio MLX | 20 |
| Qwen3.6 35B-A3B Splash | [incoai/Qwen3.6-35B-A3B-Splash](https://huggingface.co/incoai/Qwen3.6-35B-A3B-Splash) | Splash package (yuzu) | 20.9 GB | Apache-2.0 | did not load | — |

Helper models (not scored on their own):

| Model | Download | Size | License | Used for |
|---|---|---|---|---|
| Qwen3.8 27B DFlash2 draft | [incoai/Qwen3.8-27B-DFlash2](https://huggingface.co/incoai/Qwen3.8-27B-DFlash2) | 3.6 GB | Apache-2.0 | Speculative decoding for ThinkingCap on Splash |
| Qwen3.6 35B-A3B DFlash2 draft | [incoai/Qwen3.6-35B-A3B-DFlash2](https://huggingface.co/incoai/Qwen3.6-35B-A3B-DFlash2) | — | Apache-2.0 | Draft inside the Qwen3.6 Splash package |
| nomic-embed-text v1.5 | [nomic-ai/nomic-embed-text-v1.5-GGUF](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5-GGUF) | 0.1 GB | Apache-2.0 | Embeddings in LM Studio; not benchmarked |

Runtimes: [LM Studio](https://lmstudio.ai) (llama.cpp 2.83.0, MLX 1.15.2, oMLX 0.6.0),
[Splash](https://github.com/incoai/splash), [ANEMLL Forge](https://github.com/Anemll/anemll-forge).

## Model cards

### ThinkingCap Qwen3.8 27B

- **Source:** [bottlecapai/ThinkingCap-Qwen3.8-27B-GGUF](https://huggingface.co/bottlecapai/ThinkingCap-Qwen3.8-27B-GGUF),
  file `ThinkingCap-Qwen3.8-27B-Q4_K_M.gguf`. The full-precision base
  [bottlecapai/ThinkingCap-Qwen3.8-27B](https://huggingface.co/bottlecapai/ThinkingCap-Qwen3.8-27B) is gated.
- **What it is:** a fine-tune of [Qwen/Qwen3.8-27B](https://huggingface.co/Qwen/Qwen3.8-27B) that, according to its card,
  cuts reasoning tokens by about 37% while keeping accuracy close to the base. Dense 27B, vision-capable.
- **Settings:** temperature 1.0, top_p 0.95, top_k 20 (thinking); 0.7 / 0.8 / 20 in the bench (no thinking);
  64K context, flash attention, K/V cache q8_0, MTP draft.
- **In the bench:** best overall, 96/100: 44/44 and 48/52, 18.8 tok/s. On Splash with a DFlash2 draft it decodes at
  48.5 tok/s but scored 52 without thinking.

### Qwen3.8 27B Pi

- **Source:** [bytkim/Qwen3.8-27B-pi-GGUF](https://huggingface.co/bytkim/Qwen3.8-27B-pi-GGUF), file `Qwen3.8-27B-pi-Q4_K_M.gguf`.
  BF16 and FP8 versions: [bytkim/Qwen3.8-27B-pi](https://huggingface.co/bytkim/Qwen3.8-27B-pi).
- **What it is:** Qwen3.8 27B fine-tuned for coding in the Pi agent harness: read the repository, edit, run tools,
  react to their output, with less generated text. Apache-2.0.
- **Settings:** as ThinkingCap, without MTP.
- **In the bench:** 94/100 (41/44, 48/52 on the re-run), but only 8.4 tok/s.

### Qwen3.8 27B (MLX)

- **Source:** [lmstudio-community/Qwen3.8-27B-MLX-4bit](https://huggingface.co/lmstudio-community/Qwen3.8-27B-MLX-4bit).
- **What it is:** the official [Qwen/Qwen3.8-27B](https://huggingface.co/Qwen/Qwen3.8-27B) converted to MLX 4-bit. Apache-2.0.
- **In the bench:** 20/100. 4.7 tok/s on oMLX, 9.1 tok/s on MLX 1.15.2, and that engine ignores
  `reasoning_effort: none`, so the model reasons up to the token limit and writes no code.

### Qwen3.8 27B (ANEMLL Forge, Neural Engine)

- **Source:** [anemll/anemll-forge-qwen3.8-27B-192K](https://huggingface.co/anemll/anemll-forge-qwen3.8-27B-192K), release 0.2.1.
- **What it is:** an independent conversion and quantization of Qwen3.8 27B for the Apple Neural Engine, with a paired
  DFlash2 drafter, up to 192K context. M6 only (FP8 attention). Apache-2.0. A research project.
- **Settings:** `start-forge.sh`, 64K context (65,472 tokens), thinking turned on per request.
- **In the bench:** 62/100, 47 tok/s on the Neural Engine alone, about 16 W for the whole chip, GPU free.
  Without thinking it failed the long task on basic bugs.

### Inkling 2 Mini

- **Sources:** GGUF [unsloth/Inkling-2-Mini-GGUF](https://huggingface.co/unsloth/Inkling-2-Mini-GGUF), file
  `Inkling-2-Mini-UD-Q4_K_XL.gguf`; MLX [lmstudio-community/Inkling-2-Mini-MLX-4bit](https://huggingface.co/lmstudio-community/Inkling-2-Mini-MLX-4bit),
  shown in LM Studio as [thinkingmachines/inkling-2-mini](https://lmstudio.ai/models/thinkingmachines/inkling-2-mini).
  Original: [thinkingmachines/Inkling-2-Mini](https://huggingface.co/thinkingmachines/Inkling-2-Mini).
- **What it is:** a multimodal mixture-of-experts model by Thinking Machines: 26.4B total, 3.4B active parameters,
  128 experts, 8 per token. Looped transformer: its middle 12 layers run three times per token. Text and image input,
  1M context, adjustable reasoning effort. Apache-2.0.
- **Settings:** temperature 1.0, top_p 1.0, top_k 0. `reasoning_effort` is only a hint and does not stop reasoning;
  the bench answers directly through a raw prompt and gives task B an 8K thinking budget (see [RESULTS.md](RESULTS.md)).
- **In the bench:** 60 (GGUF) and 67 (MLX) tuned. As accurate as Qwen on short tasks and 1.3–1.5× faster
  (25–29 tok/s); clearly weaker on the long task (11–37 of 52). The MLX build works only on MLX 1.15.2 and with
  prompts up to about 11K tokens.

### LFM-3 Coder Claude Distill 1.7B

- **Source:** [mradermacher/LFM-3-Coder-Claude-Distill-GGUF](https://huggingface.co/mradermacher/LFM-3-Coder-Claude-Distill-GGUF),
  file `LFM-3-Coder-Claude-Distill.Q8_0.gguf`. Original: [Schnuckade/LFM-3-Coder-Claude-Distill](https://huggingface.co/Schnuckade/LFM-3-Coder-Claude-Distill).
- **What it is:** a community fine-tune of LiquidAI LFM-3 1.7B, distilled on reasoning traces from larger models to
  improve coding and step-by-step reasoning. Apache-2.0. Trained on a 4K context.
- **Settings:** temperature 0.1, top_k 50, repeat penalty 1.1.
- **In the bench:** 42/100. The fastest by far (65 tok/s, prefill 2,700–3,500 tok/s) but too weak for these tasks.

### Qwen3.6 35B-A3B Splash

- **Source:** [incoai/Qwen3.6-35B-A3B-Splash](https://huggingface.co/incoai/Qwen3.6-35B-A3B-Splash).
- **What it is:** [Qwen/Qwen3.6-35B-A3B](https://huggingface.co/Qwen/Qwen3.6-35B-A3B), a mixture-of-experts model with
  35B total and 3B active parameters, packed for the Splash engine: 4-bit target, DFlash2 draft, vision encoder and
  tokenizer. It loads only in Splash. Apache-2.0. Officially needs 36 GB of memory or more.
- **In the bench:** did not load. The current LM Studio Splash runtime (1.7.3) accepts only GGUF or MLX targets, and
  this package is in the older Splash format.
