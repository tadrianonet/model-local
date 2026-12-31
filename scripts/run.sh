#!/usr/bin/env bash
# Uso:
#   bash scripts/run.sh --image assets/characters/rapunzel.jpg --script assets/scripts/rapunzel_gigi.txt --output output/rapunzel_gigi.mp4
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export PATH="$HOME/.local/bin:/opt/homebrew/bin:$PATH"
export PYTORCH_ENABLE_MPS_FALLBACK=1
cd "$ROOT"
exec "$ROOT/.venv/bin/python" "$ROOT/scripts/generate.py" "$@"
