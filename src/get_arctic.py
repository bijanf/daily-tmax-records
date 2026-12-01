"""The data and pictures of «این سامانه‌ی بارشی سوختش را از کجا می‌آورد؟» (arctic_fa), the reel on Rostami, Fallah et al. (2026),
"Towards a theoretical understanding of Arctic amplification dynamics", npj Climate and Atmospheric Science 9:173,
doi 10.1038/s41612-026-01439-z.

Everything lands in data/arctic (gitignored):

    world.jpg            NASA Blue Marble (shaded relief and bathymetry), the whole Earth, 20 px a degree (NASA GIBS)
    day_20261107.jpg     NOAA-21 VIIRS corrected reflectance, true colour, 7 Nov 2026 (16 Aban 1405), the whole Earth,
                         20 px a degree (NASA GIBS; no picture north of about 63 N: the November sun stands too low)
    near_20261107.jpg    the same picture over 20-90 E, 10-62 N at 60 px a degree (the rain system over Iran)
    close_20261107.jpg   the same picture over 38-64 E, 23-43 N at 240 px a degree (about 460 m a pixel), for the low
                         flight over the rain system in the film's first seconds
    ice_20261107.png     sea-ice concentration of the same day, 40-90 N, 10 px a degree, in the layer's own colours
                         (GHRSST Level 4 MUR analysis, served by NASA GIBS; transparent where there is no ice)
    era5_uv250_20261107T0900.nc   ERA5 reanalysis, wind at 250 hPa, 7 Nov 2026 09 UTC, 0.5 degree (Copernicus CDS; a
                         key in ~/.cdsapirc)
    ZonAnn.Ts+dSST.csv   NASA GISTEMP v4, annual means of eight latitude belts
    noaa_*.asc           NOAAGlobalTemp v6, annual means of 60-90 N, 20 S-20 N and the globe (the second estimate)
    regime_diagnostics.csv   the paper's per-model table of R and D (CMIP6). NOT public: the paper offers its processed
                         diagnostics on request from the corresponding author; this script only copies the owner's own
                         file from ~/Documents/R_paper/arctic_regime_diagram if it is there.

    python -I src/get_arctic.py
"""

from __future__ import annotations

import io
import shutil
import sys
import urllib.request
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "arctic"
DAY = "2026-11-07"
NEAR = (20.0, 90.0, 10.0, 62.0)                                          # lon0, lon1, lat0, lat1
CLOSE = (38.0, 64.0, 23.0, 43.0)
WMS = ("https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?SERVICE=WMS&REQUEST=GetMap&VERSION=1.3.0"
       "&LAYERS={layer}&STYLES=&CRS=EPSG:4326&FORMAT={fmt}&BBOX={s},{w},{n},{e}&WIDTH={wd}&HEIGHT={ht}{time}")
VIIRS = "VIIRS_NOAA21_CorrectedReflectance_TrueColor"
MARBLE = "BlueMarble_ShadedRelief_Bathymetry"
ICE = "GHRSST_L4_MUR_Sea_Ice_Concentration"
OWNERS_TABLE = Path.home() / "Documents" / "R_paper" / "arctic_regime_diagram" / "data" / "diagnostics" / "regime_diagnostics.csv"
Image.MAX_IMAGE_PIXELS = None


def gibs(layer: str, box: tuple, pxd: int, day: str | None, tile: int = 60, clear: bool = False) -> Image.Image:
    """A box of a GIBS layer on the plate carrée grid, pxd pixels a degree, fetched in tiles of `tile` degrees
    (clear: a PNG that is transparent where the layer holds nothing)."""
    w, e, s, n = box
    mode = "RGBA" if clear else "RGB"
    out = Image.new(mode, (round((e - w) * pxd), round((n - s) * pxd)))
    lon = w
    while lon < e - 1e-9:
        lon1 = min(lon + tile, e)
        lat = n
        while lat > s + 1e-9:
            lat0 = max(lat - tile, s)
            url = WMS.format(layer=layer, s=lat0, w=lon, n=lat, e=lon1, wd=round((lon1 - lon) * pxd), ht=round((lat - lat0) * pxd),
                             time=f"&TIME={day}" if day else "", fmt="image/png&TRANSPARENT=TRUE" if clear else "image/jpeg")
            with urllib.request.urlopen(url, timeout=300) as r:
                im = Image.open(io.BytesIO(r.read())).convert(mode)
            out.paste(im, (round((lon - w) * pxd), round((n - lat) * pxd)))
            lat = lat0
        lon = lon1
    return out


