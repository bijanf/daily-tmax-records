"""Gate 4: the wind and the air temperature at the coastal stations (ISD-lite) on heavy-rain days at Anzali (GHCN-Daily,
>= 20 mm, September-December 2001-2020), against all September-December days."""
import calendar, gzip, math, sys
from pathlib import Path
import numpy as np

D = Path(sys.argv[1])
# GHCN-Daily Anzali: the day's rain is the 24 h ending at the morning observation; take day d and d-1 both as "the event"
P = {}
for line in (D / "ghcn" / "IRM00040718.dly").read_text().splitlines():
    if line[17:21] != "PRCP":
        continue
    y, m = int(line[11:15]), int(line[15:17])
    for d in range(calendar.monthrange(y, m)[1]):
        s = line[21 + 8 * d: 29 + 8 * d]
        v, q = int(s[:5]), s[6]
        if v != -9999 and q == " ":
            P[(y, m, d + 1)] = v / 10
heavy = sorted(k for k, v in P.items() if v >= 20 and k[1] in (9, 10, 11, 12) and 2001 <= k[0] <= 2020)
known = sorted(k for k in P if k[1] in (9, 10, 11, 12) and 2001 <= k[0] <= 2020)
print(f"Anzali Sep-Dec 2001-2020: {len(known)} days with a value, {len(heavy)} with >= 20 mm")

ST = dict(anzali=("407180", 10), rasht=("407190", 6), ramsar=("407320", 33), noshahr=("407822", 14), babolsar=("407360", 347))
import datetime as dt
for name, (usaf, onfrom) in ST.items():
    rows = []
    for f in sorted(D.glob(f"isd/{usaf}-99999-*.gz")):
        for line in gzip.open(f, "rt"):
            p = line.split()
            rows.append([int(x) for x in p[:9]])
    a = np.array(rows)
    ok = (a[:, 7] != -9999) & (a[:, 8] != -9999) & (a[:, 7] <= 360)
    a = a[ok]
    # the GHCN day (rain to the morning of day d) ~ from 03:00 UTC of d-1 to 03:00 UTC of d: use the hours of d-1 from 06 to 24 UTC
    when = np.array([dt.date(y, m, d) for y, m, d in a[:, :3]])
    hour = a[:, 3]
    ws, wd = a[:, 8] / 10, a[:, 7]
    u = np.where(ws == 0, 0, -ws * np.sin(np.radians(wd))); v = np.where(ws == 0, 0, -ws * np.cos(np.radians(wd)))
    T = np.where(a[:, 4] != -9999, a[:, 4] / 10, np.nan)
    on = (math.sin(math.radians(onfrom + 180)), math.cos(math.radians(onfrom + 180)))  # unit vector blowing onshore
    comp = u * on[0] + v * on[1]
    ev = {dt.date(y, m, d) - dt.timedelta(days=1) for y, m, d in heavy}
    allsd = {dt.date(y, m, d) - dt.timedelta(days=1) for y, m, d in known}
    sel_ev = np.array([w in ev for w in when]) & (hour >= 6)
    sel_all = np.array([w in allsd for w in when]) & (hour >= 6)
    # direction the wind comes FROM, vector mean
    def frm(sel):
        uu, vv = u[sel].mean(), v[sel].mean()
        return (math.degrees(math.atan2(-uu, -vv)) % 360), math.hypot(uu, vv)
    fe, se = frm(sel_ev); fa, sa = frm(sel_all)
    # air temperature: event days against the same calendar days' 2001-2020 mean (a 15-day window)
    doy = np.array([w.timetuple().tm_yday for w in when])
    Tclim = {}
    for dd in range(1, 367):
        k = (np.abs(doy - dd) <= 7) & (hour >= 6)
        Tclim[dd] = np.nanmean(T[k]) if k.any() else np.nan
    Tan = np.array([T[i] - Tclim[doy[i]] for i in np.flatnonzero(sel_ev)])
    # wind from the northern half (any direction from 270 through 0 to 90): share of hours
    north = (v < -0.5)
    print(f"{name:9s} rain days: wind from {fe:3.0f} deg at {se:.1f} m/s (vector mean), onshore {100 * (comp[sel_ev] > 0.5).mean():3.0f} % of hours, "
          f"from the north (v<-0.5) {100 * north[sel_ev].mean():3.0f} %; all days: from {fa:3.0f} at {sa:.1f}, onshore {100 * (comp[sel_all] > 0.5).mean():3.0f} %, "
          f"north {100 * north[sel_all].mean():3.0f} %;  air {np.nanmean(Tan):+.1f} C vs the season's mean")
