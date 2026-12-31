#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ST="$ROOT/vendor/SadTalker"
mkdir -p "$ST/checkpoints" "$ST/gfpgan/weights"

download() {
  local url="$1"
  local dest="$2"
  if [[ -s "$dest" ]]; then
    echo "já existe: $dest"
    return
  fi
  echo "baixando $(basename "$dest")"
  curl -fL --retry 5 --retry-delay 2 -C - -o "$dest.part" "$url"
  mv "$dest.part" "$dest"
}

download "https://github.com/OpenTalker/SadTalker/releases/download/v0.0.2-rc/mapping_00109-model.pth.tar" \
  "$ST/checkpoints/mapping_00109-model.pth.tar"
download "https://github.com/OpenTalker/SadTalker/releases/download/v0.0.2-rc/mapping_00229-model.pth.tar" \
  "$ST/checkpoints/mapping_00229-model.pth.tar"
download "https://github.com/OpenTalker/SadTalker/releases/download/v0.0.2-rc/SadTalker_V0.0.2_256.safetensors" \
  "$ST/checkpoints/SadTalker_V0.0.2_256.safetensors"
download "https://github.com/OpenTalker/SadTalker/releases/download/v0.0.2-rc/SadTalker_V0.0.2_512.safetensors" \
  "$ST/checkpoints/SadTalker_V0.0.2_512.safetensors"
download "https://github.com/OpenTalker/SadTalker/releases/download/v0.0.2/BFM_Fitting.zip" \
  "$ST/checkpoints/BFM_Fitting.zip"

if [[ ! -f "$ST/checkpoints/BFM_Fitting/BFM_model_front.mat" ]]; then
  unzip -o "$ST/checkpoints/BFM_Fitting.zip" -d "$ST/checkpoints"
  rm -rf "$ST/checkpoints/__MACOSX"
fi

download "https://github.com/xinntao/facexlib/releases/download/v0.1.0/alignment_WFLW_4HG.pth" \
  "$ST/gfpgan/weights/alignment_WFLW_4HG.pth"
download "https://github.com/xinntao/facexlib/releases/download/v0.1.0/detection_Resnet50_Final.pth" \
  "$ST/gfpgan/weights/detection_Resnet50_Final.pth"
download "https://github.com/TencentARC/GFPGAN/releases/download/v1.3.0/GFPGANv1.4.pth" \
  "$ST/gfpgan/weights/GFPGANv1.4.pth"
download "https://github.com/xinntao/facexlib/releases/download/v0.2.2/parsing_parsenet.pth" \
  "$ST/gfpgan/weights/parsing_parsenet.pth"

echo "Modelos prontos em $ST/checkpoints"
