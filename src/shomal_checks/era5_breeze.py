import math, sys
import numpy as np
import xarray as xr
ds = xr.open_dataset(sys.argv[1])
print(ds)
t = [d for d in ds["u10"].dims if d not in ("latitude", "longitude")][0]
u, v = ds["u10"], ds["v10"]
hours = ds[t].dt.hour
U = u.groupby(hours).mean(t); V = v.groupby(hours).mean(t)
ST = dict(ramsar=(36.904, 50.683, 33), nowshahr=(36.661, 51.467, 14), babolsar=(36.699, 52.642, 347), rasht=(37.323, 49.624, 6), sari=(36.636, 53.194, 345),
          anzali=(37.480, 49.458, 10))
for k, (la, lo, onfrom) in ST.items():
    on = (math.sin(math.radians(onfrom + 180)), math.cos(math.radians(onfrom + 180)))
    uu = U.sel(latitude=la, longitude=lo, method="nearest"); vv = V.sel(latitude=la, longitude=lo, method="nearest")
    comp = uu.values * on[0] + vv.values * on[1]
    hh = U["hour"].values
    loc = (hh + 3.5) % 24
    order = np.argsort(loc)
    print(f"{k:9s} cell {float(uu.latitude):.2f},{float(uu.longitude):.2f}: " + " ".join(f"{loc[i]:4.1f}h{comp[i]:+.1f}" for i in order[::2]))
