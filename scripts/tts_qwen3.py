#!/usr/bin/env python3
"""Síntese local com Qwen3-TTS, o mesmo motor de voz do speech-to-speech no Mac."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import soundfile as sf
from mlx_audio.tts.utils import load_model

DEFAULT_MODEL = "mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-6bit"
DEFAULT_INSTRUCT = (
    "Voz feminina jovem, doce e carinhosa, tom de conto de fadas, "
    "acolhedora e suave, falando português brasileiro com clareza. "
    "Não imita nenhuma pessoa real."
)


def synthesize(text: str, model_name: str, instruct: str, language: str) -> tuple[np.ndarray, int]:
    model = load_model(model_name)
    chunks: list[np.ndarray] = []
    sample_rate = 24000
    for result in model.generate_voice_design(
        text=text.strip(),
        instruct=instruct,
        language=language,
        verbose=True,
    ):
        audio = np.asarray(result.audio, dtype=np.float32).reshape(-1)
        if audio.size == 0:
            continue
        chunks.append(audio)
        sample_rate = int(getattr(result, "sample_rate", sample_rate) or sample_rate)
    if not chunks:
        raise RuntimeError("Qwen3-TTS não gerou áudio.")
    return np.concatenate(chunks), sample_rate


def main() -> int:
    parser = argparse.ArgumentParser(description="Gera WAV com Qwen3-TTS VoiceDesign.")
    parser.add_argument("--text", help="Texto da narração.")
    parser.add_argument("--text-file", type=Path, help="Arquivo de texto da narração.")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--instruct", default=DEFAULT_INSTRUCT)
    parser.add_argument("--language", default="Portuguese")
    args = parser.parse_args()

    if bool(args.text) == bool(args.text_file):
        parser.error("informe exatamente um entre --text e --text-file")
    text = args.text if args.text else args.text_file.read_text(encoding="utf-8")
    if not text.strip():
        parser.error("o texto está vazio")

    audio, sample_rate = synthesize(text, args.model, args.instruct, args.language)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    sf.write(args.output, audio, sample_rate)
    duration = len(audio) / sample_rate
    print(f"modelo={args.model} idioma={args.language} duracao={duration:.2f}s arquivo={args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
