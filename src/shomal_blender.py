"""The 3D of the Caspian rain reel (shomal_fa, «یک کوه، دو دنیا»), rendered by Blender (4.5 LTS, EEVEE on the GPU; open
source, GPL): the owner asked on 26 Nov 2026 for "the best cutting edge movie one could create with open source data and
software". Everything drawn comes from outputs/onebit/shomal/film.json and the packs src/shomal3d.py writes. Units are km;
x east, y north, z up; heights times the shot's VE (stated in the first comment); the Earth's curvature is kept.

What is measured and what is drawn:
    terrain, picture, water, forest edge      measured (SRTM/GMT, EOX Sentinel-2 2016, GSHHG, ESA WorldCover 2021)
    the cloud of 14 Aug 2018                  measured (MODIS Terra true colour, NASA GIBS), lifted to a drawn height
    summer cloud frequency                    measured (246 MODIS Terra mornings, June-September 2017-2022)
    afternoon flow lines                      ERA5 10 m wind, June-August 2001-2020, 14:30 in Iran
    night arrows                              measured (NOAA ISD stations, June-August 2001-2020, 02:30)
    autumn arrows                             the direction of Anzali's wind on its heavy-rain days (ISD, 345 deg)
    sky, haze, sea-of-clouds volume, rain,    ILLUSTRATION (placed where the stations say it rains and clouds form),
    air parcels of the cutaway                declared as such in the first comment

    B=~/opt/blender-4.5.17-linux-x64/blender
    $B -b --python src/shomal_blender.py -- --shot lift --still 6.0       # one frame (outputs/onebit/shomal/stills)
    $B -b --python src/shomal_blender.py -- --shot lift                   # every frame not yet rendered (frames/lift)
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
BUILD = ROOT / "outputs" / "onebit" / "shomal"
F = json.loads((BUILD / "film.json").read_text(encoding="utf-8"))
FPS = F["fps"]
R_EARTH = 6371.0
HAZE = (0.80, 0.80, 0.78)


def lin(h: str):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (1.0,)


# ── the frame ────────────────────────────────────────────────────────────────────────────────────────────────────────
def setup_scene(samples: int = 32, vol_end: float = 250.0):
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
    e.use_volumetric_shadows = False
    e.volumetric_tile_size = "2"
    e.volumetric_samples = 128
    e.volumetric_sample_distribution = 0.85
    e.volumetric_start = 0.5
    e.volumetric_end = vol_end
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

    def math(self, op, a, b=None, c=None, clamp=False):
        nd = self.n.new("ShaderNodeMath")
        nd.operation = op
        nd.use_clamp = bool(clamp)
        for k, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                nd.inputs[k].default_value = v
            else:
                self.l.new(v, nd.inputs[k])
        return nd.outputs[0]

    def value(self, name: str, v: float = 0.0):
        nd = self.n.new("ShaderNodeValue")
        nd.name = nd.label = name
        nd.outputs[0].default_value = v
        return nd.outputs[0]


def set_value(name: str, v: float):
    """Every Value node of that name, in every material and the world, to v (the clock 't', 'night', the alphas)."""
    trees = [m.node_tree for m in bpy.data.materials if m.node_tree]
    if bpy.context.scene.world and bpy.context.scene.world.node_tree:
        trees.append(bpy.context.scene.world.node_tree)
    for t in trees:
        if name in t.nodes:
            t.nodes[name].outputs[0].default_value = v


def world(sc, sun_el: float, sun_az: float):
    """The Alborz reel's daylight (#7FA6CF at the top to cream #E9DCC4 under the horizon) that also lights the scene, a
    sun lamp FROM sun_az at sun_el; 'night' (0..1) turns both towards a soft blue dusk (never black)."""
    w = bpy.data.worlds.new("sky")
    sc.world = w
    w.use_nodes = True
    N = Nodes(w.node_tree)
    bg = N.n["Background"]
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    N.link(tc.outputs["Generated"], sep.inputs["Vector"])
    ramp = N.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    stops = [(0.0, "#E9DCC4"), (0.47, "#E9DCC4"), (0.505, "#DCD6CB"), (0.56, "#BDCCDA"), (0.68, "#A2BCD6"), (1.0, "#6F98C6")]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], lin(stops[0][1])
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], lin(stops[-1][1])
    for pos, h in stops[1:-1]:
        cr.elements.new(pos).color = lin(h)
    N.link(N.math("ADD", N.math("MULTIPLY", sep.outputs["Z"], 0.5), 0.5), ramp.inputs["Fac"])
    night = N.value("night", 0.0)
    dusk = N.new("ShaderNodeMixRGB", blend_type="MIX")
    dusk.inputs["Color2"].default_value = lin("#3E5578")
    N.link(N.math("MULTIPLY", night, 0.75), dusk.inputs["Fac"]); N.link(ramp.outputs["Color"], dusk.inputs["Color1"])
    N.link(dusk.outputs["Color"], bg.inputs["Color"])
    N.link(N.math("SUBTRACT", 1.0, N.math("MULTIPLY", night, 0.45)), bg.inputs["Strength"])
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sc.collection.objects.link(sun)
    sun.data.energy = 3.2
    sun.data.angle = math.radians(0.6)
    sun.data.color = (1.0, 0.95, 0.88)
    sun.data.volume_factor = 1.6
    aim_sun(sun, sun_el, sun_az)
    return sun


def aim_sun(sun, el: float, az: float):
    a, e = math.radians(az), math.radians(el)
    d = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    sun.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()


def night_light(sun, night: float):
    sun.data.energy = 3.2 * (1 - 0.82 * night)
    sun.data.color = tuple((1 - night) * a + night * b for a, b in zip((1.0, 0.95, 0.88), (0.62, 0.72, 1.0)))
    set_value("night", night)


# ── terrains ─────────────────────────────────────────────────────────────────────────────────────────────────────────
class Terrain:
    """A relief pack as a mesh. frame: (lon, lat) of the local origin shared by all terrains of a shot."""
    def __init__(self, name: str, ve: float, frame=None, cut_lon=None, hole=None, base_km: float = 1.2, drop_km: float = 0.0):
        T = F["terrains"][name]
        self.name, self.T, self.ve = name, T, ve
        H = T["heights_full"]
        self.W0, self.S0, self.E0, self.N0 = T["box"]
        self.lonc, self.latc = frame if frame else ((self.W0 + self.E0) / 2, (self.S0 + self.N0) / 2)
        self.kx, self.ky = 111.32 * math.cos(math.radians(self.latc)), 110.574
        self.z_m = np.fromfile(BUILD / H["file"], np.float32).reshape(H["ny"], H["nx"])
        self.lon = np.linspace(H["lon0"], H["lon1"], H["nx"])
        self.lat = np.linspace(H["lat0"], H["lat1"], H["ny"])
        self.cut_lon, self.hole, self.base_km, self.drop_km = cut_lon, hole, base_km, drop_km

    def xy(self, lon, lat):
        return (np.asarray(lon) - self.lonc) * self.kx, (np.asarray(lat) - self.latc) * self.ky

    def height_m(self, lon, lat):
        fi = (np.asarray(lon, float) - self.lon[0]) / (self.lon[-1] - self.lon[0]) * (len(self.lon) - 1)
        fj = (np.asarray(lat, float) - self.lat[0]) / (self.lat[-1] - self.lat[0]) * (len(self.lat) - 1)
        i0 = np.clip(np.floor(fi).astype(int), 0, len(self.lon) - 2); j0 = np.clip(np.floor(fj).astype(int), 0, len(self.lat) - 2)
        wi, wj = np.clip(fi - i0, 0, 1), np.clip(fj - j0, 0, 1)
        z = self.z_m
        return ((1 - wj) * ((1 - wi) * z[j0, i0] + wi * z[j0, i0 + 1]) + wj * ((1 - wi) * z[j0 + 1, i0] + wi * z[j0 + 1, i0 + 1]))

    def zkm(self, lon, lat, above_m=0.0):
        x, y = self.xy(lon, lat)
        return (self.height_m(lon, lat) + above_m) / 1000.0 * self.ve - (x * x + y * y) / (2 * R_EARTH) - self.drop_km

    def point(self, lon, lat, above_m=0.0):
        x, y = self.xy(lon, lat)
        return Vector((float(x), float(y), float(self.zkm(lon, lat, above_m))))

    def mesh(self, material):
        ny, nx = self.z_m.shape
        cols = np.arange(nx)
        if self.cut_lon is not None:
            cols = cols[self.lon <= self.cut_lon]
        lon, lat = self.lon[cols], self.lat
        X, Y = np.meshgrid((lon - self.lonc) * self.kx, (lat - self.latc) * self.ky)
        Z = self.z_m[:, cols] / 1000.0 * self.ve - (X * X + Y * Y) / (2 * R_EARTH) - self.drop_km
        m = len(cols)
        idx = np.arange(X.size).reshape(ny, m)
        a, b, c, d = idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]
        quads = np.stack([a, d, c, b], -1).reshape(-1, 4)
        if self.hole is not None:
            hw, hs, he, hn = self.hole
            LON, LAT = np.meshgrid(lon, lat)
            inside = ((LON > hw + 0.02) & (LON < he - 0.02) & (LAT > hs + 0.02) & (LAT < hn - 0.02)).ravel()
            quads = quads[~inside[quads].all(1)]
        co = np.c_[X.ravel(), Y.ravel(), Z.ravel()].astype(np.float32)
        me = bpy.data.meshes.new(self.name)
        me.vertices.add(len(co))
        me.vertices.foreach_set("co", co.ravel())
        me.loops.add(4 * len(quads))
        me.loops.foreach_set("vertex_index", quads.ravel().astype(np.int32))
        me.polygons.add(len(quads))
        me.polygons.foreach_set("loop_start", np.arange(0, 4 * len(quads), 4, dtype=np.int32))
        uv = me.uv_layers.new(name="UVMap")
        U = (lon[None, :] - self.W0) / (self.E0 - self.W0) + 0 * lat[:, None]
        V = (lat[:, None] - self.S0) / (self.N0 - self.S0) + 0 * lon[None, :]
        uv.data.foreach_set("uv", np.c_[U.ravel(), V.ravel()][quads.ravel()].astype(np.float32).ravel())
        me.polygons.foreach_set("use_smooth", np.ones(len(quads), bool))
        me.update()
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        ob.data.materials.append(material)
        self.obj = ob
        if self.cut_lon is not None:
            self.wall(X[:, -1], Y[:, -1], Z[:, -1], "east")
            self.wall(X[0, :], Y[0, :], Z[0, :], "north")
            self.wall(X[-1, :], Y[-1, :], Z[-1, :], "south")
        return ob

    def wall(self, x, y, ztop, name):
        n = len(y)
        drop = (x * x + y * y) / (2 * R_EARTH)
        base = np.full(n, -self.base_km * self.ve) - drop
        sea = ztop <= (-drop + 1e-4)
        seabed = np.where(sea, -0.22 * self.ve - drop, ztop)
        verts, quads, mi = [], [], []
        def strip(top, bot, mask, mat):
            k0 = len(verts)
            for i in range(n):
                verts.append((x[i], y[i], top[i])); verts.append((x[i], y[i], bot[i]))
            for i in range(n - 1):
                if mask[i] and mask[i + 1]:
                    q = k0 + 2 * i
                    quads.append((q, q + 2, q + 3, q + 1)); mi.append(mat)
        strip(np.where(sea, seabed, ztop), base, np.ones(n, bool), 0)
        strip(ztop, seabed, sea, 1)
        co, q = np.array(verts, np.float32), np.array(quads, np.int32)
        me = bpy.data.meshes.new(f"{self.name}_wall_{name}")
        me.vertices.add(len(co)); me.vertices.foreach_set("co", co.ravel())
        me.loops.add(4 * len(q)); me.loops.foreach_set("vertex_index", q.ravel())
        me.polygons.add(len(q)); me.polygons.foreach_set("loop_start", np.arange(0, 4 * len(q), 4, dtype=np.int32))
        me.polygons.foreach_set("material_index", np.array(mi, np.int32))
        me.update()
        ob = bpy.data.objects.new(f"{self.name}_wall_{name}", me)
        bpy.context.scene.collection.objects.link(ob)
        ob.data.materials.append(earth_material()); ob.data.materials.append(water_wall_material())


def image(path: Path, non_color: bool = False):
    im = bpy.data.images.load(str(path), check_existing=True)
    if non_color:
        im.colorspace_settings.name = "Non-Color"
        im.alpha_mode = "CHANNEL_PACKED"
    return im


def haze(N: Nodes, surface):
    """The air between the eye and the ground: the surface times exp(-d / L), the rest the haze's own light."""
    cam = N.new("ShaderNodeCameraData")
    L = N.value("haze_km", 600.0)
    tr = N.math("EXPONENT", N.math("DIVIDE", N.math("MULTIPLY", cam.outputs["View Distance"], -1.0), L))
    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*HAZE, 1)
    N.link(N.value("haze_light", 0.45), em.inputs["Strength"])
    mix = N.new("ShaderNodeMixShader")
    N.link(N.math("MULTIPLY", N.math("SUBTRACT", 1.0, tr), 0.85), mix.inputs["Fac"])
    N.link(surface, mix.inputs[1]); N.link(em.outputs[0], mix.inputs[2])
    return mix.outputs[0]


