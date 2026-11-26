"""Data for the Caspian rain reel (shomal_fa, «شمال»): why the south coast of the Caspian is green and rainy and the
other side of the Alborz is dry. The owner asked on 26 Nov 2026 for "a 3D high quality like BBC documentation on the rain
system in Gilan and Mazandaran: sea breeze, wind and topographical uplifting of the warm and humid air and condensation
and rain ... also showing the line between the green tree area and the almost desert area".

Every source is open; nothing here needs a login except the Copernicus Climate Data Store key (~/.cdsapirc, read at run
time, never written here).

    ghcn      NOAA GHCN-Daily station files (daily rain) for the coast (Anzali, Babolsar, Gorgan) and behind the
              mountains (Qazvin, Tehran-Mehrabad, Semnan), plus Zanjan and Ardebil
    isd       NOAA ISD-lite hourly reports (wind, temperature, dew point) 2001-2020 for the coast and the plateau
    relief    GMT @earth_relief_15s (SRTM15+, about 450 m) over the region; finer boxes are added as the scenes need them
    eox       EOX Sentinel-2 cloudless 2016 (CC BY 4.0) pictures of the same boxes, tiled WMS requests

    python -I src/get_shomal.py ghcn isd relief eox
"""

from __future__ import annotations

import gzip
import io
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "shomal"
UA = {"User-Agent": "daily-tmax-records/shomal (research reel)"}

# W, S, E, N
REGION = (48.3, 34.8, 56.8, 39.0)            # Astara to beyond Gorgan, the Caspian's south shore to Tehran and Semnan

GHCN = dict(anzali="IRM00040718", babolsar="IRM00040736", gorgan="IRM00040738", qazvin="IRM00040731",
            tehran="IR000407540", semnan="IRM00040757", zanjan="IRM00040729", ardebil="IRM00040708")
ISD = dict(anzali="407180", rasht="407190", ramsar="407320", noshahr="407340", noshahr2="407822", babolsar="407360",
           gharakhil="407370", sari="407826", gorgan="407380", qazvin="407310", tehran="407540", semnan="407570",
           shahrud="407390")
ISD_YEARS = range(2001, 2021)

WMS = ("https://tiles.maps.eox.at/wms?SERVICE=WMS&REQUEST=GetMap&VERSION=1.1.1&LAYERS=s2cloudless&STYLES="
       "&SRS=EPSG:4326&BBOX={},{},{},{}&WIDTH={}&HEIGHT={}&FORMAT=image/jpeg")


def get(url: str, timeout: int = 300, tries: int = 3) -> bytes:
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
                return r.read()
        except Exception as e:                       # noqa: BLE001  (network: try again, then give up loudly)
            if k + 1 == tries:
                raise RuntimeError(f"{url}: {e}") from e
            time.sleep(5 * (k + 1))
    raise AssertionError


def ghcn() -> None:
    d = OUT / "ghcn"
    d.mkdir(parents=True, exist_ok=True)
    for name, sid in GHCN.items():
        dst = d / f"{sid}.dly"
        if not dst.exists():
            dst.write_bytes(get(f"https://www.ncei.noaa.gov/pub/data/ghcn/daily/all/{sid}.dly"))
        print(f"have {name:9s} {sid} {dst.stat().st_size / 1e6:.1f} MB", flush=True)


def isd() -> None:
    """ISD-lite from NOAA's open-data bucket on AWS (the old www.ncei.noaa.gov/pub/data/noaa/isd-lite path answers every
    request, wanted or not, with an HTML page and status 200 since the move: a file is kept only if it is gzip)."""
    d = OUT / "isd"
    d.mkdir(parents=True, exist_ok=True)
    for name, usaf in ISD.items():
        n = 0
        for y in ISD_YEARS:
            dst = d / f"{usaf}-99999-{y}.gz"
            if dst.exists() and dst.read_bytes()[:2] != b"\x1f\x8b":
                dst.unlink()
            if dst.exists():
                n += 1
                continue
            try:
                b = get(f"https://noaa-isd-pds.s3.amazonaws.com/isd-lite/data/{y}/{usaf}-99999-{y}.gz", tries=2)
            except RuntimeError as e:
                if "404" in str(e) or "403" in str(e):
                    continue
                raise
            assert b[:2] == b"\x1f\x8b", (usaf, y, b[:60])
            dst.write_bytes(b)
            n += 1
        print(f"have {name:9s} {usaf}: {n} of {len(ISD_YEARS)} years", flush=True)


