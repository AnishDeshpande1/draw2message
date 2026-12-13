"""Local web server for the drawing canvas. Binds to 127.0.0.1 only."""
import base64
import io
import json
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlencode, urlparse

from PIL import Image

from d2m import STYLES, layout, to_text

PAGE = Path(__file__).parent / "web" / "canvas.html"
MAX_BODY = 20 * 1024 * 1024  # bytes; a full-canvas PNG is well under this
Drawing = tuple[Image.Image, str, int]  # (image, style, cols)


def decode_png(data_url: str) -> Image.Image:
    """Decode a 'data:image/png;base64,...' URL from the canvas."""
    payload = data_url.partition(",")[2]  # empty if malformed -> Image.open raises OSError
    return Image.open(io.BytesIO(base64.b64decode(payload)))


def parse_drawing(body: bytes) -> Drawing:
    """Validate a POST body {png, style, cols}; raises ValueError/KeyError on bad input."""
    data = json.loads(body)
    style, cols = data["style"], int(data["cols"])
    if style not in STYLES or not 1 <= cols <= 500:
        raise ValueError("bad style or cols")
    return decode_png(data["png"]), style, cols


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
            drawing = parse_drawing(self.rfile.read(length))
        except (ValueError, KeyError, OSError):
            return self.send_error(400)
        if self.path == "/done":
            self.server.drawing = drawing
        self._reply(to_text(*drawing).encode(), "text/plain; charset=utf-8")

    def _reply(self, body: bytes, content_type: str) -> None:
        self.send_response(200)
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
    query = urlencode({"style": style, "cols": cols, **layout.PRESETS})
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
