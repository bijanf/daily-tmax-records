"""HIRMAND (hirmand_fa): daily rain before each jump of Gowd-e Zereh's open water, to test the third route (the basin's
own catchment) against the Helmand (advisor, 1 Dec 2026). ERA5 hourly total precipitation (Copernicus CDS; the key from
~/.cdsapirc at run time) over 28.5-35 N, 60-68 E, summed to days, for four windows:

    2022a  15 Dec 2021 - 28 Feb 2022      (Gowd's water of Jan-Feb 2022)
    2022b   1 Aug - 15 Sep 2022           (the 8 Sep 2022 peak)
    2024    1 Apr - 10 May 2024           (14 Apr ~9 km2 -> 30 Apr ~744 km2)
    2026   15 Mar - 5 May 2026            (spring 2026)
Areas: gowd_catchment 28.8-30.3 N, 61.2-63.5 E (the basin and the hills to its south and east); upper_helmand
32.0-35.0 N, 64.5-68.0 E (above Kajaki, where the Helmand's floods start).

    python -I src/get_hirmand_rain.py      # data/hirmand/era5/<window>.nc, then the daily table
"""
from __future__ import annotations

import datetime as dt
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "hirmand" / "era5"
WINDOWS = dict(w2022a=("2021-12-15", "2022-02-28"), w2022b=("2022-08-01", "2022-09-15"),
               w2024=("2024-04-01", "2024-05-10"), w2026=("2026-03-15", "2026-05-05"))
AREAS = dict(gowd_catchment=(28.8, 30.3, 61.2, 63.5), upper_helmand=(32.0, 35.0, 64.5, 68.0))


def fetch(name: str, a: str, b: str) -> Path:
    import cdsapi
    dst = OUT / f"{name}.nc"
    if dst.exists():
        return dst
    key = re.search(r"key:\s*(\S+)", (Path.home() / ".cdsapirc").read_text()).group(1)
    c = cdsapi.Client(url="https://cds.climate.copernicus.eu/api", key=key, quiet=True, progress=False)
    d0, d1 = dt.date.fromisoformat(a), dt.date.fromisoformat(b)
    days = [d0 + dt.timedelta(days=k) for k in range((d1 - d0).days + 1)]
    parts = []
    for ym in sorted({(d.year, d.month) for d in days}):
        part = OUT / f"{name}_{ym[0]}{ym[1]:02d}.nc"
        if not part.exists():
            c.retrieve("reanalysis-era5-single-levels",
                       dict(product_type=["reanalysis"], variable=["total_precipitation"], year=[str(ym[0])],
                            month=[f"{ym[1]:02d}"], day=[f"{d.day:02d}" for d in days if (d.year, d.month) == ym],
                            time=[f"{h:02d}:00" for h in range(24)], area=[35.0, 60.0, 28.5, 68.0],
                            data_format="netcdf", download_format="unarchived"), str(part))
        parts.append(part)
    return parts


def main() -> None:
    import netCDF4 as nc
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (a, b) in WINDOWS.items():
        parts = fetch(name, a, b)
        daily = {}
        for part in parts:
            d = nc.Dataset(part)
            tname = "valid_time" if "valid_time" in d.variables else "time"
            times = nc.num2date(d[tname][:], d[tname].units, only_use_cftime_datetimes=False)
            lat, lon = d["latitude"][:].data, d["longitude"][:].data
            tp = np.ma.filled(d["tp"][:].astype(float), np.nan) * 1000.0          # m -> mm
            for area, (s, n, w, e) in AREAS.items():
                m = ((lat >= s) & (lat <= n))[:, None] & ((lon >= w) & (lon <= e))[None, :]
                for k, t in enumerate(times):
                    day = (t - dt.timedelta(hours=1)).date()                     # the accumulation ending at 00 UTC
                    daily.setdefault((area, day), 0.0)
                    daily[(area, day)] += float(np.nanmean(tp[k][m]))
        print(f"== {name} ({a} to {b}): days with >= 3 mm area mean")
        for area in AREAS:
            wet = sorted((day, v) for (ar, day), v in daily.items() if ar == area and v >= 3.0)
            tot = sum(v for (ar, day), v in daily.items() if ar == area)
            print(f"  {area:15s} total {tot:6.1f} mm; wet days: " + ", ".join(f"{d:%m-%d} {v:.0f}" for d, v in wet))


if __name__ == "__main__":
    main()
