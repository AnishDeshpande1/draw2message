"""Grid sizing and message formatting. All functions are pure."""

PRESETS = {"mobile": 16, "laptop": 32}  # columns; calibrated for braille in WhatsApp (lines style unverified)
CHAR_ASPECT = 2.0                       # monospace cell height / width
CELL_PX = {"braille": (2, 4), "lines": (6, 12)}  # mask pixels per character (w, h)


MAX_ROWS_PER_COL = 2  # tallest art allowed: rows <= 2 x cols (tall subjects shrink in width instead)


def grid_rows(width: int, height: int, cols: int) -> int:
    """Number of text rows that keeps the image's aspect ratio at `cols` columns."""
    return max(1, round(cols * height / width / CHAR_ASPECT))


def grid_size(width: int, height: int, cols: int) -> tuple[int, int]:
    """(cols, rows) that keep the aspect ratio and fit within cols x (MAX_ROWS_PER_COL * cols)."""
    max_rows = MAX_ROWS_PER_COL * cols
    rows = grid_rows(width, height, cols)
    if rows <= max_rows:
        return cols, rows
    return max(1, round(max_rows * CHAR_ASPECT * width / height)), max_rows


def mask_size(cols: int, rows: int, style: str) -> tuple[int, int]:
    """Pixel size (w, h) a mask must be fitted to before rendering in `style`."""
    cw, ch = CELL_PX[style]
    return cols * cw, rows * ch


def trim(rows: list[str], blank: str = " ") -> list[str]:
    """Drop empty rows at top/bottom, common left padding, and trailing blanks."""
    rows = [r.rstrip(blank) for r in rows]
    filled = [i for i, r in enumerate(rows) if r]
    if not filled:
        return []
    rows = rows[filled[0]:filled[-1] + 1]
    indent = min(len(r) - len(r.lstrip(blank)) for r in rows if r)
    return [r[indent:] for r in rows]


def fence(text: str) -> str:
    """Wrap text in ``` so WhatsApp renders it monospace."""
    return f"```\n{text}\n```"


def ruler(cols: int, glyph: str = "#", step: int = 5) -> str:
    """Calibration lines of growing width, each labelled with its width.

    The widest line that doesn't wrap in the chat app is that device's column limit.
    """
    return "\n".join(f"{glyph * w} {w}" for w in range(step, cols + 1, step))
