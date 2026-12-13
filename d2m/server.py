"""Local web server for the drawing canvas. Binds to 127.0.0.1 only."""
import base64
import io
import json
import sys
import webbrowser
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import NamedTuple
from urllib.parse import urlencode, urlparse

from PIL import Image

from d2m import STYLES, layout, to_text

PAGE = Path(__file__).parent / "web" / "canvas.html"
MAX_BODY = 20 * 1024 * 1024  # bytes; the page sends photos downscaled to <= 1600 px, well under this


class Request(NamedTuple):
    image: str      # data URL of the canvas (drawing) or an uploaded photo
    style: str
    cols: int
    photo: bool     # render tones (dither/edges) instead of strokes
    cutout: bool    # photo only: remove the background first


Drawing = tuple[Image.Image, str, int, bool]  # (image, style, cols, photo), handed back to the CLI


def decode_image(data_url: str) -> Image.Image:
    """Decode a 'data:image/...;base64,...' URL from the page."""
    payload = data_url.partition(",")[2]  # empty if malformed -> Image.open raises OSError
    return Image.open(io.BytesIO(base64.b64decode(payload)))


def parse_request(body: bytes) -> Request:
    """Validate a POST body {image, style, cols, photo?, cutout?}; raises ValueError/KeyError/TypeError."""
    data = json.loads(body)
    req = Request(data["image"], data["style"], int(data["cols"]),
                  bool(data.get("photo")), bool(data.get("cutout", True)))
    if not isinstance(req.image, str) or req.style not in STYLES or not 1 <= req.cols <= 500:
        raise ValueError("bad image, style or cols")
    return req


@lru_cache(maxsize=4)
def load(data_url: str, cutout: bool) -> Image.Image:
    """Decode the image and, if asked, cut out its subject. Cached so width/style changes skip the model."""
    img = decode_image(data_url)
    img.load()
    if cutout:
        from d2m import subject  # optional dependency, only needed for photos
        img = subject.cutout(img)
    return img


class Handler(BaseHTTPRequestHandler):
    """GET / -> canvas page; POST /render -> preview text; POST /done -> final text, then stop."""

    def do_GET(self) -> None:
        if urlparse(self.path).path != "/":
            return self.send_error(404)
        self._reply(PAGE.read_bytes(), "text/html; charset=utf-8")

    def do_POST(self) -> None:
        if self.path not in ("/render", "/done"):
            return self.send_error(404)
        length = int(self.headers.get("Content-Length", 0))
        if not 0 < length <= MAX_BODY:
            return self.send_error(413)
        try:
            req = parse_request(self.rfile.read(length))
            img = load(req.image, req.photo and req.cutout)
        except (ValueError, KeyError, TypeError, OSError):
            return self.send_error(400)
        except RuntimeError as err:  # photo extra missing or model download failed: tell the page why
            return self._reply(str(err).encode(), "text/plain; charset=utf-8", status=422)
        if self.path == "/done":
            self.server.drawing = (img, req.style, req.cols, req.photo)
        self._reply(to_text(img, req.style, req.cols, photo=req.photo).encode(), "text/plain; charset=utf-8")

    def _reply(self, body: bytes, content_type: str, status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args) -> None:
        """Silence per-request logging; the terminal is for the result."""


def serve(style: str, cols: int, open_browser: bool = True) -> Drawing | None:
    """Run the canvas until the user clicks Done; return the drawing (None if cancelled with Ctrl+C)."""
    httpd = HTTPServer(("127.0.0.1", 0), Handler)  # port 0: let the OS pick a free port
    httpd.drawing = None
    query = urlencode({"local": 1, "style": style, "cols": cols, **layout.PRESETS})  # local: render here
    url = f"http://127.0.0.1:{httpd.server_port}/?{query}"
    print(f"canvas: {url}\n(click Done in the page when finished, Ctrl+C to cancel)", file=sys.stderr)
    if open_browser:
        webbrowser.open(url)
    try:
        while httpd.drawing is None:
            httpd.handle_request()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
    return httpd.drawing
