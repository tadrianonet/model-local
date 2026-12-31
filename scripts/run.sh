#!/usr/bin/env bash
# Uso:
#   bash scripts/run.sh --image assets/characters/personagem.jpg --script assets/scripts/roteiro.txt --output output/video.mp4
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export PATH="$HOME/.local/bin:/opt/homebrew/bin:$PATH"
export PYTORCH_ENABLE_MPS_FALLBACK=1
cd "$ROOT"
exec "$ROOT/.venv/bin/python" "$ROOT/scripts/generate.py" "$@"
