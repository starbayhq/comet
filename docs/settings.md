# Change your cursor

Open the settings with `comet settings`. Hover over a cursor in the preview to try it at its real size. Changes save automatically.

- The swatches come from your active Omarchy theme. Pick one to keep that color even when the palette changes. **Match theme** follows the accent instead.
- Choose **Custom…** to enter six hex digits, with or without `#`. Comet saves the color as soon as all six digits are in. To return to it while the panel is open, choose **Custom…** again and press Enter.
- Drag the **Size** slider or focus it with Tab. Left and Right change the size by one pixel. Home and End take you to 16 and 96. **Auto** follows your desktop size.

## Commands

| Command | What it does |
| --- | --- |
| `comet black` | Black and gray with a white edge. This is how Comet starts. |
| `comet follow` | The colors of your Omarchy theme. They change when you switch themes. |
| `comet fixed '#e06c75'` | A color of your own. Without a color, it keeps the one you see now. |
| `comet shape rounded` | Round corners. This is how Comet starts. |
| `comet shape sharp` | Sharp corners. Hands stay round. |
| `comet finish comet` | An arrow with a light and a dark side |
| `comet finish plain` | An arrow in one color |
| `comet size 32` | From 16 to 96 pixels. Hyprland multiplies it by the scale of each display. |
| `comet size auto` | The size of your desktop, which is 24 in Omarchy |
| `comet default` | The cursor you had before Comet |
| `comet on` | Comet again, with the settings you had |
| `comet apply` | Draws the cursor again, if something else changed it |
| `comet status` | Shows what your cursor is now |

## The settings file

`~/.config/comet/config.json` holds the same settings. Comet picks up your changes when you save the file.

| Name | Values | At first |
| --- | --- | --- |
| `on` | `true` or `false` | `true` |
| `color` | `"black"`, `"theme"` or a color like `"#e06c75"` | `"black"` |
| `shape` | `"rounded"` or `"sharp"` | `"rounded"` |
| `finish` | `"comet"` or `"plain"` | `"comet"` |
| `size` | A whole number from 16 to 96, or `null` for the size of your desktop | `null` |

If there is a mistake in the file, a notification tells you what it is, and your cursor stays the way it was.

## How the colors are chosen

Your cursor has to stand out from what is under it, so Comet doesn’t only copy colors.

- **Match theme** takes your theme’s accent for the cursor and its background for the edge. If the two are too close, it makes the accent lighter or darker until the contrast is at least 4.5 to 1.
- **Your own color** stays exactly as you chose it. A black or white edge keeps the contrast at 4.5 to 1 or higher.
- **The second side of the arrow** differs more from the edge than the first, unless the first is already close to black or white. In a dark theme it is lighter, toward your theme’s brightest text color. In a light theme it is a darker shade of the accent.
- **The comet** that circles while something is busy has a tail in the color of the second side.
- **Signs**, such as the green plus while you copy, are always red, green or blue, because the colors mean something. When you match your theme, these are your theme’s own red, green and blue.

## Where it shows

Hyprland draws the cursor for most apps. GTK apps and apps that run through XWayland can also draw their own from the same theme. Some of them only look for it when they start, so open them again after a change.

Apps with a cursor of their own, such as games, and apps in Flatpak without access to your icons, may not use it.
