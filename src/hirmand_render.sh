#!/bin/bash
# The 3D of the Hamoun / Gowd-e Zereh reel, scene by scene (Blender 4.5 LTS, EEVEE): frames already on disk are skipped, so a change to
# one scene re-renders only that scene (delete outputs/onebit/hirmand/frames/<scene>/ first). One process at a time.
#   src/hirmand_render.sh [scene ...]      # all eight scenes when none is named
B=${BLENDER:-$HOME/opt/blender-4.5.17-linux-x64/blender}
cd "$(dirname "$0")/.." || exit 1
scenes=${*:-hook answer before chart route readings chahnimeh end}
for s in $scenes; do
  echo "== $s $(date +%T)"
  "$B" -b --python src/hirmand_blender.py -- --shot "$s" --samples 20 2>&1 | grep -E "BUILD|FRAME .* (0|50|100|150|200|250|300)/|Error|Traceback"
  echo "== $s done $(date +%T), $(ls outputs/onebit/hirmand/frames/$s/*.jpg 2>/dev/null | wc -l) frames, $(df -h . | tail -1 | awk '{print $4}') free"
done
