"""The rivers reel in 3D (rivers_fa, «آبِ رودهای ایران کجا می‌رود؟»): the packs src/rivers_blender.py renders. The owner
sent on 26 Nov 2026 a reel of Germany's rivers (ground coloured by the sea each basin drains to, river flow through a year)
and asked "Could we make something similar for Iran? In movie? Nicely?".

Units are km on a flat map (x east, y north; longitude scaled at 32.25 N), heights in metres in the packs.

    iran/heights.bin       SRTM15+ (GMT @earth_relief_30s) every second point (about 1.8 km), m above sea, water at 0
    iran/ground_<look>.jpg the ground picture: EOX Sentinel-2 cloudless 2016 (CC BY 4.0) inside Iran tinted by where its
                           water ends (HydroBASINS level 12 sinks, src/get_rivers.py), the neighbours faded, the seas
                           flat, every HydroRIVERS reach over 100 km2 of upstream area drawn in its destination's colour
    walls.npz              the reaches drawn as walls: points (lon, lat), the reach of each point, the destination of each
                           reach, and its height: the area of IRAN's land whose water passes through the reach
                           (src/get_rivers.py iranup; no modelled flow: GloFAS v4 failed the dry-reach test, 26 Nov 2026)

    python -I src/rivers3d.py          # outputs/onebit/rivers
"""

from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "rivers"
BUILD = ROOT / "outputs" / "onebit" / "rivers"
BOX = (43.0, 24.0, 64.5, 40.5)                                  # W, S, E, N (src/get_rivers.py)
LON0, LAT0 = 53.75, 32.25                                        # the map's origin
KX, KY = 111.32 * math.cos(math.radians(LAT0)), 110.574          # km a degree
DEST = ["gulf", "caspian", "urmia", "central", "east", "karakum"]
# the destinations' colours: (daylight, dark)
COLOURS = dict(gulf=("#2F6E99", "#4F8FE0"), caspian=("#23897C", "#2EC4B0"), urmia=("#7B5EA7", "#B08AE8"),
               central=("#C98A12", "#E8A93A"), east=("#B5532F", "#E8714A"), karakum=("#6E7A2E", "#B9C15A"))
SHATT_KM2 = 500_000                                              # reaches below the Tigris and Euphrates' meeting


def rgb(h: str) -> np.ndarray:
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float64)


def relief():
    import xarray as xr
    z = xr.open_dataset(DATA / "terrain" / "dem_30s.nc")["z"]
    lat, lon, h = z["lat"].values, z["lon"].values, z.values.astype(np.float64)
    if lat[0] < lat[-1]:
        lat, h = lat[::-1], h[::-1]
    return h, lat, lon


def water_mask(w: int, h: int) -> np.ndarray:
    """GSHHG water (lakes and the Caspian count) at the centres of a w x h picture over BOX, by GMT."""
    W, S, E, N = BOX
    out = DATA / "terrain" / f"water_{w}x{h}.nc"
    if not out.exists():
        subprocess.run(["gmt", "grdlandmask", f"-R{W}/{E}/{S}/{N}", f"-I{w}+n/{h}+n", "-r", "-Df", "-N1/0/1/0/1", f"-G{out}"],
                       check=True)
    import xarray as xr
    m = xr.open_dataset(out)["z"]
    v = m.values
    if m["lat"].values[0] < m["lat"].values[-1]:
        v = v[::-1]
    assert v.shape == (h, w), (v.shape, (h, w))
    return v > 0.5


def raster(geoms_values, w: int, h: int, fill: int = 0) -> np.ndarray:
    from rasterio import features
    from rasterio.transform import from_bounds
    W, S, E, N = BOX
    return features.rasterize(geoms_values, out_shape=(h, w), transform=from_bounds(W, S, E, N, w, h), fill=fill,
                              dtype="uint8", all_touched=False)


