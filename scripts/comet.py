"""Comet's settings, and the command that changes them."""

from hashlib import sha256
from pathlib import Path
import json
import os
import re
import shutil
import sys
import time

import artwork
import desktop
from desktop import ID, Problem, run
import palette

HELP = """Usage: comet <command>

  settings               Open the settings
  status                 Show what your cursor is now

  black                  Black and gray with a white edge
  follow                 The colors of your Omarchy theme, also when you switch
  fixed [color]          A color of your own, like '#ffab73', or the one you see now
  shape <shape>          rounded or sharp
  finish <finish>        comet (an arrow with a light and a dark side) or plain
  size <pixels>          16 to 96, or auto for the size of your desktop

  default                Go back to the cursor you had before Comet
  on                     Use Comet again, with the settings you had
  apply                  Draw the cursor again

  install                Turn Comet on in Omarchy, and add this command
  uninstall              Go back to your own cursor, and remove Comet"""

ROOT = Path(__file__).resolve().parent.parent
CONFIG = desktop.HOME / ".config/comet/config.json"
PLUGINS = desktop.HOME / ".config/omarchy/plugins"
COMMAND = desktop.HOME / ".local/bin/comet"
FINISHES = ("comet", "plain")
USUAL = {"on": True, "color": "black", "shape": "rounded", "finish": "comet", "size": None}
SMALLEST, LARGEST = 16, 96
# What Omarchy's display settings offer, so that a new scale has its size ready.
SCALES = (1, 1.25, 1.6, 2, 3, 4)


# Settings

def check(config):
    if not isinstance(config, dict):
        raise Problem(f"{CONFIG} should hold a JSON object.")
    config = USUAL | config
    if not isinstance(config["on"], bool):
        raise Problem("'on' should be true or false.")
    if config["color"] not in ("black", "theme"):
        config["color"] = palette.hex_color(palette.rgb(config["color"]))
    for key, choices in (("shape", tuple(artwork.SHAPES)), ("finish", FINISHES)):
        if config[key] not in choices:
            raise Problem(f"The {key} should be {' or '.join(choices)}, not {config[key]!r}.")
    size = config["size"]
    if size is not None and (type(size) is not int or not SMALLEST <= size <= LARGEST):
        raise Problem(f"The size should be a whole number from {SMALLEST} to {LARGEST}, not {size!r}.")
    return config


def read_config():
    try:
        return check(json.loads(CONFIG.read_text()))
    except FileNotFoundError:
        return dict(USUAL)
    except ValueError as error:
        raise Problem(f"{CONFIG} can't be used: {error}") from None


def change(new):
    """Saves new settings and puts them to use."""
    with desktop.alone():
        config = check(read_config() | new)
        desktop.write(CONFIG, json.dumps(config, indent=2) + "\n")
        apply(config)


# The cursor

def looks(config):
    """The one to use, and what each finish looks like."""
    # Only then does it need a theme that can be read.
    theme = palette.current() if config["color"] == "theme" else None
    both = [palette.look(config["color"], theme, plain) for plain in (False, True)]
    return [both[FINISHES.index(config["finish"])], *both]


def usual_size():
    for name in ("HYPRCURSOR_SIZE", "XCURSOR_SIZE"):
        if os.environ.get(name, "").isdecimal() and int(os.environ[name]) > 0:
            return int(os.environ[name])
    return 24


def monitor_scales():
    """Hyprland rounds a scale to two decimals when it prints it. It really is
    a number of 120ths, so this gives each one that it could be."""
    printed = [monitor["scale"] for monitor in json.loads(run("hyprctl", "-j", "monitors"))]
    return {step / 120 for scale in printed for step in range(int(scale * 120) - 1, int(scale * 120) + 3)
            if step > 0 and abs(step / 120 - scale) < 0.00501}


def pixels(size, scale):
    """The size Hyprland asks for on a monitor."""
    return int(size * scale + 0.5)


def recipe(config):
    """Everything a cursor theme is made from, and a name that goes with only that.
    Apps remember a theme by its name, so a different one needs another name."""
    size = config["size"] or usual_size()
    wanted = {pixels(size, scale) for scale in monitor_scales()}
    plan = {"shape": config["shape"], "looks": looks(config), "wanted": sorted(wanted),
            "sizes": sorted(wanted | {pixels(size, scale) for scale in SCALES})}
    engine = b"".join((ROOT / "scripts" / file).read_bytes() for file in ("artwork.py", "render.py"))
    digest = sha256(engine + json.dumps(plan).encode()).hexdigest()
    return desktop.PREFIX + digest[:10], size, plan


