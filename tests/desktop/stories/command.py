# The command.
changes(comet("size 40")); assert cursor()[1] == 40
changes(comet("size auto")); assert cursor()[1] == 24
changes(comet("shape sharp")); changes(comet("fixed e06c75")); assert fill() == "#e06c75"
sh("comet shape rounded"); sh("comet black"); assert ours() == black
sh("comet default"); restored()
sh("comet on"); assert ours() == black
sh("comet shape round", works=False); assert ours() == black
until(lambda: status()["shape"] == "rounded")
note("command")

# A file edited by hand, also with a mistake in it.
changes(lambda: CONFIG.write_text(json.dumps({"color": "theme", "finish": "plain"})))
stays(lambda: CONFIG.write_text('{"color": "blue"}'))
until(lambda: "'blue' is not a color" in status()["error"])
time.sleep(4); picture("mistake")
changes(lambda: CONFIG.write_text("{}")); assert ours() == black and not until(lambda: status())["error"]
note("settings file")

# Cut off at any moment, it can go on from there.
for wait in range(1, 40, 3):
    run = subprocess.Popen(["comet", "apply"], start_new_session=True)
    time.sleep(wait / 100)
    os.killpg(run.pid, 9); run.wait()
    assert cursor()[0].startswith("Comet-") and themes(), wait
sh("comet apply"); assert ours() == black
assert not list(ICONS.glob(".comet*"))
note("cut off")
