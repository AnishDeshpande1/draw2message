import numpy as np
import pytest
from PIL import Image, ImageDraw

from d2m import subject


def test_to_input_shape_and_normalisation():
    x = subject.to_input(Image.new("RGB", (640, 480), "white"))
    assert x.shape == (1, 3, 320, 320) and x.dtype == np.float32
    expected = (1 - subject.MEAN) / subject.STD  # white -> 1.0 before normalising
    assert np.allclose(x[0, :, 0, 0], expected)


def test_to_alpha_scales_to_photo_size_and_full_range():
    pred = np.linspace(0.2, 0.6, 320 * 320, dtype=np.float32).reshape(320, 320)
    alpha = subject.to_alpha(pred, (100, 50))
    assert alpha.size == (100, 50)
    assert alpha.getextrema()[0] < 5 and alpha.getextrema()[1] > 250


@pytest.mark.skipif(not subject.MODEL_PATH.exists(), reason="model not downloaded")
def test_cutout_keeps_subject_drops_background():
    pytest.importorskip("onnxruntime")
    img = Image.new("RGB", (400, 400), (200, 220, 240))
    ImageDraw.Draw(img).ellipse((120, 120, 280, 280), fill=(180, 30, 30))  # red disc on pale sky
    alpha = np.asarray(subject.cutout(img).getchannel("A"))
    assert alpha[200, 200] > alpha[20, 20]
