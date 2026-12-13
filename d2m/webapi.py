"""Entry points for the in-browser version (Pyodide). Bytes in, bytes/text out, so the JS glue stays tiny.

The page runs the cut-out model itself (onnxruntime-web) between `model_input` and `render`.
"""
import io

import numpy as np
from PIL import Image, ImageOps

from d2m import layout, subject, to_text


def presets() -> dict[str, int]:
    """Column counts for the page's Mobile/Laptop buttons."""
    return dict(layout.PRESETS)


def decode(image: bytes) -> Image.Image:
    """Encoded PNG/JPEG bytes -> upright image."""
    return ImageOps.exif_transpose(Image.open(io.BytesIO(image)))


def model_input(image: bytes) -> bytes:
    """Photo -> the cut-out model's (1, 3, 320, 320) float32 input, as raw bytes."""
    return subject.to_input(decode(image)).tobytes()


def render(image: bytes, style: str, cols: int, photo: bool, saliency: bytes | None = None) -> str:
    """Render a drawing or photo; `saliency` is the model's raw float32 320x320 output (cut-out), if any."""
    img = decode(image)
    if saliency is not None:
        pred = np.frombuffer(saliency, dtype=np.float32).reshape(subject.SIZE, subject.SIZE)
        img = subject.apply_saliency(img, pred)
    return to_text(img, style, cols, photo=photo)
