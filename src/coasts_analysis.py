"""TWO COASTS (coasts_fa): the owner's hypotheses tested month by month in ERA5 1991-2020 (src/get_coasts.py).

Boxes (sea boxes keep only points with a sea surface temperature; land boxes only points without):
    caspian_sea   36.6-38.5 N, 49.0-54.0 E      gulf_sea     25.5-29.5 N, 49.0-56.5 E (the Persian Gulf, not the Gulf of Oman)
    north_coast   land within 0.5 deg of the Caspian box's sea, 36.4-37.8 N, 49-54.5 E
    south_coast   land within 0.5 deg of the Gulf box's sea, 26.5-30.5 N, 48.5-57 E
    alborz        36.0-36.8 N, 50.0-54.0 E (the sea-facing slope and crest)
    zagros        31.5-33.5 N, 48.5-51.0 E (the south-west-facing slopes about Kuhrang and Zard-Kuh)

    H1  sea minus 2 m air temperature, and sea minus 850 hPa temperature (cold air over a warm sea), over each sea box
    H2  250 hPa westerly wind over each coast; the jet's core latitude along 50-56 E; omega at 700 and 500 hPa
        (Pa/s, NEGATIVE = rising air) over each coast and each mountain box
    H3  the water vapour carried towards the mountains: over the Caspian box the southward flux (-viwvn); over the Gulf box
        the flux towards the north-north-east (20 deg: across the Iranian coast, which runs about 110 deg), kg m-1 s-1;
        ERA5's rain (mm a month) on each coast and each mountain box (a reanalysis: the pattern, not station numbers)

    python -I src/coasts_analysis.py       # prints the tables; writes data/coasts/analysis.json
"""
from __future__ import annotations

import json
from pathlib import Path

import netCDF4 as nc
import numpy as np
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "coasts" / "era5"
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def load():
    a = nc.Dataset(D / "single_monthly_1991_2020" / "data_stream-moda_stepType-avgua.nc")
    b = nc.Dataset(D / "single_monthly_1991_2020" / "data_stream-moda_stepType-avgad.nc")
    p = nc.Dataset(D / "levels_monthly_1991_2020.nc")
    lat, lon = a["latitude"][:].data, a["longitude"][:].data
    f = {k: np.ma.filled(a[k][:].astype(np.float64), np.nan) for k in ("sst", "t2m", "u10", "v10", "viwve", "viwvn", "tcwv")}
    f["tp"] = np.ma.filled(b["tp"][:].astype(np.float64), np.nan)
    lev = list(p["pressure_level"][:].data.astype(int))
    for k in ("u", "v", "w", "t", "q"):
        arr = np.ma.filled(p[k][:].astype(np.float64), np.nan)
        for i, L in enumerate(lev):
            f[f"{k}{L}"] = arr[:, i]
    n = f["sst"].shape[0]
    assert n == 360, n
    return lat, lon, f


def clim(x: np.ndarray) -> np.ndarray:
    """Monthly climatology (12, lat, lon) of a (360, lat, lon) series that starts in January 1991."""
    return np.nanmean(x.reshape(30, 12, *x.shape[1:]), axis=0)


def boxes(lat, lon, sst_clim):
    LA, LO = np.meshgrid(lat, lon, indexing="ij")
    sea = np.isfinite(sst_clim).all(axis=0)

    def box(a, b, c, d):
        return (LA >= a) & (LA <= b) & (LO >= c) & (LO <= d)
    cas = box(36.6, 38.5, 49.0, 54.0) & sea
    gul = box(25.5, 29.5, 49.0, 56.5) & sea
    near = lambda s: ndimage.binary_dilation(s, iterations=2) & ~sea          # noqa: E731  (2 cells = 0.5 deg)
    return dict(caspian_sea=cas, gulf_sea=gul,
                north_coast=near(cas) & box(36.4, 37.8, 49.0, 54.5),
                south_coast=near(gul) & box(26.5, 30.5, 48.5, 57.0),
                alborz=box(36.0, 36.8, 50.0, 54.0) & ~sea,
                zagros=box(31.5, 33.5, 48.5, 51.0) & ~sea)


