#!/bin/bash
# Plays a story on a desktop of its own: Hyprland with Omarchy's own shell,
# inside a headless Sway, in a sandbox with an empty home folder and no network.
# Nothing of it reaches the desktop it is started from.
#
#   run.sh [folder for pictures and logs]            all of them, side by side
#   run.sh <folder for pictures and logs> <story>    one of stories/
#
# THEME=<folder> adds a theme to it, which the story then finds as "extra".
set -eu
here=$(dirname "$(realpath "$0")")

if [[ ${1:-} != --inside ]]; then
  out=$(realpath -m "${1:-$(mktemp -d)}")
  if [[ -z ${2:-} ]]; then
    declare -A runs
    for story in "$here"/stories/*.py; do
      name=$(basename "$story" .py)
      mkdir -p "$out/$name"
      "$0" "$out/$name" "$name" > "$out/$name/story.log" 2>&1 &
      runs[$name]=$!
    done
    failed=0
    for name in "${!runs[@]}"; do
      if wait "${runs[$name]}"; then echo "ok    $name"; else echo "FAIL  $name"; cat "$out/$name/story.log"; failed=1; fi
    done
    echo "pictures and logs are in $out"
    exit $failed
  fi
  mkdir -p "$out"
  # Hyprland needs a graphics card that Sway can draw on without a display.
  card=""
  for node in /sys/class/drm/renderD*; do
    [[ $(basename "$(readlink "$node/device/driver")") == nvidia ]] || card=/dev/dri/${node##*/}
  done
  [[ -n $card ]] || { echo "no graphics card to draw on"; exit 77; }
  theme=()
  [[ -z ${THEME:-} ]] || theme=(--ro-bind "$(realpath "$THEME")" /home/tester/.config/omarchy/themes/extra)
  exec bwrap --ro-bind / / --dev /dev --dev-bind "$card" "$card" --proc /proc --tmpfs /tmp --tmpfs /run/user --tmpfs /home \
    --ro-bind "$here/../.." /home/tree --bind "$out" /home/out \
    --dir /run/user/1000 --dir /home/tester "${theme[@]}" --unshare-net --unshare-pid --unshare-ipc --die-with-parent --clearenv \
    --setenv HOME /home/tester --setenv USER tester --setenv XDG_RUNTIME_DIR /run/user/1000 \
    --setenv PATH /home/tester/bin:/home/tester/.local/bin:/usr/share/omarchy/bin:/usr/bin \
    --setenv LANG C.UTF-8 --setenv OMARCHY_PATH /usr/share/omarchy --setenv CARD "$card" \
    --setenv XCURSOR_SIZE 24 --setenv HYPRCURSOR_SIZE 24 \
    --setenv DBUS_SESSION_BUS_ADDRESS unix:path=/run/user/1000/bus --setenv DBUS_SYSTEM_BUS_ADDRESS unix:path=/run/user/1000/no-bus \
    --setenv QT_QPA_PLATFORM wayland --setenv QS_NO_CRASH_HANDLER 1 --setenv LIBGL_DEBUG quiet \
    --chdir /home/tester /bin/bash /home/tree/tests/desktop/run.sh --inside "$2"
fi

wait_for() { for _ in {1..200}; do [[ -S $1 ]] && return; sleep .02; done; echo "no $1"; exit 1; }
prlimit --core=1:1 --pid $$
mkdir -p ~/bin
# Omarchy's shell logs to the journal. Here it gets a file.
printf '#!/bin/bash\nshift 3\nexec "$@" >> /home/out/shell.log 2>&1\n' > ~/bin/systemd-cat
chmod +x ~/bin/systemd-cat
dbus-daemon --session --address="$DBUS_SESSION_BUS_ADDRESS" --nofork --nopidfile > /home/out/bus.log 2>&1 &
wait_for "$XDG_RUNTIME_DIR/bus"
printf 'xwayland disable\nswaybg_command -\noutput * mode 1920x1200@60Hz\ndefault_border none\n' > ~/sway.conf
WLR_BACKENDS=headless WLR_RENDERER=gles2 WLR_RENDER_DRM_DEVICE=$CARD WLR_HEADLESS_OUTPUTS=1 WLR_LIBINPUT_NO_DEVICES=1 \
  sway -c ~/sway.conf > /home/out/sway.log 2>&1 &
wait_for "$XDG_RUNTIME_DIR/wayland-1"
python3 -I /home/tree/tests/desktop/relay.py > /home/out/relay.log 2>&1 &
wait_for "$XDG_RUNTIME_DIR/wayland-relay"
cat > ~/hyprland.lua <<'C'
hl.config({ animations = { enabled = false }, misc = { disable_hyprland_logo = true, disable_splash_rendering = true, disable_watchdog_warning = true }, xwayland = { enabled = false }, debug = { disable_logs = false } })
hl.monitor({ output = "", mode = "preferred", position = "auto", scale = tonumber(io.open(os.getenv("HOME") .. "/scale"):read()) })
C
echo 1.6 > ~/scale
export HYPRLAND_NO_CRASHREPORTER=1 HYPRLAND_NO_RT=1 HYPRLAND_NO_SD_NOTIFY=1 HYPRLAND_NO_SD_VARS=1 HYPRLAND_NO_SD_TARGET=1
WAYLAND_DISPLAY=wayland-relay Hyprland --config ~/hyprland.lua > /home/out/hyprland.log 2>&1 &
for _ in {1..200}; do
  HYPRLAND_INSTANCE_SIGNATURE=$(ls "$XDG_RUNTIME_DIR/hypr" 2>/dev/null | head -1)
  [[ -n $HYPRLAND_INSTANCE_SIGNATURE && -S $XDG_RUNTIME_DIR/hypr/$HYPRLAND_INSTANCE_SIGNATURE/.socket2.sock ]] && break
  sleep .02
done
export HYPRLAND_INSTANCE_SIGNATURE WAYLAND_DISPLAY=wayland-2
wait_for "$XDG_RUNTIME_DIR/wayland-2"
exec python3 -B /home/tree/tests/desktop/desktop.py "$2"
