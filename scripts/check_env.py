#!/usr/bin/env python3
"""Verifica o ambiente local do TalkingAvatar AI."""

from __future__ import annotations

import json
import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from device import describe_runtime  # noqa: E402


def probe(cmd: list[str]) -> str | None:
    if not shutil.which(cmd[0]):
        return None
    try:
        out = subprocess.check_output(cmd, stderr=subprocess.STDOUT, text=True)
    except subprocess.CalledProcessError as exc:
        return (exc.output or "").strip().splitlines()[0]
    return out.strip().splitlines()[0]


def exists(path: Path) -> bool:
    return path.is_file() and path.stat().st_size > 0


def main() -> int:
    st = ROOT / "vendor" / "SadTalker"
    checks = {
        "platform": platform.platform(),
        "machine": platform.machine(),
        "python": sys.version.split()[0],
        "ffmpeg": probe(["ffmpeg", "-version"]),
        "ffprobe": probe(["ffprobe", "-version"]),
        "espeak_ng": probe(["espeak-ng", "--version"]),
        "uv": probe(["uv", "--version"]),
        "sadtalker_venv": (ROOT / ".venv" / "bin" / "python").is_file(),
        "tts_venv": (ROOT / ".venv-tts" / "bin" / "python").is_file(),
        "liveportrait": (ROOT / "vendor" / "LivePortrait" / "inference.py").is_file(),
        "checkpoints": {
            "256": exists(st / "checkpoints" / "SadTalker_V0.0.2_256.safetensors"),
            "512": exists(st / "checkpoints" / "SadTalker_V0.0.2_512.safetensors"),
            "mapping_00109": exists(st / "checkpoints" / "mapping_00109-model.pth.tar"),
            "mapping_00229": exists(st / "checkpoints" / "mapping_00229-model.pth.tar"),
            "bfm": (st / "src" / "config" / "similarity_Lm3D_all.mat").is_file()
            or (st / "checkpoints" / "BFM_Fitting" / "similarity_Lm3D_all.mat").is_file(),
            "gfpgan": exists(st / "gfpgan" / "weights" / "GFPGANv1.4.pth"),
        },
        "runtime": describe_runtime(),
    }
    print(json.dumps(checks, indent=2, ensure_ascii=False))
    missing = []
    if platform.machine() != "arm64":
        missing.append("Apple Silicon (arm64)")
    if not checks["ffmpeg"] or not checks["ffprobe"]:
        missing.append("ffmpeg/ffprobe")
    if not checks["espeak_ng"]:
        missing.append("espeak-ng")
    if not checks["sadtalker_venv"]:
        missing.append(".venv do SadTalker")
    if not checks["tts_venv"]:
        missing.append(".venv-tts do Kokoro")
    if not all(checks["checkpoints"].values()):
        missing.append("pesos do SadTalker")
    if missing:
        print("Pendências:", ", ".join(missing), file=sys.stderr)
        return 1
    print("Ambiente pronto.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
