"""Cut the main subject out of a photo with U2-Net-p (Apache-2.0) on onnxruntime.

Optional feature: pip install "draw2message[photo]". The 4.6 MB model downloads on first use.
"""
import hashlib
import sys
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

MODEL_URL = "https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2netp.onnx"
MODEL_SHA256 = "309c8469258dda742793dce0ebea8e6dd393174f89934733ecc8b14c76f4ddd8"
MODEL_PATH = Path.home() / ".cache" / "draw2message" / "u2netp.onnx"
SIZE = 320  # the model's fixed input size
MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)  # ImageNet statistics the model was trained with
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)


def to_input(img: Image.Image) -> np.ndarray:
    """Photo -> normalised (1, 3, 320, 320) float32 tensor."""
    x = np.asarray(img.convert("RGB").resize((SIZE, SIZE), Image.Resampling.LANCZOS), dtype=np.float32)
    x = (x / max(x.max(), 1e-6) - MEAN) / STD
    return x.transpose(2, 0, 1)[None]


def to_alpha(pred: np.ndarray, size: tuple[int, int]) -> Image.Image:
    """Model output (320x320 saliency) -> 8-bit alpha mask at the photo's (width, height)."""
    span = pred.max() - pred.min()
    norm = (pred - pred.min()) / span if span > 0 else np.zeros_like(pred)
    return Image.fromarray((norm * 255).astype(np.uint8)).resize(size, Image.Resampling.LANCZOS)


def apply_saliency(img: Image.Image, pred: np.ndarray) -> Image.Image:
    """Photo + model output -> RGBA photo whose alpha is the subject mask."""
    rgba = img.convert("RGBA")
    rgba.putalpha(to_alpha(pred, img.size))
    return rgba


def model_path() -> Path:
    """Path to the model, downloading and checksum-verifying it on first use."""
    if MODEL_PATH.exists():
        return MODEL_PATH
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    part = MODEL_PATH.with_suffix(".part")
    print("downloading subject model (4.6 MB, first use only)...", file=sys.stderr)
    urllib.request.urlretrieve(MODEL_URL, part)
    if hashlib.sha256(part.read_bytes()).hexdigest() != MODEL_SHA256:
        part.unlink()
        raise RuntimeError("downloaded model failed its checksum; not using it")
    part.rename(MODEL_PATH)
    return MODEL_PATH


def cutout(img: Image.Image) -> Image.Image:
    """Return the photo as RGBA with the background made transparent."""
    try:
        import onnxruntime as ort
    except ImportError:
        raise RuntimeError('photo cut-out needs: pip install "draw2message[photo]" (or use --no-cutout)')
    session = ort.InferenceSession(str(model_path()), providers=["CPUExecutionProvider"])
    pred = session.run(None, {session.get_inputs()[0].name: to_input(img)})[0][0, 0]
    return apply_saliency(img, pred)
