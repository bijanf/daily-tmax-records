"""Data for the rivers reel (rivers_fa, «آبِ رودهای ایران کجا می‌رود؟»): the owner sent, on 26 Nov 2026, a reel of
Germany's rivers ("Where Germany's rivers go": ground coloured by the sea each basin drains to, river flow through a
year from GloFAS v4 on HydroRIVERS) and asked "Could we make something similar for Iran? In movie? Nicely?".

Sources (all open):
    HydroRIVERS v1.0, HydroBASINS v1c (level 12)    Lehner & Grill 2013, www.hydrosheds.org (regions eu and as:
                                                    Iran's east drains from Afghanistan, which HydroSHEDS puts in as)
    Natural Earth 10 m admin 0                       Iran's border (the map's mask)

    python -I src/get_rivers.py hydrosheds     # clip to the region -> data/rivers/hydrorivers.gpkg, hybas12.gpkg
"""

from __future__ import annotations

import argparse
import shutil
import zipfile
from pathlib import Path

import pyogrio

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "rivers"
HS = DATA / "hydrosheds"
# W, S, E, N: Iran with every basin that crosses its border (Helmand and Harirud from Afghanistan, the Aras from Turkey,
# the Sirwan and the Zab into the Tigris) and the places their water ends (the Kura's mouth, the Tejen's sink, the Shatt)
BBOX = (38.0, 22.0, 72.0, 44.0)
RIV_COLS = ["HYRIV_ID", "NEXT_DOWN", "MAIN_RIV", "LENGTH_KM", "DIST_DN_KM", "DIST_UP_KM", "CATCH_SKM", "UPLAND_SKM",
            "ENDORHEIC", "DIS_AV_CMS", "ORD_STRA", "ORD_CLAS", "ORD_FLOW", "HYBAS_L12"]
BAS_COLS = ["HYBAS_ID", "NEXT_DOWN", "NEXT_SINK", "MAIN_BAS", "DIST_SINK", "DIST_MAIN", "SUB_AREA", "UP_AREA", "PFAF_ID",
            "ENDO", "COAST", "ORDER", "SORT"]


def unpack(zip_path: Path, stem: str, dest: Path) -> Path:
    with zipfile.ZipFile(zip_path) as z:
        for m in z.namelist():
            if Path(m).stem == stem and Path(m).suffix in (".shp", ".shx", ".dbf", ".prj"):
                z.extract(m, dest)
    return next(dest.rglob(f"{stem}.shp"))


def hydrosheds() -> None:
    import pandas as pd
    import geopandas as gpd

    tmp = HS / "tmp"
    tmp.mkdir(exist_ok=True)
    rivs, bas = [], []
    for r in ("eu", "as"):
        shp = unpack(HS / f"HydroRIVERS_v10_{r}_shp.zip", f"HydroRIVERS_v10_{r}", tmp)
        g = pyogrio.read_dataframe(shp, bbox=BBOX, columns=RIV_COLS)
        g["region"] = r
        rivs.append(g)
        print(f"HydroRIVERS {r}: {len(g)} reaches in the box", flush=True)
        shp = unpack(HS / f"hybas_{r}_lev01-12_v1c.zip", f"hybas_{r}_lev12_v1c", tmp)
        b = pyogrio.read_dataframe(shp, bbox=BBOX, columns=BAS_COLS)
        b["region"] = r
        bas.append(b)
        print(f"HydroBASINS 12 {r}: {len(b)} units in the box", flush=True)
        shutil.rmtree(tmp)
        tmp.mkdir()
    shutil.rmtree(tmp)
    R = gpd.GeoDataFrame(pd.concat(rivs, ignore_index=True), crs=rivs[0].crs)
    B = gpd.GeoDataFrame(pd.concat(bas, ignore_index=True), crs=bas[0].crs)
    assert R["HYRIV_ID"].is_unique and B["HYBAS_ID"].is_unique
    R.to_file(DATA / "hydrorivers.gpkg", driver="GPKG")
    B.to_file(DATA / "hybas12.gpkg", driver="GPKG")
    print("saved", DATA / "hydrorivers.gpkg", len(R), DATA / "hybas12.gpkg", len(B))


