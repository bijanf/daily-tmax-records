#!/bin/bash
# The drying-lakes reel (lakes_fa, «آبِ بختگان کجا رفت؟») from its film.json to the reel with its score:
#   src/lakes_render.sh [pct]      # pct of 1080x1920 (100 for the reel)
# Blender draws the map scenes only (film.json "blender_scenes"); the satellite scenes are pages. Frames already on disk
# are skipped (outputs/onebit/lakes/frames_day/<scene>/); delete a scene's folder to redo it.
# Writes outputs/onebit/lakes/silent_day.mp4, lakes_fa_day_music.mp4 (with the score) and lakes_fa_day_720p.mp4.
B=${BLENDER:-$HOME/opt/blender-4.5.17-linux-x64/blender}
cd "$(dirname "$0")/.." || exit 1
pct=${1:-100}
O=outputs/onebit/lakes
python -I src/lakes_film.py | grep -E "^end " || exit 1
RIVERS_FILM=$O/film.json RIVERS_BASE=lakes_fa python -I src/onebit_score_rivers.py | grep -E "level|evenness|spectrum|saved|CHECKS|all checks" || exit 1
echo "== render $(date +%T)"
"$B" -b --python src/rivers_blender.py -- --film --film-dir "$O" --look day --pct "$pct" --samples 24 2>&1 | grep -E "scene |Error|Traceback"
echo "== frames done $(date +%T), $(df -h . | tail -1 | awk '{print $4}') free"
python -I src/onebit_lakes.py --film --look day 2>&1 | grep -E "scene |saved|Error|Assertion" || exit 1
ffmpeg -y -loglevel error -i "$O/silent_day.mp4" -i outputs/onebit/social/lakes_fa_music.wav -map 0:v:0 -map 1:a:0 -c:v copy \
  -c:a aac -b:a 192k -shortest -movflags +faststart "$O/lakes_fa_day_music.mp4" || exit 1
ffmpeg -y -loglevel error -i "$O/lakes_fa_day_music.mp4" -vf "scale=720:1280:flags=lanczos" -c:v libx264 -preset slow \
  -crf 23 -profile:v high -pix_fmt yuv420p -c:a aac -b:a 128k -movflags +faststart "$O/lakes_fa_day_720p.mp4" || exit 1
echo "== done $(date +%T): $(du -h "$O/lakes_fa_day_720p.mp4" | cut -f1) (720p)"
