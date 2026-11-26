#!/bin/bash
# The 3D of the Caspian rain reel, scene by scene (Blender 4.5 LTS, EEVEE): frames already on disk are skipped, so a change
# to one scene re-renders only that scene (delete outputs/onebit/shomal/frames/<scene>/ first). One process at a time: two
# in parallel gain only about 12 % on the laptop's GPU (measured 26 Nov 2026: 9.9 s against 8.8 s a frame).
#   src/shomal_render.sh [scene ...]      # all seven scenes when none is named; log in outputs/onebit/shomal/render.log
B=${BLENDER:-$HOME/opt/blender-4.5.17-linux-x64/blender}
cd "$(dirname "$0")/.." || exit 1
scenes=${*:-hook breeze lift autumn gauges line end}
for s in $scenes; do
  echo "== $s $(date +%T)"
  "$B" -b --python src/shomal_blender.py -- --shot "$s" --samples 20 2>&1 | grep -E "BUILD|FRAME .* (0|50|100|150|200|250|300)/|Error|Traceback"
  echo "== $s done $(date +%T), $(ls outputs/onebit/shomal/frames/$s/*.jpg 2>/dev/null | wc -l) frames, $(df -h . | tail -1 | awk '{print $4}') free"
done
