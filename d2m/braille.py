"""Mask -> braille rows. Each character encodes a 2x4 block of dots (U+2800..U+28FF)."""
import numpy as np

BLANK = "⠀"
# Bit value of each dot in a 4x2 block (row, col), per the Unicode braille layout:
#   1 8
#   2 16
#   4 32
#   64 128
DOT_WEIGHTS = np.array([[0x01, 0x08],
                        [0x02, 0x10],
                        [0x04, 0x20],
                        [0x40, 0x80]])


def cell_char(block: np.ndarray) -> str:
    """Braille character for one 4x2 boolean block."""
    return chr(0x2800 + int((block * DOT_WEIGHTS).sum()))


def render(mask: np.ndarray) -> list[str]:
    """Render a mask whose shape is a multiple of (4, 2) into rows of braille characters."""
    h, w = mask.shape
    blocks = mask.reshape(h // 4, 4, w // 2, 2).transpose(0, 2, 1, 3)  # (rows, cols, 4, 2)
    codes = 0x2800 + (blocks * DOT_WEIGHTS).sum(axis=(2, 3))
    return ["".join(map(chr, row)) for row in codes]
