"""Late-summer true-colour pictures of Iran's terminal lakes for the drying-lakes version of the rivers reel: the same
read as src/get_urmia.py's colour() (Landsat Collection 2 Level-2, USGS, from Microsoft's Planetary Computer with its
anonymous token; surface reflectance at about 120 m from the COGs' overviews; the per-pixel median of the year's
least-cloudy scenes between 20 August and 10 October, the window of Urmia's pictures), for any lake's box and year.

No area is measured here: the reel shows these lakes as dated pictures only (the MNDWI areas of Urmia read up to five or
six times the official area in dry years; src/get_urmia.py).

    data/lakes/<lake>/colour_<year>.npz     rgb (3, H, W) float16 reflectance, items, transform, n_scenes
    python -I src/get_lakes.py gavkhouni 1998 2025 2026
"""

from __future__ import annotations

import sys
import warnings
from pathlib import Path

import numpy as np
import rasterio
from rasterio.crs import CRS
from rasterio.transform import from_origin

sys.path.insert(0, str(Path(__file__).resolve().parent))

import get_urmia as gu  # noqa: E402  (get, signed, rgb_on_grid, slc_off, ENV: the Urmia reel's Landsat helpers)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "lakes"
GRID = 0.0015                                                   # deg (about 150 m), as Urmia's pictures
# W, S, E, N around each lake's bed (the HydroSHEDS sink and the playa on the ground, src/rivers3d.py PLACES)
BOXES = dict(gavkhouni=(52.60, 31.90, 53.20, 32.45), bakhtegan=(53.30, 29.05, 54.60, 30.00),
             jazmurian=(58.30, 27.05, 59.35, 27.75), maharlu=(52.55, 29.35, 52.90, 29.65))


def scenes(box, year: int, n: int = 4, cloud: float = 40.0) -> list:
    """The year's least-cloudy scenes of EVERY Landsat path and row that sees the box, n of each: a box two paths share
    (Bakhtegan's Tashk lies in path 162 row 39) gets its own year's pixels everywhere (the audit of 27 Nov 2026 found
    the «۱۴۰۵» Tashk filled from 1404 when the six least-cloudy scenes were all of one path)."""
    d = gu.get(gu.STAC, {"collections": ["landsat-c2-l2"], "bbox": list(box), "limit": 300,
                         "datetime": f"{year}-08-20T00:00:00Z/{year}-10-10T23:59:59Z"})
    feats = [f for f in d.get("features", []) if (f["properties"].get("eo:cloud_cover") or 0) <= cloud
             and f["properties"].get("platform") in ("landsat-4", "landsat-5", "landsat-7", "landsat-8", "landsat-9")]
    whole = [f for f in feats if not gu.slc_off(f)] or feats            # Landsat 7's stripes only when nothing else
    by_tile: dict = {}
    for f in sorted(whole, key=lambda f: f["properties"].get("eo:cloud_cover") or 0):
        tile = f["id"].split("_")[2]                                    # e.g. LC09_L2SP_162039_... -> 162039
        by_tile.setdefault(tile, [])
        if len(by_tile[tile]) < n:
            by_tile[tile].append(f)
    return [f for fs in by_tile.values() for f in fs]


def colour(lake: str, year: int) -> None:
    box = BOXES[lake]
    w, s, e, n = box
    t = from_origin(w, n, GRID, GRID)
    shape = (int(round((n - s) / GRID)), int(round((e - w) / GRID)))
    feats = scenes(box, year)
    if not feats:
        print(f"{lake} {year}: no scene", flush=True)
        return
    gu.BOX = box                                                    # rgb_on_grid reads the box from get_urmia
    clear = []
    for f in feats:
        try:
            _, c = gu.rgb_on_grid(f, t, shape)
            clear.append(c)
        except Exception as ex:  # noqa: BLE001  (a scene that fails to read is left out, and said)
            print(f"  {f['id']}: {ex!r}"[:160], flush=True)
    if not clear:
        return
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        rgb = np.nanmedian(np.stack(clear), axis=0)
    out = DATA / lake
    out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out / f"colour_{year}.npz", rgb=rgb.astype(np.float16), items=np.array([f["id"] for f in feats]),
                        transform=np.array(tuple(t)[:6]), n_scenes=len(clear))
    print(f"{lake} {year}: {len(clear)} scenes ({', '.join(f['properties']['platform'] for f in feats)}), unseen "
          f"{100 * np.isnan(rgb[0]).mean():.1f} %", flush=True)


def main() -> None:
    lake, years = sys.argv[1], [int(y) for y in sys.argv[2:]]
    for y in years:
        colour(lake, y)


if __name__ == "__main__":
    main()
