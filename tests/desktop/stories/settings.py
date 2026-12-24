# On the card.
sh("comet follow")
sh("comet settings")
until(lambda: "comet-settings" in layers())
time.sleep(0.8)
picture("settings-theme")

changes(click(82, 241)); assert settings()["color"] == "black"
changes(click(194, 336)); assert settings()["shape"] == "sharp"
changes(click(442, 336)); assert settings()["finish"] == "plain"
changes(click(325, 336)); assert settings()["finish"] == "comet"
time.sleep(0.5); picture("settings-black")
changes(click(294, 241)); assert settings()["color"] == status()["swatches"][0]
time.sleep(0.5); picture("settings-own")
changes(click(75, 279)); assert settings()["color"] == status()["swatches"][1]
# The slider, which is lower now.
card = layers()["comet-settings"]
changes(lambda: pointer.drag((card["x"] + 75, card["y"] + 467), (card["x"] + 150, card["y"] + 467)))
size = settings()["size"]
assert 30 < size < 50 and cursor()[1] == size, size
click(482, 30)(); restored(); assert settings()["on"] is False
time.sleep(0.5); picture("settings-off")
click(482, 30)(); ours(); assert cursor()[1] == size
# The keys reach everything too: the first Tab goes to the switch.
sh("wtype -k Tab -k space"); restored(); sh("wtype -k space"); ours()
sh("wtype -k Escape"); until(lambda: "comet-settings" not in layers())
sh("comet settings"); until(lambda: "comet-settings" in layers()); time.sleep(0.8)
click(-60, -60)(); until(lambda: "comet-settings" not in layers())
