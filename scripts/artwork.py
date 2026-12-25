"""Comet's cursors, as a few shapes on a square of 28 by 28.

They started as M3E Cursors by XDanfr (MIT, see NOTICE.md): its arrow without a
tail, its hands made of pills, and its thin arrows with solid heads. Comet's own
are the proportions, the two sides of the arrow, the round signs and the comet
that circles while something is busy.

A cursor is made of parts, from back to front. Each part gets one edge around all
of its shapes together.

Each size is drawn on its own Grid, which moves straight sides to where a pixel
begins. Between two pixels they would be blurred."""

from itertools import product
from math import cos, floor, hypot, pi, sin, tan, acos, tau
import re
from typing import NamedTuple

CANVAS = 28
# The drawings keep the coordinates of M3E, which has a margin of 2 around them.
MARGIN = 2
# The width of the edge around everything.
EDGE = 1.5
# How much of their radius corners keep, and how they and the ends of lines look.
SHAPES = {"rounded": (1, "round", "round"), "sharp": (0.12, "miter", "square")}
# Of the busy comet: how many frames it takes to go around, and milliseconds for each.
FRAMES, DELAY = 30, 33


class Area(NamedTuple):
    path: str
    color: str = "fill"


class Corners(NamedTuple):
    """An area with straight sides, and how round each of its corners is."""
    points: list
    radii: list
    color: str = "fill"


class Line(NamedTuple):
    path: str
    width: float
    color: str = "fill"


class Part(NamedTuple):
    shapes: list
    # Details inside that outline, with no edge of their own.
    details: list = []
    turn: str = ""
    # A line from one point through another, with a light side on its left.
    split: tuple = ()
    # Never sharp.
    soft: bool = False


class Cursor(NamedTuple):
    name: str
    # The pixel that points, for a grid.
    hot: object
    # Its parts, for a grid and how far a moving one is on its way around.
    parts: object
    aliases: list
    frames: int = 1

    @property
    def delay(self):
        return DELAY if self.frames > 1 else 0


class Grid:
    """The pixels of one size, in the coordinates of the drawings. The middle, at 16,
    is between two pixels in an even size and in one in an odd size.

    For a drawing around a line in the middle that is `stem` wide, the middle goes where
    that line covers whole pixels. That can be half a pixel further, by `shift`."""

    def __init__(self, size, stem=None):
        self.size, self.scale = size, size / CANVAS
        self.odd = size % 2 if stem is None else self.pixels(stem) % 2
        self.shift = (self.odd - size % 2) / 2 / self.scale
        self.middle = size // 2, size // 2
        # One pixel alone is too thin where the edge is slanted.
        self.edge = max(1.2, self.pixels(EDGE)) / self.scale

    def pixels(self, length):
        return max(1, floor(length * self.scale + 0.5))

    def whole(self, length):
        return self.pixels(length) / self.scale

    def across(self, length, odd=None):
        """The nearest length that begins and ends with a pixel if its middle is that
        of the drawing, or a place where a pixel is (`odd`) or where two meet."""
        odd = self.odd if odd is None else odd
        return max(2 * floor((length * self.scale - odd) / 2 + 0.5) + odd, 2 - odd) / self.scale

    def at(self, place):
        """The nearest place that is whole pixels away from the middle."""
        away = floor(abs(place - 16) * self.scale + 0.5) / self.scale
        return 16 + (away if place > 16 else -away)

    def side(self, place):
        """The nearest place where a pixel begins."""
        return MARGIN + floor((place - MARGIN) * self.scale + 0.5) / self.scale

    def pixel(self, place):
        """The pixel that a place is in."""
        return floor((place - MARGIN) * self.scale + 1e-6)


# ---- the pieces ------------------------------------------------------------------------

def at(*points):
    return "L".join(f"{round(x, 4):g} {round(y, 4):g}" for x, y in points)


