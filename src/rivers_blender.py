"""The 3D of the rivers reel (rivers_fa), rendered by Blender (4.5 LTS, EEVEE): Iran in relief, the ground coloured by
where its water ends, the rivers as walls whose height is the flow. Everything comes from outputs/onebit/rivers
(src/rivers3d.py). Units are km on a flat map (x east, y north), relief times VE (stated in the first comment).

    B=~/opt/blender-4.5.17-linux-x64/blender
    $B -b --python src/rivers_blender.py -- --look day --still out.jpg       # a look still (heights: HydroRIVERS' mean)
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "outputs" / "onebit" / "rivers"
P = json.loads((BUILD / "packs.json").read_text(encoding="utf-8"))
LON0, LAT0 = P["origin"]
KX, KY = P["km_deg"]
LOOKS = dict(
    day=dict(paper="#EFE7DA", sun=(3.4, (1.0, 0.95, 0.88)), amb=0.85, wall_emit=0.18),
    dark=dict(paper="#14171C", sun=(3.0, (1.0, 0.96, 0.90)), amb=0.30, wall_emit=0.55),
)


def lin(h: str):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (1.0,)


def setup_scene(samples: int = 32):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE_NEXT"
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, 100
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 95
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    e = sc.eevee
    e.taa_render_samples = samples
    e.use_shadows = True
    e.shadow_ray_count = 2
    e.shadow_step_count = 8
    sc.unit_settings.system = "NONE"
    return sc


class Nodes:
    def __init__(self, tree):
        self.t, self.n, self.l = tree, tree.nodes, tree.links

    def new(self, kind, **kw):
        nd = self.n.new(kind)
        for k, v in kw.items():
            if k.startswith("in_"):
                nd.inputs[k[3:].replace("_", " ")].default_value = v
            else:
                setattr(nd, k, v)
        return nd

    def link(self, a, b):
        self.l.new(a, b)

    def math(self, op, a, b=None, clamp=False):
        nd = self.n.new("ShaderNodeMath")
        nd.operation = op
        nd.use_clamp = bool(clamp)
        for k, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                nd.inputs[k].default_value = v
            else:
                self.l.new(v, nd.inputs[k])
        return nd.outputs[0]


def world(sc, look: str):
    L = LOOKS[look]
    w = bpy.data.worlds.new("paper")
    sc.world = w
    w.use_nodes = True
    N = Nodes(w.node_tree)
    bg = N.n["Background"]
    bg.inputs["Color"].default_value = lin(L["paper"])
    bg.inputs["Strength"].default_value = L["amb"]                 # the light the paper gives the scene
    seen = N.new("ShaderNodeBackground", in_Strength=1.0)           # the paper the camera sees, as the ground's fade
    seen.inputs["Color"].default_value = lin(L["paper"])
    lp = N.new("ShaderNodeLightPath")
    mix = N.new("ShaderNodeMixShader")
    N.link(lp.outputs["Is Camera Ray"], mix.inputs["Fac"]); N.link(bg.outputs[0], mix.inputs[1]); N.link(seen.outputs[0], mix.inputs[2])
    N.link(mix.outputs[0], N.n["World Output"].inputs["Surface"])
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sc.collection.objects.link(sun)
    sun.data.energy, sun.data.color = L["sun"][0], L["sun"][1]
    sun.data.angle = math.radians(0.8)
    return sun


def aim_sun(sun, el: float, az: float):
    a, e = math.radians(az), math.radians(el)
    d = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    sun.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()


def xy(lon, lat):
    return (np.asarray(lon) - LON0) * KX, (np.asarray(lat) - LAT0) * KY


class Terrain:
    def __init__(self, ve: float):
        H = P["heights"]
        self.ve = ve
        self.z_m = np.fromfile(BUILD / H["file"], np.float32).reshape(H["ny"], H["nx"])
        self.lon = np.linspace(H["lon0"], H["lon1"], H["nx"])
        self.lat = np.linspace(H["lat0"], H["lat1"], H["ny"])
        self.W0, self.S0, self.E0, self.N0 = P["box"]

    def height_m(self, lon, lat):
        fi = (np.asarray(lon, float) - self.lon[0]) / (self.lon[-1] - self.lon[0]) * (len(self.lon) - 1)
        fj = (np.asarray(lat, float) - self.lat[0]) / (self.lat[-1] - self.lat[0]) * (len(self.lat) - 1)
        i0 = np.clip(np.floor(fi).astype(int), 0, len(self.lon) - 2); j0 = np.clip(np.floor(fj).astype(int), 0, len(self.lat) - 2)
        wi, wj = np.clip(fi - i0, 0, 1), np.clip(fj - j0, 0, 1)
        z = self.z_m
        return ((1 - wj) * ((1 - wi) * z[j0, i0] + wi * z[j0, i0 + 1]) + wj * ((1 - wi) * z[j0 + 1, i0] + wi * z[j0 + 1, i0 + 1]))

    def zkm(self, lon, lat):
        return self.height_m(lon, lat) / 1000.0 * self.ve

    def mesh(self, material):
        ny, nx = self.z_m.shape
        X, Y = np.meshgrid(*xy(self.lon, self.lat))
        Z = self.z_m / 1000.0 * self.ve
        idx = np.arange(X.size).reshape(ny, nx)
        a, b, c, d = idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]
        quads = np.stack([a, d, c, b], -1).reshape(-1, 4)
        co = np.c_[X.ravel(), Y.ravel(), Z.ravel()].astype(np.float32)
        me = bpy.data.meshes.new("iran")
        me.vertices.add(len(co)); me.vertices.foreach_set("co", co.ravel())
        me.loops.add(4 * len(quads)); me.loops.foreach_set("vertex_index", quads.ravel().astype(np.int32))
        me.polygons.add(len(quads)); me.polygons.foreach_set("loop_start", np.arange(0, 4 * len(quads), 4, dtype=np.int32))
        uv = me.uv_layers.new(name="UVMap")
        LON, LAT = np.meshgrid(self.lon, self.lat)
        U = (LON - self.W0) / (self.E0 - self.W0)
        V = (LAT - self.S0) / (self.N0 - self.S0)
        uv.data.foreach_set("uv", np.c_[U.ravel(), V.ravel()][quads.ravel()].astype(np.float32).ravel())
        me.polygons.foreach_set("use_smooth", np.ones(len(quads), bool))
        me.update()
        ob = bpy.data.objects.new("iran", me)
        bpy.context.scene.collection.objects.link(ob)
        ob.data.materials.append(material)
        return ob


def ground_material(look: str):
    """The ground picture, lit; towards the box's edges it fades into the paper (the map floats on the page)."""
    mat = bpy.data.materials.new("ground")
    mat.use_nodes = True
    N = Nodes(mat.node_tree)
    out = N.n["Material Output"]
    N.n.remove(N.n["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord")
    pic = N.new("ShaderNodeTexImage", interpolation="Cubic", extension="EXTEND")
    pic.image = bpy.data.images.load(str(BUILD / P["ground"][look]["file"]))
    N.link(tc.outputs["UV"], pic.inputs["Vector"])
    land = N.new("ShaderNodeBsdfPrincipled", in_Roughness=0.9)
    land.inputs["Specular IOR Level"].default_value = 0.2
    N.link(pic.outputs["Color"], land.inputs["Base Color"])
    # the fade: 1 inside, 0 at the box's edge (over 6 % of the box)
    sep = N.new("ShaderNodeSeparateXYZ")
    N.link(tc.outputs["UV"], sep.inputs["Vector"])
    def edge(v):
        return N.math("MINIMUM", N.math("DIVIDE", v, 0.10, clamp=True), N.math("DIVIDE", N.math("SUBTRACT", 1.0, v), 0.10, clamp=True))
    keep = N.math("POWER", N.math("MINIMUM", edge(sep.outputs["X"]), edge(sep.outputs["Y"])), 1.6)
    paper = N.new("ShaderNodeEmission", in_Strength=1.0)
    paper.inputs["Color"].default_value = lin(LOOKS[look]["paper"])
    mix = N.new("ShaderNodeMixShader")
    N.link(keep, mix.inputs["Fac"]); N.link(paper.outputs[0], mix.inputs[1]); N.link(land.outputs[0], mix.inputs[2])
    N.link(mix.outputs[0], out.inputs["Surface"])
    return mat


def wall_material(look: str):
    """The walls: their colour attribute, lit, with a little of their own light so they read in shadow; lighter at the top."""
    mat = bpy.data.materials.new("walls")
    mat.use_nodes = True
    N = Nodes(mat.node_tree)
    out = N.n["Material Output"]
    N.n.remove(N.n["Principled BSDF"])
    ca = N.new("ShaderNodeVertexColor"); ca.layer_name = "col"
    uv = N.new("ShaderNodeUVMap", uv_map="UVMap")
    sep = N.new("ShaderNodeSeparateXYZ")
    N.link(uv.outputs["UV"], sep.inputs["Vector"])
    top = N.new("ShaderNodeMixRGB", blend_type="MIX")
    top.inputs["Color2"].default_value = (1.0, 1.0, 1.0, 1.0) if look == "day" else (1.0, 0.98, 0.92, 1.0)
    N.link(N.math("MULTIPLY", N.math("POWER", sep.outputs["Y"], 3.0), 0.35), top.inputs["Fac"])
    N.link(ca.outputs["Color"], top.inputs["Color1"])
    b = N.new("ShaderNodeBsdfPrincipled", in_Roughness=0.55)
    N.link(top.outputs["Color"], b.inputs["Base Color"])
    N.link(top.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = LOOKS[look]["wall_emit"]
    N.link(b.outputs[0], out.inputs["Surface"])
    return mat


class Walls:
    """Vertical sheets along the reaches; each reach's height is set per frame (set_heights), its colour per frame
    (set_colours). UVMap.y is 0 at the foot, 1 at the top."""
    def __init__(self, ter: Terrain, mat, foot_km: float = 0.6):
        W = np.load(BUILD / P["walls"]["file"])
        self.W = W
        ll, rid, start = W["lonlat"].astype(np.float64), W["reach"], W["start"]
        x, y = xy(ll[:, 0], ll[:, 1])
        zg = ter.zkm(ll[:, 0], ll[:, 1])
        n = len(ll)
        self.rid = rid
        self.zg = zg
        # two vertices a point: foot (2i) and top (2i+1)
        co = np.zeros((2 * n, 3), np.float32)
        co[0::2, 0] = co[1::2, 0] = x
        co[0::2, 1] = co[1::2, 1] = y
        co[0::2, 2] = zg - foot_km
        co[1::2, 2] = zg
        nxt = np.r_[~start[1:], False]                     # point i joins i + 1 when i + 1 does not start a piece
        i = np.nonzero(nxt)[0]
        quads = np.stack([2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1], -1).astype(np.int32)
        self.qreach = rid[i]
        me = bpy.data.meshes.new("walls")
        me.vertices.add(len(co)); me.vertices.foreach_set("co", co.ravel())
        me.loops.add(4 * len(quads)); me.loops.foreach_set("vertex_index", quads.ravel())
        me.polygons.add(len(quads)); me.polygons.foreach_set("loop_start", np.arange(0, 4 * len(quads), 4, dtype=np.int32))
        uv = me.uv_layers.new(name="UVMap")
        uvq = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], np.float32)
        uv.data.foreach_set("uv", np.tile(uvq, (len(quads), 1)).ravel())
        me.color_attributes.new("col", "FLOAT_COLOR", "POINT")
        me.update()
        self.me = me
        ob = bpy.data.objects.new("walls", me)
        bpy.context.scene.collection.objects.link(ob)
        ob.data.materials.append(mat)
        self.ob = ob
        self.co = co

    def set_heights(self, h_km: np.ndarray):
        """h_km per reach (0 hides it)."""
        self.co[1::2, 2] = self.zg + h_km[self.rid]
        self.me.vertices.foreach_set("co", self.co.ravel())
        self.me.update()

    def set_colours(self, rgba: np.ndarray):
        """rgba (reaches x 4, linear) per reach."""
        c = np.repeat(rgba[self.rid], 2, axis=0).astype(np.float32)
        self.me.color_attributes["col"].data.foreach_set("color", c.ravel())
        self.me.update()


