"""HIRMAND (hirmand_fa): true-colour Landsat pictures of the lower Helmand from Hamoun-e Hirmand to Gowd-e Zereh
(61.15-62.60 E, 29.55-30.95 N: the Shela channel, Kamal Khan's reservoir and canal, Chah-nimeh) on chosen dates, the two
paths' overpasses (157 first, 156 to fill) within 8 days mosaicked; for the eye check of where Gowd-e Zereh's water comes
in (feas_hirmand), with the measure's open water (MNDWI > 0) outlined.

    python -I src/hirmand_pics.py 2024-04-14 2024-04-30 2026-04-28     # data/hirmand/pics/<date>.jpg
"""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from rasterio.transform import from_origin

sys.path.insert(0, str(Path(__file__).resolve().parent))
from coastline_pics import rgb_of  # noqa: E402
from get_urmia import STAC, get  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "hirmand" / "pics"
BOX = (61.15, 29.55, 62.60, 30.95)
G = 0.0012                                            # ~120 m: a picture for the eye


def scenes(date: str) -> list:
    d = dt.date.fromisoformat(date)
    body = {"collections": ["landsat-c2-l2"], "bbox": list(BOX), "limit": 200,
            "datetime": f"{d - dt.timedelta(days=8)}T00:00:00Z/{d + dt.timedelta(days=8)}T23:59:59Z"}
    feats = [f for f in get(STAC, body).get("features", []) if f["id"][:4] in ("LC08", "LC09")]
    f157 = [f for f in feats if f["id"][10:13] == "157" and f["properties"]["datetime"][:10] == date]
    f156 = sorted([f for f in feats if f["id"][10:13] == "156"],
                  key=lambda f: abs((dt.date.fromisoformat(f["properties"]["datetime"][:10]) - d).days))
    near = [f for f in f156 if f["properties"]["datetime"][:10] == f156[0]["properties"]["datetime"][:10]] if f156 else []
    return f157 + near


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    W, S, E, N = BOX
    nx, ny = int(round((E - W) / G)), int(round((N - S) / G))
    T = from_origin(W, N, G, G)
    for date in sys.argv[1:]:
        img = np.full((ny, nx, 3), np.nan, np.float32)
        used = []
        for f in scenes(date):
            im = rgb_of(f, BOX, T, (ny, nx))
            take = np.isnan(img[..., 0]) & np.isfinite(im).all(-1)
            img[take] = im[take]
            used.append(f["id"][10:13] + "/" + f["id"][13:16] + " " + f["properties"]["datetime"][:10])
        rgb = (np.clip(np.nan_to_num((img - 0.02) / 0.30), 0, 1) ** 0.8 * 255).astype(np.uint8)
        pic = Image.fromarray(rgb)
        d = ImageDraw.Draw(pic)
        d.text((8, 8), date + "  " + ", ".join(used), fill=(255, 255, 0))
        for lab, la, lo in (("Kamal Khan dam", 30.322, 61.873), ("Gowd-e Zereh", 29.80, 61.95), ("Shela start", 30.710, 61.325),
                            ("Shela end", 29.800, 61.546), ("Chah-nimeh", 30.79, 61.65)):
            x, y = (lo - W) / G, (N - la) / G
            d.ellipse((x - 4, y - 4, x + 4, y + 4), outline=(255, 60, 60), width=2)
            d.text((x + 6, y - 6), lab, fill=(255, 60, 60))
        pic.save(OUT / f"{date}.jpg", quality=88)
        print("saved", date, used, flush=True)


if __name__ == "__main__":
    main()
