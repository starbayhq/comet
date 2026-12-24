import QtQuick

// Comet's mark. The drawings in branding/ are finished files, so don't edit them.
Image {
  id: logo

  property real size: 0
  // On the wrong background the drawing's main shape disappears.
  readonly property bool onDark: Look.luminance(Look.background) < 0.18

  width: size
  height: size
  sourceSize.width: Math.round(size * Screen.devicePixelRatio)
  sourceSize.height: Math.round(size * Screen.devicePixelRatio)
  source: Qt.resolvedUrl("../branding/" + (logo.size < 20 ? "small" : "logo") + (logo.onDark ? "-dark" : "") + ".svg")
}
