"""Flicker in the volume scenes (advisor, 26 Nov 2026): the second difference |f[k-1] - 2 f[k] + f[k+1]| (smooth motion
gives ~0, frame-to-frame noise does not) in a crop of cloud/rain against a crop of terrain, per scene part.
python -I src/shomal_checks/motion_check.py <part.mp4> <cloud crop x0 y0 x1 y1> <terrain crop x0 y0 x1 y1> [t0 t1]"""
import subprocess, sys
import numpy as np

path = sys.argv[1]
cc = list(map(int, sys.argv[2:6])); tc = list(map(int, sys.argv[6:10]))
t0, t1 = (float(sys.argv[10]), float(sys.argv[11])) if len(sys.argv) > 11 else (0.0, 1e9)
raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t0), "-t", str(t1 - t0), "-i", path, "-vf", "format=gray", "-f", "rawvideo", "-"],
                     capture_output=True).stdout
f = np.frombuffer(raw, np.uint8).reshape(-1, 1920, 1080).astype(np.float32)
def d2(c):
    x = f[:, c[1]:c[3], c[0]:c[2]]
    return np.abs(x[:-2] - 2 * x[1:-1] + x[2:]).mean(axis=(1, 2))
def d1(c):
    x = f[:, c[1]:c[3], c[0]:c[2]]
    return np.abs(np.diff(x, axis=0)).mean(axis=(1, 2))
a2, b2, a1, b1 = d2(cc), d2(tc), d1(cc), d1(tc)
print(f"{path.split('/')[-1]} t {t0}-{min(t1, t0 + len(f) / 25):.1f} s, {len(f)} frames")
print(f"  cloud crop:   |diff| {a1.mean():.2f}, second diff mean {a2.mean():.2f}, 95th pct {np.percentile(a2, 95):.2f}")
print(f"  terrain crop: |diff| {b1.mean():.2f}, second diff mean {b2.mean():.2f}, 95th pct {np.percentile(b2, 95):.2f}")
print(f"  ratio of second differences (cloud / terrain): {a2.mean() / max(b2.mean(), 1e-6):.2f}")
