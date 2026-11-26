"""Gates 2 and 5: CHELSA rain against the WMO 1991-2020 (and 1981-2010) station normals; the ridge, the forest's southern edge
and isohyets on one map; north-south profiles of height, rain and tree cover."""
import sys
from pathlib import Path
import numpy as np
import xarray as xr
from scipy import ndimage
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

D = Path(sys.argv[1]); OUT = Path(sys.argv[2])
# WMO 1991-2020 (Iran's submission, NCEI 0253808 v6.6) and 1981-2010; name: (lat, lon, height, 9120, 8110)
WMO = dict(anzali=(37.480, 49.458, -23.6, 1713.8, 1695.5), rasht=(37.323, 49.624, -8.6, 1382.7, 1326.3),
           ramsar=(36.904, 50.683, -20, 1238.4, 1178.9), nowshahr=(36.661, 51.467, -20.9, 1325.1, 1261.8),
           babolsar=(36.699, 52.642, -21.0, 909.3, 911.0), gharakhil=(36.454, 52.772, 14.7, 722.7, np.nan),
           gorgan=(36.905, 54.414, 0, 516.2, 520.8), qazvin=(36.262, 50.061, 1279.1, 319.3, 321.5),
           tehran=(35.693, 51.309, 1191, 239.1, 238.0), semnan=(35.588, 53.421, 1127, 137.1, 143.7),
           shahrud=(36.381, 54.930, 1325.2, 156.4, 153.1))
# IRIMO FORM 25 2002-2010 means (research Table 1d) for the mountain stations
IRIMO = dict(manjil=(36.733, 49.417, 338.3, 221.4), siahbisheh=(36.25, 51.30, 1855.4, 534.6), kiasar=(36.233, 53.533, 1294.3, 480.2),
             firuzkuh=(35.917, 52.833, 1975.6, 297.6), shomal_tehran=(35.80, 51.483, 1549.1, 439.6), abali=(35.75, 51.883, 2465.2, 532.4))

c = np.load(D / "chelsa" / "chelsa_pr_1981_2010.npz")
CLA, CLO, CP = c["lat"], c["lon"], c["year"]
def chelsa_at(lat, lon, r=0):
    j, i = int(np.argmin(np.abs(CLA - lat))), int(np.argmin(np.abs(CLO - lon)))
    return float(CP[j - r:j + r + 1, i - r:i + r + 1].mean())
print("station        WMO9120  WMO8110  CHELSA(cell) CHELSA(3x3)  ratio vs 8110")
for k, (la, lo, h, p9, p8) in WMO.items():
    a, b = chelsa_at(la, lo), chelsa_at(la, lo, 1)
    ref = p8 if np.isfinite(p8) else p9
    print(f"{k:12s} {p9:8.1f} {p8:8.1f} {a:10.0f} {b:10.0f}   {a / ref:5.2f}")
for k, (la, lo, h, p) in IRIMO.items():
    a, b = chelsa_at(la, lo), chelsa_at(la, lo, 1)
    print(f"{k:12s} IRIMO 2002-10 {p:7.1f} (h {h:.0f} m)  CHELSA {a:6.0f} {b:6.0f}  ratio {a / p:5.2f}")

# relief, land, forest on one grid (the CHELSA 30" grid)
dem = xr.open_dataset(D / "terrain" / "dem_15s.nc")["z"]
land = xr.open_dataset(D / "terrain" / "land_15s.nc")["z"]
Z = dem.interp(lat=xr.DataArray(CLA, dims="y"), lon=xr.DataArray(CLO, dims="x")).values
L = land.interp(lat=xr.DataArray(CLA, dims="y"), lon=xr.DataArray(CLO, dims="x"), method="nearest").values > 0.5
wc = np.load(D / "worldcover" / "worldcover_100m.npz")
WLA, WLO, CLS = wc["lat"], wc["lon"], wc["cls"]
# tree fraction in each 30" cell (about 9 x 9 WorldCover cells of 100 m)
fy, fx = len(WLA) / len(CLA), len(WLO) / len(CLO)
tree = (CLS == 10).astype(np.float32)
jj = np.clip(((WLA[:, None] * 0 + np.arange(len(WLA))[:, None]) / fy).astype(int), 0, len(CLA) - 1)[:, 0]
ii = np.clip((np.arange(len(WLO)) / fx).astype(int), 0, len(CLO) - 1)
T = np.zeros((len(CLA), len(CLO))); N = np.zeros_like(T)
np.add.at(T, (jj[:, None], ii[None, :]), tree); np.add.at(N, (jj[:, None], ii[None, :]), 1)
TF = T / np.maximum(N, 1)
np.savez_compressed(OUT / "grid30s.npz", lat=CLA, lon=CLO, z=Z.astype(np.float32), land=L, tree=TF.astype(np.float32), rain=CP)

