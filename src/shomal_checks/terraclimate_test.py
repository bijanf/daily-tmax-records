import sys, time
import numpy as np
import xarray as xr
URLS = ["http://thredds.northwestknowledge.net:8080/thredds/dodsC/TERRACLIMATE_ALL/summaries/TerraClimate19912020_ppt.nc",
        "https://thredds.northwestknowledge.net/thredds/dodsC/TERRACLIMATE_ALL/summaries/TerraClimate19912020_ppt.nc"]
WMO = dict(anzali=(37.480, 49.458, 1713.8), rasht=(37.323, 49.624, 1382.7), ramsar=(36.904, 50.683, 1238.4), nowshahr=(36.661, 51.467, 1325.1),
           babolsar=(36.699, 52.642, 909.3), gharakhil=(36.454, 52.772, 722.7), gorgan=(36.905, 54.414, 516.2), qazvin=(36.262, 50.061, 319.3),
           tehran=(35.693, 51.309, 239.1), semnan=(35.588, 53.421, 137.1), shahrud=(36.381, 54.930, 156.4))
IRIMO = dict(manjil=(36.733, 49.417, 221.4), siahbisheh=(36.25, 51.30, 534.6), kiasar=(36.233, 53.533, 480.2), firuzkuh=(35.917, 52.833, 297.6),
             shomal_tehran=(35.80, 51.483, 439.6), abali=(35.75, 51.883, 532.4))
for url in URLS:
    try:
        t0 = time.time()
        ds = xr.open_dataset(url)
        print(ds)
        p = ds["ppt"].sel(lat=slice(39.0, 34.8), lon=slice(48.3, 56.8)).load()
        print("read", p.shape, f"{time.time() - t0:.0f} s")
        break
    except Exception as e:
        print("failed", url, e)
else:
    sys.exit(1)
ann = p.sum("time") if "time" in p.dims and p.sizes["time"] == 12 else p
for k, (la, lo, v) in (WMO | IRIMO).items():
    a = float(ann.sel(lat=la, lon=lo, method="nearest"))
    print(f"{k:14s} station {v:7.1f}  TerraClimate {a:7.1f}  ratio {a / v:5.2f}")
np.savez_compressed(sys.argv[1], lat=ann.lat.values, lon=ann.lon.values, year=ann.values.astype(np.float32),
                    months=p.values.astype(np.float32) if p.sizes.get("time", 0) == 12 else np.zeros(1))
