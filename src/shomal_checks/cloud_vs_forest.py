"""One real day's cloud edge against the forest's upper edge: the cloud of a MODIS true-colour day (bright and unsaturated
pixels, NASA GIBS) with the forest edge of src/shomal3d.py drawn over it; how far (km) each edge point lies from the cloud's
edge. python -I src/shomal_checks/cloud_vs_forest.py 2018-08-14"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
day = sys.argv[1]
im = np.asarray(Image.open(ROOT / "data" / "shomal" / "gibs" / f"terra_{day}.jpg").convert("RGB")).astype(float)
W, S, E, N = 48.3, 34.8, 56.8, 39.0
mn, mx = im.min(-1), im.max(-1)
cloud = np.clip((mn - 150) / 50, 0, 1) * np.clip(1 - (mx - mn - 18) / 30, 0, 1)
cloud = ndimage.gaussian_filter(cloud, 1.0)
np.save(ROOT / "data" / "shomal" / "gibs" / f"cloud_{day}.npy", cloud.astype(np.float32))
F = json.loads((ROOT / "outputs" / "onebit" / "shomal" / "film.json").read_text())
T = F["terrains"]["region"]
pts = np.fromfile(ROOT / "outputs" / "onebit" / "shomal" / T["edge"]["file"], np.float32).reshape(-1, 2)
h, w = cloud.shape
px_km = (N - S) / h * 110.574
cm = cloud > 0.5
edge = cm ^ ndimage.binary_erosion(cm)
dist = ndimage.distance_transform_edt(~edge) * px_km
jj = np.clip(((N - pts[:, 1]) / (N - S) * h).astype(int), 0, h - 1)
ii = np.clip(((pts[:, 0] - W) / (E - W) * w).astype(int), 0, w - 1)
d = dist[jj, ii]
inside = cm[jj, ii]
for lo0, lo1 in ((48.3, 50.0), (50.0, 51.5), (51.5, 53.0), (53.0, 54.5), (54.5, 56.8)):
    k = (pts[:, 0] >= lo0) & (pts[:, 0] < lo1)
    if k.sum():
        print(f"{lo0:4.1f}-{lo1:4.1f} E: forest-edge points {k.sum():4d}; median distance to the cloud's edge {np.median(d[k]):5.1f} km; "
              f"within 5 km {100 * (d[k] <= 5).mean():3.0f} %; under cloud {100 * inside[k].mean():3.0f} %")
fig, ax = plt.subplots(figsize=(17, 8.5), dpi=100)
ax.imshow(im.astype(np.uint8), extent=[W, E, S, N])
ax.contour(np.linspace(W, E, w), np.linspace(N, S, h), cloud, levels=[0.5], colors="cyan", linewidths=0.8)
o = 0
for n in T["edge"]["counts"]:
    ax.plot(pts[o:o + n, 0], pts[o:o + n, 1], color="gold", lw=1.2); o += n
ax.set_xlim(W, E); ax.set_ylim(S, N); ax.set_aspect(1 / np.cos(np.radians(37)))
ax.set_title(f"MODIS Terra {day}: cloud edge (cyan) and the forest's upper edge (gold, WorldCover 2021)")
fig.savefig(ROOT / "outputs" / "onebit" / "shomal" / "checks" / f"cloud_vs_forest_{day}.png", bbox_inches="tight")
print("saved")
