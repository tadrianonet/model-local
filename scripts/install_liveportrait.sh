#!/usr/bin/env bash
# LivePortrait é a alternativa de transferência de movimento facial.
# Ele não gera lábios a partir de texto: precisa de um vídeo de direção.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export PATH="$HOME/.local/bin:/opt/homebrew/bin:$PATH"
cd "$ROOT"

if [[ ! -f vendor/LivePortrait/inference.py ]]; then
  git clone --depth 1 https://github.com/KlingAIResearch/LivePortrait.git vendor/LivePortrait
fi

if [[ ! -x "$ROOT/.venv-liveportrait/bin/python" ]]; then
  uv venv --python 3.11 "$ROOT/.venv-liveportrait"
fi

uv pip install -p "$ROOT/.venv-liveportrait/bin/python" -r vendor/LivePortrait/requirements_macOS.txt
echo "Baixe os pesos conforme vendor/LivePortrait/README.md antes da primeira inferência."
echo "Exemplo:"
echo "  PYTORCH_ENABLE_MPS_FALLBACK=1 .venv-liveportrait/bin/python vendor/LivePortrait/inference.py -s IMAGEM -d VIDEO_DIRECAO"
