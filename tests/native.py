"""Loads a cursor theme with the libraries that Hyprland and apps use, and
prints what they get as JSON. Both find themes through HOME, so each theme under
test needs a process of its own.

    native.py hyprcursor THEME '[["left_ptr", 38], ...]'
    native.py xcursor THEME '[["left_ptr", 38], ...]'
"""

import ctypes as c
import json
import sys
from hashlib import sha256


class Style(c.Structure):
    _fields_ = [("size", c.c_uint)]


class HyprcursorImage(c.Structure):
    _fields_ = [("surface", c.c_void_p), ("size", c.c_int), ("delay", c.c_int), ("x", c.c_int), ("y", c.c_int)]


class XcursorImage(c.Structure):
    _fields_ = [("version", c.c_uint), ("size", c.c_uint), ("width", c.c_uint), ("height", c.c_uint),
                ("x", c.c_uint), ("y", c.c_uint), ("delay", c.c_uint), ("pixels", c.c_void_p)]


class XcursorImages(c.Structure):
    _fields_ = [("count", c.c_int), ("images", c.POINTER(c.POINTER(XcursorImage))), ("name", c.c_char_p)]


def function(library, name, result, *arguments):
    found = getattr(library, name)
    found.restype, found.argtypes = result, arguments
    return found


def frame(size, x, y, delay, width, height, pixels):
    return {"size": size, "hot": [x, y], "delay": delay, "width": width, "height": height,
            "blank": not any(pixels), "hash": sha256(pixels).hexdigest()}


def hyprcursor(theme, wanted):
    library, cairo = c.CDLL("libhyprcursor.so.0"), c.CDLL("libcairo.so.2")
    images = c.POINTER(c.POINTER(HyprcursorImage))
    create = function(library, "hyprcursor_manager_create", c.c_void_p, c.c_char_p)
    valid = function(library, "hyprcursor_manager_valid", c.c_int, c.c_void_p)
    load = function(library, "hyprcursor_load_theme_style", c.c_int, c.c_void_p, Style)
    get = function(library, "hyprcursor_get_cursor_image_data", images, c.c_void_p, c.c_char_p, Style,
                   c.POINTER(c.c_int))
    measure = [function(cairo, f"cairo_image_surface_get_{what}", c.c_int, c.c_void_p)
               for what in ("width", "height", "stride")]
    data = function(cairo, "cairo_image_surface_get_data", c.c_void_p, c.c_void_p)

    manager = create(theme.encode() if theme else None)
    if not valid(manager):
        return None
    answers = []
    for name, size in wanted:
        load(manager, Style(size))
        count = c.c_int()
        found = get(manager, name.encode(), Style(size), count)
        frames = []
        for image in (found[i].contents for i in range(count.value)):
            # Hyprland passes this on as it is, and no surface makes it crash.
            if not image.surface:
                frames.append(None)
                continue
            width, height, stride = (ask(image.surface) for ask in measure)
            pixels = c.string_at(data(image.surface), stride * height)
            frames.append(frame(image.size, image.x, image.y, image.delay, width, height, pixels))
        answers.append(frames)
    return answers


def xcursor(theme, wanted):
    library = c.CDLL("libXcursor.so.1")
    load = function(library, "XcursorLibraryLoadImages", c.POINTER(XcursorImages), c.c_char_p, c.c_char_p, c.c_int)
    answers = []
    for name, size in wanted:
        found = load(name.encode(), theme.encode() if theme else None, size)
        frames = []
        for i in range(found.contents.count if found else 0):
            image = found.contents.images[i].contents
            pixels = c.string_at(image.pixels, image.width * image.height * 4)
            frames.append(frame(image.size, image.x, image.y, image.delay, image.width, image.height, pixels))
        answers.append(frames)
    return answers


if __name__ == "__main__":
    how, theme, wanted = sys.argv[1:]
    # hyprcursor writes to stdout as well, so the answer has a line of its own.
    print("\n" + json.dumps({"hyprcursor": hyprcursor, "xcursor": xcursor}[how](theme, json.loads(wanted))))
