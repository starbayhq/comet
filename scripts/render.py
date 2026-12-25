"""Makes a complete cursor theme of the drawings, for Hyprland (hyprcursor) and
for GTK and X11 (Xcursor). Every size is drawn on its own, never resized."""

from concurrent.futures import ThreadPoolExecutor
from itertools import pairwise
from pathlib import Path
import io
import os
import struct
import zipfile

import cairo
import gi

gi.require_version("Rsvg", "2.0")
from gi.repository import Rsvg  # noqa: E402

import artwork  # noqa: E402

# What the settings show, and how large each of it is.
STRIP = ("default", "pointer", "text", "wait", "move", "nwse-resize", "copy")
PICTURE = 128


def draw(svg, size, canvas=None, x=0, y=0):
    canvas = canvas or cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    area = Rsvg.Rectangle()
    area.x, area.y, area.width, area.height = x, y, size, size
    if not Rsvg.Handle.new_from_data(svg.encode()).render_document(cairo.Context(canvas), area):
        raise RuntimeError("librsvg couldn't draw a cursor")
    canvas.flush()
    return canvas


def png(canvas):
    buffer = io.BytesIO()
    canvas.write_to_png(buffer)
    return buffer.getvalue()


def hot_spot(cursor, size):
    """The pixel that holds the hot spot."""
    return cursor.hot(artwork.Grid(size))


def fraction(pixels, wanted):
    """One hot spot for all sizes. Prefer the displays in use, then the others."""
    def error(share):
        off = {size: abs(int(share * size + 0.5) - pixel) for size, pixel in pixels.items()}
        return sum(off[size] for size in wanted), max(off.values()), sum(off.values())

    # Hyprcursor rounds at half pixels. Between consecutive boundaries every
    # size rounds the same way, so even a narrow overlap needs just one try.
    centers = [pixel / size for size, pixel in pixels.items()]
    low, high = min(centers), max(centers)
    boundaries = {0, 1}
    for size in pixels:
        first, last = int(low * size + 0.5), int(high * size + 0.5)
        boundaries.update((n + 0.5) / size for n in range(first - 1, last + 1) if 0 <= n < size)
    return min((round((a + b) / 2, 6) for a, b in pairwise(sorted(boundaries))), key=error)


def xcursor(cursor, images):
    """https://man.archlinux.org/man/Xcursor.3"""
    chunks = [(size, canvas) for size, frames in images.items() for canvas in frames]
    offset = 16 + 12 * len(chunks)
    head, body = [struct.pack("<4s3I", b"Xcur", 16, 0x10000, len(chunks))], []
    for size, canvas in chunks:
        head.append(struct.pack("<3I", 0xFFFD0002, size, offset))
        chunk = struct.pack("<9I", 36, 0xFFFD0002, size, 1, size, size, *hot_spot(cursor, size), cursor.delay)
        chunk += bytes(canvas.get_data())
        body.append(chunk)
        offset += len(chunk)
    return b"".join(head + body)


def hyprcursor(cursor, images, wanted):
    """https://github.com/hyprwm/hyprcursor/blob/main/docs/MAKING_THEMES.md"""
    hot = {size: hot_spot(cursor, size) for size in images}
    # Hyprland takes the nearest size as it is. With any other algorithm, its
    # start asks for a size of 0 and gets no image (hyprcursor 0.1.13).
    meta = ["resize_algorithm = none"]
    meta += [f"hotspot_{name} = {fraction({size: spot[axis] for size, spot in hot.items()}, wanted):.6f}"
             for axis, name in enumerate("xy")]
    meta += [f"define_override = {alias}" for alias in cursor.aliases]
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as package:
        for size, frames in images.items():
            for number, canvas in enumerate(frames):
                name = f"{size}-{number:02}.png"
                package.writestr(name, png(canvas))
                meta.append(f"define_size = {size}, {name}" + (f", {cursor.delay}" if cursor.delay else ""))
        package.writestr("meta.hl", "\n".join(meta) + "\n")
    return buffer.getvalue()


def write(file, data):
    """Writes a file and waits until it's on the disk, so that a power cut can't
    leave a theme with holes in it."""
    with open(file, "xb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


def settle(folder):
    """Waits until the names in a folder are on the disk too."""
    handle = os.open(folder, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(handle)
    finally:
        os.close(handle)


def pictures(folder, shape, looks):
    """What the settings show: the cursors in use, and each choice of arrow."""
    folder.mkdir()
    cursors = {cursor.name: cursor for cursor in artwork.CURSORS}
    strip = cairo.ImageSurface(cairo.FORMAT_ARGB32, PICTURE * len(STRIP), PICTURE)
    inset = PICTURE // 16
    size = PICTURE - 2 * inset
    for index, name in enumerate(STRIP):
        draw(artwork.paint(cursors[name], looks[0], shape, size)[0], size, strip, index * PICTURE + inset, inset)
    write(folder / "cursors.png", png(strip))
    for kind in artwork.SHAPES:
        for finish, look in zip(("chosen", "comet", "plain"), looks):
            arrow = artwork.paint(cursors["default"], look, kind, PICTURE)[0]
            write(folder / f"{kind}-{finish}.png", png(draw(arrow, PICTURE)))


def theme(folder, shape, looks, wanted, sizes):
    """Writes the theme to a new folder that carries its name. `looks` are the
    one to use, and the comet and the plain one for the settings."""
    folder.mkdir(parents=True)
    (folder / "cursors").mkdir()
    (folder / "hyprcursors").mkdir()

    def build(cursor):
        images = {size: [draw(frame, size) for frame in artwork.paint(cursor, looks[0], shape, size)]
                  for size in sorted(sizes)}
        write(folder / "cursors" / cursor.name, xcursor(cursor, images))
        write(folder / "hyprcursors" / f"{cursor.name}.hlc", hyprcursor(cursor, images, wanted))
        for alias in cursor.aliases:
            (folder / "cursors" / alias).symlink_to(cursor.name)

    with ThreadPoolExecutor(min(os.cpu_count() or 1, 8)) as pool:
        list(pool.map(build, artwork.CURSORS))
    pictures(folder / "pictures", shape, looks)
    about = "The cursors of Comet for Deck"
    write(folder / "index.theme", f"[Icon Theme]\nName={folder.name}\nComment={about}\nInherits=Adwaita\n".encode())
    for part in ("cursors", "hyprcursors", "."):
        settle(folder / part)
    # The drawings may only be passed on with these.
    for name in ("LICENSE", "NOTICE.md"):
        write(folder / name, (Path(__file__).resolve().parent.parent / name).read_bytes())
    # Hyprland finds the theme by this file, so it comes last.
    write(folder / "manifest.hl", (f"name = {folder.name}\ndescription = {about}\nversion = 1.0\n"
                                   "cursors_directory = hyprcursors\n").encode())
