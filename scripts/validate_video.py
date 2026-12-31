#!/usr/bin/env python3
"""Valida duração, áudio e integridade de um MP4 com ffprobe."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


def probe(path: Path) -> dict:
    raw = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_format",
            "-show_streams",
            "-of",
            "json",
            str(path),
        ],
        text=True,
    )
    return json.loads(raw)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("video", type=Path)
    parser.add_argument("--min-seconds", type=float, default=1.0)
    parser.add_argument("--max-seconds", type=float, default=40.0)
    parser.add_argument("--width", type=int, default=1080)
    parser.add_argument("--height", type=int, default=1920)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()

    if not args.video.is_file() or args.video.stat().st_size < 1024:
        print("arquivo ausente ou vazio", file=sys.stderr)
        return 1

    data = probe(args.video)
    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    fmt = data.get("format", {})
    duration = float(fmt.get("duration") or 0)
    errors = []
    if video is None:
        errors.append("sem faixa de vídeo")
    else:
        width = int(video.get("width") or 0)
        height = int(video.get("height") or 0)
        if (width, height) != (args.width, args.height):
            errors.append(f"resolução {width}x{height}, esperado {args.width}x{args.height}")
        if video.get("codec_name") not in {"h264", "hevc"}:
            errors.append(f"codec de vídeo inesperado: {video.get('codec_name')}")
    if audio is None:
        errors.append("sem faixa de áudio")
    elif float(audio.get("duration") or duration) < 0.5:
        errors.append("áudio curto demais")
    if not args.min_seconds <= duration <= args.max_seconds:
        errors.append(f"duração {duration:.2f}s fora de {args.min_seconds}-{args.max_seconds}")

    report = {
        "path": str(args.video),
        "size_bytes": args.video.stat().st_size,
        "duration": duration,
        "video": None
        if video is None
        else {
            "codec": video.get("codec_name"),
            "width": video.get("width"),
            "height": video.get("height"),
            "fps": video.get("avg_frame_rate"),
        },
        "audio": None
        if audio is None
        else {
            "codec": audio.get("codec_name"),
            "sample_rate": audio.get("sample_rate"),
            "channels": audio.get("channels"),
        },
        "errors": errors,
    }
    text = json.dumps(report, indent=2, ensure_ascii=False)
    print(text)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(text + "\n", encoding="utf-8")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