def corners(points, radii):
    """Straight sides, and corners a little softer than a part of a circle."""
    path = []
    for (x, y), before, after, radius in zip(points, points[-1:] + points[:-1], points[1:] + points[:1], radii):
        sides = [((to_x - x), (to_y - y), hypot(to_x - x, to_y - y)) for to_x, to_y in (before, after)]
        (ax, ay, a), (bx, by, b) = sides
        reach = min(radius / tan(acos((ax * bx + ay * by) / (a * b)) / 2), a / 2, b / 2)
        start, one, two, end = ((x + dx / d * reach * k, y + dy / d * reach * k)
                                for (dx, dy, d), k in zip((sides[0], sides[0], sides[1], sides[1]), (1, 0.4, 0.4, 1)))
        path.append(f"{at(start)}C{at(one)} {at(two)} {at(end)}")
    return "M" + "L".join(path) + "Z"


def disc(x, y, radius):
    half = f"a{radius:.4f} {radius:.4f} 0 1 0"
    return f"M{x - radius:.4f} {y:.4f}{half} {2 * radius:.4f} 0{half} {-2 * radius:.4f} 0Z"


# The arrow is the same on both sides of the line from its tip to its notch.
TIP, LEAN = (5, 3.9), 23.5 * pi / 180


def arrow(g, size=1.0, turn=""):
    # Its upright side begins with a pixel. One that points up is in the middle instead.
    tip = TIP if turn.startswith("translate") else (g.side(TIP[0]), TIP[1])

    def out(angle, length):
        return tip[0] + sin(angle) * length * size, tip[1] + cos(angle) * length * size
    notch = out(LEAN, 18.4)
    radii = [radius * size for radius in (1.1, 2.5, 1.4, 2.5)]
    return Part([Corners([tip, out(0, 24.2), notch, out(2 * LEAN, 24.2)], radii)],
                turn=turn, split=(tip, notch))


def tip(g):
    return g.pixel(g.side(TIP[0])), g.pixel(4.6)


# Signs: how wide their lines are, and the lines for a width, from the middle of the sign.
def plus(g, width):
    arm = (g.across(7.8, g.pixels(width) % 2) - width) / 2
    return f"m{-arm} 0h{2 * arm}m{-arm} {-arm}v{2 * arm}"


def minus(g, width):
    arm = (g.across(8.1, g.pixels(width) % 2) - width) / 2
    return f"m{-arm} 0h{2 * arm}"


def menu(g, width):
    arm, apart = (g.across(7.4, g.pixels(width) % 2) - width) / 2, max(g.whole(2.6), width + g.whole(0.1))
    return f"m{-arm} {-apart}h{2 * arm}m{-2 * arm} {apart}h{2 * arm}m{-2 * arm} {apart}h{2 * arm}"


def link(g, width):
    arm = g.whole(2.4)
    return f"m{-arm} {arm}l{2 * arm} {-2 * arm}m{-1.6 * arm} 0h{1.6 * arm}v{1.6 * arm}"


def question(g, width):
    return "m-2.1 -1.6c0 -3.1 4.2 -3.1 4.2 -.2c0 1.7 -2.1 1.5 -2.1 3m0 2.5v.05"


SIGNS = {plus: 1.8, minus: 2.1, menu: 1.4, link: 1.6, question: 1.7}


def place(g, middle, odd):
    """Where a sign goes, so that lines through its middle are sharp."""
    return MARGIN + (floor((middle - MARGIN) * g.scale + (0 if odd else 0.5)) + odd / 2) / g.scale


def round_sign(g, odd):
    """The middle and the radius of what is at the lower right. It stays inside."""
    middle = place(g, 22, odd)
    return middle, min(g.across(12.4, odd) / 2, MARGIN + CANVAS - g.edge - middle)


TINY = 19


def tiny_badge(g, color, sign):
    """The same below 19 pixels, where these signs need a drawing of their own, in pixels."""
    pixel = 1 / g.scale
    middle = MARGIN + CANVAS - 5.5 * pixel
    lines = {menu: "m-1.65 -2h3.3m-3.3 2h3.3m-3.3 2h3.3", link: "m-2 2l4 -4m-3 0h3v3",
             question: "m-1 -2h2v2h-1m0 2v.05"}[sign]
    path = re.sub(r"-?[\d.]+", lambda number: f"{float(number[0]) * pixel:.4f}", lines)
    line = Line(f"M{middle} {middle}{path}", pixel, "edge")
    return Part([Area(disc(middle, middle, 4.15 * pixel), color)], [line], soft=True)


