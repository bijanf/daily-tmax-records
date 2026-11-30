"""The 3D of the Caspian coast reel (coastline_fa), rendered by Blender 4.5 EEVEE. It reuses the Caspian rain reel's terrain,
light, haze and ribbon code (src/shomal_blender.py, pointed at outputs/onebit/coastline) and adds:

    two pictures    the close packs (gomishan, astara) carry Landsat true colour of 1995 and 2026; 'mix' crossfades them
                    (0 = 1374, 1 = 1405), as the date label on the page flips
    the 1374 edge   the measured sea edge of 1995 (src/get_coastline.py) as a gold line just above the ground
Heights are exaggerated (VE per shot, stated in the first comment); the wide shots use the two-coasts reel's Iran terrain.

    B=~/opt/blender-4.5.17-linux-x64/blender
    $B -b --python src/coastline_blender.py -- --shot hook --still 2.0
    $B -b --python src/coastline_blender.py -- --shot hook                # every frame not yet on disk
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

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import shomal_blender as SB      # noqa: E402

BUILD = ROOT / "outputs" / "onebit" / "coastline"
F = json.loads((BUILD / "film.json").read_text(encoding="utf-8"))
SB.BUILD, SB.F = BUILD, F
FPS = F["fps"]

# cam keys: [t, lon, lat (looked at), distance km, azimuth (from north, towards the camera), elevation, vertical fov]
SHOTS = dict(
    # from the north, looking south along the coast (sea on the right): the coast runs up the frame (30 Nov stills)
    hook=dict(terrain="gomishan", ve=4.0, sun=(40.0, 200.0), haze=(400.0, 0.35), mix=("flip",),
              cam=[[0, 53.98, 37.10, 46, 8, 62, 40], [9.0, 53.98, 37.10, 42, 12, 63, 40]]),
    level=dict(terrain="iran", ve=8.0, sun=(38.0, 215.0), haze=(2300.0, 0.42),
               cam=[[0, 51.0, 38.3, 2300, 186, 46, 40], [9.0, 51.0, 38.4, 2200, 190, 45, 40]]),
    gomishan=dict(terrain="gomishan", ve=4.0, sun=(40.0, 200.0), haze=(400.0, 0.35), mix=(1.0,), edge=0.8,
                  cam=[[0, 53.98, 37.10, 42, 12, 63, 40], [12.5, 53.98, 37.08, 36, 16, 64, 40]]),
    astara=dict(terrain="astara", ve=2.0, sun=(38.0, 160.0), haze=(400.0, 0.35), mix=("flip",), edge=3.0,
                cam=[[0, 48.87, 38.36, 24, 80, 56, 40], [11.5, 48.87, 38.37, 21, 86, 55, 40]]),   # steep: the frame stays on the close terrain (audit 2)
    memory=dict(terrain="gomishan", ve=4.0, sun=(40.0, 200.0), haze=(400.0, 0.35), mix=(0.0,),
                cam=[[0, 53.98, 37.10, 46, 8, 62, 40], [11.0, 53.98, 37.10, 44, 4, 61, 40]]),
    # the Gorgan Bay reel's own pictures, 1374 then 1405, from the north-west over the sea
    gorgan=dict(terrain="gorgan", ve=4.0, sun=(40.0, 200.0), haze=(500.0, 0.35), mix=("flip",),
                cam=[[0, 53.72, 36.84, 56, 350, 74, 40], [8.0, 53.72, 36.84, 52, 352, 73, 40]]),   # steep: the frame stays on the pictures
    end=dict(terrain="iran", ve=8.0, sun=(24.0, 230.0), haze=(2300.0, 0.42),
             cam=[[0, 51.0, 38.0, 2200, 192, 44, 40], [9.5, 51.0, 38.0, 2350, 198, 46, 40]]),
)


def two_picture_material(ter, name: str):
    T = ter.T
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    N = SB.Nodes(mat.node_tree)
    out = N.n["Material Output"]
    N.n.remove(N.n["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord")
    ims = []
    for y in ("1995", "2026"):
        im = N.new("ShaderNodeTexImage", interpolation="Cubic", extension="EXTEND")
        im.image = SB.image(BUILD / T["pics"][y]["file"])
        N.link(tc.outputs["UV"], im.inputs["Vector"])
        ims.append(im)
    mix = N.new("ShaderNodeMixRGB", blend_type="MIX")
    N.link(N.value("mix", 1.0), mix.inputs["Fac"])
    N.link(ims[0].outputs["Color"], mix.inputs["Color1"]); N.link(ims[1].outputs["Color"], mix.inputs["Color2"])
    hsv = N.new("ShaderNodeHueSaturation", in_Saturation=1.08, in_Value=1.0)
    N.link(mix.outputs["Color"], hsv.inputs["Color"])
    land = N.new("ShaderNodeBsdfPrincipled", in_Roughness=0.9)
    land.inputs["Specular IOR Level"].default_value = 0.2
    N.link(hsv.outputs["Color"], land.inputs["Base Color"])
    N.link(SB.haze(N, land.outputs[0]), out.inputs["Surface"])
    return mat


def build(key: str, samples: int):
    S = SHOTS[key]
    sc = SB.setup_scene(samples, vol_end=3000.0)
    sun = SB.world(sc, *S["sun"])
    T0 = F["terrains"][S["terrain"]]
    frame = ((T0["box"][0] + T0["box"][2]) / 2, (T0["box"][1] + T0["box"][3]) / 2)
    ter = SB.Terrain(S["terrain"], S["ve"], frame=frame)
    if "pics" in T0:
        ter.mesh(two_picture_material(ter, S["terrain"] + "_two"))
    else:
        ter.mesh(SB.ground_material(ter))
    out = SB.Terrain("outer", S["ve"], frame=frame, hole=T0["box"], drop_km=0.06 if S["terrain"] == "iran" else 0.02)
    out.mesh(SB.ground_material(out))
    out.obj.visible_shadow = False      # the exaggerated Alborz of the horizon cast long shadows on the coast (30 Nov stills)
    SB.set_value("haze_km", S["haze"][0]); SB.set_value("haze_light", S["haze"][1])
    fx = dict(ter=ter, sun=sun, sc=sc)
    if S.get("edge") is not None:
        lines = []
        for L in T0["edge1374"]:
            L = np.asarray(L)
            X, Y = ter.xy(L[:, 0], L[:, 1])
            Z = ter.zkm(L[:, 0], L[:, 1], 25.0)
            lines.append(np.c_[X, Y, Z])
        SB.ribbons("edge1374", lines, 0.09 if S["terrain"] == "gomishan" else 0.05,
                   SB.emissive("edge1374", (1.0, 0.76, 0.22), 1.8, "edge_alpha"))
    cam = SB.camera(sc)
    cam.data.clip_end = 20000.0
    return sc, cam, ter, fx


def scene_of(key):
    return next(s for s in F["scenes"] if s["key"] == key)


def state(key: str, t: float, fx: dict):
    S = SHOTS[key]
    sc_ = scene_of(key)
    SB.set_value("t", sc_["start"] + t)
    if "mix" in S:
        m = S["mix"][0]
        if m == "flip":
            a, b = sc_["flip"]
            m = SB.ease(SB.seg(t, a, b))
        SB.set_value("mix", float(m))
    if S.get("edge") is not None:
        SB.set_value("edge_alpha", 0.95 * SB.ease(SB.seg(t, S["edge"], S["edge"] + 1.0)))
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
    ap.add_argument("--samples", type=int, default=24)
    a = ap.parse_known_args(argv)[0]
    sc, cam, ter, fx = build(a.shot, a.samples)
    fx["cam"] = cam
    if not a.still:
        n = round(scene_of(a.shot)["length"] * FPS)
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
        state(a.shot, t, fx)
        sc.render.filepath = str(out / f"{a.shot}_{t:05.2f}.jpg")
        bpy.ops.render.render(write_still=True)
        (out / f"{a.shot}_{t:05.2f}.json").write_text(json.dumps(pins(fx)))
        print(f"STILL {a.shot} t={t:.2f}", flush=True)


if __name__ == "__main__":
    main()
