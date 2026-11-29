"""TWO COASTS (coasts_fa): the second method for the station numbers. GHCN-Daily (NOAA NCEI) daily precipitation of the
same stations, 1991-2020, summed to years where every month has at least 90 % of its days reported without a quality flag;
the mean of those years against the WMO 1991-2020 normal (src/coasts_normals.py). Third: the WMO 1981-2010 normals Iran
submitted (WMO_Normals_Excel_IRAN_060719.xls, the Caspian rain reel's checks folder), the twelve monthly totals summed.

    python -I src/coasts_ghcn_check.py
"""
from __future__ import annotations

import calendar
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = {"BandarAnzali": ROOT / "data/shomal/ghcn/IRM00040718.dly", "Bandarabbas": ROOT / "data/coasts/ghcn/IRM00040875.dly",
         "BushehrCoastal": ROOT / "data/coasts/ghcn/IR000408570.dly", "Bushehr airport": ROOT / "data/coasts/ghcn/IRM00040858.dly",
         "Yasuj": ROOT / "data/coasts/ghcn/IRM00040836.dly"}
# WMO 1991-2020 normals not in normals_coasts.json (the same NCEI files, Yasuj_40836.csv): the Zagros station for scene 4
WMO_EXTRA = {"Yasuj": 816.8}
# Bushehr: the 1991-2020 normal is Bushehr (Coastal) WMO 40857; the 1981-2010 sheet exists only for Bushehr (Airport) 40858,
# about 5 km away; GHCN IR000408570 is 40857, IRM00040858 the airport.


def daily(path: Path) -> dict:
    out = {}
    for line in path.read_text().splitlines():
        if line[17:21] != "PRCP":
            continue
        y, m = int(line[11:15]), int(line[15:17])
        nd = calendar.monthrange(y, m)[1]
        for d in range(nd):
            v = int(line[21 + 8 * d: 26 + 8 * d])
            q = line[27 + 8 * d]
            if v != -9999 and q == " ":
                out[(y, m, d + 1)] = v / 10.0                                  # tenths of mm
    return out


def main() -> None:
    N = json.loads((ROOT / "data/coasts/normals_coasts.json").read_text())
    for name, f in FILES.items():
        dd = daily(f)
        years = []
        for y in range(1991, 2021):
            ok, tot = True, 0.0
            for m in range(1, 13):
                nd = calendar.monthrange(y, m)[1]
                vals = [dd[(y, m, d)] for d in range(1, nd + 1) if (y, m, d) in dd]
                if len(vals) < 0.9 * nd:
                    ok = False
                    break
                tot += sum(vals) * nd / len(vals)                               # fill the few missing days pro rata
            if ok:
                years.append((y, tot))
        mean = sum(t for _, t in years) / len(years) if years else float("nan")
        # month by month: every calendar month averaged over all its months with >= 90 % of days, then the twelve summed
        mm, nmin = 0.0, 99
        for m in range(1, 13):
            tots = []
            for y in range(1991, 2021):
                nd = calendar.monthrange(y, m)[1]
                vals = [dd[(y, m, d)] for d in range(1, nd + 1) if (y, m, d) in dd]
                if len(vals) >= 0.9 * nd:
                    tots.append(sum(vals) * nd / len(vals))
            nmin = min(nmin, len(tots))
            mm += sum(tots) / len(tots) if tots else float("nan")
        wmo = N.get(name, N.get("BushehrCoastal") if "Bushehr" in name else None)
        ann = wmo["annual"] if wmo else WMO_EXTRA[name]
        print(f"{name:16s} GHCN 1991-2020: {len(years):2d} complete years, mean {mean:7.1f} mm; month by month {mm:7.1f} mm"
              f" (fewest {nmin} yr in a month)  | WMO 1991-2020 {ann:7.1f} mm  | ratios {mean / ann:.2f}, {mm / ann:.2f}")


XLS = Path.home() / "Documents/shomal_reel/checks/normals/wmo_1981_2010_iran/WMO_Normals_Excel_IRAN_060719.xls"


def wmo_1981_2010() -> None:
    import pandas as pd
    N = json.loads((ROOT / "data/coasts/normals_coasts.json").read_text())
    for sheet, name in (("40718", "BandarAnzali"), ("40875", "Bandarabbas"), ("40858", "BushehrCoastal")):
        df = pd.read_excel(XLS, sheet_name=sheet, header=None).astype(str)
        i = next(r for r in range(len(df)) if df.iloc[r, 1] == "Precipitation_Total")
        row = df.iloc[i + 3]
        assert row.iloc[0] == sheet and row.iloc[2] == "sum", row.tolist()[:4]
        months = [float(x) for x in row.iloc[4:16]]
        tot = sum(months)
        wmo = N[name]["annual"]
        print(f"WMO 1981-2010 {sheet} {name:14s}: {tot:7.1f} mm (Dec-Feb {100 * (months[11] + months[0] + months[1]) / tot:4.1f} %,"
              f" Sep-Nov {100 * sum(months[8:11]) / tot:4.1f} %)  | WMO 1991-2020 {wmo:7.1f} mm  | ratio {tot / wmo:.3f}")


if __name__ == "__main__":
    wmo_1981_2010()
    main()
