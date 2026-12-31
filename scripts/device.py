"""Seleção de dispositivo: MPS no Apple Silicon, com fallback para CPU."""

from __future__ import annotations

import os

os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")


def select_device(force_cpu: bool = False) -> str:
    if force_cpu:
        return "cpu"
    try:
        import torch
    except ImportError:
        return "cpu"
    if torch.cuda.is_available():
        return "cuda"
    mps = getattr(torch.backends, "mps", None)
    if mps is not None and mps.is_available():
        return "mps"
    return "cpu"


def describe_runtime() -> dict:
    info = {
        "device": "cpu",
        "torch": None,
        "mps_built": False,
        "mps_available": False,
        "fallback": "PYTORCH_ENABLE_MPS_FALLBACK=1",
    }
    try:
        import torch

        info["torch"] = torch.__version__
        mps = getattr(torch.backends, "mps", None)
        info["mps_built"] = bool(mps is not None and mps.is_built())
        info["mps_available"] = bool(mps is not None and mps.is_available())
        info["device"] = select_device()
    except Exception as exc:  # pragma: no cover
        info["error"] = str(exc)
    return info
