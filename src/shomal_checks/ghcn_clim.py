import sys, calendar, numpy as np
from pathlib import Path
D = Path(sys.argv[1])
ST = dict(anzali="IRM00040718", babolsar="IRM00040736", gorgan="IRM00040738", qazvin="IRM00040731", tehran="IR000407540", semnan="IRM00040757")


def prcp(sid):
    out = {}
    for line in (D / f"{sid}.dly").read_text().splitlines():
        if line[17:21] != "PRCP":
            continue
        y, m = int(line[11:15]), int(line[15:17])
        nd = calendar.monthrange(y, m)[1]
        vals = []
        for d in range(nd):
            s = line[21 + 8 * d: 29 + 8 * d]
            v, q = int(s[:5]), s[6]
            vals.append(np.nan if (v == -9999 or q != " ") else v / 10)
        out[(y, m)] = np.array(vals)
    return out


for name, sid in ST.items():
    P = prcp(sid)
    for per in ((1991, 2020), (1981, 2010)):
        mon = np.full((per[1] - per[0] + 1, 12), np.nan)
        for (y, m), v in P.items():
            if per[0] <= y <= per[1] and np.isnan(v).sum() <= 1:
                mon[y - per[0], m - 1] = np.nansum(v)
        n = np.isfinite(mon).sum(0)
        clim = np.nanmean(mon, 0)
        full_years = np.isfinite(mon).all(1)
        ann_full = mon[full_years].sum(1)
        mean_full = ann_full.mean() if len(ann_full) else float("nan")
        print(f"{name:8s} {per}: months valid {n.min()}-{n.max()} of {per[1] - per[0] + 1}; sum of monthly means {clim.sum():6.0f} mm;"
              f" complete years {full_years.sum():2d}, their mean {mean_full:6.0f}")
        if per == (1991, 2020):
            print("          monthly:", " ".join(f"{c:5.0f}" for c in clim), " wettest:", calendar.month_abbr[int(np.nanargmax(clim)) + 1])
