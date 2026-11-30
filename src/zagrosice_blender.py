"""The 3D of the ice sequel (zagrosice_fa): Sabalan and Zard-Kuh in daylight, rendered by Blender (4.5 LTS, EEVEE; open
source, GPL). Everything drawn is measured: the terrain is Copernicus GLO-30 (30 m, heights x VE, said in the first comment),
the picture is a real Landsat pass in true colour (src/get_zagrosice_pics.py), one per era, an EXAMPLE near the era's
median; the year change is a wipe in screen space (the film's line), right to left, the newer picture on the right.

The satellite pictures carry their own shadows (a morning pass in September, sun from the south-east at about 45 deg), so
the scene is lit from that side and the picture is also partly shown unlit: relief from Blender, colour from the satellite.
The square's edges dissolve into the haze and the sky (#7fa6cf over #e9dcc4, the Alborz reel's), so the mountain stands in
its land, not on a cut-out slab.

    B=~/opt/blender-4.5.17-linux-x64/blender
    $B -b --python src/zagrosice_blender.py -- --shot sabalan --still 3.0      # one frame at film time 3.0 s (stills/)
    $B -b --python src/zagrosice_blender.py -- --shot sabalan                  # every frame of the shot's scenes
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
BUILD = ROOT / "outputs" / "onebit" / "zagrosice"
DATA = ROOT / "data" / "alborzice"
F = json.loads((BUILD / "film.json").read_text(encoding="utf-8"))
FPS = F["fps"]
VE = 1.5                                   # vertical exaggeration (first comment)
SKY_TOP, SKY_HOR = "#7fa6cf", "#e9dcc4"
HAZE = "#dcd6cb"
SUN = (140.0, 45.0)                        # azimuth from north (towards the sun), elevation: the passes' own morning sun

# camera keys per shot: [seconds into the shot, focus dx km, dy km (from the summit), distance km, azimuth deg from north
# towards the camera, elevation deg]; the shot spans its scenes (hook + count) and moves slowly all through
# Sabalan's white of the early example lies south-west of the summit (centroid 1.9 km west, 1.5 km south; to 5.7 km south),
# so its camera stands to the south-south-west; Zard-Kuh's white runs along the 27 km ridge (north-west to south-east), so
# its camera looks along the ridge from the south-east (the portrait frame holds the ridge's length)
SHOTS = {
    # steep enough that the far frame stops short of the cumulus 10-14 km east and north-east in the 2018 picture
    "sabalan": dict(site="sabalan", scenes=["hook", "sabalan_count"], fov=36.0, step=1,
                    # 30 Nov (the owner: the topography looked soft): twice as far, so a 30 m cell is ~5 px, not ~10;
                    # steeper, so the far frame still stops short of the 2018 cumulus
                    keys=[[0.0, -1.6, -1.4, 20.0, 205.0, 63.0], [19.0, -1.6, -1.2, 16.8, 222.0, 61.0]]),   # hook 9 + count 10 s
    # the densest white of the 1996 example: the cirques by the main summit (4.1 km east, 4.3 km south of the square's
    # centre), seen from the north-east
    "zardkuh": dict(site="zardkuh", scenes=["zardkuh", "zardkuh_count"], fov=36.0, step=1,
                    keys=[[0.0, 4.1, -4.3, 24.0, 35.0, 52.0], [17.5, 4.1, -4.1, 20.0, 55.0, 50.0]]),   # twice as far (30 Nov)
}


def lin(h: str):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (1.0,)


def scene_times(shot: dict) -> list:
    """(scene, start in the film, length) of the shot's scenes, in order."""
    by = {s["key"]: s for s in F["scenes"]}
    return [(k, by[k]["start"], by[k]["length"]) for k in shot["scenes"]]


def setup(samples: int):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE_NEXT"
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, 100
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 94
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.eevee.taa_render_samples = samples
    sc.eevee.use_shadows = True
    return sc


def world(sc):
    w = bpy.data.worlds.new("sky")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.0, 0.55
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = lin(SKY_HOR)
    mix.inputs["B"].default_value = lin(SKY_TOP)
    nt.links.new(mr.outputs["Result"], mix.inputs["Factor"])
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.0
    nt.links.new(mix.outputs["Result"], bg.inputs["Color"])
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sc.collection.objects.link(sun)
    sun.data.energy = 3.0
    sun.data.angle = math.radians(0.6)
    sun.data.color = (1.0, 0.96, 0.9)
    az, el = map(math.radians, SUN)
    d = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
    sun.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()


