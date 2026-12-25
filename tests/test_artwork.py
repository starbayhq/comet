import re
import unittest

from common import NIGHT
import artwork
import palette
import render

LOOKS = {"black": palette.look("black"), "theme": palette.look("theme", NIGHT), "plain": palette.look("theme", NIGHT, True)}
SIZE = 112


# Every size there is on a display at 100%, and some for others.
SIZES = [*range(16, 97), 120, 144, 192, 384]


def opacity(cursor, look, shape, size=SIZE):
    """How opaque each pixel is, in rows."""
    alpha = bytes(render.draw(artwork.paint(cursor, look, shape, size)[0], size).get_data())[3::4]
    return [alpha[row * size:(row + 1) * size] for row in range(size)]


def pixels(name, size, shape="rounded"):
    """The colors in black and gray, in rows."""
    cursor = next(cursor for cursor in artwork.CURSORS if cursor.name == name)
    data = bytes(render.draw(artwork.paint(cursor, LOOKS["black"], shape, size)[0], size).get_data())
    return [[data[at:at + 4] for at in range(row * size * 4, (row + 1) * size * 4, 4)] for row in range(size)]


class Artwork(unittest.TestCase):
    def test_every_name_is_there_once(self):
        names = [name for cursor in artwork.CURSORS for name in (cursor.name, *cursor.aliases)]
        self.assertEqual(len(set(names)), len(names))
        # https://drafts.csswg.org/css-ui/#cursor, which Hyprland and toolkits ask for.
        self.assertLessEqual(set("""default context-menu help pointer progress wait cell crosshair text vertical-text
            alias copy move no-drop not-allowed grab grabbing e-resize n-resize ne-resize nw-resize s-resize se-resize
            sw-resize w-resize ew-resize ns-resize nesw-resize nwse-resize col-resize row-resize all-scroll zoom-in
            zoom-out""".split()), set(names))
        # And what Wayland added to those, GTK and Qt, and X11.
        self.assertLessEqual(set("""dnd-ask all-resize left_ptr right_ptr center_ptr left_ptr_watch watch xterm hand1
            hand2 fleur closedhand openhand dnd-copy dnd-link dnd-move dnd-none dnd-no-drop crossed_circle forbidden
            pointing_hand size_all size_bdiag size_fdiag size_hor size_ver split_h split_v whats_this ibeam top_side
            bottom_side left_side right_side top_left_corner top_right_corner bottom_left_corner bottom_right_corner
            sb_h_double_arrow sb_v_double_arrow question_arrow cross tcross plus pencil X_cursor""".split()), set(names))

    def test_nothing_is_cut_off(self):
        """Drawn with room around it, that room stays empty."""
        whole = f'viewBox="{artwork.MARGIN} {artwork.MARGIN} {artwork.CANVAS} {artwork.CANVAS}"'
        for size in SIZES:
            room = 4 * artwork.CANVAS / size
            wide = (f'viewBox="{artwork.MARGIN - room} {artwork.MARGIN - room} '
                    f'{artwork.CANVAS + 2 * room} {artwork.CANVAS + 2 * room}"')
            for cursor in artwork.CURSORS:
                for shape in artwork.SHAPES:
                    with self.subTest(cursor=cursor.name, shape=shape, size=size):
                        svg = artwork.paint(cursor, LOOKS["black"], shape, size)[0]
                        self.assertIn(whole, svg)
                        alpha = bytes(render.draw(svg.replace(whole, wide), size + 8).get_data())[3::4]
                        rows = [alpha[row * (size + 8):(row + 1) * (size + 8)] for row in range(size + 8)]
                        around = b"".join([*rows[:4], *rows[-4:], *(row[:4] + row[-4:] for row in rows)])
                        # The faint outside of an edge of 1.2 pixels may be.
                        self.assertLess(max(around), 64)

    def test_hot_spots_are_where_you_point(self):
        for cursor in artwork.CURSORS:
            for shape in artwork.SHAPES:
                for size in SIZES:
                    with self.subTest(cursor=cursor.name, shape=shape, size=size):
                        rows = opacity(cursor, LOOKS["black"], shape, size)
                        x, y = render.hot_spot(cursor, size)
                        # Arrows and hands point with their tip: nothing is far above it.
                        if cursor.name in ("default", "right_ptr", "center_ptr", "pointer", "copy", "progress", "up-arrow"):
                            self.assertGreater(rows[y][x], 120)
                            top = next(number for number, row in enumerate(rows) if any(row))
                            self.assertLessEqual(y - top, size // 11 + 1)
                        elif cursor.name in ("text", "crosshair", "move", "ew-resize", "wait", "grab"):
                            self.assertEqual((x, y), (size // 2, size // 2))

    def test_straight_sides_are_sharp(self):
        """Across an upright or a level line there is only the fill and the edge, with
        no mix of them, and the same on both sides. Neighboring sizes are as heavy."""
        ink, white = (bytes([*reversed(palette.rgb(color)), 255]) for color in (LOOKS["black"].fill, LOOKS["black"].edge))
        before = {}
        for size in SIZES:
            for name in ("text", "vertical-text", "ew-resize", "ns-resize", "cell"):
                with self.subTest(cursor=name, size=size):
                    rows = pixels(name, size)
                    # A quarter of the way along a beam, and near the middle of the others.
                    at = size // 2 - max(3, size // 6) if "text" in name else size // 2 - 1
                    if name == "cell":
                        at = size // 2 - size // 4
                    line = [row[at] for row in rows] if name in ("vertical-text", "ew-resize") else rows[at]
                    seen = [pixel for pixel in line if pixel[3] > 60]
                    # The round end of a short line may add a shade.
                    seen = [ink if max(pixel[:3]) < 28 and pixel[3] == 255 else pixel for pixel in seen]
                    self.assertLessEqual(set(seen), {ink, white})
                    self.assertEqual(seen[::-1], seen)
                    self.assertGreaterEqual(seen.count(ink), before.get(name, 0))
                    if name in before and size <= 96:
                        self.assertLessEqual(seen.count(ink), before[name] + 1)
                    before[name] = seen.count(ink)
            with self.subTest(cursor="default", size=size):
                row = pixels("default", size)[size // 2]
                first = next(number for number, pixel in enumerate(row) if pixel[3] > 60)
                gray = bytes([*reversed(palette.rgb(LOOKS["black"].left)), 255])
                self.assertEqual(row[first], white)
                self.assertEqual(next(pixel for pixel in row[first:] if pixel != white), gray)

    def test_the_magnifier_keeps_its_ring(self):
        for size in SIZES:
            with self.subTest(size=size):
                x, y = render.hot_spot(next(cursor for cursor in artwork.CURSORS if cursor.name == "zoom-out"), size)
                column = [row[x] for row in pixels("zoom-out", size)]
                self.assertTrue(any(pixel[3] == 255 and max(pixel[:3]) < 48 for pixel in column[:y - size // 8]))

    def test_a_sign_leaves_the_hand_in_one_piece(self):
        for size in SIZES:
            for name in ("dnd-copy", "dnd-link", "dnd-ask", "dnd_no_drop"):
                with self.subTest(cursor=name, size=size):
                    cursor = next(cursor for cursor in artwork.CURSORS if cursor.name == name)
                    whole = cursor.parts(artwork.Grid(size), 0)
                    # The fist in white on black, with all of the sign in black.
                    fist, sign = (
                        bytes(render.draw(artwork.paint(cursor._replace(parts=lambda g, turn, part=part: [part]),
                                                        look, "rounded", size)[0], size).get_data())
                        for part, look in zip(whole, (palette.look("#ffffff", plain=True), LOOKS["black"])))
                    left = {(at % size, at // size) for at in range(size * size)
                            if fist[at * 4] > 140 and sign[at * 4 + 3] < 128}
                    reached = [left.pop()]
                    for x, y in reached:
                        near = {(x + a, y + b) for a in (-1, 0, 1) for b in (-1, 0, 1)} & left
                        left -= near
                        reached += near
                    self.assertFalse(left, "a finger is on its own")

    def test_lines_stay_apart(self):
        for size in SIZES:
            for name, lines in (("crosshair", 3), ("col-resize", 3)):
                with self.subTest(cursor=name, size=size):
                    dark = "".join(" x"[max(pixel[:3]) < 150 and pixel[3] > 200] for pixel in pixels(name, size)[size // 2])
                    self.assertEqual(len(dark.split()), lines)

    def test_both_sides_of_the_arrow_are_as_heavy(self):
        cursor = next(cursor for cursor in artwork.CURSORS if cursor.name == "center_ptr")
        for size in (16, 24, 30, 38, 48, 96):
            sides = []
            look = LOOKS["black"]._replace(left="#141415")
            data = bytes(render.draw(artwork.paint(cursor, look, "rounded", size)[0], size).get_data())
            for half in range(2):
                sides.append(sum(data[(y * size + x) * 4 + 3] - data[(y * size + x) * 4 + 1] for y in range(size)
                                 for x in range(half * size // 2, (half + 1) * size // 2)))
            with self.subTest(size=size):
                self.assertLess(abs(sides[0] / sides[1] - 1), 0.01)

    def test_fingers_are_even(self):
        for size in SIZES:
            g = artwork.Grid(size)
            for shape in (artwork.POINT, artwork.OPEN, artwork.FIST):
                with self.subTest(size=size):
                    row = artwork.fingers(g, shape)
                    gaps = {round((b[0] - a[0] - a[2]) * g.scale, 4) for a, b in zip(row, row[1:])}
                    self.assertEqual(len(gaps), 1)
                    self.assertGreaterEqual(gaps.pop(), 1)
                    self.assertEqual(row[1][2], row[2][2])
                    self.assertLessEqual(row[3][2], row[2][2])

    def test_the_arrow_keeps_its_outline(self):
        """In two tones or one, every pixel is as opaque."""
        for name in ("default", "right_ptr", "center_ptr", "copy", "progress"):
            cursor = next(cursor for cursor in artwork.CURSORS if cursor.name == name)
            for shape in artwork.SHAPES:
                with self.subTest(cursor=name, shape=shape):
                    self.assertNotEqual(*(artwork.paint(cursor, LOOKS[look], shape)[0] for look in ("theme", "plain")))
                    two, one = (opacity(cursor, LOOKS[look], shape) for look in ("theme", "plain"))
                    self.assertLessEqual(max(abs(a - b) for left, right in zip(two, one) for a, b in zip(left, right)), 2)

    def test_only_colors_of_the_look(self):
        for name, look in LOOKS.items():
            for cursor in artwork.CURSORS:
                for shape in artwork.SHAPES:
                    used = set(re.findall('"(#[^"]*)"', "".join(artwork.paint(cursor, look, shape))))
                    self.assertLessEqual(used, set(look), f"{cursor.name}, {name}")

    def test_the_comet_goes_around(self):
        moving = {cursor.name: cursor.frames for cursor in artwork.CURSORS if cursor.delay}
        self.assertEqual(moving, {"wait": artwork.FRAMES, "progress": artwork.FRAMES})
        # The comet moves inside a steady outline, even at the smallest sizes.
        for cursor in artwork.CURSORS:
            if cursor.name not in moving:
                continue
            for size in (16, 24, 38, 96, 384):
                with self.subTest(cursor=cursor.name, size=size):
                    frames = artwork.paint(cursor, LOOKS["black"], "rounded", size)
                    outlines = {bytes(render.draw(frame, size).get_data())[3::4] for frame in frames}
                    self.assertEqual(len(outlines), 1)


if __name__ == "__main__":
    unittest.main()
