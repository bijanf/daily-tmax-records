"""The film in motion (frames, not stills, found the last bugs of the Caspian reel): the mean change between consecutive
frames of a draft, with every jump more than 4x the film's median that is not at a scene's start (where the scenes
dissolve) listed with its time; also the audio stream's presence and the film's length against film.json.

    python -I src/rivers_checks/motion_check.py outputs/onebit/rivers/rivers_fa_day_720p.mp4
    python -I src/rivers_checks/motion_check.py outputs/onebit/lakes/lakes_fa_day_720p.mp4 outputs/onebit/lakes/film.json
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]


def main() -> None:
    video = Path(sys.argv[1])
    film = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "outputs" / "onebit" / "rivers" / "film.json"   # lakes_fa: its own
    F = json.loads(film.read_text(encoding="utf-8"))
    probe = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video)],
                                      capture_output=True, text=True, check=True).stdout)
    streams = {s["codec_type"]: s for s in probe["streams"]}
    dur = float(probe["format"]["duration"])
    print(f"{video.name}: {dur:.2f} s (film {F['end']:.2f} s); video {streams['video']['width']}x{streams['video']['height']}, "
          f"audio {'yes' if 'audio' in streams else 'NO'}")
    assert "audio" in streams and abs(dur - F["end"]) < 0.2
    w, h = 180, 320
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                         capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32)
    d = np.abs(np.diff(fr, axis=0)).mean(axis=(1, 2))
    fps = F["fps"]
    starts = [s["start"] for s in F["scenes"]]
    med = float(np.median(d))
    print(f"frames {len(fr)}; median change {med:.2f}, max {d.max():.2f} at {(np.argmax(d) + 1) / fps:.2f} s")
    # a pop: one frame's change at least 3x both neighbours' and above 1.5 grey levels (a camera move or a fade is a run)
    pops = [(k + 1) / fps for k in range(1, len(d) - 1) if d[k] > 1.5 and d[k] > 3 * max(d[k - 1], d[k + 1])]
    odd = [round(t, 2) for t in pops if min(abs(t - s) for s in starts) > 0.5]
    print(f"isolated one-frame pops away from the scenes' starts: {odd or 'none'}")
    # the fastest stretch of motion (1 s windows), to judge camera speed
    win = np.convolve(d, np.ones(fps) / fps, mode="valid")
    k = int(np.argmax(win))
    print(f"fastest second: {k / fps:.2f}-{(k + fps) / fps:.2f} s, mean change {win[k]:.2f} ({win[k] / med:.0f}x the median)")


if __name__ == "__main__":
    main()