def terrain(site: str, before: str, after: str, step: int):
    """The mesh (km, x east, y north, z up, the summit at the origin) with both pictures and the wipe in its material."""
    d = DATA / site
    dem = np.load(d / "dem_ctx.npy").astype(np.float64)
    g = json.loads((d / "grid_ctx.json").read_text())
    n = dem.shape[0]
    res_km = g["res"] / 1000.0
    half = n * res_km / 2.0
    z0 = float(np.nanmax(dem))
    dem = dem[::step, ::step]
    m = dem.shape[0]
    xs = (np.arange(m) * step + 0.5 * step) * res_km - half
    ys = half - (np.arange(m) * step + 0.5 * step) * res_km
    X, Y = np.meshgrid(xs, ys)
    Z = (dem - z0) / 1000.0 * VE                          # the summit at z = 0
    verts = np.stack([X.ravel(), Y.ravel(), Z.ravel()], axis=1).astype(np.float32)
    idx = np.arange(m * m).reshape(m, m)
    a, b, c, e = idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel(), idx[1:, 1:].ravel(), idx[1:, :-1].ravel()
    quads = np.stack([a, e, c, b], axis=1)              # counter-clockwise seen from above
    me = bpy.data.meshes.new(site)
    me.vertices.add(len(verts))
    me.vertices.foreach_set("co", verts.ravel())
    nq = len(quads)
    me.loops.add(nq * 4)
    me.loops.foreach_set("vertex_index", quads.ravel().astype(np.int32))
    me.polygons.add(nq)
    me.polygons.foreach_set("loop_start", (np.arange(nq) * 4).astype(np.int32))
    me.polygons.foreach_set("loop_total", np.full(nq, 4, np.int32))
    uvl = me.uv_layers.new(name="uv")
    u = (X.ravel() + half) / (2 * half)
    v = (Y.ravel() + half) / (2 * half)
    uv = np.stack([u, v], axis=1)[quads.ravel()].astype(np.float32)
    uvl.data.foreach_set("uv", uv.ravel())
    me.update()
    me.polygons.foreach_set("use_smooth", np.ones(nq, bool))
    ob = bpy.data.objects.new(site, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(material(site, before, after))
    return ob, half, z0


def material(site: str, before: str, after: str):
    mat = bpy.data.materials.new(site)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord")
    uvn = N.new("ShaderNodeUVMap")
    uvn.uv_map = "uv"
    imgs = []
    for date in (before, after):
        im = N.new("ShaderNodeTexImage")
        im.image = bpy.data.images.load(str(DATA / site / f"tcs_{date}.jpg"))     # the mildly sharpened copy
        im.interpolation = "Cubic"
        im.extension = "EXTEND"
        L.new(uvn.outputs["UV"], im.inputs["Vector"])
        imgs.append(im)
    # the wipe: screen x against the value 'wipe' (1.02 .. -0.02 during the wipe); right of the line shows the newer picture
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Window"], sep.inputs[0])
    wipe = N.new("ShaderNodeValue")
    wipe.name = wipe.label = "wipe"
    wipe.outputs[0].default_value = 1.05
    sub = N.new("ShaderNodeMath")
    sub.operation = "SUBTRACT"
    L.new(sep.outputs["X"], sub.inputs[0])
    L.new(wipe.outputs[0], sub.inputs[1])
    fac = N.new("ShaderNodeMapRange")
    fac.inputs["From Min"].default_value, fac.inputs["From Max"].default_value = -0.0015, 0.0015
    L.new(sub.outputs[0], fac.inputs["Value"])
    pic = N.new("ShaderNodeMix")
    pic.data_type = "RGBA"
    L.new(fac.outputs["Result"], pic.inputs["Factor"])
    L.new(imgs[0].outputs["Color"], pic.inputs["A"])
    L.new(imgs[1].outputs["Color"], pic.inputs["B"])
    # the measured white of each pass (tcmask_<date>.png, the measure's own rule) painted clean white over its picture,
    # with soft 30 m edges (linear sampling); the same wipe chooses which pass's white is shown
    masks = []
    for date in (before, after):
        mk = N.new("ShaderNodeTexImage")
        mk.image = bpy.data.images.load(str(DATA / site / f"tcmask_{date}.png"))
        mk.image.colorspace_settings.name = "Non-Color"
        mk.interpolation = "Linear"
        mk.extension = "EXTEND"
        L.new(uvn.outputs["UV"], mk.inputs["Vector"])
        masks.append(mk)
    mm = N.new("ShaderNodeMix")
    mm.data_type = "FLOAT"
    L.new(fac.outputs["Result"], mm.inputs["Factor"])
    L.new(masks[0].outputs["Color"], mm.inputs["A"])
    L.new(masks[1].outputs["Color"], mm.inputs["B"])
    snow = N.new("ShaderNodeMath")
    snow.operation = "MULTIPLY"
    snow.inputs[1].default_value = 0.92
    L.new(mm.outputs["Result"], snow.inputs[0])
    mixc = N.new("ShaderNodeMix")
    mixc.data_type = "RGBA"
    L.new(snow.outputs[0], mixc.inputs["Factor"])
    L.new(pic.outputs["Result"], mixc.inputs["A"])
    mixc.inputs["B"].default_value = lin("#f7fbff")
    # lit relief plus a share of the picture unlit (the satellite's own shading lifts the shadows Blender adds)
    bsdf = N.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.95
    bsdf.inputs["Specular IOR Level"].default_value = 0.15
    L.new(mixc.outputs["Result"], bsdf.inputs["Base Color"])
    emi = N.new("ShaderNodeEmission")
    emi.inputs["Strength"].default_value = 0.32
    L.new(mixc.outputs["Result"], emi.inputs["Color"])
    add = N.new("ShaderNodeAddShader")
    L.new(bsdf.outputs[0], add.inputs[0])
    L.new(emi.outputs[0], add.inputs[1])
    # haze with distance, and the square's edges dissolved into haze (UV distance to the border)
    cam = N.new("ShaderNodeCameraData")
    one = N.new("ShaderNodeMapRange")                       # no haze nearer than 15 km, 45 % at 80 km and beyond
    one.inputs["From Min"].default_value, one.inputs["From Max"].default_value = 15.0, 80.0
    one.inputs["To Min"].default_value, one.inputs["To Max"].default_value = 0.0, 0.45
    L.new(cam.outputs["View Distance"], one.inputs["Value"])
    sep2 = N.new("ShaderNodeSeparateXYZ")
    L.new(uvn.outputs["UV"], sep2.inputs[0])
    edge = None
    for comp in ("X", "Y"):
        for flip in (False, True):
            node = N.new("ShaderNodeMath")
            if flip:
                node.operation = "SUBTRACT"
                node.inputs[0].default_value = 1.0
                L.new(sep2.outputs[comp], node.inputs[1])
            else:
                node.operation = "ADD"
                node.inputs[1].default_value = 0.0
                L.new(sep2.outputs[comp], node.inputs[0])
            if edge is None:
                edge = node
            else:
                mn = N.new("ShaderNodeMath")
                mn.operation = "MINIMUM"
                L.new(edge.outputs[0], mn.inputs[0])
                L.new(node.outputs[0], mn.inputs[1])
                edge = mn
    em = N.new("ShaderNodeMapRange")
    em.inputs["From Min"].default_value, em.inputs["From Max"].default_value = 0.07, 0.0     # 1 at the border, 0 inside 7 %
    L.new(edge.outputs[0], em.inputs["Value"])
    mx = N.new("ShaderNodeMath")
    mx.operation = "MAXIMUM"
    L.new(one.outputs["Result"], mx.inputs[0])
    L.new(em.outputs["Result"], mx.inputs[1])
    hzc = N.new("ShaderNodeEmission")
    hzc.inputs["Color"].default_value = lin(HAZE)
    hzc.inputs["Strength"].default_value = 1.0
    ms = N.new("ShaderNodeMixShader")
    L.new(mx.outputs[0], ms.inputs["Fac"])
    L.new(add.outputs[0], ms.inputs[1])
    L.new(hzc.outputs[0], ms.inputs[2])
    out = N.new("ShaderNodeOutputMaterial")
    L.new(ms.outputs[0], out.inputs["Surface"])
    return mat


def set_wipe(v: float):
    for m in bpy.data.materials:
        if m.node_tree:
            for nd in m.node_tree.nodes:
                if nd.name == "wipe":
                    nd.outputs[0].default_value = v


def ease(p: float) -> float:
    p = min(1.0, max(0.0, p))
    return 1 - (1 - p) ** 3


def keyed(keys: list, t: float) -> list:
    if t <= keys[0][0]:
        return keys[0][1:]
    for a, b in zip(keys, keys[1:]):
        if a[0] <= t <= b[0]:
            p = (t - a[0]) / (b[0] - a[0])
            p = p * p * (3 - 2 * p)                       # smoothstep: no jerk at the keys
            return [x + (y - x) * p for x, y in zip(a[1:], b[1:])]
    return keys[-1][1:]


def place_camera(cam, k: list, zfocus: float):
    dx, dy, dist, az, el = k
    az, el = math.radians(az), math.radians(el)
    tgt = Vector((dx, dy, zfocus))
    cam.location = tgt + dist * Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--shot", required=True, choices=sorted(SHOTS))
    ap.add_argument("--still", type=float, default=None, help="one frame at this FILM time")
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--step", type=int, default=None, help="mesh step on the 30 m grid (default: the shot's)")
    ap.add_argument("--dist", type=float, default=1.0, help="test: the camera's distances times this (30 Nov: sharper terrain)")
    a = ap.parse_args(argv)
    shot = SHOTS[a.shot]
    shot["keys"] = [k[:3] + [k[3] * a.dist] + k[4:] for k in shot["keys"]]
    ex = F["examples"][shot["site"]]
    sc = setup(a.samples)
    world(sc)
    ob, half, z0 = terrain(shot["site"], ex["before"], ex["after"], a.step or shot["step"])
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.sensor_fit = "VERTICAL"
    cam.data.angle = math.radians(shot["fov"])
    cam.data.clip_start, cam.data.clip_end = 0.05, 400.0
    # the focus height: the terrain under the first key's focus (the camera looks at the ground there, not at air)
    dem = np.load(DATA / shot["site"] / "dem_ctx.npy")
    n = dem.shape[0]
    fx, fy = shot["keys"][0][1], shot["keys"][0][2]
    r, c = int(n / 2 - fy / 0.03), int(n / 2 + fx / 0.03)
    zfocus = (float(dem[r, c]) - z0) / 1000.0 * VE
    times = scene_times(shot)
    t0 = times[0][1]
    by = {s["key"]: s for s in F["scenes"]}
    summit = Vector((0.0, 0.0, 0.0))

    def frame(t_film: float, out: Path, pins_out: Path | None):
        ts = t_film - t0                                     # seconds into the shot
        S = [s for s in times if s[1] <= t_film + 1e-9][-1]
        w = by[S[0]].get("wipe")
        if w is not None:
            p = ease((t_film - S[1] - w[0]) / (w[1] - w[0]))
            set_wipe(1.02 - 1.04 * p)
        else:
            set_wipe(-0.05)                                  # the count scene: the newer picture
        place_camera(cam, keyed(shot["keys"], ts), zfocus)
        sc.render.filepath = str(out)
        bpy.ops.render.render(write_still=True)
        if pins_out is not None:
            p = world_to_camera_view(sc, cam, summit)
            pins_out.write_text(json.dumps(dict(summit=[round(p.x * 1080, 1), round((1 - p.y) * 1920, 1)])))

    if a.still is not None:
        d = BUILD / "stills3d"
        d.mkdir(parents=True, exist_ok=True)
        t1 = time.time()
        frame(a.still, d / f"{a.shot}_{a.still:05.2f}.jpg", None)
        print(f"still {a.shot} at {a.still} s: {time.time() - t1:.1f} s", flush=True)
        return
    for key, start, length in times:
        d = BUILD / "frames_day" / key
        d.mkdir(parents=True, exist_ok=True)
        n = round(length * FPS)
        t1 = time.time()
        for k in range(n):
            f = d / f"{k:05d}.jpg"
            if f.exists():
                continue
            frame(start + k / FPS, f, d / f"{k:05d}.json")
            if k % 25 == 0:
                print(f"{key} {k}/{n} ({(time.time() - t1) / max(1, k + 1):.1f} s a frame)", flush=True)


if __name__ == "__main__":
    main()
