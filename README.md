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

## Calibrating width

Chat apps wrap long lines, which breaks the picture. To find your device's limit:

1. `d2m calibrate --copy` (Braille) or `d2m calibrate --style lines --copy` (lines).
2. Paste it into WhatsApp's "Message yourself" chat on each device.
3. The widest line that doesn't wrap is that device's width; use it with `--width N`,
   or update `PRESETS` in `d2m/layout.py`.
