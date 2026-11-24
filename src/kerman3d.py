"""The Kerman reel in daylight 3D (kerman_fa, version 3): the owner, 24 Nov 2026, "Kerman too" (after "the Kerman reel is
not that nice like the alborz one. alborz has motions, 3D real topography"). The words and every number come from the
audited film of src/kerman.py (outputs/onebit/kerman/film.json); this module builds the terrains they are shown on.

    plain     the film's Rafsanjan frame (55.3-56.15 E, 30.15-31.03 N): GMT @earth_relief_03s (SRTM, about 90 m), every
              2nd point; the Landsat pictures of the stage (1987 and 2025, src/kerman_landsat) with a hillshade baked in
    sinking   Payne et al. 2025 (Sentinel-1, Oct 2014 - Dec 2022, cm a year down) on the same grid as the heights, so the
              page can lower the ground by rate x years x an exaggeration that is stated on screen
    iran      the regional relief and picture of the air reel (GMT @earth_relief_02m, EOX), for the opening over Kerman
              province, with the province's outline (geoBoundaries ADM1)

    python -I src/kerman.py         # the audited words and numbers (first)
    python -I src/kerman3d.py       # outputs/onebit/kerman3d
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import kerman as K  # noqa: E402
import terrain3d as T  # noqa: E402

ROOT = K.ROOT
BUILD = ROOT / "outputs" / "onebit" / "kerman3d"
V2 = ROOT / "outputs" / "onebit" / "kerman" / "film.json"
PLAIN_DEM = ROOT / "data" / "kerman" / "terrain" / "dem_plain_03s.nc"
REG = ROOT / "data" / "airme" / "terrain"
IRAN_BOX = (32.0, 18.0, 70.0, 42.0)


def sinking(lat, lon) -> np.ndarray:
    """Payne's rate (cm a year, down positive) at the heights' points (nearest pixel); 0 where it has no value."""
    import rasterio
    with rasterio.open(K.SUB / "payne" / "Rafsanjan_Bardsir_vU.geo.tif") as b:
        B = -b.read(1).astype(float) / 10.0
        t = b.transform
    B[~np.isfinite(B)] = 0.0
    LA, LO = np.meshgrid(lat, lon, indexing="ij")
    r = np.clip(((LA - t.f) / t.e).astype(int), 0, B.shape[0] - 1)
    c = np.clip(((LO - t.c) / t.a).astype(int), 0, B.shape[1] - 1)
    inside = (LA <= t.f) & (LA >= t.f + t.e * B.shape[0]) & (LO >= t.c) & (LO <= t.c + t.a * B.shape[1])
    from scipy import ndimage
    v = np.where(inside, B[r, c], 0.0)
    return ndimage.gaussian_filter(np.maximum(v, 0.0), 1.0)


def film() -> dict:
    BUILD.mkdir(parents=True, exist_ok=True)
    v2 = json.loads(V2.read_text(encoding="utf-8"))
    st = v2["stage"]
    box = (st["west"], st["south"], st["east"], st["north"])
    (BUILD / "plain").mkdir(exist_ok=True)
    h, lat, lon = T.relief(PLAIN_DEM)
    H = T.heights(h, lat, lon, BUILD / "plain" / "heights.bin", step=2)
    H["file"] = "plain/heights.bin"
    rate = sinking(lat[::2], lon[::2]).astype(np.float32)
    (BUILD / "plain" / "rate.bin").write_bytes(rate.tobytes())
    g = {}
    for yr in (st["then"], st["now"]):
        g[yr] = T.ground(h, lat, lon, K.STAGE / f"sat_{yr}.jpg", box, BUILD / "plain" / f"ground_{yr}.jpg", shade_x=2.5)
        g[yr]["file"] = f"plain/ground_{yr}.jpg"
    shutil.copy2(ROOT / "outputs" / "onebit" / "kerman" / "sink.png", BUILD / "plain" / "sink.png")
    (BUILD / "iran").mkdir(exist_ok=True)
    hi, lai, loi = T.relief(REG / "dem_02m.nc")
    HI = T.heights(hi, lai, loi, BUILD / "iran" / "heights.bin", step=2); HI["file"] = "iran/heights.bin"
    GI = T.ground(hi, lai, loi, REG / "s2.jpg", IRAN_BOX, BUILD / "iran" / "ground.jpg"); GI["file"] = "iran/ground.jpg"
    # Kerman province's outline as a drape on the Iran terrain: a thick gold line (geoBoundaries ADM1, simplified)
    from PIL import Image, ImageDraw
    pxd, (w0, s0, e0, n0) = 40, IRAN_BOX
    im = Image.new("RGBA", (round((e0 - w0) * pxd), round((n0 - s0) * pxd)), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    for ring in v2["zoom"]["kerman"]:
        xy = [((lo - w0) * pxd, (n0 - la) * pxd) for lo, la in ring]
        dr.polygon(xy, fill=(242, 181, 68, 46))
        dr.line(xy + [xy[0]], fill=(242, 181, 68, 255), width=7, joint="curve")
    im.save(BUILD / "iran" / "kerman_outline.png", optimize=True)
    for k, ph in v2["photos"].items():                      # the photographs and their depth, as version 2 has them
        for f in (ph["file"], ph["file"].replace("photo_", "depth_").replace(".jpg", ".png")):
            shutil.copy2(V2.parent / f, BUILD / f)
    out = dict(v2, terrains=dict(plain=dict(box=list(box), heights=H, ground=g[st["now"]], ground_then=g[st["then"]], rate="plain/rate.bin", sink="plain/sink.png"),
                                  iran=dict(box=list(IRAN_BOX), heights=HI, ground=GI, sink="iran/kerman_outline.png")),
               sink_x=600)                                    # the sinking on screen: 600 times its size (stated on screen)
    (BUILD / "film.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


def main() -> None:
    f = film()
    H = f["terrains"]["plain"]["heights"]
    r = np.frombuffer((BUILD / "plain" / "rate.bin").read_bytes(), np.float32)
    print(f"plain heights {H['nx']} x {H['ny']}, {H['max_m']:.0f} m top; sinking up to {r.max():.1f} cm a year on the mesh (smoothed); clock {f['end']} s")


if __name__ == "__main__":
    main()
