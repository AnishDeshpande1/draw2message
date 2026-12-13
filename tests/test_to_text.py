from PIL import Image, ImageDraw

import d2m


def smiley() -> Image.Image:
    img = Image.new("RGB", (400, 400), "white")
    d = ImageDraw.Draw(img)
    d.ellipse((50, 50, 350, 350), outline="black", width=8)
    d.arc((120, 120, 280, 280), 30, 150, fill="black", width=8)
    return img


def test_blank_canvas_gives_empty_message():
    assert d2m.to_text(Image.new("RGB", (100, 100), "white")) == ""


def test_braille_respects_width_and_is_unfenced():
    text = d2m.to_text(smiley(), "braille", cols=32)
    rows = text.splitlines()
    assert max(map(len, rows)) <= 32
    assert not text.startswith("```")


def test_lines_respects_width_and_is_fenced():
    text = d2m.to_text(smiley(), "lines", cols=32)
    rows = text.splitlines()
    assert rows[0] == rows[-1] == "```"
    assert max(map(len, rows[1:-1])) <= 32
    assert set("".join(rows[1:-1])) <= set(" -_/|\\*")
