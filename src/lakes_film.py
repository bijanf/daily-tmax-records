"""The drying-lakes version of the rivers reel (lakes_fa, «آبِ بختگان کجا رفت؟»): its clock, words, places and the
Blender keys of its map scenes, written to outputs/onebit/lakes/film.json. The owner, 27 Nov 2026: "yes rework it around
the drying lakes", after asking why it should matter that Iran's water does not reach the ocean. The Hamoun reel's most
liked comment asked who withheld the water of the lakes with no neighbour upstream; this film's answer is the map.

What it may say (and why; the independent audit of 27 Nov 2026, checks/lakes_number_audit.md, and its fixes):
- Pictures: dated satellite pictures only (src/lakes_pictures.py; no area from our classifier, which reads salt as water),
  each year's own pixels from every Landsat path that sees the lake (P3: Tashk's «۱۴۰۵» had been 1404's), scenes of
  20 Aug-10 Oct, so «اواخرِ تابستان و اوایلِ پاییز» (P4: 21 Aug 2026 is 30 Mordad, 8 Oct 16 Mehr).
- Urmia: Aban 1404 the lowest level on record, 1,269.44 m (the Dept. of Environment of West Azerbaijan, Aftab News,
  19 Khordad 1405, which says «حداقل تراز»; so «تراز», not «سطح», which reads as area); in 1405 part of it came back,
  1,270.60 m in mid-Aban 1405, +1.16 m (West Azerbaijan Regional Water Co., IRIB, 20 Aban 1405).
- «۶۳٪»: the land whose water runs to a closed lake or desert (Urmia, the central plateau, the east, the Karakum; the
  colours the map draws). Not 74 %: that counts the Caspian as a closed lake, while the film calls it a sea
  («دریای کاسپین») and leaves its basin uncoloured (M2). «می‌رود», not «می‌رسد»: the route, not today's arrival (M3). The line opens with the land, not «آبِ ۶۳٪», which
  reads as "63 % of the water" (the closed basins hold 28-39 % of it; the re-audit's R-M2b).
- The walls are catchment area, not water: the chip says so in both scenes that stand on them close (W1).
- No other country upstream of Bakhtegan and Gavkhouni: 100 % of both basins in Iran by both borders (the Kuhrang
  tunnels' Karun water is Iranian too); Urmia's basin over 98 % in Iran (98.7 % GMT DCW, 99.3 % Natural Earth), so not
  «هیچ کشوری» for Urmia (src/rivers_checks/lakes_basins.py).
- The lake gets the water upstream leaves, with no «فقط» (rain falls on the lake too, L1). Cause: both low rain and
  withdrawal take from the lake's share, no weights (the owner's public answer under the Hamoun reel: "drought and
  withdrawal together, shares contested"; CRU rain over these basins 1971-2000 to 2001-2025: -6, -2 and -8 %, but
  warming raises evaporation and runoff answers rain more than in proportion).

    python -I src/lakes_film.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import rivers3d as R  # noqa: E402  (shares, places, words, fa, COLOURS)

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "outputs" / "onebit" / "lakes"
PICS = BUILD / "pics"


def scenes(sh: dict) -> list[dict]:
    closed = R.fa(sh["closed"]["pct"])                      # the closed basins the map colours, not the Caspian (M2)
    assert closed == "۶۳" and sh["closed"]["pct"] + sh["caspian"]["pct"] + sh["gulf"]["pct"] == 100
    walls = "بلندیِ دیواره: وسعتِ آبریز در ایران، نه مقدارِ آب"        # W1: as the rivers reel's hook chip
    return [
        dict(key="hook", length=7.5, sat=dict(before="bakhtegan_1996", after="bakhtegan_2026", wipe=(0.8, 2.6),
                                              before_label="۱۳۷۵", after_label="۱۴۰۵"),
             title="آبِ {بختگان} کجا رفت؟",
             small="دریاچه‌های بختگان و طشک، فارس // تصویرِ ماهواره، اواخرِ تابستان و اوایلِ پاییز",
             small_at=[1.0, 2.8], sources="Landsat 5, 8, 9 (USGS, via Microsoft Planetary Computer)"),
        # the full lake of 1377 stays a whole second before the wipe (it was 0.4 s, too short to read the year)
        dict(key="urmia", length=8.5, sat=dict(before="urmia_1998", after="urmia_2025", then="urmia_2026", wipe=(1.0, 2.6),
                                               then_at=(5.2, 6.2), before_label="۱۳۷۷", after_label="۱۴۰۴",
                                               then_label="۱۴۰۵"),
             title="{ارومیه} هم", small="آبانِ ۱۴۰۴: کمترین ترازِ ثبت‌شده // ۱۴۰۵: بخشی برگشت",
             small_at=[2.6, 5.4], sources="Landsat (USGS) · W. Azerbaijan Regional Water Co. & Dept. of Environment"),
        dict(key="map", length=11.5, title="آبِ این دریاچه‌ها // {راهی به دریا} ندارد",
             small=f"{closed}٪ خاکِ ایران آبش به سوی دریاچه یا کویری بسته می‌رود", small_at=[2.6],
             chips=[dict(text=walls, at=4.4)],
             pins=[("bakhtegan", 1.0), ("urmia", 1.4), ("gavkhouni", 1.8), ("namak", 2.4), ("jazmurian", 3.0), ("hamun", 3.6)],
             sources="HydroBASINS (WWF) · FAO 1997 · Iran Statistical Yearbook 1397 (via Fanack)"),
        # the chip stays on through the cut: the close view stands tall blue walls over a dry Bakhtegan (W1)
        dict(key="logic", length=11.0, title="دریاچه، {آخرِ صف} است",
             small="آبی را می‌گیرد که بالادست باقی بگذارد // کم‌بارشی و برداشت، هر دو از سهمش کم می‌کنند",
             small_at=[1.4, 4.4], chips=[dict(text=walls, at=-1.0)], pins=[("bakhtegan", 0.6)], sources="HydroRIVERS (WWF)"),
        # Bakhtegan's and Gavkhouni's basins lie wholly in Iran by both borders (Natural Earth, GMT's DCW); Urmia's
        # 98.7 % (DCW) to 99.3 % (Natural Earth): HydroSHEDS puts a strip of 378-679 km2 on the Turkish side, so Urmia
        # gets «بیش از ۹۸٪», not «هیچ کشوری» (src/rivers_checks/lakes_basins.py, 27 Nov 2026)
        dict(key="neighbours", length=10.0, title="بالادستِ بختگان و گاوخونی // {هیچ کشورِ دیگری} نیست",
             small="حوضهٔ ارومیه هم بیش از ۹۸٪ در ایران است", small_at=[2.8],
             pins=[("bakhtegan", 0.6), ("gavkhouni", 0.9), ("urmia", 1.2)], sources="HydroBASINS (WWF) · Natural Earth · GMT DCW"),
        dict(key="end", length=8.0, title="اگر می‌خواهید ادامه بدهم، // {با بازنشر انگیزه بدهید}",
             small="برای کسی بفرستید که می‌پرسد آبِ دریاچه‌ها کجا رفت", small_at=[2.0], sources=""),
    ]


# the map scenes' camera and colours (rivers_blender.py reads these from film.json): the camera keys are
# [scene, seconds into it (None: its end), lon, lat, distance km, azimuth, elevation, vertical fov]
MAP = [53.7, 31.9, 6050.0, 180.0, 52.0, 33.0]
BLENDER = dict(
    cam=[["map", 0.0, 53.6, 31.8, 6400.0, 182.0, 54.0, 33.0], ["map", None, 53.7, 31.9, 6050.0, 180.0, 52.0, 33.0],
         ["logic", 2.5, 53.4, 30.4, 3700.0, 192.0, 52.0, 33.0], ["logic", None, 53.5, 30.5, 3500.0, 188.0, 53.0, 33.0],
         ["neighbours", 2.5, 53.7, 32.5, 6300.0, 180.0, 52.0, 33.0], ["end", None, 53.7, 31.9, 6150.0, 178.0, 53.0, 33.0]],
    # the closed basins' colour runs to their lakes in the map scene; the ocean's and the Caspian's stay uncoloured
    fronts=dict(urmia=["map", 0.6, 2.6], central=["map", 1.0, 5.0], east=["map", 3.0, 5.0], karakum=["map", 3.4, 5.4]),
    # the walls stand from the map's first frame: a window just before it (0.00-0.01 s left the first frame without
    # walls, height factor 0 at t = 0, so they popped in one frame late; seen in the finished film, 27 Nov 2026)
    grow=["map", -0.02, -0.01],
    blender_scenes=["map", "logic", "neighbours", "end"])


def film() -> dict:
    sh = R.shares()
    pl = R.places()
    sc = scenes(sh)
    R.reading(sc, pl)
    t = 0.0
    for s in sc:
        s["start"] = round(t, 3)
        t += s["length"]
    pics = json.loads((PICS / "pics.json").read_text())
    out = dict(size=[1080, 1920], fps=25, look="day", palette={"day": {k: v[0] for k, v in R.COLOURS.items()},
               "dark": {k: v[1] for k, v in R.COLOURS.items()}}, colours={k: v[0] for k, v in R.COLOURS.items()},
               scenes=sc, end=round(t, 3), places=pl, shares=sh, pics=pics, blender=BLENDER, tally=[])
    BUILD.mkdir(parents=True, exist_ok=True)
    (BUILD / "film.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for s in sc:
        r = s["reading"]
        print(f"{s['key']:11s} {s['start']:6.2f} + {s['length']:5.2f} s: {r['words']:4.1f} words need {r['need']:5.2f} s, last at {r['last']:.1f} s")
    print(f"end {t:.2f} s")
    return out


if __name__ == "__main__":
    film()