def apply(config, again=False):
    """Makes the desktop match the settings. Does nothing if it already does."""
    if not config["on"]:
        if desktop.read_state() or desktop.themes():
            desktop.restore()
        return
    name, size, plan = recipe(config)
    live = {"theme": name, "size": size, "session": os.environ.get("HYPRLAND_INSTANCE_SIGNATURE")}
    folder = desktop.ICONS / name
    if (folder.exists() or folder.is_symlink()) and not desktop.made(name):
        raise Problem(f"Comet can't replace {folder}. It belongs to another theme.")
    # Know what to restore before making another theme visible to Hyprland.
    before = desktop.setting("cursor-theme")
    ready = (folder / "manifest.hl").exists()
    if (ready and not again and desktop.read_state().get("live") == live
            and before == name and desktop.setting("cursor-size") == str(size)):
        return
    if again or not ready:
        try:
            import render
        except (ImportError, ValueError) as missing:
            raise Problem(f"Comet can't draw ({missing}). Install what it needs with: "
                          "omarchy pkg add python-gobject python-cairo librsvg") from None
        desktop.publish(name, lambda folder: render.theme(folder, **plan))
    desktop.use(name, size, before)


def status(error=None):
    """What the settings show."""
    try:
        config = read_config()
    except Problem as problem:
        config, error = dict(USUAL), error or str(problem)
    now = dict(config, error=error, fill=None, swatches=[], usual_size=usual_size(), live=None, pictures=None)
    try:
        now["swatches"] = palette.swatches(palette.current())
    except ValueError:
        pass  # Which only matters if the color comes from there.
    try:
        now["fill"] = looks(config)[0].fill
    except ValueError as problem:
        now["error"] = error or str(problem)
    live = desktop.read_state().get("live")
    if live and (desktop.ICONS / live["theme"] / "manifest.hl").exists():
        now["live"] = live
        now["pictures"] = str(desktop.ICONS / live["theme"] / "pictures")
    return now


def describe():
    now = status()
    if now["error"]:
        print(now["error"], file=sys.stderr)
    if not now["on"]:
        print("Comet is off. Turn it on with: comet on")
    elif not now["live"]:
        print("Comet is on, but your cursor isn't drawn yet. Draw it with: comet apply")
    else:
        color = {"black": "black and gray", "theme": f"{now['fill']}, from your theme"}.get(now["color"], now["color"])
        print(f"Comet is on.\n\n  color    {color}\n  shape    {now['shape']}"
              f"\n  finish   {now['finish']}\n  size     {now['live']['size']}")
        for monitor in json.loads(run("hyprctl", "-j", "monitors")):
            print(f"           {pixels(now['live']['size'], monitor['scale'])} pixels on {monitor['name']}")
    if not desktop.enabled():
        print("\nOmarchy doesn't run Comet, so your cursor can't change with your theme."
              "\nTurn it on with: comet install")
    return 1 if now["error"] else 0


# Installing

def shell(*command):
    try:
        return run("omarchy-shell", *command)
    except Problem:
        return ""


def wait_for(done):
    for _ in range(100):
        if done():
            return True
        time.sleep(0.1)
    return False


def links():
    """Where this folder is linked in as a plugin."""
    return [path for path in PLUGINS.glob(ID + "*") if path.is_symlink() and path.resolve() == ROOT]


def command_is_ours():
    """Whether the link leads to a Comet, or to where the plugin was before it was
    moved or removed. Any other link that leads nowhere can be yours."""
    if not COMMAND.is_symlink():
        return False
    target = COMMAND.resolve()
    if target.parts[-2:] != ("bin", "comet"):
        return False
    folder = target.parent.parent
    try:
        if json.loads((folder / "manifest.json").read_text())["id"] == ID:
            return True
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return folder in {path.resolve() for path in (PLUGINS / ID, *PLUGINS.glob(ID + "*"))}


