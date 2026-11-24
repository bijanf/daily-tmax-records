"""Climatological wind for the streamlines of the renewables reel: monthly means of the wind components from the
Copernicus Climate Data Store (the account's key, read at run time from ~/.cdsapirc; nothing of it is written here).

    era5land   reanalysis-era5-land-monthly-means, 10 m u and v, 0.1 degree (about 9 km), land only
    era5       reanalysis-era5-single-levels-monthly-means, 100 m u and v, 0.25 degree, land and sea
    period     June to September (the summer of the 120-day wind), 1991-2020 (the WMO normal period)
    box        24-40 N, 44-66 E (Iran, the Sistan corridor, the Caspian's southern shore)

The mean of the components is not the mean wind speed (it shrinks where the direction varies): these files give the
direction of the flow for the streamlines, the Global Wind Atlas gives the speed on screen.

    python -I src/get_wind_era5.py era5land
    python -I src/get_wind_era5.py era5
"""

from __future__ import annotations

import pathlib
import re
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "energy" / "era5"
AREA = [40, 44, 24, 66]                                     # N, W, S, E
YEARS = [str(y) for y in range(1991, 2021)]
MONTHS = ["06", "07", "08", "09"]
SETS = dict(
    era5land=("reanalysis-era5-land-monthly-means", ["10m_u_component_of_wind", "10m_v_component_of_wind"], "uv10_land_JJAS_1991_2020.nc"),
    era5=("reanalysis-era5-single-levels-monthly-means", ["100m_u_component_of_wind", "100m_v_component_of_wind"], "uv100_JJAS_1991_2020.nc"),
)


def main() -> None:
    import cdsapi
    key = re.search(r"key:\s*(\S+)", (pathlib.Path.home() / ".cdsapirc").read_text()).group(1)
    c = cdsapi.Client(url="https://cds.climate.copernicus.eu/api", key=key, quiet=True, progress=False)
    OUT.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[1:]:
        ds, var, file = SETS[name]
        dst = OUT / file
        if dst.exists() and dst.stat().st_size > 0:
            print("have", file, flush=True)
            continue
        t0 = time.time()
        req = dict(product_type=["monthly_averaged_reanalysis"], variable=var, year=YEARS, month=MONTHS, time=["00:00"], area=AREA,
                   data_format="netcdf", download_format="unarchived")
        tmp = dst.with_suffix(".part")
        c.retrieve(ds, req, str(tmp))
        tmp.rename(dst)
        print(f"fetched {file} in {time.time() - t0:.0f} s, {dst.stat().st_size / 1e6:.1f} MB", flush=True)


if __name__ == "__main__":
    main()
