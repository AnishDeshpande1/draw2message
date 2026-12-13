from d2m import layout


def test_grid_rows_keeps_aspect_ratio():
    # square image, 2:1 cells -> half as many rows as columns
    assert layout.grid_rows(100, 100, 40) == 20
    assert layout.grid_rows(100, 200, 40) == 40
    assert layout.grid_rows(1000, 1, 10) == 1  # never zero rows


def test_mask_size_uses_cell_pixels():
    assert layout.mask_size(10, 5, "braille") == (20, 20)
    assert layout.mask_size(10, 5, "lines") == (60, 60)


def test_trim_removes_blank_border():
    rows = ["      ", "   /\\  ", "  /  \\ ", "      "]
    assert layout.trim(rows) == [" /\\", "/  \\"]


def test_trim_all_blank_is_empty():
    assert layout.trim(["   ", ""]) == []


def test_trim_custom_blank():
    b = "⠀"
    assert layout.trim([b * 3, b + "⣿" + b]) == [b * 3, b + "⣿" + b]  # default blank is space
    assert layout.trim([b * 3, b + "⣿" + b], blank=b) == ["⣿"]


def test_fence_wraps_in_backticks():
    assert layout.fence("a\nb") == "```\na\nb\n```"


def test_ruler_lines_end_with_their_width():
    lines = layout.ruler(20).splitlines()
    assert lines[0] == "##### 5"
    assert lines[-1] == "#" * 20 + " 20"


def test_grid_size_caps_tall_subjects():
    assert layout.grid_size(100, 100, 32) == (32, 16)            # fits: unchanged
    cols, rows = layout.grid_size(200, 1600, 32)                 # 1:8 tree trunk
    assert rows == 64 and cols == 16                             # capped at 2 x 32 rows, narrower
