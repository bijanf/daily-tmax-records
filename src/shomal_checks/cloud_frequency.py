"""How often summer cloud covers each place (MODIS Terra true colour from NASA GIBS, June-September 2017-2022, every third
day, about 1 km): a cloud is a bright, unsaturated pixel (as cloud_vs_forest.py). Then: does the forest's upper edge (src/
shomal3d.py, WorldCover 2021) follow a line of the frequency? Writes data/shomal/gibs/cloudfreq_JJAS_2017_2022.npz.
python -I src/shomal_checks/cloud_frequency.py"""
import datetime as dt, io, json, urllib.request
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "shomal" / "gibs"
W, S, E, N = 48.3, 34.8, 56.8, 39.0
w, h = 850, 420
URL = ("https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?SERVICE=WMS&REQUEST=GetMap&VERSION=1.3.0"
       f"&LAYERS=MODIS_Terra_CorrectedReflectance_TrueColor&STYLES=&FORMAT=image/jpeg&CRS=EPSG:4326&BBOX={S},{W},{N},{E}"
       f"&WIDTH={w}&HEIGHT={h}&TIME=" + "{day}")
dst = OUT / "cloudfreq_JJAS_2017_2022.npz"
if not dst.exists():
    days = [dt.date(y, 6, 1) + dt.timedelta(k) for y in range(2017, 2023) for k in range(0, 122, 3)]
    acc = np.zeros((h, w)); n = np.zeros((h, w)); used = []
    for d in days:
        try:
            req = urllib.request.Request(URL.format(day=d.isoformat()), headers={"User-Agent": "daily-tmax-records/shomal (research reel)"})
            im = np.asarray(Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=120).read())).convert("RGB")).astype(float)
        except Exception as e:  # noqa: BLE001
            print("skip", d, e); continue
        mn, mx = im.min(-1), im.max(-1)
        valid = mx > 8                                          # the swath's gaps are black
        cloud = (np.clip((mn - 150) / 50, 0, 1) * np.clip(1 - (mx - mn - 18) / 30, 0, 1)) > 0.5
        acc += cloud & valid; n += valid; used.append(d.isoformat())
    np.savez_compressed(dst, freq=(acc / np.maximum(n, 1)).astype(np.float32), n=n.astype(np.int16), days=np.array(used))
    print("saved", dst.name, len(used), "days")
z = np.load(dst)
freq = z["freq"]
print("days used:", len(z["days"]))
F = json.loads((ROOT / "outputs" / "onebit" / "shomal" / "film.json").read_text())
T = F["terrains"]["region"]
pts = np.fromfile(ROOT / "outputs" / "onebit" / "shomal" / T["edge"]["file"], np.float32).reshape(-1, 2)
jj = np.clip(((N - pts[:, 1]) / (N - S) * h).astype(int), 0, h - 1)
ii = np.clip(((pts[:, 0] - W) / (E - W) * w).astype(int), 0, w - 1)
fs = ndimage.gaussian_filter(freq, 1.0)
# the frequency just inside (2 km towards the sea) and just outside (5 and 10 km towards the plateau) of the edge:
# the normal of the edge from the forest fraction's gradient
from PIL import Image as I2
fx = np.asarray(I2.open(ROOT / "outputs" / "onebit" / "shomal" / T["fx"]["file"])).astype(float) / 255
belt = ndimage.zoom(ndimage.gaussian_filter(fx[..., 1], 3), (h / fx.shape[0], w / fx.shape[1]), order=1)
gy, gx = np.gradient(belt)
px_km = (N - S) / h * 110.574
def at(k_km):
    nrm = np.hypot(gx[jj, ii], gy[jj, ii]) + 1e-9
    dj, di = gy[jj, ii] / nrm, gx[jj, ii] / nrm                 # towards the belt (the sea side)
    j2 = np.clip(np.round(jj + dj * k_km / px_km).astype(int), 0, h - 1); i2 = np.clip(np.round(ii + di * k_km / px_km).astype(int), 0, w - 1)
    return fs[j2, i2]
for k in (10, 5, 2, 0, -2, -5, -10, -20):
    v = at(k)
    print(f"{k:+3d} km {'(sea side)' if k > 0 else '(plateau side)' if k < 0 else '(the edge)':15s}: summer cloud frequency median {100 * np.median(v):4.1f} %, "
          f"quartiles {100 * np.percentile(v, 25):4.1f}-{100 * np.percentile(v, 75):4.1f} %")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(17, 8.5), dpi=100)
m = ax.imshow(freq, extent=[W, E, S, N], cmap="Blues_r", vmin=0, vmax=0.6)
o = 0
for n_ in T["edge"]["counts"]:
    ax.plot(pts[o:o + n_, 0], pts[o:o + n_, 1], color="gold", lw=1.2); o += n_
ax.set_aspect(1 / np.cos(np.radians(37))); plt.colorbar(m, ax=ax, shrink=0.7, label="share of summer days with cloud (MODIS Terra, morning)")
ax.set_title("Summer cloud frequency, June-September 2017-2022 (every third day), and the forest's upper edge (gold)")
fig.savefig(ROOT / "outputs" / "onebit" / "shomal" / "checks" / "cloudfreq_vs_forest.png", bbox_inches="tight")
print("saved the figure")
