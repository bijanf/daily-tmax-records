"""The open data of the energy reel (energy_fa, «ایرانِ بعد از نفت»), fetched once into data/energy.

    gsa/       Global Solar Atlas 2.0, Iran, long-term yearly totals (GHI, PVOUT, TEMP; GeoTIFF, 0.0025 and 0.0083 deg).
               The files' own metadata: "Solar resource data (c) 2019 Solargis. The data is published in Global Solar
               Atlas under a Creative Commons 4.0 Attribution International license, CC BY 4.0" (with a mediation
               clause). The Solargis web page's "CC BY-SA 4.0" is for its poster maps; the data's own licence is used.
    gwa/       Global Wind Atlas 4.0 (DTU/World Bank, June 2025, CC BY 4.0): mean wind speed at 100 m, Iran, 250 m.
    pvgis/     PVGIS 5.3 (European Commission JRC, SARAH-3 radiation): a 1 kWp fixed plant at its optimal angles, 14 %
               system loss, in Iranian and foreign cities (the same settings for all).
    ember/     Ember yearly electricity data (CC BY 4.0), the release of 2026: generation and demand by country and
               region, 2025.
    photos/    photographs from Wikimedia Commons under CC BY or in the public domain, each with a SOURCE_*.txt that
               gives its page, author and licence.

    python -I src/get_energy.py
"""

from __future__ import annotations

import json
import shutil
import subprocess
import time
import urllib.parse
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "energy"
UA = {"User-Agent": "reel-research-script/1.0"}
RESEARCH = Path.home() / "Documents" / "research_notes" / "Iran renewable energy potential" / "data_wind"   # fetched 24 Nov 2026

GSA_ZIP = "https://api.globalsolaratlas.info/download/Iran/Iran_GISdata_LTAym_YearlyMonthlyTotals_GlobalSolarAtlas-v2_GEOTIFF.zip"
GSA_DIR = "Iran_GISdata_LTAy_YearlyMonthlyTotals_GlobalSolarAtlas-v2_GEOTIFF"
GWA = "https://globalwindatlas.info/api/gis/country/IRN/wind-speed/100"
EMBER = "https://files.ember-energy.org/public-downloads/generation/outputs/release_generation_yearly_global.csv"
PVGIS = "https://re.jrc.ec.europa.eu/api/v5_3/PVcalc?lat={}&lon={}&peakpower=1&loss=14&optimalangles=1&outputformat=json"

SITES = dict(kerman=(30.28, 57.08), zahedan=(29.50, 60.86), yazd=(31.90, 54.37), tehran=(35.69, 51.39), ahvaz=(31.32, 48.67),
             rasht=(37.28, 49.58), riyadh=(24.71, 46.68), madrid=(40.42, -3.70), berlin=(52.52, 13.40))

# key: (file on Commons, local name, author as the licence asks, licence, width fetched: Commons' own rendition at that
# width (the original when it is smaller); its full-size originals answer 429 to a script, its 3840-px renditions do not)
PHOTOS = dict(
    lut=("2020-01-02 Iran, Kerman, Dasht-e Lut DSC 9973 DxO.jpg", "lut_kaluts_lrkrol.jpg", "Lrkrol", "CC BY 4.0", 3840),
    mills=("Nashtifan windmill complex CAM001520.jpg", "nashtifan_hadjisaghati.jpg", "Sasan Hadji Saghati", "CC BY 4.0", 3840),
    sabalan=("Azerbaijan people love sabalan - panoramio.jpg", "sabalan_lake_sarhangi.jpg", "Mehrdad Sarhangi", "CC BY 3.0", 3840),
    manjil=("Manjil - Sefidroud Lake - panoramio.jpg", "manjil_sefidrud_javaheri.jpg", "Alireza Javaheri", "CC BY 3.0", 3840),
)


def get(url: str, dst: Path, timeout: int = 900) -> None:
    if dst.exists() and dst.stat().st_size > 0:
        print("have", dst.relative_to(ROOT))
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(dst.suffix + ".part")
    for wait in (0, 30, 90):                                  # curl: Commons refuses Python's own client with 429
        time.sleep(wait)
        r = subprocess.run(["curl", "-sSL", "--fail", "-m", str(timeout), "-A", UA["User-Agent"], "-o", str(tmp), url])
        if r.returncode == 0:
            break
        print("curl failed, waiting", flush=True)
    else:
        raise SystemExit(f"could not fetch {url}")
    tmp.rename(dst)
    print("fetched", dst.relative_to(ROOT), dst.stat().st_size, "bytes")


def solar() -> None:
    z = DATA / "gsa" / "Iran_GSA_YearlyMonthly_GEOTIFF.zip"
    get(GSA_ZIP, z)                                           # the API answers with a short-lived link to the World Bank's store
    with zipfile.ZipFile(z) as zf:
        for name in ("GHI.tif", "PVOUT.tif", "TEMP.tif", "GHI.tif.xml"):
            out = DATA / "gsa" / GSA_DIR / name
            if not out.exists():
                zf.extract(f"{GSA_DIR}/{name}", DATA / "gsa")
    lic = (DATA / "gsa" / GSA_DIR / "GHI.tif.xml").read_text(encoding="utf-8", errors="ignore")
    assert "CC BY 4.0" in lic, "the solar atlas licence is not the one this film was made under"


def wind() -> None:
    dst = DATA / "gwa" / "IRN_wind-speed_100m.tif"
    local = RESEARCH / "gwa" / "wind-speed_100.tif"
    if not dst.exists() and local.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(local, dst)
        print("copied", dst.relative_to(ROOT))
    get(GWA, dst)


def ember() -> None:
    dst = DATA / "ember" / "generation_yearly_global.csv"
    local = RESEARCH / "ember" / "gen.csv"
    if not dst.exists() and local.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(local, dst)
        print("copied", dst.relative_to(ROOT))
    get(EMBER, dst)


def pvgis() -> None:
    for k, (lat, lon) in SITES.items():
        dst = DATA / "pvgis" / f"{k}.json"
        if not dst.exists():
            get(PVGIS.format(lat, lon), dst, 120)
            time.sleep(1.0)
        json.loads(dst.read_text())["outputs"]["totals"]["fixed"]["E_y"]   # noqa: B018  (a real answer, not an error page)


def photos() -> None:
    for key, (title, name, author, lic, width) in PHOTOS.items():
        dst = DATA / "photos" / name
        url = "https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(title.replace(" ", "_")) + f"?width={width}"
        get(url, dst, 300)
        page = "https://commons.wikimedia.org/wiki/File:" + urllib.parse.quote(title.replace(" ", "_"))
        (DATA / "photos" / f"SOURCE_{key}.txt").write_text(f"{title}\n{page}\nauthor: {author}\nlicence: {lic}\n", encoding="utf-8")
        time.sleep(3.0)                                       # Commons answers 429 to quick runs


def main() -> None:
    solar()
    wind()
    ember()
    pvgis()
    photos()


if __name__ == "__main__":
    main()