def relief(box=REGION, res: str = "15s", name: str = "dem_15s.nc") -> Path:
    d = OUT / "terrain"
    d.mkdir(parents=True, exist_ok=True)
    dst = d / name
    if not dst.exists():
        W, S, E, N = box
        subprocess.run(["gmt", "grdcut", f"@earth_relief_{res}", f"-R{W}/{E}/{S}/{N}", f"-G{dst}"], check=True)
    print("have", dst.name, f"{dst.stat().st_size / 1e6:.1f} MB", flush=True)
    return dst


def eox(box=REGION, deg_px: float = 0.0011, name: str = "s2_region.jpg", tile: int = 3800) -> Path:
    """The EOX picture of box at deg_px degrees a pixel, put together from WMS tiles of at most `tile` pixels a side."""
    from PIL import Image
    d = OUT / "terrain"
    d.mkdir(parents=True, exist_ok=True)
    dst = d / name
    if dst.exists():
        print("have", dst.name, flush=True)
        return dst
    W, S, E, N = box
    w, h = round((E - W) / deg_px), round((N - S) / deg_px)
    nx, ny = -(-w // tile), -(-h // tile)
    canvas = Image.new("RGB", (w, h))
    for j in range(ny):
        for i in range(nx):
            x0, x1 = i * w // nx, (i + 1) * w // nx
            y0, y1 = j * h // ny, (j + 1) * h // ny
            bb = (W + x0 * deg_px, N - y1 * deg_px, W + x1 * deg_px, N - y0 * deg_px)
            im = Image.open(io.BytesIO(get(WMS.format(*bb, x1 - x0, y1 - y0)))).convert("RGB")
            assert im.size == (x1 - x0, y1 - y0), ("the WMS returned an error tile", im.size)
            canvas.paste(im, (x0, y0))
            print(f"  tile {j * nx + i + 1}/{nx * ny}", flush=True)
    canvas.save(dst, quality=92)
    print("saved", dst.name, f"{w} x {h}", flush=True)
    return dst


ERA5_AREA = [39.5, 47.5, 34.5, 57.5]                        # N, W, S, E
ERA5 = dict(
    # the sea breeze: the mean of each hour of the day in summer (June-August 2001-2020, the stations' years)
    hourofday=("reanalysis-era5-single-levels-monthly-means",
               dict(product_type=["monthly_averaged_reanalysis_by_hour_of_day"],
                    variable=["10m_u_component_of_wind", "10m_v_component_of_wind", "2m_temperature"],
                    year=[str(y) for y in range(2001, 2021)], month=["06", "07", "08"],
                    time=[f"{h:02d}:00" for h in range(24)]), "uv10_t2m_hourofday_JJA_2001_2020.nc"),
    # the seasons: sea and air temperature, rain, the water vapour carried by the air (1991-2020, every month)
    monthly=("reanalysis-era5-single-levels-monthly-means",
             dict(product_type=["monthly_averaged_reanalysis"],
                  variable=["sea_surface_temperature", "2m_temperature", "total_precipitation", "10m_u_component_of_wind",
                            "10m_v_component_of_wind", "vertical_integral_of_eastward_water_vapour_flux",
                            "vertical_integral_of_northward_water_vapour_flux", "total_column_water_vapour"],
                  year=[str(y) for y in range(1991, 2021)], month=[f"{m:02d}" for m in range(1, 13)], time=["00:00"]),
             "single_monthly_1991_2020.nc"),
    # the air above the mountains in the rainy season (October-November 1991-2020): wind, rising air, humidity
    levels=("reanalysis-era5-pressure-levels-monthly-means",
            dict(product_type=["monthly_averaged_reanalysis"], variable=["u_component_of_wind", "v_component_of_wind",
                 "vertical_velocity", "relative_humidity", "temperature", "specific_humidity"],
                 pressure_level=["1000", "975", "950", "925", "900", "875", "850", "825", "800", "775", "750", "700", "650",
                                 "600", "550", "500"],
                 year=[str(y) for y in range(1991, 2021)], month=["10", "11"], time=["00:00"]), "levels_ON_1991_2020.nc"),
)


def era5(names=None) -> None:
    """ERA5 from the Copernicus Climate Data Store (the account's key from ~/.cdsapirc at run time)."""
    import re
    import cdsapi
    key = re.search(r"key:\s*(\S+)", (Path.home() / ".cdsapirc").read_text()).group(1)
    c = cdsapi.Client(url="https://cds.climate.copernicus.eu/api", key=key, quiet=True, progress=False)
    d = OUT / "era5"
    d.mkdir(parents=True, exist_ok=True)
    for name in names or ERA5:
        ds, req, file = ERA5[name]
        dst = d / file
        if dst.exists() and dst.stat().st_size > 0:
            print("have", file, flush=True)
            continue
        t0 = time.time()
        tmp = dst.with_suffix(".part")
        c.retrieve(ds, req | dict(area=ERA5_AREA, data_format="netcdf", download_format="unarchived"), str(tmp))
        tmp.rename(dst)
        print(f"fetched {file} in {time.time() - t0:.0f} s, {dst.stat().st_size / 1e6:.1f} MB", flush=True)
    unzip_all(d)


def unzip_all(d: Path) -> None:
    """The CDS sends a zip of netCDF files (one per kind of field: averaged or accumulated) when a request mixes them,
    whatever download_format says: unpack each into a folder of its own name."""
    import zipfile
    for f in sorted(d.glob("*.nc")):
        if zipfile.is_zipfile(f):
            out = d / f.stem
            if not out.exists():
                out.mkdir()
                with zipfile.ZipFile(f) as z:
                    for n in z.namelist():
                        assert "/" not in n and n.endswith(".nc"), n
                    z.extractall(out)
            print("unpacked", f.name, "->", ", ".join(p.name for p in sorted(out.glob("*.nc"))), flush=True)


GIBS = ("https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?SERVICE=WMS&REQUEST=GetMap&VERSION=1.3.0"
        "&LAYERS=MODIS_Terra_CorrectedReflectance_TrueColor&STYLES=&FORMAT=image/jpeg&CRS=EPSG:4326&BBOX={S},{W},{N},{E}"
        "&WIDTH={w}&HEIGHT={h}&TIME={day}")
GIBS_DAYS = ["2018-08-14", "2020-08-26", "2020-08-08", "2022-08-10"]   # chosen from contact sheets (gibs_sheet.py)


def gibs(days=None, box=REGION, deg_px: float = 0.0025) -> None:
    """Real cloud: MODIS Terra true colour (NASA GIBS; NASA imagery is in the public domain) over box, about 250 m, in
    tiles of at most 4000 pixels a side."""
    from PIL import Image
    d = OUT / "gibs"
    d.mkdir(parents=True, exist_ok=True)
    W, S, E, N = box
    w, h = round((E - W) / deg_px), round((N - S) / deg_px)
    for day in days or GIBS_DAYS:
        dst = d / f"terra_{day}.jpg"
        if dst.exists():
            print("have", dst.name); continue
        nx, ny = -(-w // 4000), -(-h // 4000)
        canvas = Image.new("RGB", (w, h))
        for j in range(ny):
            for i in range(nx):
                x0, x1, y0, y1 = i * w // nx, (i + 1) * w // nx, j * h // ny, (j + 1) * h // ny
                url = GIBS.format(S=N - y1 * deg_px, W=W + x0 * deg_px, N=N - y0 * deg_px, E=W + x1 * deg_px, w=x1 - x0, h=y1 - y0, day=day)
                im = Image.open(io.BytesIO(get(url))).convert("RGB")
                assert im.size == (x1 - x0, y1 - y0), im.size
                canvas.paste(im, (x0, y0))
        canvas.save(dst, quality=93)
        print("saved", dst.name, w, "x", h, flush=True)


CHELSA = "https://os.zhdk.cloud.switch.ch/chelsav2/GLOBAL/climatologies/1981-2010/{}"


def window(url: str, box, out_shape=None):
    """A box of a remote GeoTIFF (GDAL over HTTP ranges; a COG's overviews serve a coarser out_shape), with its scale applied,
    and the cell-centre latitudes (north to south) and longitudes."""
    import numpy as np
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.env import Env
    from rasterio.windows import from_bounds
    with Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_TIMEOUT="300", GDAL_HTTP_MAX_RETRY="4", GDAL_HTTP_RETRY_DELAY="5"):
        with rasterio.open("/vsicurl/" + url) as r:
            win = from_bounds(*box, r.transform).round_offsets().round_lengths()
            shape = out_shape or (int(win.height), int(win.width))
            a = r.read(1, window=win, out_shape=shape, resampling=Resampling.nearest if out_shape else Resampling.nearest)
            t = r.window_transform(win)
            scale = r.scales[0] or 1.0
            nodata = r.nodata
    fy, fx = win.height / shape[0], win.width / shape[1]
    lat = t.f + t.e * fy * (np.arange(shape[0]) + 0.5)
    lon = t.c + t.a * fx * (np.arange(shape[1]) + 0.5)
    return a, scale, nodata, lat, lon


def chelsa() -> None:
    """CHELSA V2.1 (Karger et al. 2017, 2021; 30 arc-seconds, 1981-2010): the year's rain and each month's, over REGION."""
    import numpy as np
    d = OUT / "chelsa"
    d.mkdir(parents=True, exist_ok=True)
    dst = d / "chelsa_pr_1981_2010.npz"
    if dst.exists():
        print("have", dst.name)
        return
    out = {}
    a, s, nd, lat, lon = window(CHELSA.format("bio/CHELSA_bio12_1981-2010_V.2.1.tif"), REGION)
    out["year"] = a.astype(np.float32) * s
    for m in range(1, 13):
        a, s, nd, _, _ = window(CHELSA.format(f"pr/CHELSA_pr_{m:02d}_1981-2010_V.2.1.tif"), REGION)
        out[f"m{m:02d}"] = a.astype(np.float32) * s
        print(f"  month {m:02d}: scale {s}, {out[f'm{m:02d}'].min():.0f}-{out[f'm{m:02d}'].max():.0f}", flush=True)
    np.savez_compressed(dst, lat=lat, lon=lon, **out)
    print("saved", dst.name, out["year"].shape, f"year {out['year'].min():.0f}-{out['year'].max():.0f} mm")


WORLDCOVER = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_{}_Map.tif"


def worldcover(step_m: float = 100.0) -> None:
    """ESA WorldCover 2021 v200 (CC BY 4.0) over REGION at about step_m metres (the COGs' own overviews): the class of
    each cell (10 tree cover, 20 shrubland, 30 grassland, 40 cropland, 50 built-up, 60 bare/sparse, 80 water, ...)."""
    import numpy as np
    d = OUT / "worldcover"
    d.mkdir(parents=True, exist_ok=True)
    dst = d / f"worldcover_{int(step_m)}m.npz"
    if dst.exists():
        print("have", dst.name)
        return
    W, S, E, N = REGION
    px = step_m / 111320.0                                   # degrees a cell (about step_m in latitude)
    lat = N - (np.arange(round((N - S) / px)) + 0.5) * px
    lon = W + (np.arange(round((E - W) / px)) + 0.5) * px
    cls = np.zeros((len(lat), len(lon)), np.uint8)
    for la in range(33, 39, 3):
        for lo in range(48, 57, 3):
            bb = (max(W, lo), max(S, la), min(E, lo + 3), min(N, la + 3))
            if bb[0] >= bb[2] or bb[1] >= bb[3]:
                continue
            tile = f"N{la:02d}E{lo:03d}"
            jj = np.flatnonzero((lat > bb[1]) & (lat < bb[3]))
            ii = np.flatnonzero((lon > bb[0]) & (lon < bb[2]))
            a, s, nd, tla, tlo = window(WORLDCOVER.format(tile), bb, out_shape=(len(jj), len(ii)))
            cls[jj[0]:jj[-1] + 1, ii[0]:ii[-1] + 1] = a
            print(f"  {tile}: {a.shape}, tree {100 * (a == 10).mean():.0f} %", flush=True)
    np.savez_compressed(dst, lat=lat, lon=lon, cls=cls)
    print("saved", dst.name, cls.shape)


def main() -> None:
    steps = dict(ghcn=ghcn, isd=isd, relief=relief, eox=eox, era5=era5, chelsa=chelsa, worldcover=worldcover, gibs=gibs)
    for s in sys.argv[1:] or steps:
        steps[s]()


if __name__ == "__main__":
    main()
