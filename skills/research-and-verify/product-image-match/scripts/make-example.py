#!/usr/bin/env python3
"""Create a local gallery with synthetic images and a shifted cover."""

import sys
from pathlib import Path

from PIL import Image, ImageDraw

target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("demo")
target.mkdir()
originals = target / "originals"
originals.mkdir()

first = Image.new("RGB", (240, 240), "#202d56")
draw = ImageDraw.Draw(first)
draw.rectangle((8, 24, 94, 210), fill="#ffe38d")
draw.ellipse((118, 36, 222, 164), fill="#92dfff")
first.save(originals / "01.png")

second = Image.new("RGB", (240, 240), "#faf2d0")
draw = ImageDraw.Draw(second)
draw.polygon([(32, 215), (149, 18), (210, 192)], fill="#263e30")
second.save(originals / "02.png")

cover = Image.new("RGB", (240, 240), "#183530")
ImageDraw.Draw(cover).rectangle((130, 12, 225, 232), fill="#edbada")
cover.save(target / "cover.png")
(target / "index.html").write_text(
    '<!doctype html><meta charset="utf-8"><title>Test gallery</title>'
    '<main id="gallery"><img src="cover.png" alt="New cover">'
    '<img src="originals/01.png" alt="First original">'
    '<img src="originals/02.png" alt="Second original"></main>',
    encoding="utf-8",
)
