"""Second method for the on-screen shares (the owner's rule: every number recomputed independently): count the pixels of
each destination in the film's data picture (outputs/onebit/rivers/iran/data.png, 0.004 degree, R = destination x 40),
each pixel weighted by its true area on the WGS84 ellipsoid (rows differ by latitude), and compare with the polygon areas
(src/rivers3d.py shares(), HydroBASINS) and the Ministry of Energy's figures (FAO AQUASTAT, Fanack).

    python -I src/rivers_checks/shares_raster.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / "outputs" / "onebit" / "rivers"
DEST = ["gulf", "caspian", "urmia", "central", "east", "karakum"]
OFFICIAL = dict(gulf=424_500, caspian=174_000, urmia=51_800, central=824_400, east=103_200, karakum=44_200)


def cell_area_km2(lat0: float, lat1: float, dlon: float) -> float:
    """Area of a lat-lon cell on the WGS84 ellipsoid (authalic latitude formula), km2."""
    a, f = 6378.137, 1 / 298.257223563
    e = math.sqrt(f * (2 - f))
    def q(phi):
        s = math.sin(phi)
        return (1 - e * e) * (s / (1 - e * e * s * s) - math.log((1 - e * s) / (1 + e * s)) / (2 * e))
    return 0.5 * a * a * math.radians(dlon) * abs(q(math.radians(lat1)) - q(math.radians(lat0)))


def main() -> None:
    Image.MAX_IMAGE_PIXELS = None
    P = json.loads((BUILD / "packs.json").read_text(encoding="utf-8"))
    W, S, E, N = P["box"]
    d = np.asarray(Image.open(BUILD / "iran" / "data.png"))[..., 0]
    H, Wd = d.shape
    dlat, dlon = (N - S) / H, (E - W) / Wd
    row_area = np.array([cell_area_km2(N - (j + 1) * dlat, N - j * dlat, dlon) for j in range(H)])
    code = np.rint(d / 40).astype(int)
    area = {k: float((row_area[:, None] * (code == i + 1)).sum()) for i, k in enumerate(DEST)}
    tot = sum(area.values())
    film = json.loads((BUILD / "film.json").read_text(encoding="utf-8"))["shares"]
    print(f"raster total {tot:,.0f} km2 (water pixels excluded: lakes such as Urmia are not land)")
    print(f"{'':8s} {'raster km2':>11s} {'raster %':>9s} {'polygons %':>11s} {'official %':>11s}")
    ok = True
    for k in DEST:
        r = 100 * area[k] / tot
        pol = 100 * film[k]["share"]
        off = 100 * OFFICIAL[k] / sum(OFFICIAL.values())
        print(f"{k:8s} {area[k]:11,.0f} {r:9.2f} {pol:11.2f} {off:11.2f}")
        ok &= abs(r - pol) < 0.6 and round(r) == round(pol)
    closed = sum(area[k] for k in ("urmia", "central", "east", "karakum")) / tot
    print(f"closed basins {100 * closed:.2f} %  (film {100 * film['closed']['share']:.2f}); no way to the ocean "
          f"{100 * (closed + area['caspian'] / tot):.2f} % (film {100 * film['no_ocean']['share']:.2f})")
    assert ok and round(100 * closed) == film["closed"]["pct"], "the raster count disagrees with the polygons"
    print("PASS: the same whole percents by both methods")


if __name__ == "__main__":
    main()
