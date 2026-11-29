#!/usr/bin/env python3
"""Builds the comparison tables from results/*.json.

python3 report.py            -> RESULTS.md (English, default)
python3 report.py --lang ru  -> RESULTS.ru.md (Russian)
python3 report.py --all      -> both
The hand-written conclusions section ("## Conclusions" / "## Выводы") survives a rebuild.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

T = {
    "en": {
        "file": "RESULTS.md", "keep": "## Conclusions",
        "title": "# Model comparison results",
        "intro": "MacBook Pro M6, 32 GB. Method: [TEST_PLAN.md](TEST_PLAN.md). Raw data: `results/`, model answers: `outputs/`. "
                 "Русская версия: [RESULTS.ru.md](RESULTS.ru.md).",
        "speed": "## Speed",
        "speed_hdr": "| Model | Context | Load | Prefill ~10K, tok/s | Prefill long, tok/s (tokens) | Decode, tok/s | GPU, W | ANE, W | Chip, W | Memory, GB |",
        "noload": "did not load", "sec": " s", "peak": " (peak)", "min": " min",
        "quality": "## Quality and task time",
        "quality_hdr": "| Model | Long context (3 facts) | Task A: tests | Task A: time, tokens | Task B: tests | Task B: time, tokens | Quality score |",
        "cut": " (hit limit)",
        "score_note": "Quality score = 30% task A + 50% task B + 20% long context.",
        "why": {"no code in answer": "no code in answer", "tests timed out (120 s)": "code hung in tests",
                "module": "code does not run", "crash": "engine crashed"},
        "rerun": "## Re-run with more time",
        "rerun_intro": "Qwen3.8 MLX solved the tasks with raised limits (up to 20 and 45 minutes, 8,192 and 16,384 tokens) on the "
                       "MLX 1.15.2 engine instead of oMLX. Its real time, rounded up, became the limit for the others: "
                       "task A {a}, task B {b}, answers up to 32,768 tokens. Inkling used `reasoning_effort: minimal`. "
                       "Forge and Qwen3.8 Pi repeated task B only.",
        "rerun_hdr": "| Model | Context | Prefill, tok/s | Decode, tok/s | Long context | Task A: tests | Task A: time, tokens | Task B: tests | Task B: time, tokens |",
        "noload2": "did not load: ",
    },
    "ru": {
        "file": "RESULTS.ru.md", "keep": "## Выводы",
        "title": "# Результаты сравнения моделей",
        "intro": "MacBook Pro M6, 32 ГБ. Методика: [TEST_PLAN.ru.md](TEST_PLAN.ru.md). Сырые данные: `results/`, ответы моделей: `outputs/`. "
                 "English version: [RESULTS.md](RESULTS.md).",
        "speed": "## Скорость",
        "speed_hdr": "| Модель | Контекст | Загрузка | Префилл ~10K, ток/с | Префилл длинный, ток/с (токенов) | Генерация, ток/с | GPU, Вт | ANE, Вт | Чип, Вт | Память, ГБ |",
        "noload": "не загрузилась", "sec": " с", "peak": " (пик)", "min": " мин",
        "quality": "## Качество и время задач",
        "quality_hdr": "| Модель | Длинный контекст (3 факта) | Задача A: тесты | Задача A: время, токенов | Задача B: тесты | Задача B: время, токенов | Итог качества |",
        "cut": " (обрыв по лимиту)",
        "score_note": "Итог качества = 30% задача A + 50% задача B + 20% длинный контекст.",
        "why": {"no code in answer": "нет кода в ответе", "tests timed out (120 s)": "код завис на тестах",
                "module": "код не запускается", "crash": "движок упал"},
        "rerun": "## Повторный тест с увеличенным временем",
        "rerun_intro": "Qwen3.8 MLX решала задачи с увеличенным лимитом (до 20 и 45 минут, 8 192 и 16 384 токена) на движке "
                       "MLX 1.15.2 вместо oMLX. Её реальное время, округлённое вверх, стало лимитом для остальных: "
                       "задача A {a}, задача B {b}, ответ до 32 768 токенов. Inkling — с `reasoning_effort: minimal`. "
                       "Forge и Qwen3.8 Pi повторяли только задачу B.",
        "rerun_hdr": "| Модель | Контекст | Префилл, ток/с | Генерация, ток/с | Длинный контекст | Задача A: тесты | Задача A: время, токенов | Задача B: тесты | Задача B: время, токенов |",
        "noload2": "не загрузилась: ",
    },
}


def f(v, nd=0, suffix=""):
    if v is None:
        return "—"
    return f"{v:.{nd}f}{suffix}" if isinstance(v, (int, float)) else str(v)


def crashed(step):
    return bool(step and step.get("error") and not step.get("completion_tokens"))


def build(lang):
    L = T[lang]

    def mins(s):
        return "—" if s is None else f"{s / 60:.1f}{L['min']}"

    def tests(step):
        if not step:
            return "—", None
        if crashed(step):
            return f"0 ({L['why']['crash']})", 0.0
        t = step.get("tests") or {}
        p = t.get("passed", 0)
        if not t.get("total"):
            why = (t.get("failures") or ["?"])[0]
            why = L["why"].get(why, L["why"]["module"] if why.startswith("module failed") else why[:40])
            return f"0 ({why})", 0.0
        return f"{p}/{t['total']}", p / t["total"]

    def tm(st):
        if not st or crashed(st):
            return "—"
        cut = L["cut"] if st.get("finish_reason") in ("length", "timeout") else ""
        return f"{mins(st.get('total_s'))}, {f(st.get('completion_tokens'))}{cut}"

    order = [m["name"] for m in json.loads((HERE / "models.json").read_text())["models"]]
    rows = [json.loads((HERE / "results" / f"{n}.json").read_text())
            for n in order if (HERE / "results" / f"{n}.json").exists()]
    out = [L["title"], "", L["intro"], ""]

    out += [L["speed"], "", L["speed_hdr"], "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        if r.get("fatal") and not r.get("steps"):
            out.append(f"| {r['title']} | — | {L['noload']} | | | | | | | |")
            continue
        s = r["steps"].get("speed", {})
        n = r["steps"].get("needle", {})
        dec = [r["steps"].get(k, {}).get("decode_tps") for k in ("task_a", "task_b")]
        dec = [d for d in dec if d]
        dec_avg = sum(dec) / len(dec) if dec else s.get("decode_tps")
        steps = [r["steps"].get(k, {}) for k in ("task_a", "task_b")]
        gpu = max([x.get("gpu_w_avg") or 0 for x in steps] or [0]) or None
        chip = max([x.get("chip_w_avg") or 0 for x in steps] or [0]) or None
        ane = max([x.get("ane_w_max") or 0 for x in [s, n] + steps] or [0])
        mem = max([x.get("mem_used_gb_max") or 0 for x in [s, n] + steps] or [0]) or None
        out.append(
            f"| {r['title']} | {r['ctx'] // 1024}K | {f(r.get('load_s'), 0, L['sec'])} | {f(s.get('prefill_tps'))} | "
            f"{f(n.get('prefill_tps'))} ({f(n.get('prompt_tokens'))}) | {f(dec_avg, 1)} | {f(gpu, 1)} | "
            f"{f(ane, 1)}{L['peak']} | {f(chip, 1)} | {f(mem, 1)} |")

    out += ["", L["quality"], "", L["quality_hdr"], "|---|---|---|---|---|---|---|"]
    for r in rows:
        if not r.get("steps"):
            continue
        n = r["steps"].get("needle", {})
        a, b = r["steps"].get("task_a"), r["steps"].get("task_b")
        ta, sa = tests(a)
        tb, sb = tests(b)
        needle = n.get("needle_found")
        parts = [x for x in [sa, sb, (needle / 3 if needle is not None else None)] if x is not None]
        score = round(100 * (0.3 * (sa or 0) + 0.5 * (sb or 0) + 0.2 * ((needle or 0) / 3))) if parts else None
        out.append(f"| {r['title']} | {f(needle)}/3 | {ta} | {tm(a)} | {tb} | {tm(b)} | {f(score)} / 100 |")
    out += ["", L["score_note"], ""]

    reruns = [json.loads((HERE / "results" / f"{n}.rerun.json").read_text())
              for n in order if (HERE / "results" / f"{n}.rerun.json").exists()]
    if reruns:
        lim_p = HERE / "results" / "rerun_limits.json"
        lim = json.loads(lim_p.read_text()) if lim_p.exists() else {}
        out += [L["rerun"], "", L["rerun_intro"].format(a=mins(lim.get("task_a")), b=mins(lim.get("task_b"))), "",
                L["rerun_hdr"], "|---|---|---|---|---|---|---|---|---|"]
        for r in reruns:
            if not r.get("steps"):
                out.append(f"| {r['title']} | — | {L['noload2']}{r.get('fatal', '')[:80]} | | | | | | |")
                continue
            st = r["steps"]
            s, n = st.get("speed", {}), st.get("needle")
            a, b = st.get("task_a"), st.get("task_b")
            dec = [x.get("decode_tps") for x in (a, b) if x and x.get("decode_tps")]
            needle = "—" if not n else (L["why"]["crash"] if crashed(n) else f(n.get("needle_found")) + "/3")
            out.append(
                f"| {r['title']} | {r['ctx'] // 1024}K | {f(s.get('prefill_tps'))} | "
                f"{f(sum(dec) / len(dec), 1) if dec else f(s.get('decode_tps'), 1)} | {needle} | "
                f"{tests(a)[0]} | {tm(a)} | {tests(b)[0]} | {tm(b)} |")
        out.append("")

    target = HERE / L["file"]
    keep = ""
    if target.exists() and L["keep"] in target.read_text():
        text = target.read_text()
        keep = "\n" + text[text.index(L["keep"]):]
    target.write_text("\n".join(out) + "\n" + keep)
    return "\n".join(out)


def main():
    langs = ["en", "ru"] if "--all" in sys.argv else (["ru"] if "ru" in sys.argv else ["en"])
    for lang in langs:
        print(build(lang))


if __name__ == "__main__":
    main()