# ── where the water ends ─────────────────────────────────────────────────────────────────────────────────────────────
# Iran's six main basins (Ministry of Energy; areas in FAO AQUASTAT and Fanack: Central Plateau 824,400 km2, Persian Gulf
# and Gulf of Oman 424,500, Caspian 174,000, Eastern Border 103,200, Urmia 51,800, Qareh Qum 44,200). HydroSHEDS gives
# each level-12 unit its sink (MAIN_BAS) and whether the basin is closed (ENDO); it treats the Caspian as ocean (ENDO = 0
# along Gilan's coast, checked 26 Nov 2026), so the Caspian is told from the Gulf by where the sink lies.
DEST = ["gulf", "caspian", "urmia", "central", "east", "karakum"]


def destination(endo: int, x: float, y: float, inside_iran: bool) -> str:
    if endo == 0:                                            # an outlet to the ocean, or to the Caspian
        if y > 35.0:
            return "caspian"
        assert y < 31.5, (x, y)
        return "gulf"
    if 44.8 <= x <= 46.3 and 36.9 <= y <= 38.5:              # Lake Urmia
        return "urmia"
    if y > 36.5 and x > 54.0 and not inside_iran:            # the Tejen's sink in the Karakum (Harirud, Kashafrud)
        return "karakum"
    # the Hamuns of Sistan, Gowd-e Zereh, the Namakzar of Khaf, Hamun-e Mashkel: the sinks beyond the border and those
    # inside Iran east of 60.6 E; the small playas west of it drain the Lut's highlands (with 59.9 E as the line, the
    # Eastern Border came out 8.8 % over the official area and the Central Plateau 1.3 % under; with 60.6 E both within 1 %)
    if x > 60.6 or (x > 59.9 and not inside_iran):
        return "east"
    return "central"


def destinations() -> None:
    import geopandas as gpd
    import numpy as np
    import pandas as pd

    B = gpd.read_file(DATA / "hybas12.gpkg")
    ne = gpd.read_file(ROOT / "data" / "khazar" / "ne" / "ne_10m_admin_0_countries.shp")
    iran = ne[ne["ADM0_A3"] == "IRN"].geometry.union_all()
    EA = "ESRI:54034"                                          # cylindrical equal area: areas in km2
    B["in_km2"] = gpd.GeoSeries(B.geometry.intersection(iran), crs=4326).to_crs(EA).area / 1e6
    pts = B.set_index("HYBAS_ID").geometry.representative_point()
    endo = B.set_index("HYBAS_ID")["ENDO"]
    B = B[B["in_km2"] > 0].copy()                              # the units with land in Iran; their sinks must be in the box
    sinks = pd.DataFrame({"sink": B["MAIN_BAS"].unique()})
    assert sinks["sink"].isin(pts.index).all(), "a sink of Iran's land lies outside the box"
    sinks["x"] = sinks["sink"].map(lambda h: pts[h].x)
    sinks["y"] = sinks["sink"].map(lambda h: pts[h].y)
    sinks["endo"] = sinks["sink"].map(lambda h: int(endo[h]))
    sinks["inside"] = sinks["sink"].map(lambda h: bool(iran.contains(pts[h])))
    sinks["dest"] = [destination(e, x, y, i) for e, x, y, i in zip(sinks["endo"], sinks["x"], sinks["y"], sinks["inside"])]
    B = B.merge(sinks[["sink", "dest"]], left_on="MAIN_BAS", right_on="sink", how="left")
    assert B["dest"].notna().all()
    I = B[B["in_km2"] > 0].copy()
    tot = I["in_km2"].sum()
    official = {"central": 824400, "gulf": 424500, "caspian": 174000, "east": 103200, "urmia": 51800, "karakum": 44200}
    print(f"Iran (Natural Earth) {tot:,.0f} km2; official six basins sum {sum(official.values()):,} km2")
    for d in DEST:
        a = I.loc[I["dest"] == d, "in_km2"].sum()
        print(f"  {d:8s} {a:10,.0f} km2  {100 * a / tot:5.1f} %   official {official[d]:8,} ({100 * official[d] / sum(official.values()):4.1f} %)  ratio {a / official[d]:.3f}")
    sinks.to_csv(DATA / "sinks.csv", index=False)
    keep = ["HYBAS_ID", "MAIN_BAS", "ENDO", "SUB_AREA", "in_km2", "dest", "geometry"]
    B[B["in_km2"] > 0][keep].to_file(DATA / "hybas12_iran.gpkg", driver="GPKG")
    print("saved", DATA / "sinks.csv", DATA / "hybas12_iran.gpkg")


