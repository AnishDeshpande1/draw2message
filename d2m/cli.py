"""Command line: d2m draw | convert | calibrate. The only module with side effects on files/clipboard."""
import argparse
import sys
from datetime import datetime
from pathlib import Path

import pyperclip
from PIL import Image, ImageOps

from d2m import STYLES, layout, to_text

OUT_DIR = Path("out")  # relative to where d2m is run


def build_parser() -> argparse.ArgumentParser:
    """Subcommands and shared flags (--mobile/--laptop/--width, --style, -o, --copy)."""
    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument("--style", choices=STYLES, default="braille")
    shared.add_argument("--copy", action="store_true", help="also copy the result to the clipboard")

    art = argparse.ArgumentParser(add_help=False)  # flags for commands that produce art
    size = art.add_mutually_exclusive_group()
    size.add_argument("--mobile", dest="device", action="store_const", const="mobile",
                      help=f"phone width ({layout.PRESETS['mobile']} cols)")
    size.add_argument("--laptop", dest="device", action="store_const", const="laptop",
                      help=f"laptop width ({layout.PRESETS['laptop']} cols, default)")
    size.add_argument("--width", type=int, metavar="N", help="exact width in characters")
    art.add_argument("-o", "--output", type=Path, help=f"output .txt (default: {OUT_DIR}/...)")

    parser = argparse.ArgumentParser(prog="d2m", description="Turn drawings into text art for chat apps.")
    sub = parser.add_subparsers(dest="command", required=True)
    draw = sub.add_parser("draw", parents=[shared, art], help="draw on a canvas in your browser")
    draw.add_argument("--no-browser", action="store_true", help="only print the canvas URL")
    convert = sub.add_parser("convert", parents=[shared, art], help="convert an image file")
    convert.add_argument("image", type=Path)
    convert.add_argument("--threshold", type=int, default=128, help="0-255; darker pixels are ink")
    convert.add_argument("--invert", action="store_true", help="light drawing on dark background")
    convert.add_argument("--photo", action="store_true",
                         help="photo mode: cut out the subject, then shade (braille) or trace edges (lines)")
    convert.add_argument("--no-cutout", action="store_true", help="with --photo: keep the background")
    calibrate = sub.add_parser("calibrate", parents=[shared],
                               help="print a width ruler to paste into the chat app")
    calibrate.add_argument("--width", type=int, default=80, metavar="N", help="widest ruler line (default 80)")
    return parser


def resolve_cols(args: argparse.Namespace) -> int:
    """Column count from --width or the device preset (laptop by default)."""
    return args.width or layout.PRESETS[args.device or "laptop"]


def load_image(args: argparse.Namespace) -> Image.Image:
    """Open the image upright (phones store rotation in EXIF); with --photo, cut out the subject."""
    img = ImageOps.exif_transpose(Image.open(args.image))
    if args.photo and not args.no_cutout:
        from d2m import subject  # optional dependency, only needed for photos
        img = subject.cutout(img)
    return img


def emit(text: str, path: Path | None, copy: bool) -> None:
    """Print text; optionally save it to `path` and copy it to the clipboard."""
    print(text)
    if path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text + "\n", encoding="utf-8")
        print(f"saved {path}", file=sys.stderr)
    if copy:
        try:
            pyperclip.copy(text)
            print("copied to clipboard", file=sys.stderr)
        except (pyperclip.PyperclipException, OSError) as err:
            print(f"clipboard unavailable: {err}", file=sys.stderr)


def calibrate(args: argparse.Namespace) -> str:
    """Ruler in the style's own glyph and framing, since braille and monospace widths differ."""
    if args.style == "braille":
        return layout.ruler(args.width, glyph="⣿")
    return layout.fence(layout.ruler(args.width))


def main(argv: list[str] | None = None) -> int:
    """Entry point; returns the process exit code."""
    args = build_parser().parse_args(argv)
    if args.command == "calibrate":
        emit(calibrate(args), None, args.copy)
        return 0

    if args.command == "convert":
        try:
            img = load_image(args)
        except RuntimeError as err:
            print(f"error: {err}", file=sys.stderr)
            return 1
        text = to_text(img, args.style, resolve_cols(args), args.threshold, args.invert, args.photo)
        path = args.output or OUT_DIR / f"{args.image.stem}.txt"
    else:
        from d2m import server  # only the draw command needs the web server
        drawing = server.serve(args.style, resolve_cols(args), open_browser=not args.no_browser)
        if drawing is None:
            return 1
        img, style, cols, photo = drawing
        text = to_text(img, style, cols, photo=photo)
        path = args.output or OUT_DIR / f"drawing-{datetime.now():%Y%m%d-%H%M%S}.txt"
        path.parent.mkdir(parents=True, exist_ok=True)
        img.save(path.with_suffix(".png"))  # keep the source so it can be re-rendered later

    if not text:
        print("nothing drawn: no ink found", file=sys.stderr)
        return 1
    emit(text, path, args.copy)
    return 0
