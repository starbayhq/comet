"""The desktop a story plays on, seen from inside. Started by run.sh."""

from pathlib import Path
import json
import os
import re
import subprocess
import sys
import time

from pointer import Pointer

HOME, OUT = Path.home(), Path("/home/out")
ICONS = HOME / ".local/share/icons"
CONFIG = HOME / ".config/comet/config.json"


def sh(command, works=True):
    done = subprocess.run(["bash", "-c", command], capture_output=True, text=True, timeout=90)
    assert (done.returncode == 0) == works, f"{command}: {done.stdout}{done.stderr}"
    return done.stdout.strip()


def until(what, wanted=True, seconds=10):
    end = time.monotonic() + seconds
    while (value := what()) != wanted and not (wanted is True and value):
        assert time.monotonic() < end, f"wanted {wanted!r}, got {value!r}"
        time.sleep(0.05)
    return value


def cursor():
    """The theme that GTK apps are told to use, and its size."""
    return sh("gsettings get org.gnome.desktop.interface cursor-theme").strip("'"), \
        int(sh("gsettings get org.gnome.desktop.interface cursor-size"))


def themes():
    """The ones that Hyprland can see."""
    return sorted(manifest.parent.name for manifest in ICONS.glob("*/manifest.hl"))


def ours():
    """Comet's theme, once it's the only one and everything agrees on it."""
    def settled():
        now = themes()
        return len(now) == 1 and cursor()[0] == now[0] and now[0]
    return until(settled)


def changes(what):
    """Wait for the desktop and Comet's settings panel to agree on the new theme."""
    before = ours()
    what()
    until(lambda: themes() not in ([], [before]) and cursor()[0] != before)
    after = ours()
    # A command updates GTK before the shell sees the settings file change.
    until(lambda: (status().get("live") or {}).get("theme"), after)
    return after


def stays(what):
    before = ours()
    what()
    time.sleep(1.5)
    assert ours() == before


def restored():
    until(lambda: cursor() == ("default", 24))
    # Omarchy has a folder of its own there.
    until(lambda: {path.name for path in ICONS.iterdir()} - {"hicolor"} if ICONS.exists() else set(), set())


def status(): return json.loads(sh("omarchy-shell comet status"))
def fill(): return until(lambda: status().get("fill"))
def comet(command): return lambda: sh("comet " + command)
def theme(name): return lambda: sh("omarchy theme set " + name)
def note(words): print(f"{time.monotonic() - began:6.1f}  {words}", flush=True)


def settings(): return json.loads(CONFIG.read_text())


def picture(name):
    sh(f"grim -c {OUT}/{name}.png")


def layers():
    found = json.loads(sh("hyprctl -j layers"))
    return {layer["namespace"]: layer for output in found.values() for level in output["levels"].values() for layer in level}


def click(x, y):
    """At a place on the settings card, from its left and top."""
    card = layers()["comet-settings"]
    return lambda: pointer.click(card["x"] + x, card["y"] + y)


began = time.monotonic()
until(cursor, ("default", 24))
# It fails for the browser, which isn't there.
sh("omarchy theme set tokyo-night || true")
sh("""hyprctl dispatch 'hl.dsp.exec_cmd("omarchy-launch-shell")'""")
until(lambda: subprocess.run(["omarchy-shell", "shell", "ping"], capture_output=True).returncode, 0, seconds=20)
pointer = Pointer(1200, 750)
# A keyboard that stays, as a desktop has. Otherwise each wtype brings its own,
# and its first key is gone before a window knows of it.
subprocess.Popen(["wtype", "-s", "600000", "-k", "Shift_L"])
pointer.move(300, 300)
time.sleep(1)
sh("/home/tree/bin/comet install")
black = ours()
note("installed")

exec(compile(Path(f"/home/tree/tests/desktop/stories/{sys.argv[1]}.py").read_text(), sys.argv[1] + ".py", "exec"))

log = (OUT / "shell.log").read_text() + (OUT / "hyprland.log").read_text()
wrong = [line for line in log.splitlines() if re.search("comet|hyprcursor", line, re.I)
         and re.search("WARN|ERR|failed", line) and "outside of the config folder" not in line and "'blue'" not in line]
assert not wrong, "\n".join(wrong)
note("done")
