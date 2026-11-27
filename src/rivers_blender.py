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


TINT = dict(day=dict(k=0.55, glaze=1.15, line="#5F7383", line_a=0.70, line_dark=0.62, border="#3A2E25", border_a=0.45),
            dark=dict(k=0.58, glaze=None, line="#9AA3AD", line_a=0.55, line_dark=None, border="#E9E2D6", border_a=0.45))


def film_ground_material(look: str):
    """The film's ground: the untinted picture (base_<look>), and from the data picture (R destination x 40, G the
    distance to the sink as a share, B the river lines, A Iran's border) each destination's tint behind a front that
    runs up the rivers from where the water ends: Value 'front_<k>' (0 nothing, 1.12 all of it). The lines are
    neutral until the front passes, then their destination's colour, darker. Value 'tint' scales every tint (0..1)."""
    T = TINT[look]
    mat = bpy.data.materials.new("film_ground")
    mat.use_nodes = True
    N = Nodes(mat.node_tree)
    out = N.n["Material Output"]
    N.n.remove(N.n["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord")
    pic = N.new("ShaderNodeTexImage", interpolation="Cubic", extension="EXTEND")
    pic.image = bpy.data.images.load(str(BUILD / P["ground"]["base_" + look]["file"]))
    dat = N.new("ShaderNodeTexImage", interpolation="Closest", extension="EXTEND")
    dat.image = bpy.data.images.load(str(BUILD / P["ground"]["data"]["file"]))
    dat.image.colorspace_settings.name = "Non-Color"
    dat.image.alpha_mode = "CHANNEL_PACKED"
    lin_t = N.new("ShaderNodeTexImage", interpolation="Linear", extension="EXTEND")     # the lines and border, smooth
    lin_t.image = dat.image
    for t in (pic, dat, lin_t):
        N.link(tc.outputs["UV"], t.inputs["Vector"])
    sep = N.new("ShaderNodeSeparateColor"); N.link(dat.outputs["Color"], sep.inputs["Color"])
    sepl = N.new("ShaderNodeSeparateColor"); N.link(lin_t.outputs["Color"], sepl.inputs["Color"])
    code = N.math("ROUND", N.math("DIVIDE", N.math("MULTIPLY", sep.outputs["Red"], 255.0), 40.0))
    share = sep.outputs["Green"]
    # tint colour and reveal, summed over the destinations (only one is 1 at a pixel)
    tint_rgb, reveal = None, None
    for i, k in enumerate(P["dest"]):
        is_k = N.math("COMPARE", code, float(i + 1))
        is_k.node.inputs[2].default_value = 0.25                 # the comparison's tolerance
        front = N.n.new("ShaderNodeValue"); front.name = front.label = f"front_{k}"; front.outputs[0].default_value = 0.0
        gk = N.n.new("ShaderNodeValue"); gk.name = gk.label = f"gain_{k}"; gk.outputs[0].default_value = 1.0   # dim a basin
        r = N.math("MULTIPLY", N.math("MULTIPLY", is_k, N.math("DIVIDE", N.math("SUBTRACT", front.outputs[0], share), 0.10, clamp=True)),
                   gk.outputs[0])
        reveal = r if reveal is None else N.math("ADD", reveal, r)
        c = lin(P["colours"][k][0 if look == "day" else 1])
        rgbn = N.new("ShaderNodeRGB"); rgbn.outputs[0].default_value = c
        sc = N.new("ShaderNodeMixRGB", blend_type="MULTIPLY", in_Fac=1.0)
        N.link(rgbn.outputs[0], sc.inputs["Color1"])
        cv = N.new("ShaderNodeCombineColor"); N.link(is_k, cv.inputs["Red"]); N.link(is_k, cv.inputs["Green"]); N.link(is_k, cv.inputs["Blue"])
        N.link(cv.outputs["Color"], sc.inputs["Color2"])
        if tint_rgb is None:
            tint_rgb = sc.outputs["Color"]
        else:
            add = N.new("ShaderNodeMixRGB", blend_type="ADD", in_Fac=1.0)
            N.link(tint_rgb, add.inputs["Color1"]); N.link(sc.outputs["Color"], add.inputs["Color2"])
            tint_rgb = add.outputs["Color"]
    gain = N.n.new("ShaderNodeValue"); gain.name = gain.label = "tint"; gain.outputs[0].default_value = 1.0
    k = N.math("MULTIPLY", N.math("MULTIPLY", reveal, gain.outputs[0]), T["k"])
    # the tinting is done in display values (as src/rivers3d.py does for the still the owner saw), then back to light
    def disp(sock, g):
        n = N.new("ShaderNodeGamma", in_Gamma=g); N.link(sock, n.inputs["Color"]); return n.outputs["Color"]
    base = disp(pic.outputs["Color"], 1 / 2.2)
    tint_rgb = disp(tint_rgb, 1 / 2.2)
    if look == "day":                                   # a glaze: base x (1 - k) + base x tint x k x 1.15
        g = N.new("ShaderNodeMixRGB", blend_type="MULTIPLY", in_Fac=1.0)
        N.link(base, g.inputs["Color1"]); N.link(tint_rgb, g.inputs["Color2"])
        g2 = N.new("ShaderNodeMixRGB", blend_type="MULTIPLY", in_Fac=1.0); g2.inputs["Color2"].default_value = (T["glaze"],) * 3 + (1,)
        N.link(g.outputs["Color"], g2.inputs["Color1"])
        tinted = g2.outputs["Color"]
    else:                                               # base x (1 - k) + tint x k x (0.35 + 0.65 base)
        lum = N.new("ShaderNodeRGBToBW"); N.link(base, lum.inputs["Color"])
        f = N.math("ADD", 0.35, N.math("MULTIPLY", lum.outputs[0], 0.65))
        g = N.new("ShaderNodeMixRGB", blend_type="MULTIPLY", in_Fac=1.0)
        N.link(tint_rgb, g.inputs["Color1"])
        fc = N.new("ShaderNodeCombineColor"); N.link(f, fc.inputs["Red"]); N.link(f, fc.inputs["Green"]); N.link(f, fc.inputs["Blue"])
        N.link(fc.outputs["Color"], g.inputs["Color2"])
        tinted = g.outputs["Color"]
    mix = N.new("ShaderNodeMixRGB", blend_type="MIX")
    N.link(k, mix.inputs["Fac"]); N.link(base, mix.inputs["Color1"]); N.link(tinted, mix.inputs["Color2"])
    colour = mix.outputs["Color"]
    # the river lines: neutral, then the destination's colour (darker) where revealed
    lc = N.new("ShaderNodeMixRGB", blend_type="MIX")
    lc.inputs["Color1"].default_value = tuple(int(T["line"][i:i + 2], 16) / 255 for i in (1, 3, 5)) + (1.0,)   # display values
    if look == "day":
        dk = N.new("ShaderNodeMixRGB", blend_type="MULTIPLY", in_Fac=1.0); dk.inputs["Color2"].default_value = (T["line_dark"],) * 3 + (1,)
        N.link(tint_rgb, dk.inputs["Color1"]); line_tint = dk.outputs["Color"]
    else:
        lt = N.new("ShaderNodeMixRGB", blend_type="MIX", in_Fac=0.45); lt.inputs["Color2"].default_value = (1, 1, 1, 1)
        N.link(tint_rgb, lt.inputs["Color1"]); line_tint = lt.outputs["Color"]
    N.link(N.math("MULTIPLY", reveal, gain.outputs[0]), lc.inputs["Fac"]); N.link(line_tint, lc.inputs["Color2"])
    la = N.n.new("ShaderNodeValue"); la.name = la.label = "lines"; la.outputs[0].default_value = 1.0
    lm = N.new("ShaderNodeMixRGB", blend_type="MIX")
    N.link(N.math("MULTIPLY", N.math("MULTIPLY", sepl.outputs["Blue"], T["line_a"]), la.outputs[0]), lm.inputs["Fac"])
    N.link(colour, lm.inputs["Color1"]); N.link(lc.outputs["Color"], lm.inputs["Color2"])
    bm = N.new("ShaderNodeMixRGB", blend_type="MIX")
    bm.inputs["Color2"].default_value = tuple(int(T["border"][i:i + 2], 16) / 255 for i in (1, 3, 5)) + (1.0,)
    N.link(N.math("MULTIPLY", lin_t.outputs["Alpha"], T["border_a"]), bm.inputs["Fac"])
    N.link(lm.outputs["Color"], bm.inputs["Color1"])
    land = N.new("ShaderNodeBsdfPrincipled", in_Roughness=0.9)
    land.inputs["Specular IOR Level"].default_value = 0.2
    N.link(disp(bm.outputs["Color"], 2.2), land.inputs["Base Color"])
    sepu = N.new("ShaderNodeSeparateXYZ"); N.link(tc.outputs["UV"], sepu.inputs["Vector"])
    def edge(v):
        return N.math("MINIMUM", N.math("DIVIDE", v, 0.10, clamp=True), N.math("DIVIDE", N.math("SUBTRACT", 1.0, v), 0.10, clamp=True))
    keep = N.math("POWER", N.math("MINIMUM", edge(sepu.outputs["X"]), edge(sepu.outputs["Y"])), 1.6)
    paper = N.new("ShaderNodeEmission", in_Strength=1.0)
    paper.inputs["Color"].default_value = lin(LOOKS[look]["paper"])
    fade = N.new("ShaderNodeMixShader")
    N.link(keep, fade.inputs["Fac"]); N.link(paper.outputs[0], fade.inputs[1]); N.link(land.outputs[0], fade.inputs[2])
    N.link(fade.outputs[0], out.inputs["Surface"])
    return mat


def set_value(name: str, v: float):
    for m in bpy.data.materials:
        if m.node_tree and name in m.node_tree.nodes:
            m.node_tree.nodes[name].outputs[0].default_value = v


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


# ── the film ─────────────────────────────────────────────────────────────────────────────────────────────────────────
MAP = [53.7, 31.9, 6050.0, 180.0, 52.0, 33.0]                 # Iran whole, from the south
# the camera through the film, tied to the scenes: [scene, seconds into it (None: its end), lon, lat (looked at),
# distance km, azimuth (towards the camera), elevation, vertical fov]
CAM = [["hook", 0.0, 52.2, 31.2, 3900.0, 200.0, 34.0, 33.0], ["hook", 7.0, 53.6, 31.8, 5900.0, 182.0, 50.0, 33.0],
       ["caspian", 0.0, 53.3, 31.5, 5650.0, 185.0, 51.0, 33.0], ["closed", 0.0, 53.5, 32.4, 5650.0, 178.0, 53.0, 33.0],
       ["tally", 0.0, 54.6, 31.8, 5500.0, 176.0, 55.0, 33.0], ["tally", None, *MAP],
       ["water", 3.5, 50.6, 31.0, 4700.0, 196.0, 44.0, 33.0], ["water", None, 50.4, 30.8, 4500.0, 200.0, 42.0, 33.0],
       ["end", 4.5, *MAP], ["end", None, 53.7, 31.9, 6150.0, 178.0, 53.0, 33.0]]
# (the water scene once dimmed the other basins and sank their walls; the audit of 26 Nov 2026 found that misleading,
# the Caspian's basin being wetter than the average, and the walls' height a stated measure of land: nothing changes now)
# the walls: neutral until their basin's colour front passes them, then that basin's colour (walls are land, not water)
WALL_NEUTRAL = dict(day="#66737E", dark="#AEB4BC")         # day: slate (cream on the pale ground was washed out)
WALL_SHADE = dict(day=0.78, dark=1.0)                           # day: the basin's colour a little darker than the ground's
# the owner, 27 Nov 2026: "shall the river column ... not always be in dark blue color?" — yes: dark blue throughout (the
# blue of look still A); the hook's chip says «نه مقدارِ آب», which the audit accepted on its own for the walls' meaning
WALL_BLUE = "#1F5A8C"
# when each destination's colour runs up its rivers: (scene, start, end) in seconds into the scene
FRONTS = dict(gulf=("gulf", 0.4, 3.8), caspian=("caspian", 0.3, 3.3), urmia=("closed", 0.6, 2.6), central=("closed", 2.0, 6.0),
              east=("closed", 5.6, 7.6), karakum=("closed", 6.4, 8.4))
GROW = ("hook", 0.3, 3.2)                                      # the walls rise in the hook
WALL_K, WALL_P = 0.14, 0.6                                     # wall height km = WALL_K x (Iran's land upstream, km2) ^ WALL_P


def wall_height(walls) -> np.ndarray:
    """No modelled flow (GloFAS v4 failed the dry-reach test): the height grows with the area of Iran's land whose water
    passes through the reach (500 km2 -> about 6 km, 66,000 km2 -> about 110 km; the map is about 1,900 km wide)."""
    return WALL_K * np.power(walls.W["iran_up"].astype(np.float64), WALL_P)


def clock(F):
    """CAM, FRONTS and GROW in film seconds, from the scenes' starts in film.json; a film may bring its own (its
    "blender" section: cam, fronts, grow), as the drying-lakes version (src/lakes_film.py) does."""
    st = {s["key"]: s for s in F["scenes"]}
    at = lambda k, dt: st[k]["start"] + (st[k]["length"] if dt is None else dt)
    own = F.get("blender", {})
    cam = [[at(k, dt), *v] for k, dt, *v in own.get("cam", CAM)]
    fronts = {d: (at(k, a), at(k, b)) for d, (k, a, b) in own.get("fronts", FRONTS).items()}
    g = own.get("grow", GROW)
    return cam, fronts, (at(g[0], g[1]), at(g[0], g[2]))


def keyed(keys, t: float):
    K = np.array(keys, float)
    ts, V = K[:, 0], K[:, 1:]
    if t <= ts[0]:
        return V[0]
    if t >= ts[-1]:
        return V[-1]
    i = int(np.searchsorted(ts, t) - 1)
    def tan(k):
        if k == 0 or k == len(ts) - 1:
            return np.zeros(V.shape[1])
        return (V[k + 1] - V[k - 1]) / (ts[k + 1] - ts[k - 1])
    h = ts[i + 1] - ts[i]
    s = (t - ts[i]) / h
    h00, h10, h01, h11 = 2 * s ** 3 - 3 * s ** 2 + 1, s ** 3 - 2 * s ** 2 + s, -2 * s ** 3 + 3 * s ** 2, s ** 3 - s ** 2
    return h00 * V[i] + h10 * h * tan(i) + h01 * V[i + 1] + h11 * h * tan(i + 1)


def seg(t, a, b):
    return min(1.0, max(0.0, (t - a) / (b - a)))


def ease(p):
    return p * p * (3 - 2 * p)


def project(sc, cam, ter: Terrain, lon: float, lat: float, above_km: float = 0.0):
    from bpy_extras.object_utils import world_to_camera_view
    x, y = xy(lon, lat)
    p = Vector((float(x), float(y), float(ter.zkm(lon, lat)) + above_km))
    c = world_to_camera_view(sc, cam, p)
    return [round(c.x * 1080, 1), round((1 - c.y) * 1920, 1), bool(c.z > 0)]


def film_main(a):
    FD = Path(a.film_dir) if a.film_dir else BUILD                 # the film: its clock, and where its frames go
    F = json.loads((FD / "film.json").read_text(encoding="utf-8"))
    sc = setup_scene(a.samples)
    sc.render.resolution_percentage = a.pct
    sun = world(sc, a.look)
    aim_sun(sun, 30.0, 250.0)
    ter = Terrain(a.ve)
    ter.mesh(film_ground_material(a.look))
    walls = Walls(ter, wall_material(a.look))
    h_full = wall_height(walls)
    li = 0 if a.look == "day" else 1
    shade = WALL_SHADE[a.look]
    dcol = np.array([lin(P["colours"][P["dest"][k]][li]) for k in walls.W["dest"]], np.float32)
    dcol[:, :3] *= shade ** 2.2
    neutral = np.array(lin(a.neutral or WALL_NEUTRAL[a.look]), np.float32)
    wshare = walls.W["share"].astype(np.float64)
    wdest = walls.W["dest"]
    cam = camera(sc)
    cam_keys, fronts, grow = clock(F)
    scenes = {s["key"]: s for s in F["scenes"]}
    # the scenes Blender draws: all of them, or those a film names (the drying-lakes film's satellite scenes are pages)
    keys = a.scene or F.get("blender", {}).get("blender_scenes") or [s["key"] for s in F["scenes"]]
    for key in keys:
        S = scenes[key]
        n = round(S["length"] * F["fps"])
        out = FD / ("preview" if a.preview else f"frames_{a.look}") / key
        out.mkdir(parents=True, exist_ok=True)
        step = a.every
        for k in range(0, n, step):
            f = out / f"{k:05d}.jpg"
            if f.exists() and not a.force:
                continue
            t = S["start"] + k / F["fps"]
            v = keyed(cam_keys, t)
            look_at(cam, ter, v)
            bpy.context.view_layer.update()          # the camera's matrix now, so the pins project with THIS frame's camera
            fr = np.zeros(len(P["dest"]))
            for d, (t0, t1) in fronts.items():
                fr[P["dest"].index(d)] = 1.12 * ease(seg(t, t0, t1))
                set_value(f"front_{d}", fr[P["dest"].index(d)])
            if a.wall_colour == "blue":                 # the owner's choice: dark blue throughout
                if k == 0 or not getattr(walls, "_blue", False):
                    walls.set_colours(np.tile(np.array(lin(WALL_BLUE), np.float32), (len(h_full), 1)))
                    walls._blue = True
            else:
                # each wall takes its basin's colour as the ground's front passes it (same share and softness as the shader)
                rev = np.clip((fr[wdest] - wshare) / 0.10, 0.0, 1.0)[:, None].astype(np.float32)
                walls.set_colours(neutral[None, :] * (1 - rev) + dcol * rev)
            walls.set_heights(h_full * ease(seg(t, *grow)))
            pins = {p: project(sc, cam, ter, F["places"][p]["lon"], F["places"][p]["lat"], 2.0) for p, _ in S.get("pins", [])}
            (out / f"{k:05d}.json").write_text(json.dumps(pins))
            sc.render.filepath = str(f)
            bpy.ops.render.render(write_still=True)
        print(f"scene {key}: {n} frames", flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--film" in argv:
        ap = argparse.ArgumentParser()
        ap.add_argument("--film", action="store_true")
        ap.add_argument("--look", default="day", choices=list(LOOKS))
        ap.add_argument("--scene", nargs="*")
        ap.add_argument("--ve", type=float, default=20.0)
        ap.add_argument("--samples", type=int, default=32)
        ap.add_argument("--pct", type=int, default=100)
        ap.add_argument("--every", type=int, default=1)
        ap.add_argument("--preview", action="store_true")
        ap.add_argument("--force", action="store_true")
        ap.add_argument("--neutral", default=None, help="test: the walls' neutral colour, e.g. #66737E")
        ap.add_argument("--film-dir", dest="film_dir", default=None, help="another film's folder (its film.json, frames)")
        ap.add_argument("--wall-colour", dest="wall_colour", default="blue", choices=["blue", "basin"],
                        help="blue: dark blue throughout (the owner, 27 Nov 2026); basin: neutral, then the basin's colour")
        film_main(ap.parse_args(argv))
        return
    ap = argparse.ArgumentParser()
    ap.add_argument("--look", default="day", choices=list(LOOKS))
    ap.add_argument("--still", required=True)
    ap.add_argument("--ve", type=float, default=18.0)
    ap.add_argument("--view", type=float, nargs=6, default=[53.7, 32.1, 6300.0, 180.0, 56.0, 33.0])
    ap.add_argument("--sun", type=float, nargs=2, default=[32.0, 215.0])
    ap.add_argument("--scale", type=float, default=3.5, help="wall km per sqrt(m3/s)")
    ap.add_argument("--qmin", type=float, default=3.0, help="walls only for reaches with at least this flow")
    ap.add_argument("--walls", default="dest", choices=["dest", "cream", "water", "none"])
    ap.add_argument("--fronts", default=None, help="film ground: front per destination, e.g. gulf=0.5,caspian=1.1")
    ap.add_argument("--samples", type=int, default=32)
    ap.add_argument("--pct", type=int, default=100)
    a = ap.parse_args(argv)
    sc = setup_scene(a.samples)
    sc.render.resolution_percentage = a.pct
    sun = world(sc, a.look)
    aim_sun(sun, *a.sun)
    ter = Terrain(a.ve)
    if a.fronts is not None:
        ter.mesh(film_ground_material(a.look))
        for kv in filter(None, a.fronts.split(",")):
            k, v = kv.split("=")
            set_value(f"front_{k}", float(v))
    else:
        ter.mesh(ground_material(a.look))
    walls = Walls(ter, wall_material(a.look))
    if a.walls == "none":
        walls.ob.hide_render = True
    walls.set_heights(wall_height(walls))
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
