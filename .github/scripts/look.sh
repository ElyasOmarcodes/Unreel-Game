#!/usr/bin/env bash
# A quick look at some maps: the desktop build photographs them ($3: names, commas between), pictures into $2.
set -u
BUILD="$(realpath "$1")"; OUT="$(realpath -m "$2")"; MAPS="$3"
mkdir -p "$OUT"
sudo apt-get install -y -q xvfb libgl1-mesa-dri libglu1-mesa mesa-utils >/dev/null 2>&1 || true
timeout 1500 xvfb-run -a -s "-screen 0 1280x720x24" "$BUILD/AgentWarfare.x86_64" -force-glcore -screen-fullscreen 0 \
  -screen-width 1280 -screen-height 720 -autotest look -maps "$MAPS" -shots "$OUT" -logFile "$OUT/look.log"
grep -E "\[UA\]|Exception|Error|rror" "$OUT/look.log" | head -150
grep -q "autotest-done look" "$OUT/look.log" || { echo "::error::the look did not finish"; exit 1; }
