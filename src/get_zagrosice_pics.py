"""THE PICTURES OF THE ICE SEQUEL («سبلان و زردکوه», zagrosice_fa): true-colour Landsat of chosen late-summer passes,
and the terrain under them, on one 30 m grid per mountain that is wider than the measured square (the 3D scene needs
the land around the summit).

For each (site, date): every Tier 1 scene of that date and Landsat path over the site, mosaicked row over row (the
second row fills only pixels the first lacks), red, green and blue surface reflectance, one fixed stretch for every
picture (so years compare), written as data/alborzice/<site>/tc_<date>.jpg; the measured white of that pass
(snow and clean ice, the measure's own rule) as data/alborzice/<site>/tcwhite_<date>.npy; once per site the Copernicus
GLO-30 heights on the same grid as data/alborzice/<site>/dem_ctx.npy and grid_ctx.json.

The passes are the ones nearest each era's median of the measured white (data/alborzice/series.json, 28 Nov 2026), on
matching calendar days: an EXAMPLE of each era, said so on screen.

    python -I src/get_zagrosice_pics.py sabalan 1997-09-09 2023-09-09
    python -I src/get_zagrosice_pics.py zardkuh 1996-09-24 2020-09-26
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from rasterio.env import Env

sys.path.insert(0, str(Path(__file__).resolve().parent))
import get_alborzice as g  # noqa: E402

# wide enough that the film's camera stays over the terrain (a camera outside the square saw its near edge, 28 Nov 2026)
CTX_HALF = {"sabalan": 18000.0, "zardkuh": 24000.0, "takht": 12000.0, "damavand": 12000.0}
STRETCH = (0.02, 0.42)                     # reflectance shown as black .. white, every picture alike
GAMMA = 0.85


def ctx_site(name: str) -> dict:
    s = dict(g.SITES[name])
    s["half_m"] = CTX_HALF[name]
    return s


def scenes(site: dict, date: str) -> list:
    its = g.search("landsat-c2-l2", date, date, lon=site["lon"], lat=site["lat"])
    its = [it for it in its if it["properties"].get("landsat:collection_category") == "T1"]
    if not its:
        raise SystemExit(f"no Tier 1 scene on {date}")
    path = its[0]["properties"].get("landsat:wrs_path")
    # every row of that path and date that touches the wider box
    box = g.search("landsat-c2-l2", date, date, bbox=[site["lon"] - 0.25, site["lat"] - 0.2, site["lon"] + 0.25, site["lat"] + 0.2])
    return sorted((it for it in box if it["properties"].get("landsat:wrs_path") == path
                   and it["properties"].get("landsat:collection_category") == "T1"), key=lambda it: it["id"])


def picture(name: str, date: str) -> None:
    site = ctx_site(name)
    tr, shape = g.site_grid(site)
    crs = g.site_crs(site)
    out = g.DATA / name
    out.mkdir(parents=True, exist_ok=True)
    if not (out / "dem_ctx.npy").exists():
        np.save(out / "dem_ctx.npy", g.dem_on_grid(site, tr, shape))
        (out / "grid_ctx.json").write_text(json.dumps(dict(crs=f"EPSG:{site.get('epsg', 32639)}", x0=tr.c, y1=tr.f,
                                                            res=30.0, n=shape[0], lon=site["lon"], lat=site["lat"])))
    its = scenes(site, date)
    bands = None
    with Env(**g.ENVOPT):
        for it in its:
            a = it["assets"]
            b = [g.read_win(g.sign("landsat-c2-l2", a[k]["href"]), tr, shape, crs)
                 for k in ("red", "green", "blue", "nir08", "swir16", "qa_pixel")]
            if bands is None:
                bands = b
            else:
                fill = bands[1] == 0
                bands = [np.where(fill, y, x) for x, y in zip(bands, b)]
    r, gr, bl, n, s = (x.astype(np.float32) * 2.75e-5 - 0.2 for x in bands[:5])
    valid = bands[1] > 0
    ndsi = (gr - s) / np.where(np.abs(gr + s) > 1e-6, gr + s, 1.0)
    white = valid & (ndsi >= 0.40) & (n >= 0.11)
    np.save(out / f"tcwhite_{date}.npy", white)
    # the measured white as a picture for the 3D (painted clean white there, said so on screen), 30 m cells
    Image.fromarray((white * 255).astype(np.uint8)).save(out / f"tcmask_{date}.png")
    rgb = np.stack([np.clip((x - STRETCH[0]) / (STRETCH[1] - STRETCH[0]), 0, 1) ** GAMMA for x in (r, gr, bl)], -1)
    rgb[~valid] = 0
    im = Image.fromarray((rgb * 255).astype(np.uint8))
    im.save(out / f"tc_{date}.jpg", quality=94)
    # the 3D texture: the same picture, mildly sharpened (the record above stays as measured)
    im.filter(ImageFilter.UnsharpMask(radius=1.4, percent=70, threshold=2)).save(out / f"tcs_{date}.jpg", quality=94)
    print(f"{name} {date}: {len(its)} scenes ({', '.join(it['id'] for it in its)}), grid {shape}, "
          f"valid {valid.mean():.3f}, white {white.sum() * 9e-4:.2f} km2 in the wider square", flush=True)


def main() -> None:
    name, dates = sys.argv[1], sys.argv[2:]
    for d in dates:
        picture(name, d)


if __name__ == "__main__":
    main()
