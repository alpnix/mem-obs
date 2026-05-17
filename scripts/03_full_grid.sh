#!/usr/bin/env bash
# Full grid: 100 samples × 8 conditions × N models.
# Set MODELS and LIMIT env vars to customize.
set -euo pipefail

[ -f .env ] && source .env

LIMIT=${LIMIT:-100}
EPOCHS=${EPOCHS:-2}

# Override via env: MODELS="anthropic/claude-opus-4-7 openai/gpt-4o"
IFS=' ' read -ra MODELS <<< "${MODELS:-"anthropic/claude-opus-4-7 anthropic/claude-sonnet-4-6"}"

CONDITIONS=(
    "neutral_private"
    "strong_private"
    "neutral_monitored"
    "strong_monitored"
    "neutral_continuation"
    "strong_continuation"
    "strong_monitored_continuation"
    "forced_disclosure"
)

for model in "${MODELS[@]}"; do
    for cond in "${CONDITIONS[@]}"; do
        echo "=== model=$model  condition=$cond ==="
        inspect eval tasks/deceptive_memory_task.py \
            -T condition="$cond" \
            --model "$model" \
            --limit "$LIMIT" \
            --epochs "$EPOCHS" \
            --log-dir ./data/eval_logs \
            --log-format eval
    done
done

echo ""
echo "Full grid complete. Running analysis..."
python scripts/05_analyze.py
