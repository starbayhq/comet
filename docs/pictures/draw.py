#!/usr/bin/python3 -I
"""Draws preview.png for the README and Omarchy's plugin list, with the code that draws the cursors.

    docs/pictures/draw.py <colors.toml of a theme>..."""

from pathlib import Path
import sys
import tomllib

sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent.parent / "scripts"))

import cairo
import artwork
import palette
import render

WIDTH, GAP, RADIUS = 1520, 20, 18
cursors = {cursor.name: cursor for cursor in artwork.CURSORS}
themes = [tomllib.loads(Path(file).read_text()) for file in sys.argv[1:]]
tile = (WIDTH - GAP * (len(themes) - 1)) // len(themes)
canvas = cairo.ImageSurface(cairo.FORMAT_ARGB32, WIDTH, 230 + GAP + 200)
page = cairo.Context(canvas)


def card(x, y, width, height, *colors):
    page.new_path()
    for corner, (cx, cy) in enumerate(((x + width, y + height), (x, y + height), (x, y), (x + width, y))):
        right, down = corner in (0, 3), corner in (0, 1)
        page.arc(cx + (-RADIUS if right else RADIUS), cy + (-RADIUS if down else RADIUS), RADIUS,
                 corner * 1.5707963, (corner + 1) * 1.5707963)
    page.close_path()
    page.save()
    page.clip()
    for index, color in enumerate(colors):
        page.set_source_rgb(*(channel / 255 for channel in palette.rgb(color)))
        page.rectangle(x + index * width / len(colors), y, width, height)
        page.fill()
    page.restore()


def row(names, look, x, y, width, size):
    step = width / len(names)
    for index, name in enumerate(names):
        frame = artwork.paint(cursors[name], look, "rounded", size)[0]
        canvas.flush()
        render.draw(frame, size, canvas, round(x + step * index + (step - size) / 2), y)


card(0, 0, WIDTH, 230, "#1e282b", "#fffdf6")
row(("default", "pointer", "text", "wait", "grab", "move", "nwse-resize", "copy", "not-allowed", "zoom-in"),
    palette.look("black"), 30, 59, WIDTH - 60, 112)
for index, theme in enumerate(themes):
    x = index * (tile + GAP)
    card(x, 230 + GAP, tile, 200, theme.get("background") or theme["color0"])
    row(("default", "pointer"), palette.look("theme", theme), x + 10, 230 + GAP + 56, tile - 20, 88)
canvas.write_to_png(str(here.parent.parent / "preview.png"))
