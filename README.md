# draw2message

Draw something, get text art you can paste into WhatsApp.

## Install

```sh
uv venv .venv && source .venv/bin/activate
uv pip install -e ".[dev]"
```

## Usage

```sh
d2m draw                         # open a canvas in your browser
d2m convert drawing.png --copy   # convert an image, copy to clipboard
d2m calibrate --copy             # ruler to find your device's line width
```

Flags: `--mobile` / `--laptop` (default) / `--width N`, `--style braille|lines`, `-o out.txt`, `--copy`.

Results are saved to `./out/` (`d2m draw` also saves the drawing as a `.png`, so you can re-render it with `d2m convert`).

## Photos

```sh
uv pip install -e ".[photo]"                       # adds onnxruntime (~85 MB)
d2m convert photo.jpg --photo                      # cut out the subject, shade it in braille
d2m convert photo.jpg --photo --style lines        # trace its outline instead
d2m convert photo.jpg --photo --no-cutout          # keep the background
```

The subject cut-out uses the U²-Net-p model (Apache-2.0, 4.6 MB), downloaded on first use to
`~/.cache/draw2message/` and checked against a pinned SHA-256. Tall subjects are narrowed so
the art is at most twice as many rows as columns.

## Web version

Live at **https://anishdeshpande1.github.io/draw2message/**. The same page as `d2m draw`, but the
converter (this repo's Python, via [Pyodide](https://pyodide.org)) and the photo cut-out model
(via onnxruntime-web) run in your browser: nothing is uploaded, and it works on a phone.
The first visit downloads ~20 MB; after that it's cached.

Try it locally (it needs a web server; opening the file directly won't work):

```sh
bash scripts/build_site.sh            # assembles _site/: page, d2m.zip, model
python3 -m http.server -d _site 8000  # then open http://localhost:8000
```

Every push to `main` runs the tests and redeploys (`.github/workflows/pages.yml`).

## Calibrating width

Chat apps wrap long lines, which breaks the picture. To find your device's limit:

1. `d2m calibrate --copy` (Braille) or `d2m calibrate --style lines --copy` (lines).
2. Paste it into WhatsApp's "Message yourself" chat on each device.
3. The widest line that doesn't wrap is that device's width; use it with `--width N`,
   or update `PRESETS` in `d2m/layout.py`.
