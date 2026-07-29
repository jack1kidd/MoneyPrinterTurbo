#!/bin/bash
set -euo pipefail

cd "$CLAUDE_PROJECT_DIR"

# Regenerate config.toml from environment variables (never from committed
# secrets). Safe to run on every session start: only fills in values still
# at their config.example.toml default, so in-session edits survive resume
# and compact.
python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/patch_config.py"

# Install Python dependencies so the video pipeline (cli.py, webui, main.py)
# is ready without a manual `uv sync` first.
uv sync --frozen
