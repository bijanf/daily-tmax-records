"""The 3D of the Caspian rain reel (shomal_fa), rendered by Blender (4.5 LTS, EEVEE on the GPU; open source, GPL): the owner
asked on 26 Nov 2026 for "the best cutting edge movie one could create with open source data and software". Everything
drawn here comes from outputs/onebit/shomal/film.json and the terrain packs that src/shomal3d.py writes (relief, the EOX
picture, the masks of water, cloud belt, rain belt and forest, the forest's upper edge). Units are kilometres; x east,
y north, z up; heights are multiplied by the shot's VE (stated in the first comment) and the Earth's curvature is kept.

What is measured and what is drawn:
    terrain, picture, water, forest edge     measured (SRTM/GMT, EOX Sentinel-2 2016, GSHHG, ESA WorldCover 2021)
    sun and sky                              a physical sky model (Nishita), not a measurement
    clouds, rain, haze                       ILLUSTRATION placed by the belts (where the stations say it rains and
                                             clouds form), declared as such in the first comment

    ~/opt/blender-4.5.17-linux-x64/blender -b --python src/shomal_blender.py -- --look hook      # one still, timed
    ... -- --shot <name> --frames 0 120 --out DIR                                                  # frames of a shot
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
R_EARTH = 6371.0
HAZE = (0.80, 0.80, 0.78)                     # the far air: the Alborz reel's cream-grey horizon


# ── the frame ────────────────────────────────────────────────────────────────────────────────────────────────────────
def setup_scene(samples: int = 32):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE_NEXT"
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, 100
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 94
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "Standard"           # the cream paper and the white cards come out as their hex
    sc.view_settings.look = "None"
    sc.view_settings.exposure = 0.0
    e = sc.eevee
    e.taa_render_samples = samples
    e.use_shadows = True
    e.shadow_ray_count = 2
    e.shadow_step_count = 8
    e.use_volumetric_shadows = False                         # clouds lit through (EEVEE has no multiple scattering)
    e.volumetric_tile_size = "2"
    e.volumetric_samples = 128
    e.volumetric_sample_distribution = 0.85
    e.volumetric_start = 0.5
    e.volumetric_end = 250.0
    e.volumetric_ray_depth = 8
    try:
        e.use_raytracing = False
    except AttributeError:
        pass
    sc.unit_settings.system = "NONE"
    return sc


def world(sc, sun_el: float, sun_az: float, strength: float = 1.0):
    """The Nishita sky (the sun in it at sun_el above the horizon, coming FROM sun_az, degrees from north) and one sun lamp
    pointed the same way."""
    w = bpy.data.worlds.new("sky")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "NISHITA"
    sky.sun_elevation = math.radians(sun_el)
    sky.sun_rotation = math.radians(90.0 - sun_az)          # Blender's sky: 0 = +x (east), counter-clockwise
    sky.altitude = 1000.0
    sky.air_density = 1.0
    sky.dust_density = 2.5
    sky.ozone_density = 1.0
    sky.sun_disc = True
    bg = nt.nodes["Background"]
    bg.inputs["Strength"].default_value = strength
    # the Alborz reel's daylight: #7FA6CF at the top, #A9C1D9, #D9D4C8 at the horizon, cream paper #E9DCC4 below it
    # (the physical sky stays in the tree for reference; the designed one is what the owner approved)
    N = Nodes(nt)
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    N.link(tc.outputs["Generated"], sep.inputs["Vector"])
    ramp = N.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    lin = lambda h: tuple(((int(h[i:i + 2], 16) / 255) / 12.92 if int(h[i:i + 2], 16) / 255 <= 0.04045 else
                           ((int(h[i:i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4) for i in (1, 3, 5)) + (1.0,)
    stops = [(0.0, "#E9DCC4"), (0.47, "#E9DCC4"), (0.505, "#DCD6CB"), (0.56, "#BDCCDA"), (0.68, "#A2BCD6"), (1.0, "#6F98C6")]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], lin(stops[0][1])
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], lin(stops[-1][1])
    for pos, h in stops[1:-1]:
        e = cr.elements.new(pos); e.color = lin(h)
    z01 = N.math("ADD", N.math("MULTIPLY", sep.outputs["Z"], 0.5), 0.5)          # direction's z from -1..1 to 0..1
    N.link(z01, ramp.inputs["Fac"])
    N.link(ramp.outputs["Color"], bg.inputs["Color"])
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sc.collection.objects.link(sun)
    sun.data.energy = 3.2
    sun.data.angle = math.radians(0.6)
    sun.data.color = (1.0, 0.95, 0.88)
    sun.data.volume_factor = 1.6
    # the lamp's -z axis must point from the sun towards the ground
    az, el = math.radians(sun_az), math.radians(sun_el)
    d = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))   # towards the sun
    sun.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    return sky, sun


# ── the terrain ──────────────────────────────────────────────────────────────────────────────────────────────────────
class Terrain:
    def __init__(self, name: str, ve: float, cut_lon: float | None = None, base_km: float = 1.2):
        T = F["terrains"][name]
        self.name, self.T, self.ve = name, T, ve
        H = T["heights_full"]
        self.H = H
        self.W0, self.S0, self.E0, self.N0 = T["box"]
        self.lonc, self.latc = (self.W0 + self.E0) / 2, (self.S0 + self.N0) / 2
        self.kx, self.ky = 111.32 * math.cos(math.radians(self.latc)), 110.574
        z = np.fromfile(BUILD / H["file"], np.float32).reshape(H["ny"], H["nx"])
        self.z_m = z
        self.lon = np.linspace(H["lon0"], H["lon1"], H["nx"])
        self.lat = np.linspace(H["lat0"], H["lat1"], H["ny"])
        self.cut_lon = cut_lon
        self.base_km = base_km

    def xy(self, lon, lat):
        return (np.asarray(lon) - self.lonc) * self.kx, (np.asarray(lat) - self.latc) * self.ky

    def height_m(self, lon, lat):
        i = np.clip(np.round((np.asarray(lon) - self.lon[0]) / (self.lon[-1] - self.lon[0]) * (len(self.lon) - 1)).astype(int), 0, len(self.lon) - 1)
        j = np.clip(np.round((np.asarray(lat) - self.lat[0]) / (self.lat[-1] - self.lat[0]) * (len(self.lat) - 1)).astype(int), 0, len(self.lat) - 1)
        return self.z_m[j, i]

    def zkm(self, lon, lat, above_m=0.0):
        x, y = self.xy(lon, lat)
        return (self.height_m(lon, lat) + above_m) / 1000.0 * self.ve - (x * x + y * y) / (2 * R_EARTH)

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
        Z = self.z_m[:, cols] / 1000.0 * self.ve - (X * X + Y * Y) / (2 * R_EARTH)
        n = X.size
        co = np.c_[X.ravel(), Y.ravel(), Z.ravel()].astype(np.float32)
        m = len(cols)
        idx = np.arange(n).reshape(ny, m)
        a, b, c, d = idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]
        quads = np.stack([a, d, c, b], -1).reshape(-1, 4)          # counter-clockwise seen from above (y north, rows go south)
        me = bpy.data.meshes.new(self.name)
        me.vertices.add(n)
        me.vertices.foreach_set("co", co.ravel())
        nq = len(quads)
        me.loops.add(4 * nq)
        me.loops.foreach_set("vertex_index", quads.ravel().astype(np.int32))
        me.polygons.add(nq)
        me.polygons.foreach_set("loop_start", np.arange(0, 4 * nq, 4, dtype=np.int32))
        uv = me.uv_layers.new(name="UVMap")
        U = (lon[None, :] - self.W0) / (self.E0 - self.W0) + 0 * lat[:, None]
        V = (lat[:, None] - self.S0) / (self.N0 - self.S0) + 0 * lon[None, :]
        uvs = np.c_[U.ravel(), V.ravel()][quads.ravel()].astype(np.float32)
        uv.data.foreach_set("uv", uvs.ravel())
        me.polygons.foreach_set("use_smooth", np.ones(nq, bool))
        me.update()
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        ob.data.materials.append(material)
        self.obj = ob
        if self.cut_lon is not None:
            # a block: the cut (east), the north end (in the sea) and the south end, each a wall down to the base
            self.wall(X[:, -1], Y[:, -1], Z[:, -1], "east")
            self.wall(X[0, :], Y[0, :], Z[0, :], "north")
            self.wall(X[-1, :], Y[-1, :], Z[-1, :], "south")
        return ob

    def wall(self, x, y, ztop, name):
        """A face of the block: the relief's profile down to base_km (times VE) below the sea, earth in soft layers; where
        the face crosses the sea, a band of water over the earth."""
        n = len(y)
        drop = (x * x + y * y) / (2 * R_EARTH)
        base = np.full(n, -self.base_km * self.ve) - drop
        sea = ztop <= (-drop + 1e-4)                                         # the relief is flat at the sea's surface there
        seabed = np.where(sea, -0.22 * self.ve - drop, ztop)
        mats = [earth_material(), water_wall_material()]
        verts, quads, mi = [], [], []
        def strip(top, bot, mask, m):
            k0 = len(verts) // 1
            for i in range(n):
                verts.append((x[i], y[i], top[i])); verts.append((x[i], y[i], bot[i]))
            for i in range(n - 1):
                if mask[i] and mask[i + 1]:
                    a = k0 + 2 * i
                    quads.append((a, a + 2, a + 3, a + 1)); mi.append(m)
        strip(np.where(sea, seabed, ztop), base, np.ones(n, bool), 0)
        strip(ztop, seabed, sea, 1)
        co = np.array(verts, np.float32)
        q = np.array(quads, np.int32)
        me = bpy.data.meshes.new(f"{self.name}_wall_{name}")
        me.vertices.add(len(co))
        me.vertices.foreach_set("co", co.ravel())
        me.loops.add(4 * len(q))
        me.loops.foreach_set("vertex_index", q.ravel())
        me.polygons.add(len(q))
        me.polygons.foreach_set("loop_start", np.arange(0, 4 * len(q), 4, dtype=np.int32))
        me.polygons.foreach_set("material_index", np.array(mi, np.int32))
        me.update()
        ob = bpy.data.objects.new(f"{self.name}_wall_{name}", me)
        bpy.context.scene.collection.objects.link(ob)
        for m in mats:
            ob.data.materials.append(m)
        return ob


def image(path: Path, non_color: bool = False):
    im = bpy.data.images.load(str(path), check_existing=True)
    if non_color:
        im.colorspace_settings.name = "Non-Color"
        im.alpha_mode = "CHANNEL_PACKED"
    return im


class Nodes:
    """A small helper to write node trees in a few lines."""
    def __init__(self, tree):
        self.t = tree
        self.n = tree.nodes
        self.l = tree.links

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


def clock_node(nodes: Nodes):
    """A Value node named 't' (seconds of the film) that the frame loop sets."""
    v = nodes.new("ShaderNodeValue")
    v.name = v.label = "t"
    return v.outputs[0]


def ground_material(ter: Terrain):
    T = ter.T
    mat = bpy.data.materials.new(ter.name + "_ground")
    mat.use_nodes = True
    N = Nodes(mat.node_tree)
    out = N.n["Material Output"]
    N.n.remove(N.n["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord")
    pic = N.new("ShaderNodeTexImage", interpolation="Cubic", extension="EXTEND")
    pic.image = image(BUILD / T["ground_raw"]["file"])
    fx = N.new("ShaderNodeTexImage", interpolation="Linear", extension="EXTEND")
    fx.image = image(BUILD / T["fx"]["file"], non_color=True)
    N.link(tc.outputs["UV"], pic.inputs["Vector"]); N.link(tc.outputs["UV"], fx.inputs["Vector"])
    sep = N.new("ShaderNodeSeparateColor")
    N.link(fx.outputs["Color"], sep.inputs["Color"])
    water = sep.outputs["Red"]
    # land: the picture, slightly richer, rough
    hsv = N.new("ShaderNodeHueSaturation", in_Saturation=1.12, in_Value=1.0)
    N.link(pic.outputs["Color"], hsv.inputs["Color"])
    land = N.new("ShaderNodeBsdfPrincipled", in_Roughness=0.92)
    land.inputs["Specular IOR Level"].default_value = 0.25
    N.link(hsv.outputs["Color"], land.inputs["Base Color"])
    # water: the picture's sea colour, glossy, with ripples that move with t
    t = clock_node(N)
    noise = N.new("ShaderNodeTexNoise", noise_dimensions="4D", in_Scale=900.0, in_Detail=6.0, in_Roughness=0.55)
    N.link(tc.outputs["UV"], noise.inputs["Vector"])
    N.link(N.math("MULTIPLY", t, 0.06), noise.inputs["W"])
    bump = N.new("ShaderNodeBump", in_Strength=0.18, in_Distance=0.02)
    N.link(noise.outputs["Fac"], bump.inputs["Height"])
    sea = N.new("ShaderNodeBsdfPrincipled", in_Roughness=0.10, in_IOR=1.33)
    sea.inputs["Specular IOR Level"].default_value = 0.6
    dark = N.new("ShaderNodeMixRGB", blend_type="MULTIPLY", in_Fac=0.25)
    dark.inputs["Color2"].default_value = (0.55, 0.70, 0.85, 1)
    N.link(pic.outputs["Color"], dark.inputs["Color1"])
    N.link(dark.outputs["Color"], sea.inputs["Base Color"]); N.link(bump.outputs["Normal"], sea.inputs["Normal"])
    mix = N.new("ShaderNodeMixShader")
    N.link(water, mix.inputs["Fac"]); N.link(land.outputs[0], mix.inputs[1]); N.link(sea.outputs[0], mix.inputs[2])
    # the air between the eye and the ground: transmittance exp(-d / L), the rest the haze's own light
    cam = N.new("ShaderNodeCameraData")
    L = N.new("ShaderNodeValue"); L.name = L.label = "haze_km"; L.outputs[0].default_value = 220.0
    tr = N.math("EXPONENT", N.math("DIVIDE", N.math("MULTIPLY", cam.outputs["View Distance"], -1.0), L.outputs[0]))
    fog = N.math("SUBTRACT", 1.0, tr)
    em = N.new("ShaderNodeEmission", in_Strength=1.0)
    em.inputs["Color"].default_value = (*HAZE, 1)
    hz = N.new("ShaderNodeValue"); hz.name = hz.label = "haze_light"; hz.outputs[0].default_value = 1.0
    N.link(hz.outputs[0], em.inputs["Strength"])
    mix2 = N.new("ShaderNodeMixShader")
    N.link(N.math("MULTIPLY", fog, 0.85), mix2.inputs["Fac"]); N.link(mix.outputs[0], mix2.inputs[1]); N.link(em.outputs[0], mix2.inputs[2])
    N.link(mix2.outputs[0], out.inputs["Surface"])
    return mat


def earth_material():
    """The block's faces: warm earth in soft, slightly wavy layers (a drawing, not a geology)."""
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
    # a quiet two-tone earth: lighter under the surface, darker below, a soft grain of noise
    depth = N.new("ShaderNodeMapRange", in_From_Min=-2.4, in_From_Max=6.0, in_To_Min=0.0, in_To_Max=1.0, clamp=True)
    N.link(N.math("ADD", sep.outputs["Z"], N.math("MULTIPLY", noise.outputs["Fac"], 1.2)), depth.inputs["Value"])
    ramp = N.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.0, (0.20, 0.12, 0.07, 1)
    cr.elements[1].position, cr.elements[1].color = 1.0, (0.50, 0.34, 0.20, 1)
    N.link(depth.outputs[0], ramp.inputs["Fac"])
    N.link(ramp.outputs["Color"], p.inputs["Base Color"])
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
def belt_volume(ter: Terrain, kind: str, z0_m: float, z1_m: float, density: float):
    """A box over the terrain filled where the belt says (fx G for cloud, B for rain): cloud as billows of noise thinning
    at the bottom and top of the layer; rain as falling streaks under it. The box follows the cut if there is one."""
    T = ter.T
    W0, S0, E0, N0 = T["box"]
    e = ter.cut_lon if ter.cut_lon is not None else E0
    x0, y0 = ter.xy(W0, S0)
    x1, y1 = ter.xy(e, N0)
    zb, zt = z0_m / 1000 * ter.ve, z1_m / 1000 * ter.ve
    me = bpy.data.meshes.new(kind)
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bm.to_mesh(me); bm.free()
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
    N.link(tc.outputs["Generated"], sep.inputs["Vector"])                  # 0..1 over the box
    # the belt at this x, y: the box spans W0..e, S0..N0, the picture W0..E0, S0..N0
    u = N.math("MULTIPLY", sep.outputs["X"], (e - W0) / (E0 - W0))
    comb = N.new("ShaderNodeCombineXYZ")
    N.link(u, comb.inputs["X"]); N.link(sep.outputs["Y"], comb.inputs["Y"])
    fx = N.new("ShaderNodeTexImage", interpolation="Linear", extension="EXTEND")
    fx.image = image(BUILD / T["fx"]["file"], non_color=True)
    N.link(comb.outputs["Vector"], fx.inputs["Vector"])
    sc = N.new("ShaderNodeSeparateColor")
    N.link(fx.outputs["Color"], sc.inputs["Color"])
    belt = sc.outputs["Green" if kind == "cloud" else "Blue"]
    t = clock_node(N)
    zf = sep.outputs["Z"]
    if kind == "cloud":
        # a sea of clouds: a layer whose top billows (2D noise drifting with t, cells of ~6 km) and whose base is lifted
        # and soft, textured inside by a finer 3D noise. Object coordinates of the unit cube times its scale are km.
        pos = N.new("ShaderNodeTexCoord")
        scl = N.new("ShaderNodeVectorMath", operation="MULTIPLY")
        scl.inputs[1].default_value = tuple(ob.scale)
        N.link(pos.outputs["Object"], scl.inputs[0])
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
        dens = N.math("MULTIPLY", N.math("MULTIPLY", N.math("MULTIPLY", above, below), belt), texture)
        vol = N.new("ShaderNodeVolumePrincipled", in_Anisotropy=0.2)
        vol.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1)
        vol.inputs["Emission Color"].default_value = (0.93, 0.94, 0.97, 1)
        # the light that real clouds scatter many times, as a glow that grows towards the layer's top
        N.link(N.math("MULTIPLY", N.math("MULTIPLY", dens, N.math("ADD", 0.35, zf)), 0.9), vol.inputs["Emission Strength"])
        N.link(N.math("MULTIPLY", dens, density), vol.inputs["Density"])
    else:
        # rain: thin vertical streaks falling with t (x, y fine, z long), grey-blue, only under the cloud
        pos = N.new("ShaderNodeTexCoord")
        scl = N.new("ShaderNodeVectorMath", operation="MULTIPLY")
        scl.inputs[1].default_value = tuple(ob.scale)
        N.link(pos.outputs["Object"], scl.inputs[0])
        cell = N.new("ShaderNodeVectorMath", operation="MULTIPLY")
        cell.inputs[1].default_value = (1 / 0.08, 1 / 0.08, 1 / (0.9 * ter.ve))
        N.link(scl.outputs[0], cell.inputs[0])
        fall = N.new("ShaderNodeVectorMath", operation="ADD")
        N.link(cell.outputs[0], fall.inputs[0])
        dv = N.new("ShaderNodeCombineXYZ")
        N.link(N.math("MULTIPLY", t, 7.0 / (0.9 * ter.ve) * 0.25), dv.inputs["Z"])
        N.link(dv.outputs[0], fall.inputs[1])
        streak = N.new("ShaderNodeTexNoise", noise_dimensions="3D", in_Scale=1.0, in_Detail=2.0, in_Roughness=0.4)
        N.link(fall.outputs[0], streak.inputs["Vector"])
        st = N.new("ShaderNodeMapRange", in_From_Min=0.55, in_From_Max=0.75, in_To_Min=0.0, in_To_Max=1.0, clamp=True)
        N.link(streak.outputs["Fac"], st.inputs["Value"])
        # showers: a slow 2D noise turns whole areas on and off so the rain comes in curtains
        sh = N.new("ShaderNodeTexNoise", noise_dimensions="4D", in_Scale=1.0, in_Detail=2.0)
        shc = N.new("ShaderNodeVectorMath", operation="MULTIPLY")
        shc.inputs[1].default_value = (1 / 9.0, 1 / 9.0, 0.0)
        N.link(scl.outputs[0], shc.inputs[0]); N.link(shc.outputs[0], sh.inputs["Vector"])
        N.link(N.math("MULTIPLY", t, 0.02), sh.inputs["W"])
        cur = N.new("ShaderNodeMapRange", in_From_Min=0.45, in_From_Max=0.62, in_To_Min=0.0, in_To_Max=1.0, clamp=True)
        N.link(sh.outputs["Fac"], cur.inputs["Value"])
        top_fade = N.math("MULTIPLY", N.math("SUBTRACT", 1.0, zf), 1.6, clamp=True)
        dens = N.math("MULTIPLY", N.math("MULTIPLY", N.math("MULTIPLY", st.outputs[0], belt), cur.outputs[0]), top_fade)
        vol = N.new("ShaderNodeVolumePrincipled", in_Anisotropy=0.0)
        vol.inputs["Color"].default_value = (0.62, 0.68, 0.74, 1)
        N.link(N.math("MULTIPLY", dens, density), vol.inputs["Density"])
    N.link(vol.outputs[0], out.inputs["Volume"])
    ob.data.materials.append(mat)
    return ob