def iran_shape():
    import geopandas as gpd
    ne = gpd.read_file(ROOT / "data" / "khazar" / "ne" / "ne_10m_admin_0_countries.shp")
    return ne[ne["ADM0_A3"] == "IRN"].geometry.union_all()


def network() -> None:
    """Every HydroRIVERS reach within 2 km of Iran (the border rivers run on the line), clipped there, with its
    destination (the destination of its level-12 unit's sink)."""
    import geopandas as gpd
    import pandas as pd

    R = gpd.read_file(DATA / "hydrorivers.gpkg")
    U = gpd.read_file(DATA / "hybas12.gpkg", ignore_geometry=True)[["HYBAS_ID", "MAIN_BAS"]]
    sinks = pd.read_csv(DATA / "sinks.csv")[["sink", "dest"]]
    U = U.merge(sinks, left_on="MAIN_BAS", right_on="sink", how="left")
    zone = gpd.GeoSeries([iran_shape()], crs=4326).to_crs("EPSG:3395").buffer(2000).to_crs(4326).iloc[0]
    R = R[R.intersects(zone)].copy()
    R = R.merge(U[["HYBAS_ID", "dest"]], left_on="HYBAS_L12", right_on="HYBAS_ID", how="left").drop(columns="HYBAS_ID")
    lost = R["dest"].isna()
    print(f"{len(R)} reaches near Iran; {lost.sum()} in units whose land is all outside Iran (dropped), "
          f"their longest upstream area {R.loc[lost, 'UPLAND_SKM'].max() if lost.any() else 0:.0f} km2")
    R = R[~lost]
    R["geometry"] = R.geometry.intersection(zone)
    R = R[~R.geometry.is_empty]
    R.to_file(DATA / "rivers_iran.gpkg", driver="GPKG")
    print("saved", DATA / "rivers_iran.gpkg", len(R), R.groupby("dest").size().to_dict())