def badge(g, color, sign):
    """A round sign at the lower right, with something drawn on it."""
    if g.size < TINY and sign in (menu, link, question):
        return tiny_badge(g, color, sign)
    width = g.whole(SIGNS[sign])
    middle, radius = round_sign(g, g.pixels(SIGNS[sign]) % 2)
    # Curves need no whole width, and are easier to read without one.
    line = Line(f"M{middle} {middle}" + sign(g, width), SIGNS[sign] if sign is question else width, "edge")
    return Part([Area(disc(middle, middle, radius), color)], [line], soft=True)


def orbit(turn, x, y, radius, width):
    """A comet on its way around, with a tail that gets thinner."""
    def on(back, off):
        angle = turn * tau - back
        return x + (radius + off) * cos(angle), y + (radius + off) * sin(angle)

    steps = [step / 48 for step in range(49)]
    outside = [on(step * 4.9, (1 - step) ** 0.8 * width / 2) for step in steps]
    inside = [on(step * 4.9, -((1 - step) ** 0.8) * width / 2) for step in reversed(steps)]
    return [Area(f"M{at(*outside, *inside)}Z", "tail"), Area(disc(*on(0, 0), width / 2))]


def busy(g, turn):
    """The comet on a ring that you can look through."""
    width = g.whole(4.6)
    radius = (g.across(21.8) - width) / 2
    # Only the ring gets an outline. Stroking the moving head as well makes the
    # inner and outer edges of the ring shimmer as it passes.
    return Part([Line(disc(16, 16, radius), width, "edge")], orbit(turn, 16, 16, radius, width), soft=True)


def small_busy(g, turn):
    """The comet on a round sign."""
    middle, radius = round_sign(g, 0)
    width = max(2.9, 2 / g.scale)
    comet = orbit(turn, middle, middle, radius - width / 2, width)
    return Part([Area(disc(middle, middle, radius), "edge")], comet, soft=True)


class Hand(NamedTuple):
    # From the index to the little one: how high each finger reaches, and its width.
    fingers: list
    left: float
    wrist: float
    # From its tip to its base, and its width.
    thumb: tuple
    # How far the gaps go on below the fingertips.
    gaps: float = 3


POINT = Hand([(3.8, 4), (11, 3.3), (11.6, 3.3), (12.9, 2.9)], 9.7, 27, ((6.6, 17.2), (12, 22.4), 4.2))
OPEN = Hand([(5.9, 3.4), (4.2, 3.4), (5.2, 3.4), (8.4, 2.9)], 9.9, 27, ((6, 15.6), (12, 22.4), 4.1))
FIST = Hand([(11.4, 3.4), (10.6, 3.4), (11, 3.4), (12.2, 2.9)], 9.9, 25.4, ((7.6, 17), (12.4, 21.2), 4), gaps=1)
GAP = 0.82


def fingers(g, shape):
    """The left, the top and the width of each finger. Fingers that are as wide as each
    other have as many pixels, and so do the gaps, where the edge shows."""
    widths = [width for _, width in shape.fingers]
    kinds = sorted(set(widths))
    gap = g.pixels(GAP)
    total = (sum(widths) + 3 * GAP) * g.scale

    def off(choice):
        chosen = dict(zip(kinds, choice))
        return (abs(sum(chosen[width] for width in widths) + 3 * gap - total)
                + sum(abs(chosen[width] - width * g.scale) for width in kinds))

    around = [(max(1, floor(width * g.scale)), floor(width * g.scale) + 1) for width in kinds]
    choices = (choice for choice in product(*around) if list(choice) == sorted(choice))
    chosen = dict(zip(kinds, min(choices, key=off)))
    left, found = g.side(shape.left), []
    for top, width in shape.fingers:
        found.append((left, g.side(top), chosen[width] / g.scale))
        left += (chosen[width] + gap) / g.scale
    return found


