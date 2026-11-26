"""Is GloFAS v4 believable for Iran? Its daily discharge at the cells of known gauges, 1991 to Nov 2026, from Open-Meteo's
Flood API (the GloFAS v4 reanalysis cell by cell; used here as a second route to the same model, before the owner's CEMS
licence lets the full fields come from the EWDS). Each gauge's cell is the one with the largest GloFAS upstream area within
0.1 degree of the gauge (upArea_repaired, JRC LISFLOOD static maps v1.1.1), printed with its area so a wrong pick shows.

Printed per gauge: GloFAS's upstream area, the mean of the record to 2020 (Open-Meteo starts in 1997), the water years 1387-1395
(Oct 2007 - Sep 2016, as the GRDC record of the Karun at Ahvaz is counted), the 2011-2020 mean, and the Iranian water years
1398 (2018-19, the floods), 1403 (2024-25) and 1404 (2025-26) as means and as a share of the 1991-2020 mean of the
same days of the year. The gauges' own published numbers are compared in the check report, not here.

    python -I src/rivers_checks/glofas_points.py
"""

from __future__ import annotations

import json
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "rivers"
CACHE = DATA / "openmeteo"
# name: (lat, lon) of the gauge or the reach (approximate; the cell is found by upstream area)
GAUGES = {
    "Karun at Ahvaz": (31.32, 48.68), "Dez at Dezful": (32.38, 48.40), "Karkheh at Pay-e Pol": (32.42, 48.15),
    "Karkheh at Hamidiyeh": (31.48, 48.43), "Sefidrud at Astaneh": (37.27, 49.95), "Sefidrud at Manjil dam": (36.75, 49.40),
    "Aras at Aslanduz": (39.44, 47.40), "Zayandeh Rud at Isfahan": (32.63, 51.67), "Helmand at the border (Kohak)": (31.05, 61.73),
    "Gorganrud at Gonbad": (37.25, 55.17), "Haraz at Amol": (36.47, 52.35), "Kor at Pol-e Khan": (29.88, 52.83),
    "Halil Rud at Jiroft": (28.68, 57.73), "Mond near the coast": (28.20, 51.40), "Jarrahi at Shadegan": (30.65, 48.65),
    "Qezel Ozan at Gilvan": (36.80, 48.95), "Atrak at Maraveh Tappeh": (37.90, 55.95), "Kashafrud at Mashhad": (36.30, 59.60),
}


def cell_for(lat: float, lon: float, up) -> tuple[float, float, float]:
    A = up.sel(lat=slice(lat + 0.1, lat - 0.1), lon=slice(lon - 0.1, lon + 0.1))
    v = np.nan_to_num(A.values, nan=-1)
    j, i = np.unravel_index(np.argmax(v), v.shape)
    return float(A["lat"][j]), float(A["lon"][i]), float(v[j, i]) / 1e6


OM_DLON = -0.05      # Open-Meteo's flood grid sits one cell west of GloFAS's static maps (found at the Karun at Ahvaz,
                     # 26 Nov 2026: its 3,260-3,275 m3/s of April 2019 lie one cell west of the 61,600 km2 cells)


def series(lat: float, lon: float, start: str = "1991-01-01", end: str = "2026-11-20") -> pd.Series:
    """The GloFAS cell (lat, lon) of the static maps, asked of Open-Meteo one cell west."""
    lon = round(lon + OM_DLON, 3)
    CACHE.mkdir(parents=True, exist_ok=True)
    tag = "" if (start, end) == ("1991-01-01", "2026-11-20") else f"_{start}_{end}"
    f = CACHE / f"q_{lat:.3f}_{lon:.3f}{tag}.json"
    if not f.exists():
        url = (f"https://flood-api.open-meteo.com/v1/flood?latitude={lat:.3f}&longitude={lon:.3f}&daily=river_discharge"
               f"&start_date={start}&end_date={end}")
        for k in range(6):
            try:
                with urllib.request.urlopen(url, timeout=120) as r:
                    f.write_bytes(r.read())
                break
            except Exception as e:  # noqa: BLE001  (429: the free API's minute limit; wait it out)
                if k == 5:
                    raise
                time.sleep(65 if "429" in str(e) else 10 * (k + 1))
        time.sleep(2.0)
    d = json.loads(f.read_text())
    assert abs(d["latitude"] - lat) < 0.01 and abs(d["longitude"] - lon) < 0.01, (d["latitude"], d["longitude"], lat, lon)
    s = pd.Series(d["daily"]["river_discharge"], index=pd.to_datetime(d["daily"]["time"]), dtype="float64")
    return s


