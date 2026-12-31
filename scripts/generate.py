#!/usr/bin/env python3
"""Pipeline local: texto + imagem -> voz Kokoro -> SadTalker -> MP4 9:16."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SADTALKER = ROOT / "vendor" / "SadTalker"
VENV_PY = ROOT / ".venv" / "bin" / "python"
TTS_PY = ROOT / ".venv-tts" / "bin" / "python"
SCRIPTS = ROOT / "scripts"

os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")
os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")


def run(cmd: list[str], cwd: Path | None = None, env: dict | None = None) -> None:
    print("+", " ".join(cmd))
    merged = os.environ.copy()
    if env:
        merged.update(env)
    subprocess.run(cmd, cwd=cwd, env=merged, check=True)


def duration_of(path: Path) -> float:
    raw = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        text=True,
    ).strip()
    return float(raw)


def trim_audio(source: Path, dest: Path, seconds: float) -> None:
    run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(source),
            "-t",
            f"{seconds:.3f}",
            "-ac",
            "1",
            "-ar",
            "24000",
            str(dest),
        ]
    )


def synthesize(text_file: Path, wav: Path, speed: float) -> float:
    run(
        [
            str(TTS_PY),
            str(SCRIPTS / "tts_kokoro.py"),
            "--text-file",
            str(text_file),
            "--output",
            str(wav),
            "--speed",
            f"{speed:.3f}",
        ]
    )
    return duration_of(wav)


def fit_narration(text_file: Path, wav: Path, target: float, tolerance: float) -> tuple[float, float]:
    speed = 0.80
    duration = synthesize(text_file, wav, speed)
    if duration > target + tolerance:
        speed = min(1.18, speed * duration / target)
        duration = synthesize(text_file, wav, speed)
    elif duration < target - 6:
        # Aproxima de 30s com um ritmo um pouco mais calmo, sem cortar palavras.
        speed = max(0.78, speed * duration / target)
        duration = synthesize(text_file, wav, speed)
    return speed, duration


def device_flag() -> list[str]:
    sys.path.insert(0, str(SCRIPTS))
    from device import select_device

    chosen = select_device()
    print(f"dispositivo={chosen}")
    return ["--cpu"] if chosen == "cpu" else []


def animate(image: Path, audio: Path, work: Path, size: int, expression: float, name: str) -> Path:
    result_dir = (work / "sadtalker").resolve()
    result_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        str(VENV_PY),
        "inference.py",
        "--driven_audio",
        str(audio.resolve()),
        "--source_image",
        str(image.resolve()),
        "--result_dir",
        str(result_dir),
        "--result_name",
        name,
        "--preprocess",
        "full",
        "--still",
        "--size",
        str(size),
        "--expression_scale",
        str(expression),
        "--batch_size",
        "2",
        "--pose_style",
        "0",
    ]
    cmd.extend(device_flag())
    run(cmd, cwd=SADTALKER)
    video = result_dir / name
    if not video.is_file():
        found = sorted(result_dir.glob("*.mp4"))
        if not found:
            raise FileNotFoundError(f"SadTalker não gerou vídeo em {result_dir}")
        video = found[-1]
    return video


def main() -> int:
    parser = argparse.ArgumentParser(description="Gera um vídeo de personagem falante.")
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--script", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--work", type=Path, default=ROOT / "work" / "job")
    parser.add_argument("--size", type=int, choices=(256, 512), default=256)
    parser.add_argument("--expression-scale", type=float, default=0.85)
    parser.add_argument("--target-seconds", type=float, default=30.0)
    parser.add_argument("--test-seconds", type=float, default=0.0, help="Se > 0, usa só o início do áudio.")
    parser.add_argument("--sparkle-seconds", type=float, default=3.5)
    args = parser.parse_args()

    if not VENV_PY.is_file() or not TTS_PY.is_file():
        print("Ambientes ausentes. Rode bash scripts/install.sh", file=sys.stderr)
        return 1
    if not args.image.is_file() or not args.script.is_file():
        print("Imagem ou roteiro não encontrado.", file=sys.stderr)
        return 1

    args.work = args.work.resolve()
    args.output = args.output.resolve()
    args.image = args.image.resolve()
    args.script = args.script.resolve()
    if args.work.exists():
        shutil.rmtree(args.work)
    args.work.mkdir(parents=True)

    full_wav = args.work / "narration.wav"
    speed, duration = fit_narration(args.script, full_wav, args.target_seconds, 2.0)
    driven = full_wav
    if args.test_seconds > 0:
        driven = args.work / "narration_test.wav"
        trim_audio(full_wav, driven, args.test_seconds)
        print(f"teste de {args.test_seconds:.1f}s a partir de uma narração de {duration:.2f}s")

    raw = animate(
        args.image.resolve(),
        driven.resolve(),
        args.work,
        args.size,
        args.expression_scale,
        "raw.mp4",
    )
    sparkle = 0.0 if args.test_seconds > 0 else args.sparkle_seconds
    run(
        [
            sys.executable,
            str(SCRIPTS / "compose_vertical.py"),
            "--video",
            str(raw),
            "--audio",
            str(driven),
            "--output",
            str(args.output),
            "--sparkle-seconds",
            str(sparkle),
        ]
    )
    report = args.output.with_suffix(".json")
    min_seconds = 1.0 if args.test_seconds else 8.0
    max_seconds = (args.test_seconds + 2.0) if args.test_seconds else args.target_seconds + 8.0
    code = subprocess.call(
        [
            sys.executable,
            str(SCRIPTS / "validate_video.py"),
            str(args.output),
            "--min-seconds",
            str(min_seconds),
            "--max-seconds",
            str(max_seconds),
            "--report",
            str(report),
        ]
    )
    meta = {
        "image": str(args.image),
        "script": str(args.script),
        "voice": "pf_dora",
        "speed": speed,
        "narration_seconds": duration,
        "test_seconds": args.test_seconds,
        "size": args.size,
        "output": str(args.output),
    }
    (args.work / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(meta, indent=2, ensure_ascii=False))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
