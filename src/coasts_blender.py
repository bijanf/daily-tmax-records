"""The 3D of the two-coasts reel (coasts_fa), rendered by Blender 4.5 EEVEE. It reuses the Caspian rain reel's terrain,
light, haze, ribbon and volume code (src/shomal_blender.py, pointed at outputs/onebit/coasts) and adds:

    columns     one year's rain at a station as a column of water, 1 m of rain = COL_KM km tall (WMO 1991-2020 normals)
    jet         the January 250 hPa core (ERA5 1991-2020) as gold streaks at 10.5 km, dashes running east
    moisture    Dec-Feb water-vapour flux stream lines from the Persian Gulf (ERA5), 1.5 km over the ground or the sea
    sinking     downward dashes at the half-degree points over the seas where Sep-Oct omega at 700 hPa > 0.04 Pa/s
                (the Gulf; none over the Caspian, where it is ~0.01): measured placement, drawn shape
    winter      cloud over the land where ERA5's Dec-Feb rain is (fx G): ILLUSTRATION placed by the measured field

    B=~/opt/blender-4.5.17-linux-x64/blender
    $B -b --python src/coasts_blender.py -- --shot hook --still 6.0
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import shomal_blender as SB      # noqa: E402

BUILD = ROOT / "outputs" / "onebit" / "coasts"
F = json.loads((BUILD / "film.json").read_text(encoding="utf-8"))
SB.BUILD, SB.F = BUILD, F
FPS = F["fps"]
COL_KM = 70.0                                     # 1 m of rain -> 70 km of column (stated in the first comment)

# cam keys: [t, lon, lat (looked at), distance km, azimuth (from north, towards the camera), elevation, vertical fov]
SHOTS = dict(
    # looking north from over the Gulf: Bushehr near, Anzali far (the approved pair; the page draws the two columns)
    hook=dict(terrain="iran", ve=8.0, sun=(38.0, 215.0), haze=(2300.0, 0.42),
              cam=[[0, 50.3, 34.6, 2950, 186, 44, 40], [8.5, 50.3, 34.6, 2820, 189, 43, 40]]),
    gauges=dict(terrain="iran", ve=8.0, sun=(38.0, 215.0), haze=(2300.0, 0.42),
                cam=[[0, 50.3, 34.6, 2820, 189, 43, 40], [7.5, 50.3, 34.7, 2740, 192, 42, 40]]),
    # autumn on the Gilan coast: the wind of Anzali's heavy-rain days (ISD, from 345 deg) across the sea, cloud and rain where
    # the Caspian reel's belts are (ILLUSTRATION placed by the stations); a higher, wider view than that reel's autumn shot
    north=dict(terrain="region", ve=3.0, sun=(30.0, 200.0), haze=(1100.0, 0.42), cloud=(900.0, 3600.0, 2.5),
               cloud_box=(49.2, 37.0, 50.6, 38.2), autumn=True,          # south 37.0, west 49.2 (were 36.75, 48.9): the far parts hatched (audit 2)
               cam=[[0, 49.62, 37.33, 105, 52, 21, 42], [12.5, 49.60, 37.32, 88, 46, 19, 42]]),     # from the NE, close: wind across; far views hatch the cloud (30 Nov)
    south=dict(terrain="gulf", ve=6.0, sun=(44.0, 230.0), haze=(1800.0, 0.40), sinking=True,
               cam=[[0, 52.2, 28.9, 520, 212, 20, 42], [12, 52.1, 28.95, 470, 208, 19, 42]]),
    winter=dict(terrain="iran", ve=8.0, sun=(30.0, 200.0), haze=(2300.0, 0.42), jet=True, moisture=True, cloud=(3200.0, 6000.0, 0.5),
                cam=[[0, 51.6, 31.0, 1500, 208, 31, 40], [13.5, 51.6, 31.2, 1380, 204, 30, 40]]),
    # the Zagros from over the Gulf: cloud where ERA5's Dec-Feb rain is over 50 mm a month (the page's columns cover the middle)
    zagros=dict(terrain="gulf", ve=6.0, sun=(32.0, 205.0), haze=(1800.0, 0.40), cloud=(3000.0, 6000.0, 0.5),
                cam=[[0, 51.4, 29.8, 430, 220, 24, 42], [8.5, 51.45, 29.9, 395, 216, 23, 42]]),
    end=dict(terrain="iran", ve=8.0, sun=(24.0, 230.0), haze=(2300.0, 0.42),
             cam=[[0, 51.5, 32.5, 2000, 195, 35, 40], [10, 51.5, 32.5, 2150, 200, 37, 40]]),
)


def water_column_material(name: str):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.surface_render_method = "BLENDED"
    N = SB.Nodes(mat.node_tree)
    out = N.n["Material Output"]
    N.n.remove(N.n["Principled BSDF"])
    glass = N.new("ShaderNodeBsdfPrincipled", in_Roughness=0.15, in_IOR=1.33)
    glass.inputs["Base Color"].default_value = SB.lin("#3E8FD6")
    glass.inputs["Emission Color"].default_value = SB.lin("#7FC1F2")
    glass.inputs["Emission Strength"].default_value = 0.55
    alpha = N.value("column_alpha", 1.0)
    tr = N.new("ShaderNodeBsdfTransparent")
    mix = N.new("ShaderNodeMixShader")
    N.link(N.math("MULTIPLY", alpha, 0.82), mix.inputs["Fac"]); N.link(tr.outputs[0], mix.inputs[1]); N.link(glass.outputs[0], mix.inputs[2])
    N.link(mix.outputs[0], out.inputs["Surface"])
    return mat


def column(name: str, base: Vector, radius_km: float, height_km: float, mat):
    import bmesh
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=radius_km, radius2=radius_km, depth=1.0)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(mat)
    ob["base"], ob["h"] = tuple(base), height_km
    set_column(ob, 1.0)
    return ob


def set_column(ob, grow: float):
    h = max(ob["h"] * grow, 0.05)
    b = Vector(ob["base"])
    ob.scale = (1.0, 1.0, h)
    ob.location = (b.x, b.y, b.z + h / 2)


def build(key: str, samples: int):
    S = SHOTS[key]
    # the volume range follows the shot's distance (EEVEE slices it): the wide Iran shots far, the close ones near
    sc = SB.setup_scene(samples, vol_end=dict(iran=2700.0, gulf=1200.0, region=400.0)[S["terrain"]])
    sc.eevee.volumetric_start = dict(iran=700.0, gulf=60.0, region=0.5)[S["terrain"]]
    sc.eevee.volumetric_sample_distribution = 0.0       # even slices: uneven ones bled the north cloud into a hatched band (30 Nov)
    sc.eevee.volumetric_samples = 256
    if "--noray" in sys.argv:
        sc.eevee.use_raytracing = False
    sun = SB.world(sc, *S["sun"])
    T0 = F["terrains"][S["terrain"]]
    frame = ((T0["box"][0] + T0["box"][2]) / 2, (T0["box"][1] + T0["box"][3]) / 2)
    ter = SB.Terrain(S["terrain"], S["ve"], frame=frame)
    ter.mesh(SB.ground_material(ter))
    if S["terrain"] == "region":            # the sea's ripples alias into a hatched band in the sun's glint at 200 km (30 Nov)
        for n in ter.obj.data.materials[0].node_tree.nodes:    # and the glossy sea mirrors the cloud bank as a hatched band
            if n.type == "BUMP":
                n.inputs["Strength"].default_value = 0.0
            if n.type == "BSDF_PRINCIPLED" and abs(n.inputs["IOR"].default_value - 1.33) < 1e-3:
                n.inputs["Roughness"].default_value = 0.55
                n.inputs["Specular IOR Level"].default_value = 0.25
    hole = F["terrains"][S["terrain"]]["box"]
    out = SB.Terrain("outer", S["ve"], frame=frame, hole=hole, drop_km=0.06)
    out.mesh(SB.ground_material(out))
    SB.set_value("haze_km", S["haze"][0]); SB.set_value("haze_light", S["haze"][1])
    fx = dict(ter=ter, sun=sun, sc=sc, columns=[])
    if S.get("columns"):
        mat = water_column_material("column")
        for p in S["columns"]:
            P = F["places"][p]
            fx["columns"].append(column(p, ter.point(P["lon"], P["lat"], 0.0), 24.0 if S["terrain"] == "iran" else 6.0,
                                        F["rain_mm"][p] / 1000.0 * COL_KM, mat))
    if S.get("jet"):
        J = np.array(F["jet"])
        X, Y = ter.xy(J[:, 0], J[:, 1])
        Z = 10.5 * ter.ve - (X * X + Y * Y) / (2 * SB.R_EARTH)   # 250 hPa, ~10.5 km
        line = np.c_[X, Y, Z]
        rng = np.random.default_rng(250)
        bands = [line + np.array([0, dy, dz]) for dy, dz in zip(rng.uniform(-110, 110, 28), rng.uniform(-14, 14, 28))]
        SB.ribbons("jet", bands, 5.0, SB.emissive("jet", (1.0, 0.72, 0.30), 2.4, "jet_alpha", comet=(18.0, 14.0, 30.0)),
                   phases=rng.uniform(0, 30, len(bands)))
    if S.get("moisture"):
        lines = []
        for L in F["moisture"]:
            L = np.array(L)
            X, Y = ter.xy(L[:, 0], L[:, 1])
            z = np.maximum(ter.zkm(L[:, 0], L[:, 1], 600.0), 1.5 * ter.ve - (X * X + Y * Y) / (2 * SB.R_EARTH))
            lines.append(np.c_[X, Y, SB.smooth1d(z, 2.0)])
        SB.ribbons("moisture", lines, 8.0, SB.emissive("moisture", (0.45, 0.88, 1.0), 2.2, "flow_alpha", comet=(9.0, 16.0)))
    if S.get("sinking"):
        lines = []
        for lon, lat, w in F["sinking"]:
            if w <= 0.04 or not (T0["box"][0] < lon < T0["box"][2] and T0["box"][1] < lat < T0["box"][3]):
                continue
            X, Y = ter.xy(lon, lat)
            z = np.linspace(6.5, 1.2, 40) * ter.ve - (X * X + Y * Y) / (2 * SB.R_EARTH)
            # tilted a hair towards the camera so the shared ribbon code gives the vertical line a face to the eye
            az = math.radians(S["cam"][0][4])
            k = np.linspace(0, 0.02, 40)
            lines.append(np.c_[X + k * math.sin(az), Y + k * math.cos(az), z])
        SB.ribbons("sinking", lines, 3.2, SB.emissive("sinking", (1.0, 0.60, 0.16), 1.6, "sink_alpha", comet=(7.0, 12.0, 26.0)),
                   vertical=False)
    if S.get("cloud"):
        if "--nocloud" not in sys.argv:
            SB.belt_volume(ter, "cloud", *S["cloud"], box=S.get("cloud_box")).visible_shadow = False   # its shadow is grainy (30 Nov)
    if S.get("autumn"):
        if "--norainvol" not in sys.argv:
            SB.belt_volume(ter, "rain", -20.0, 1100.0, 10.0, box=S["cloud_box"]).visible_shadow = False
        frm = math.radians(345.0)
        d = np.array([-math.sin(frm), -math.cos(frm)])
        lines = []
        rng = np.random.default_rng(7)
        for k in range(44):
            end = np.array([rng.uniform(49.1, 50.6), 0.0])
            end[1] = 37.50 - 0.15 * (end[0] - 49.1) + rng.uniform(-0.02, 0.06)
            L = rng.uniform(0.6, 1.2)
            s_ = np.linspace(-L, 0, 40)
            lon = end[0] + s_ * d[0] / math.cos(math.radians(37.5)); lat = end[1] + s_ * d[1]
            X, Y = ter.xy(lon, lat)
            lines.append(np.c_[X, Y, (0.5 * ter.ve) - (X * X + Y * Y) / (2 * SB.R_EARTH)])
        SB.ribbons("autumnwind", lines, 0.45, SB.emissive("autumnwind", (0.82, 0.92, 1.0), 1.15, "flow_alpha", comet=(8.0, 10.0)))
        # the Caspian reel's rain streaks alias into a hatched band at this distance (30 Nov stills): rain is the volume only
        fx["curtains"] = type("NoCurtains", (), {"update": lambda self, t: None})()
    cam = SB.camera(sc)
    cam.data.clip_end = 20000.0
    return sc, cam, ter, fx


def state(key: str, t: float, fx: dict):
    S = SHOTS[key]
    start = next(s["start"] for s in F["scenes"] if s["key"] == key)
    SB.set_value("t", start + t)
    for ob in fx["columns"]:
        set_column(ob, SB.ease(SB.seg(t, 1.0, 4.0)))
    SB.set_value("sink_alpha", 0.95 * SB.ease(SB.seg(t, 0.5, 1.5)))
    if key == "winter":                     # first the jet over the Gulf, then the Gulf's moisture, then the Zagros cloud
        SB.set_value("jet_alpha", 0.95 * SB.ease(SB.seg(t, 0.5, 2.0)) * (1 - 0.8 * SB.ease(SB.seg(t, 6.0, 7.0))))
        SB.set_value("flow_alpha", 0.9 * SB.ease(SB.seg(t, 5.8, 7.0)))
        SB.set_value("cloud_alpha", 0.16 * SB.ease(SB.seg(t, 8.0, 10.0)))
    elif key == "zagros":
        SB.set_value("cloud_alpha", 0.16)
    elif key == "north":                    # the cold wind first, then the rain at the coast as the card says it
        SB.set_value("flow_alpha", 0.85 * SB.ease(SB.seg(t, 0.3, 1.2)))
        SB.set_value("cloud_alpha", 1.0); SB.set_value("rain_alpha", 0.45 * SB.ease(SB.seg(t, 4.0, 5.5)))
        fx["curtains"].update(F["scenes"][[s["key"] for s in F["scenes"]].index(key)]["start"] + t)
    SB.look(fx["cam"], fx["ter"], SB.keyed(S["cam"], t))


def pins(fx: dict) -> dict:
    out = {}
    for k, P in F["places"].items():
        v = world_to_camera_view(fx["sc"], fx["cam"], fx["ter"].point(P["lon"], P["lat"], 0.0))
        out[k] = [round(v.x * 1080, 1), round((1 - v.y) * 1920, 1), bool(v.z > 0)]
    return out


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--shot", choices=list(SHOTS), required=True)
    ap.add_argument("--still", type=float, nargs="*")
    ap.add_argument("--samples", type=int, default=32)
    a = ap.parse_known_args(argv)[0]
    t0 = time.time()
    sc, cam, ter, fx = build(a.shot, a.samples)
    fx["cam"] = cam
    print(f"BUILD {a.shot} {time.time() - t0:.1f} s", flush=True)
    if not a.still:                         # every frame of the scene not yet on disk (frames/<shot>/)
        n = round(next(s["length"] for s in F["scenes"] if s["key"] == a.shot) * FPS)
        out = BUILD / "frames" / a.shot
        out.mkdir(parents=True, exist_ok=True)
        for k in range(n):
            jpg = out / f"{k:05d}.jpg"
            if jpg.exists() and (out / f"{k:05d}.json").exists():
                continue
            t1 = time.time()
            state(a.shot, k / FPS, fx)
            sc.render.filepath = str(jpg)
            bpy.ops.render.render(write_still=True)
            (out / f"{k:05d}.json").write_text(json.dumps(pins(fx)))
            print(f"FRAME {a.shot} {k}/{n} {time.time() - t1:.1f} s", flush=True)
        return
    out = BUILD / "stills"
    out.mkdir(parents=True, exist_ok=True)
    for t in a.still:
        t1 = time.time()
        state(a.shot, t, fx)
        sc.render.filepath = str(out / f"{a.shot}_{t:05.2f}.jpg")
        bpy.ops.render.render(write_still=True)
        (out / f"{a.shot}_{t:05.2f}.json").write_text(json.dumps(pins(fx)))
        print(f"STILL {a.shot} t={t:.2f} {time.time() - t1:.1f} s", flush=True)


if __name__ == "__main__":
    main()
