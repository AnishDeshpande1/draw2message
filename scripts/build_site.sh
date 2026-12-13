#!/usr/bin/env bash
# Assemble the static web version into _site/ (deployed to GitHub Pages; also servable locally):
#   index.html  the drawing page (renders with Python in the browser when not started by `d2m draw`)
#   d2m.zip     the d2m package, unpacked by Pyodide in the browser
#   model/      the photo cut-out model, checksum-verified (not stored in git)
set -euo pipefail
cd "$(dirname "$0")/.."

MODEL_URL=$(sed -n 's/^MODEL_URL = "\(.*\)"$/\1/p' d2m/subject.py)
MODEL_SHA256=$(sed -n 's/^MODEL_SHA256 = "\(.*\)"$/\1/p' d2m/subject.py)
CACHED="$HOME/.cache/draw2message/u2netp.onnx"  # where the CLI keeps it

rm -rf _site
mkdir -p _site/model
cp d2m/web/canvas.html _site/index.html
zip -qr _site/d2m.zip d2m -x '*/__pycache__/*' 'd2m/web/*'

if [ -f "$CACHED" ]; then cp "$CACHED" _site/model/u2netp.onnx; else curl -fsSL -o _site/model/u2netp.onnx "$MODEL_URL"; fi
echo "$MODEL_SHA256  _site/model/u2netp.onnx" | sha256sum -c --quiet
cat > _site/model/NOTICE.txt <<'NOTICE'
u2netp.onnx: U^2-Net (Qin et al., 2020), Apache License 2.0.
https://github.com/xuebinqin/U-2-Net (ONNX export distributed by the rembg project).
NOTICE

echo "built _site/ ($(du -sh _site | cut -f1))"
