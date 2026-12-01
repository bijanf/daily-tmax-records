"""HIRMAND (hirmand_fa): the year table of the findings (data/hirmand/passes.csv): for each year, Gowd-e Zereh's east
and west basins on the same paired overpasses (their sum = the basin), late spring (20 Apr - 15 Jun) median and the
year's maximum, both rules (MNDWI > 0 'base' and the strict NIR rule); Kamal Khan box and Chah-nimeh late spring and max.
Writes data/hirmand/years_table.csv.

    python -I src/hirmand_table.py
"""
import csv
import statistics as st
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    by = {}
    for r in csv.DictReader(open(ROOT / "data/hirmand/passes.csv")):
        if r["km2_base"] and r["km2_base"] != "nan":
            by.setdefault(r["body"], {})[r["date"]] = (float(r["km2_base"]), float(r["km2_nir"]))
    east, west = by["gowd_east"], by["gowd_west"]
    both = sorted(set(east) & set(west))
    rows = []
    for y in range(2013, 2027):
        ds = [d for d in both if d.startswith(str(y))]
        sp = [d for d in ds if "04-20" <= d[5:] <= "06-15"]
        tot = {d: (east[d][0] + west[d][0], east[d][1] + west[d][1]) for d in ds}
        def med(v):
            return round(st.median(v), 1) if v else ""
        row = dict(year=y, n_dates=len(ds), n_spring=len(sp),
                   gowd_spring_base=med([tot[d][0] for d in sp]), gowd_spring_strict=med([tot[d][1] for d in sp]),
                   east_spring_base=med([east[d][0] for d in sp]), west_spring_base=med([west[d][0] for d in sp]),
                   gowd_max_base=round(max([tot[d][0] for d in ds]), 1) if ds else "",
                   gowd_max_strict=round(max([tot[d][1] for d in ds]), 1) if ds else "",
                   gowd_max_date=max(ds, key=lambda d: tot[d][1]) if ds else "")
        for b in ("kamalkhan", "chahnimeh"):
            v = by.get(b, {})
            dd = [d for d in v if d.startswith(str(y))]
            spb = [v[d][0] for d in dd if "04-20" <= d[5:] <= "06-15"]
            row[f"{b}_spring"] = med(spb)
            row[f"{b}_max"] = round(max(v[d][0] for d in dd), 1) if dd else ""
            row[f"{b}_n"] = len(dd)
        rows.append(row)
    with open(ROOT / "data/hirmand/years_table.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("year  n  sp | Gowd spring base/strict (east+west) | Gowd max base/strict (date) | KK spring/max | CN spring/max (n)")
    for r in rows:
        print(f"{r['year']} {r['n_dates']:3d} {r['n_spring']:2d} | {r['gowd_spring_base']!s:>6}/{r['gowd_spring_strict']!s:<6} "
              f"({r['east_spring_base']!s:>5}+{r['west_spring_base']!s:<5}) | {r['gowd_max_base']!s:>6}/{r['gowd_max_strict']!s:<6} "
              f"({r['gowd_max_date']}) | {r['kamalkhan_spring']!s:>5}/{r['kamalkhan_max']!s:<5} | {r['chahnimeh_spring']!s:>6}/"
              f"{r['chahnimeh_max']!s:<6} ({r['chahnimeh_n']})")


if __name__ == "__main__":
    main()
