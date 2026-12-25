"""Real themes, loaded by the libraries that Hyprland and apps load them with."""

from pathlib import Path
import re
import tempfile
import unittest
import zipfile

from common import NIGHT, ROOT, native
import artwork
import palette
import render

# 24 at the scales of Omarchy's display settings, of which 1.6 is in use.
SIZES, WANTED = [24, 30, 38, 48, 72, 96], [38]


class Theme(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.homes = {}
        look, plain = palette.look("theme", NIGHT), palette.look("theme", NIGHT, True)
        for shape in artwork.SHAPES:
            cls.homes[shape] = Path(cls.temporary.name) / shape
            folder = cls.homes[shape] / ".local/share/icons/Comet-test"
            render.theme(folder, shape, (look, look, plain), WANTED, SIZES)

    def test_every_cursor_at_every_size(self):
        made = {name: cursor for cursor in artwork.CURSORS for name in (cursor.name, *cursor.aliases)}
        wanted = [(name, size) for name in made for size in SIZES]
        for shape in artwork.SHAPES:
            hyprland = native("hyprcursor", self.homes[shape], "Comet-test", wanted)
            apps = native("xcursor", self.homes[shape], "Comet-test", wanted)
            for (name, size), here, there in zip(wanted, hyprland, apps, strict=True):
                with self.subTest(shape=shape, name=name, size=size):
                    cursor = made[name]
                    hot = list(render.hot_spot(cursor, size))
                    self.assertEqual((len(here), len(there)), (cursor.frames,) * 2)
                    for a, b in zip(here, there):
                        self.assertEqual((a["size"], a["width"], a["height"], a["blank"]), (size, size, size, False))
                        self.assertEqual(a["hash"], b["hash"])
                        self.assertEqual((b["size"], b["hot"], b["delay"]), (size, hot, cursor.delay))
                        if cursor.delay:
                            self.assertEqual(a["delay"], cursor.delay)
                        # hyprcursor has one hot spot for all sizes. It's exact where it's used,
                        # and elsewhere still well inside the tip.
                        near = 0 if size in WANTED else max(1, size // 36)
                        self.assertLessEqual(max(abs(x - y) for x, y in zip(a["hot"], hot)), near)
                    if cursor.delay:
                        self.assertEqual(len({frame["hash"] for frame in here}), cursor.frames, "it moves")

    def test_pointing_on_two_displays(self):
        # A 20 px hand at 125% and 200%. Only a small range of fractions
        # puts the fingertip on pixel 8 at one scale and 14 at the other.
        with tempfile.TemporaryDirectory() as home:
            folder = Path(home) / ".local/share/icons/Comet-test"
            render.theme(folder, "rounded", (palette.look("black"),) * 3, [25, 40], [20, 25, 32, 40, 60, 80])
            wanted = [("pointer", 25), ("pointer", 40)]
            for library in ("hyprcursor", "xcursor"):
                with self.subTest(library=library):
                    frames = native(library, home, "Comet-test", wanted)
                    self.assertEqual([images[0]["hot"] for images in frames], [[8, 2], [14, 3]])

    def test_no_size_is_without_an_image(self):
        """Hyprland asks for 0 as it starts, and crashes without an image."""
        wanted = [(name, size) for name in ("left_ptr", "default", "wait") for size in (0, 1, 23, 25, 40, 500)]
        for (name, size), frames in zip(wanted, native("hyprcursor", self.homes["rounded"], "Comet-test", wanted)):
            with self.subTest(name=name, size=size):
                self.assertTrue(frames)
                self.assertTrue(all(frame and not frame["blank"] and frame["size"] in SIZES for frame in frames))

    def test_hyprland_finds_it_without_a_name(self):
        self.assertTrue(native("hyprcursor", self.homes["rounded"], "", [("left_ptr", 38)])[0])

    def test_only_a_finished_theme_is_found(self):
        manifest = self.homes["sharp"] / ".local/share/icons/Comet-test/manifest.hl"
        text = manifest.read_text()
        manifest.unlink()
        try:
            self.assertIsNone(native("hyprcursor", self.homes["sharp"], "", [("left_ptr", 38)]))
        finally:
            manifest.write_text(text)

    def test_the_licenses_come_along(self):
        for shape in artwork.SHAPES:
            for name in ("LICENSE", "NOTICE.md"):
                made = self.homes[shape] / ".local/share/icons/Comet-test" / name
                self.assertEqual(made.read_text(), (ROOT / name).read_text())

    def test_sizes_are_drawn_not_resized(self):
        icons = self.homes["rounded"] / ".local/share/icons/Comet-test/hyprcursors"
        for file in icons.iterdir():
            with zipfile.ZipFile(file) as package:
                meta = package.read("meta.hl").decode()
                self.assertIn("resize_algorithm = none", meta)
                self.assertEqual(sorted(map(int, set(re.findall(r"define_size = (\d+)", meta)))), SIZES)
                self.assertEqual(set(package.namelist()) - {"meta.hl"}, set(re.findall(r"[\d-]+\.png", meta)))

    def test_a_damaged_file_does_not_crash_the_library(self):
        """After a power cut, for example. Comet waits for the disk to prevent it."""
        look = (palette.look("black"),) * 3
        for damage in (b"", b"PK\x03\x04 not a zip"):
            with tempfile.TemporaryDirectory() as home:
                folder = Path(home) / ".local/share/icons/Comet-test"
                render.theme(folder, "rounded", look, [24], [24])
                (folder / "hyprcursors/default.hlc").write_bytes(damage)
                native("hyprcursor", home, "Comet-test", [("left_ptr", 24)])


if __name__ == "__main__":
    unittest.main()
