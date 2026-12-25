"""What is left on the desktop when something goes wrong, and after Comet. The
commands it calls are stand-ins, and the home folder is a new one."""

from pathlib import Path
import json
import os
import subprocess
import tempfile
import unittest

from common import ROOT

GSETTINGS = """#!/bin/bash
[[ $1 == set ]] && { echo "$4" > "$HOME/set.$3"; exit; }
[[ $3 == cursor-size ]] && { cat "$HOME/set.$3"; exit; }
echo "'$(cat "$HOME/set.$3")'"
"""
HYPRCTL = """#!/bin/bash
[[ $1 == -j ]] && { echo '[{"name": "DP-1", "scale": 1.6}]'; exit; }
echo "$@" >> "$HOME/hyprctl.log"
[[ -e $HOME/broken ]] && { echo "no"; exit; }
echo ok
"""


class Undo(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name)
        self.icons = self.home / ".local/share/icons"
        self.write("bin/gsettings", GSETTINGS).chmod(0o755)
        self.write("bin/hyprctl", HYPRCTL).chmod(0o755)
        self.write("set.cursor-theme", "Mine\n")
        self.write("set.cursor-size", "30\n")
        self.write(".config/omarchy/plugins/starbay.comet/manifest.json", "{}")
        self.plugins({"id": "starbay.comet"})
        self.environment = {"HOME": str(self.home), "PATH": f"{self.home}/bin:/usr/bin",
                            "HYPRLAND_INSTANCE_SIGNATURE": "one", "HYPRCURSOR_SIZE": "24"}

    def write(self, name, text):
        file = self.home / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text)
        return file

    def plugins(self, *plugins):
        self.write(".config/omarchy/shell.json", json.dumps({"plugins": plugins}))

    def comet(self, *command, works=True):
        done = subprocess.run([ROOT / "bin/comet", *command], env=self.environment, capture_output=True, text=True)
        self.assertEqual(done.returncode == 0, works, done.stdout + done.stderr)
        self.assertNotIn("Traceback", done.stderr)
        return done.stdout + done.stderr

    def now(self): return (self.home / "set.cursor-theme").read_text().strip(), (self.home / "set.cursor-size").read_text().strip()
    def seen(self): return [file.parent.name for file in self.icons.glob("*/manifest.hl")]
    def asked(self): return (self.home / "hyprctl.log").read_text().splitlines()

    def test_default_brings_back_theme_and_size(self):
        self.comet("follow", works=False)  # There is no Omarchy theme here.
        self.assertEqual(self.now(), ("Mine", "30"))
        self.comet("black")
        self.assertEqual(self.now(), (self.seen()[0], "24"))
        self.comet("size", "48")
        self.comet("default")
        self.assertEqual(self.now(), ("Mine", "30"))
        self.assertEqual(self.asked()[-1], "setcursor Mine 30")
        self.assertEqual(list(self.icons.iterdir()), [])

    def test_a_cursor_chosen_since_then_is_kept(self):
        self.comet("black")
        self.write("set.cursor-theme", "Chosen\n")
        asked = len(self.asked())
        self.comet("default")
        self.assertEqual(self.now()[0], "Chosen")
        self.assertEqual(len(self.asked()), asked)

    def test_the_old_cursor_stays_when_the_new_one_is_refused(self):
        self.comet("black")
        before, seen = self.now(), self.seen()
        self.write("broken", "")
        self.assertIn("didn't take the cursor", self.comet("shape", "sharp", works=False))
        self.assertEqual((self.now(), self.seen()), (before, seen))
        (self.home / "broken").unlink()
        self.comet("apply")
        self.assertNotEqual(self.seen(), seen)
        self.assertEqual(len(self.seen()), 1)

    def test_the_first_time_can_fail_too(self):
        self.write("broken", "")
        self.comet("black", works=False)
        self.assertEqual((self.now(), self.seen()), (("Mine", "30"), []))

    def test_no_theme_is_published_if_gtk_cannot_say_what_to_restore(self):
        self.write("bin/gsettings", "#!/bin/bash\nexit 1\n")
        self.comet("black", works=False)
        self.comet("shape", "sharp", works=False)
        self.assertEqual(self.seen(), [])
        self.assertFalse((self.home / "hyprctl.log").exists())

    def test_failure_after_gtk_switches_keeps_the_selected_theme_and_the_way_back(self):
        # An existing, dangling link prevents writing default/index.theme.
        self.icons.mkdir(parents=True)
        default = self.icons / "default"
        default.symlink_to(self.home / "missing")
        self.comet("black", works=False)
        self.assertIn(self.now()[0], self.seen())
        # Even if the shell's automatic retry fails earlier this time.
        self.write("broken", "")
        self.assertTrue(json.loads(self.comet("sync"))["error"])
        self.assertIn(self.now()[0], self.seen())
        (self.home / "broken").unlink()
        self.comet("default")
        self.assertEqual(self.now(), ("Mine", "30"))
        self.assertEqual(self.asked()[-1], "setcursor Mine 30")
        self.assertTrue(default.is_symlink())

    def test_nothing_is_done_twice(self):
        self.comet("sync")
        asked = self.asked()
        self.comet("sync")
        self.assertEqual(self.asked(), asked)
        # But Hyprland and the settings start over with each login.
        self.environment["HYPRLAND_INSTANCE_SIGNATURE"] = "two"
        self.write("set.cursor-theme", "default\n")
        self.comet("sync")
        self.assertEqual(self.asked(), asked * 2)
        self.assertEqual(self.now()[0], self.seen()[0])

    def test_other_themes_are_left_alone(self):
        own = self.write(".local/share/icons/default/index.theme", "[Icon Theme]\nInherits=Mine\n")
        other = self.write(".local/share/icons/Mine/manifest.hl", "name = Mine\n")
        for command in ("black", "default", "on", "default"):
            self.comet(command)
            self.assertEqual(own.read_text(), "[Icon Theme]\nInherits=Mine\n")
            self.assertTrue(other.exists())

    def test_a_similar_name_does_not_make_a_theme_ours(self):
        other = self.write(".local/share/icons/Comet-Blue/manifest.hl", "name = Comet-Blue\n")
        similar = self.write(".local/share/icons/Comet-0123456789/index.theme", "[Icon Theme]\nName=My theme\n")
        self.write("set.cursor-theme", "Comet-Blue\n")
        self.comet("black")
        self.comet("shape", "sharp")
        self.comet("default")
        self.assertEqual(self.now(), ("Comet-Blue", "30"))
        self.assertEqual(other.read_text(), "name = Comet-Blue\n")
        self.assertEqual(similar.read_text(), "[Icon Theme]\nName=My theme\n")

    def test_a_collision_is_not_used_or_overwritten(self):
        self.comet("black")
        name = self.now()[0]
        self.comet("default")
        other = self.write(f".local/share/icons/{name}/manifest.hl", "name = Other\n")
        for command in ("on", "apply"):
            self.assertIn("can't replace", self.comet(command, works=False))
            self.assertEqual(other.read_text(), "name = Other\n")
            self.assertEqual(self.now(), ("Mine", "30"))

    def test_a_folder_named_like_the_one_it_draws_in_is_kept(self):
        own = self.write(".local/share/icons/.comet/mine.png", "mine")
        for command in ("black",), ("shape", "sharp"), ("default",), ("on",):
            self.comet(*command)
            self.assertEqual(own.read_text(), "mine", command)
        self.plugins()
        self.leave()
        self.assertEqual([file.name for file in self.icons.iterdir()], [".comet"])
        self.assertEqual(own.read_text(), "mine")

    def test_what_a_cut_off_run_left_is_removed_and_nothing_else(self):
        building = ".local/state/comet/building"
        for command in ("black", "default"):
            left = self.write(".local/share/icons/.comet-0123456789abcdef/Comet-1/index.theme", "").parents[1]
            self.write(building, left.name + "\n")
            self.comet(command)
            self.assertFalse(left.exists() or (self.home / building).exists(), command)
        # One that can't be removed yet is not forgotten.
        stuck = self.write(".local/share/icons/.comet-fedcba9876543210/Comet-1/index.theme", "").parent
        self.write(building, stuck.parent.name + "\n")
        if os.geteuid():
            stuck.chmod(0o500)
            self.addCleanup(lambda: stuck.exists() and stuck.chmod(0o700))
            for command in "black", "default":
                self.comet(command)
                self.assertEqual((self.home / building).read_text(), stuck.parent.name + "\n", command)
            stuck.chmod(0o700)
        self.comet("black")
        self.assertFalse(stuck.exists() or (self.home / building).exists())
        own = self.write(".local/share/icons/Mine/index.theme", "mine")
        for name in "Mine", "../icons/Mine", ".comet-0123456789abcdef/../Mine", "":
            self.write(building, name)
            self.comet("black")
            self.assertEqual(own.read_text(), "mine", name)

    def test_install_replaces_only_a_link_to_comet(self):
        self.write("bin/omarchy", "#!/bin/bash\n").chmod(0o755)
        self.write("bin/omarchy-shell", """#!/bin/bash
[[ $2 == ping ]] && echo ok || echo '[{"id": "starbay.comet"}]'
""").chmod(0o755)
        (self.home / ".config/omarchy/plugins/starbay.comet/manifest.json").unlink()
        (self.home / ".config/omarchy/plugins/starbay.comet").rmdir()
        command, ours, plugin = self.home / ".local/bin/comet", ROOT / "bin/comet", self.home / ".config/omarchy/plugins/starbay.comet"
        command.parent.mkdir(parents=True)
        self.write("copy/manifest.json", '{"id": "starbay.comet"}')
        self.write("other/manifest.json", '{"id": "someone.comet"}')
        for file in "copy/bin/comet", "other/bin/comet", "tool":
            self.write(file, "")
        for target, kept in (None, False), (ours, False), ("copy/bin/comet", False), (plugin / "bin/comet", False), \
                            ("moved/bin/comet", False), ("other/bin/comet", True), ("tool", True), ("gone", True), \
                            ("unplugged/bin/comet", True):
            with self.subTest(target):
                command.unlink(missing_ok=True)
                if target:
                    command.symlink_to(self.home / target)
                if target == "moved/bin/comet":
                    plugin.symlink_to(self.home / "moved")
                made = command.lstat().st_ino if target else None
                said = self.comet("install")
                self.assertEqual(command.readlink(), self.home / target if kept else ours)
                self.assertEqual("Kept your own" in said, kept)
                self.assertEqual(command.lstat().st_ino == made, kept or target == ours, "a link that is right stays")
                self.comet("uninstall")
                self.assertEqual(command.is_symlink(), kept)

    def test_restore_still_works_if_the_theme_has_gone(self):
        self.comet("black")
        (self.icons / self.now()[0]).rename(self.home / "moved")
        self.comet("default")
        self.assertEqual(self.now(), ("Mine", "30"))

    def test_apps_without_a_setting_get_it_too(self):
        self.comet("black")
        self.assertIn(f"Inherits={self.now()[0]},Adwaita", (self.icons / "default/index.theme").read_text())
        self.comet("default")
        self.assertFalse((self.icons / "default").exists())

    def leave(self):
        """What the shell runs when it stops running Comet, with the plugin's files gone."""
        text = (ROOT / "scripts/desktop.py").read_text()
        subprocess.run(["/usr/bin/python3", "-I", "-c", text], env=self.environment, check=True, timeout=30)

    def test_the_shell_may_start_again(self):
        self.comet("black")
        before = self.now()
        self.leave()
        self.assertEqual(self.now(), before)
        # Half saved is not a reason either.
        self.write(".config/omarchy/shell.json", '{"plugins": [')
        self.leave()
        self.assertEqual(self.now(), before)

    def test_turned_off_or_deleted(self):
        for gone in (lambda: self.plugins(),
                     lambda: (self.home / ".config/omarchy/plugins/starbay.comet/manifest.json").unlink()):
            self.comet("black")
            gone()
            self.leave()
            self.assertEqual(self.now(), ("Mine", "30"))
            self.assertEqual(list(self.icons.iterdir()), [])

    def test_settings_with_a_mistake(self):
        self.comet("black")
        before = self.now()
        for wrong in ('{', '[]', '{"size": "big"}', '{"size": true}', '{"size": 900}', '{"on": 1}', '{"shape": "round"}',
                      '{"color": 5}'):
            with self.subTest(wrong):
                file = self.write(".config/comet/config.json", wrong)
                answer = json.loads(self.comet("sync"))
                self.assertTrue(answer["error"])
                self.comet("shape", "sharp", works=False)
                self.assertEqual((self.now(), file.read_text()), (before, wrong))

    def test_settings_it_does_not_know_are_kept(self):
        file = self.write(".config/comet/config.json", '{"later": 1}')
        self.comet("fixed", "E06C75")
        self.assertEqual(json.loads(file.read_text()), {"on": True, "color": "#e06c75", "shape": "rounded",
                                                       "finish": "comet", "size": None, "later": 1})

    def test_what_a_size_may_be(self):
        for size in "15", "97", "0", "-1", "1e2", "24.5", "big", "", "99999":
            with self.subTest(size):
                self.comet("size", size, works=False)
        self.comet("size", "16")
        self.comet("size", "auto")
        self.assertEqual(self.now()[1], "24")


if __name__ == "__main__":
    unittest.main()
