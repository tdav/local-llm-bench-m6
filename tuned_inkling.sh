#!/bin/bash
# Full bench of the tuned Inkling 2 Mini modes (raw template: answer directly; task B with an 8K thinking budget).
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
LMS=~/.lmstudio/bin/lms
prev=$($LMS runtime ls 2>/dev/null | awk '/omlx|mlx-llm/ && /✓/ {print $1}' | head -1)
echo "=== tuned inkling $(date '+%F %T'), MLX engine was $prev" >> run_all.log
$LMS runtime select mlx-llm-mac-arm64-apple-metal-nax-advsimd@1.15.2
export BENCH_BUDGET_MIN=240
export BENCH_LIMITS='{"speed":300,"needle":600,"task_a":600,"task_b":1800}'
export BENCH_MAX_TOKENS='{"task_a":8192,"task_b":24576}'
caffeinate -is python3 run_all.py inkling-2-mini-gguf-tuned inkling-2-mini-mlx-tuned
$LMS runtime select "${RESTORE_MLX:-omlx-mac-arm64-apple-metal-nax-advsimd@0.6.0}"
echo "=== tuned inkling done $(date '+%F %T'), MLX engine restored to ${RESTORE_MLX:-omlx 0.6.0}" >> run_all.log
