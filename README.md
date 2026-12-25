<h1 align="center">
  <img src="branding/cover.svg" width="100%" alt="Comet for Deck. Your cursor. Always in sight. Comet’s two-tone pointer lifts away from the rising sun over the water.">
</h1>

<p align="center">
  <a href="#try-it">Try it</a> &nbsp; ✦ &nbsp;
  <a href="#make-it-yours">Make it yours</a> &nbsp; ✦ &nbsp;
  <a href="#what-it-changes">What it changes</a> &nbsp; ✦ &nbsp;
  <a href="#guides">Guides</a>
</p>

<p align="center">
  <em>Where did the cursor go?</em>
</p>

**Comet for Deck** keeps it easy to find. It is an optional cursor for
[Deck](https://deck.starbayhq.com/) with straight edges, round corners and an
arrow that has a light side and a dark side. It comes in black and gray with a
white edge that shows on any background, or in the colors of your theme.

It runs inside [Omarchy](https://omarchy.org/)’s own shell. If you match it to
your theme, it changes when your theme does.

![Ten of Comet’s cursors in black and gray, on a dark and a light background. Below them, the arrow and the hand in the colors of five themes.](preview.png)

## Try it

You need Omarchy 4.

```sh
omarchy plugin add https://github.com/starbayhq/comet.git --enable
```

1. Run that in a terminal. Your cursor changes at once.
2. Run `~/.config/omarchy/plugins/starbay.comet/bin/comet install` to add the `comet` command.
3. Run `comet settings` to choose its color, shape and size, or [put it in Omarchy’s menu](docs/setup.md#put-it-in-omarchys-menu).

<details>
<summary>Go back to your own cursor</summary>

`comet default` brings back the cursor you had, and keeps Comet for later.
`comet uninstall` removes Comet too. [What it leaves behind](docs/setup.md#remove)

</details>

## Make it yours

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/settings-dark.png">
  <img src="docs/pictures/settings-light.png" width="520" alt="Comet’s settings. The color matches the theme, the shape is rounded, the arrow is two-tone and the size is 24 pixels.">
</picture>

Hover over any cursor in the preview to try it at your current size.

| Setting | What you can choose |
| --- | --- |
| Color | Black and gray, match your theme, pick a swatch from its palette or enter a custom color |
| Shape | Rounded or sharp |
| Arrow | Two-tone, or plain |
| Size | From 16 to 96 pixels, or Auto to follow your desktop |

Each of them is also a command, such as `comet follow` or `comet shape
sharp`. [All commands and the settings file →](docs/settings.md)

## What it changes

- It adds a cursor theme to `~/.local/share/icons`, and removes it again when you turn Comet off.
- It tells Hyprland and GTK to use that theme, and remembers the one you had.
- It never goes online.

It draws each cursor for the exact size your displays need, with its straight
sides on whole pixels. On a display at 160%, a cursor of 24 pixels is drawn with 38.

## Guides

| Guide | Read it to |
| --- | --- |
| [Setup](docs/setup.md) | Install, update and remove Comet, or put it in Omarchy’s menu |
| [Settings](docs/settings.md) | Use the commands, edit the settings file or see how the colors are chosen |
| [Development](docs/development.md) | Find your way in the code, and run the tests |
| [Changelog](CHANGELOG.md) | See what changed |

## Part of Starbay

Comet is part of [**Deck**](https://deck.starbayhq.com/), a personal Linux
workstation built on Omarchy. Deck installs it turned off, and
`./enable.sh comet` in the Deck folder turns it on.

[Starbay](https://www.starbayhq.com/) is a home for independent, open-source
projects for personal computing, developer productivity and AI. Its other
projects are [**Outpost**](https://outpost.starbayhq.com/), your always-on
server, [**Pilot**](https://pilot.starbayhq.com/), your AI agent, and
[**Logbook**](https://logbook.starbayhq.com/), your notebook.

## License

Comet is available under the [MIT License](LICENSE). Its cursors started as [M3E
Cursors](https://github.com/XDanfr/M3E-Cursors) by XDanfr, which has the same
license, and parts of its settings and tests come from
[Dockside](https://github.com/starbayhq/dockside). [Whose work is in it](NOTICE.md).
The license doesn’t cover the Starbay and Comet names and logos.

Ready? [Try it ↑](#try-it)
