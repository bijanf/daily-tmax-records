"""TWO COASTS (coasts_fa): the water-vapour flux on the days it rained on the Zagros. The Dec-Feb MEAN flux over the
Persian Gulf points east (along the Gulf), so the reel's moisture lines are drawn from the rain days instead:

    rain days   Shahrekord (WMO 40798, 2,049 m, on the Zagros; GHCN-Daily IRM00040798), Dec-Feb 1991-2020, >= 10 mm, no flag
    flux        ERA5 vertical integrals of eastward/northward water-vapour flux at 12 UTC (ivt_djf_12utc_1991_2020.nc),
                the mean of the rain day and the day before (the station's day straddles two 12 UTC times)
    out         data/coasts/ivt_wetdays.npz (lat, lon, u, v of the rain days, u_all, v_all of all days, n)

    python -I src/coasts_wetdays.py
"""
from __future__ import annotations

import calendar
import datetime as dt
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ERA = ROOT / "data" / "coasts" / "era5"


def station_days(path: Path, mm: float = 10.0) -> list:
    days = []
    for line in path.read_text().splitlines():
        if line[17:21] != "PRCP":
            continue
        y, m = int(line[11:15]), int(line[15:17])
        if not (1991 <= y <= 2020 and m in (12, 1, 2)):
            continue
        for d in range(calendar.monthrange(y, m)[1]):
            v = int(line[21 + 8 * d: 26 + 8 * d]); q = line[27 + 8 * d]
            if v != -9999 and q == " " and v / 10.0 >= mm:
                days.append(dt.date(y, m, d + 1))
    return days


def main() -> None:
    import netCDF4 as nc
    d = nc.Dataset(ERA / "ivt_djf_12utc_1991_2020.nc")
    lat, lon = d["latitude"][:].data, d["longitude"][:].data
    tname = "valid_time" if "valid_time" in d.variables else "time"
    times = nc.num2date(d[tname][:], d[tname].units, only_use_cftime_datetimes=False)
    idx = {dt.date(t.year, t.month, t.day): i for i, t in enumerate(times)}
    U = np.ma.filled(d["viwve"][:].astype(np.float64), np.nan)
    V = np.ma.filled(d["viwvn"][:].astype(np.float64), np.nan)
    wet = station_days(ROOT / "data/coasts/ghcn/IRM00040798.dly")
    rows = []
    for day in wet:
        k = [idx[x] for x in (day, day - dt.timedelta(days=1)) if x in idx]
        if k:
            rows.append(k)
    u = np.mean([U[k].mean(0) for k in rows], axis=0)
    v = np.mean([V[k].mean(0) for k in rows], axis=0)
    np.savez_compressed(ROOT / "data/coasts/ivt_wetdays.npz", lat=lat, lon=lon, u=u, v=v, u_all=np.nanmean(U, 0), v_all=np.nanmean(V, 0),
                        n=len(rows))
    LA, LO = np.meshgrid(lat, lon, indexing="ij")
    g = (LA > 26.5) & (LA < 29.5) & (LO > 49.5) & (LO < 53.5)
    for name, uu, vv in (("rain days", u, v), ("all days", np.nanmean(U, 0), np.nanmean(V, 0))):
        mu, mv = float(np.nanmean(uu[g])), float(np.nanmean(vv[g]))
        print(f"{name:10s}: northern Gulf mean flux u {mu:6.1f} v {mv:6.1f} kg/m/s, speed {np.hypot(mu, mv):6.1f}, "
              f"towards {np.degrees(np.arctan2(mu, mv)) % 360:5.1f} deg")
    print("Shahrekord rain days >= 10 mm, Dec-Feb 1991-2020:", len(wet), "with ERA5:", len(rows))


if __name__ == "__main__":
    main()
