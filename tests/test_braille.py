import numpy as np

from d2m import braille


def test_empty_block_is_blank():
    assert braille.cell_char(np.zeros((4, 2), bool)) == braille.BLANK


def test_full_block_is_all_dots():
    assert braille.cell_char(np.ones((4, 2), bool)) == "⣿"


def test_single_dots_follow_unicode_layout():
    top_left = np.zeros((4, 2), bool)
    top_left[0, 0] = True
    bottom_right = np.zeros((4, 2), bool)
    bottom_right[3, 1] = True
    assert braille.cell_char(top_left) == "⠁"
    assert braille.cell_char(bottom_right) == "⢀"


def test_render_shape_matches_mask():
    mask = np.zeros((8, 6), bool)
    mask[:4, :2] = True  # fill the top-left character
    rows = braille.render(mask)
    assert rows == ["⣿" + braille.BLANK * 2, braille.BLANK * 3]


def test_render_agrees_with_cell_char():
    rng = np.random.default_rng(0)
    mask = rng.random((12, 10)) > 0.5
    rows = braille.render(mask)
    for r in range(3):
        for c in range(5):
            assert rows[r][c] == braille.cell_char(mask[r * 4:r * 4 + 4, c * 2:c * 2 + 2])
