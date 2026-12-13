import numpy as np
from PIL import Image, ImageDraw

from d2m import preprocess


def test_to_ink_dark_on_light():
    img = Image.new("L", (4, 1))
    img.putdata([0, 100, 200, 255])
    assert preprocess.to_ink(img).tolist() == [[True, True, False, False]]
    assert preprocess.to_ink(img, invert=True).tolist() == [[False, False, True, True]]


def test_to_ink_transparent_is_background():
    img = Image.new("RGBA", (2, 2), (0, 0, 0, 0))  # fully transparent black
    assert not preprocess.to_ink(img).any()


def test_crop_to_ink():
    mask = np.zeros((10, 10), bool)
    mask[2:4, 3:7] = True
    assert preprocess.crop_to_ink(mask).shape == (2, 4)
    empty = np.zeros((5, 5), bool)
    assert preprocess.crop_to_ink(empty).shape == (5, 5)


def test_fit_coverage_threshold():
    mask = np.zeros((4, 4), bool)
    mask[0, 0] = True  # 1/4 of the top-left 2x2 block
    assert preprocess.fit(mask, (2, 2), coverage=0.25)[0, 0]
    assert not preprocess.fit(mask, (2, 2), coverage=0.5)[0, 0]


def test_thin_makes_strokes_one_pixel_wide():
    img = Image.new("L", (50, 50), 0)
    ImageDraw.Draw(img).line((25, 5, 25, 45), fill=255, width=9)
    skeleton = preprocess.thin(np.asarray(img) > 0)
    assert skeleton.sum(axis=1).max() == 1  # at most one ink pixel per row