def hand(g, shape, move=(0, 0)):
    """One outline: up and down each finger from the index to the little one, around
    the wrist, and out along the thumb."""
    row, wrist = fingers(g, shape), g.side(shape.wrist)
    (tip_x, tip_y), (base_x, base_y), width = shape.thumb
    length, radius = hypot(base_x - tip_x, base_y - tip_y), width / 2
    along, down = (base_x - tip_x) / length, (base_y - tip_y) / length
    left, right = row[0][0], row[-1][0] + row[-1][2]
    # Shorter in a tiny fist, or a sign would cut the fingers off.
    gaps = -2 if g.size < TINY and shape is FIST else shape.gaps
    palm = g.side(max(top + wide for _, top, wide in row) + gaps)
    # The two sides of the thumb: one ends at the index finger, one at the wrist.
    upper, lower = (tip_x + radius * down, tip_y - radius * along), (tip_x - radius * down, tip_y + radius * along)
    nook, heel = upper[1] + (left - upper[0]) / along * down, lower[0] + (wrist - lower[1]) / down * along

    path = f"M{at((left, nook - 1.3))}"
    for x, top, wide in row:
        half = wide / 2
        path += f"H{x:.4f}V{top + half:.4f}A{half:.4f} {half:.4f} 0 0 1 {x + wide:.4f} {top + half:.4f}V{palm:.4f}"
    path += (f"V{wrist - 5:.4f}C{at((right, wrist - 2))} {at((right - 2, wrist))} {at((right - 5, wrist))}"
             f"L{at((heel + 3, wrist))}Q{at((heel, wrist))} {at((heel - 3 * along, wrist - 3 * down))}"
             f"L{at(lower)}A{radius:g} {radius:g} 0 0 1 {at(upper)}"
             f"L{at((left - 1.3 * along, nook - 1.3 * down))}Q{at((left, nook))} {at((left, nook - 1.3))}Z")
    x, y = (pixels / g.scale for pixels in move)
    return Part([Area(path)], turn=f"translate({x:.4f} {y:.4f})" if any(move) else "", soft=True)


def fingertip(g):
    left, top, width = fingers(g, POINT)[0]
    return g.pixel(left + width / 2), g.pixel(top)


# With a sign, the fist moves to the upper left so that you still see it.
def aside(g):
    return -floor(1.8 * g.scale), -floor(4.6 * g.scale)


def fist(g):
    return hand(g, FIST, aside(g))


def in_fist(g):
    return tuple(middle + move for middle, move in zip(g.middle, aside(g)))


def head(g, reach, turn=lambda x, y: (x, y), slanted=False, half=5.4):
    """The head of an arrow that ends `reach` from the middle. It has a right angle, so
    a slanted arrow has upright and level sides, and those begin with a pixel too."""
    depth, half = half, g.across(2 * half) / 2
    if slanted:
        point = g.across(reach * 2 ** 0.5) / 2 ** 0.5
        back = point - half
    else:
        point, back = g.across(2 * reach) / 2, g.across(2 * (reach - depth)) / 2
        if point + abs(g.shift) + g.edge > CANVAS / 2 + 0.25 / g.scale:
            point -= 1 / g.scale
    return Corners([turn(16 + x, 16 + y) for x, y in ((point, 0), (back, half), (back, -half))], [0.8, 1, 1])


# The four ways an arrow can point.
RIGHT, DOWN = lambda x, y: (x, y), lambda x, y: (32 - y, x)
LEFT, UP = lambda x, y: (32 - x, 32 - y), lambda x, y: (y, 32 - x)


def both_ways(g, slanted=False):
    return [Line(f"M{g.at(9)} 16H{g.at(23)}", g.across(2.8)), *(head(g, 11.3, way, slanted) for way in (RIGHT, LEFT))]


def slanted(g):
    return both_ways(g, True)


def clear(g, away, width):
    """How far from the middle a line can end, with a pixel between it and one there."""
    return max(g.at(16 + away) - 16, width + 1 / g.scale)


def apart(g):
    width = g.across(2.8)
    near = clear(g, 4.4, width)
    far = max(g.at(23) - 16, near)
    return [Line(f"M16 {g.at(8.2)}V{g.at(23.8)}M{16 - far} 16H{16 - near}M{16 + near} 16H{16 + far}", width),
            head(g, 11.9), head(g, 11.9, LEFT)]


def one_way(g):
    return [Line(f"M16 {g.at(26)}V{g.at(9)}", g.across(2.8)), head(g, 11.3, UP)]


