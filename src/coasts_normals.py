"""TWO COASTS (coasts_fa): the official precipitation normals 1991-2020 of Iran's coastal stations, as Iran submitted them
to the WMO (NOAA NCEI composite, the file the Caspian rain reel read: shomal_reel/checks/normals/wmo_1991_2020_composite/
wmo_normals_9120_PRCP.csv), and the same stations' share of the year in each season.

    python -I src/coasts_normals.py      # prints the table; writes data/coasts/normals_coasts.json
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = Path.home() / "Documents" / "shomal_reel" / "checks" / "normals" / "wmo_1991_2020_composite" / "wmo_normals_9120_PRCP.csv"
NORTH = ["BandarAnzali", "Rasht", "Ramsar", "Nowshahr", "Babolsar", "Gorgan"]
SOUTH = ["Abadan", "BushehrCoastal", "BandarDayyer", "BandarLengeh", "KishIsland", "Bandarabbas", "Jask"]
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def main() -> None:
    rows = {}
    with open(SRC, encoding="utf-8", errors="ignore") as f:
        r = csv.reader(f)
        head = [h.strip() for h in next(r)]
        for line in r:
            d = dict(zip(head, (x.strip() for x in line)))
            if d.get("Country") == "Iran" and d.get("Station") in NORTH + SOUTH:
                rows[d["Station"]] = d
    out = {}
    for side, names in (("north", NORTH), ("south", SOUTH)):
        for n in names:
            d = rows[n]
            m = [float(d[k]) for k in MON]
            ann = float(d["Annual"])
            assert abs(sum(m) - ann) < 1.0, (n, sum(m), ann)          # the months add up to the year (as published)
            son = m[8] + m[9] + m[10]
            djf = m[11] + m[0] + m[1]
            out[n] = dict(side=side, id=d["ID"], lat=float(d["Latitude"]), lon=float(d["Longitude"]), annual=ann,
                          months=m, autumn_share=round(son / ann, 3), winter_share=round(djf / ann, 3),
                          wettest=MON[max(range(12), key=lambda i: m[i])])
            print(f"{side:5s} {n:15s} {ann:7.1f} mm  autumn (S-O-N) {100 * son / ann:4.0f} %  winter (D-J-F) {100 * djf / ann:4.0f} %  "
                  f"wettest {out[n]['wettest']}")
    (ROOT / "data" / "coasts").mkdir(parents=True, exist_ok=True)
    (ROOT / "data" / "coasts" / "normals_coasts.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
