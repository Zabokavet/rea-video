"""Dialogue / background separation.

Default: the UVR MDX-Net "Inst HQ 3" ONNX model already used by rea-video (runs locally on CPU, no API key;
weights ~67 MB are downloaded once from the public UVR model repo and checksum-verified).
"""
from __future__ import annotations

import numpy as np

from ..config import Settings


def separate(settings: Settings, mix: np.ndarray) -> tuple[np.ndarray, np.ndarray, str]:
    """mix [2, n] @44.1 kHz -> (vocals, background, method)."""
    if settings.separation == "off":
        raise RuntimeError("Separation disabled (KREYOLDUB_SEPARATION=off).")
    from rea_video.stems import MODEL_NAME, separate as mdx_separate

    vocals, inst = mdx_separate(mix.astype(np.float32))
    return vocals.astype(np.float32), inst.astype(np.float32), f"UVR MDX-Net ({MODEL_NAME})"