def four_ways(g):
    return [Line(f"M{g.at(9)} 16H{g.at(23)}M16 {g.at(9)}V{g.at(23)}", g.across(2.8)),
            *(head(g, 12, way, half=4.6) for way in (RIGHT, DOWN, LEFT, UP))]


def beam(g):
    top, bottom, left, right = g.at(6.2), g.at(25.8), g.at(12.7), g.at(19.3)
    return [Line(f"M16 {top}V{bottom}M{left} {top}H{right}M{left} {bottom}H{right}", g.across(2.1))]


def crosshair(g):
    width = g.across(1.8)
    out, near, far, end = g.at(5), 16 - clear(g, 4, width), 16 + clear(g, 4, width), g.at(27)
    return [Line(f"M16 {out}V{near}M16 {far}V{end}M{out} 16H{near}M{far} 16H{end}", width),
            Area(disc(16, 16, width / 2))]


def cell(g):
    return [Line(f"M16 {g.at(8.5)}V{g.at(23.5)}M{g.at(8.5)} 16H{g.at(23.5)}", g.across(4.6))]


def target(g):
    near, far = g.at(8), g.at(24)
    return [Line(f"M{near} {near}H{far}V{far}H{near}Z", g.across(2.8)), Area(disc(16, 16, g.across(4) / 2))]


def forbidden(g):
    width = g.whole(3.2)
    radius = (g.across(21.2) - width) / 2
    slant = radius * 0.7071
    return [Part([Area(disc(16, 16, radius), "edge"),
                  Line(disc(16, 16, radius) + f"M{16 - slant} {16 - slant}L{16 + slant} {16 + slant}", width, "red")], soft=True)]


def lens(g, sign):
    ring, width = g.whole(1.8), g.whole(1.9)
    odd = g.pixels(1.9) % 2
    middle, across = place(g, 13.4, odd), g.across(17.2, odd)
    glass = disc(middle, middle, (across - ring) / 2)
    return [Part([Line("M19.6 19.6L24.8 24.8", 4), Line(glass, ring)]),
            # Its own edge reaches the ring.
            Part([Area(disc(middle, middle, across / 2 - ring - g.edge), "edge")]),
            Part([Line(f"M{middle} {middle}" + sign(g, width), width)])]


def in_lens(g):
    return (g.pixel(place(g, 13.4, g.pixels(1.9) % 2)),) * 2


# ---- the cursors ---------------------------------------------------------------------------

def signed(color, sign):
    return lambda g, _: [arrow(g, 0.9), badge(g, color, sign)]


def dragged(color, sign):
    return lambda g, _: [fist(g), badge(g, color, sign)]


def drawn(shapes, degrees=0, stem=2.8):
    """Shapes around a line in the middle that is `stem` wide."""
    def parts(g, _):
        g = Grid(g.size, stem)
        turn = [f"translate({g.shift:.4f} {g.shift:.4f})"] * bool(g.shift) + [f"rotate({degrees} 16 16)"] * bool(degrees)
        return [Part(shapes(g), turn=" ".join(turn))]
    return parts


def middle(g):
    return g.middle


