"""The two maps of the ice sequel (zagrosice_fa) and the two rivers drawn on the first:

1. «کارون و زاینده‌رود از دامنه‌های همین کوه‌ها راه می‌افتند»: the central Zagros (47.6-53.3 E, 30.1-34.0 N) in a daylight
   shaded relief (GMT, @earth_relief_15s), Iran's border, the neighbours veiled.
2. Iran's five glacier regions (Moussavi et al. 2009): Iran (43.6-63.6 E, 24.9-40.0 N), the same look (@earth_relief_01m).

The rivers are not drawn by hand: every HydroRIVERS reach whose upstream end lies on Zard-Kuh's slopes (within RADIUS of
the summit) is walked downstream (NEXT_DOWN); the Karun is the walk that passes Ahvaz, the Zayandeh Rud the walk that
passes Isfahan (each within 4 km of the city's point, asserted); of each kind the walk that starts nearest the summit is
drawn. Their lines go to maps.json in lon/lat; the page projects them with the map's own Mercator (region and size below).

    python -I src/zagrosice_maps.py          # outputs/onebit/zagrosice/maps/{rivers.png, iran.png, maps.json}
"""

from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path

import geopandas as gpd
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "onebit" / "zagrosice" / "maps"
RIV = ROOT / "data" / "rivers" / "rivers_iran.gpkg"
SUMMIT = (50.0772, 32.3646)                      # Zard-Kuh, GLO-30 (src/get_alborzice.py)
CITIES = dict(ahvaz=(48.684, 31.318), isfahan=(51.668, 32.654))
RADIUS = 20.0                                    # km: "the slopes of these mountains"
W = 1080
MAPS = dict(rivers=dict(region=(47.6, 53.3, 30.1, 34.0), grid="@earth_relief_15s"),
            iran=dict(region=(43.6, 63.6, 24.9, 40.0), grid="@earth_relief_01m"))
CPT = """# a daylight relief for the cream paper: low land sand, high land warm grey, the highest light
-500\t223/214/196\t0\t223/214/196
0\t233/224/204\t500\t228/214/186
500\t228/214/186\t1500\t211/192/158
1500\t211/192/158\t2500\t190/168/134
2500\t190/168/134\t3500\t168/150/124
3500\t168/150/124\t4500\t214/208/200
4500\t214/208/200\t6000\t245/243/240
B\t223/214/196
F\t245/243/240
N\t223/214/196
"""


def km(a: tuple, b: tuple) -> float:
    kx = 111.32 * math.cos(math.radians((a[1] + b[1]) / 2))
    return math.hypot((a[0] - b[0]) * kx, (a[1] - b[1]) * 110.574)


def rivers() -> dict:
    df = gpd.read_file(RIV, bbox=(46.0, 29.5, 54.5, 34.5))
    rows = {int(r.HYRIV_ID): r for r in df.itertuples()}
    print(f"{len(rows)} reaches in the box", flush=True)

    def coords(r) -> list:
        g = r.geometry
        parts = list(g.geoms) if g.geom_type == "MultiLineString" else [g]
        return [tuple(c) for p in parts for c in p.coords]

    def walk(rid: int) -> list:
        path, seen = [], set()
        while rid in rows and rid not in seen:
            seen.add(rid)
            path.append(rid)
            rid = int(rows[rid].NEXT_DOWN)
        return path

    found = {}
    for r in rows.values():
        c = coords(r)
        d0 = km(c[0], SUMMIT)
        if d0 > RADIUS:
            continue
        p = walk(int(r.HYRIV_ID))
        line = [xy for rid in p for xy in coords(rows[rid])]
        for name, city in (("karun", CITIES["ahvaz"]), ("zayandeh", CITIES["isfahan"])):
            dc = min(km(xy, city) for xy in line[::3])
            if dc <= 4.0 and (name not in found or d0 < found[name]["start_km"]):
                found[name] = dict(start_km=round(d0, 1), city_km=round(dc, 1), reaches=len(p),
                                   end=dict(endorheic=int(rows[p[-1]].ENDORHEIC), next_down=int(rows[p[-1]].NEXT_DOWN)),
                                   line=[[round(x, 4), round(y, 4)] for x, y in line])
    assert set(found) == {"karun", "zayandeh"}, f"found only {sorted(found)}"
    for k, v in found.items():
        print(f"{k}: starts {v['start_km']} km from the summit, passes {v['city_km']} km from its city, {v['reaches']} reaches, "
              f"{len(v['line'])} points, end {v['end']}", flush=True)
    return found


def gmt_map(name: str, cfg: dict) -> dict:
    w, e, s, n = cfg["region"]
    work = OUT / f"gmt_{name}"
    work.mkdir(parents=True, exist_ok=True)
    (work / "day.cpt").write_text(CPT)
    R, J = f"-R{w}/{e}/{s}/{n}", "-JM18c"
    sh = f"""set -e
gmt begin {name} png E400
gmt set MAP_FRAME_TYPE plain MAP_FRAME_PEN 0p
gmt grdimage {cfg['grid']} {R} {J} -Cday.cpt -I+d
gmt coast {R} {J} -S185/207/224 -Da -C185/207/224
gmt coast {R} {J} -EIR -M > iran.txt
gmt clip iran.txt {R} {J} -N
gmt plot -G239/231/218 -t35 << EOF
{w} {s}
{e} {s}
{e} {n}
{w} {n}
EOF
gmt clip -C
gmt coast {R} {J} -S185/207/224 -C185/207/224 -Da
gmt coast {R} {J} -EIR+p2.2p,110/92/72 -Da
gmt coast {R} {J} -N1/0.6p,140/128/112,- -W0.4p,120/140/160 -Da
gmt end
"""
    (work / "map.sh").write_text(sh)
    subprocess.run(["bash", "map.sh"], cwd=work, check=True)
    im = Image.open(work / f"{name}.png").convert("RGB")
    h = round(W * im.height / im.width)
    im.resize((W, h), Image.LANCZOS).save(OUT / f"{name}.png")
    return dict(region=[w, e, s, n], size=[W, h], proj="mercator")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    meta = {k: gmt_map(k, v) for k, v in MAPS.items()}
    meta["rivers"]["lines"] = rivers()
    (OUT / "maps.json").write_text(json.dumps(meta))
    print("wrote", OUT / "maps.json", {k: v["size"] for k, v in meta.items()})


if __name__ == "__main__":
    main()