def heights() -> dict:
    d = BUILD / "iran"
    d.mkdir(parents=True, exist_ok=True)
    h, lat, lon = relief()
    z = np.maximum(h, 0.0)[::2, ::2].astype(np.float32)
    la, lo = lat[::2], lon[::2]
    (d / "heights.bin").write_bytes(z.tobytes())
    return dict(file="iran/heights.bin", nx=int(z.shape[1]), ny=int(z.shape[0]), lat0=float(la[0]), lat1=float(la[-1]),
                lon0=float(lo[0]), lon1=float(lo[-1]), max_m=float(z.max()))


def ground() -> dict:
    """The two ground pictures (daylight and dark) at the EOX picture's pixels."""
    import geopandas as gpd
    from PIL import Image, ImageDraw
    from scipy import ndimage

    Image.MAX_IMAGE_PIXELS = None
    d = BUILD / "iran"
    pic = np.asarray(Image.open(DATA / "terrain" / "s2_iran.jpg").convert("RGB"), np.float64)
    H, Wd = pic.shape[:2]
    W, S, E, N = BOX
    water = water_mask(Wd, H)
    ne = gpd.read_file(ROOT / "data" / "khazar" / "ne" / "ne_10m_admin_0_countries.shp")
    iran = ne[ne["ADM0_A3"] == "IRN"].geometry.union_all()
    inside = raster([(iran, 1)], Wd, H).astype(bool) & ~water
    B = gpd.read_file(DATA / "hybas12_iran.gpkg")
    full = gpd.read_file(DATA / "hybas12.gpkg", ignore_geometry=True)[["HYBAS_ID", "DIST_SINK"]]
    B = B.merge(full, on="HYBAS_ID", how="left")
    code = raster([(g, DEST.index(k) + 1) for g, k in zip(B.geometry, B["dest"])], Wd, H)
    # a unit's polygon can leave a pixel of Iran unclaimed along the border: give it the nearest unit's code
    miss = inside & (code == 0)
    idx = ndimage.distance_transform_edt(code == 0, return_distances=False, return_indices=True)
    if miss.any():
        code[miss] = code[idx[0][miss], idx[1][miss]]
    # the border, a soft line of about 1.2 km
    edge = inside ^ ndimage.binary_erosion(inside, iterations=3)
    R = gpd.read_file(DATA / "rivers_iran.gpkg")
    R = R[(R["UPLAND_SKM"] >= 100) & (R["UPLAND_SKM"] < SHATT_KM2)]
    grey = pic.mean(-1, keepdims=True)
    out = {}
    for look in ("day", "dark"):
        if look == "day":
            base = 0.50 * pic + 0.50 * grey                              # Sentinel-2, less colour
            base = 255 - 0.80 * (255 - base)                              # and a little lighter
            paper = rgb("#EFE7DA")
            outside = 0.28 * base + 0.72 * paper                          # the neighbours: faded towards paper
            sea = np.broadcast_to(rgb("#B9CFDD"), pic.shape)
            k_tint, line_dark = 0.55, 0.62
        else:
            base = 0.45 * pic + 0.55 * grey
            base = 0.62 * base
            outside = 0.10 * base + np.broadcast_to(rgb("#1B1F26"), pic.shape) * 0.90
            sea = np.broadcast_to(rgb("#10151C"), pic.shape)
            k_tint, line_dark = 0.58, 1.0
        img = np.where(water[..., None], sea, outside).copy()
        tint = np.zeros_like(pic)
        for i, k in enumerate(DEST):
            m = code == i + 1
            tint[m] = rgb(COLOURS[k][0 if look == "day" else 1])
        if look == "day":
            mixed = base * (1 - k_tint) + (base / 255.0) * tint * k_tint * 1.15   # tint as a glaze over the picture
        else:
            mixed = base * (1 - k_tint) + tint * k_tint * (0.35 + 0.65 * base / 255.0)
        img[inside] = mixed[inside]
        img[edge] = img[edge] * 0.55 + (rgb("#3A2E25") if look == "day" else rgb("#E9E2D6")) * 0.45
        im = Image.fromarray(np.clip(img, 0, 255).round().astype(np.uint8), "RGB")
        draw = ImageDraw.Draw(im)
        for g, k, up in zip(R.geometry, R["dest"], R["UPLAND_SKM"]):
            c = rgb(COLOURS[k][0 if look == "day" else 1])
            c = tuple(int(v) for v in np.clip(c * line_dark if look == "day" else 0.55 * c + 0.45 * 255, 0, 255))
            wpx = int(round(1 + 2.4 * min(1.0, math.log10(up / 100.0) / 3.0)))
            for part in getattr(g, "geoms", [g]):
                xy = [((x - W) / (E - W) * Wd, (N - y) / (N - S) * H) for x, y in part.coords]
                if len(xy) > 1:
                    draw.line(xy, fill=c, width=wpx, joint="curve")
        # lakes and seas over the lines (the reaches HydroSHEDS runs through Urmia, the Hamuns, the reservoirs)
        a = np.asarray(im, np.float64)
        a[water] = np.asarray(sea)[water] if np.ndim(sea) == 3 else sea
        im = Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8), "RGB")
        im.save(d / f"ground_{look}.jpg", quality=92)
        out[look] = dict(file=f"iran/ground_{look}.jpg", w=Wd, h=H)
        print("saved", d / f"ground_{look}.jpg", flush=True)
        # the film's ground: the same picture untinted and without lines (the shader tints it as the film says)
        plain = np.where(water[..., None], sea, outside).copy()
        plain[inside] = base[inside]
        Image.fromarray(np.clip(plain, 0, 255).round().astype(np.uint8), "RGB").save(d / f"base_{look}.jpg", quality=92)
        out["base_" + look] = dict(file=f"iran/base_{look}.jpg", w=Wd, h=H)
    # the data picture: R the destination (code x 40), G the distance to the sink as a share of the destination's
    # longest (the colour runs up the rivers from where the water ends), B the river lines, A Iran's border
    from rasterio import features
    from rasterio.transform import from_bounds
    tr = from_bounds(W, S, E, N, Wd, H)
    dist = features.rasterize([(g, float(v)) for g, v in zip(B.geometry, B["DIST_SINK"])], out_shape=(H, Wd), transform=tr,
                              fill=0.0, dtype="float32")
    if miss.any():
        dist[miss] = dist[idx[0][miss], idx[1][miss]]
    share = np.zeros_like(dist)
    for i, k in enumerate(DEST):
        m = inside & (code == i + 1)
        top = np.percentile(dist[m], 98)
        share[m] = np.clip(dist[m] / top, 0, 1)
    lines = Image.new("L", (Wd, H), 0)
    draw = ImageDraw.Draw(lines)
    for g, up in zip(R.geometry, R["UPLAND_SKM"]):
        wpx = int(round(1 + 2.4 * min(1.0, math.log10(up / 100.0) / 3.0)))
        for part in getattr(g, "geoms", [g]):
            xy = [((x - W) / (E - W) * Wd, (N - y) / (N - S) * H) for x, y in part.coords]
            if len(xy) > 1:
                draw.line(xy, fill=255, width=wpx, joint="curve")
    L = np.asarray(lines).copy()
    L[water] = 0
    data = np.dstack([np.where(inside, code, 0) * 40, np.round(share * 255), L, edge * 255]).astype(np.uint8)
    Image.fromarray(data, "RGBA").save(d / "data.png", optimize=True)
    out["data"] = dict(file="iran/data.png", w=Wd, h=H)
    print("saved", d / "data.png", flush=True)
    return out


