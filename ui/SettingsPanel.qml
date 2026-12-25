import QtQuick
import Quickshell
import Quickshell.Hyprland
import Quickshell.Wayland
import qs.Commons
import qs.Commons as Commons

// The settings, on one card. Open them with `comet settings`. Every change is
// saved and drawn at once.
PanelWindow {
  id: panel

  required property var comet
  readonly property var now: comet.now
  readonly property var colors: now.swatches || []
  readonly property bool fixed: (now.color || "").startsWith("#")
  readonly property string choice: !fixed ? now.color || "black" : colors.includes(now.color) ? "palette" : "custom"
  property bool editing: false
  property string lastCustom: ""
  function t(key) { return panel.comet.t(key) }
  function change(name, value, defer) {
    var settings = {}
    settings[name] = value
    if (panel.now[name] !== value) panel.comet.change(settings, defer)
  }
  function pickColor(color) {
    if (choice === "custom") lastCustom = now.color
    editing = false
    change("color", color)
  }
  function customize() {
    // Opening the field or abandoning a partial edit must leave Match theme on.
    editing = true
    custom.edit(lastCustom || (fixed ? now.color : now.fill) || "#ffab73")
  }
  function close() { panel.comet.open = false }
  function picture(name) { return panel.comet.answer.pictures ? "file://" + panel.comet.answer.pictures + "/" + name + ".png" : "" }

  // On the display in front as it opens.
  property var openedOn: null
  screen: openedOn
  visible: !!openedOn && comet.ready
  Component.onCompleted: {
    var name = Hyprland.focusedMonitor ? Hyprland.focusedMonitor.name : "", list = Quickshell.screens
    openedOn = list.find(function(s) { return s.name === name }) || list[0] || null
  }

  WlrLayershell.namespace: "comet-settings"
  WlrLayershell.layer: WlrLayer.Overlay
  // Takes the keyboard as it opens, and then leaves clicks beside it alone. This
  // is how Omarchy's own panels do it.
  property bool settled: false
  onBackingWindowVisibleChanged: if (backingWindowVisible) settle.restart()
  Timer { id: settle; interval: 150; onTriggered: panel.settled = true }
  WlrLayershell.keyboardFocus: settled ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.Exclusive
  exclusionMode: ExclusionMode.Ignore
  implicitWidth: card.width
  implicitHeight: card.height
  color: "transparent"
  HyprlandFocusGrab { active: panel.settled; windows: [panel]; onCleared: panel.close() }

  Card {
    id: card
    width: Look.px(520)
    height: footer.y + footer.height + borderBottom
    color: Look.opaque
    focus: true
    Keys.onEscapePressed: panel.close()

    Item {
      id: header
      x: card.borderLeft
      y: card.borderTop
      width: card.width - card.borderLeft - card.borderRight
      height: Look.px(56)
      Logo { id: mark; x: Look.px(20); anchors.verticalCenter: parent.verticalCenter; size: Look.px(24) }
      Label {
        x: mark.x + mark.width + Look.px(12)
        anchors.verticalCenter: parent.verticalCenter
        size: Style.font.heading
        text: "Comet"
      }
      Switch {
        anchors.right: parent.right
        anchors.rightMargin: Look.px(20)
        anchors.verticalCenter: parent.verticalCenter
        name: panel.t("on")
        on: panel.now.on === true
        onFlipped: panel.change("on", !on)
      }
      Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: Style.spacing.hairline; color: Look.line }
    }

    Column {
      id: column
      x: header.x + Look.px(20)
      y: header.y + header.height + Look.px(20)
      width: header.width - Look.px(40)
      spacing: Look.px(22)

      Label {
        visible: panel.now.on !== true
        width: parent.width
        wrapMode: Text.WordWrap
        opacity: 0.6
        text: panel.t("off")
      }

      // From the theme's background to its text color, so the edge shows too.
      Rectangle {
        visible: panel.now.on === true
        width: parent.width
        height: Look.px(84)
        radius: Style.cornerRadius
        gradient: Gradient {
          orientation: Gradient.Horizontal
          GradientStop { position: 0.35; color: Commons.Color.background }
          GradientStop { position: 1; color: Commons.Color.foreground }
        }
        border.width: Style.spacing.hairline
        border.color: Look.line
        Image {
          id: examples
          anchors.centerIn: parent
          height: Look.px(56)
          width: height * samples.count
          fillMode: Image.PreserveAspectFit
          sourceSize.height: Math.round(height * Screen.devicePixelRatio)
          asynchronous: true
          retainWhileLoading: true
          source: panel.picture("cursors")
          Accessible.role: Accessible.Graphic
          Accessible.name: panel.t("preview")
          // Try each cursor at its real size, in the order drawn by render.pictures.
          Row {
            anchors.fill: parent
            Repeater {
              id: samples
              model: [Qt.ArrowCursor, Qt.PointingHandCursor, Qt.IBeamCursor, Qt.WaitCursor,
                      Qt.SizeAllCursor, Qt.SizeFDiagCursor, Qt.DragCopyCursor]
              delegate: MouseArea {
                required property int modelData
                width: examples.height
                height: examples.height
                acceptedButtons: Qt.NoButton
                cursorShape: modelData
              }
            }
          }
        }
      }

      Setting {
        label: panel.t("color")
        value: panel.fixed ? panel.now.color : panel.now.fill || ""
        hint: panel.t("color." + (panel.editing ? "custom" : panel.choice) + ".hint")
        Column {
          width: parent.width
          spacing: Look.px(10)
          Row {
            width: parent.width
            spacing: Look.px(6)
            Repeater {
              model: ["black", "theme"]
              delegate: Button {
                required property string modelData
                width: (parent.width - parent.spacing) / 2
                title: panel.t("color." + modelData)
                chosen: panel.choice === modelData
                onClicked: panel.pickColor(modelData)
              }
            }
          }
          Row {
            width: parent.width
            spacing: Look.px(6)
            Repeater {
              // Keep focus on the same button when a sync returns a fresh list.
              model: panel.colors.length
              delegate: Button {
                required property int index
                width: (parent.width - custom.width) / Math.max(1, panel.colors.length) - parent.spacing
                title: panel.colors[index] || ""
                swatch: title
                chosen: panel.choice === "palette" && panel.now.color === title
                onClicked: panel.pickColor(title)
              }
            }
            Button {
              visible: !custom.visible
              width: custom.width
              title: panel.t("color.custom")
              onClicked: panel.customize()
            }
            Field {
              id: custom
              visible: panel.editing || panel.choice === "custom"
              value: panel.fixed ? panel.now.color : panel.now.fill || ""
              onFinished: panel.editing = false
              onEntered: function(color) {
                panel.editing = true
                panel.lastCustom = color
                panel.change("color", color)
              }
            }
          }
        }
      }

      Row {
        visible: panel.now.on === true
        width: parent.width
        spacing: Look.px(20)
        Repeater {
          model: [{ name: "shape", values: ["rounded", "sharp"] }, { name: "finish", values: ["comet", "plain"] }]
          delegate: Setting {
            id: pair
            required property var modelData
            width: (column.width - parent.spacing) / 2
            label: panel.t(modelData.name)
            Row {
              width: parent.width
              spacing: Look.px(6)
              Repeater {
                model: pair.modelData.values
                delegate: Button {
                  required property string modelData
                  width: (parent.width - parent.spacing) / 2
                  title: panel.t(pair.modelData.name + "." + modelData)
                  // Each choice next to what is chosen beside it.
                  picture: panel.picture(pair.modelData.name === "shape" ? modelData + "-chosen" : panel.now.shape + "-" + modelData)
                  chosen: panel.now[pair.modelData.name] === modelData
                  onClicked: panel.change(pair.modelData.name, modelData)
                }
              }
            }
          }
        }
      }

      Setting {
        label: panel.t("size")
        value: panel.t("pixels").arg(Commons.I18n.formatNumber(size.live))
        Row {
          width: parent.width
          spacing: Look.px(12)
          Slider {
            id: size
            width: parent.width - automatic.width - parent.spacing
            height: automatic.height
            name: panel.t("size")
            from: 16
            to: 96
            value: panel.now.size || panel.now.usual_size || 24
            onPicked: function(size, defer) { panel.change("size", size, defer) }
          }
          Button {
            id: automatic
            title: panel.t("size.auto")
            chosen: panel.now.size === null
            onClicked: panel.change("size", null)
          }
        }
      }
    }

    Rectangle {
      id: footer
      x: header.x
      y: column.y + column.height + Look.px(22)
      width: header.width
      height: Look.px(42)
      color: Util.alpha(Look.foreground, 0.04)
      bottomLeftRadius: Style.cornerRadius
      bottomRightRadius: Style.cornerRadius
      Rectangle { width: parent.width; height: Style.spacing.hairline; color: Look.line }
      Label {
        anchors.left: parent.left
        anchors.leftMargin: Look.px(20)
        anchors.right: done.left
        anchors.rightMargin: Look.px(8)
        anchors.verticalCenter: parent.verticalCenter
        size: Style.font.bodySmall
        elide: Text.ElideRight
        opacity: panel.comet.problem ? 1 : 0.6
        text: panel.comet.problem || (panel.now.on ? panel.t("preview.hint") : "Comet for Deck")
      }
      Button {
        id: done
        anchors.right: parent.right
        anchors.rightMargin: Look.px(8)
        anchors.verticalCenter: parent.verticalCenter
        outlined: false
        title: panel.t("close")
        key: "Esc"
        onClicked: panel.close()
      }
    }
  }

  // ---- building blocks ----------------------------------------------------------------

  // A name, a line of help and what changes it.
  component Setting: Column {
    id: setting
    property string label
    property string value: ""
    property string hint: ""
    default property alias control: control.data
    visible: panel.now.on === true
    width: column.width
    spacing: Look.px(6)
    Item {
      width: parent.width
      height: name.height
      Label { id: name; text: setting.label }
      Label { anchors.right: parent.right; opacity: 0.6; text: setting.value }
    }
    Label { visible: text !== ""; size: Style.font.bodySmall; opacity: 0.6; text: setting.hint }
    Item { id: control; width: parent.width; height: childrenRect.height }
  }

  component Switch: Rectangle {
    id: toggle
    property string name
    property bool on
    signal flipped()
    width: Look.px(32)
    height: Look.px(18)
    radius: Math.min(Style.cornerRadius, height / 2)
    color: on ? Look.accent : Util.alpha(Look.foreground, 0.12)
    Behavior on color { ColorAnimation { duration: Style.duration(150) } }
    activeFocusOnTab: true
    Keys.onPressed: function(event) {
      if ([Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter].indexOf(event.key) < 0) return
      event.accepted = true
      if (!event.isAutoRepeat) toggle.flipped()
    }
    Accessible.role: Accessible.CheckBox
    Accessible.name: name
    Accessible.checkable: true
    Accessible.checked: on
    Accessible.onToggleAction: toggle.flipped()
    Accessible.onPressAction: toggle.flipped()
    FocusRing {}
    Rectangle {
      x: toggle.on ? parent.width - width - 2 : 2
      y: 2
      width: parent.height - 4
      height: width
      radius: Math.min(Style.cornerRadius, height / 2)
      color: toggle.on ? Look.opaque : Util.alpha(Look.foreground, 0.6)
      Behavior on x { NumberAnimation { duration: Style.duration(150); easing.type: Easing.OutCubic } }
    }
    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: toggle.flipped() }
  }

  // Drag locally until release. Keys update the value at once and share a redraw.
  component Slider: Item {
    id: slider
    property string name
    property int from
    property int to
    property int value
    property int live: value
    signal picked(int value, bool defer)
    onValueChanged: if (!drag.pressed) live = value
    activeFocusOnTab: true
    function step(by) {
      if (!drag.pressed) picked(Math.max(from, Math.min(to, value + by)), true)
    }
    Keys.onLeftPressed: step(-1)
    Keys.onRightPressed: step(1)
    Keys.onPressed: function(event) {
      if (event.key === Qt.Key_Home) step(from - value)
      else if (event.key === Qt.Key_End) step(to - value)
      else return
      event.accepted = true
    }
    Accessible.role: Accessible.Slider
    Accessible.name: name + " " + Commons.I18n.formatNumber(live)
    Accessible.onDecreaseAction: step(-1)
    Accessible.onIncreaseAction: step(1)
    Rectangle {
      anchors.verticalCenter: parent.verticalCenter
      width: parent.width
      height: Look.px(4)
      radius: Math.min(Style.cornerRadius, height / 2)
      color: Util.alpha(Look.foreground, 0.12)
      Rectangle { width: knob.x + knob.width / 2; height: parent.height; radius: parent.radius; color: Look.accent }
    }
    Rectangle {
      id: knob
      x: (parent.width - width) * Math.max(0, Math.min(1, (slider.live - slider.from) / (slider.to - slider.from)))
      anchors.verticalCenter: parent.verticalCenter
      width: Look.px(14)
      height: width
      radius: Math.min(Style.cornerRadius, width / 2)
      color: Look.accent
      border.width: 2
      border.color: Look.opaque
      FocusRing { shown: slider.activeFocus }
    }
    MouseArea {
      id: drag
      anchors.fill: parent
      cursorShape: Qt.PointingHandCursor
      function follow(event) {
        var part = Math.max(0, Math.min(1, (event.x - knob.width / 2) / (width - knob.width)))
        slider.live = Math.round(slider.from + part * (slider.to - slider.from))
      }
      onPressed: function(event) { slider.forceActiveFocus(); follow(event) }
      onPositionChanged: function(event) { if (pressed) follow(event) }
      onReleased: slider.picked(slider.live, false)
      onCanceled: slider.live = slider.value
    }
  }

  // A color as it is written, like #ffab73.
  component Field: Rectangle {
    id: field
    property string value
    signal entered(string color)
    signal finished()
    function edit(color) {
      input.text = color
      input.forceActiveFocus()
    }
    function asColor(text) {
      return /^#?[0-9a-f]{6}$/i.test(text) ? "#" + text.slice(-6).toLowerCase() : ""
    }
    onValueChanged: if (asColor(input.text) !== value) input.text = value
    width: Look.px(92)
    height: Look.px(28)
    radius: Math.min(Style.cornerRadius, height / 2)
    color: Util.alpha(Look.foreground, 0.06)
    border.width: 1
    border.color: !asColor(input.text) ? Commons.Color.urgent : input.activeFocus ? Look.accent : Util.alpha(Look.foreground, 0.15)
    TextInput {
      id: input
      anchors.fill: parent
      anchors.leftMargin: Look.px(10)
      anchors.rightMargin: Look.px(10)
      verticalAlignment: TextInput.AlignVCenter
      clip: true
      maximumLength: 7
      activeFocusOnTab: true
      HoverHandler { cursorShape: Qt.IBeamCursor }
      Accessible.role: Accessible.EditableText
      Accessible.name: panel.t("color.field")
      color: Look.foreground
      selectionColor: Util.alpha(Look.foreground, 0.2)
      selectedTextColor: color
      font.family: Look.fontFamily
      font.pixelSize: Style.font.body
      function commit() {
        var next = field.asColor(text)
        if (next) field.entered(next)
      }
      onTextEdited: commit()
      onAccepted: commit()
      onActiveFocusChanged: {
        if (activeFocus) Qt.callLater(input.selectAll)
        else {
          text = field.value
          field.finished()
        }
      }
      Keys.onEscapePressed: panel.close()
    }
  }
}
