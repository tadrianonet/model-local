#!/usr/bin/env bash
# Instala o TalkingAvatar AI no macOS Apple Silicon, sem interface gráfica.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
cd "$ROOT"

echo "== TalkingAvatar AI =="
uname -m
sw_vers

need() {
  command -v "$1" >/dev/null || { echo "Falta o comando: $1" >&2; exit 1; }
}

need ffmpeg
need ffprobe
need curl
need uv
need espeak-ng
need git

if [[ "$(uname -s)-$(uname -m)" != "Darwin-arm64" ]]; then
  echo "Este instalador foi feito para macOS arm64." >&2
  exit 1
fi

if [[ ! -d vendor/SadTalker/.git && ! -f vendor/SadTalker/inference.py ]]; then
  git clone --depth 1 https://github.com/OpenTalker/SadTalker.git vendor/SadTalker
fi

if [[ ! -f vendor/LivePortrait/inference.py ]]; then
  git clone --depth 1 https://github.com/KlingAIResearch/LivePortrait.git vendor/LivePortrait || true
fi

echo "== Ambiente SadTalker (Python 3.11, MPS) =="
export OPENTALKER_VENV="$ROOT/.venv"
(
  cd vendor/SadTalker
  bash scripts/setup-py311.sh
)

echo "== Modelos SadTalker =="
bash "$ROOT/scripts/download_models.sh"

echo "== Ambiente Kokoro TTS =="
if [[ ! -x "$ROOT/.venv-tts/bin/python" ]]; then
  uv venv --python 3.11 "$ROOT/.venv-tts"
fi
uv pip install -p "$ROOT/.venv-tts/bin/python" "kokoro>=0.9.4" soundfile numpy

echo "== Verificação =="
"$ROOT/.venv/bin/python" - <<'PY'
import torch
print("torch", torch.__version__)
print("mps", torch.backends.mps.is_available())
PY
"$ROOT/.venv-tts/bin/python" -c "import kokoro, soundfile; print('kokoro ok')"
echo "Instalação concluída."
