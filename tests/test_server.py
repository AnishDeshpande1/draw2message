import base64
import io
import json
import threading
import urllib.error
import urllib.request
from http.server import HTTPServer

import pytest
from PIL import Image, ImageDraw

from d2m import server


def png_data_url() -> str:
    img = Image.new("RGB", (200, 200), "white")
    ImageDraw.Draw(img).line((20, 20, 180, 180), fill="black", width=6)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


@pytest.fixture
def httpd():
    server.load.cache_clear()  # tests swap subject.cutout; don't reuse another test's result
    srv = HTTPServer(("127.0.0.1", 0), server.Handler)
    srv.drawing = None
    yield srv
    srv.server_close()


def request(srv, path, body=None):
    """Send one request, letting the server handle it in a background thread."""
    t = threading.Thread(target=srv.handle_request)
    t.start()
    data = json.dumps(body).encode() if body is not None else None
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{srv.server_port}{path}", data) as res:
            return res.status, res.read().decode()
    except urllib.error.HTTPError as err:
        return err.code, err.read().decode()
    finally:
        t.join()


def test_get_serves_canvas(httpd):
    status, body = request(httpd, "/?style=braille&cols=32")
    assert status == 200 and "<canvas" in body


def test_render_returns_text_without_finishing(httpd):
    status, text = request(httpd, "/render", {"image": png_data_url(), "style": "lines", "cols": 20})
    assert status == 200 and "\\" in text
    assert httpd.drawing is None


def test_done_stores_drawing(httpd):
    request(httpd, "/done", {"image": png_data_url(), "style": "braille", "cols": 20})
    img, style, cols, photo = httpd.drawing
    assert (img.size, style, cols, photo) == ((200, 200), "braille", 20, False)


@pytest.mark.parametrize("body", [{"image": "x", "style": "braille", "cols": 20},
                                  {"image": png_data_url(), "style": "nope", "cols": 20},
                                  {"image": png_data_url(), "style": "braille", "cols": 0}])
def test_bad_input_is_400(httpd, body):
    assert request(httpd, "/render", body)[0] == 400


def test_unknown_path_is_404(httpd):
    assert request(httpd, "/nope")[0] == 404


def photo_body(**extra):
    return {"image": png_data_url(), "style": "braille", "cols": 16, "photo": True, **extra}


def test_photo_without_cutout_renders(httpd):
    status, text = request(httpd, "/render", photo_body(cutout=False))
    assert status == 200 and text


def test_photo_cutout_runs_once_per_photo(httpd, monkeypatch):
    from d2m import subject
    calls = []
    monkeypatch.setattr(subject, "cutout", lambda img: calls.append(1) or img.convert("RGBA"))
    for cols in (16, 20, 32):  # width changes re-render the same photo
        assert request(httpd, "/render", photo_body(cols=cols))[0] == 200
    assert len(calls) == 1


def test_photo_cutout_error_reaches_the_page(httpd, monkeypatch):
    from d2m import subject

    def fail(img):
        raise RuntimeError('photo cut-out needs: pip install "draw2message[photo]"')
    monkeypatch.setattr(subject, "cutout", fail)
    status, text = request(httpd, "/render", photo_body())
    assert status == 422 and "draw2message[photo]" in text


def test_done_with_photo_hands_back_photo_flag(httpd):
    request(httpd, "/done", photo_body(cutout=False))
    assert httpd.drawing[3] is True
