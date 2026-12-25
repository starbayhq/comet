from pathlib import Path
import tomllib
import unittest

from common import DAY, NIGHT
import palette
from palette import contrast, look, luminance, rgb


class Palette(unittest.TestCase):
    def shows(self, look, least):
        """Both sides of the arrow stand out from the edge around them, and from each other."""
        fill, edge, left, right = map(rgb, look[:4])
        self.assertIn(fill, (left, right))
        for side in left, right:
            self.assertGreaterEqual(contrast(side, edge) + 0.01, min(least, contrast(fill, edge)))
        self.assertGreaterEqual(contrast(fill, edge), least)
        self.assertGreaterEqual(luminance(left), luminance(right), "the light comes from the left")

    def test_black(self):
        found = look("black")
        self.assertEqual(found[:4], ("#141414", "#ffffff", "#666666", "#141414"))
        self.shows(found, 4.5)

    def test_every_theme_of_omarchy(self):
        themes = {"night": NIGHT, "day": DAY}
        for file in Path("/usr/share/omarchy/themes").glob("*/colors.toml"):
            themes[file.parent.name] = tomllib.loads(file.read_text())
        for name, theme in themes.items():
            with self.subTest(name):
                self.shows(look("theme", theme), 4.5)

    def test_any_color_of_your_own(self):
        for value in ("#000000", "#ffffff", "#767676", "#777777", "#787878", "#808080",
                      "#ff0000", "#1e282b", "#e06c75", "#0000ff", "#00ff00"):
            with self.subTest(value):
                found = look(value)
                self.assertEqual(found.fill, value)
                self.shows(found, 4.5)

    def test_there_are_always_two_sides(self):
        for value in ("#000000", "#141414", "#ffffff", "#f5f5f5"):
            with self.subTest(value):
                found = look(value)
                self.assertGreaterEqual(contrast(rgb(found.left), rgb(found.right)), palette.SIDES)
                self.assertGreaterEqual(min(contrast(rgb(side), rgb(found.edge)) for side in found[2:4]), 4.5)

    def test_the_light_side_comes_from_the_theme(self):
        """Also if the two are a little closer than usual, as in Catppuccin."""
        found = look("theme", {"background": "#1e1e2e", "accent": "#89b4fa", "color15": "#cdd6f4"})
        self.assertEqual(found.right, "#89b4fa")
        self.assertGreater(luminance(rgb(found.left)), luminance(rgb(found.right)))

    def test_accent_stays_if_it_can(self):
        self.assertEqual(look("theme", NIGHT).fill, "#ffab73")
        self.assertEqual(look("theme", NIGHT | {"accent": "#223033"}).edge, "#1e282b")

    def test_names_of_older_themes(self):
        numbered = {"color0": "#1e282b", "color4": "#ffab73", "color15": "#fff1d8"}
        self.assertEqual(look("theme", numbered)[:4], look("theme", NIGHT)[:4])

    def test_plain_has_one_color(self):
        for color in "black", "theme", "#e06c75":
            found = look(color, NIGHT, plain=True)
            self.assertEqual({found.fill}, {found.left, found.right})
            self.assertEqual(found.tail, found.fill)

    def test_says_what_is_wrong(self):
        with self.assertRaisesRegex(ValueError, "no accent"):
            look("theme", {"background": "#000000"})
        for wrong in "blue", "#fff", "#12345g", "", None, 5, "#1234567", "#ffab73\n":
            with self.subTest(wrong), self.assertRaisesRegex(ValueError, "is not a color"):
                look(wrong)

    def test_swatches(self):
        self.assertEqual(palette.swatches(NIGHT)[:3], ["#ffab73", "#fb948e", "#e6bf7c"])
        theme = NIGHT | {"orange": "#FFAA55", "brown": "#794A38", "cyan": "bad", "blue": "#ffAB73"}
        self.assertEqual(palette.swatches(theme),
                         ["#ffab73", "#fb948e", "#ffaa55", "#e6bf7c", "#a7c489", "#794a38", "#1e282b"])
        self.assertEqual(palette.swatches({"color0": "#111111", "color4": "#223344", "color1": "#ff0000"}),
                         ["#223344", "#ff0000", "#111111"])
        self.assertEqual(palette.swatches({}), [])


if __name__ == "__main__":
    unittest.main()
