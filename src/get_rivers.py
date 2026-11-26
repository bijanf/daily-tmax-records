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


BOX = (43.0, 24.0, 64.5, 40.5)                                # W, S, E, N: Iran and a margin for the 3D (seas, neighbours)


def terrain() -> None:
    import get_shomal as gs                                    # the Caspian reel's GMT and EOX helpers
    gs.OUT = DATA
    gs.relief(BOX, "30s", "dem_30s.nc")                        # SRTM15+ via GMT, 30 arc-seconds (about 0.9 km)
    gs.eox(BOX, 0.004, "s2_iran.jpg")                          # EOX Sentinel-2 cloudless 2016 (CC BY 4.0), about 400 m


def main() -> None:
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", nargs="+", choices=["hydrosheds", "destinations", "network", "terrain"])
    a = ap.parse_args()
    for s in a.step:
        {"hydrosheds": hydrosheds, "destinations": destinations, "network": network, "terrain": terrain}[s]()


if __name__ == "__main__":
    main()
