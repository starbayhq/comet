from pathlib import Path
import json
import re
import unittest

from common import ROOT

QML = [ROOT / "Comet.qml", *(ROOT / "ui").glob("*.qml")]


class Source(unittest.TestCase):
    def test_text_is_never_markup(self):
        for file in QML:
            for text in re.findall(r"^\s*(?:Text|component \w+: Text) \{.*?^\s*\}", file.read_text(), re.S | re.M):
                self.assertIn("textFormat: Text.PlainText", text, file.name)
        self.assertIn("textFormat: Text.PlainText", (ROOT / "ui/Label.qml").read_text())

    def test_animations_follow_omarchy(self):
        for file in QML:
            for duration in re.findall(r"duration: (.*?)[;}]", file.read_text()):
                self.assertRegex(duration, r"^Style\.duration\(", file.name)

    def test_every_string_is_there_and_used(self):
        strings = json.loads((ROOT / "i18n/en.json").read_text())
        code = "".join(file.read_text() for file in QML)
        asked = set(re.findall(r'\bt\("([\w.]+)"\)', code))
        self.assertLessEqual(asked, set(strings))
        for name in set(strings) - asked:
            # Put together from a setting and its value.
            self.assertRegex(name, r"^(color|shape|finish|size)(\.\w+){0,2}$")

    def test_plugin(self):
        manifest = json.loads((ROOT / "manifest.json").read_text())
        self.assertEqual(manifest["id"], "starbay.comet")
        self.assertTrue((ROOT / manifest["entryPoints"]["service"]).is_file())
        self.assertIn(f"## {manifest['version']}", (ROOT / "CHANGELOG.md").read_text())
        # Omarchy takes no plugin with a link in it.
        self.assertEqual([path for path in ROOT.rglob("*") if path.is_symlink() and ".git" not in path.parts], [])

    def test_links_in_the_guides_lead_somewhere(self):
        for page in [*ROOT.glob("*.md"), *(ROOT / "docs").glob("*.md")]:
            for link in re.findall(r'\]\((?!https?:|#)([^)#]+)|(?:src|srcset|href)="(?!https?:|#)([^"#]+)"', page.read_text()):
                target = page.parent / (link[0] or link[1])
                self.assertTrue(target.exists(), f"{page.name}: {target}")


if __name__ == "__main__":
    unittest.main()
