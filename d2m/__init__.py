"""draw2message: turn drawings into text art for chat apps."""
import numpy as np
from PIL import Image

from d2m import braille, layout, lines, preprocess

STYLES = ("braille", "lines")
COVERAGE = {"braille": 0.15, "lines": 0.3}  # ink fraction that makes a fitted pixel count as ink


def drawing_mask(img: Image.Image, style: str, cols: int, threshold: int, invert: bool) -> np.ndarray:
    """Strokes -> grid-sized ink mask: threshold, crop to the ink, shrink (thin strokes for lines)."""
    mask = preprocess.crop_to_ink(preprocess.to_ink(img, threshold, invert))
    cols, rows = layout.grid_size(mask.shape[1], mask.shape[0], cols)
    mask = preprocess.fit(mask, layout.mask_size(cols, rows, style), COVERAGE[style])
    return preprocess.thin(mask) if style == "lines" else mask


def photo_mask(img: Image.Image, style: str, cols: int, invert: bool) -> np.ndarray:
    """Tones -> grid-sized ink mask: crop to the subject, shrink, then dither (braille) or trace edges (lines)."""
    img = preprocess.crop_to_alpha(img)
    gray = preprocess.stretch(preprocess.to_gray(img), preprocess.subject_pixels(img))
    gray = 255 - gray if invert else gray
    cols, rows = layout.grid_size(img.width, img.height, cols)
    gray = preprocess.resize_gray(gray, layout.mask_size(cols, rows, style))
    return preprocess.dither(gray) if style == "braille" else preprocess.thin(preprocess.edges(gray))


def render(mask: np.ndarray, style: str) -> str:
    """Grid-sized ink mask -> trimmed message (line art is fenced for monospace)."""
    if style == "braille":
        return "\n".join(layout.trim(braille.render(mask), blank=braille.BLANK))
    art = layout.trim(lines.render(mask, layout.CELL_PX["lines"]))
    return layout.fence("\n".join(art)) if art else ""


def to_text(img: Image.Image, style: str = "braille", cols: int = layout.PRESETS["laptop"],
            threshold: int = 128, invert: bool = False, photo: bool = False) -> str:
    """Convert an image to a paste-ready message ("" if there is nothing to draw).

    photo=False: a drawing (dark strokes, `threshold` decides ink).
    photo=True: a photo, ideally already cut out (see d2m.subject); tones are dithered or traced.
    """
    mask = photo_mask(img, style, cols, invert) if photo else drawing_mask(img, style, cols, threshold, invert)
    return render(mask, style)  # an all-blank mask renders as ""