def iranup() -> None:
    """The walls' height without any claim about water: for every reach, the area of IRAN's land whose water passes
    through it (HydroRIVERS' own catchment of the reach, CATCH_SKM, times the share of its level-12 unit inside Iran,
    accumulated down the network). GloFAS v4 failed the dry-reach test on 26 Nov 2026 (26 m3/s in the Zayandeh Rud at
    Isfahan and 249 m3/s in the Helmand at Iran's border, 1997-2020; src/rivers_checks/glofas_points.py), so the reel
    draws no modelled flow. Written to rivers_iran.gpkg as IRAN_UP (km2)."""
    import geopandas as gpd
    import numpy as np
    import pandas as pd

    R = gpd.read_file(DATA / "hydrorivers.gpkg", ignore_geometry=True)[["HYRIV_ID", "NEXT_DOWN", "UPLAND_SKM", "CATCH_SKM", "HYBAS_L12"]]
    U = gpd.read_file(DATA / "hybas12.gpkg", ignore_geometry=True)[["HYBAS_ID", "SUB_AREA"]]
    I = gpd.read_file(DATA / "hybas12_iran.gpkg", ignore_geometry=True)[["HYBAS_ID", "in_km2"]]
    U = U.merge(I, on="HYBAS_ID", how="left").fillna({"in_km2": 0.0})
    U["frac"] = np.clip(U["in_km2"] / U["SUB_AREA"], 0, 1)
    R = R.merge(U[["HYBAS_ID", "frac"]], left_on="HYBAS_L12", right_on="HYBAS_ID", how="left").fillna({"frac": 0.0})
    local = (R["CATCH_SKM"] * R["frac"]).values
    order = np.argsort(R["UPLAND_SKM"].values, kind="stable")
    pos = pd.Series(np.arange(len(R)), index=R["HYRIV_ID"].values)
    nxt = pos.reindex(R["NEXT_DOWN"].values).values                # NaN: the river leaves the box or ends
    acc = local.copy()
    for r in order:
        n = nxt[r]
        if n == n:
            acc[int(n)] += acc[r]
    ends = np.isnan(nxt)
    print(f"Iran's land in reach catchments: {local.sum():,.0f} km2; arriving at the network's ends: {acc[ends].sum():,.0f} km2")
    assert abs(acc[ends].sum() - local.sum()) < 1.0, "the accumulation lost land"
    assert 1_560_000 < local.sum() < 1_640_000, "the reaches' catchments do not cover Iran"
    up = pd.Series(acc, index=R["HYRIV_ID"].values)
    G = gpd.read_file(DATA / "rivers_iran.gpkg")
    G["IRAN_UP"] = up.reindex(G["HYRIV_ID"].values).values
    assert G["IRAN_UP"].notna().all()
    G.to_file(DATA / "rivers_iran.gpkg", driver="GPKG")
    big = G.sort_values("IRAN_UP", ascending=False).drop_duplicates("MAIN_RIV").head(12)
    print(big[["HYRIV_ID", "UPLAND_SKM", "IRAN_UP", "dest"]].round(0).to_string(index=False))
    print("saved IRAN_UP in", DATA / "rivers_iran.gpkg")


BOX = (43.0, 24.0, 64.5, 40.5)                                # W, S, E, N: Iran and a margin for the 3D (seas, neighbours)
WALL_KM2 = 500.0                                              # walls only where GloFAS's 0.05 degree network can stand for the river


def match() -> None:
    """Each reach of at least WALL_KM2 upstream to the GloFAS v4 cell (0.05 deg) that stands for it: within 2 cells of the
    reach's downstream end, the cell whose upstream area (upArea_repaired, JRC LISFLOOD static maps v1.1.1, CC BY 4.0) is
    nearest HydroRIVERS' UPLAND_SKM on a log scale, accepted within a factor 1.5. Asserted: along every matched pair of
    reaches the downstream cell's upstream area is not smaller (the cells follow the river down)."""
    import geopandas as gpd
    import numpy as np
    import xarray as xr

    up = xr.open_dataset(DATA / "glofas" / "upArea_iran.nc")["Band1"]
    lat, lon = up["lat"].values, up["lon"].values
    A = up.values / 1e6                                         # km2
    A = np.where(np.isfinite(A), A, 0.0)
    R = gpd.read_file(DATA / "rivers_iran.gpkg")
    R = R[(R["UPLAND_SKM"] >= WALL_KM2) & (R["UPLAND_SKM"] < 500_000)].reset_index(drop=True)
    ends = [list(getattr(g, "geoms", [g]))[-1].coords[-1] for g in R.geometry]
    ex, ey = np.array([e[0] for e in ends]), np.array([e[1] for e in ends])
    dlat, dlon = lat[1] - lat[0], lon[1] - lon[0]
    j0 = np.rint((ey - lat[0]) / dlat).astype(int)
    i0 = np.rint((ex - lon[0]) / dlon).astype(int)
    best_j, best_i, best_err = np.full(len(R), -1), np.full(len(R), -1), np.full(len(R), np.inf)
    for dj in range(-2, 3):
        for di in range(-2, 3):
            j, i = np.clip(j0 + dj, 0, len(lat) - 1), np.clip(i0 + di, 0, len(lon) - 1)
            a = A[j, i]
            err = np.where(a > 0, np.abs(np.log(np.maximum(a, 1e-9) / R["UPLAND_SKM"].values)), np.inf) + 0.02 * np.hypot(dj, di)
            better = err < best_err
            best_err[better], best_j[better], best_i[better] = err[better], j[better], i[better]
    ok = best_err < np.log(1.5) + 0.06
    R["gj"], R["gi"] = np.where(ok, best_j, -1), np.where(ok, best_i, -1)
    R["g_km2"] = np.where(ok, A[best_j, best_i], np.nan)
    print(f"reaches of at least {WALL_KM2:.0f} km2: {len(R)}; matched {ok.sum()} ({100 * ok.mean():.1f} %); "
          f"median |log ratio| of the matched {np.median(best_err[ok]):.3f}")
    for lo_, hi_ in ((500, 2000), (2000, 10000), (10000, 1e9)):
        m = (R["UPLAND_SKM"] >= lo_) & (R["UPLAND_SKM"] < hi_)
        print(f"   {lo_:>6.0f}-{hi_:<9.0f} km2: {m.sum():5d} reaches, matched {100 * ok[m].mean():5.1f} %")
    # downstream pairs: the downstream reach's cell must not drain less
    idx = {h: k for k, h in enumerate(R["HYRIV_ID"])}
    bad = tot = 0
    for k, nd in enumerate(R["NEXT_DOWN"]):
        if nd in idx and ok[k] and ok[idx[nd]]:
            tot += 1
            if R["g_km2"].iloc[idx[nd]] < 0.98 * R["g_km2"].iloc[k]:
                bad += 1
    print(f"downstream pairs: {tot}; downstream cell draining less: {bad} ({100 * bad / max(tot, 1):.2f} %)")
    assert bad / max(tot, 1) < 0.02, "the matched cells do not follow the rivers down"
    R.drop(columns="geometry").to_csv(DATA / "match.csv", index=False)
    cells = sorted({(int(j), int(i)) for j, i in zip(R["gj"], R["gi"]) if j >= 0})
    np.save(DATA / "glofas" / "cells.npy", np.array(cells, np.int32))
    print("saved", DATA / "match.csv", f"; {len(cells)} distinct cells")


