#!/bin/bash

# The One-Bit Times - Display Update Script
# PM2-compatible script for automated news display updates
# Usage: pm2 start update_display.sh --interpreter bash --cron "*/30 * * * *"

set -e  # Exit on any error

# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Activate virtual environment if it exists
if [ -d ".venv" ]; then
    source .venv/bin/activate
fi

# Run the pipeline
python scripts/ingest.py
python scripts/process.py

# Only run display script on Linux (Raspberry Pi)
if [ "$(uname)" == "Linux" ]; then
    python scripts/display.py
fi