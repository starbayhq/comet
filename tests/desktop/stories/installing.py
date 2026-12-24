# Off and on, started again, and removed.
sh("omarchy plugin disable starbay.comet"); restored()
sh("omarchy plugin enable starbay.comet"); assert ours() == black
sh("omarchy restart shell"); until(lambda: subprocess.run(["omarchy-shell", "comet", "ping"], capture_output=True).returncode, 0, seconds=20)
for _ in range(8): time.sleep(0.5); assert ours() == black
sh("omarchy plugin remove starbay.comet --yes"); restored()
note("disabled, enabled, started again and removed")

# From a checkout that was moved after it was installed.
sh("cp -r /home/tree ~/before && ~/before/bin/comet install"); assert ours() == black
sh("mv ~/before ~/after && ~/after/bin/comet install"); assert ours() == black
assert (HOME / ".config/omarchy/plugins/starbay.comet").resolve() == HOME / "after"
sh("comet uninstall"); restored()
note("moved")

# From a repository, the way other people get it.
sh("cp -r /home/tree ~/copy && cd ~/copy && rm -rf .git && git init -q && git add -A && git -c user.name=Test -c user.email=test@localhost commit -qm Test")
sh("omarchy plugin add ~/copy --enable --yes"); assert ours() == black
plugin = HOME / ".config/omarchy/plugins/starbay.comet"
assert not plugin.is_symlink()
sh(f"{plugin}/bin/comet install"); assert ours() == black
sh("comet uninstall"); restored()
assert not plugin.exists() and not (HOME / ".local/bin/comet").exists() and CONFIG.exists()
assert not (HOME / ".local/state/comet/state.json").exists()
note("added from a repository and uninstalled")
