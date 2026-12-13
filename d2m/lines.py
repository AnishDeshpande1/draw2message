"""Mask -> structural line art using | / \\ _ - (strokes follow the drawing's direction)."""
import numpy as np

# Fraction of a cell's pixels that must be ink to draw anything. A 1px stroke crossing a
# 6x12 cell has >= 6 pixels (8%); 7% keeps those and drops strokes that only clip a corner.
MIN_INK = 0.07
GLYPHS = "-/|\\"  # by direction: 0, 45, 90, 135 degrees (in character-cell units)


def stroke_angle(ys: np.ndarray, xs: np.ndarray, aspect: float) -> float | None:
    """Dominant stroke direction in degrees [0, 180), in character-cell units; None if no clear direction.

    `aspect` is cell height / width: dividing ys by it makes the cell square, so 45 degrees
    means corner-to-corner of the character, which is what '/' and '\\' actually draw.
    """
    if xs.size < 2:
        return None
    cov = np.cov(xs, ys / aspect)
    evals, evecs = np.linalg.eigh(cov)
    if evals[1] <= 0 or evals[0] / evals[1] > 0.5:  # ink is a blob, not a line
        return None
    dx, dy = evecs[:, 1]
    return float(np.degrees(np.arctan2(-dy, dx)) % 180)  # -dy: image y grows downward


def angle_char(angle: float | None, ink_y: float) -> str:
    """Pick the glyph for a direction; ink_y (0=top, 1=bottom) chooses between '-' and '_'."""
    if angle is None:
        return "*"
    glyph = GLYPHS[round(angle / 45) % 4]
    return "_" if glyph == "-" and ink_y > 0.6 else glyph


def render(mask: np.ndarray, cell: tuple[int, int]) -> list[str]:
    """Render a thinned mask into rows of line characters; `cell` is (w, h) pixels per character."""
    cw, ch = cell
    rows, cols = mask.shape[0] // ch, mask.shape[1] // cw
    out = []
    for r in range(rows):
        line = []
        for c in range(cols):
            core = mask[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw]
            if core.mean() < MIN_INK:
                line.append(" ")
                continue
            # look half a cell beyond the edges so short stroke pieces get a stable direction
            y0, x0 = max(0, r * ch - ch // 2), max(0, c * cw - cw // 2)
            ys, xs = np.nonzero(mask[y0:(r + 1) * ch + ch // 2, x0:(c + 1) * cw + cw // 2])
            ink_y = np.nonzero(core)[0].mean() / ch
            line.append(angle_char(stroke_angle(ys, xs, ch / cw), ink_y))
        out.append("".join(line))
    return out