def picture(name: str, layer: str, box: tuple, pxd: int, day: str | None, clear: bool = False, tile: int = 60) -> Path:
    path = DATA / name
    if not path.exists():
        im = gibs(layer, box, pxd, day, tile=tile, clear=clear)
        im.save(path) if clear else im.save(path, quality=92)
        print("saved", path)
    return path


def era5() -> Path:
    path = DATA / "era5_uv250_20261107T0900.nc"
    if not path.exists():
        import cdsapi
        cdsapi.Client(quiet=True).retrieve("reanalysis-era5-pressure-levels", {
            "product_type": ["reanalysis"], "variable": ["u_component_of_wind", "v_component_of_wind"], "pressure_level": ["250"],
            "year": ["2026"], "month": ["11"], "day": ["07"], "time": ["09:00"], "data_format": "netcdf",
            "download_format": "unarchived", "grid": [0.5, 0.5]}, str(path))
        print("saved", path)
    return path


def fetch(url: str, name: str) -> Path:
    path = DATA / name
    if not path.exists():
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research script)"})
        with urllib.request.urlopen(req, timeout=300) as r:
            path.write_bytes(r.read())
        print("saved", path)
    return path


def noaa() -> list[Path]:
    """NOAAGlobalTemp v6 annual series of three belts; the file names carry the month of the release."""
    import re
    base = "https://www.ncei.noaa.gov/data/noaa-global-surface-temperature/v6/access/timeseries/"
    have = sorted(DATA.glob("noaa_*.asc"))
    if len(have) == 3:
        return have
    req = urllib.request.Request(base, headers={"User-Agent": "Mozilla/5.0 (research script)"})
    with urllib.request.urlopen(req, timeout=120) as r:
        listing = r.read().decode("utf-8", "replace")
    out = []
    for belt in ("60N.90N", "20S.20N", "90S.90N"):
        names = sorted(set(re.findall(rf"aravg\.ann\.land_ocean\.{belt}\.v6[\w.]*?\.asc", listing)))
        assert names, f"no NOAAGlobalTemp series for {belt}"
        out.append(fetch(base + names[-1], f"noaa_{belt}.asc"))
    return out


def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    picture("world.jpg", MARBLE, (-180.0, 180.0, -90.0, 90.0), 20, None)
    picture("day_20261107.jpg", VIIRS, (-180.0, 180.0, -90.0, 90.0), 20, DAY)
    picture("near_20261107.jpg", VIIRS, NEAR, 60, DAY)
    picture("close_20261107.jpg", VIIRS, CLOSE, 240, DAY, tile=5)
    picture("ice_20261107.png", ICE, (-180.0, 180.0, 40.0, 90.0), 10, DAY, clear=True)
    era5()
    fetch("https://data.giss.nasa.gov/gistemp/tabledata_v4/ZonAnn.Ts+dSST.csv", "ZonAnn.Ts+dSST.csv")
    try:
        noaa()
    except Exception as e:                                               # the second estimate is a check, not a picture
        print("NOAAGlobalTemp not fetched:", e, file=sys.stderr)
    table = DATA / "regime_diagnostics.csv"
    if not table.exists():
        if OWNERS_TABLE.exists():
            shutil.copy2(OWNERS_TABLE, table)
            print("copied", table)
        else:
            print("the paper's table is not public and not on this computer:", OWNERS_TABLE, file=sys.stderr)
    for p in sorted(DATA.iterdir()):
        print(f"  {p.name}  {p.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