def edge_curves(ter: Terrain, colour=(1.0, 0.62, 0.10), width_km: float = 0.25, above_m: float = 60.0, emit: float = 1.2):
    """The forest's upper edge (from src/shomal3d.py) as glowing gold tubes lying on the relief."""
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
            if len(seg) < 2:
                continue
        sp = cu.splines.new("POLY")
        sp.points.add(len(seg) - 1)
        for k, (lo, la) in enumerate(seg):
            p = ter.point(lo, la, above_m)
            sp.points[k].co = (p.x, p.y, p.z, 1.0)
    ob = bpy.data.objects.new("edge", cu)
    bpy.context.scene.collection.objects.link(ob)
    mat = bpy.data.materials.new("edge")
    mat.use_nodes = True
    p = mat.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*colour, 1)
    p.inputs["Emission Color"].default_value = (*colour, 1)
    p.inputs["Emission Strength"].default_value = emit
    ob.data.materials.append(mat)
    return ob


# ── the camera ───────────────────────────────────────────────────────────────────────────────────────────────────────
def camera(sc):
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.sensor_fit = "VERTICAL"
    cam.data.clip_start = 0.02
    cam.data.clip_end = 4000.0
    return cam


def look(cam, ter: Terrain, view):
    """view: lon, lat (the point looked at), distance km, azimuth (degrees from north, towards the camera), elevation
    (degrees), fov (vertical, degrees)."""
    lon, lat, d, az, el, fov = view
    tgt = ter.point(lon, lat)
    A, E = math.radians(az), math.radians(el)
    cam.location = tgt + Vector((d * math.sin(A) * math.cos(E), d * math.cos(A) * math.cos(E), d * math.sin(E)))
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.angle_y = math.radians(fov)


