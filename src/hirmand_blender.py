"""The 3D of «امسال هامون بیشتر آب داشت یا گودِ زره؟» (hirmand_fa), rendered by Blender 4.5 EEVEE. It reuses the Caspian rain
reel's terrain, light, haze and ribbon code (src/shomal_blender.py, pointed at outputs/onebit/hirmand) and the Caspian coast
reel's two-picture ground ('mix' 0 = picture a, 1 = picture b, as the page's date label flips), and adds:

    the route     Alcis's line of the southern route from Kamal Khan to Gowd-e Zereh (feas_hirmand/src/alcis), a gold line just
                  above the ground, fading in at the scene's cue
Heights are exaggerated (VE per shot, stated in the first comment).

    B=~/opt/blender-4.5.17-linux-x64/blender
    $B -b --python src/hirmand_blender.py -- --shot hook --still 2.0
    $B -b --python src/hirmand_blender.py -- --shot hook                # every frame not yet on disk
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import shomal_blender as SB      # noqa: E402

BUILD = ROOT / "outputs" / "onebit" / "hirmand"
F = json.loads((BUILD / "film.json").read_text(encoding="utf-8"))
SB.BUILD, SB.F = BUILD, F
FPS = F["fps"]

# cam keys: [t, lon, lat (looked at), distance km, azimuth (from north, towards the camera), elevation, vertical fov]
WIDE = dict(terrain="sistan", ve=6.0, sun=(42.0, 225.0), haze=(1400.0, 0.36))
CLOSE = dict(terrain="gowd", ve=6.0, sun=(42.0, 225.0), haze=(700.0, 0.34))
SHOTS = dict(
    # from the south, looking north: Gowd-e Zereh near the bottom of the frame, the Hamoun higher, under the text column
    # the hook opens on spring 1405, crosses back to spring 1399 and forward again at the scene's flips (the short cut,
    # 2 Dec 2026; it was 1405 only)
    hook=dict(**WIDE, mix=("flips",), cam=[[0, 61.75, 30.78, 520, 180, 72, 40], [8.0, 61.75, 30.78, 500, 184, 72, 40]]),
    answer=dict(**WIDE, mix=(1.0,), cam=[[0, 61.75, 30.78, 500, 184, 72, 40], [9.0, 61.75, 30.78, 490, 188, 72, 40]]),
    before=dict(**WIDE, mix=(0.0,),        # 1399 only: the title names 1399 (audit round 1)
                cam=[[0, 61.75, 30.78, 520, 176, 72, 40], [11.0, 61.75, 30.78, 500, 180, 72, 40]]),
    chart=dict(**WIDE, mix=(1.0,), cam=[[0, 61.75, 30.78, 500, 180, 72, 40], [10.0, 61.75, 30.78, 520, 176, 72, 40]]),
    route=dict(**CLOSE, mix=("flip",), route=True,
               cam=[[0, 62.03, 30.235, 168, 180, 64, 40], [13.5, 62.03, 30.235, 158, 184, 65, 40]]),
    readings=dict(**CLOSE, mix=(1.0,), route=True,
                  cam=[[0, 62.03, 30.235, 158, 184, 65, 40], [15.0, 62.03, 30.235, 168, 178, 64, 40]]),
    chahnimeh=dict(terrain="chahnimeh", ve=4.0, sun=(42.0, 225.0), haze=(400.0, 0.34), mix=("flip",),
                   cam=[[0, 61.62, 30.80, 52, 180, 62, 40], [13.0, 61.62, 30.80, 48, 184, 63, 40]]),
    end=dict(**WIDE, mix=(1.0,), cam=[[0, 61.75, 30.78, 500, 184, 72, 40], [9.5, 61.75, 30.78, 540, 176, 71, 40]]),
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
    for k in ("a", "b"):
        im = N.new("ShaderNodeTexImage", interpolation="Cubic", extension="EXTEND")
        im.image = SB.image(BUILD / T["pics"][k]["file"])
        N.link(tc.outputs["UV"], im.inputs["Vector"])
        ims.append(im)
    mix = N.new("ShaderNodeMixRGB", blend_type="MIX")
    N.link(N.value("mix", 1.0), mix.inputs["Fac"])
    N.link(ims[0].outputs["Color"], mix.inputs["Color1"]); N.link(ims[1].outputs["Color"], mix.inputs["Color2"])
    hsv = N.new("ShaderNodeHueSaturation", in_Saturation=1.06, in_Value=1.0)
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
    ter.mesh(two_picture_material(ter, S["terrain"] + "_two"))
    out = SB.Terrain("outer", S["ve"], frame=frame, hole=T0["box"], drop_km=0.02)
    out.mesh(SB.ground_material(out))
    out.obj.visible_shadow = False
    SB.set_value("haze_km", S["haze"][0]); SB.set_value("haze_light", S["haze"][1])
    fx = dict(ter=ter, sun=sun, sc=sc)
    if S.get("route"):
        lines = []
        for L in T0["route"]:
            L = np.asarray(L)
            X, Y = ter.xy(L[:, 0], L[:, 1])
            Z = ter.zkm(L[:, 0], L[:, 1], 30.0)
            lines.append(np.c_[X, Y, Z])
        SB.ribbons("route", lines, 0.35, SB.emissive("route", (1.0, 0.76, 0.22), 2.0, "route_alpha"))
    cam = SB.camera(sc)
    cam.data.clip_end = 20000.0
    return sc, cam, ter, fx


def scene_of(key):
    return next(s for s in F["scenes"] if s["key"] == key)


def state(key: str, t: float, fx: dict):
    S = SHOTS[key]
    sc_ = scene_of(key)
    SB.set_value("t", sc_["start"] + t)
    m = S["mix"][0]
    if m == "flip":
        a, b = sc_["flip"]
        m = SB.ease(SB.seg(t, a, b))
    elif m == "flips":                               # picture b first, then a, b, ... at each crossing of the scene's list
        m = 1.0
        for j, (a, b) in enumerate(sc_["flips"]):
            m += ((0.0 if j % 2 == 0 else 1.0) - m) * SB.ease(SB.seg(t, a, b))
    SB.set_value("mix", float(m))
    if S.get("route"):
        at = sc_.get("route", 0.0)
        SB.set_value("route_alpha", 0.95 * SB.ease(SB.seg(t, at, at + 1.0)) if at > 0 else 0.95)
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
    ap.add_argument("--pins", action="store_true", help="only re-project the labels of every frame (no render)")
    a = ap.parse_known_args(argv)[0]
    sc, cam, ter, fx = build(a.shot, a.samples)
    fx["cam"] = cam
    if a.pins:                                       # the places changed, the pictures did not (audit round 2)
        n = round(scene_of(a.shot)["length"] * FPS)
        out = BUILD / "frames" / a.shot
        for k in range(n):
            state(a.shot, k / FPS, fx)
            bpy.context.view_layer.update()            # the camera's matrix, which a render would update
            (out / f"{k:05d}.json").write_text(json.dumps(pins(fx)))
        print(f"PINS {a.shot} {n}", flush=True)
        return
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
