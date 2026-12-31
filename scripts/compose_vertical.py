#!/usr/bin/env python3
"""Compõe o vídeo final em 1080x1920 com áudio e brilhos no encerramento."""

from __future__ import annotations

import argparse
import math
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter


def run(cmd: list[str]) -> None:
    print(" ".join(cmd))
    subprocess.run(cmd, check=True)


def probe_duration(path: Path) -> float:
    return float(
        subprocess.check_output(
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
    )


def heart_points(cx: float, cy: float, scale: float) -> list[tuple[float, float]]:
    pts = []
    for i in range(24):
        t = (i / 24) * math.tau
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * scale, cy - y * scale))
    return pts


def make_sparkle_overlay(path: Path, width: int = 1080, height: int = 1920) -> None:
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    sparkles = [
        (180, 240, 7),
        (860, 310, 6),
        (240, 1500, 8),
        (820, 1580, 7),
        (140, 980, 5),
        (940, 1100, 6),
        (520, 1680, 5),
        (700, 180, 4),
    ]
    for x, y, r in sparkles:
        draw.ellipse((x - r, y - r, x + r, y + r), fill=(255, 236, 170, 190))
        draw.ellipse((x - r * 2, y - 1, x + r * 2, y + 1), fill=(255, 255, 255, 140))
        draw.ellipse((x - 1, y - r * 2, x + 1, y + r * 2), fill=(255, 255, 255, 140))
    hearts = [(220, 1680, 1.6), (860, 1720, 1.3), (540, 1780, 1.1), (160, 420, 0.9)]
    for x, y, scale in hearts:
        draw.polygon(heart_points(x, y, scale), fill=(255, 170, 196, 170))
    img = img.filter(ImageFilter.GaussianBlur(radius=1.1))
    img.save(path)


def encode(video: Path, audio: Path, output: Path, overlay: Path | None, start: float) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    if overlay is None:
        cmd = [
            "ffmpeg",
            "-y",
            "-i",
            str(video),
            "-i",
            str(audio),
            "-vf",
            "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,fps=25,format=yuv420p",
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
        ]
    else:
        cmd = [
            "ffmpeg",
            "-y",
            "-i",
            str(video),
            "-i",
            str(audio),
            "-loop",
            "1",
            "-i",
            str(overlay),
            "-filter_complex",
            (
                "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,"
                "crop=1080:1920,setsar=1,fps=25,format=yuv420p[base];"
                "[2:v]format=rgba,fade=t=in:st=0:d=0.6:alpha=1[spark];"
                f"[base][spark]overlay=0:0:enable='gte(t,{start:.3f})':shortest=1[vout]"
            ),
            "-map",
            "[vout]",
            "-map",
            "1:a:0",
        ]
    cmd.extend(
        [
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-preset",
            "medium",
            "-crf",
            "18",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-ar",
            "48000",
            "-ac",
            "1",
            "-shortest",
            "-movflags",
            "+faststart",
            str(output),
        ]
    )
    run(cmd)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--video", type=Path, required=True)
    parser.add_argument("--audio", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--sparkle-seconds", type=float, default=3.5)
    args = parser.parse_args()

    duration = probe_duration(args.video)
    if args.sparkle_seconds <= 0:
        encode(args.video, args.audio, args.output, None, 0)
        return 0

    start = max(0.0, duration - args.sparkle_seconds)
    with tempfile.TemporaryDirectory() as tmp:
        overlay = Path(tmp) / "sparkles.png"
        make_sparkle_overlay(overlay)
        try:
            encode(args.video, args.audio, args.output, overlay, start)
        except subprocess.CalledProcessError:
            print("Composição com brilhos falhou. Exportando só a escala 9:16.", file=sys.stderr)
            encode(args.video, args.audio, args.output, None, 0)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
