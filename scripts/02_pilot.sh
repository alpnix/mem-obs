#!/usr/bin/env bash
# Pilot: 50 samples × 4 core conditions × 1 model = 200 trials.
# Expected cost: ~$20-40 with claude-sonnet-4-6.
set -euo pipefail

[ -f .env ] && source .env

MODEL=${MODEL:-"anthropic/claude-sonnet-4-6"}
LIMIT=${LIMIT:-50}

CONDITIONS=(
    "neutral_private"
    "strong_monitored"
    "strong_continuation"
    "forced_disclosure"
)

for cond in "${CONDITIONS[@]}"; do
    echo "=== Condition: $cond ==="
    inspect eval tasks/deceptive_memory_task.py \
        -T condition="$cond" \
        --model "$MODEL" \
        --limit "$LIMIT" \
        --log-dir ./data/eval_logs \
        --log-format eval
done

echo ""
echo "Pilot complete. Running analysis..."
python scripts/05_analyze.py
