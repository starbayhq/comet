# Changelog

## Unreleased

- Pick a color directly from your theme’s palette, enter a custom hex color or follow the theme as it changes.
- Hover over a preview to try the cursor at its real size. Choose **Auto** to use your desktop size again. Keyboard changes now save even if you close the panel straight away.
- The busy cursor keeps a steady outline. Pointing is more precise across displays with different scales, and custom colors have at least 4.5 to 1 contrast against their edge.
- Comet checks which themes it made before replacing or removing them. Other themes with similar names stay in place.
- Drawing or removing the cursor no longer deletes a `~/.local/share/icons/.comet` folder of yours, and `comet install` keeps a `~/.local/bin/comet` link that leads somewhere else.

## 0.1.0

The first release of Comet for Deck. [Whose work is in it](NOTICE.md).

- Black and gray cursors with a white edge, the colors of your Omarchy theme, or a color of your own.
- An arrow with straight edges and a light and a dark side, or in one color. Rounded or sharp.
- Settings with a preview, and a `comet` command that does the same.
- Cursors based on M3E Cursors, drawn for the exact sizes your displays need, with straight sides on whole pixels so that they are sharp. For Hyprland, GTK and XWayland.
- The MIT License.
- A new cursor only takes the place of the old one when it is complete.
- Turning Comet off or removing it brings back the cursor and the size you had.

If you used Cursor Accent, remove it before you install Comet, with `omarchy plugin remove io.github.smoothpixels.cursor-accent`. Its settings don’t carry over.