# per longitude column: ridge (max of 4-km-smoothed height between the coast and 75 km south of it), forest's south edge, isohyets
Zs = ndimage.gaussian_filter(np.where(np.isfinite(Z), Z, 0), 4)
TFs = ndimage.gaussian_filter(TF, 2.5)
Ps = ndimage.gaussian_filter(CP, 1.5)
rows = []
for i, lo in enumerate(CLO):
    col_land = L[:, i]
    js = np.flatnonzero(col_land & (CLA > 35.4))
    if not len(js):
        continue
    # the coast: the southern shore = first land cell south of the sea in this column
    sea = np.flatnonzero(~col_land & (CLA > 36.0))
    if not len(sea):
        continue
    jc = sea.max() + 1                                   # first land row south of the southernmost sea cell
    band = np.arange(jc, min(len(CLA), jc + int(75 / 0.926)))
    jr = band[np.argmax(Zs[band, i])]
    # forest's south edge: southernmost row (from the coast to 30 km past the ridge) where smoothed tree fraction > 0.2
    srch = np.arange(jc, min(len(CLA), jr + int(30 / 0.926)))
    f = srch[TFs[srch, i] > 0.2]
    jf = f.max() if len(f) else -1
    p500 = srch[Ps[srch, i] > 500]; p300 = np.arange(jc, min(len(CLA), jr + 60))[Ps[np.arange(jc, min(len(CLA), jr + 60)), i] > 300]
    jmax = band[np.argmax(Ps[band, i])]
    rows.append((lo, CLA[jc], CLA[jr], Zs[jr, i], CLA[jf] if jf >= 0 else np.nan, CLA[p500.max()] if len(p500) else np.nan,
                 CLA[p300.max()] if len(p300) else np.nan, CLA[jmax], Ps[jc, i], Ps[jmax, i], Z[jmax, i]))
R = np.array(rows)
np.save(OUT / "lines.npy", R)
km = lambda dlat: dlat * 110.574
print("\nlon   coast  ridge(h)        forestS (km vs ridge)  500mm (km)  300mm (km)  rain max at (km from coast, h, mm)  coast mm")
for r in R[::40]:
    lo, lc, lr, hr, lf, l5, l3, lm, pc, pm, hm = r
    print(f"{lo:5.2f} {lc:6.2f} {lr:6.2f}({hr:4.0f}) {lf:6.2f} ({km(lr - lf):+5.0f})       {km(lr - l5):+5.0f}       {km(lr - l3):+5.0f}"
          f"        {km(lc - lm):5.0f} km, {hm:5.0f} m, {pm:5.0f}          {pc:5.0f}")

# the map
fig, ax = plt.subplots(figsize=(17, 8.5), dpi=110)
ax.imshow(np.where(L, CP, np.nan), extent=[CLO[0], CLO[-1], CLA[-1], CLA[0]], cmap="Blues", vmin=0, vmax=1500, interpolation="nearest")
ax.contour(CLO, CLA, np.where(L, TFs, 0), levels=[0.2], colors="green", linewidths=1.2)
ax.contour(CLO, CLA, np.where(L, Ps, 0), levels=[300, 500], colors=["orange", "purple"], linewidths=1.0)
ax.contour(CLO, CLA, L.astype(float), levels=[0.5], colors="k", linewidths=0.6)
ax.plot(R[:, 0], R[:, 2], "r-", lw=1.4, label="ridge (max height, 4 km smooth)")
for k, (la, lo, *_x) in WMO.items():
    ax.plot(lo, la, "k^", ms=5); ax.text(lo + 0.03, la + 0.03, k, fontsize=7)
for k, (la, lo, *_x) in IRIMO.items():
    ax.plot(lo, la, "mv", ms=5); ax.text(lo + 0.03, la - 0.08, k, fontsize=7, color="m")
ax.set_xlim(48.3, 56.8); ax.set_ylim(34.8, 39.0); ax.set_aspect(1 / np.cos(np.radians(37)))
ax.set_title("CHELSA annual rain (blue, 0-1500 mm), forest edge tree>20% (green), 300/500 mm (orange/purple), ridge (red)")
fig.savefig(OUT / "gate2_map.png", bbox_inches="tight")

# profiles along three transects
fig, axs = plt.subplots(3, 1, figsize=(12, 11), dpi=100)
for ax, lo0, name in zip(axs, (49.62, 51.40, 53.20), ("west: Rasht-Manjil (49.62 E)", "central: Nowshahr-Chalus road (51.40 E)", "east: Sari-Kiasar-Semnan (53.20 E)")):
    i = int(np.argmin(np.abs(CLO - lo0)))
    sel = (CLA > 35.3) & (CLA < 37.6)
    ax2 = ax.twinx()
    ax.fill_between(CLA[sel], 0, np.where(np.isfinite(Z[sel, i]), Z[sel, i], 0), color="#c9b79c")
    ax.plot(CLA[sel], TF[sel, i] * 4000, "g-", lw=1, label="tree fraction x 4000")
    ax2.plot(CLA[sel], CP[sel, i], "b-", lw=1.6, label="CHELSA mm/yr")
    ax.set_xlim(37.6, 35.3); ax.set_ylabel("m"); ax2.set_ylabel("mm/yr", color="b"); ax.set_title(name)
    ax.legend(loc="upper left", fontsize=8); ax2.legend(loc="upper right", fontsize=8)
fig.tight_layout(); fig.savefig(OUT / "gate2_profiles.png")
print("saved", OUT / "gate2_map.png", OUT / "gate2_profiles.png")
