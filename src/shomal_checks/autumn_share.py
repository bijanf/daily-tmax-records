"""(a) The share of Anzali's year that falls in the Persian autumn (1 Mehr - 30 Azar = 23 September - 21 December), from
GHCN-Daily's complete years, against the estimate from the WMO 1991-2020 monthly normals with each month split by days
(46.4 %). (b) Where Siahbisheh (IRIMO 40735, 36 15 N 51 18 E, 1855 m) lies against the forest's upper edge.
python -I src/shomal_checks/autumn_share.py"""
import calendar, datetime as dt, json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "data" / "shomal" / "ghcn"
for name, sid in (("anzali", "IRM00040718"), ("babolsar", "IRM00040736"), ("tehran", "IR000407540")):
    days = {}
    for line in (D / f"{sid}.dly").read_text().splitlines():
        if line[17:21] != "PRCP":
            continue
        y, m = int(line[11:15]), int(line[15:17])
        for d in range(calendar.monthrange(y, m)[1]):
            s = line[21 + 8 * d: 29 + 8 * d]
            v, q = int(s[:5]), s[6]
            days[dt.date(y, m, d + 1)] = np.nan if (v == -9999 or q != " ") else v / 10
    # no rain year is gap-free here: the mean rain of each calendar day over every year that has it (1951-2024), then the
    # Persian autumn's days (23 Sep - 21 Dec) against the whole year; 29 Feb folded into 28 Feb
    for per in ((1951, 2024), (1991, 2020)):
        acc, cnt = np.zeros(366), np.zeros(366)
        for d, v in days.items():
            if not (per[0] <= d.year <= per[1]) or np.isnan(v):
                continue
            k = (dt.date(2001, d.month, min(d.day, 28) if d.month == 2 else d.day) - dt.date(2001, 1, 1)).days
            acc[k] += v; cnt[k] += 1
        mean = acc[:365] / np.maximum(cnt[:365], 1)
        a0, a1 = (dt.date(2001, 9, 23) - dt.date(2001, 1, 1)).days, (dt.date(2001, 12, 21) - dt.date(2001, 1, 1)).days
        aut = mean[a0:a1 + 1].sum()
        w0, w1 = (dt.date(2001, 12, 22) - dt.date(2001, 1, 1)).days, (dt.date(2001, 3, 20) - dt.date(2001, 1, 1)).days
        win = mean[w0:].sum() + mean[:w1 + 1].sum()
        print(f"{name:8s} {per}: {int(cnt[:365].min())}-{int(cnt[:365].max())} years a day; year {mean.sum():6.0f} mm; Persian autumn "
              f"{100 * aut / mean.sum():.1f} %, winter {100 * win / mean.sum():.1f} %")

# (b) Siahbisheh against the forest
F = json.loads((ROOT / "outputs" / "onebit" / "shomal" / "film.json").read_text())
T = F["terrains"]["chalus"]
from PIL import Image
fx = np.asarray(Image.open(ROOT / "outputs" / "onebit" / "shomal" / T["fx"]["file"])).astype(float) / 255
W, S, E, N = T["box"]
def at(lat, lon):
    j = int((N - lat) / (N - S) * fx.shape[0]); i = int((lon - W) / (E - W) * fx.shape[1])
    return fx[j, i], fx[max(0, j - 10):j + 11, max(0, i - 10):i + 11, 3].mean()
for la in (36.30, 36.27, 36.25, 36.23, 36.20):
    px, nb = at(la, 51.30)
    print(f"51.30 E, {la:.2f} N: forest {px[3]:.2f} (2 km around {nb:.2f}), rain belt {px[2]:.2f}, cloud belt {px[1]:.2f}")
pts = np.fromfile(ROOT / "outputs" / "onebit" / "shomal" / T["edge"]["file"], np.float32).reshape(-1, 2)
near = pts[np.abs(pts[:, 0] - 51.30) < 0.01]
print("forest's upper edge near 51.30 E at latitudes:", np.round(np.sort(near[:, 1]), 3))
