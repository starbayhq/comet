import QtQuick
import Quickshell
import Quickshell.Hyprland
import Quickshell.Io
import qs.Commons as Commons
import "ui"

// Runs in Omarchy's shell, and says when the cursor may have to change: with the
// theme, a display or its settings. scripts/ does the work, one run at a time,
// and does nothing if the cursor is right already.
Item {
  id: root

  readonly property string folder: decodeURIComponent(Qt.resolvedUrl(".").toString().replace(/^[a-z]+:\/\//, ""))
  readonly property string home: Quickshell.env("HOME")

  Commons.Translations { id: strings; directory: Qt.resolvedUrl("i18n") }
  function t(key) { return strings.t(key) }

  // ---- what the cursor is now -----------------------------------------------------

  // The answer to the last run, see status() in scripts/comet.py.
  property var answer: ({})
  // Changes on their way to the settings file, and those that wait for their turn.
  property var sent: ({})
  property var waiting: ({})
  readonly property var now: Object.assign({}, answer, sent, waiting)
  readonly property bool ready: answer.shape !== undefined
  readonly property string problem: answer.error || ""

  function change(settings, defer) {
    root.waiting = Object.assign({}, root.waiting, settings)
    // A run of arrow keys can finish saving even after the card closes.
    if (defer) soon.restart()
    else root.sync()
  }

  // ---- one run at a time ------------------------------------------------------------

  property bool again: false
  function sync() {
    soon.stop()
    if (work.running) { root.again = true; return }
    root.again = false
    root.sent = root.waiting
    root.waiting = ({})
    var command = [root.folder + "bin/comet", "sync"]
    if (Object.keys(root.sent).length) command.push(JSON.stringify(root.sent))
    work.command = command
    work.running = true
  }

  Process {
    id: work
    stdout: StdioCollector { id: output }
    stderr: StdioCollector { id: trouble }
    // Also comes when it couldn't start.
    onRunningChanged: if (!running) Qt.callLater(root.finish)
  }

  function finish() {
    if (work.running) return
    var next
    try { next = JSON.parse(output.text) }
    catch (e) { next = Object.assign({}, root.answer, { error: trouble.text.trim().split("\n").pop() || root.t("failed") }) }
    root.answer = next
    root.sent = ({})
    // Now there is a file to watch, also if this was the first run.
    file.reload()
    if (root.again || Object.keys(root.waiting).length) root.sync()
    else root.check()
  }

  // A theme that is just being installed may not be complete yet, so it tries
  // once more before it says something.
  property bool retried: false
  property string told: ""
  function check() {
    if (!root.problem) { root.retried = false; root.told = ""; return }
    if (!root.retried) { root.retried = true; retry.restart(); return }
    if (root.told === root.problem) return
    root.told = root.problem
    console.warn("[comet] " + root.problem)
    if (!root.open) Quickshell.execDetached(["omarchy-notification-send", root.t("problem"), root.problem])
  }
  Timer { id: retry; interval: 3000; onTriggered: root.sync() }

  // ---- when --------------------------------------------------------------------------

  // A theme changes many colors in a row.
  Timer { id: soon; interval: 200; onTriggered: { root.retried = false; root.sync() } }
  Connections {
    target: Commons.Color
    function onAccentChanged() { soon.restart() }
    function onBackgroundChanged() { soon.restart() }
    function onShellValuesChanged() { soon.restart() }
  }
  Connections {
    target: Hyprland
    function onRawEvent(event) {
      if (["monitoraddedv2", "configreloaded"].includes(event.name)) soon.restart()
    }
  }
  // A new scale can come without an event, but it changes a display's size.
  readonly property string displays: Quickshell.screens.map(function(s) { return s.width + "x" + s.height }).join()
  onDisplaysChanged: soon.restart()
  FileView {
    id: file
    path: root.home + "/.config/comet/config.json"
    watchChanges: true
    printErrors: false
    onFileChanged: soon.restart()
  }
  Component.onCompleted: root.sync()

  // ---- when Comet is turned off or removed ----------------------------------------

  // By then the plugin's folder may be gone. So this is read now, and brings the
  // earlier cursor back on its own, unless the shell is only starting again.
  FileView { id: desktop; path: root.folder + "scripts/desktop.py"; blockLoading: true }
  Component.onDestruction: Quickshell.execDetached(["/usr/bin/python3", "-I", "-c", desktop.text()])

  // ---- settings ------------------------------------------------------------------------

  property bool open: false
  onOpenChanged: if (open) root.sync()
  LazyLoader {
    active: root.open
    SettingsPanel { comet: root }
  }

  IpcHandler {
    target: "comet"
    function settings(): string { root.open = !root.open; return "ok" }
    function status(): string { return JSON.stringify(root.answer) }
    function ping(): string { return "ok" }
  }
}