def terrain() -> None:
    import get_shomal as gs                                    # the Caspian reel's GMT and EOX helpers
    gs.OUT = DATA
    gs.relief(BOX, "30s", "dem_30s.nc")                        # SRTM15+ via GMT, 30 arc-seconds (about 0.9 km)
    gs.eox(BOX, 0.004, "s2_iran.jpg")                          # EOX Sentinel-2 cloudless 2016 (CC BY 4.0), about 400 m


# ── GloFAS v4 (Copernicus Emergency Management Service, EWDS; the CEMS-FLOODS licence is the owner's to accept) ──────────
GLOFAS = DATA / "glofas"
NORMAL_YEARS = range(1991, 2021)                              # the WMO normal period
WY = ("2025-09-23", "2026-09-22")                             # the water year 1404: 1 Mehr 1404 to 31 Shahrivar 1405


def ewds():
    import os
    import cdsapi
    key = next(line.split(":", 1)[1].strip() for line in open(os.path.expanduser("~/.cdsapirc")) if line.startswith("key:"))
    return cdsapi.Client(url="https://ewds.climate.copernicus.eu/api", key=key, quiet=True, retry_max=5, sleep_max=60)


def request(year: int, months: list[int], product: str) -> dict:
    W, S, E, N = BOX
    return {"system_version": ["version_4_0"], "hydrological_model": ["lisflood"], "product_type": [product],
            "timespan": ["time_mean"], "variable": ["average_river_discharge_in_the_last_24_hours"],
            "year": [str(year)], "month": [f"{m:02d}" for m in months], "day": [f"{d:02d}" for d in range(1, 32)],
            "data_format": "netcdf", "download_format": "unarchived", "area": [N, W, S, E]}


