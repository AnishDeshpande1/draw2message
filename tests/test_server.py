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
        return err.code, ""
    finally:
        t.join()


def test_get_serves_canvas(httpd):
    status, body = request(httpd, "/?style=braille&cols=32")
    assert status == 200 and "<canvas" in body


def test_render_returns_text_without_finishing(httpd):
    status, text = request(httpd, "/render", {"png": png_data_url(), "style": "lines", "cols": 20})
    assert status == 200 and "\\" in text
    assert httpd.drawing is None


def test_done_stores_drawing(httpd):
    request(httpd, "/done", {"png": png_data_url(), "style": "braille", "cols": 20})
    img, style, cols = httpd.drawing
    assert (img.size, style, cols) == ((200, 200), "braille", 20)


@pytest.mark.parametrize("body", [{"png": "x", "style": "braille", "cols": 20},
                                  {"png": png_data_url(), "style": "nope", "cols": 20},
                                  {"png": png_data_url(), "style": "braille", "cols": 0}])
def test_bad_input_is_400(httpd, body):
    assert request(httpd, "/render", body)[0] == 400


def test_unknown_path_is_404(httpd):
    assert request(httpd, "/nope")[0] == 404
