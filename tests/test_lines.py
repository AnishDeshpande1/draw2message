import numpy as np
from PIL import Image, ImageDraw

from d2m import lines

CELL = (6, 12)


def draw(points, size=(60, 120)):
    """Thin (1px) polyline on a blank mask; size is (w, h) = 10x10 cells."""
    img = Image.new("1", size, 0)
    ImageDraw.Draw(img).line(points, fill=1, width=1)
    return np.asarray(img, dtype=bool)


def middle(rows):
    return rows[len(rows) // 2][len(rows[0]) // 2]


def test_vertical_stroke_is_pipe():
    assert middle(lines.render(draw([(33, 0), (33, 119)]), CELL)) == "|"


def test_diagonals_map_to_slashes():
    # corner to corner of the whole grid = corner to corner of every cell: one glyph per row
    for points, glyph in (([(0, 119), (59, 0)], "/"), ([(0, 0), (59, 119)], "\\")):
        rows = lines.render(draw(points), CELL)
        assert [r.strip() for r in rows] == [glyph] * 10


def test_horizontal_stroke_position_picks_dash_or_underscore():
    assert middle(lines.render(draw([(0, 65), (59, 65)]), CELL)) == "-"   # mid-cell
    assert middle(lines.render(draw([(0, 70), (59, 70)]), CELL)) == "_"   # low in cell


def test_empty_cell_is_space():
    assert lines.render(np.zeros((24, 12), bool), CELL) == ["  ", "  "]


def test_blob_has_no_direction():
    ys, xs = np.nonzero(np.ones((12, 6)))  # one full cell: square in cell units
    assert lines.stroke_angle(ys, xs, 2.0) is None
    assert lines.angle_char(None, 0.5) == "*"