# Where an arrow that points up ends, and the same for the other ways.
def end(degrees):
    def hot(g):
        g = Grid(g.size, 2.8)
        reach = g.across(22.6) / 2
        near, far = g.pixel(16 + g.shift - reach), g.pixel(16 + g.shift + reach) - 1
        return {0: (g.size // 2, near), 90: (far, g.size // 2),
                180: (g.size // 2, far), 270: (near, g.size // 2)}[degrees]
    return hot


# The names after each are the ones that Wayland, X11 and toolkits have for it.
# The long ones are what libXcursor makes of a cursor that an old app draws itself.
CURSORS = [Cursor(name, hot, parts, aliases.split(), FRAMES if name in ("wait", "progress") else 1)
           for name, hot, parts, aliases in (
    ("default", tip, lambda g, _: [arrow(g)], "left_ptr arrow top_left_arrow wayland-cursor"),
    ("right_ptr", lambda g: (g.size - 1 - tip(g)[0], tip(g)[1]), lambda g, _: [arrow(g, turn="matrix(-1 0 0 1 32 0)")],
     "draft_large draft_small"),
    ("center_ptr", lambda g: (g.size // 2, tip(g)[1]), lambda g, _: [arrow(g, turn="translate(11 0) rotate(23.5 5 3.9)")],
     ""),
    ("context-menu", tip, signed("fill", menu), ""),
    ("help", tip, signed("fill", question),
     "question_arrow whats_this left_ptr_help 5c6cd98b3f3ebcb1f9c7f1c204630408 "
     "d9ce0ab605698f320427677b458ad60b"),
    ("copy", tip, signed("green", plus),
     "1081e37283d90000800003c07f3ef6bf 6407b0e94181790501fd1e167b474872 b66166c04f8c3109214a4fbd64a50fc8"),
    ("alias", tip, signed("blue", link),
     "link 3085a0e285430894940527032f8b26df 640fb0e74195791501fd1ed57b41487f a2a266d0498c3104214a47bd64ab0fc8"),
    ("no-drop", tip, signed("red", minus), "03b6e0fcb3499374a867c041f52298f0"),
    ("progress", tip, lambda g, turn: [arrow(g, 0.9), small_busy(g, turn)],
     "left_ptr_watch half-busy 00000000000000020006000e7e9ffc3f 08e8e1c95fe2fc01f976f1e063a24ccd "
     "3ecb610c1bf2410f44200f48c40d3599 9116a3ea924ed2162ecab71ba103b17f"),
    ("wait", middle, lambda g, turn: [busy(g, turn)], "watch"),

    ("pointer", fingertip, lambda g, _: [hand(g, POINT)],
     "hand hand1 hand2 pointing_hand 9d800788f1b08800ae810202380a0822 e29285e634086352946a0e7090d73106"),
    ("grab", middle, lambda g, _: [hand(g, OPEN)],
     "openhand 5aca4d189052212118709018842178c0 9141b49c8149039304290b508d208c40"),
    ("grabbing", middle, lambda g, _: [hand(g, FIST)],
     "closedhand dnd-move dnd-none 208530c400c041818281048008011002 4498f0e0c1937ffe01fd06f973665830 "
     "9081237383d90e509aa00f00170e968f fcf21c00b30f7e3f83fe0dfd12e71cff"),
    ("dnd-copy", in_fist, dragged("green", plus), ""),
    ("dnd-link", in_fist, dragged("blue", link), ""),
    ("dnd-ask", in_fist, dragged("fill", question), ""),
    ("dnd_no_drop", in_fist, dragged("red", minus), "dnd-no-drop"),

    ("text", middle, drawn(beam, stem=2.1), "xterm ibeam"),
    ("vertical-text", middle, drawn(beam, 90, 2.1), "048008013003cff3c00c801001200000"),
    ("crosshair", middle, drawn(crosshair, stem=1.8), "cross cross_reverse diamond_cross tcross color-picker"),
    ("cell", middle, drawn(cell, stem=4.6), "plus"),
    ("target", middle, drawn(target), "dotbox dot_box_mask draped_box icon circle"),
    ("pencil", lambda g: (g.pixel(4.8), g.pixel(27.2)), lambda g, _: [Part(
        [Corners([(4.6, 27.4), (6.8, 20.4), (20.6, 6.6), (25.4, 11.4), (11.6, 25.2)], [0.8, 0.8, 1.7, 1.7, 0.8])],
        [Line("M7.2 20.4L11.6 24.8M17.6 9.6L22.4 14.4", g.whole(1.1), "edge")])], "draft"),
    ("not-allowed", middle, lambda g, _: forbidden(g), "crossed_circle forbidden"),
    ("X_cursor", middle, lambda g, _: [Part([Line("M9 9L23 23M23 9L9 23", 4.4)])], "x-cursor pirate kill"),
    ("zoom-in", in_lens, lambda g, _: lens(g, plus), "zoom_in f41c0e382c94c0958e07017e42b00462"),
    ("zoom-out", in_lens, lambda g, _: lens(g, minus), "zoom_out f41c0e382c97c0938e07017e42800402"),

    ("move", middle, drawn(four_ways), "all-scroll all-resize fleur size_all pointer-move"),
    ("ew-resize", middle, drawn(both_ways),
     "e-resize w-resize h_double_arrow sb_h_double_arrow size-hor size_hor left_side right_side left_tee "
     "right_tee 028006030e0e7ebffc7f7070c0600140"),
    ("ns-resize", middle, drawn(both_ways, 90),
     "n-resize s-resize v_double_arrow sb_v_double_arrow double_arrow size-ver size_ver top_side bottom_side "
     "top_tee bottom_tee 00008160000006810000408080010102"),
    ("nwse-resize", middle, drawn(slanted, 45),
     "nw-resize se-resize bd_double_arrow size-fdiag size_fdiag top_left_corner bottom_right_corner ul_angle "
     "lr_angle c7088f0f3e6c8088236ef8e1e3e70000"),
    ("nesw-resize", middle, drawn(slanted, -45),
     "ne-resize sw-resize fd_double_arrow size-bdiag size_bdiag top_right_corner bottom_left_corner ur_angle "
     "ll_angle fcf1c3c7cd4491d801f1e1c78f100000"),
    ("col-resize", middle, drawn(apart), "split_h 14fef782d02440884392942c11205230"),
    ("row-resize", middle, drawn(apart, 90), "split_v 2870a09082c103050810ffdffffe0204"),
    ("up-arrow", end(0), drawn(one_way), "sb_up_arrow"),
    ("right-arrow", end(90), drawn(one_way, 90), "sb_right_arrow"),
    ("down-arrow", end(180), drawn(one_way, 180), "sb_down_arrow"),
    ("left-arrow", end(270), drawn(one_way, 270), "sb_left_arrow"),
)]


# ---- painting --------------------------------------------------------------------------------

def draw(shape, colors, round_, edge=0):
    """A shape in its own color or, a little larger, in that of the edge."""
    color = colors["edge" if edge else shape.color]
    if isinstance(shape, Line):
        return f'<path d="{shape.path}" fill="none" stroke="{color}" stroke-width="{shape.width + 2 * edge:.4f}"/>'
    path = corners(shape.points, [radius * round_ for radius in shape.radii]) if isinstance(shape, Corners) else shape.path
    return f'<path d="{path}" fill="{color}"' + (f' stroke="{color}" stroke-width="{2 * edge:.4f}"/>' if edge else "/>")


def paint(cursor, look, shape, size=4 * CANVAS):
    """The frames of a cursor as SVG for a size, in the colors of a look."""
    g = Grid(size)
    colors = {name: getattr(look, name) for name in ("fill", "edge", "tail", "red", "green", "blue")}
    return [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{MARGIN} {MARGIN} {CANVAS} {CANVAS}">'
            + "".join(paint_part(part, colors, look, "rounded" if part.soft else shape, g.edge)
                      for part in cursor.parts(g, n / cursor.frames)) + "</svg>"
            for n in range(cursor.frames)]


def paint_part(part, colors, look, shape, edge):
    round_, join, cap = SHAPES[shape]
    turn = f' transform="{part.turn}"' if part.turn else ""
    svg = [f'<g stroke-linejoin="{join}" stroke-linecap="{cap}" stroke-miterlimit="9"{turn}>']
    svg += [draw(shape, colors, round_, edge) for shape in part.shapes]
    if part.split and look.left != look.right:
        # Mirrored, the light still comes from the left.
        left, right = (look.right, look.left) if part.turn.startswith("matrix(-1") else (look.left, look.right)
        (x, y), (to_x, to_y) = part.split
        far = x + 3 * (to_x - x), y + 3 * (to_y - y)
        # Two flat colors behind one outline. Two shapes would be heavier where they overlap.
        svg += ['<mask id="arrow" maskUnits="userSpaceOnUse" x="0" y="0" width="99" height="99">',
                *(draw(shape, colors | {"fill": "white"}, round_) for shape in part.shapes),
                f'</mask><g mask="url(#arrow)"><path d="M0 0H99V99H0Z" fill="{left}"/>'
                f'<path d="M{2 * x - to_x:.3f} {2 * y - to_y:.3f}L{far[0]:.3f} {far[1]:.3f}L99 {y}Z" fill="{right}"/></g>']
    else:
        svg += [draw(shape, colors, round_) for shape in part.shapes]
    svg += [draw(detail, colors, round_) for detail in part.details]
    return "".join(svg) + "</g>"
