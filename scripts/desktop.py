"""Puts a cursor theme on the desktop, and puts back the one before it.

The shell keeps the text of this file in memory, and runs it when Comet is
turned off or removed. By then the files may be gone, so it stands on its own
and needs nothing but Python."""

from contextlib import contextmanager
from pathlib import Path
import fcntl
import json
import os
import re
import secrets
import shutil
import subprocess
import time

ID = "starbay.comet"
PREFIX = "Comet-"
ABOUT = "The cursors of Comet for Deck"
HOME = Path.home()
# hyprcursor and libXcursor both look here, whatever XDG_DATA_HOME says.
ICONS = HOME / ".local/share/icons"
# Apps that don't know which cursor to use take the one named "default".
DEFAULT = ICONS / "default/index.theme"
MARK = "# Made by Comet for Deck\n"
STATE = HOME / ".local/state/comet"
# Names each folder a theme is being built in, for as long as it is there.
BUILDING = STATE / "building"
SCHEMA = "org.gnome.desktop.interface"


class Problem(Exception):
    """Something the user can read and act on."""


def run(*command):
    try:
        done = subprocess.run(command, capture_output=True, text=True, timeout=15)
    except FileNotFoundError:
        raise Problem(f"{command[0]} isn't installed.") from None
    except subprocess.TimeoutExpired:
        raise Problem(f"{command[0]} didn't answer.") from None
    if done.returncode:
        raise Problem(f"{command[0]}: {(done.stderr or done.stdout).strip() or 'it failed'}")
    return done.stdout.strip()


def setting(key, value=None):
    if value is None:
        return run("gsettings", "get", SCHEMA, key).strip("'")
    return run("gsettings", "set", SCHEMA, key, str(value))


def hyprland(name, size):
    answer = run("hyprctl", "setcursor", name, str(size))
    if answer != "ok":
        raise Problem(f"Hyprland didn't take the cursor: {answer}")


