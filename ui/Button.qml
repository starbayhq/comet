import QtQuick
import qs.Commons

// Something to press: words, a picture or a color, and the key that does the
// same if there is one.
Rectangle {
  id: button

  property string title: ""
  property string key: ""
  // Drawn as a button of its own, which Tab can reach. One in the footer names
  // a key that already does the same.
  property bool outlined: true
  // Marks the current one of several.
  property bool chosen: false
  property alias picture: picture.source
  // Shown in place of a title.
  property var swatch: null
  signal clicked()

  activeFocusOnTab: outlined
  Keys.onPressed: function(event) {
    if ([Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter].indexOf(event.key) < 0) return
    event.accepted = true
    if (!event.isAutoRepeat) button.clicked()
  }
  Accessible.role: Accessible.Button
  Accessible.name: title
  Accessible.checkable: outlined
  Accessible.checked: chosen
  Accessible.onPressAction: button.clicked()
  FocusRing {}

  readonly property bool pictured: picture.source.toString() !== ""
  implicitWidth: swatch ? Look.px(28) : Math.ceil(row.implicitWidth) + Look.px(outlined ? 20 : 12)
  implicitHeight: pictured ? Look.px(76) : Look.px(28)
  radius: Math.min(Style.cornerRadius, height / 2)
  color: swatch || Util.alpha(Look.foreground, (chosen ? 0.12 : outlined ? 0.06 : 0)
    + (pointer.pressed ? 0.14 : pointer.containsMouse ? 0.08 : 0))
  border.width: chosen && (swatch || pictured) ? Look.px(2) : outlined ? 1 : 0
  border.color: chosen ? (swatch ? Look.foreground : Look.accent)
    : Util.alpha(Look.foreground, swatch && pointer.containsMouse ? 0.75 : 0.15)

  Label {
    anchors.centerIn: parent
    visible: !!button.swatch && button.chosen
    color: Look.luminance(button.color) > 0.18 ? "black" : "white"
    text: "✓"
  }
  Image {
    id: picture
    anchors.horizontalCenter: parent.horizontalCenter
    y: Look.px(10)
    width: Look.px(34)
    height: width
    sourceSize: Qt.size(Math.round(width * Screen.devicePixelRatio), Math.round(width * Screen.devicePixelRatio))
    visible: button.pictured
    asynchronous: true
    // The next one takes its place without a gap.
    retainWhileLoading: true
  }
  Row {
    id: row
    anchors.horizontalCenter: parent.horizontalCenter
    y: button.pictured ? parent.height - height - Look.px(8) : (parent.height - height) / 2
    visible: !button.swatch
    spacing: Look.px(8)
    Label {
      anchors.verticalCenter: parent.verticalCenter
      size: button.outlined && !button.pictured ? Style.font.body : Style.font.bodySmall
      text: button.title
    }
    KeyHint {
      anchors.verticalCenter: parent.verticalCenter
      visible: button.key !== ""
      key: button.key
    }
  }

  MouseArea {
    id: pointer
    anchors.fill: parent
    hoverEnabled: true
    cursorShape: Qt.PointingHandCursor
    onClicked: button.clicked()
  }
}
