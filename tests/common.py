from pathlib import Path
import json
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "scripts"))

NIGHT = {"background": "#1e282b", "accent": "#ffab73", "bright_foreground": "#fff1d8", "red": "#fb948e",
         "yellow": "#e6bf7c", "green": "#a7c489", "blue": "#8fb4df"}
DAY = {"background": "#eff1f5", "accent": "#1e66f5", "foreground": "#4c4f69"}


def native(library, home, theme, wanted):
    """What a library gets for each (name, size), or None if it finds no theme."""
    environment = {"HOME": str(home), "PATH": os.environ["PATH"], "XDG_DATA_DIRS": "/nonexistent"}
    done = subprocess.run([sys.executable, "-I", ROOT / "tests/native.py", library, theme, json.dumps(wanted)],
                          env=environment, capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, f"{library} ended with {done.returncode}: {done.stderr}"
    return json.loads(done.stdout.splitlines()[-1])