@contextmanager
def alone():
    """One at a time, whoever asks: the shell, a terminal or both."""
    STATE.mkdir(parents=True, exist_ok=True)
    with (STATE / "lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def write(file, text):
    """Replaces a file in one step."""
    file.parent.mkdir(parents=True, exist_ok=True)
    new = file.with_name(f".{file.name}.{os.getpid()}")
    new.write_text(text)
    new.replace(file)


def read_state():
    try:
        state = json.loads((STATE / "state.json").read_text())
    except (FileNotFoundError, ValueError):
        return {}
    return state if isinstance(state, dict) else {}


def write_state(state):
    write(STATE / "state.json", json.dumps(state, indent=2) + "\n")


def made(name):
    """The index stays with a retired theme even after its manifest is gone."""
    if not re.fullmatch(PREFIX + "[0-9a-f]{10}", name):
        return False
    folder = ICONS / name
    index = folder / "index.theme"
    if folder.is_symlink() or index.is_symlink() or not index.is_file():
        return False
    try:
        return index.read_text().startswith(f"[Icon Theme]\nName={name}\nComment={ABOUT}\n")
    except (OSError, UnicodeDecodeError):
        return False


def selected(name, state):
    # A deleted theme can still be the one GTK is set to use.
    live = state.get("live") or {}
    return made(name) or (name == live.get("theme") and not (ICONS / name).exists())


def themes():
    return [path for path in ICONS.glob(PREFIX + "*") if made(path.name)]


def discard(folder):
    """Hyprland takes the first theme with a manifest when it starts, so that
    goes first."""
    (folder / "manifest.hl").unlink(missing_ok=True)
    shutil.rmtree(folder)


def default_is_ours():
    try:
        return DEFAULT.read_text().startswith(MARK)
    except (OSError, UnicodeDecodeError):
        return False


def clear_building():
    """Removes the folder of a run that ended or was cut off, and no other.
    Gives the names of those it couldn't remove, to try again next time."""
    try:
        names = BUILDING.read_text().split()
    except (FileNotFoundError, UnicodeDecodeError):
        names = []
    left = []
    for name in names:
        if re.fullmatch(r"\.comet-[0-9a-f]{16}", name):
            shutil.rmtree(ICONS / name, ignore_errors=True)
            if os.path.lexists(ICONS / name):
                left.append(name)
    if left:
        write(BUILDING, "\n".join(left) + "\n")
    else:
        BUILDING.unlink(missing_ok=True)
    return left


def publish(name, build):
    """Has a theme built out of sight, and only then moves it in place."""
    left = clear_building()
    staging = ICONS / f".comet-{secrets.token_hex(8)}"
    # Named first, so that the next run finds it wherever this one is cut off.
    write(BUILDING, "\n".join([*left, staging.name]) + "\n")
    try:
        staging.mkdir(parents=True)
        build(staging / name)
        old = ICONS / name
        if old.is_dir():
            old.rename(staging / "old")
        (staging / name).rename(ICONS / name)
    finally:
        clear_building()


def use(name, size, before):
    """Switches the desktop to a theme of ours that is in place."""
    state = read_state()
    live = state.get("live") or {}
    try:
        if not selected(before, state):
            state["before"] = {"theme": before, "size": int(setting("cursor-size"))}
        write_state(state)
        hyprland(name, size)
    except BaseException:
        if name not in (before, live.get("theme")):
            discard(ICONS / name)
        raise

    # The desktop can now be using this theme. Keep it, and its ownership
    # information, even if a later write fails before we record it as live.
    setting("cursor-size", size)
    setting("cursor-theme", name)
    if default_is_ours() or not DEFAULT.parent.exists():
        write(DEFAULT, f"{MARK}[Icon Theme]\nName=Default\nInherits={name},Adwaita\n")

    if live.get("theme") != name:
        state["last"] = live.get("theme")
    state["live"] = {"theme": name, "size": size, "session": os.environ.get("HYPRLAND_INSTANCE_SIGNATURE")}
    write_state(state)
    for theme in themes():
        if theme.name == state.get("last"):
            # An open app may still draw its cursors from the last one.
            (theme / "manifest.hl").unlink(missing_ok=True)
            shutil.rmtree(theme / "hyprcursors", ignore_errors=True)
        elif theme.name != name:
            discard(theme)


def restore():
    """Takes every trace of Comet off the desktop. Its settings stay."""
    state = read_state()
    before = state.get("before") or {}
    theme, size = before.get("theme") or "default", before.get("size") or 24
    in_use = selected(setting("cursor-theme"), state)
    # Before Hyprland switches, because it may choose from the themes it finds.
    for ours in themes():
        discard(ours)
    clear_building()
    if default_is_ours():
        DEFAULT.unlink()
        if not any(DEFAULT.parent.iterdir()):
            DEFAULT.parent.rmdir()
    if in_use:
        setting("cursor-size", size)
        setting("cursor-theme", theme)
        if "HYPRLAND_INSTANCE_SIGNATURE" in os.environ:
            # With no name, Hyprland chooses the way it does when it starts.
            hyprland(os.environ.get("HYPRCURSOR_THEME") or ("" if theme == "default" else theme), size)
    (STATE / "state.json").unlink(missing_ok=True)


def enabled():
    """Whether Omarchy is set to run Comet, and has it."""
    folder = HOME / ".config/omarchy"
    if not any((plugin / "manifest.json").exists() for plugin in folder.glob(f"plugins/{ID}*")):
        return False
    try:
        plugins = json.loads((folder / "shell.json").read_text()).get("plugins", [])
    except FileNotFoundError:
        return False
    except (OSError, ValueError, AttributeError):
        # Half written, perhaps. That's no reason to take the cursor away.
        return True
    return any(isinstance(plugin, dict) and plugin.get("id") == ID for plugin in plugins)


if __name__ == "__main__":
    # The shell stopped running Comet. It does that to start again as well, and
    # it may not have saved yet that Comet is off, so look for a moment.
    for _ in range(12):
        if not enabled():
            break
        time.sleep(0.25)
    with alone():
        if not enabled():
            restore()
