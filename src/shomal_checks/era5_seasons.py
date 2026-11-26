"""Scenes 2 and 5 (advisor, 26 Nov 2026): over the southern Caspian, month by month (ERA5 monthly means 1991-2020): is the
sea warmer than the air (SST - t2m > 0) and most so in autumn? Which way do the wind and the vertically integrated water
vapour flux point? And ERA5's rain against the WMO 1991-2020 station normals. python -I src/shomal_checks/era5_seasons.py"""
import math
from pathlib import Path
import numpy as np
import xarray as xr

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "data" / "shomal" / "era5" / "single_monthly_1991_2020"          # src/get_shomal.py unpacks the CDS zip here
ds = xr.merge([xr.open_dataset(f).drop_vars(["number", "expver"], errors="ignore") for f in sorted(D.glob("*.nc"))], compat="override")
t = [d for d in ds["sst"].dims if d not in ("latitude", "longitude")][0]
mon = ds[t].dt.month
clim = ds.groupby(mon).mean(t)
# the southern Caspian's open water, off Gilan and Mazandaran
box = dict(latitude=slice(38.25, 36.9), longitude=slice(49.75, 53.25))
sea = clim.sel(**box)
ok = np.isfinite(sea["sst"].isel(month=0))
def m(v): return sea[v].where(ok).mean(("latitude", "longitude"))
sst, t2 = m("sst") - 273.15, m("t2m") - 273.15
u, v = m("u10"), m("v10")
fu, fv = m("viwve"), m("viwvn")
names = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
print("month  SST   t2m   SST-t2m   wind from (deg, m/s)   vapour flux to (deg, kg/m/s)")
for i in range(12):
    wd = (math.degrees(math.atan2(-float(u[i]), -float(v[i]))) % 360)
    fd = (math.degrees(math.atan2(float(fu[i]), float(fv[i]))) % 360)
    print(f"{names[i]}  {float(sst[i]):5.1f} {float(t2[i]):5.1f}   {float(sst[i] - t2[i]):+5.2f}      {wd:5.0f} {math.hypot(float(u[i]), float(v[i])):4.1f}"
          f"            {fd:5.0f} {math.hypot(float(fu[i]), float(fv[i])):6.1f}")
d = (sst - t2).values
print("SST - t2m largest in", names[int(np.argmax(d))], f"({d.max():+.2f}); smallest in", names[int(np.argmin(d))], f"({d.min():+.2f})")
print("seasons: SON", f"{d[8:11].mean():+.2f}", " DJF", f"{d[[11, 0, 1]].mean():+.2f}", " MAM", f"{d[2:5].mean():+.2f}", " JJA", f"{d[5:8].mean():+.2f}")

# ERA5 rain at the stations (mm/yr: tp is m per day in monthly means)
tp = clim["tp"] * 1000 * np.array([31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])[:, None, None]
ann = tp.sum("month")
WMO = dict(anzali=(37.480, 49.458, 1713.8), rasht=(37.323, 49.624, 1382.7), ramsar=(36.904, 50.683, 1238.4), nowshahr=(36.661, 51.467, 1325.1),
           babolsar=(36.699, 52.642, 909.3), gorgan=(36.905, 54.414, 516.2), qazvin=(36.262, 50.061, 319.3), tehran=(35.693, 51.309, 239.1),
           semnan=(35.588, 53.421, 137.1), shahrud=(36.381, 54.930, 156.4))
print("\nERA5 rain at the stations' cells (1991-2020) against WMO 1991-2020")
for k, (la, lo, p) in WMO.items():
    a = float(ann.sel(latitude=la, longitude=lo, method="nearest"))
    print(f"{k:9s} WMO {p:7.1f}  ERA5 {a:7.1f}  ratio {a / p:4.2f}")