def install():
    if not shell("shell", "listPlugins"):
        raise Problem("Omarchy's shell isn't running.")
    # First, because the old plugin link says where a moved checkout was.
    right = COMMAND.is_symlink() and COMMAND.resolve() == ROOT / "bin/comet"
    replace = command_is_ours() or not (COMMAND.exists() or COMMAND.is_symlink())
    plugin = PLUGINS / ID
    if ROOT.parent != PLUGINS and not links():
        if plugin.is_symlink():
            plugin.unlink()  # To a checkout that was moved, or to another one.
        elif plugin.exists():
            raise Problem(f"There is another Comet in {plugin}. Remove it with: omarchy plugin remove {ID}")
        PLUGINS.mkdir(parents=True, exist_ok=True)
        plugin.symlink_to(ROOT)
        print(f"Linked {plugin} to {ROOT}")
    if replace and not right:
        COMMAND.parent.mkdir(parents=True, exist_ok=True)
        COMMAND.unlink(missing_ok=True)
        COMMAND.symlink_to(ROOT / "bin/comet")
        print(f"Linked {COMMAND}")
    elif not replace:
        print(f"Kept your own {COMMAND}. For this one, run {ROOT / 'bin/comet'}")

    shell("shell", "rescanPlugins")
    if not wait_for(lambda: f'"{ID}"' in shell("shell", "listPlugins")):
        raise Problem("Omarchy doesn't see the plugin. Check it with: omarchy plugin validate " + str(ROOT))
    run("omarchy", "plugin", "enable", ID)
    if not wait_for(lambda: shell("comet", "ping") == "ok"):
        raise Problem("Comet didn't start. Omarchy's log says why: qs log -n -p /usr/share/omarchy/shell")
    with desktop.alone():
        apply(read_config())
    return describe()


def uninstall():
    # Off first, so that nothing draws the cursor again on the way out.
    if desktop.enabled():
        run("omarchy", "plugin", "disable", ID)
    with desktop.alone():
        desktop.restore()
    print("Your cursor is what it was before Comet.")
    if COMMAND.is_symlink() and COMMAND.resolve() == ROOT / "bin/comet":
        COMMAND.unlink()
        print(f"Removed {COMMAND}")
    for link in links():
        link.unlink()
        print(f"Removed {link}")
    if ROOT.parent == PLUGINS:
        shutil.rmtree(ROOT)
        print(f"Removed {ROOT}")
    shell("shell", "rescanPlugins")
    print(f"Your settings are still in {CONFIG}")


def main(command):
    match command:
        case [] | ["help" | "-h" | "--help"]:
            print(HELP)
        case ["settings"]:
            if shell("comet", "settings") != "ok":
                raise Problem("Comet isn't running in Omarchy's shell. Start it with: comet install")
        case ["status"]:
            return describe()
        case ["black"]:
            change({"on": True, "color": "black"})
        case ["follow"]:
            change({"on": True, "color": "theme"})
        case ["fixed"]:
            change({"on": True, "color": looks(read_config())[0].fill})
        case ["fixed", color]:
            change({"on": True, "color": color if color.startswith("#") else "#" + color})
        case ["shape", shape]:
            change({"shape": shape.lower()})
        case ["finish", finish]:
            change({"finish": finish.lower()})
        case ["size", "auto"]:
            change({"size": None})
        case ["size", size] if re.fullmatch("[0-9]{1,4}", size):
            change({"size": int(size)})
        case ["default"]:
            change({"on": False})
            print("Your cursor is what it was before Comet. Turn Comet on again with: comet on")
        case ["on"]:
            change({"on": True})
        case ["apply"]:
            with desktop.alone():
                apply(read_config(), again=True)
        case ["install"]:
            return install()
        case ["uninstall"]:
            uninstall()
        case ["sync", *new]:
            # For the shell: saves the settings it has, if any, and says how it went.
            error = None
            try:
                if new or not CONFIG.exists():
                    change(json.loads(new[0]) if new else {})
                else:
                    with desktop.alone():
                        apply(read_config())
            except (Problem, ValueError, OSError, RuntimeError) as problem:
                error = str(problem)
            print(json.dumps(status(error)))
        case _:
            raise Problem(f"Comet doesn't know '{' '.join(command)}'. See: comet help")
    return 0


def cli():
    try:
        return main(sys.argv[1:])
    except (Problem, ValueError, OSError, RuntimeError) as problem:
        print(f"comet: {problem}", file=sys.stderr)
        return 1
