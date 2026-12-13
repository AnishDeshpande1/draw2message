"""draw2message: turn drawings into text art for chat apps."""
from PIL import Image

from d2m import braille, layout, lines, preprocess

STYLES = ("braille", "lines")
COVERAGE = {"braille": 0.15, "lines": 0.3}  # ink fraction that makes a fitted pixel count as ink


def to_text(img: Image.Image, style: str = "braille", cols: int = layout.PRESETS["laptop"],
            threshold: int = 128, invert: bool = False) -> str:
    """Convert an image to a paste-ready message ("" if there is no ink).

    Pipeline: ink mask -> crop -> fit to grid -> (thin, for lines) -> render -> format.
    """
    mask = preprocess.crop_to_ink(preprocess.to_ink(img, threshold, invert))
    if not mask.any():
        return ""
    rows = layout.grid_rows(mask.shape[1], mask.shape[0], cols)
    mask = preprocess.fit(mask, layout.mask_size(cols, rows, style), COVERAGE[style])
    if style == "braille":
        return "\n".join(layout.trim(braille.render(mask), blank=braille.BLANK))
    art = layout.trim(lines.render(preprocess.thin(mask), layout.CELL_PX["lines"]))
    return layout.fence("\n".join(art)) if art else ""