def ground_material(ter: Terrain, veil: str | None = None):
    """The EOX picture lit by the sun; the sea glossy with ripples moving with t; optionally a white veil (the summer cloud
    frequency) laid over the picture with alpha 'veil_alpha'."""
    T = ter.T
    mat = bpy.data.materials.new(ter.name + "_ground")
    mat.use_nodes = True
    N = Nodes(mat.node_tree)
    out = N.n["Material Output"]
    N.n.remove(N.n["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord")
    pic = N.new("ShaderNodeTexImage", interpolation="Cubic", extension="EXTEND")
    pic.image = image(BUILD / T["ground_raw"]["file"])
    N.link(tc.outputs["UV"], pic.inputs["Vector"])
    hsv = N.new("ShaderNodeHueSaturation", in_Saturation=1.12, in_Value=1.0)
    N.link(pic.outputs["Color"], hsv.inputs["Color"])
    colour = hsv.outputs["Color"]
    if veil:
        vt = N.new("ShaderNodeTexImage", interpolation="Linear", extension="EXTEND")
        vt.image = image(BUILD / veil, non_color=True)
        N.link(tc.outputs["UV"], vt.inputs["Vector"])
        vm = N.new("ShaderNodeMixRGB", blend_type="MIX")
        vm.inputs["Color2"].default_value = (0.97, 0.98, 1.0, 1)
        N.link(N.math("MULTIPLY", vt.outputs["Alpha"], N.value("veil_alpha", 0.0)), vm.inputs["Fac"])
        N.link(colour, vm.inputs["Color1"])
        colour = vm.outputs["Color"]
    land = N.new("ShaderNodeBsdfPrincipled", in_Roughness=0.92)
    land.inputs["Specular IOR Level"].default_value = 0.25
    N.link(colour, land.inputs["Base Color"])
    surface = land.outputs[0]
    if "fx" in T:
        fx = N.new("ShaderNodeTexImage", interpolation="Linear", extension="EXTEND")
        fx.image = image(BUILD / T["fx"]["file"], non_color=True)
        N.link(tc.outputs["UV"], fx.inputs["Vector"])
        sep = N.new("ShaderNodeSeparateColor")
        N.link(fx.outputs["Color"], sep.inputs["Color"])
        t = N.value("t", 0.0)
        noise = N.new("ShaderNodeTexNoise", noise_dimensions="4D", in_Scale=900.0, in_Detail=6.0, in_Roughness=0.55)
        N.link(tc.outputs["UV"], noise.inputs["Vector"]); N.link(N.math("MULTIPLY", t, 0.06), noise.inputs["W"])
        bump = N.new("ShaderNodeBump", in_Strength=0.18, in_Distance=0.02)
        N.link(noise.outputs["Fac"], bump.inputs["Height"])
        sea = N.new("ShaderNodeBsdfPrincipled", in_Roughness=0.10, in_IOR=1.33)
        sea.inputs["Specular IOR Level"].default_value = 0.6
        dark = N.new("ShaderNodeMixRGB", blend_type="MULTIPLY", in_Fac=0.25)
        dark.inputs["Color2"].default_value = (0.55, 0.70, 0.85, 1)
        N.link(pic.outputs["Color"], dark.inputs["Color1"])
        N.link(dark.outputs["Color"], sea.inputs["Base Color"]); N.link(bump.outputs["Normal"], sea.inputs["Normal"])
        mix = N.new("ShaderNodeMixShader")
        N.link(sep.outputs["Red"], mix.inputs["Fac"]); N.link(land.outputs[0], mix.inputs[1]); N.link(sea.outputs[0], mix.inputs[2])
        surface = mix.outputs[0]
    N.link(haze(N, surface), out.inputs["Surface"])
    return mat


def earth_material():
    if "earth" in bpy.data.materials:
        return bpy.data.materials["earth"]
    mat = bpy.data.materials.new("earth")
    mat.use_nodes = True
    N = Nodes(mat.node_tree)
    p = N.n["Principled BSDF"]
    p.inputs["Roughness"].default_value = 0.97
    p.inputs["Specular IOR Level"].default_value = 0.1
    tc = N.new("ShaderNodeTexCoord")
    noise = N.new("ShaderNodeTexNoise", in_Scale=0.25, in_Detail=5.0, in_Roughness=0.55)
    N.link(tc.outputs["Object"], noise.inputs["Vector"])
    sep = N.new("ShaderNodeSeparateXYZ")
    N.link(tc.outputs["Object"], sep.inputs["Vector"])
    depth = N.new("ShaderNodeMapRange", in_From_Min=-2.4, in_From_Max=6.0, in_To_Min=0.0, in_To_Max=1.0, clamp=True)
    N.link(N.math("ADD", sep.outputs["Z"], N.math("MULTIPLY", noise.outputs["Fac"], 1.2)), depth.inputs["Value"])
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.20, 0.12, 0.07, 1)
    ramp.color_ramp.elements[1].color = (0.50, 0.34, 0.20, 1)
    N.link(depth.outputs[0], ramp.inputs["Fac"]); N.link(ramp.outputs["Color"], p.inputs["Base Color"])
    return mat


