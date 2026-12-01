"""HIRMAND (hirmand_fa, «آبِ هیرمند کجا می‌رود؟»): where the water bodies of lower Helmand / Sistan are. JRC Global Surface
Water's extent of any water 1984-2021 (Pekel et al. 2016, v1.4; tiles 60E_40N and 60E_30N) over 60.5-62.6 E, 29.3-31.9 N,
coarsened to ~250 m, its connected pieces over 3 km2 with area and centroid, for naming against the literature's
coordinates (feas_hirmand/literature.md) before the boxes of the measure are set.

    python -I src/hirmand_geo.py
"""
from __future__ import annotations

import numpy as np
import rasterio
from rasterio.windows import from_bounds
from scipy import ndimage

URL = "/vsicurl/https://storage.googleapis.com/global-surface-water/downloads2021/extent/extent_{}v1_4_2021.tif"
BOX = (60.5, 29.3, 62.6, 31.9)


def read(tile: str, box) -> tuple:
    W, S, E, N = box
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif"):
        with rasterio.open(URL.format(tile)) as src:
            win = from_bounds(W, S, E, N, transform=src.transform)
            a = src.read(1, window=win, out_shape=(int(round((N - S) / 0.0025)), int(round((E - W) / 0.0025))))
    return a


def main() -> None:
    W, S, E, N = BOX
    north = read("60E_40N", (W, 30.0, E, N))
    south = read("60E_30N", (W, S, E, 30.0))
    a = np.vstack([north, south]) > 0
    lat = N - (np.arange(a.shape[0]) + 0.5) * 0.0025
    lon = W + (np.arange(a.shape[1]) + 0.5) * 0.0025
    px = 0.0025 * 110.574 * 0.0025 * 111.32 * np.cos(np.radians(30.7))
    lab, n = ndimage.label(a)
    rows = []
    for k in range(1, n + 1):
        m = lab == k
        area = m.sum() * px
        if area < 3:
            continue
        jj, ii = np.nonzero(m)
        rows.append((area, lat[jj].mean(), lon[ii].mean(), lat[jj].min(), lat[jj].max(), lon[ii].min(), lon[ii].max()))
    for r in sorted(rows, reverse=True)[:15]:
        print(f"{r[0]:8.1f} km2  centre {r[1]:.3f} N {r[2]:.3f} E   lat {r[3]:.2f}-{r[4]:.2f}  lon {r[5]:.2f}-{r[6]:.2f}")


if __name__ == "__main__":
    main()
