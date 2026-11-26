"""A flat look at what src/shomal3d.py built: each terrain's ground picture with the water outline, the cloud belt (white
veil), the rain belt (blue contour) and the forest's upper edge (gold). python -I src/shomal_checks/masks_preview.py"""
import json
from pathlib import Path
import numpy as np
from PIL import Image
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
B = ROOT / "outputs" / "onebit" / "shomal"
F = json.loads((B / "film.json").read_text())
Image.MAX_IMAGE_PIXELS = None
for name, T in F["terrains"].items():
    W, S, E, N = T["box"]
    g = Image.open(B / T["ground"]["file"]); g.thumbnail((1800, 1800))
    fx = np.asarray(Image.open(B / T["fx"]["file"])).astype(float) / 255
    line = np.frombuffer((B / T["edge"]["file"]).read_bytes(), np.float32).reshape(-1, 2)
    ext = [W, E, S, N]
    fig, ax = plt.subplots(figsize=(16, 16 * (N - S) / (E - W) / np.cos(np.radians((S + N) / 2)) + 0.6), dpi=90)
    ax.imshow(g, extent=ext)
    ax.imshow(np.dstack([np.ones_like(fx[..., 1])] * 3 + [0.45 * fx[..., 1]]), extent=ext)
    ax.contour(np.linspace(W, E, fx.shape[1]), np.linspace(N, S, fx.shape[0]), fx[..., 2], levels=[0.5], colors="deepskyblue", linewidths=1.2)
    ax.contour(np.linspace(W, E, fx.shape[1]), np.linspace(N, S, fx.shape[0]), fx[..., 0], levels=[0.5], colors="k", linewidths=0.5)
    o = 0
    for n in T["edge"].get("counts", [len(line)]):
        ax.plot(line[o:o + n, 0], line[o:o + n, 1], color="gold", lw=1.6); o += n
    ax.set_xlim(W, E); ax.set_ylim(S, N); ax.set_aspect(1 / np.cos(np.radians((S + N) / 2)))
    ax.set_title(f"{name}: cloud belt (white), rain belt (blue 0.5), water (black), forest upper edge (gold)")
    fig.savefig(B / "checks" / f"masks_{name}.png", bbox_inches="tight")
    print("saved", B / "checks" / f"masks_{name}.png")
