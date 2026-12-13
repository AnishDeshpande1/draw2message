import io

import numpy as np
from PIL import Image, ImageDraw

import d2m
from d2m import subject, webapi


def encoded(img: Image.Image, fmt: str = "PNG") -> bytes:
    buf = io.BytesIO()
    img.save(buf, fmt)
    return buf.getvalue()


def drawing() -> Image.Image:
    img = Image.new("RGB", (300, 200), "white")
    ImageDraw.Draw(img).ellipse((50, 30, 250, 170), outline="black", width=6)
    return img


def test_render_matches_to_text():
    img = drawing()
    for style in d2m.STYLES:
        assert webapi.render(encoded(img), style, 32, False) == d2m.to_text(img, style, 32)


def test_model_input_is_raw_float32_tensor():
    raw = webapi.model_input(encoded(drawing(), "JPEG"))
    assert len(raw) == 4 * 3 * subject.SIZE * subject.SIZE


def test_render_applies_saliency_cutout():
    photo = Image.new("RGB", (100, 100), (90, 90, 90))  # flat grey: everything would be dithered
    pred = np.zeros((subject.SIZE, subject.SIZE), np.float32)
    pred[:, : subject.SIZE // 2] = 1.0  # model says: only the left half is the subject
    with_cut = webapi.render(encoded(photo), "braille", 32, True, pred.tobytes())
    without = webapi.render(encoded(photo), "braille", 32, True)
    # the cut-out keeps a half-width subject, cropped and scaled to the same width -> twice as tall
    assert len(with_cut.splitlines()) == 2 * len(without.splitlines())
