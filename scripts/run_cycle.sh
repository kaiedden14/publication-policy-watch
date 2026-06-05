#!/usr/bin/env bash
# Automated discovery + enrichment sweep for Publication & Policy Watch.
# Schedule this (cron or launchd) to keep the pending queue current; a human still
# approves before anything is published. See README "Scheduling" for setup.
#
# For real (paid) enrichment, export ANTHROPIC_API_KEY in the environment this runs in.
# Without a key it runs free in dry-run mode.
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$DIR"

# shellcheck disable=SC1091
source .venv/bin/activate

mkdir -p output
echo "=== run-cycle $(date -u +%Y-%m-%dT%H:%M:%SZ) ===" >> output/run_cycle.log
python -m policywatch.cli run-cycle "$@" >> output/run_cycle.log 2>&1
