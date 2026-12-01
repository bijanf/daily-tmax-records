"""HIRMAND (hirmand_fa): the second rain source (advisor, 1 Dec 2026: ERA5 alone cannot rule out local rain): CHIRPS v3.0
monthly totals (Climate Hazards Center, UC Santa Barbara; gauges + satellite, 0.05 deg; the global COGs read over HTTP),
area means over the same two boxes as src/get_hirmand_rain.py, for the months of the fills, with each month's 1991-2020
mean of the same box for scale.

    python -I src/hirmand_chirps.py
"""
import numpy as np
import rasterio
from rasterio.windows import from_bounds

URL = "https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/global/cogs/chirps-v3.0.{y}.{m:02d}.cog"
AREAS = dict(gowd_catchment=(28.8, 30.3, 61.2, 63.5), upper_helmand=(32.0, 35.0, 64.5, 68.0))
MONTHS = [(2022, 1), (2022, 2), (2022, 8), (2022, 9), (2024, 4), (2026, 3), (2026, 4)]


def mean(y: int, m: int, box) -> float:
    s, n, w, e = box
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
        with rasterio.open("/vsicurl/" + URL.format(y=y, m=m)) as src:
            a = src.read(1, window=from_bounds(w, s, e, n, transform=src.transform)).astype(float)
            a[a < 0] = np.nan
    return float(np.nanmean(a))


def main() -> None:
    for y, m in MONTHS:
        cells = []
        for name, box in AREAS.items():
            v = mean(y, m, box)
            clim = np.mean([mean(yy, m, box) for yy in range(1991, 2021, 3)])        # every 3rd year: a quick normal
            cells.append(f"{name} {v:6.1f} mm (normal ~{clim:5.1f})")
        print(f"{y}-{m:02d}: " + " | ".join(cells), flush=True)


if __name__ == "__main__":
    main()