def main() -> None:
    lat, lon, f = load()
    C = {k: clim(v) for k, v in f.items()}
    B = boxes(lat, lon, C["sst"])
    for k, m in B.items():
        print(f"box {k:12s}: {int(m.sum())} cells")
    mean = lambda field, box: [float(np.nanmean(field[i][B[box]])) for i in range(12)]   # noqa: E731
    out = {}
    # H1
    for s in ("caspian_sea", "gulf_sea"):
        out[f"H1_sst_minus_t2m_{s}"] = mean(C["sst"] - C["t2m"], s)
        out[f"H1_sst_minus_t850_{s}"] = mean(C["sst"] - C["t850"], s)
        out[f"sst_{s}"] = [x - 273.15 for x in mean(C["sst"], s)]
        out[f"t850_{s}"] = [x - 273.15 for x in mean(C["t850"], s)]
    # H2
    for b in ("north_coast", "south_coast", "alborz", "zagros"):
        out[f"H2_u250_{b}"] = mean(C["u250"], b)
        out[f"H2_w700_{b}"] = mean(C["w700"], b)
        out[f"H2_w500_{b}"] = mean(C["w500"], b)
    # H2b: does the air over each sea let clouds grow? (from monthly-mean t and q, so a comparison, not a sounding)
    #   LTS = potential temperature at 700 hPa minus that of the sea surface (K): large = a lid of warm air aloft (sinking air)
    #   RH at 700 and 500 hPa (%): the dryness of the air the clouds would have to grow into
    #   theta-e at 850 minus theta-e at 500 (K): positive = potentially unstable
    def theta(T, p):
        return T * (1000.0 / p) ** 0.2857

    def rh(T, q, p):
        e = q * p / (0.622 + 0.378 * q)
        es = 6.112 * np.exp(17.67 * (T - 273.15) / (T - 29.65))
        return 100.0 * e / es

    def theta_e(T, q, p):
        return theta(T, p) * np.exp(2.501e6 * q / (1004.0 * T))
    for s in ("caspian_sea", "gulf_sea"):
        out[f"H2b_LTS_{s}"] = mean(theta(C["t700"], 700.0) - C["sst"], s)
        out[f"H2b_RH700_{s}"] = mean(rh(C["t700"], C["q700"], 700.0), s)
        out[f"H2b_RH500_{s}"] = mean(rh(C["t500"], C["q500"], 500.0), s)
        out[f"H2b_dthetae_850_500_{s}"] = mean(theta_e(C["t850"], C["q850"], 850.0) - theta_e(C["t500"], C["q500"], 500.0), s)
        out[f"H2b_w500_{s}"] = mean(C["w500"], s)
        out[f"H2b_w700_{s}"] = mean(C["w700"], s)
    # the second method for RH: ERA5's own relative humidity (monthly means of the 6-hourly RH, not RH of the means)
    r = nc.Dataset(D / "rh_monthly_1991_2020.nc")
    rlev = list(r["pressure_level"][:].data.astype(int))
    assert np.allclose(r["latitude"][:].data, lat) and np.allclose(r["longitude"][:].data, lon)
    rr = np.ma.filled(r["r"][:].astype(np.float64), np.nan)
    for L in (700, 500):
        c = clim(rr[:, rlev.index(L)])
        for s in ("caspian_sea", "gulf_sea"):
            out[f"H2b_RH{L}_era5_{s}"] = mean(c, s)
    # the jet core from the wide-latitude file (20-55 N; the main box stops at 40 N and clipped the summer core)
    j = nc.Dataset(D / "jet_u_monthly_1991_2020.nc")
    jlat, jlon = j["latitude"][:].data, j["longitude"][:].data
    jlev = list(j["pressure_level"][:].data.astype(int))
    ju = np.ma.filled(j["u"][:].astype(np.float64), np.nan)
    band = (jlon >= 50.0) & (jlon <= 56.0)
    for L in (250, 200):
        prof = clim(ju[:, jlev.index(L)])[:, :, band].mean(axis=2)              # (12, lat)
        k = np.argmax(prof, axis=1)
        assert all(jlat[0] - 1 > jlat[i] > jlat[-1] + 1 for i in k), "core on the edge of the box"
        out[f"H2_jet_core_lat_{L}_50_56E"] = [float(jlat[i]) for i in k]
        out[f"H2_jet_core_speed_{L}_50_56E"] = [float(prof[m, k[m]]) for m in range(12)]
    # H3
    out["H3_southward_ivt_caspian_sea"] = mean(-C["viwvn"], "caspian_sea")
    az = np.radians(20.0)
    out["H3_landward_ivt_gulf_sea"] = mean(C["viwve"] * np.sin(az) + C["viwvn"] * np.cos(az), "gulf_sea")
    out["H3_tcwv_caspian_sea"] = mean(C["tcwv"], "caspian_sea")
    out["H3_tcwv_gulf_sea"] = mean(C["tcwv"], "gulf_sea")
    days = np.array([31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])
    for b in ("north_coast", "south_coast", "alborz", "zagros"):
        out[f"rain_mm_{b}"] = [float(x * 1000 * d) for x, d in zip(mean(C["tp"], b), days)]   # m/day mean -> mm/month
    (ROOT / "data" / "coasts" / "analysis.json").write_text(json.dumps(out, indent=1))
    print("\nmonth            " + "".join(f"{m:>7s}" for m in MON))
    for k, v in out.items():
        print(f"{k:34s}" + "".join(f"{x:7.2f}" if abs(x) < 100 else f"{x:7.0f}" for x in v))


if __name__ == "__main__":
    main()
