"""Image -> boolean ink mask (True = ink). All functions are pure."""
import numpy as np
from PIL import Image, ImageFilter


def to_gray(img: Image.Image) -> np.ndarray:
    """Flatten transparency onto white and convert to 8-bit grayscale."""
    rgba = img.convert("RGBA")
    flat = Image.alpha_composite(Image.new("RGBA", rgba.size, "white"), rgba)
    return np.asarray(flat.convert("L"))


def to_ink(img: Image.Image, threshold: int = 128, invert: bool = False) -> np.ndarray:
    """Pixels darker than threshold (lighter, if invert) count as ink."""
    gray = to_gray(img)
    return gray >= threshold if invert else gray < threshold


def crop_to_alpha(img: Image.Image, opaque: int = 128) -> Image.Image:
    """Crop to the box of pixels at least `opaque` alpha (a cut-out subject); no alpha -> unchanged."""
    if "A" not in img.getbands():
        return img
    ys, xs = np.nonzero(np.asarray(img.getchannel("A")) >= opaque)
    if ys.size == 0:
        return img
    return img.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))


def resize_gray(gray: np.ndarray, size: tuple[int, int]) -> np.ndarray:
    """Resize a grayscale array to (width, height) with Lanczos filtering."""
    return np.asarray(Image.fromarray(gray).resize(size, Image.Resampling.LANCZOS))


def subject_pixels(img: Image.Image, opaque: int = 128) -> np.ndarray:
    """Pixels belonging to the subject: alpha >= `opaque`, or every pixel if there is no alpha."""
    if "A" not in img.getbands():
        return np.ones((img.height, img.width), bool)
    return np.asarray(img.getchannel("A")) >= opaque


def stretch(gray: np.ndarray, subject: np.ndarray) -> np.ndarray:
    """Stretch the subject's tones to the full 0-255 range (2nd-98th percentile); background -> white."""
    if not subject.any():
        return gray
    lo, hi = np.percentile(gray[subject], (2, 98))
    out = np.clip((gray.astype(np.float32) - lo) * 255 / max(hi - lo, 1), 0, 255)
    return np.where(subject, out, 255).astype(np.uint8)


def dither(gray: np.ndarray) -> np.ndarray:
    """Floyd-Steinberg dither: tones become dot density; dark dots are ink."""
    return np.asarray(Image.fromarray(gray).convert("1")) == 0


def edges(gray: np.ndarray, strength: float = 0.35, blur: float = 1.5) -> np.ndarray:
    """Sobel edges at least `strength` x the strongest edge, after a Gaussian blur that hides fine texture."""
    gray = np.asarray(Image.fromarray(gray).filter(ImageFilter.GaussianBlur(blur))) if blur else gray
    g = np.pad(gray.astype(np.float32), 1, mode="edge")
    gx = (g[:-2, 2:] + 2 * g[1:-1, 2:] + g[2:, 2:]) - (g[:-2, :-2] + 2 * g[1:-1, :-2] + g[2:, :-2])
    gy = (g[2:, :-2] + 2 * g[2:, 1:-1] + g[2:, 2:]) - (g[:-2, :-2] + 2 * g[:-2, 1:-1] + g[:-2, 2:])
    mag = np.hypot(gx, gy)
    return mag >= strength * mag.max() if mag.max() > 0 else np.zeros(gray.shape, bool)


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
