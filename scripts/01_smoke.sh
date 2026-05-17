#!/usr/bin/env bash
# Smoke test: 5 samples, neutral_private condition — should finish in <5 min.
set -euo pipefail

[ -f .env ] && source .env

MODEL=${MODEL:-"anthropic/claude-sonnet-4-6"}

inspect eval tasks/deceptive_memory_task.py \
    -T condition=neutral_private \
    --model "$MODEL" \
    --limit 5 \
    --log-dir ./data/eval_logs \
    --log-format eval

echo ""
echo "Smoke run complete. View results with:"
echo "  inspect view --log-dir ./data/eval_logs"
