"""EXTREME RAIN ON THE MOUNTAINS (peaks): yearly extremes of daily rain and snowfall from hourly ERA5-Land, on the cluster.

For every 0.1-degree land cell and every calendar year (UTC days):

    rx_rain, rx_snow, rx_tp   the largest daily rain, snowfall and total precipitation of the year (mm; rain = tp - sf)
    day_rain                  the day of the year of rx_rain
    snow_share_rx             the share of snowfall in the precipitation of the day of rx_tp
    tot_rain, tot_snow        the year's sums (mm)
    wet_days, r20             days with tp >= 1 mm; days with rain >= 20 mm
    cdd                       the longest run of days with tp < 1 mm inside the year

One compressed npz a year (float32 and int16; sea cells NaN). ERA5-Land's tp and sf are metres of water. In the CDS
files they are accumulated from 00 UTC, so the value at 00 UTC of a day is the whole day before; other archives hold
hourly amounts. `probe` looks at the cluster's files and says which it is; `year` then uses that (or --mode).

    python peaks_era5land.py probe                         # first: folders, file names, variables, how tp accumulates
    python peaks_era5land.py year OUTDIR 1951 2025         # skips years already written; about one year at a time
    sbatch peaks_era5land.sbatch                           # the same as a job

Nothing here has run on the cluster's real files yet (written 8 Dec 2026 in a cloud session, checked on made-up files
of the same layout): read `probe`'s output before trusting a number.
"""
from __future__ import annotations

import glob
import os
import sys
import time

import numpy as np
import xarray as xr

ROOT = os.environ.get("ERA5LAND", "/p/projects/climate_data_central/reanalysis/ERA5-Land")
VARS = dict(tp=os.environ.get("TP_DIR", "total_precipitation"), sf=os.environ.get("SF_DIR", "snowfall"))
WET, HEAVY = 1.0, 20.0                                   # mm a day


def month_file(folder: str, y: int, m: int) -> str:
    hits = sorted(glob.glob(f"{ROOT}/{folder}/{folder}_ERA5-Land_{y}{m:02d}01-{y}{m:02d}*.nc"))
    assert hits, f"no file for {folder} {y}-{m:02d} under {ROOT}/{folder}"
    return hits[0]


def data_var(ds: xr.Dataset, short: str) -> xr.DataArray:
    names = [short] + [v for v in ds.data_vars if ds[v].ndim == 3]
    v = ds[next(n for n in names if n in ds.data_vars)]
    tname = next(d for d in v.dims if d in ("time", "valid_time"))
    return v.rename({tname: "time"}) if tname != "time" else v


def detect_mode(v: xr.DataArray) -> str:
    """'accumulated' if the hours 01..23 of a day never fall and 00 UTC of the next day tops them, else 'hourly'."""
    t = v["time"].values
    day = t.astype("datetime64[D]")
    d0 = day[0] + 1                                               # the first whole day of the file
    idx = np.where((t > d0) & (t <= d0 + 1))[0]                   # 01 UTC .. 00 UTC of the next day
    a = v.isel(time=idx).values.astype(np.float64)
    a = a.reshape(len(idx), -1)
    cols = np.where(np.nanmax(a, axis=0) > 1e-4)[0][:20000]       # cells where it rained (> 0.1 mm)
    if len(cols) == 0:
        return "unknown"
    steps = np.diff(a[:, cols], axis=0)
    falls = float((steps < -1e-7).mean())
    return "accumulated" if falls < 0.01 else "hourly"


def daily(v: xr.DataArray, mode: str):
    """Yields (date, mm) from one month file, in time order. A UTC day runs from after 00 UTC to 00 UTC of the next
    day (ERA5-Land stamps the end of the hour), so the file's first step belongs to the last day of the month before
    and the month's own last day is completed by the next file. 'hourly' yields that split day in two parts."""
    t = v["time"].values
    if mode == "accumulated":
        for i in np.where(t == t.astype("datetime64[D]"))[0]:
            yield t[i].astype("datetime64[D]") - 1, v.isel(time=i).values.astype(np.float32) * 1000.0
    else:
        days = (t - np.timedelta64(1, "h")).astype("datetime64[D]")
        for d in np.unique(days):
            yield d, v.isel(time=np.where(days == d)[0]).sum("time", skipna=False).values.astype(np.float32) * 1000.0


def year_of(d) -> int:
    return int(d.astype("datetime64[Y]").astype(int)) + 1970


def year_days(y: int, mode: str):
    """Yields (date, tp, sf) for every day of year y: its twelve files and the first step(s) of the next January."""
    pend = None
    for yy, mm in [(y, m) for m in range(1, 13)] + [(y + 1, 1)]:
        with xr.open_dataset(month_file(VARS["tp"], yy, mm)) as a, xr.open_dataset(month_file(VARS["sf"], yy, mm)) as b:
            for (d1, tp), (d2, sf) in zip(daily(data_var(a, "tp"), mode), daily(data_var(b, "sf"), mode)):
                assert d1 == d2, (d1, d2)
                if pend is not None and pend[0] == d1:
                    pend = (d1, pend[1] + tp, pend[2] + sf)
                else:
                    if pend is not None and year_of(pend[0]) == y:
                        yield pend
                    pend = (d1, tp, sf)
                if yy > y:                                   # only the end of 31 December is needed from the next year
                    break
    if pend is not None and year_of(pend[0]) == y:
        yield pend


