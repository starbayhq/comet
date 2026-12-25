# On the card.
sh("comet follow")
sh("comet settings")
until(lambda: "comet-settings" in layers())
time.sleep(0.8)
picture("settings-theme")

# Looking at Custom and leaving an incomplete edit must keep following the theme.
click(452, 279)()
stays(lambda: sh("wtype abc -k Tab"))
assert settings()["color"] == "theme" and not status()["error"]

changes(click(82, 241)); assert settings()["color"] == "black"
changes(click(194, 374)); assert settings()["shape"] == "sharp"
changes(click(442, 374)); assert settings()["finish"] == "plain"
changes(click(325, 374)); assert settings()["finish"] == "comet"
time.sleep(0.5); picture("settings-black")
changes(click(38, 279)); assert settings()["color"] == status()["swatches"][0]
changes(click(76, 279)); assert settings()["color"] == status()["swatches"][1]
time.sleep(0.5); picture("settings-palette")
# Replace the selected color with or without a #. A partial edit stays local.
click(452, 279)()
stays(lambda: sh("wtype F08"))
assert settings()["color"] == status()["swatches"][1] and not status()["error"]
changes(lambda: sh("wtype 080")); assert settings()["color"] == "#f08080"
changes(lambda: sh("wtype -M ctrl -k a -m ctrl '#1a8F93'")); assert settings()["color"] == "#1a8f93"
changes(click(352, 241)); assert settings()["color"] == "theme"
click(452, 279)()
changes(lambda: sh("wtype -k Return")); assert settings()["color"] == "#1a8f93"
picture("settings-custom")
# The slider.
card = layers()["comet-settings"]
changes(lambda: pointer.drag((card["x"] + 75, card["y"] + 467), (card["x"] + 150, card["y"] + 467)))
size = settings()["size"]
assert 30 < size < 50 and cursor()[1] == size, size
changes(click(475, 471)); assert settings()["size"] is None and cursor()[1] == 24
# Closing immediately after a run of keys must still save the last size.
changes(lambda: sh("wtype -k Home -k Right -k Right -k Escape"))
until(lambda: "comet-settings" not in layers())
assert settings()["size"] == 18 and cursor()[1] == 18
sh("comet settings"); until(lambda: "comet-settings" in layers()); time.sleep(0.8)
click(482, 30)(); restored(); assert settings()["on"] is False
time.sleep(0.5); picture("settings-off")
click(482, 30)(); ours(); assert cursor()[1] == 18
# The keys reach everything too: the first Tab goes to the switch.
sh("wtype -k Tab -k space"); restored(); sh("wtype -k space"); ours()
sh("wtype -k Escape"); until(lambda: "comet-settings" not in layers())
sh("comet settings"); until(lambda: "comet-settings" in layers()); time.sleep(0.8)
click(-60, -60)(); until(lambda: "comet-settings" not in layers())
