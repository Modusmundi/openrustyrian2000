#!/bin/bash
# usage: shots2png.sh OUTDIR... -- convert OUTDIR/shots/*.ppm to PNG (macOS sips)
for d in "$@"; do for f in "$d"/shots/*.ppm; do [ -e "$f" ] && sips -s format png "$f" --out "${f%.ppm}.png" >/dev/null 2>&1 && rm "$f"; done; done
