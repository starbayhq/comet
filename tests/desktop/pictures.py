# The pictures of the settings in the guides:
#   THEME=<folder> run.sh <folder for pictures> ../pictures
sh("omarchy theme set extra || true")
sh("comet follow")
sh("comet settings")
until(lambda: "comet-settings" in layers())
time.sleep(1)
card = layers()["comet-settings"]
sh(f"grim -g '{card['x']},{card['y']} {card['w']}x{card['h']}' {OUT}/settings.png")
