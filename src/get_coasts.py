"""TWO COASTS (coasts_fa, «چرا ساحلِ خلیجِ فارس مثلِ ساحلِ کاسپین باران ندارد؟»): ERA5 over both of Iran's coasts, the Alborz
and the Zagros (24-40 N, 46-60 E), 1991-2020, every month, to test the owner's hypotheses (29 Nov 2026) and one more:

    H1  the sea is much warmer than the air above it in autumn on the Caspian, not on the Persian Gulf
        (sea_surface_temperature minus 2m_temperature by month; temperature at 850 hPa: cold air over warm water)
    H2  the north sits under the westerly jet and its rising air; the Gulf under sinking air
        (u at 250 hPa: the jet; vertical_velocity at 700 and 500 hPa: omega, negative = rising)
    H3  how the moist air meets the mountains: the Alborz stands across the flow off the Caspian; the Zagros runs along the
        Gulf (10 m and 850 hPa wind; the water vapour the air carries, its flux and where it converges)

Same Copernicus Climate Data Store route as src/get_shomal.py (the key from ~/.cdsapirc at run time).

    python -I src/get_coasts.py            # data/coasts/era5/{single_monthly_1991_2020*, levels_monthly_1991_2020.nc}
"""
from __future__ import annotations

import re
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "coasts" / "era5"
AREA = [40.0, 46.0, 24.0, 60.0]                                   # N, W, S, E
YEARS = [str(y) for y in range(1991, 2021)]
MONTHS = [f"{m:02d}" for m in range(1, 13)]
REQ = dict(
    single=("reanalysis-era5-single-levels-monthly-means",
            dict(product_type=["monthly_averaged_reanalysis"],
                 variable=["sea_surface_temperature", "2m_temperature", "total_precipitation", "10m_u_component_of_wind",
                           "10m_v_component_of_wind", "vertical_integral_of_eastward_water_vapour_flux",
                           "vertical_integral_of_northward_water_vapour_flux", "total_column_water_vapour"],
                 year=YEARS, month=MONTHS, time=["00:00"]), "single_monthly_1991_2020.nc"),
    levels=("reanalysis-era5-pressure-levels-monthly-means",
            dict(product_type=["monthly_averaged_reanalysis"],
                 variable=["u_component_of_wind", "v_component_of_wind", "vertical_velocity", "temperature",
                           "specific_humidity"],
                 pressure_level=["1000", "925", "850", "700", "500", "250"],
                 year=YEARS, month=MONTHS, time=["00:00"]), "levels_monthly_1991_2020.nc"),
    # the jet's whole latitude profile (the main box stops at 40 N, which clips the summer and early-autumn core)
    jet=("reanalysis-era5-pressure-levels-monthly-means",
         dict(product_type=["monthly_averaged_reanalysis"], variable=["u_component_of_wind"], pressure_level=["250", "200"],
              year=YEARS, month=MONTHS, time=["00:00"], area=[55.0, 44.0, 20.0, 64.0]), "jet_u_monthly_1991_2020.nc"),
    # the vapour flux on each winter day at 12 UTC (Dec-Feb 1991-2020): the mean flux points east along the Gulf, so the
    # reel's moisture lines come from the days it rained on the Zagros (src/coasts_wetdays.py), not from the mean
    ivt_djf=("reanalysis-era5-single-levels",
             dict(product_type=["reanalysis"], variable=["vertical_integral_of_eastward_water_vapour_flux",
                                                         "vertical_integral_of_northward_water_vapour_flux"],
                  year=YEARS, month=["01", "02", "12"], day=[f"{d:02d}" for d in range(1, 32)], time=["12:00"]),
             "ivt_djf_12utc_1991_2020.nc"),
    # ERA5's own relative humidity: the second method for the RH computed from monthly-mean t and q in coasts_analysis.py
    rh=("reanalysis-era5-pressure-levels-monthly-means",
        dict(product_type=["monthly_averaged_reanalysis"], variable=["relative_humidity"], pressure_level=["700", "500"],
             year=YEARS, month=MONTHS, time=["00:00"]), "rh_monthly_1991_2020.nc"),
)


def main() -> None:
    import cdsapi
    key = re.search(r"key:\s*(\S+)", (Path.home() / ".cdsapirc").read_text()).group(1)
    c = cdsapi.Client(url="https://cds.climate.copernicus.eu/api", key=key, quiet=True, progress=False)
    OUT.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[1:] or list(REQ):
        ds, req, file = REQ[name]
        dst = OUT / file
        if dst.exists() and dst.stat().st_size > 0:
            print("have", file, flush=True)
            continue
        t0 = time.time()
        tmp = dst.with_suffix(".part")
        c.retrieve(ds, dict(area=AREA) | req | dict(data_format="netcdf", download_format="unarchived"), str(tmp))
        tmp.rename(dst)
        print(f"fetched {file} in {time.time() - t0:.0f} s, {dst.stat().st_size / 1e6:.1f} MB", flush=True)
        if zipfile.is_zipfile(dst):                 # averaged and accumulated fields arrive as a zip of two files
            d = OUT / dst.stem
            d.mkdir(exist_ok=True)
            with zipfile.ZipFile(dst) as z:
                z.extractall(d)
            print("unpacked", dst.name, "->", sorted(p.name for p in d.iterdir()), flush=True)


if __name__ == "__main__":
    main()
