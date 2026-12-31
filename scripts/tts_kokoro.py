#!/usr/bin/env python3
"""Síntese local em português brasileiro com Kokoro (voz feminina pf_dora)."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")

SAMPLE_RATE = 24000
VOICE = "pf_dora"
LANG = "p"


def synthesize(text: str, speed: float) -> np.ndarray:
    from kokoro import KPipeline

    pipeline = KPipeline(lang_code=LANG, repo_id="hexgrad/Kokoro-82M")
    chunks = []
    for _, _, audio in pipeline(text.strip(), voice=VOICE, speed=speed):
        if audio is None or len(audio) == 0:
            continue
        chunks.append(np.asarray(audio, dtype=np.float32))
    if not chunks:
        raise RuntimeError("Kokoro não gerou áudio. Verifique o texto e o espeak-ng.")
    return np.concatenate(chunks)


def main() -> int:
    parser = argparse.ArgumentParser(description="Gera WAV com voz feminina pt-BR (Kokoro pf_dora).")
    parser.add_argument("--text", help="Texto da narração.")
    parser.add_argument("--text-file", type=Path, help="Arquivo de texto da narração.")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--speed", type=float, default=1.0)
    args = parser.parse_args()

    if bool(args.text) == bool(args.text_file):
        parser.error("informe exatamente um entre --text e --text-file")
    text = args.text if args.text else args.text_file.read_text(encoding="utf-8")
    # O G2P de pt-BR do Kokoro pode truncar textos longos sem quebras de linha.
    sentences = []
    buf = []
    for ch in text.replace("\n", " "):
        buf.append(ch)
        if ch in ".!?":
            sentences.append("".join(buf).strip())
            buf = []
    tail = "".join(buf).strip()
    if tail:
        sentences.append(tail)
    text = "\n".join(s for s in sentences if s)
    if not text:
        parser.error("o texto está vazio")
    if not 0.7 <= args.speed <= 1.25:
        parser.error("--speed precisa ficar entre 0.7 e 1.25")

    audio = synthesize(text, args.speed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    sf.write(args.output, audio, SAMPLE_RATE)
    duration = len(audio) / SAMPLE_RATE
    print(f"voz={VOICE} speed={args.speed:.3f} duracao={duration:.2f}s arquivo={args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
