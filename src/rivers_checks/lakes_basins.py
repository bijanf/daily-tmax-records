"""For the drying-lakes version of the rivers reel: each terminal lake's basin (HydroBASINS level 12, all units whose sink
is the lake's sink), how much of it lies inside Iran (the claim «هیچ کشورِ دیگری بالادستش نیست»), and its water-year
precipitation before and after the lakes' decline (CRU TS 4.10, 0.5 deg, cell centres inside the basin, cos-latitude
weights), so that the film says nothing about cause that the rain contradicts.

Also where the wetlands of the Hamun reel's top comment drain (Anzali, Gomishan: expected on the Caspian's shore, not at
the end of a closed basin).

    python -I src/rivers_checks/lakes_basins.py
"""

from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import numpy as np
import xarray as xr

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "rivers"
# the sinks (HydroBASINS MAIN_BAS ids; data/rivers/sinks.csv) of the lakes the film may show
LAKES = dict(urmia=2120085690, gavkhouni=2120085730, bakhtegan=2120085930, jazmurian=2120085630)
# two wetlands named in the Hamun reel's most liked comment: (lon, lat)
WETLANDS = dict(anzali=(49.40, 37.45), gomishan=(54.03, 37.30))
PERIODS = ((1971, 2000), (2001, 2025))                          # water years named by the year they end (Oct-Sep)


def main() -> None:
    B = gpd.read_file(DATA / "hybas12.gpkg")
    ne = gpd.read_file(ROOT / "data" / "khazar" / "ne" / "ne_10m_admin_0_countries.shp")
    iran = ne[ne["ADM0_A3"] == "IRN"].geometry.union_all()
    EA = "ESRI:54034"
    B["km2"] = B.to_crs(EA).area / 1e6
    B["in_km2"] = gpd.GeoSeries(B.geometry.intersection(iran), crs=4326).to_crs(EA).area / 1e6
    # CRU precipitation, every month 1961-2025 over the region
    files = sorted((ROOT / "data" / "water").glob("cru_ts4.10.*.pre.dat.nc"))
    files = [f for f in files if int(f.name.split(".")[2]) >= 1961]
    pre = xr.open_mfdataset(files, combine="by_coords")["pre"].sel(lon=slice(43, 64.5), lat=slice(24, 40.5)).load()
    lon2, lat2 = np.meshgrid(pre["lon"].values, pre["lat"].values)
    pts = gpd.GeoSeries(gpd.points_from_xy(lon2.ravel(), lat2.ravel()), crs=4326)
    for name, sink in LAKES.items():
        U = B[B["MAIN_BAS"] == sink]
        basin = U.geometry.union_all()
        tot, inside = U["km2"].sum(), U["in_km2"].sum()
        mask = pts.within(basin).values.reshape(lon2.shape)
        w = np.cos(np.radians(lat2)) * mask
        series = (pre * w).sum(("lat", "lon")) / w.sum()                     # mm a month, basin mean
        wy = series.resample(time="YS-OCT").sum()                              # water years starting in October
        wy = wy.assign_coords(time=wy["time"].dt.year + 1)                     # named by the year they end
        means = [float(wy.sel(time=slice(a, b)).mean()) for a, b in PERIODS]
        print(f"{name:10s} basin {tot:9,.0f} km2, inside Iran {inside:9,.0f} km2 ({100 * inside / tot:5.1f} %); "
              f"CRU cells {int(mask.sum())}; water-year precipitation {PERIODS[0][0]}-{PERIODS[0][1]} {means[0]:5.0f} mm, "
              f"{PERIODS[1][0]}-{PERIODS[1][1]} {means[1]:5.0f} mm ({100 * (means[1] / means[0] - 1):+.0f} %)")
    sinks = gpd.read_file(DATA / "hybas12_iran.gpkg", ignore_geometry=False)
    for name, (lon, lat) in WETLANDS.items():
        p = gpd.GeoSeries(gpd.points_from_xy([lon], [lat]), crs=4326).iloc[0]
        hit = sinks[sinks.contains(p)]
        print(f"{name:10s} at {lon} E {lat} N: unit's destination {hit['dest'].tolist() or 'water body (no land unit)'}")


if __name__ == "__main__":
    main()
