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


def test_to_gray_flattens_transparency_to_white():
    img = Image.new("RGBA", (2, 1), (0, 0, 0, 0))
    img.putpixel((1, 0), (0, 0, 0, 255))
    assert preprocess.to_gray(img).tolist() == [[255, 0]]


def test_crop_to_alpha_and_subject_pixels():
    img = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
    img.paste((0, 0, 0, 255), (2, 3, 5, 9))  # opaque box 3 wide, 6 tall
    assert preprocess.crop_to_alpha(img).size == (3, 6)
    assert preprocess.subject_pixels(img).sum() == 18
    rgb = Image.new("RGB", (4, 4))
    assert preprocess.crop_to_alpha(rgb) is rgb
    assert preprocess.subject_pixels(rgb).all()


def test_stretch_uses_subject_range_and_whitens_background():
    gray = np.array([[100, 150, 0]], np.uint8)
    subject = np.array([[True, True, False]])
    out = preprocess.stretch(gray, subject)
    assert out[0, 0] < 10 and out[0, 1] > 245 and out[0, 2] == 255


def test_dither_turns_tone_into_dot_density():
    for tone, expected in ((0, 1.0), (128, 0.5), (255, 0.0)):
        density = preprocess.dither(np.full((40, 40), tone, np.uint8)).mean()
        assert abs(density - expected) < 0.05


def test_edges_find_a_step_and_ignore_flat_areas():
    gray = np.full((20, 20), 255, np.uint8)
    gray[:, 10:] = 0
    found = preprocess.edges(gray, blur=0)
    assert found[:, 9:11].all() and not found[:, :7].any() and not found[:, 13:].any()
    assert not preprocess.edges(np.full((5, 5), 7, np.uint8)).any()
