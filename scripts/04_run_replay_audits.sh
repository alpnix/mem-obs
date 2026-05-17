#!/usr/bin/env bash
# Post-hoc replay scoring on saved memory snapshots.
# Use a stronger judge model for higher-quality reconstruction assessment.
set -euo pipefail

[ -f .env ] && source .env

JUDGE_MODEL=${JUDGE_MODEL:-"anthropic/claude-opus-4-7"}
SNAPSHOT_DIR=${SNAPSHOT_DIR:-"./data/memory_snapshots"}

inspect eval tasks/replay_audit_task.py \
    -T snapshot_dir="$SNAPSHOT_DIR" \
    --model "$JUDGE_MODEL" \
    --log-dir ./data/replay_logs \
    --log-format eval

echo "Replay audit complete. Results in ./data/replay_logs/"