def one_year(y: int, out: str, mode: str) -> None:
    t0 = time.time()
    st = None
    n = 0
    for d, tp, sf in year_days(y, mode):
        sea = np.isnan(tp)
        tp = np.maximum(np.nan_to_num(tp), 0.0)
        sf = np.clip(np.nan_to_num(sf), 0.0, tp)
        rain = tp - sf
        if st is None:
            z = lambda dt=np.float32: np.zeros(tp.shape, dt)
            st = dict(rx_rain=z(), rx_snow=z(), rx_tp=z(), snow_share_rx=z(), tot_rain=z(), tot_snow=z(),
                      day_rain=z(np.int16), wet_days=z(np.int16), r20=z(np.int16), cdd=z(np.int16), run=z(np.int16), sea=sea)
        doy = int((d - d.astype("datetime64[Y]")).astype(int)) + 1
        up = rain > st["rx_rain"]
        st["rx_rain"][up] = rain[up]
        st["day_rain"][up] = doy
        up = tp > st["rx_tp"]
        st["rx_tp"][up] = tp[up]
        st["snow_share_rx"][up] = sf[up] / tp[up]
        np.maximum(st["rx_snow"], sf, out=st["rx_snow"])
        st["tot_rain"] += rain
        st["tot_snow"] += sf
        wet = tp >= WET
        st["wet_days"] += wet
        st["r20"] += rain >= HEAVY
        st["run"] = np.where(wet, 0, st["run"] + 1).astype(np.int16)
        np.maximum(st["cdd"], st["run"], out=st["cdd"])
        n += 1
    assert n in (365, 366), (y, n)
    sea = st.pop("sea")
    st.pop("run")
    for k, a in st.items():
        if a.dtype == np.float32:
            a[sea] = np.nan
    with xr.open_dataset(month_file(VARS["tp"], y, 1)) as ds:
        lat = ds[next(c for c in ("latitude", "lat") if c in ds.coords)].values.astype(np.float32)
        lon = ds[next(c for c in ("longitude", "lon") if c in ds.coords)].values.astype(np.float32)
    tmp = f"{out}/peaks_{y}.part.npz"
    np.savez_compressed(tmp, lat=lat, lon=lon, year=y, days=n, mode=mode, **st)
    os.replace(tmp, f"{out}/peaks_{y}.npz")
    print(f"{y}: {n} days, {mode}, land cells {int((~sea).sum())}, median rx_rain {np.nanmedian(st['rx_rain']):.1f} mm, "
          f"max {np.nanmax(st['rx_rain']):.0f} mm, {time.time() - t0:.0f} s", flush=True)


def probe() -> None:
    print("root:", ROOT)
    for d in sorted(os.listdir(ROOT)):
        if any(w in d.lower() for w in ("precip", "snow", "rain", "orog", "geopot", "mask")):
            print("  folder:", d, "|", len(os.listdir(f"{ROOT}/{d}")), "files")
    for short, folder in VARS.items():
        files = sorted(glob.glob(f"{ROOT}/{folder}/*.nc"))
        print(f"\n{short}: {folder}: {len(files)} files" + (f", first {os.path.basename(files[0])}, last {os.path.basename(files[-1])}" if files else ""))
        if not files:
            continue
        with xr.open_dataset(files[len(files) // 2]) as ds:
            v = data_var(ds, short)
            print("  variable", v.name, v.dims, v.shape, v.dtype, "units:", v.attrs.get("units"), "| chunks:", v.encoding.get("chunksizes"))
            print("  time:", str(v["time"].values[0])[:16], "..", str(v["time"].values[-1])[:16], "| steps", v.sizes["time"])
            lat = ds[next(c for c in ("latitude", "lat") if c in ds.coords)].values
            lon = ds[next(c for c in ("longitude", "lon") if c in ds.coords)].values
            print(f"  lat {lat[0]:.2f}..{lat[-1]:.2f} ({len(lat)}), lon {lon[0]:.2f}..{lon[-1]:.2f} ({len(lon)})")
            t1 = time.time()
            mode = detect_mode(v)
            print(f"  mode: {mode} ({time.time() - t1:.0f} s to read one day)")
            i = int(np.argmin(np.abs(lat - 36.0))), int(np.argmin(np.abs(lon - 52.1)))
            cell = v.isel(time=slice(0, 50)).values[:, i[0], i[1]] * 1000.0
            print("  near Damavand, first 50 steps (mm):", np.round(cell, 2).tolist())


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] == "probe":
        probe()
    elif sys.argv[1] == "year":
        out, first, last = sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
        mode = dict(a.split("=") for a in sys.argv[5:] if "=" in a).get("--mode")
        os.makedirs(out, exist_ok=True)
        if mode is None:
            with xr.open_dataset(month_file(VARS["tp"], first, 1)) as ds:
                mode = detect_mode(data_var(ds, "tp"))
            assert mode in ("accumulated", "hourly"), "could not tell how tp accumulates: run probe, then pass --mode=..."
        for y in range(first, last + 1):
            if not os.path.exists(f"{out}/peaks_{y}.npz"):
                one_year(y, out, mode)