def set_clock(t: float):
    for m in bpy.data.materials:
        if m.node_tree and "t" in m.node_tree.nodes:
            m.node_tree.nodes["t"].outputs[0].default_value = t


def screen(sc, cam, p: Vector):
    v = world_to_camera_view(sc, cam, p)
    return dict(x=round(v.x * 1080, 1), y=round((1 - v.y) * 1920, 1), front=bool(v.z > 0))


# ── the look test ────────────────────────────────────────────────────────────────────────────────────────────────────
LOOKS = dict(
    # the whole south Caspian from the north-west over the sea, looking along the range to the south-east
    hook=dict(terrain="region", ve=3.0, view=(51.6, 36.35, 330.0, 318.0, 24.0, 40.0), sun=(26.0, 160.0), cut=None,
              cloud=(150.0, 2300.0, 6.0), rain=(-20.0, 900.0, 0.0), edge=True, haze=(420.0, 0.55)),
    # the Chalus road cut open, seen from the east-north-east, a little from above
    cutaway=dict(terrain="chalus", ve=2.0, view=(51.33, 36.46, 46.0, 96.0, 12.0, 40.0), sun=(30.0, 140.0), cut=51.33,
                 cloud=(250.0, 2400.0, 3.0), rain=(-20.0, 1000.0, 2.0), edge=True, haze=(900.0, 0.45)),
)


