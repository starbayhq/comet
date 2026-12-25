"""The colors of a cursor: black and gray, the active Omarchy theme's, or one of
your own."""

from pathlib import Path
from typing import NamedTuple
import re
import tomllib

BLACK, WHITE = (0, 0, 0), (255, 255, 255)
# Black for the fill and the gray beside it.
INK, GRAY = (0x14, 0x14, 0x14), (0x66, 0x66, 0x66)
# How far the two sides of an arrow in color are apart, at most.
SIDES = 1.6
# Of signs such as the green plus, unless they come from the theme.
SIGNS = {"red": (0xD6, 0x33, 0x3F), "green": (0x1B, 0x87, 0x4B), "blue": (0x25, 0x68, 0xD9)}
NUMBERED = {"red": "color1", "green": "color2", "blue": "color4"}


class Look(NamedTuple):
    fill: str
    edge: str
    # The two sides of the arrow, one of which is the fill.
    left: str
    right: str
    # Of the busy comet.
    tail: str
    red: str
    green: str
    blue: str


def rgb(value):
    if not isinstance(value, str) or not re.fullmatch("#[0-9a-fA-F]{6}", value):
        raise ValueError(f"{value!r} is not a color. Write one like '#ffab73'.")
    return tuple(bytes.fromhex(value[1:]))


def hex_color(color):
    return "#" + bytes(color).hex()


def luminance(color):
    def linear(channel):
        c = channel / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = map(linear, color)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    low, high = sorted((luminance(a), luminance(b)))
    return (high + 0.05) / (low + 0.05)


def toward(color, target, reached):
    """The first step from one color to another that `reached` accepts."""
    steps = max(abs(a - b) for a, b in zip(color, target))
    for n in range(steps + 1):
        mixed = tuple(round(a + (b - a) * n / max(steps, 1)) for a, b in zip(color, target))
        if reached(mixed):
            return mixed
    return target


def distinguish(color, surface):
    """The color itself, or the nearest shade of it at 4.5 to 1."""
    target = max((BLACK, WHITE), key=lambda c: contrast(c, surface))
    return toward(color, target, lambda c: contrast(c, surface) >= 4.5)


def second_side(fill, edge, light):
    """A step away from the edge, so that neither side is harder to see than the
    fill: a darker shade of it, or toward the theme's lightest text color."""
    if luminance(fill) < luminance(edge):
        target = BLACK
    elif contrast(light, edge) > contrast(fill, edge) and contrast(light, fill) >= 1.3:
        target = light
    else:
        target = WHITE
    side = toward(fill, target, lambda c: contrast(c, fill) >= SIDES)
    if contrast(side, fill) < 1.3:
        # Black can't get darker, nor white lighter. The other way, if that still shows.
        other = toward(fill, WHITE if target == BLACK else BLACK, lambda c: contrast(c, fill) >= SIDES)
        if contrast(other, edge) >= 4.5:
            return other
    return side


def named(theme, *names, fallback=None):
    """A color of the theme by the first of its names. Older themes only number
    their colors."""
    value = next((theme[name] for name in names if theme.get(name)), fallback)
    if value is None:
        raise ValueError(f"The theme has no {names[0]} color.")
    return rgb(value)


def look(color, theme=None, plain=False):
    """`color` is "black", "theme" for the colors in `theme`, or one of your own."""
    if color == "theme":
        edge = named(theme, "background", "color0")
        fill = distinguish(named(theme, "accent", "color4"), edge)
        light = named(theme, "bright_foreground", "color15", "foreground", "color7")
        signs = {sign: named(theme, sign, NUMBERED[sign], fallback=hex_color(SIGNS[sign])) for sign in SIGNS}
    else:
        fill = INK if color == "black" else rgb(color)
        # Pure black or white gives even midtones at least 4.5 to 1.
        edge = max((BLACK, WHITE), key=lambda c: contrast(c, fill))
        light, signs = WHITE, SIGNS

    # The light comes from the upper left, as in Starbay's marks.
    other = GRAY if color == "black" else second_side(fill, edge, light)
    left, right = (other, fill) if luminance(other) > luminance(fill) else (fill, other)
    tail = other
    if plain:
        left = right = tail = fill
    return Look(*map(hex_color, (fill, edge, left, right, tail, *(distinguish(signs[sign], edge) for sign in SIGNS))))


def swatches(theme):
    """The theme's own colors, to pick one from. The accent comes first."""
    names = (("accent", "color4"), ("red", "color1"), ("orange",), ("yellow", "color3"),
             ("green", "color2"), ("cyan", "color6"), ("blue", "color4"), ("magenta", "color5"),
             ("brown",), ("foreground", "color7"), ("background", "color0"))
    colors = []
    for choices in names:
        try:
            color = hex_color(named(theme, *choices))
        except ValueError:
            continue  # A missing or malformed swatch shouldn't hide the others.
        if color not in colors:
            colors.append(color)
    return colors


def current():
    # Omarchy 4 keeps the active theme here, wherever XDG_STATE_HOME points.
    file = Path.home() / ".local/state/omarchy/current/theme/colors.toml"
    try:
        with file.open("rb") as stream:
            return tomllib.load(stream)
    except FileNotFoundError:
        raise ValueError("Omarchy has no active theme with a colors.toml.") from None
