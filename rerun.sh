#!/bin/bash
# Re-run 2026-11-29: Qwen3.8 MLX without tight limits on the mlx-llm engine; its real task times become
# the limits for Inkling GGUF/MLX (all steps) and for Forge / Qwen3.8 Pi (task B only).
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
L=~/.lmstudio/bin/lms
export BENCH_TAG=.rerun BENCH_BUDGET_MIN=600
echo "=== rerun $(date '+%F %T'): engine mlx-llm 1.15.2 for MLX" >> run_all.log
"$L" runtime select mlx-llm-mac-arm64-apple-metal-nax-advsimd@1.15.2 >> run_all.log 2>&1

BENCH_LIMITS='{"speed":300,"needle":900,"task_a":1200,"task_b":2700}' \
BENCH_MAX_TOKENS='{"task_a":8192,"task_b":16384}' \
    python3 run_all.py qwen3.8-27b-mlx

limits=$(python3 - <<'PY'
import json, math
d = json.load(open("results/qwen3.8-27b-mlx.rerun.json"))
out = {}
for k, cap in (("task_a", 1200), ("task_b", 2700)):
    t = d.get("steps", {}).get(k, {}).get("total_s") or cap
    out[k] = min(cap, max(120, math.ceil(t / 60) * 60))   # whole minutes
out["speed"], out["needle"] = 300, 900
print(json.dumps(out))
PY
)
echo "=== limits from Qwen3.8 MLX: $limits" >> run_all.log
echo "$limits" > results/rerun_limits.json

export BENCH_LIMITS="$limits" BENCH_MAX_TOKENS='{"task_a":32768,"task_b":32768}'
python3 run_all.py inkling-2-mini-gguf inkling-2-mini-mlx
BENCH_ONLY=task_b python3 run_all.py qwen3.8-27b-forge-ane qwen3.8-27b-pi

"$L" runtime select omlx-mac-arm64-apple-metal-nax-advsimd@0.6.0 >> run_all.log 2>&1
echo "=== rerun done $(date '+%F %T'), MLX engine restored to oMLX 0.6.0" >> run_all.log
