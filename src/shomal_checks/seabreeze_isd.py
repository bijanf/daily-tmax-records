"""Gate 3: the sea breeze in station winds (NOAA ISD-lite, 2001-2020), by local hour (IRST = UTC+3:30), projected on each
station's onshore direction (from the nearest sea, GSHHG full shoreline)."""
import gzip, math, sys
from pathlib import Path
import numpy as np
import xarray as xr

D = Path(sys.argv[1])
ST = dict(anzali=("407180", 37.467, 49.467), rasht=("407190", 37.325, 49.606), ramsar=("407320", 36.91, 50.68),
          noshahr=("407822", 36.65, 51.467), babolsar=("407360", 36.717, 52.65), gharakhil=("407370", 36.45, 52.817),
          sari=("407826", 36.636, 53.194), gorgan=("407380", 36.909, 54.401),
          qazvin=("407310", 36.24, 50.047), tehran=("407540", 35.689, 51.313), semnan=("407570", 35.591, 53.495), shahrud=("407390", 36.417, 54.95))
land = xr.open_dataset(D.parent / "terrain" / "land_15s.nc")["z"]
LA, LO = land.lat.values, land.lon.values
W = land.values < 0.5


def onshore(lat, lon, r_km=40):
    """unit vector pointing from the sea towards the station (mean of the vectors from sea cells within r_km)"""
    ky, kx = 110.574, 111.32 * math.cos(math.radians(lat))
    jj = np.abs(LA - lat) < r_km / ky
    ii = np.abs(LO - lon) < r_km / kx
    sub = W[np.ix_(jj, ii)]
    y = (LA[jj][:, None] - lat) * ky + 0 * LO[ii][None, :]
    x = (LO[ii][None, :] - lon) * kx + 0 * LA[jj][:, None]
    r = np.hypot(x, y)
    m = sub & (r < r_km) & (r > 0.5)
    if m.sum() == 0:
        return None, None
    wgt = 1 / r[m] ** 2
    sx, sy = (x[m] * wgt).sum() / wgt.sum(), (y[m] * wgt).sum() / wgt.sum()     # towards the sea
    n = math.hypot(sx, sy)
    return (-sx / n, -sy / n), float(np.sqrt(x[m] ** 2 + y[m] ** 2).min())    # sea -> station; distance to sea


def read(usaf):
    rows = []
    for f in sorted(D.glob(f"{usaf}-99999-*.gz")):
        for line in gzip.open(f, "rt"):
            p = line.split()
            y, m, d, h = map(int, p[:4])
            wd, ws = int(p[7]), int(p[8])
            T, Td = int(p[4]), int(p[5])
            rows.append((y, m, d, h, wd, ws, T, Td))
    return np.array(rows, float)


SEASONS = dict(JJA=(6, 7, 8), SON=(9, 10, 11), DJF=(12, 1, 2), MAM=(3, 4, 5))
for name, (usaf, lat, lon) in ST.items():
    a = read(usaf)
    if not len(a):
        print(name, "no data"); continue
    on, dist = onshore(lat, lon)
    ok = (a[:, 4] != -9999) & (a[:, 5] != -9999) & (a[:, 4] <= 360)
    wd, ws = a[ok, 4], a[ok, 5] / 10
    calm = ws == 0
    u = np.where(calm, 0, -ws * np.sin(np.radians(wd)))         # towards east
    v = np.where(calm, 0, -ws * np.cos(np.radians(wd)))         # towards north
    hloc = (a[ok, 3] + 3.5) % 24
    mon = a[ok, 1]
    hours_avail = np.unique(a[ok, 3]).astype(int)
    print(f"\n{name} ({usaf}) obs {ok.sum()}, UTC hours {list(hours_avail)[:12]}{'...' if len(hours_avail) > 12 else ''}")
    if on is None:
        print("  no sea within 40 km (plateau station)")
        for s, ms in SEASONS.items():
            sel = np.isin(mon, ms)
            line = []
            for hh in (2.5, 5.5, 8.5, 11.5, 14.5, 17.5, 20.5, 23.5):
                k = sel & (np.abs(hloc - hh) < 0.6)
                line.append(f"{hh:4.1f}h: u{u[k].mean():+.1f} v{v[k].mean():+.1f}")
            print(f"  {s}: " + "  ".join(line))
        continue
    az = math.degrees(math.atan2(on[0], on[1])) % 360
    print(f"  onshore = blowing towards {az:.0f} deg (from {(az + 180) % 360:.0f}); nearest sea {dist:.1f} km")
    for s, ms in SEASONS.items():
        sel = np.isin(mon, ms)
        comp = u * on[0] + v * on[1]
        out = []
        for hh in sorted(set(np.round(hloc[sel] * 2) / 2)):
            k = sel & (np.abs(hloc - hh) < 0.01)
            if k.sum() < 200:
                continue
            frac_on = (comp[k] > 0.5).mean()
            out.append((hh, comp[k].mean(), frac_on, k.sum()))
        if not out:
            continue
        txt = "  ".join(f"{hh:4.1f}h {c:+.1f}m/s {100 * f:3.0f}%on" for hh, c, f, n in out)
        print(f"  {s}: {txt}")