WALL_IRAN_KM2 = 500.0                                            # walls where at least this much of Iran drains through


def walls() -> dict:
    """The reaches drawn as walls: every reach through which at least WALL_IRAN_KM2 of Iran's land drains (IRAN_UP,
    src/get_rivers.py iranup), the Shatt al-Arab left out (its water is the Tigris' and the Euphrates')."""
    import geopandas as gpd
    R = gpd.read_file(DATA / "rivers_iran.gpkg")
    R = R[(R["IRAN_UP"] >= WALL_IRAN_KM2) & (R["UPLAND_SKM"] < SHATT_KM2)].reset_index(drop=True)
    pts, rid = [], []
    for i, g in enumerate(R.geometry):
        for part in getattr(g, "geoms", [g]):
            c = np.asarray(part.coords)[:, :2]
            if len(c) > 1:
                pts.append(c)
                rid.append(np.full(len(c), i))
    P = np.concatenate(pts).astype(np.float32)
    I = np.concatenate(rid).astype(np.int32)
    # a new piece starts where the reach changes or a multi-part reach jumps
    start = np.r_[True, (I[1:] != I[:-1])]
    k = 0
    for c in pts:
        start[k] = True
        k += len(c)
    # each reach's distance to its sink as the share the ground's colour front uses (the data picture's G at the reach's
    # middle point), so a wall takes its basin's colour when the front passes it
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    G = np.asarray(Image.open(BUILD / "iran" / "data.png"))[..., 1]
    W, S, E, N = BOX
    first = np.r_[0, np.nonzero(I[1:] != I[:-1])[0] + 1]
    counts = np.diff(np.r_[first, len(I)])
    mid = P[first + counts // 2]
    jj = np.clip(((N - mid[:, 1]) / (N - S) * G.shape[0]).astype(int), 0, G.shape[0] - 1)
    ii = np.clip(((mid[:, 0] - W) / (E - W) * G.shape[1]).astype(int), 0, G.shape[1] - 1)
    share = G[jj, ii].astype(np.float32) / 255.0
    rid_of_first = I[first]
    share_r = np.zeros(len(R), np.float32)
    share_r[rid_of_first] = share                                  # a multi-part reach keeps its last part's value
    np.savez_compressed(BUILD / "walls.npz", lonlat=P, reach=I, start=start, hyriv=R["HYRIV_ID"].values.astype(np.int64),
                        dest=np.array([DEST.index(x) for x in R["dest"]], np.int8), share=share_r,
                        iran_up=R["IRAN_UP"].values.astype(np.float32), upland=R["UPLAND_SKM"].values.astype(np.float32))
    print("walls:", len(R), "reaches,", len(P), "points")
    return dict(file="walls.npz", reaches=int(len(R)), points=int(len(P)))


def packs() -> None:
    BUILD.mkdir(parents=True, exist_ok=True)
    pack = dict(box=list(BOX), origin=[LON0, LAT0], km_deg=[KX, KY], dest=DEST,
                colours={k: list(v) for k, v in COLOURS.items()}, heights=heights(), ground=ground(), walls=walls())
    (BUILD / "packs.json").write_text(json.dumps(pack, indent=1, ensure_ascii=False), encoding="utf-8")
    print("saved", BUILD / "packs.json")


# ── the film's clock ─────────────────────────────────────────────────────────────────────────────────────────────────
def fa(s) -> str:
    return str(s).translate(str.maketrans("0123456789.", "۰۱۲۳۴۵۶۷۸۹٫"))


# Iran's six main basins (Ministry of Energy; FAO AQUASTAT, Fanack): the shares on screen are HydroSHEDS' and must stay
# within 1.5 % of these (src/get_rivers.py destinations printed the comparison, 26 Nov 2026)
OFFICIAL_KM2 = dict(gulf=424_500, caspian=174_000, urmia=51_800, central=824_400, east=103_200, karakum=44_200)


def shares() -> dict:
    import geopandas as gpd
    B = gpd.read_file(DATA / "hybas12_iran.gpkg", ignore_geometry=True)
    a = B.groupby("dest")["in_km2"].sum()
    tot = float(a.sum())
    off = sum(OFFICIAL_KM2.values())
    out = {}
    for k in DEST:
        ours, theirs = float(a[k]) / tot, OFFICIAL_KM2[k] / off
        assert abs(float(a[k]) / OFFICIAL_KM2[k] - 1) < 0.015, (k, float(a[k]), OFFICIAL_KM2[k])
        assert round(100 * ours) == round(100 * theirs), (k, ours, theirs)       # the same whole percent either way
        out[k] = dict(km2=round(float(a[k])), share=ours, official_share=theirs, pct=round(100 * ours))
    closed = sum(out[k]["share"] for k in ("urmia", "central", "east", "karakum"))
    out["closed"] = dict(share=closed, pct=round(100 * closed))
    out["no_ocean"] = dict(share=closed + out["caspian"]["share"], pct=round(100 * (closed + out["caspian"]["share"])))
    assert out["gulf"]["pct"] == 26 and out["caspian"]["pct"] == 11 and out["closed"]["pct"] == 63 and out["no_ocean"]["pct"] == 74
    assert out["gulf"]["pct"] + out["caspian"]["pct"] + out["closed"]["pct"] == 100
    return out


# the places named on the map: (lon, lat, name, water?) lakes snap to the GSHHG water body nearest the point (20 km)
PLACES = dict(
    gulf=(51.6, 27.4, "خلیج فارس", False), oman=(58.4, 25.2, "دریای عمان", False), caspian=(51.0, 38.6, "دریای کاسپین", False),
    urmia=(45.45, 37.75, "دریاچهٔ ارومیه", True), namak=(51.82, 34.71, "دریاچهٔ نمک", True), gavkhouni=(52.87, 32.16, "گاوخونی", True),
    bakhtegan=(53.95, 29.40, "بختگان", True), jazmurian=(58.82, 27.42, "جازموریان", False), lut=(58.60, 30.55, "لوت", False),
    kavir=(54.40, 34.60, "دشت کویر", False), hamun=(61.25, 31.30, "هامون", True), karakum=(60.0, 38.0, "قره‌قوم", False))


def places() -> dict:
    from scipy import ndimage
    W, S, E, N = BOX
    w, h = 2150, 1650                                                   # 0.01 degree
    water = water_mask(w, h)
    lab, n = ndimage.label(water)
    out = {}
    for k, (lon, lat, name, lake) in PLACES.items():
        if lake:
            j, i = int((N - lat) / (N - S) * h), int((lon - W) / (E - W) * w)
            r = 20
            win = lab[max(j - r, 0): j + r, max(i - r, 0): i + r]
            ids = [v for v in np.unique(win) if v]
            if ids:                                                       # a lake in GSHHG: its centre
                best = max(ids, key=lambda v: (win == v).sum())
                jj, ii = np.nonzero(lab == best)
                assert len(jj) < 400_000, (k, "snapped to the sea")
                lat, lon = N - (jj.mean() + 0.5) / h * (N - S), W + (ii.mean() + 0.5) / w * (E - W)
                print(f"  {k}: snapped to a GSHHG lake of {len(jj) * 1.1 * 0.94:.0f} km2 at {lon:.2f} E {lat:.2f} N")
            else:                                                         # a salt flat GSHHG does not draw: the given point
                print(f"  {k}: no GSHHG water within 20 km, kept {lon:.2f} E {lat:.2f} N")
        out[k] = dict(lon=round(float(lon), 3), lat=round(float(lat), 3), name=name)
    return out


def words(s: str | None) -> float:
    """The owner's reading weight of a string: a word 1, a number 0.4 (onebit_reading's rule)."""
    if not s:
        return 0.0
    import re
    toks = [t for t in re.split(r"[\s/]+", s.replace("{", "").replace("}", "")) if t and t not in ("،", "؛", ":", "·")]
    return sum(0.4 if re.fullmatch(r"[۰-۹0-9٫.,٬٪]+", t.strip("،؛:؟")) else 1.0 for t in toks)


def reading(sc: list[dict], pl: dict) -> None:
    """Each scene at least 1 s + its words at 2.5 a second (headline and small lines in full, chips, pins and card labels
    at half), and 3 s after its last string comes in (the owner, 9 and 12 Nov 2026)."""
    for s in sc:
        full = words(s["title"].replace("//", " ")) + words((s.get("small") or "").replace("//", " "))
        half = sum(words(c["text"]) for c in s.get("chips", [])) + sum(words(pl[p]["name"]) for p, _ in s.get("pins", []))
        half += sum(words(x) for x in s.get("card_words", []))
        need = 1.0 + (full + 0.5 * half) / 2.5
        last = max([0.0] + list(s.get("small_at", [])) + [c["at"] for c in s.get("chips", [])] + [a for _, a in s.get("pins", [])] + ([s["morph"]["at"]] if "morph" in s else [])
                   + [a for _, a in s.get("bar", [])] + ([s["bracket"]["at"]] if "bracket" in s else []))
        s["reading"] = dict(words=full + 0.5 * half, need=round(need, 2), last=last)
        assert s["length"] >= need - 1e-9, (s["key"], s["length"], need)
        assert s["length"] >= last + 3.0 - 1e-9, (s["key"], s["length"], last)


# FAO AQUASTAT, Iran country profile 2008 (read in the PDF, 26 Nov 2026), Table 3 "Water resources in major basins",
# percentage of the country's area / of its renewable water resources: Khazar 10/15, Persian Gulf and Gulf of Oman 25/46,
# Lake Oroomieh 3/5, Markazi 52/29, Hamoon 7/2, Sarakhs 3/3; its text: "All these basins, except the Persian Gulf and the
# Gulf of Oman basin, are interior basins. Almost half of the country's renewable water resources are located in the
# Persian Gulf and the Gulf of Oman basin, which only covers one fourth of the country (Table 3). On the other hand the
# Markazi basin, covering over half of the country, has less than one third of the total renewable water resources."
# The second estimate (the audit of 26 Nov 2026: the two disagree, so the film shows both as a range): the Ministry of
# Energy's water balance, the 45-year mean to water year 1389-90 over 609 study areas, renewable water by first-order basin
# in million m3, read in the Majlis Research Center's own report «بررسی کلی بیلان آب در کشور: وضعیت و چالش ها»
# (report.mrc.ir/article_9465, 22 May 2023; also relayed by Donya-e-Eqtesad no. 5758): «در مقیاس حوضه‌های آبریز درجه یک
# خلیج فارس و دریای عمان، دریای خزر، فلات مرکزی، دریاچه ارومیه، قره‌قوم و مرزی شرق، آب تجدیدپذیر به‌ترتیب با مقادیر
# 56929، 22465، 22290، 5071، 1675 و 1447 میلیون مترمکعب حاصل می‌شود» (sum 109,877: the «۱۱۰ میلیارد» made inside Iran).
AQUASTAT = dict(caspian=(10, 15), gulf=(25, 46), urmia=(3, 5), central=(52, 29), east=(7, 2), karakum=(3, 3))
BALANCE = dict(gulf=56_929, caspian=22_465, central=22_290, urmia=5_071, karakum=1_675, east=1_447)
# the land scenes' sources: the shares match FAO 1997 (Table 4) and the Iran Statistical Yearbook 1397 areas (via Fanack);
# AQUASTAT 2008 rounds the same basins to 25 / 10 / 65 / 75, so it is not named for them
SOURCES_BASINS = "HydroBASINS (WWF) · FAO 1997 · Iran Statistical Yearbook 1397 (via Fanack)"
SOURCES_WATER = "FAO AQUASTAT 2008 · Iran MoE water balance, 45-yr mean to 1389-90"


def water_shares(sh: dict) -> dict:
    """The renewable water of the bar's three parts as the range of the two official estimates (lo, hi), percent:
    FAO AQUASTAT 2008 Table 3 and the national 45-year balance."""
    assert sum(w for _, w in AQUASTAT.values()) == 100 and sum(a for a, _ in AQUASTAT.values()) == 100
    for k, (area, _) in AQUASTAT.items():
        assert abs(area - 100 * sh[k]["share"]) <= 2.0, (k, area, sh[k]["share"])   # its areas agree with ours within 2 points
    tot = sum(BALANCE.values())
    assert tot == 109_877
    closed = ("urmia", "central", "east", "karakum")
    fao = dict(gulf=AQUASTAT["gulf"][1], caspian=AQUASTAT["caspian"][1], closed=sum(AQUASTAT[k][1] for k in closed))
    bal = dict(gulf=round(100 * BALANCE["gulf"] / tot), caspian=round(100 * BALANCE["caspian"] / tot),
               closed=round(100 * sum(BALANCE[k] for k in closed) / tot))
    assert fao == dict(gulf=46, caspian=15, closed=39) and bal == dict(gulf=52, caspian=20, closed=28), (fao, bal)
    out = {k: (min(fao[k], bal[k]), max(fao[k], bal[k])) for k in fao}
    # what the words say must hold under both: «حدودِ نیمی» for the Gulf's basin, «حدودِ یک‌سوم» for the closed basins
    assert all(40 <= v <= 55 for v in out["gulf"]) and all(25 <= v <= 40 for v in out["closed"])
    return out


def rng(lo_hi) -> str:
    lo, hi = lo_hi
    return f"{fa(lo)} تا {fa(hi)}٪"


def scenes(sh: dict) -> list[dict]:
    p = lambda k: fa(sh[k]["pct"])
    ws = water_shares(sh)
    return [
        dict(key="hook", length=9.0, title="آبِ رودهای ایران // به کجا {می‌رود}؟",
             small="زمین، به رنگِ جایی که آبش به آن می‌رسد", small_at=[2.4],
             chips=[dict(text="بلندیِ دیواره: وسعتِ آبریز در ایران، نه مقدارِ آب", at=4.0)],
             sources="HydroSHEDS (WWF) · SRTM15+ · Sentinel-2 cloudless (EOX) · Natural Earth"),
        dict(key="gulf", length=10.5, title="فقط {یک‌چهارمِ} ایران // به اقیانوس راه دارد",
             small=f"خلیج فارس و دریای عمان: {p('gulf')}٪ خاکِ ایران", small_at=[2.6], bar=[("gulf", 2.8)],
             card_words=["خاکِ ایران، به جایی که آبش می‌رسد", "خلیج فارس و دریای عمان", p("gulf")],
             pins=[("gulf", 0.8), ("oman", 1.2)], sources=SOURCES_BASINS),
        # land does not pour: «آبش» (its water); the Caspian's own water, not "the Caspian", reaches no ocean (the
        # Volga-Don canal is a ship's route, not the water's)
        dict(key="caspian", length=9.0, title="کاسپین هم {دریاچه} است",
             small=f"{p('caspian')}٪ خاکِ ایران آبش به کاسپین می‌ریزد // و آبِ کاسپین به هیچ اقیانوسی نمی‌ریزد", small_at=[1.6, 3.6],
             bar=[("caspian", 1.8)], card_words=["کاسپین", p("caspian")],
             pins=[("caspian", 0.6)], sources=SOURCES_BASINS),
        # «خاکِ» (land), never «آبِ ۶۳٪ ایران»: that reads as 63 % of Iran's water (the Gulf basin carries most of it);
        # «نه به اقیانوس، نه به کاسپین»: the Caspian is no sea in the film's own terms
        dict(key="closed", length=11.5, title=f"{{{p('closed')}٪}} خاکِ ایران // آبش نه به اقیانوس می‌رسد، نه به کاسپین",
             small="به دریاچه‌های نمک و کویرها می‌رسد", small_at=[2.0], bar=[("closed", 2.4)],
             card_words=["حوضه‌های بسته", p("closed")],
             pins=[("urmia", 1.0), ("namak", 2.6), ("gavkhouni", 3.2), ("bakhtegan", 3.8), ("kavir", 4.4), ("lut", 5.0),
                   ("jazmurian", 5.6), ("hamun", 6.4), ("karakum", 7.0)],
             sources=SOURCES_BASINS),
        dict(key="tally", length=6.0, title=f"{{سه‌چهارمِ}} ایران // راهی به اقیانوس ندارد",
             small=None, small_at=[], bracket=dict(at=1.0, text=f"{fa(sh['no_ocean']['pct'])}٪ بدونِ راه به اقیانوس"),
             card_words=[f"{fa(sh['no_ocean']['pct'])}٪ بدونِ راه به اقیانوس"],
             sources=SOURCES_BASINS),
        # FAO: "Almost half of the country's renewable water resources are located in the Persian Gulf and the Gulf of
        # Oman basin, which only covers one fourth of the country"; the national balance gives 52 %: «حدودِ نیمی» holds
        # under both. The closed basins: 39 % (FAO) and 28 % (balance): «حدودِ یک‌سوم».
        dict(key="water", length=10.0, title="اما {حدودِ نیمی} از آبِ ایران // در همین یک‌چهارم است",
             small=f"حوضه‌های بسته: {p('closed')}٪ خاک، حدودِ یک‌سومِ آب", small_at=[3.4],
             morph=dict(at=1.2, header="آبِ تجدیدپذیرِ ایران، دو برآوردِ رسمی"),
             card_words=["آبِ تجدیدپذیرِ ایران، دو برآوردِ رسمی", rng(ws["gulf"]), rng(ws["caspian"]), rng(ws["closed"])],
             sources=SOURCES_WATER),
        dict(key="end", length=9.0, title="اگر می‌خواهید ادامه بدهم، // {با بازنشر انگیزه بدهید}",
             small="برای کسی بفرستید که فکر می‌کند همهٔ رودها به دریا می‌ریزند", small_at=[2.0], sources=""),
    ]


def tally(sh: dict) -> list[dict]:
    """The bar under the basin scenes: Iran's land by where its water ends, each part coming in with its scene (bar:
    [(key, at)]); the water scene turns it into the renewable water of the same parts, drawn at the middle of the two
    official estimates and labelled with both (wlo, whi)."""
    ws = water_shares(sh)
    out = [dict(key="gulf", pct=sh["gulf"]["pct"], name="خلیج فارس // و دریای عمان"),
           dict(key="caspian", pct=sh["caspian"]["pct"], name="کاسپین"),
           dict(key="closed", pct=sh["closed"]["pct"], name="حوضه‌های بسته")]
    for x in out:
        lo, hi = ws[x["key"]]
        x.update(wlo=lo, whi=hi, wmid=(lo + hi) / 2, wlabel=rng((lo, hi)))
    assert sum(x["pct"] for x in out) == 100 and out[1]["pct"] + out[2]["pct"] == sh["no_ocean"]["pct"]
    assert abs(sum(x["wmid"] for x in out) - 100) < 1e-9
    return out


def film() -> dict:
    sh = shares()
    pl = places()
    sc = scenes(sh)
    reading(sc, pl)
    t = 0.0
    for s in sc:
        s["start"] = round(t, 3)
        t += s["length"]
    import sys
    look = "dark" if "--dark" in sys.argv else "day"
    tl = tally(sh)
    for x in tl:                                                  # each part's film time
        s = next(s for s in sc if any(k == x["key"] for k, _ in s.get("bar", [])))
        x["at"] = round(s["start"] + dict(s["bar"])[x["key"]], 3)
    out = dict(size=[1080, 1920], fps=25, look=look, colours={k: v[0 if look == "day" else 1] for k, v in COLOURS.items()}, palette={"day": {k: v[0] for k, v in COLOURS.items()}, "dark": {k: v[1] for k, v in COLOURS.items()}},
               scenes=sc, end=round(t, 3), places=pl, shares=sh, tally=tl)
    (BUILD / "film.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for s in sc:
        r = s["reading"]
        print(f"{s['key']:8s} {s['start']:6.2f} + {s['length']:5.2f} s: {r['words']:4.1f} words need {r['need']:5.2f} s, last at {r['last']:.1f} s")
    print(f"end {t:.2f} s; places", {k: (v['lon'], v['lat']) for k, v in pl.items()})
    return out


def main() -> None:
    import sys
    if "packs" in sys.argv[1:]:
        packs()
    if "film" in sys.argv[1:] or len(sys.argv) == 1:
        film()


if __name__ == "__main__":
    main()
