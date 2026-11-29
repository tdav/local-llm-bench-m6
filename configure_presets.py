#!/usr/bin/env python3
"""Writes tuned LM Studio presets (~/.lmstudio/config-presets) and binds them as per-model defaults.

Backs up every file it overwrites to <file>.bak-<timestamp>. Run: python3 configure_presets.py [ctx-override.json]
The optional JSON maps model name -> context length that actually loaded (written by run_all.py).
"""
import json
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
LMS = Path.home() / ".lmstudio"
PRESETS = LMS / "config-presets"
DEFAULTS = LMS / ".internal/user-concrete-model-default-config"
STAMP = time.strftime("%Y%m%d-%H%M%S")


def backup(p: Path):
    if p.exists():
        shutil.copy2(p, p.with_name(p.name + f".bak-{STAMP}"))


def fields(m, ctx):
    s = m["sampling"]
    op = [
        {"key": "llm.prediction.temperature", "value": s["temperature"]},
        {"key": "llm.prediction.topKSampling", "value": s.get("top_k", 0)},
        {"key": "llm.prediction.topPSampling", "value": {"checked": s.get("top_p", 1.0) < 1.0, "value": s.get("top_p", 1.0)}},
        {"key": "llm.prediction.minPSampling", "value": {"checked": True, "value": s.get("min_p", 0.0)}},
        {"key": "llm.prediction.repeatPenalty", "value": {"checked": "repeat_penalty" in s, "value": s.get("repeat_penalty", 1)}},
        {"key": "llm.prediction.llama.presencePenalty", "value": {"checked": False, "value": 0}},
        {"key": "llm.prediction.maxPredictedTokens", "value": {"checked": True, "value": m["max_out"]}},
        {"key": "llm.prediction.reasoning.enableThinking", "value": True},
    ]
    load = [
        {"key": "llm.load.contextLength", "value": ctx},
        {"key": "llm.load.numParallelSessions", "value": 1},
    ]
    if m.get("llama"):
        load += [
            {"key": "llm.load.llama.flashAttention", "value": True},
            {"key": "llm.load.llama.acceleration.offloadRatio", "value": 1},
        ]
        if m.get("kv_q8"):
            load += [
                {"key": "llm.load.llama.kCacheQuantizationType", "value": {"checked": True, "value": "q8_0"}},
                {"key": "llm.load.llama.vCacheQuantizationType", "value": {"checked": True, "value": "q8_0"}},
            ]
        if m.get("mtp"):
            load.append({"key": "llm.load.speculativeDecoding.draftMtp", "value": True})
    return op, load


def main():
    spec = json.loads((HERE / "models.json").read_text())["models"]
    override = json.loads(Path(sys.argv[1]).read_text()) if len(sys.argv) > 1 else {}
    for m in spec:
        if m["runtime"] != "lmstudio" or not m.get("preset"):  # bench-only variants have no preset
            continue
        ctx = override.get(m["name"], m["ctx"][0])
        op, load = fields(m, ctx)
        ident = f"@local:{m['preset']}"
        label = m["preset_name"].split(" · ")[0] + f" · {ctx // 1024}K"
        preset = {"identifier": ident, "name": label, "changed": False,
                  "operation": {"fields": op}, "load": {"fields": load}}
        pp = PRESETS / f"{m['preset']}.preset.json"
        backup(pp)
        pp.write_text(json.dumps(preset, indent=2, ensure_ascii=False) + "\n")
        print(f"preset  {pp.name}: {label}")
        if m.get("default_config"):
            dp = DEFAULTS / m["default_config"]
            dp.parent.mkdir(parents=True, exist_ok=True)
            backup(dp)
            dp.write_text(json.dumps({"preset": ident, "operation": {"fields": op}, "load": {"fields": load}}, indent=2) + "\n")
            print(f"default {m['default_config']} -> {ident}")


if __name__ == "__main__":
    main()
