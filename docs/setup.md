# Set up Comet

How to install Comet, update it, put it in Omarchy’s menu and remove it.

## Install

You need Omarchy 4. Run this in a terminal.

```sh
omarchy plugin add https://github.com/starbayhq/comet.git --enable
```

Comet draws your cursor and switches to it. To change it from a terminal too, add the `comet` command, which is a link in `~/.local/bin`.

```sh
~/.config/omarchy/plugins/starbay.comet/bin/comet install
```

If you already have a `comet` of your own there, it stays. Without the command, `omarchy-shell comet settings` opens the settings.

Comet uses `python-gobject`, `python-cairo` and `librsvg`, which come with Omarchy.

Apps that are open when you install Comet may keep their old cursor until you start them again.

## Update

```sh
omarchy plugin update starbay.comet
omarchy restart shell
```

The restart loads the new version of the settings. Your cursor stays as it is while the shell starts again.

## Put it in Omarchy’s menu

Comet never changes your menu. To open the settings from **Appearance → Cursor**, add this line to `~/.config/omarchy/extensions/omarchy-menu.jsonc`, between the outer braces.

```jsonc
"appearance.cursor": {"icon":"󰆿","label":"Cursor","aliases":["comet","cursor settings","mouse pointer"],"action":"omarchy-shell comet settings"},
```

Omarchy picks it up when you save the file. [Hatchway](https://github.com/starbayhq/hatchway) finds it too: type “cursor” or “comet”.

## Turn it off

| Run this | What happens |
| --- | --- |
| `comet default` | You get back the cursor and the size you had. `comet on` brings Comet back. |
| `omarchy plugin disable starbay.comet` | The same, and Comet stops running. Turn it on again with `omarchy plugin enable starbay.comet`. |

## Remove

```sh
comet uninstall
```

You get back the cursor you had. This removes the plugin, its cursor theme and the `comet` command, and leaves your settings in `~/.config/comet`. If you added a line to Omarchy’s menu, delete that too.

`omarchy plugin remove starbay.comet` also brings your cursor back. It leaves the link in `~/.local/bin/comet`, which you can delete.

### If something is left

If you deleted Comet’s folder while Omarchy’s shell wasn’t running, you can still restore your previous cursor. From a fresh copy of this repository, run `bin/comet default`. It reads the saved settings and removes only the themes Comet made.

If you no longer have the saved settings, these commands bring back the cursor that comes with Omarchy.

```sh
gsettings reset org.gnome.desktop.interface cursor-theme
gsettings reset org.gnome.desktop.interface cursor-size
hyprctl setcursor default 24
```

If `~/.local/share/icons/default/index.theme` starts with “Made by Comet for Deck”, delete that file as well.
