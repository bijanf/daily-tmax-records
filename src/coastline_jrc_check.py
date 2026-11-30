"""CASPIAN COAST (coastline_fa): the second method for the land the sea left. JRC Global Surface Water's transitions layer
(Pekel et al. 2016, v1.4, 1984-2021: the first and last years' water class compared) over each segment, Iran's side only;
the water lost (lost permanent, lost seasonal, permanent to seasonal) against our Landsat measure (src/get_coastline.py,
1995 against 2026: a later end and a different start, so a check of size and place, not of equality).

    python -I src/coastline_jrc_check.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import rasterio
from rasterio.windows import from_bounds

sys.path.insert(0, str(Path(__file__).resolve().parent))
from get_coastline import NORTH_LIMIT, SEGMENTS  # noqa: E402

URL = "/vsicurl/https://storage.googleapis.com/global-surface-water/downloads2021/transitions/transitions_{}v1_4_2021.tif"
NAMES = {1: "permanent", 2: "new permanent", 3: "lost permanent", 4: "seasonal", 5: "new seasonal", 6: "lost seasonal",
         7: "seasonal to permanent", 8: "permanent to seasonal", 9: "ephemeral permanent", 10: "ephemeral seasonal"}


def main() -> None:
    env = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif")
    for seg, (box, _, _) in SEGMENTS.items():
        W, S, E, N = box
        N = min(N, NORTH_LIMIT.get(seg, 90.0))
        tile = "40E_40N" if W < 50 else "50E_40N"
        with rasterio.Env(**env):
            with rasterio.open(URL.format(tile)) as src:
                a = src.read(1, window=from_bounds(W, S, E, N, transform=src.transform))
                res = src.res
        px = (res[1] * 110.574) * (res[0] * 111.32 * np.cos(np.radians((S + N) / 2)))
        lost = sum(int((a == k).sum()) for k in (3, 6, 8)) * px
        new = sum(int((a == k).sum()) for k in (2, 5)) * px
        print(f"{seg:10s} JRC 1984-2021 water lost {lost:7.1f} km2 (lost permanent {int((a == 3).sum()) * px:6.1f}, "
              f"permanent to seasonal {int((a == 8).sum()) * px:6.1f}, lost seasonal {int((a == 6).sum()) * px:6.1f}); new {new:6.1f}")


if __name__ == "__main__":
    main()
