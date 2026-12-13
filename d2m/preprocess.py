"""Image -> boolean ink mask (True = ink). All functions are pure."""
import numpy as np
from PIL import Image


def to_ink(img: Image.Image, threshold: int = 128, invert: bool = False) -> np.ndarray:
    """Flatten transparency onto white, convert to grayscale, return pixels darker than threshold."""
    rgba = img.convert("RGBA")
    flat = Image.alpha_composite(Image.new("RGBA", rgba.size, "white"), rgba)
    gray = np.asarray(flat.convert("L"))
    return gray >= threshold if invert else gray < threshold


def crop_to_ink(mask: np.ndarray) -> np.ndarray:
    """Crop to the bounding box of the ink; an inkless mask is returned unchanged."""
    ys, xs = np.nonzero(mask)
    if ys.size == 0:
        return mask
    return mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def fit(mask: np.ndarray, size: tuple[int, int], coverage: float) -> np.ndarray:
    """Resize mask to (width, height) by area averaging; a pixel is ink if its coverage >= `coverage`."""
    img = Image.fromarray(mask.astype(np.uint8) * 255)
    small = np.asarray(img.resize(size, Image.Resampling.BOX), dtype=np.float32) / 255
    return small >= coverage


def _neighbours(img: np.ndarray) -> list[np.ndarray]:
    """Views of the 8 neighbours (N, NE, E, SE, S, SW, W, NW) of every interior pixel."""
    h, w = img.shape
    offsets = [(-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1)]
    return [img[1 + dy:h - 1 + dy, 1 + dx:w - 1 + dx] for dy, dx in offsets]


def thin(mask: np.ndarray) -> np.ndarray:
    """Reduce strokes to 1-pixel-wide skeletons (Zhang-Suen thinning)."""
    img = np.pad(mask, 1).astype(np.uint8)
    changed = True
    while changed:
        changed = False
        for first_pass in (True, False):
            n, ne, e, se, s, sw, w, nw = ring = _neighbours(img)
            count = sum(ring)
            transitions = sum((a == 0) & (b == 1) for a, b in zip(ring, ring[1:] + ring[:1]))
            if first_pass:
                side = (n * e * s == 0) & (e * s * w == 0)
            else:
                side = (n * e * w == 0) & (n * s * w == 0)
            peel = (img[1:-1, 1:-1] == 1) & (count >= 2) & (count <= 6) & (transitions == 1) & side
            if peel.any():
                img[1:-1, 1:-1][peel] = 0
                changed = True
    return img[1:-1, 1:-1].astype(bool)
