"""Look test, step 2: Damavand in Blender (Cycles, CPU). 1 unit = 1 km, origin at the summit, x east, y north.

    pip install bpy            # Blender 5.3 as a Python module; no GPU needed (about 3 minutes a frame on 4 CPU cores)
    LOOK="AgX - High Contrast" HAZE=180 HS=1.35 MIST=48 SUNEL=9 DIST=37 CAMH=5.8 LENS=50 AIM=2.3 \
        python src/peaks_blender.py data/peaks outputs/onebit/peaks/damavand_look_test.png 100 96     # the frame of 8 Dec 2026
    python src/peaks_blender.py DATA OUT.png [scale% samples]   # env: AZ DIST CAMH AIM LENS SUNAZ SUNEL EXAG HAZE MIST EXPO
    FRAMES=75 AZ2=53 DIST2=33 CAMH2=5.4 ... python src/peaks_blender.py DATA FOLDER 50 20   # a camera move, frame by frame
"""
import math
import os
import sys
import time
from pathlib import Path

import bpy
import numpy as np

DATA, OUT = Path(sys.argv[1]), sys.argv[2]
SCALE = int(sys.argv[3]) if len(sys.argv) > 3 else 50
SAMPLES = int(sys.argv[4]) if len(sys.argv) > 4 else 24
E = lambda k, d: float(os.environ.get(k, d))
SUMMIT = (600_010.0, 3_979_526.0)
EXAG = E("EXAG", 1.15)
AZ, DIST, CAMH, AIM, LENS = E("AZ", 65), E("DIST", 27), E("CAMH", 4.3), E("AIM", 4.0), E("LENS", 32)
SUNAZ, SUNEL = E("SUNAZ", 150), E("SUNEL", 18)
HAZE, EXPO = E("HAZE", 55), E("EXPO", 0)
t0 = time.time()

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def terrain(name, drop_inside=None):
    h = np.load(DATA / f"{name}_dem.npy").astype(np.float64)
    w, e, s, n, cell = np.load(DATA / f"{name}_box.npy")
    ny, nx = h.shape
    x = (w + cell * np.arange(nx) - SUMMIT[0]) / 1000.0
    y = (n - cell * np.arange(ny) - SUMMIT[1]) / 1000.0
    X, Y = np.meshgrid(x, y)
    Z = h / 1000.0 * EXAG
    if drop_inside is not None:                       # the coarse sheet goes under the fine patch
        fw, fe, fs, fn = [(v - o) / 1000.0 for v, o in zip(drop_inside, (SUMMIT[0], SUMMIT[0], SUMMIT[1], SUMMIT[1]))]
        m = 0.6
        Z = Z - 0.08 * ((X > fw + m) & (X < fe - m) & (Y > fs + m) & (Y < fn + 5))
    co = np.stack([X, Y, Z], axis=-1).reshape(-1, 3).astype(np.float32)
    i = np.arange(ny * nx, dtype=np.int32).reshape(ny, nx)
    quads = np.stack([i[1:, :-1], i[1:, 1:], i[:-1, 1:], i[:-1, :-1]], axis=-1).reshape(-1, 4)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(co))
    me.vertices.foreach_set("co", co.ravel())
    me.loops.add(quads.size)
    me.loops.foreach_set("vertex_index", quads.ravel())
    me.polygons.add(len(quads))
    me.polygons.foreach_set("loop_start", np.arange(0, quads.size, 4, dtype=np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(quads), bool))
    me.update(calc_edges=True)
    uv = me.uv_layers.new(name="uv")
    u = (co[:, 0] - (w - cell / 2 - SUMMIT[0]) / 1000.0) / ((e - w + cell) / 1000.0)
    v = (co[:, 1] - (s - cell / 2 - SUMMIT[1]) / 1000.0) / ((n - s + cell) / 1000.0)
    uvs = np.stack([u, v], axis=-1)[quads.ravel()].astype(np.float32)
    uv.data.foreach_set("uv", uvs.ravel())
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    ob.data.materials.append(material(name))
    return (w, e, s, n), h


