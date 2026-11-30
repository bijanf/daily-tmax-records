"""CASPIAN COAST THEN AND NOW (coastline_fa, 1374 vs 1405): the sea's level from two independent sources.

    NASA Global Water Monitor, lake 270 (multi-mission satellite altimetry, 10-day, from 1992; EGM2008 metres):
        data/gorgan/caspian_nasa270.txt (the level is the second-to-last field, the date the third)
    CASPCOM (the Coordinating Committee on Hydrometeorology of the Caspian Sea): monthly gauge levels, cm against each
        gauge's own zero: data/khazar/caspcom/level_<GAUGE>.csv (Iran's gauges: ANZALI, AMIRABAD, ...)

Printed: the Persian-year means (1374 = 21 Mar 1995 - 20 Mar 1996; 1405 = from 21 Mar 2026 to the last value) and the
late-summer means (August-September, the Landsat window) of 1995 and of the latest years, and the drop between them from
each source.

    python -I src/coastline_level.py
"""
from __future__ import annotations

import csv
import datetime as dt
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def nasa() -> list:
    out = []
    for line in (ROOT / "data/gorgan/caspian_nasa270.txt").read_text().splitlines():
        p = line.split()
        if len(p) < 15 or not p[2].isdigit() or len(p[2]) != 8:
            continue
        try:
            d = dt.date(int(p[2][:4]), int(p[2][4:6]), int(p[2][6:]))
            z = float(p[-2])                                         # the level: second to last field
        except ValueError:
            continue
        if abs(z) < 100 and z != 9999.99:
            out.append((d, z))
    return out


def caspcom(gauge: str) -> dict:
    rows = {}
    with open(ROOT / f"data/khazar/caspcom/level_{gauge}.csv") as f:
        for r in csv.DictReader(f):
            rows[int(r["year"])] = [float(r[f"m{m}"]) if r[f"m{m}"] else np.nan for m in range(1, 13)]
    return rows


def main() -> None:
    S = nasa()
    print(f"NASA lake 270: {len(S)} values, {S[0][0]} to {S[-1][0]}")
    mean = lambda a, b: np.mean([z for d, z in S if a <= d <= b])   # noqa: E731
    y1374 = mean(dt.date(1995, 3, 21), dt.date(1996, 3, 20))
    y1405 = mean(dt.date(2026, 3, 21), dt.date(2027, 3, 20))
    print(f"  Persian year 1374: {y1374:.2f} m;  1405 so far: {y1405:.2f} m;  drop {y1374 - y1405:.2f} m")
    for y in (1995, 1996, 2024, 2025, 2026):
        v = [z for d, z in S if d.year == y and d.month in (8, 9)]
        print(f"  Aug-Sep {y}: {np.mean(v):.2f} m ({len(v)} values)" if v else f"  Aug-Sep {y}: none")
    peak = max(S, key=lambda x: x[1])
    print(f"  highest 10-day value: {peak[1]:.2f} m on {peak[0]}")
    for g in ("ANZALI", "AMIRABAD", "BAKU", "MAKHACHKALA"):
        p = ROOT / f"data/khazar/caspcom/level_{g}.csv"
        if not p.exists():
            continue
        C = caspcom(g)
        have = sorted(y for y, v in C.items() if np.isfinite(v).sum() >= 10)
        if not have:
            continue
        a = np.nanmean(C[1995]) if 1995 in C and np.isfinite(C[1995]).sum() >= 10 else np.nan
        last = have[-1]
        b = np.nanmean(C[last])
        print(f"CASPCOM {g}: complete years {have[0]}-{last}; 1995 {a:.1f} cm, {last} {b:.1f} cm, drop {(a - b) / 100:.2f} m")


if __name__ == "__main__":
    main()
