pragma Singleton
import QtQuick
import qs.Commons
import qs.Commons as Commons

// What the settings are drawn with: the colors, border and font of the theme's
// menu. Hatchway and Dockside take the same ones, so Deck's parts match.
QtObject {
  id: look

  function px(v) { return Style.space(v) }

  readonly property string fontFamily: Style.font.menuFamily
  readonly property color background: Commons.Color.menu.background
  readonly property color opaque: Util.alpha(look.background, 1)
  readonly property color foreground: Commons.Color.menu.text
  // Lines within the card.
  readonly property color line: Util.alpha(look.foreground, 0.12)
  readonly property var borderSpec: Border.surfaceSpec("menu", "border", Commons.Color.menu.border, Math.max(1, Style.space(2)))

  // The first of these that can be seen on the menu (WCAG: 3 for marks).
  readonly property color accent: [Commons.Color.menu.selectedText, Commons.Color.accent]
    .find(function(color) { return look.contrast(color, look.background) >= 3 }) || look.foreground

  function luminance(c) {
    function linear(v) { return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4) }
    return 0.2126 * linear(c.r) + 0.7152 * linear(c.g) + 0.0722 * linear(c.b)
  }
  function contrast(a, b) {
    var x = look.luminance(a), y = look.luminance(b)
    return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05)
  }
}
