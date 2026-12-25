# With the theme and the display.
picture("installed")
assert "Comet-" in (ICONS / "default/index.theme").read_text()
swatches = until(lambda: status().get("swatches"))
stays(theme("catppuccin-latte"))
until(lambda: status()["swatches"] != swatches)
note("black stays black in another theme")
fixed = status()["swatches"][1]
changes(comet(f"fixed '{fixed}'"))
stays(theme("gruvbox"))
assert fill() == fixed and fixed not in status()["swatches"]
stays(theme("catppuccin-latte"))
note("the palette follows the theme and a picked color stays fixed")

light = changes(comet("follow"))
# The accent, a step darker so that it stands out from the edge.
assert fill() == "#1d64ef", fill()
picture("follows-light")
dark = changes(theme("gruvbox"))
note("follows the theme")
picture("follows-dark")
# Only the last one stays for apps that are still open, without a manifest.
assert {path.name for path in ICONS.glob("Comet-*")} == {light, dark}

for name in ("nord", "rose-pine", "everforest"):
    subprocess.Popen(["omarchy", "theme", "set", name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).wait()
until(lambda: fill() == "#7fbbb3" and ours() != dark, seconds=20)
note("three themes in a row end with the last")

# A new scale has its own size, drawn for it.
changes(lambda: ((HOME / "scale").write_text("1.5"), sh("hyprctl reload")))
assert "36 pixels" in sh("comet status")
changes(lambda: ((HOME / "scale").write_text("1.6"), sh("hyprctl reload")))
# Omarchy's own way to change it, which tells nobody.
changes(lambda: sh("""hyprctl eval 'hl.monitor({ output = "WAYLAND-1", mode = "preferred", position = "auto", scale = 1.25 })'"""))
assert "30 pixels" in sh("comet status")
note("follows the display's scale")