def fetch_one(name: str, req: dict, keep_full: bool) -> str:
    """Download one request, keep the matched cells' daily series (and the full fields if keep_full), delete the raw."""
    import numpy as np
    import xarray as xr
    out = GLOFAS / f"cells_{name}.npz"
    if out.exists():
        return f"have {out.name}"
    raw = GLOFAS / f"raw_{name}.nc"
    ewds().retrieve("cems-glofas-historical", req, str(raw))
    ds = xr.open_dataset(raw)
    v = [k for k in ds.data_vars if ds[k].ndim == 3][0]
    tn = [d for d in ds[v].dims if d not in ("latitude", "longitude", "lat", "lon")][0]
    q = ds[v].transpose(tn, ...).values.astype(np.float32)          # time, lat, lon (north to south, as upArea)
    lat = ds[[c for c in ds.coords if c.startswith("lat")][0]].values
    lon = ds[[c for c in ds.coords if c.startswith("lon")][0]].values
    if lat[0] < lat[-1]:
        q, lat = q[:, ::-1], lat[::-1]
    assert q.shape[1:] == (330, 430), q.shape
    # the grid must be the static maps' grid, cell for cell (Open-Meteo's copy of GloFAS sits one cell west of it):
    # the same centres, and the big matched cells carrying more water than every neighbour
    up = xr.open_dataset(GLOFAS / "upArea_iran.nc")["Band1"]
    assert np.allclose(lat, up["lat"].values, atol=1e-4) and np.allclose(lon, up["lon"].values, atol=1e-4), "grid differs"
    cells = np.load(GLOFAS / "cells.npy")
    mean = np.nanmean(q, axis=0)
    A = np.nan_to_num(up.values)
    big = [(j, i) for j, i in cells if A[j, i] > 2e9 and 0 < j < 329 and 0 < i < 429]
    ok = sum(mean[j, i] >= np.nanmax(np.where(np.eye(3, dtype=bool)[1][:, None] & np.eye(3, dtype=bool)[1][None, :], -1,
                                               mean[j - 1:j + 2, i - 1:i + 2])) * 0.95 for j, i in big)
    assert ok >= 0.9 * len(big), f"only {ok} of {len(big)} big river cells carry more than their neighbours: grid shifted?"
    times = ds[tn].values.astype("datetime64[D]")
    np.savez_compressed(out, time=times, q=q[:, cells[:, 0], cells[:, 1]])
    if keep_full:
        np.savez_compressed(GLOFAS / f"full_{name}.npz", time=times, q=q.astype(np.float32))
    mb = raw.stat().st_size / 1e6
    ds.close()
    raw.unlink()
    return f"saved {out.name}: {len(times)} days, raw was {mb:.0f} MB"


def glofas(which: str) -> None:
    """which: 'probe' (one month, to measure), 'wy' (the water year 1404, full fields kept), 'normal' (1991-2020, cells)."""
    from concurrent.futures import ThreadPoolExecutor, as_completed
    GLOFAS.mkdir(exist_ok=True)
    jobs = []
    if which == "probe":
        jobs.append(("probe_2026_08_cons", request(2026, [8], "consolidated"), False))
        jobs.append(("probe_2026_08_int", request(2026, [8], "intermediate"), False))
    elif which == "wy":
        jobs.append(("wy_2025_cons", request(2025, [9, 10, 11, 12], "consolidated"), True))
        jobs.append(("wy_2026_cons", request(2026, list(range(1, 9)), "consolidated"), True))
        jobs.append(("wy_2026_int", request(2026, [9], "intermediate"), True))
    elif which == "normal":
        jobs += [(f"y{y}", request(y, list(range(1, 13)), "consolidated"), False) for y in NORMAL_YEARS]
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = {ex.submit(fetch_one, *j): j[0] for j in jobs}
        for f in as_completed(futs):
            print(futs[f], "->", f.result(), flush=True)


def main() -> None:
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    if len(sys.argv) > 2 and sys.argv[1] == "glofas":
        glofas(sys.argv[2])
        return
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", nargs="+", choices=["hydrosheds", "destinations", "network", "terrain", "match", "iranup"])
    a = ap.parse_args()
    for s in a.step:
        {"hydrosheds": hydrosheds, "destinations": destinations, "network": network, "terrain": terrain, "match": match, "iranup": iranup}[s]()


if __name__ == "__main__":
    main()