def water_year(s: pd.Series, y_end: int) -> pd.Series:
    """The Iranian water year that ends in September of y_end (1 Mehr = 23 Sep, approximately; 365 or 366 days)."""
    return s[f"{y_end - 1}-09-23":f"{y_end}-09-22"]


def main() -> None:
    import sys
    cached_only = "--cached" in sys.argv                       # no requests: only gauges whose answers are on disk
    up = xr.open_dataset(DATA / "glofas" / "upArea_iran.nc")["Band1"]
    rows = []
    for name, (lat, lon) in GAUGES.items():
        clat, clon, km2 = cell_for(lat, lon, up)
        if cached_only and not (CACHE / f"q_{clat:.3f}_{round(clon + OM_DLON, 3):.3f}.json").exists():
            print(f"{name}: not cached, skipped", flush=True)
            continue
        s = series(clat, clon)
        # the alignment: the chosen cell must carry more water than its 8 neighbours in April 2019 (the floods)
        mine = s["2019-04"].mean()
        checked = 0
        for dj in (-0.05, 0.0, 0.05):
            for di in (-0.05, 0.0, 0.05):
                if dj or di:
                    nlat, nlon = round(clat + dj, 3), round(clon + di, 3)
                    full = CACHE / f"q_{nlat:.3f}_{round(nlon + OM_DLON, 3):.3f}.json"
                    april = CACHE / f"q_{nlat:.3f}_{round(nlon + OM_DLON, 3):.3f}_2019-04-01_2019-04-30.json"
                    if cached_only and not (full.exists() or april.exists()):
                        continue
                    nb = (series(nlat, nlon)["2019-04"] if full.exists() else series(nlat, nlon, "2019-04-01", "2019-04-30")).mean()
                    assert mine >= nb * 0.95 or km2 < 2000, (name, "a neighbour carries more", dj, di, mine, nb)
                    checked += 1
        norm = s["1991-01-01":"2020-12-31"]
        doy = s.index.dayofyear
        clim = norm.groupby(norm.index.dayofyear).mean()
        def share(y):
            w = water_year(s, y)
            n = clim.reindex(w.index.dayofyear).values
            return float(w.mean()), float(w.sum() / np.nansum(n)) if len(w) > 360 and np.isfinite(w).all() else np.nan
        m98, r98 = share(2019)
        m03, r03 = share(2025)
        m04, r04 = share(2026)
        rows.append(dict(gauge=name, cell=f"{clat:.3f}N {clon:.3f}E", glofas_km2=round(km2), neighbours_checked=checked,
                         mean_1997_2020=round(norm.mean(), 1), mean_wy1387_1395=round(s["2007-10-01":"2016-09-30"].mean(), 1),
                         mean_2011_2020=round(s["2011":"2020"].mean(), 1), wy1398=round(m98, 1), wy1398_pct=round(100 * r98),
                         wy1403=round(m03, 1), wy1403_pct=round(100 * r03), wy1404=round(m04, 1), wy1404_pct=round(100 * r04),
                         first=str(s.first_valid_index().date()), last=str(s.last_valid_index().date())))
        print(rows[-1], flush=True)
    df = pd.DataFrame(rows)
    out = ROOT / "outputs" / "onebit" / "rivers" / "checks"
    out.mkdir(parents=True, exist_ok=True)
    df.to_csv(out / "glofas_points.csv", index=False)
    with pd.option_context("display.width", 250, "display.max_columns", 30):
        print(df.drop(columns=["first", "last"]).to_string(index=False))
    print("data from", df["first"].min(), "to", df["last"].max())


if __name__ == "__main__":
    main()
