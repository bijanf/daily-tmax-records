"""HIRMAND (hirmand_fa): one timeline per overpass date of the canal strip, the Shela strip, Kamal Khan's box and
Gowd-e Zereh (data/hirmand/passes.csv, MNDWI > 0 'base' and strict NIR rule), to test the route of Gowd-e Zereh's
water by timing (advisor, 1 Dec 2026): does the canal carry water before or while the basin fills?

    python -I src/hirmand_timeline.py 2021-10-01 2022-12-31      # rows within the window, dates of any body
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BODIES = ["canal", "shela", "kamalkhan", "gowd"]


def main() -> None:
    a, b = sys.argv[1], sys.argv[2]
    rows = {}
    for r in csv.DictReader(open(ROOT / "data/hirmand/passes.csv")):
        if r["body"] in BODIES and r["km2_base"] and a <= r["date"] <= b:
            rows.setdefault(r["date"], {})[r["body"]] = (float(r["km2_base"]), float(r["km2_nir"]), float(r["clear"]))
    print(f"{'date':10s} " + " ".join(f"{x:>18s}" for x in BODIES))
    for d in sorted(rows):
        cells = []
        for x in BODIES:
            v = rows[d].get(x)
            cells.append(f"{v[0]:7.1f}/{v[1]:6.1f} c{v[2]:.2f}" if v else " " * 18)
        print(f"{d:10s} " + " ".join(f"{c:>18s}" for c in cells))


if __name__ == "__main__":
    main()