def material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N = nt.nodes.new
    out, bsdf, tex = N("ShaderNodeOutputMaterial"), N("ShaderNodeBsdfPrincipled"), N("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(DATA / f"{name}_ground.jpg"))
    tex.extension = "EXTEND"
    tex.interpolation = "Cubic"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    lum, ramp = N("ShaderNodeRGBToBW"), N("ShaderNodeMapRange")          # snow is smoother than rock
    nt.links.new(tex.outputs["Color"], lum.inputs["Color"])
    ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = 0.45, 0.8
    ramp.inputs["To Min"].default_value, ramp.inputs["To Max"].default_value = 0.95, 0.5
    nt.links.new(lum.outputs["Val"], ramp.inputs["Value"])
    nt.links.new(ramp.outputs["Result"], bsdf.inputs["Roughness"])
    # the air between: a mix towards the horizon's colour that grows with the distance from the camera
    cam, mth, emi, mix = N("ShaderNodeCameraData"), N("ShaderNodeMath"), N("ShaderNodeEmission"), N("ShaderNodeMixShader")
    mth.operation = "DIVIDE"
    nt.links.new(cam.outputs["View Distance"], mth.inputs[0])
    mth.inputs[1].default_value = HAZE
    # valley mist: more air in the way where the ground is low
    geo, sep, low = N("ShaderNodeNewGeometry"), N("ShaderNodeSeparateXYZ"), N("ShaderNodeMapRange")
    nt.links.new(geo.outputs["Position"], sep.inputs[0]); nt.links.new(sep.outputs["Z"], low.inputs["Value"])
    low.inputs["From Min"].default_value, low.inputs["From Max"].default_value = MIST_LO * EXAG, MIST_HI * EXAG
    low.inputs["To Min"].default_value, low.inputs["To Max"].default_value = 1.0, 0.0
    vd = N("ShaderNodeMath"); vd.operation = "DIVIDE"; vd.inputs[1].default_value = MIST
    nt.links.new(cam.outputs["View Distance"], vd.inputs[0])
    vm = N("ShaderNodeMath"); vm.operation = "MULTIPLY"
    nt.links.new(vd.outputs[0], vm.inputs[0]); nt.links.new(low.outputs["Result"], vm.inputs[1])
    tau = N("ShaderNodeMath"); tau.operation = "ADD"
    nt.links.new(mth.outputs[0], tau.inputs[0]); nt.links.new(vm.outputs[0], tau.inputs[1])
    ex = N("ShaderNodeMath"); ex.operation = "POWER"; ex.inputs[0].default_value = math.e
    neg = N("ShaderNodeMath"); neg.operation = "MULTIPLY"; neg.inputs[1].default_value = -1.0
    one = N("ShaderNodeMath"); one.operation = "SUBTRACT"; one.inputs[0].default_value = 1.0
    nt.links.new(tau.outputs[0], neg.inputs[0]); nt.links.new(neg.outputs[0], ex.inputs[1]); nt.links.new(ex.outputs[0], one.inputs[1])
    emi.inputs["Color"].default_value = (*HAZE_RGB, 1.0)
    emi.inputs["Strength"].default_value = HAZE_STRENGTH
    nt.links.new(one.outputs[0], mix.inputs["Fac"])
    nt.links.new(bsdf.outputs[0], mix.inputs[1]); nt.links.new(emi.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m


HAZE_RGB = (E("HR", 0.62), E("HG", 0.72), E("HB", 0.90))
HAZE_STRENGTH = E("HS", 2.2)
MIST, MIST_LO, MIST_HI = E("MIST", 40), E("MISTLO", 1.5), E("MISTHI", 2.7)

fine_box = [float(v) for v in np.load(DATA / "fine_box.npy")[:4]]
terrain("coarse", drop_inside=fine_box)
terrain("fine")

# sky and sun
world = bpy.data.worlds.new("sky")
sc.world = world
world.use_nodes = True
wn = world.node_tree
wn.nodes.clear()
sky, bg, wo = wn.nodes.new("ShaderNodeTexSky"), wn.nodes.new("ShaderNodeBackground"), wn.nodes.new("ShaderNodeOutputWorld")
sky.sky_type = "MULTIPLE_SCATTERING"
sky.sun_elevation = math.radians(SUNEL)
sky.sun_rotation = math.radians(SUNAZ)                 # clockwise from north (y)
for k, v in dict(altitude=2500.0, air_density=1.0, aerosol_density=E("AERO", 1.2), ozone_density=1.0, sun_intensity=1.0, sun_size=math.radians(0.545)).items():
    if hasattr(sky, k):
        setattr(sky, k, v)
bg.inputs["Strength"].default_value = E("SKY", 0.12)
wn.links.new(sky.outputs[0], bg.inputs["Color"]); wn.links.new(bg.outputs[0], wo.inputs["Surface"])

# camera
a = math.radians(AZ)
cam_d = bpy.data.cameras.new("cam")
cam_d.lens, cam_d.sensor_width, cam_d.clip_start, cam_d.clip_end = LENS, 36.0, 0.05, 2000.0
cam = bpy.data.objects.new("cam", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
cam.location = (DIST * math.sin(a), DIST * math.cos(a), CAMH * EXAG)
aim = bpy.data.objects.new("aim", None)
aim.location = (E("AIMX", 0), E("AIMY", 0), AIM * EXAG)
sc.collection.objects.link(aim)
tr = cam.constraints.new("TRACK_TO")
tr.target, tr.track_axis, tr.up_axis = aim, "TRACK_NEGATIVE_Z", "UP_Y"

# render
sc.render.engine = "CYCLES"
c = sc.cycles
c.device = "CPU"
c.samples = SAMPLES
c.use_adaptive_sampling = True
c.adaptive_threshold = 0.02
c.max_bounces, c.diffuse_bounces, c.glossy_bounces = 4, 3, 2
try:
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
except Exception as err:
    c.use_denoising = False
    print("no denoiser:", err)
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, SCALE
sc.render.threads_mode = "AUTO"
sc.render.image_settings.file_format = "PNG"
sc.render.filepath = OUT
vs = sc.view_settings
vs.view_transform = "AgX"
for look in (os.environ.get("LOOK", "AgX - Medium High Contrast"), "Medium High Contrast"):
    try:
        vs.look = look
        break
    except Exception:
        pass
vs.exposure = EXPO
print(f"BUILD {time.time() - t0:.0f} s, look={vs.look}, denoise={c.use_denoising}")
FRAMES = int(E("FRAMES", 1))
if FRAMES <= 1:
    bpy.ops.render.render(write_still=True)
else:                                   # a straight camera move from (AZ, DIST, CAMH) to (AZ2, DIST2, CAMH2): OUT is a folder
    sc.render.use_persistent_data = True
    az2, dist2, camh2 = E("AZ2", AZ), E("DIST2", DIST), E("CAMH2", CAMH)
    Path(OUT).mkdir(parents=True, exist_ok=True)
    for k in range(FRAMES):
        f = Path(OUT) / f"{k:05d}.png"
        if f.exists():
            continue
        u = k / (FRAMES - 1)
        a = math.radians(AZ + (az2 - AZ) * u)
        d = DIST + (dist2 - DIST) * u
        cam.location = (d * math.sin(a), d * math.cos(a), (CAMH + (camh2 - CAMH) * u) * EXAG)
        sc.render.filepath = str(f)
        bpy.ops.render.render(write_still=True)
        print(f"FRAME {k + 1}/{FRAMES} {time.time() - t0:.0f} s", flush=True)
print(f"DONE {time.time() - t0:.0f} s -> {OUT}")