def camera(sc):
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.sensor_fit = "VERTICAL"
    cam.data.clip_start = 1.0
    cam.data.clip_end = 30000.0
    return cam


def look_at(cam, ter: Terrain, view):
    """view: lon, lat looked at, distance km, azimuth (from north, towards the camera), elevation, vertical fov."""
    lon, lat, d, az, el, fov = view
    x, y = xy(lon, lat)
    tgt = Vector((float(x), float(y), 0.0))
    A, E = math.radians(az), math.radians(el)
    cam.location = tgt + Vector((d * math.sin(A) * math.cos(E), d * math.cos(A) * math.cos(E), d * math.sin(E)))
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.angle_y = math.radians(fov)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--look", default="day", choices=list(LOOKS))
    ap.add_argument("--still", required=True)
    ap.add_argument("--ve", type=float, default=18.0)
    ap.add_argument("--view", type=float, nargs=6, default=[53.7, 32.1, 6300.0, 180.0, 56.0, 33.0])
    ap.add_argument("--sun", type=float, nargs=2, default=[32.0, 215.0])
    ap.add_argument("--scale", type=float, default=3.5, help="wall km per sqrt(m3/s)")
    ap.add_argument("--qmin", type=float, default=3.0, help="walls only for reaches with at least this flow")
    ap.add_argument("--walls", default="dest", choices=["dest", "cream", "water"])
    ap.add_argument("--samples", type=int, default=32)
    ap.add_argument("--pct", type=int, default=100)
    a = ap.parse_args(argv)
    sc = setup_scene(a.samples)
    sc.render.resolution_percentage = a.pct
    sun = world(sc, a.look)
    aim_sun(sun, *a.sun)
    ter = Terrain(a.ve)
    ter.mesh(ground_material(a.look))
    walls = Walls(ter, wall_material(a.look))
    q = walls.W["q_nat"].astype(np.float64)
    walls.set_heights(np.where(q >= a.qmin, a.scale * np.sqrt(np.maximum(q, 0.0)), 0.0))
    def bright(h):
        if a.walls == "cream":
            return lin("#FBF6EC")
        if a.walls == "water":
            return lin("#1F5A8C")
        return lin(h)
    cols = np.array([bright(P["colours"][P["dest"][k]][0 if a.look == "day" else 1]) for k in walls.W["dest"]], np.float32)
    walls.set_colours(cols)
    cam = camera(sc)
    look_at(cam, ter, a.view)
    sc.render.filepath = a.still
    bpy.ops.render.render(write_still=True)
    print("saved", a.still)


if __name__ == "__main__":
    main()
