# Модели: откуда скачаны

[English](MODELS.md) | **Русский** · Назад к [README](README.ru.md) · Результаты: [RESULTS.ru.md](RESULTS.ru.md)

Все модели из бенчмарка: точный репозиторий, откуда скачана каждая, и краткая карточка. Лицензии и базовые модели
взяты из карточек на Hugging Face (проверено 29.11.2026). Размер — файлы на диске.
«Итог» — итог качества из [общего рейтинга](RESULTS.ru.md): 30% задача A + 50% задача B + 20% длинный контекст.

## Сводка

| Модель | Откуда скачана | Формат | Размер | Лицензия | Рантайм в тесте | Итог |
|---|---|---|---|---|---|---|
| ThinkingCap Qwen3.8 27B | [bottlecapai/ThinkingCap-Qwen3.8-27B-GGUF](https://huggingface.co/bottlecapai/ThinkingCap-Qwen3.8-27B-GGUF) | GGUF Q4_K_M | 18,4 ГБ | other (база с ограниченным доступом) | LM Studio llama.cpp + MTP; Splash | 96 / 52 |
| Qwen3.8 27B Pi | [bytkim/Qwen3.8-27B-pi-GGUF](https://huggingface.co/bytkim/Qwen3.8-27B-pi-GGUF) | GGUF Q4_K_M | 17,5 ГБ | Apache-2.0 | LM Studio llama.cpp | 94 |
| Inkling 2 Mini (MLX) | [lmstudio-community/Inkling-2-Mini-MLX-4bit](https://huggingface.co/lmstudio-community/Inkling-2-Mini-MLX-4bit) | MLX, NVFP4 4-bit | 17,3 ГБ | Apache-2.0 | LM Studio MLX 1.15.2 | 67 (подобранная) |
| Qwen3.8 27B (Forge) | [anemll/anemll-forge-qwen3.8-27B-192K](https://huggingface.co/anemll/anemll-forge-qwen3.8-27B-192K) | пакет Core AI для нейроускорителя | 14 ГБ | Apache-2.0 | ANEMLL Forge 0.2.1 | 62 |
| Inkling 2 Mini (GGUF) | [unsloth/Inkling-2-Mini-GGUF](https://huggingface.co/unsloth/Inkling-2-Mini-GGUF) | GGUF UD-Q4_K_XL | 18,3 ГБ | Apache-2.0 | LM Studio llama.cpp | 60 (подобранная) / 49 |
| LFM-3 Coder Claude Distill 1.7B | [mradermacher/LFM-3-Coder-Claude-Distill-GGUF](https://huggingface.co/mradermacher/LFM-3-Coder-Claude-Distill-GGUF) | GGUF Q8_0 | 1,8 ГБ | Apache-2.0 | LM Studio llama.cpp | 42 |
| Qwen3.8 27B (MLX) | [lmstudio-community/Qwen3.8-27B-MLX-4bit](https://huggingface.co/lmstudio-community/Qwen3.8-27B-MLX-4bit) | MLX 4-bit | 16,1 ГБ | Apache-2.0 | LM Studio MLX | 20 |
| Qwen3.6 35B-A3B Splash | [incoai/Qwen3.6-35B-A3B-Splash](https://huggingface.co/incoai/Qwen3.6-35B-A3B-Splash) | пакет Splash (yuzu) | 20,9 ГБ | Apache-2.0 | не загрузилась | — |

Вспомогательные модели (отдельно не оцениваются):

| Модель | Откуда скачана | Размер | Лицензия | Для чего |
|---|---|---|---|---|
| Черновая модель DFlash2 для Qwen3.8 27B | [incoai/Qwen3.8-27B-DFlash2](https://huggingface.co/incoai/Qwen3.8-27B-DFlash2) | 3,6 ГБ | Apache-2.0 | Спекулятивное декодирование ThinkingCap в Splash |
| Черновая модель DFlash2 для Qwen3.6 35B-A3B | [incoai/Qwen3.6-35B-A3B-DFlash2](https://huggingface.co/incoai/Qwen3.6-35B-A3B-DFlash2) | — | Apache-2.0 | Входит в пакет Qwen3.6 Splash |
| nomic-embed-text v1.5 | [nomic-ai/nomic-embed-text-v1.5-GGUF](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5-GGUF) | 0,1 ГБ | Apache-2.0 | Эмбеддинги в LM Studio; не тестировалась |

Рантаймы: [LM Studio](https://lmstudio.ai) (llama.cpp 2.83.0, MLX 1.15.2, oMLX 0.6.0),
[Splash](https://github.com/incoai/splash), [ANEMLL Forge](https://github.com/Anemll/anemll-forge).

## Карточки моделей

### ThinkingCap Qwen3.8 27B

- **Источник:** [bottlecapai/ThinkingCap-Qwen3.8-27B-GGUF](https://huggingface.co/bottlecapai/ThinkingCap-Qwen3.8-27B-GGUF),
  файл `ThinkingCap-Qwen3.8-27B-Q4_K_M.gguf`. Полная версия
  [bottlecapai/ThinkingCap-Qwen3.8-27B](https://huggingface.co/bottlecapai/ThinkingCap-Qwen3.8-27B) — с ограниченным доступом.
- **Что это:** дообученная [Qwen/Qwen3.8-27B](https://huggingface.co/Qwen/Qwen3.8-27B). По её карточке, она тратит
  на рассуждения примерно на 37% меньше токенов при точности, близкой к базовой. Плотная модель 27B, понимает изображения.
- **Параметры:** temperature 1.0, top_p 0.95, top_k 20 (с рассуждениями); в тесте 0.7 / 0.8 / 20 (без рассуждений);
  контекст 64K, flash attention, кэш K/V q8_0, черновик MTP.
- **В тесте:** лучшая, 96/100: 44/44 и 48/52, 18,8 ток/с. В Splash с черновиком DFlash2 генерирует 48,5 ток/с,
  но без рассуждений набрала 52.

### Qwen3.8 27B Pi

- **Источник:** [bytkim/Qwen3.8-27B-pi-GGUF](https://huggingface.co/bytkim/Qwen3.8-27B-pi-GGUF), файл `Qwen3.8-27B-pi-Q4_K_M.gguf`.
  Версии BF16 и FP8: [bytkim/Qwen3.8-27B-pi](https://huggingface.co/bytkim/Qwen3.8-27B-pi).
- **Что это:** Qwen3.8 27B, дообученная для работы с кодом в агенте Pi: читать репозиторий, править файлы,
  запускать инструменты и реагировать на их вывод, при этом писать меньше лишнего текста. Apache-2.0.
- **Параметры:** как у ThinkingCap, без MTP.
- **В тесте:** 94/100 (41/44, в повторном тесте 48/52), но всего 8,4 ток/с.

### Qwen3.8 27B (MLX)

- **Источник:** [lmstudio-community/Qwen3.8-27B-MLX-4bit](https://huggingface.co/lmstudio-community/Qwen3.8-27B-MLX-4bit).
- **Что это:** официальная [Qwen/Qwen3.8-27B](https://huggingface.co/Qwen/Qwen3.8-27B), сконвертированная в MLX 4-bit. Apache-2.0.
- **В тесте:** 20/100. 4,7 ток/с на oMLX, 9,1 ток/с на MLX 1.15.2. Этот движок не выполняет
  `reasoning_effort: none`, поэтому модель рассуждает до лимита токенов и не пишет код.

### Qwen3.8 27B (ANEMLL Forge, нейроускоритель)

- **Источник:** [anemll/anemll-forge-qwen3.8-27B-192K](https://huggingface.co/anemll/anemll-forge-qwen3.8-27B-192K), релиз 0.2.1.
- **Что это:** независимая конвертация и квантизация Qwen3.8 27B для нейроускорителя Apple, с парной черновой моделью
  DFlash2, контекст до 192K. Только для M6 (внимание в FP8). Apache-2.0. Исследовательский проект.
- **Параметры:** `start-forge.sh`, контекст 64K (65 472 токена), рассуждения включаются в запросе.
- **В тесте:** 62/100, 47 ток/с на одном нейроускорителе, весь чип около 16 Вт, GPU свободен.
  Без рассуждений провалила длинную задачу из-за простых ошибок.

### Inkling 2 Mini

- **Источники:** GGUF [unsloth/Inkling-2-Mini-GGUF](https://huggingface.co/unsloth/Inkling-2-Mini-GGUF), файл
  `Inkling-2-Mini-UD-Q4_K_XL.gguf`; MLX [lmstudio-community/Inkling-2-Mini-MLX-4bit](https://huggingface.co/lmstudio-community/Inkling-2-Mini-MLX-4bit),
  в LM Studio отображается как [thinkingmachines/inkling-2-mini](https://lmstudio.ai/models/thinkingmachines/inkling-2-mini).
  Оригинал: [thinkingmachines/Inkling-2-Mini](https://huggingface.co/thinkingmachines/Inkling-2-Mini).
- **Что это:** мультимодальная модель-смесь экспертов от Thinking Machines: 26,4 млрд параметров, из них 3,4 млрд
  активных; 128 экспертов, по 8 на токен. «Петлевой» трансформер: средние 12 слоёв работают трижды на каждый токен.
  Принимает текст и изображения, контекст 1M, настраиваемый уровень рассуждений. Apache-2.0.
- **Параметры:** temperature 1.0, top_p 1.0, top_k 0. `reasoning_effort` — только подсказка и рассуждения не выключает.
  Стенд заставляет модель отвечать сразу через сырой промпт, а на задаче B даёт бюджет рассуждений 8K
  (подробности — в [RESULTS.ru.md](RESULTS.ru.md)).
- **В тесте:** с подобранными параметрами 60 (GGUF) и 67 (MLX). На коротких задачах так же точна, как Qwen, и в 1,3–1,5 раза
  быстрее (25–29 ток/с); на длинной задаче заметно слабее (11–37 из 52). Версия MLX работает только на MLX 1.15.2
  и с промптом до 11 тысяч токенов.

### LFM-3 Coder Claude Distill 1.7B

- **Источник:** [mradermacher/LFM-3-Coder-Claude-Distill-GGUF](https://huggingface.co/mradermacher/LFM-3-Coder-Claude-Distill-GGUF),
  файл `LFM-3-Coder-Claude-Distill.Q8_0.gguf`. Оригинал: [Schnuckade/LFM-3-Coder-Claude-Distill](https://huggingface.co/Schnuckade/LFM-3-Coder-Claude-Distill).
- **Что это:** любительское дообучение LiquidAI LFM-3 1.7B на рассуждениях больших моделей, чтобы улучшить код
  и пошаговые рассуждения. Apache-2.0. Обучена на контексте 4K.
- **Параметры:** temperature 0.1, top_k 50, repeat penalty 1.1.
- **В тесте:** 42/100. Самая быстрая (65 ток/с, префилл 2 700–3 500 ток/с), но для этих задач слишком слабая.

### Qwen3.6 35B-A3B Splash

- **Источник:** [incoai/Qwen3.6-35B-A3B-Splash](https://huggingface.co/incoai/Qwen3.6-35B-A3B-Splash).
- **Что это:** [Qwen/Qwen3.6-35B-A3B](https://huggingface.co/Qwen/Qwen3.6-35B-A3B) — смесь экспертов на 35 млрд параметров,
  из них 3 млрд активных, упакованная для движка Splash: 4-bit модель, черновик DFlash2, кодировщик изображений и токенизатор.
  Загружается только в Splash. Apache-2.0. Официально требует от 36 ГБ памяти.
- **В тесте:** не загрузилась. Текущий Splash в LM Studio (1.7.3) принимает только GGUF или MLX, а этот пакет
  в старом формате Splash.