def set_haze(km: float, light: float):
    for m in bpy.data.materials:
        if m.node_tree and "haze_km" in m.node_tree.nodes:
            m.node_tree.nodes["haze_km"].outputs[0].default_value = km
            m.node_tree.nodes["haze_light"].outputs[0].default_value = light


def build_look(name: str, samples: int):
    L = LOOKS[name]
    sc = setup_scene(samples)
    world(sc, *L["sun"])
    ter = Terrain(L["terrain"], L["ve"], cut_lon=L["cut"])
    ter.mesh(ground_material(ter))
    set_haze(*L["haze"])
    if L["cloud"]:
        belt_volume(ter, "cloud", L["cloud"][0], L["cloud"][1], L["cloud"][2])
    if L["rain"] and L["rain"][2] > 0:
        belt_volume(ter, "rain", L["rain"][0], L["rain"][1], L["rain"][2])
    if L["edge"]:
        edge_curves(ter, width_km=0.6 if name == "hook" else 0.12)
    cam = camera(sc)
    look(cam, ter, L["view"])
    return sc, cam, ter


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--look", choices=list(LOOKS))
    ap.add_argument("--t", type=float, default=2.0)
    ap.add_argument("--samples", type=int, default=32)
    ap.add_argument("--out", type=Path, default=BUILD / "look")
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    sc, cam, ter = build_look(a.look, a.samples)
    t1 = time.time()
    set_clock(a.t)
    sc.render.filepath = str(a.out / f"{a.look}.jpg")
    bpy.ops.render.render(write_still=True)
    t2 = time.time()
    set_clock(a.t + 1 / 30)
    sc.render.filepath = str(a.out / f"{a.look}_b.jpg")
    bpy.ops.render.render(write_still=True)
    t3 = time.time()
    print(f"LOOK {a.look}: build {t1 - t0:.1f} s, first frame {t2 - t1:.1f} s, next frame {t3 - t2:.1f} s")


if __name__ == "__main__":
    main()
