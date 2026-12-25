# Work on Comet

How Comet is put together, and how to test it.

## From a theme switch to a new cursor

1. `Comet.qml` runs in Omarchy’s shell. It listens for new theme colors, a new or resized display and changes to the settings file. A fifth of a second after the last one, it runs `bin/comet sync`. Runs never overlap.
2. `scripts/comet.py` reads the settings, the theme and the scale of each display. From these it makes a recipe, and from the recipe a name such as `Comet-59215bfbfe`. If that theme is in use already, it stops here.
3. `scripts/palette.py` works out the colors, and `scripts/artwork.py` has the drawings, which it paints in these colors.
4. `scripts/render.py` draws every cursor at every size and writes a theme for hyprcursor and one for Xcursor. This takes about 0.2 seconds.
5. `scripts/desktop.py` moves the finished theme into place, tells Hyprland and GTK, and removes the one before the last.

| Where | What is in it |
| --- | --- |
| `Comet.qml` | When something may have to change |
| `ui/` | The settings card, and the parts it is made of |
| `scripts/` | Everything else |
| `bin/comet` | The command. The shell uses it too. |
| `preview.png` | The picture in the README and in Omarchy’s plugin list |
| `branding/` | Finished files from Starbay’s branding. Don’t edit them here. |

## Why it is like this

- **Each theme has its own name**, because GTK remembers a cursor theme by name and wouldn’t notice new files.
- **The last theme stays without its manifest.** An open app may still draw from it, and Hyprland must not find it. When Hyprland starts, it takes the first theme with a `manifest.hl`, so there is never more than one of Comet’s.
- **A theme is built in a new `~/.local/share/icons/.comet-…`** and moved with one rename. That is the same file system, and nothing looks there. Its random name is in `~/.local/state/comet/building` until it is gone, so a run that was cut off is cleaned up and a folder of yours never is.
- **Images are PNGs with `resize_algorithm = none`.** Hyprland then gets the nearest size when it asks for one that isn’t there, or for size 0. Older versions crashed at login when they got no image.
- **GTK’s setting is written by Comet.** Hyprland only does it for Xcursor themes, and sets it back to `default` each time it starts.
- **The shell keeps the text of `scripts/desktop.py` in memory.** When Comet is removed, Omarchy deletes its folder, and that text still brings your cursor back.

## Try a change

`bin/comet install` links your checkout to `~/.config/omarchy/plugins/starbay.comet`. Run it again if you move the folder. It doesn’t replace a Comet that you added with `omarchy plugin add`, so remove that first. A change in `scripts/` counts the next time Comet draws, for example with `comet apply`. After a change in `Comet.qml`, `ui/` or `i18n/`, run `omarchy restart shell`.

## Tests

```sh
cd tests
python3 -m unittest
desktop/run.sh
```

The first takes about 12 seconds. It checks the colors in every Omarchy theme, loads every cursor at every size with the libraries that Hyprland and apps use, and goes through what can go wrong, with stand-ins for `hyprctl` and `gsettings`.

The second starts whole desktops in sandboxes, with Omarchy’s own shell and an empty home folder. They install Comet, switch themes, change the scale, click through the settings, cut Comet off while it draws, and remove it. Nothing of that reaches your desktop. It needs Omarchy, `bubblewrap`, `sway`, `grim`, `wtype`, `foot` and a graphics card. Look at the pictures it leaves, too.

Check the plugin itself with

```sh
omarchy plugin validate .
```

## Make the pictures again

```sh
docs/pictures/draw.py <colors.toml of a theme>...
THEME=<folder of a theme> tests/desktop/run.sh <folder for pictures> ../pictures
```

## Change a drawing

Every cursor is a few shapes in `scripts/artwork.py`, on a square of 28 by 28. Edges, colors and the sharp version are added when it is painted, so you only draw the shape itself.

Each size is drawn on its own `Grid`. It moves straight sides to where a pixel begins and gives lines a whole number of pixels, because a side between two pixels looks blurred. Use `g.across` for something around the middle, `g.at` for where a line ends and `g.side` for any other upright or level side.

1. Change it, and run `comet apply` to see it on your desktop. `docs/pictures/draw.py` makes a large picture.
2. Look at it at the size it is used, in black and in the colors of a light and a dark theme.
3. Run the tests. They go through every size from 16 to 96 and find blurred sides, uneven fingers, anything that is cut off, a hot spot that isn’t at the tip and a name that is missing.