def water_wall_material():
    if "water_wall" in bpy.data.materials:
        return bpy.data.materials["water_wall"]
    mat = bpy.data.materials.new("water_wall")
    mat.use_nodes = True
    p = mat.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (0.10, 0.28, 0.42, 1)
    p.inputs["Roughness"].default_value = 0.25
    return mat


# ── the air ──────────────────────────────────────────────────────────────────────────────────────────────────────────
def belt_volume(ter: Terrain, kind: str, z0_m: float, z1_m: float, density: float, box=None):
    """A box over the terrain filled where the belt says (fx G cloud, B rain): cloud as a sea of clouds (a layer with a
    billowing top, a lifted soft base, textured inside), rain as falling streaks. ILLUSTRATION."""
    import bmesh
    T = ter.T
    W0, S0, E0, N0 = T["box"]
    bw, bs, be, bn = box or (W0, S0, ter.cut_lon if ter.cut_lon is not None else E0, N0)
    x0, y0 = ter.xy(bw, bs)
    x1, y1 = ter.xy(be, bn)
    zb, zt = z0_m / 1000 * ter.ve, z1_m / 1000 * ter.ve
    me = bpy.data.meshes.new(kind)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(kind, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = ((x0 + x1) / 2, (y0 + y1) / 2, (zb + zt) / 2)
    ob.scale = (x1 - x0, y1 - y0, zt - zb)
    mat = bpy.data.materials.new(kind)
    mat.use_nodes = True
    N = Nodes(mat.node_tree)
    out = N.n["Material Output"]
    N.n.remove(N.n["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    N.link(tc.outputs["Generated"], sep.inputs["Vector"])
    u = N.math("ADD", (bw - W0) / (E0 - W0), N.math("MULTIPLY", sep.outputs["X"], (be - bw) / (E0 - W0)))
    v = N.math("ADD", (bs - S0) / (N0 - S0), N.math("MULTIPLY", sep.outputs["Y"], (bn - bs) / (N0 - S0)))
    comb = N.new("ShaderNodeCombineXYZ")
    N.link(u, comb.inputs["X"]); N.link(v, comb.inputs["Y"])
    fx = N.new("ShaderNodeTexImage", interpolation="Linear", extension="EXTEND")
    fx.image = image(BUILD / T["fx"]["file"], non_color=True)
    N.link(comb.outputs["Vector"], fx.inputs["Vector"])
    scol = N.new("ShaderNodeSeparateColor")
    N.link(fx.outputs["Color"], scol.inputs["Color"])
    belt = scol.outputs["Green" if kind == "cloud" else "Blue"]
    t = N.value("t", 0.0)
    zf = sep.outputs["Z"]
    scl = N.new("ShaderNodeVectorMath", operation="MULTIPLY")
    scl.inputs[1].default_value = tuple(ob.scale)
    N.link(tc.outputs["Object"], scl.inputs[0])
    master = N.value(f"{kind}_alpha", 1.0)
    if kind == "cloud":
        flat = N.new("ShaderNodeVectorMath", operation="MULTIPLY")
        flat.inputs[1].default_value = (1 / 6.0, 1 / 6.0, 0.0)
        N.link(scl.outputs[0], flat.inputs[0])
        drift = N.new("ShaderNodeVectorMath", operation="ADD")
        N.link(flat.outputs[0], drift.inputs[0])
        dv = N.new("ShaderNodeCombineXYZ")
        N.link(N.math("MULTIPLY", t, 0.012), dv.inputs["X"]); N.link(N.math("MULTIPLY", t, -0.020), dv.inputs["Y"])
        N.link(dv.outputs[0], drift.inputs[1])
        top_n = N.new("ShaderNodeTexNoise", noise_dimensions="4D", in_Scale=1.0, in_Detail=8.0, in_Roughness=0.62)
        N.link(drift.outputs[0], top_n.inputs["Vector"]); N.link(N.math("MULTIPLY", t, 0.010), top_n.inputs["W"])
        top = N.math("ADD", 0.72, N.math("MULTIPLY", N.math("SUBTRACT", top_n.outputs["Fac"], 0.5), 1.1))
        base_n = N.new("ShaderNodeTexNoise", noise_dimensions="3D", in_Scale=0.55, in_Detail=3.0)
        N.link(drift.outputs[0], base_n.inputs["Vector"])
        base = N.math("ADD", 0.10, N.math("MULTIPLY", base_n.outputs["Fac"], 0.12))
        above = N.math("DIVIDE", N.math("SUBTRACT", zf, base), 0.10, clamp=True)
        below = N.math("DIVIDE", N.math("SUBTRACT", top, zf), 0.07, clamp=True)
        inner = N.new("ShaderNodeVectorMath", operation="MULTIPLY")
        inner.inputs[1].default_value = (1 / 1.6, 1 / 1.6, 1 / (0.6 * ter.ve))
        N.link(scl.outputs[0], inner.inputs[0])
        tex = N.new("ShaderNodeTexNoise", noise_dimensions="4D", in_Scale=1.0, in_Detail=5.0, in_Roughness=0.6)
        N.link(inner.outputs[0], tex.inputs["Vector"]); N.link(N.math("MULTIPLY", t, 0.03), tex.inputs["W"])
        texture = N.math("ADD", 0.55, N.math("MULTIPLY", tex.outputs["Fac"], 0.8))
        dens = N.math("MULTIPLY", N.math("MULTIPLY", N.math("MULTIPLY", above, below), belt), N.math("MULTIPLY", texture, master))
        vol = N.new("ShaderNodeVolumePrincipled", in_Anisotropy=0.2)
        vol.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1)
        vol.inputs["Emission Color"].default_value = (0.93, 0.94, 0.97, 1)
        N.link(N.math("MULTIPLY", N.math("MULTIPLY", dens, N.math("ADD", 0.35, zf)), 0.9), vol.inputs["Emission Strength"])
        N.link(N.math("MULTIPLY", dens, density), vol.inputs["Density"])
    else:
        cell = N.new("ShaderNodeVectorMath", operation="MULTIPLY")
        cell.inputs[1].default_value = (1 / 0.10, 1 / 0.10, 1 / (1.2 * ter.ve))
        N.link(scl.outputs[0], cell.inputs[0])
        fall = N.new("ShaderNodeVectorMath", operation="ADD")
        N.link(cell.outputs[0], fall.inputs[0])
        dv = N.new("ShaderNodeCombineXYZ")
        N.link(N.math("MULTIPLY", t, 1.6), dv.inputs["Z"])
        N.link(dv.outputs[0], fall.inputs[1])
        streak = N.new("ShaderNodeTexNoise", noise_dimensions="3D", in_Scale=1.0, in_Detail=1.0, in_Roughness=0.3)
        N.link(fall.outputs[0], streak.inputs["Vector"])
        st = N.new("ShaderNodeMapRange", in_From_Min=0.52, in_From_Max=0.68, in_To_Min=0.0, in_To_Max=1.0, clamp=True)
        N.link(streak.outputs["Fac"], st.inputs["Value"])
        sh = N.new("ShaderNodeTexNoise", noise_dimensions="4D", in_Scale=1.0, in_Detail=2.0)
        shc = N.new("ShaderNodeVectorMath", operation="MULTIPLY")
        shc.inputs[1].default_value = (1 / 7.0, 1 / 7.0, 0.0)
        N.link(scl.outputs[0], shc.inputs[0]); N.link(shc.outputs[0], sh.inputs["Vector"])
        N.link(N.math("MULTIPLY", t, 0.05), sh.inputs["W"])
        cur = N.new("ShaderNodeMapRange", in_From_Min=0.40, in_From_Max=0.58, in_To_Min=0.0, in_To_Max=1.0, clamp=True)
        N.link(sh.outputs["Fac"], cur.inputs["Value"])
        top_fade = N.math("MULTIPLY", N.math("SUBTRACT", 1.0, zf), 1.4, clamp=True)
        dens = N.math("MULTIPLY", N.math("MULTIPLY", N.math("MULTIPLY", st.outputs[0], belt), cur.outputs[0]), N.math("MULTIPLY", top_fade, master))
        vol = N.new("ShaderNodeVolumePrincipled", in_Anisotropy=0.0)
        vol.inputs["Color"].default_value = (0.55, 0.60, 0.66, 1)
        vol.inputs["Absorption Color"].default_value = (0.35, 0.40, 0.46, 1)
        N.link(N.math("MULTIPLY", dens, density), vol.inputs["Density"])
    N.link(vol.outputs[0], out.inputs["Volume"])
    ob.data.materials.append(mat)
    return ob


def emissive(name: str, colour, strength: float, alpha_name: str, attr: str | None = None, comet=None):
    """An unlit, transparent material: colour (or the mesh's colour attribute) times strength; alpha from the Value node
    alpha_name and, for comets, a head running along UVMap.x (the point index) at comet = (rate, tail) points a second,
    phase in UVMap.y, the line's length in UV2.x."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.surface_render_method = "BLENDED"
    mat.use_transparent_shadow = True
    N = Nodes(mat.node_tree)
    out = N.n["Material Output"]
    N.n.remove(N.n["Principled BSDF"])
    em = N.new("ShaderNodeEmission", in_Strength=strength)
    if attr:
        ca = N.new("ShaderNodeVertexColor"); ca.layer_name = attr
        N.link(ca.outputs["Color"], em.inputs["Color"])
    else:
        em.inputs["Color"].default_value = (*colour, 1)
    alpha = N.value(alpha_name, 0.0)
    if comet:
        # dashes that run along the line: one every `spacing` points (or one a line when spacing is None), each a head
        # with a tail of `tail` points, moving `rate` points a second
        rate, tail = comet[:2]
        spacing = comet[2] if len(comet) > 2 else None
        uva = N.new("ShaderNodeUVMap", uv_map="UVMap"); uvb = N.new("ShaderNodeUVMap", uv_map="UV2")
        sa, sb = N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeSeparateXYZ")
        N.link(uva.outputs["UV"], sa.inputs["Vector"]); N.link(uvb.outputs["UV"], sb.inputs["Vector"])
        idx, phase, n = sa.outputs["X"], sa.outputs["Y"], sb.outputs["X"]
        period = N.math("ADD", n, tail) if spacing is None else spacing
        d = N.math("FLOORED_MODULO", N.math("SUBTRACT", N.math("ADD", N.math("MULTIPLY", N.value("t", 0.0), rate), phase), idx), period)
        a = N.math("MULTIPLY", N.math("LESS_THAN", d, tail), N.math("POWER", N.math("SUBTRACT", 1.0, N.math("DIVIDE", d, tail), clamp=True), 1.4))
        ends = N.math("MULTIPLY", N.math("DIVIDE", idx, 3.0, clamp=True), N.math("DIVIDE", N.math("SUBTRACT", N.math("SUBTRACT", n, 1.0), idx), 3.0, clamp=True))
        alpha = N.math("MULTIPLY", N.math("MULTIPLY", a, ends), alpha)
    tr = N.new("ShaderNodeBsdfTransparent")
    mix = N.new("ShaderNodeMixShader")
    N.link(alpha, mix.inputs["Fac"]); N.link(tr.outputs[0], mix.inputs[1]); N.link(em.outputs[0], mix.inputs[2])
    N.link(mix.outputs[0], out.inputs["Surface"])
    return mat


def ribbons(name: str, lines: list, width_km: float, mat, colours: list | None = None, phases=None, vertical=False):
    """Flat (or vertical) ribbons along 3D polylines; UVMap = (point index, phase), UV2 = (points in the line, 0); an optional
    colour attribute 'col' per point."""
    verts, quads, uva, uvb, cols = [], [], [], [], []
    rng = np.random.default_rng(1397)
    for li, P in enumerate(lines):
        P = np.asarray(P, float)
        n = len(P)
        if n < 2:
            continue
        tng = np.gradient(P, axis=0)
        if vertical:
            side = np.tile([0.0, 0.0, width_km / 2], (n, 1))
        else:
            side = np.cross(tng, [0.0, 0.0, 1.0])
            side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-9)
            side *= width_km / 2
        k0 = len(verts)
        ph = float(phases[li]) if phases is not None else float(rng.uniform(0, n))
        for i in range(n):
            verts.append(P[i] - side[i]); verts.append(P[i] + side[i])
        for i in range(n - 1):
            q = k0 + 2 * i
            quads.append((q, q + 2, q + 3, q + 1))
            for j in (i, i + 1, i + 1, i):
                uva.append((j, ph)); uvb.append((n, li))
                if colours is not None:
                    cols.append(colours[li][j])
    co, q = np.array(verts, np.float32), np.array(quads, np.int32)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(co)); me.vertices.foreach_set("co", co.ravel())
    me.loops.add(4 * len(q)); me.loops.foreach_set("vertex_index", q.ravel())
    me.polygons.add(len(q)); me.polygons.foreach_set("loop_start", np.arange(0, 4 * len(q), 4, dtype=np.int32))
    a = me.uv_layers.new(name="UVMap"); a.data.foreach_set("uv", np.array(uva, np.float32).ravel())
    b = me.uv_layers.new(name="UV2"); b.data.foreach_set("uv", np.array(uvb, np.float32).ravel())
    if colours is not None:
        ca = me.color_attributes.new("col", "FLOAT_COLOR", "CORNER")
        ca.data.foreach_set("color", np.array([(*c, 1.0) for c in cols], np.float32).ravel())
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(mat)
    ob.visible_shadow = False
    return ob


def arrows(name: str, items, width_km: float, mat):
    """Flat arrows: items of (start Vector, unit (dx, dy), length km)."""
    verts, faces = [], []
    for p, (dx, dy), L in items:
        d = Vector((dx, dy, 0.0)).normalized()
        s = Vector((-d.y, d.x, 0.0))
        w, hl, hw = width_km, min(0.38 * L, 6 * width_km), 2.4 * width_km
        a, b = p, p + d * (L - hl)
        k = len(verts)
        verts += [a - s * w / 2, b - s * w / 2, b + s * w / 2, a + s * w / 2, b - s * hw / 2, p + d * L, b + s * hw / 2]
        faces += [(k, k + 1, k + 2, k + 3), (k + 4, k + 5, k + 6)]
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(mat)
    ob.visible_shadow = False
    return ob


def cloud_layer(ter: Terrain, base_m: float = 900.0, thick_m: float = 1300.0, step: int = 4):
    """The cloud of the satellite day (film.json 'cloud') as a lit layer: white, its alpha the cloud, its top lifted by the
    cloud's density, so it casts shadows on the relief. The heights are drawn (MODIS sees the top, not the height)."""
    C = F["cloud"]
    im = image(BUILD / C["file"])
    w, h = im.size
    px = np.array(im.pixels[:], np.float32).reshape(h, w, 4)[::-1]          # rows north to south
    A = px[::step, ::step, 3]
    ny, nx = A.shape
    W, S, E, N = C["box"]
    lat = N - (np.arange(ny) + 0.5) * (N - S) / ny
    lon = W + (np.arange(nx) + 0.5) * (E - W) / nx
    LON, LAT = np.meshgrid(lon, lat)
    X, Y = ter.xy(LON, LAT)
    Z = (base_m + thick_m * np.clip(A, 0, 1) ** 0.6) / 1000 * ter.ve - (X * X + Y * Y) / (2 * R_EARTH)
    idx = np.arange(X.size).reshape(ny, nx)
    a, b, c, d = idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]
    quads = np.stack([a, d, c, b], -1).reshape(-1, 4)
    keep = (A.ravel()[quads] > 0.03).any(1)
    quads = quads[keep]
    me = bpy.data.meshes.new("realcloud")
    co = np.c_[X.ravel(), Y.ravel(), Z.ravel()].astype(np.float32)
    me.vertices.add(len(co)); me.vertices.foreach_set("co", co.ravel())
    me.loops.add(4 * len(quads)); me.loops.foreach_set("vertex_index", quads.ravel().astype(np.int32))
    me.polygons.add(len(quads)); me.polygons.foreach_set("loop_start", np.arange(0, 4 * len(quads), 4, dtype=np.int32))
    uv = me.uv_layers.new(name="UVMap")
    U, V = (LON - W) / (E - W), (LAT - S) / (N - S)
    uv.data.foreach_set("uv", np.c_[U.ravel(), V.ravel()][quads.ravel()].astype(np.float32).ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(quads), bool))
    me.update()
    ob = bpy.data.objects.new("realcloud", me)
    bpy.context.scene.collection.objects.link(ob)
    mat = bpy.data.materials.new("realcloud")
    mat.use_nodes = True
    mat.surface_render_method = "BLENDED"
    mat.use_transparent_shadow = True
    Nn = Nodes(mat.node_tree)
    p = Nn.n["Principled BSDF"]
    out = Nn.n["Material Output"]
    tex = Nn.new("ShaderNodeTexImage", interpolation="Linear", extension="EXTEND")
    tex.image = image(BUILD / C["file"], non_color=False)
    tex.image.alpha_mode = "STRAIGHT"
    Nn.link(Nn.new("ShaderNodeTexCoord").outputs["UV"], tex.inputs["Vector"])
    Nn.link(tex.outputs["Color"], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 1.0
    p.inputs["Specular IOR Level"].default_value = 0.0
    p.inputs["Emission Color"].default_value = (0.92, 0.94, 0.98, 1)
    p.inputs["Emission Strength"].default_value = 0.18
    Nn.link(Nn.math("MULTIPLY", tex.outputs["Alpha"], Nn.value("realcloud_alpha", 1.0)), p.inputs["Alpha"])
    Nn.link(haze(Nn, p.outputs[0]), out.inputs["Surface"])
    ob.data.materials.append(mat)
    return ob


def edge_curves(ter: Terrain, colour=(0.92, 0.55, 0.08), width_km: float = 0.25, above_m: float = 80.0, emit: float = 0.55,
                max_lon: float | None = None):
    """The forest's upper edge as gold tubes lying on the relief, smoothed over a few points (about 1.5 km). max_lon drops
    the part east of it (the audit of 26 Nov 2026: east of 54 E the belt's outline partly follows the forest's LOWER edge
    towards the Gorgan plain, with two straight pieces where the plain was cut at 30 km)."""
    T = ter.T
    pts = np.fromfile(BUILD / T["edge"]["file"], np.float32).reshape(-1, 2)
    cu = bpy.data.curves.new("edge", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = width_km
    cu.bevel_resolution = 2
    o = 0
    for n in T["edge"]["counts"]:
        seg = pts[o:o + n]; o += n
        if ter.cut_lon is not None:
            seg = seg[seg[:, 0] <= ter.cut_lon]
        if max_lon is not None:
            seg = seg[seg[:, 0] <= max_lon]
        if len(seg) < 2:
            continue
        if len(seg) > 9:
            seg = np.c_[smooth1d(seg[:, 0], 2.0), smooth1d(seg[:, 1], 2.0)]
        sp = cu.splines.new("POLY")
        sp.points.add(len(seg) - 1)
        Z = ter.zkm(seg[:, 0], seg[:, 1], above_m)
        X, Y = ter.xy(seg[:, 0], seg[:, 1])
        co = np.c_[X, Y, Z, np.ones(len(seg))].astype(np.float32)
        sp.points.foreach_set("co", co.ravel())
    ob = bpy.data.objects.new("edge", cu)
    bpy.context.scene.collection.objects.link(ob)
    mat = bpy.data.materials.new("edge")
    mat.use_nodes = True
    p = mat.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*colour, 1)
    p.inputs["Emission Color"].default_value = (*colour, 1)
    p.inputs["Emission Strength"].default_value = emit
    ob.data.materials.append(mat)
    ob.visible_shadow = False
    return ob


# ── the camera ───────────────────────────────────────────────────────────────────────────────────────────────────────
def camera(sc):
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.sensor_fit = "VERTICAL"
    cam.data.clip_start = 0.05
    cam.data.clip_end = 6000.0
    return cam


def keyed(keys, t: float):
    """Values at t through keyframes [t, v1, v2, ...]: a cubic Hermite through every key (tangents from the neighbours,
    zero at the ends), so the camera never stops at a key."""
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


def look(cam, ter: Terrain, view, aim_dz: float = 0.0):
    lon, lat, d, az, el, fov = view
    tgt = ter.point(lon, lat) + Vector((0.0, 0.0, aim_dz))
    A, E = math.radians(az), math.radians(el)
    cam.location = tgt + Vector((d * math.sin(A) * math.cos(E), d * math.cos(A) * math.cos(E), d * math.sin(E)))
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.angle_y = math.radians(fov)


def seg(t, a, b):
    return min(1.0, max(0.0, (t - a) / (b - a)))


def ease(p):
    return p * p * (3 - 2 * p)


# ── the shots ────────────────────────────────────────────────────────────────────────────────────────────────────────
# cam keys: [t (s into the scene), lon, lat (the point looked at), distance km, azimuth (from north, towards the camera),
#            elevation, vertical fov]
SHOTS = dict(
    hook=dict(terrain="region", ve=3.0, sun=(36.0, 160.0), haze=(1400.0, 0.40), real_cloud=True,
              cam=[[0, 52.6, 36.45, 470, 262, 31, 32], [8, 52.4, 36.45, 410, 266, 28, 32]]),
    breeze=dict(terrain="region", ve=3.0, sun=(42.0, 210.0), haze=(1000.0, 0.40), breeze=True,
                cam=[[0, 52.60, 36.66, 240, 292, 33, 36], [12, 52.50, 36.66, 215, 297, 31, 36]]),
    # follow the air: side-on to the cut, the camera moving from over the sea to Tehran; aimed 2.5 km under the surface so
    # the block fills the frame under the cards
    lift=dict(terrain="chalus", ve=2.5, sun=(30.0, 120.0), haze=(1500.0, 0.40), cut=51.42, cloud=(250.0, 2400.0, 3.0),
              rain=(-20.0, 1100.0, 10.0), parcels=True, base_km=2.4, aim_dz=-2.5,
              cam=[[0, 51.42, 36.76, 58, 90, 12, 44], [4.5, 51.42, 36.50, 57, 90, 12, 44], [8.5, 51.42, 36.24, 58, 90, 12, 44],
                   [11.5, 51.42, 36.00, 60, 90, 12, 44], [14, 51.42, 35.80, 62, 90, 13, 44]]),
    autumn=dict(terrain="region", ve=3.0, sun=(26.0, 200.0), haze=(900.0, 0.42), cloud=(900.0, 3600.0, 2.5), rain=None,
                cloud_box=(48.9, 36.75, 50.6, 38.2), autumn=True,
                cam=[[0, 49.66, 37.28, 72, 344, 18, 42], [10.5, 49.64, 37.26, 60, 350, 16, 42]]),
    gauges=dict(terrain="region", ve=3.0, sun=(34.0, 170.0), haze=(1200.0, 0.40),
                cam=[[0, 50.2, 36.95, 150, 330, 34, 36], [9.5, 50.35, 36.92, 140, 336, 33, 36]]),
    line=dict(terrain="region", ve=3.0, sun=(34.0, 170.0), haze=(1300.0, 0.40), edge=True, veil=True,
              cam=[[0, 50.0, 36.85, 190, 345, 36, 36], [5.5, 51.9, 36.45, 200, 352, 37, 36], [11.5, 53.4, 36.45, 230, 358, 38, 36]]),
    end=dict(terrain="region", ve=3.0, sun=(20.0, 235.0), haze=(1400.0, 0.40), real_cloud=True,
             cam=[[0, 52.5, 36.45, 430, 266, 30, 32], [8.5, 52.6, 36.45, 470, 262, 32, 32]]),
)
PINS = {s["key"]: s.get("pins", []) for s in F["scenes"]}


def build(key: str, samples: int):
    S = SHOTS[key]
    sc = setup_scene(samples, vol_end=400.0 if S["terrain"] == "region" else 250.0)
    sun = world(sc, *S["sun"])
    T0 = F["terrains"][S["terrain"]]
    frame = ((T0["box"][0] + T0["box"][2]) / 2, (T0["box"][1] + T0["box"][3]) / 2)
    ter = Terrain(S["terrain"], S["ve"], frame=frame, cut_lon=S.get("cut"), base_km=S.get("base_km", 1.2))
    ter.mesh(ground_material(ter, veil=F["veil"]["file"] if S.get("veil") else None))
    if S["terrain"] == "region":
        out = Terrain("outer", S["ve"], frame=frame, hole=F["terrains"]["region"]["box"], drop_km=0.03)
        out.mesh(ground_material(out))
    set_value("haze_km", S["haze"][0]); set_value("haze_light", S["haze"][1])
    fx = dict(ter=ter, sun=sun, sc=sc)
    if S.get("real_cloud"):
        fx["realcloud"] = cloud_layer(ter)
    if S.get("cloud"):
        belt_volume(ter, "cloud", *S["cloud"], box=S.get("cloud_box"))
    if S.get("rain"):
        belt_volume(ter, "rain", *S["rain"], box=S.get("cloud_box"))
    if S.get("edge"):
        fx["edge"] = edge_curves(ter, width_km=0.45, max_lon=53.9)
    if S.get("breeze"):
        B = F["breeze"]
        pts = np.fromfile(BUILD / B["file"], np.float32).reshape(-1, 2)
        lines, o = [], 0
        for li, n in enumerate(B["counts"]):
            seg_ = pts[o:o + n]; o += n
            if li % 3:                                                     # one line in three: air, not scratches
                continue
            X, Y = ter.xy(seg_[:, 0], seg_[:, 1])
            Z = np.maximum(ter.zkm(seg_[:, 0], seg_[:, 1], 250.0), (250.0 / 1000) * ter.ve - (X * X + Y * Y) / (2 * R_EARTH))
            lines.append(np.c_[X, Y, Z])
        ribbons("breeze", lines, 0.30, emissive("breeze", (0.95, 0.98, 1.0), 1.15, "flow_alpha", comet=(10.0, 11.0)))
        items = []
        for k, a in F["night"]["stations"].items():
            spd = math.hypot(a["u"], a["v"])
            items.append((ter.point(a["lon"], a["lat"], 900.0), (a["u"] / spd, a["v"] / spd), 16.0 + 14.0 * spd))
        arrows("night", items, 2.2, emissive("night", (0.86, 0.92, 1.0), 1.3, "arrow_alpha"))
    if S.get("autumn"):
        # the wind of Anzali's heavy-rain days (ISD: from 345 deg), drawn as lines across the sea onto the Gilan coast
        frm = math.radians(345.0)
        d = np.array([-math.sin(frm), -math.cos(frm)])
        lines = []
        rng = np.random.default_rng(7)
        for k in range(36):
            end = np.array([rng.uniform(49.1, 50.3), 0.0])
            end[1] = 37.50 - 0.15 * (end[0] - 49.1) + rng.uniform(-0.02, 0.06)
            L = rng.uniform(0.5, 1.0)                                         # degrees of travel
            s = np.linspace(-L, 0, 40)
            lon = end[0] + s * d[0] / math.cos(math.radians(37.5)); lat = end[1] + s * d[1]
            X, Y = ter.xy(lon, lat)
            Z = (0.5 * ter.ve) - (X * X + Y * Y) / (2 * R_EARTH)
            lines.append(np.c_[X, Y, np.full_like(X, 0) + Z])
        ribbons("autumnwind", lines, 0.28, emissive("autumnwind", (0.82, 0.92, 1.0), 1.15, "flow_alpha", comet=(8.0, 10.0)))
        fx["curtains"] = RainCurtains(ter, box=S["cloud_box"], view_az=347.0)
    if S.get("parcels"):
        fx["parcels"] = parcels(ter)
        fx["streaks"] = RainStreaks(ter)
    cam = camera(sc)
    return sc, cam, ter, fx


def smooth1d(a, sigma: float):
    """A Gaussian smoothing of a 1-D array (Blender's Python has no SciPy), edges held."""
    r = int(3 * sigma) + 1
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    return np.convolve(np.pad(np.asarray(a, float), r, mode="edge"), k, mode="same")[r:-r]


def parcels(ter: Terrain):
    """The air of the cutaway (ILLUSTRATION): lines just behind the cut face from over the sea to Tehran, following the
    relief (smoothed over 4 km) at three heights, coloured moist (pale blue) over the sea and the plain, white in the cloud
    belt, dry sand past the crest; comets run along them."""
    cut = ter.cut_lon
    lat = np.linspace(36.95, 35.62, 520)
    lon = np.full_like(lat, cut - 0.004)
    zm = ter.height_m(lon, lat)
    zs = smooth1d(np.maximum(zm, 0.0), 12)
    crest = lat[np.argmax(zs)]
    T = ter.T
    W0, S0, E0, N0 = T["box"]
    im = image(BUILD / T["fx"]["file"], non_color=True)
    w, h = im.size
    px = np.array(im.pixels[:], np.float32).reshape(h, w, 4)[::-1]
    jj = np.clip(((N0 - lat) / (N0 - S0) * h).astype(int), 0, h - 1)
    ii = np.clip(((lon - W0) / (E0 - W0) * w).astype(int), 0, w - 1)
    cloudbelt = smooth1d(px[jj, ii, 1], 6)
    lines, cols = [], []
    for off in (250.0, 650.0, 1150.0):
        lift = np.where(lat > crest, 1.0, np.clip(1 - (crest - lat) / 0.25, 0.35, 1.0))
        z = (np.maximum.accumulate(zs[::1]) * 0 + zs + off * lift) / 1000 * ter.ve
        X, Y = ter.xy(lon, lat)
        lines.append(np.c_[X, Y, z - (X * X + Y * Y) / (2 * R_EARTH)])
        c = []
        for k in range(len(lat)):
            moist, cloud, dry = np.array([0.62, 0.84, 1.0]), np.array([1.0, 1.0, 1.0]), np.array([0.97, 0.76, 0.45])
            wd = np.clip((crest - lat[k]) / 0.06, 0, 1)
            wc = np.clip(cloudbelt[k] * 1.2, 0, 1) * (1 - wd) * np.clip((off - 200) / 300 + 0.6, 0, 1)
            c.append(tuple(moist * (1 - wc) * (1 - wd) + cloud * wc + dry * wd))
        cols.append(c)
    return ribbons("parcels", lines, 0.34, emissive("parcels", (1, 1, 1), 1.0, "flow_alpha", attr="col", comet=(20.0, 30.0, 62.0)),
                   colours=cols, phases=[0, 21, 42], vertical=True)


class RainCurtains:
    """Rain over the Gilan plain and slopes in the autumn shot (ILLUSTRATION): thin streaks turned towards the camera,
    falling from under the cloud's base to the ground wherever the rain belt is, as a pure function of t."""
    def __init__(self, ter: Terrain, box, view_az: float, n: int = 5000, seed: int = 11):
        T = ter.T
        W0, S0, E0, N0 = T["box"]
        im = image(BUILD / T["fx"]["file"], non_color=True)
        w, h = im.size
        px = np.array(im.pixels[:], np.float32).reshape(h, w, 4)[::-1]
        rng = np.random.default_rng(seed)
        bw, bs, be, bn = box
        lat = rng.uniform(bs, bn, 8 * n); lon = rng.uniform(bw, be, 8 * n)
        jj = np.clip(((N0 - lat) / (N0 - S0) * h).astype(int), 0, h - 1)
        ii = np.clip(((lon - W0) / (E0 - W0) * w).astype(int), 0, w - 1)
        # showers: the belt times a slow patchiness, so the rain comes in curtains
        patch = 0.5 + 0.5 * np.sin(lon * 23.0 + 1.3) * np.sin(lat * 19.0 + 0.7)
        keep = rng.uniform(0, 1, len(lat)) < (px[jj, ii, 2] ** 1.5) * patch
        self.lat, self.lon = lat[keep][:n], lon[keep][:n]
        self.ground = np.maximum(ter.zkm(self.lon, self.lat, 0.0), -0.0)
        X, Y = ter.xy(self.lon, self.lat)
        self.X, self.Y = X, Y
        self.top = (0.95 * ter.ve) - (X * X + Y * Y) / (2 * R_EARTH)
        self.ground = np.minimum(self.ground, self.top - 0.2)
        self.phase = rng.uniform(0, 1, len(self.lat)); self.speed = rng.uniform(0.9, 1.3, len(self.lat))
        self.L = 0.9 * ter.ve
        a = math.radians(view_az)
        self.side = np.array([math.cos(a), -math.sin(a)])                     # perpendicular to the view, horizontal
        m = len(self.lat)
        me = bpy.data.meshes.new("curtains")
        me.vertices.add(4 * m)
        q = np.arange(4 * m, dtype=np.int32).reshape(m, 4)
        me.loops.add(4 * m); me.loops.foreach_set("vertex_index", q.ravel())
        me.polygons.add(m); me.polygons.foreach_set("loop_start", np.arange(0, 4 * m, 4, dtype=np.int32))
        me.update()
        self.me = me
        ob = bpy.data.objects.new("curtains", me)
        bpy.context.scene.collection.objects.link(ob)
        ob.data.materials.append(emissive("curtains", (0.70, 0.76, 0.84), 0.75, "rain_alpha"))
        ob.visible_shadow = False
        self.update(0.0)

    def update(self, t: float):
        f = (self.phase + t * self.speed) % 1.0
        z1 = self.top - f * (self.top - self.ground)
        z0 = np.maximum(z1 - self.L, self.ground)
        w = 0.022
        sx, sy = self.side * w
        co = np.zeros((len(f), 4, 3), np.float32)
        co[:, 0, 0] = self.X - sx; co[:, 0, 1] = self.Y - sy; co[:, 0, 2] = z0
        co[:, 1, 0] = self.X + sx; co[:, 1, 1] = self.Y + sy; co[:, 1, 2] = z0
        co[:, 2, 0] = self.X + sx; co[:, 2, 1] = self.Y + sy; co[:, 2, 2] = z1
        co[:, 3, 0] = self.X - sx; co[:, 3, 1] = self.Y - sy; co[:, 3, 2] = z1
        self.me.vertices.foreach_set("co", co.ravel())
        self.me.update()


class RainStreaks:
    """Rain under the cloud of the cutaway (ILLUSTRATION): short vertical streaks just in front of the cut face, falling
    from the cloud's base to the ground where the rain belt is, as a pure function of t."""
    def __init__(self, ter: Terrain, n: int = 2600, seed: int = 5):
        T = ter.T
        W0, S0, E0, N0 = T["box"]
        im = image(BUILD / T["fx"]["file"], non_color=True)
        w, h = im.size
        px = np.array(im.pixels[:], np.float32).reshape(h, w, 4)[::-1]
        rng = np.random.default_rng(seed)
        lat = rng.uniform(35.9, 36.92, 6 * n)
        lon = np.full_like(lat, ter.cut_lon - rng.uniform(0.0, 0.03, len(lat)))
        jj = np.clip(((N0 - lat) / (N0 - S0) * h).astype(int), 0, h - 1)
        ii = np.clip(((lon - W0) / (E0 - W0) * w).astype(int), 0, w - 1)
        p = px[jj, ii, 2]
        keep = rng.uniform(0, 1, len(lat)) < p ** 1.5
        self.lat, self.lon = lat[keep][:n], lon[keep][:n]
        self.ground = ter.zkm(self.lon, self.lat, 0.0)
        X, Y = ter.xy(self.lon, self.lat)
        self.X, self.Y = X, Y
        self.top = np.maximum(self.ground + 0.15, (1.0 * ter.ve) - (X * X + Y * Y) / (2 * R_EARTH))
        self.phase = rng.uniform(0, 1, len(self.lat))
        self.speed = rng.uniform(0.55, 0.8, len(self.lat))
        self.L = 0.30 * ter.ve
        m = len(self.lat)
        me = bpy.data.meshes.new("streaks")
        me.vertices.add(4 * m)
        q = np.arange(4 * m, dtype=np.int32).reshape(m, 4)
        me.loops.add(4 * m); me.loops.foreach_set("vertex_index", q.ravel())
        me.polygons.add(m); me.polygons.foreach_set("loop_start", np.arange(0, 4 * m, 4, dtype=np.int32))
        me.update()
        self.me = me
        ob = bpy.data.objects.new("streaks", me)
        bpy.context.scene.collection.objects.link(ob)
        ob.data.materials.append(emissive("streaks", (0.62, 0.72, 0.86), 1.0, "rain_alpha"))
        ob.visible_shadow = False
        self.update(0.0)

    def update(self, t: float):
        f = (self.phase + t * self.speed) % 1.0
        z1 = self.top - f * (self.top - self.ground)
        z0 = np.maximum(z1 - self.L, self.ground)
        w = 0.05
        co = np.zeros((len(f), 4, 3), np.float32)
        co[:, :, 0] = self.X[:, None] + 0.05
        co[:, 0, 1] = self.Y - w; co[:, 1, 1] = self.Y + w; co[:, 2, 1] = self.Y + w; co[:, 3, 1] = self.Y - w
        co[:, 0, 2] = z0; co[:, 1, 2] = z0; co[:, 2, 2] = z1; co[:, 3, 2] = z1
        self.me.vertices.foreach_set("co", co.ravel())
        self.me.update()


def state(key: str, t: float, fx: dict):
    """Everything that changes with time inside a shot (t in seconds from the scene's start)."""
    S = SHOTS[key]
    start = next(s["start"] for s in F["scenes"] if s["key"] == key)
    set_value("t", start + t)
    if key == "hook":
        set_value("realcloud_alpha", 1.0)
    elif key == "breeze":
        night = 0.55 * ease(seg(t, 6.2, 7.2))                 # a soft dusk, never dark (the owner: no dark looks)
        night_light(fx["sun"], night)
        set_value("flow_alpha", 0.8 * ease(seg(t, 0.3, 1.2)) * (1 - ease(seg(t, 5.9, 6.7))))
        set_value("arrow_alpha", ease(seg(t, 7.0, 7.6)))
    elif key == "lift":
        set_value("flow_alpha", ease(seg(t, 0.2, 1.0)))
        set_value("rain_alpha", 0.55 * ease(seg(t, 5.8, 7.0)))
        set_value("cloud_alpha", ease(seg(t, 3.6, 5.0)))
        fx["streaks"].update(start + t)
    elif key == "autumn":
        set_value("flow_alpha", 0.85 * ease(seg(t, 0.3, 1.2)))
        set_value("cloud_alpha", 1.0); set_value("rain_alpha", 0.45 * ease(seg(t, 1.0, 2.5)))
        fx["curtains"].update(start + t)
    elif key == "line":
        e = fx["edge"].data
        e.bevel_factor_mapping_end = "SPLINE"
        e.bevel_factor_end = ease(seg(t, 0.3, 4.8))
        set_value("veil_alpha", 0.6 * ease(seg(t, 5.0, 7.0)))
    elif key == "end":
        set_value("realcloud_alpha", 1.0)
    look(fx["cam"], fx["ter"], keyed(S["cam"], t), S.get("aim_dz", 0.0))


def pins_at(key: str, fx: dict) -> dict:
    out = {}
    for p in PINS.get(key, []):
        P = F["places"][p]
        v = world_to_camera_view(fx["sc"], fx["cam"], fx["ter"].point(P["lon"], P["lat"], 0.0))
        out[p] = [round(v.x * 1080, 1), round((1 - v.y) * 1920, 1), bool(v.z > 0)]
    return out


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--shot", choices=list(SHOTS), required=True)
    ap.add_argument("--still", type=float, nargs="*", help="render these times (s into the scene) to stills/")
    ap.add_argument("--range", type=int, nargs=2, help="frames [a, b) of the scene")
    ap.add_argument("--samples", type=int, default=32)
    a = ap.parse_args(argv)
    t0 = time.time()
    sc, cam, ter, fx = build(a.shot, a.samples)
    fx["cam"] = cam
    print(f"BUILD {a.shot} {time.time() - t0:.1f} s", flush=True)
    scene = next(s for s in F["scenes"] if s["key"] == a.shot)
    if a.still:
        out = BUILD / "stills"; out.mkdir(parents=True, exist_ok=True)
        for t in a.still:
            t1 = time.time()
            state(a.shot, t, fx)
            sc.render.filepath = str(out / f"{a.shot}_{t:05.2f}.jpg")
            bpy.ops.render.render(write_still=True)
            (out / f"{a.shot}_{t:05.2f}.json").write_text(json.dumps(pins_at(a.shot, fx)))
            print(f"STILL {a.shot} t={t:.2f} {time.time() - t1:.1f} s", flush=True)
        return
    n = round(scene["length"] * FPS)
    lo, hi = a.range or (0, n)
    out = BUILD / "frames" / a.shot
    out.mkdir(parents=True, exist_ok=True)
    for k in range(lo, min(hi, n)):
        jpg = out / f"{k:05d}.jpg"
        if jpg.exists() and (out / f"{k:05d}.json").exists():
            continue
        t1 = time.time()
        state(a.shot, k / FPS, fx)
        sc.render.filepath = str(jpg)
        bpy.ops.render.render(write_still=True)
        (out / f"{k:05d}.json").write_text(json.dumps(pins_at(a.shot, fx)))
        print(f"FRAME {a.shot} {k}/{n} {time.time() - t1:.1f} s", flush=True)


if __name__ == "__main__":
    main()
