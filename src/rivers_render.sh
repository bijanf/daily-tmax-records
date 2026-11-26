#!/bin/bash
# The rivers reel (rivers_fa) from Blender's frames to the reel with its score, for one look or both:
#   src/rivers_render.sh [pct] [look ...]     # pct of 1080x1920 (67 for the 720p drafts, 100 for the reel); looks: day dark
# Frames already on disk are skipped (outputs/onebit/rivers/frames_<look>/<scene>/); delete a scene's folder to redo it.
# Writes outputs/onebit/rivers/silent_<look>.mp4, rivers_fa_<look>_music.mp4 (with the score) and rivers_fa_<look>_720p.mp4.
B=${BLENDER:-$HOME/opt/blender-4.5.17-linux-x64/blender}
cd "$(dirname "$0")/.." || exit 1
pct=${1:-67}
shift
looks=${*:-day dark}
O=outputs/onebit/rivers
python -I src/onebit_score_rivers.py | grep -E "level|evenness|spectrum|saved|CHECKS|all checks" || exit 1
for L in $looks; do
  echo "== $L render $(date +%T)"
  "$B" -b --python src/rivers_blender.py -- --film --look "$L" --pct "$pct" --samples 24 2>&1 | grep -E "scene |Error|Traceback"
  echo "== $L frames done $(date +%T), $(df -h . | tail -1 | awk '{print $4}') free"
  python -I src/onebit_rivers.py --film --look "$L" 2>&1 | grep -E "scene |saved|Error|Assertion" || exit 1
  ffmpeg -y -loglevel error -i "$O/silent_$L.mp4" -i outputs/onebit/social/rivers_fa_music.wav -map 0:v:0 -map 1:a:0 -c:v copy \
    -c:a aac -b:a 192k -shortest -movflags +faststart "$O/rivers_fa_${L}_music.mp4" || exit 1
  ffmpeg -y -loglevel error -i "$O/rivers_fa_${L}_music.mp4" -vf "scale=720:1280:flags=lanczos" -c:v libx264 -preset slow \
    -crf 23 -profile:v high -pix_fmt yuv420p -c:a aac -b:a 128k -movflags +faststart "$O/rivers_fa_${L}_720p.mp4" || exit 1
  echo "== $L done $(date +%T): $(du -h "$O/rivers_fa_${L}_720p.mp4" | cut -f1) (720p)"
done
