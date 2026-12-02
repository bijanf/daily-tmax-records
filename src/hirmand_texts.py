"""«امسال هامون بیشتر آب داشت یا گودِ زره؟» (hirmand_fa): every word, number and cue of the reel (Persian; {..} the
headline's red key, // line breaks), from the checked numbers, with the house reading rule (1 s + words / 2.5 a second, and
3 s after the last string). Story and title approved by the owner on 1 Dec 2026 (feas_hirmand/findings_2026-12-01.md).

Numbers: the Hamoun = the Hamoun reels' reviewed late-spring series (data/hamoun/area_spring.csv, MNDWI > 0, path 157);
Gowd-e Zereh and Chah-nimeh = src/get_hirmand.py (data/hirmand/years_table.csv; Gowd-e Zereh's chart uses the stricter
test, NIR < 0.15 as well, so its damp salt is not counted); both checked with Sentinel-2 (src/hirmand_s2_area.py).
Statements: Alcis StoryMap 2022 and AAN (Mayar, Nov 2023) read in feas_hirmand/src (storymap_data.json, aan.txt); the dam's
opening from Anadolu, 24 Mar 2021 (a Wednesday, «on Wednesday inaugurated»); Chah-nimeh from Akbari et al. 2022 (JGLR 48).

    python -I src/hirmand_texts.py       # prints each scene's reading time and writes them into outputs/onebit/hirmand/film.json
"""
from __future__ import annotations

import csv
import json
import statistics as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from shomal3d import fa, jalali, words  # noqa: E402

BUILD = ROOT / "outputs" / "onebit" / "hirmand"
FA_MONTHS = "فروردین اردیبهشت خرداد تیر مرداد شهریور مهر آبان آذر دی بهمن اسفند".split()


def fa_date(iso: str) -> str:
    y, m, d = jalali(int(iso[:4]), int(iso[5:7]), int(iso[8:10]))
    return f"{fa(d)} {FA_MONTHS[m - 1]}ِ {fa(y)}"


def series() -> dict:
    ham = {int(r["year"]): float(r["mndwi0"]) for r in csv.DictReader(open(ROOT / "data/hamoun/area_spring.csv"))
           if r["window"] == "default"}
    ham_ir = {int(r["year"]): float(r["mndwi0_iran"]) for r in csv.DictReader(open(ROOT / "data/hamoun/area_spring.csv"))
              if r["window"] == "default"}
    yt = {int(r["year"]): r for r in csv.DictReader(open(ROOT / "data/hirmand/years_table.csv"))}
    yrs = list(range(2013, 2027))
    return dict(yrs=yrs, ham=[ham[y] for y in yrs], ham_ir=ham_ir, gowd=[float(yt[y]["gowd_spring_strict"]) for y in yrs],
                gowd_main={y: float(yt[y]["gowd_spring_base"]) for y in yrs},
                cn={y: float(yt[y]["chahnimeh_spring"]) for y in yrs if yt[y]["chahnimeh_spring"]})


def scenes(F: dict) -> list:
    S = series()
    yrs, ham, gowd = S["yrs"], S["ham"], S["gowd"]
    H = dict(zip(yrs, ham))
    Gs = dict(zip(yrs, gowd))
    Gm = S["gowd_main"]
    # every number on screen, checked against the data it rounds
    assert 545 <= H[2026] <= 590, H[2026]                                     # «حدودِ ۵۷۰»
    assert 205 <= S["ham_ir"][2026] <= 235, S["ham_ir"][2026]                 # «حدودِ ۲۲۰ … در خاکِ ایران»
    assert 525 <= Gs[2026] <= 555 and 605 <= Gm[2026] <= 635, (Gs[2026], Gm[2026])   # «۵۴۰ تا ۶۲۰»
    assert 2150 <= H[2020] <= 2250 and Gs[2020] < 1, (H[2020], Gs[2020])       # 1399: «حدودِ ۲٬۲۰۰»; Gowd-e Zereh dry
    assert all(Gs[y] < 1 for y in range(2013, 2022)), Gs                      # «از ۱۳۹۲ تا ۱۴۰۰ … آبِ بازِ چشمگیر نداشت»
    assert Gs[2024] > H[2024] and Gs[2025] > H[2025], (Gs, H)                 # «۱۴۰۳ و ۱۴۰۴: گودِ زره بیشتر از هامون»
    assert H[2025] < 10 and 270 <= Gs[2025] <= 285 and 345 <= Gm[2025] <= 355, (H[2025], Gs[2025], Gm[2025])   # «تقریباً خشک … ۲۸۰ تا ۳۵۰»
    assert H[2021] < 10 and S["cn"][2021] < 90, (H[2021], S["cn"].get(2021))    # 1400 spring: Chah-nimeh 84, before the canal's first water (Dey 1400)                                              # «افت از بهارِ ۱۴۰۰ شروع شد، وقتی هامون هم خشک بود»
    cn_old = [S["cn"][y] for y in range(2014, 2021) if y in S["cn"]]
    cn_low = [S["cn"][y] for y in (2023, 2024, 2025)]
    assert 110 <= min(cn_old) and max(cn_old) <= 130 and all(20 <= v <= 30 for v in cn_low) and 36 <= S["cn"][2026] <= 45, (cn_old, cn_low, S["cn"][2026])
    pw, pg, pc = F["terrains"]["sistan"]["pics"], F["terrains"]["gowd"]["pics"], F["terrains"]["chahnimeh"]["pics"]
    chart = dict(at=1.6, years=[fa(y - 621) for y in yrs], ham=[round(v, 1) for v in ham], gowd=[round(v, 1) for v in gowd],
                 ham_name="هامون", gowd_name="گودِ زره", title="آبِ بازِ بهار (کیلومترِ مربع)")
    # The short cut (the owner, 2 Dec 2026: "start the fixes", after the two-coasts reel, whose opening was also a still
    # map with two pins and a question, started slowly): the hook itself shows the change, and the 1399 and Chah-nimeh
    # scenes are out (118.1 s -> 77.0 s). The 118 s cut: keep = ("hook", "answer", "before", "route", "readings",
    # "chahnimeh", "end") with the hook of commit 385ad33.
    # The hook opens on this year's picture (the title says «امسال», and frame 0 is what a feed shows), crosses back to
    # spring 1399 inside the first 3 s and holds it while the title is still being read (about 3.9 s), so the reader
    # arrives at the date chip while it says 1399; then it crosses forward to this year, where the answer scene goes on.
    keep = ("hook", "answer", "route", "readings", "end")
    return [s_ for s_ in [
        # the chip says which picture is this year: a 1399 picture under «امسال» must not pass for this year (audit 1, F9)
        dict(key="hook", length=8.0, title="امسال هامون بیشتر آب داشت // یا {گودِ زره}؟",
             dates=[fa_date(pw["b"]["date"]) + "، امسال", fa_date(pw["a"]["date"]) + "، شش سال پیش",
                    fa_date(pw["b"]["date"]) + "، امسال"],
             flips=[[1.5, 2.9], [6.4, 7.8]],             # 1405 -> 1399 -> 1405; the chip changes at each crossing's middle
             pins=["hamoun", "gowd"],                    # no small line: the answer scene says whose ground, the end card the dry years
             sources="Landsat 8, 9 (USGS, via Microsoft Planetary Computer)"),
        dict(key="answer", length=9.0, title="جواب: سطحِ آبِ هر دو // تقریباً {هم‌اندازه}",
             bars=dict(at=0.8, title="بهارِ ۱۴۰۵، کیلومترِ مربع",
                       items=[dict(name="هامون", v=round(H[2026]), label="حدودِ ۵۷۰", colour="#2F6E99"),
                              dict(name="گودِ زره", v=round((Gs[2026] + Gm[2026]) / 2), label="۵۴۰ تا ۶۲۰", colour="#A03129")]),
             small="هامون: حدودِ ۲۲۰ در ایران، بقیه در افغانستان // گودِ زره: همه در افغانستان", small_at=[3.0, 4.6],
             sources="Landsat (USGS) · the Hamoun reels' measure"),
        dict(key="before", length=11.0, title="۱۳۹۹: هامون {پرآب}، // گودِ زره تقریباً خشک",
             small=fa_date(pw["a"]["date"]) + ": هامون حدودِ ۲٬۲۰۰ کیلومترِ مربع // "
                   "شیله، راهِ طبیعی به گودِ زره، // فقط در سیلاب‌های خیلی بزرگ آب می‌برد (AAN)",
             small_at=[1.6, 3.6, 3.6],
             pins=["hamoun99", "gowd"], sources="Landsat 8 (USGS)"),
        dict(key="chart", length=10.0, title="۱۳۹۲ تا ۱۴۰۵: // آبِ بازِ {بهار}",
             chart=chart, small="۱۴۰۴: هامون تقریباً خشک؛ گودِ زره ۲۸۰ تا ۳۵۰، // بیشترش مانده از ۱۴۰۳", small_at=[4.2, 4.2],
             sources="Landsat (USGS); Gowd-e Zereh: stricter water test, damp salt not counted"),
        dict(key="route", length=13.5, title="از ۱۴۰۰، سیلابِ {کمال‌خان} // به جنوب هم رفت",
             small="۴ بارِ بزرگ، با سیلابِ سدِ کمال‌خان (افغانستان)، // مسیرِ جنوبی آب گرفت و آبِ گودِ زره پهن‌تر شد",
             small_at=[1.4, 1.4], dates=[fa_date(pg["a"]["date"]), fa_date(pg["b"]["date"])], flip=[6.6, 8.0],
             chips=[dict(text="طلایی: مسیرِ جنوبی (نقشه‌ی الکیس)", at=5.0, slot=0)],
             pins=["gowd2"], route=4.6,
             sources="Landsat (USGS) · route: Alcis 2022 · dam: Anadolu, 24 Mar 2021"),
        dict(key="readings", length=15.0, title="یک مسیر، {دو روایت}",
             small="الکیس (۱۴۰۱) و تهران (به نقلِ AAN): // کانالی تازه که ایران را دور می‌زند // "
                   "افغانستان (به نقلِ AAN): سرریزِ سد، برای احیای گودِ زره // "
                   "ماهواره مساحت را می‌بیند، نه حجم و نیّت را",
             small_at=[1.2, 1.2, 4.6, 7.6], date=fa_date(pg["b"]["date"]), route=0.0, pins=["gowd2"],
             sources="Alcis StoryMap 2022 (1401) · Afghanistan Analysts Network, Nov 2023 (1402)"),
        dict(key="chahnimeh", length=13.0, title="سمتِ ایران: // {چاه‌نیمه‌ها}",
             small="مخزن‌هایی که آبِ رودِ سیستان را برمی‌دارند // "
                   "بهارهای سنجیده‌ی ۱۳۹۳ تا ۱۳۹۹: ۱۱۰ تا ۱۳۰ کیلومترِ مربع // از ۱۴۰۲: حدودِ ۲۵ تا ۴۰ // "
                   "افت از بهارِ ۱۴۰۰، پیش از آبِ مسیرِ جنوبی؛ // هامون هم تقریباً خشک",
             small_at=[1.4, 3.6, 3.6, 6.0, 6.0], dates=[fa_date(pc["a"]["date"]), fa_date(pc["b"]["date"])], flip=[4.2, 5.6],
             pins=["chahnimeh"], sources="Landsat (USGS) · Akbari et al. 2022, J. Great Lakes Res."),
        dict(key="end", length=9.5, title="امسال: تقریباً {هم‌اندازه}؛ // ۱۳۹۲ تا ۱۴۰۰، گودِ زره تقریباً خشک بود",
             small="در ۱۴۰۳ بارانِ محلی هم سهم داشت // سؤالِ بعدی‌تان؟ در کامنت بنویسید", small_at=[2.6, 4.4],
             sources=""),
    ] if s_["key"] in keep]


def reading(sc: list) -> None:
    for s in sc:
        full = words(s["title"].replace("//", " ")) + words((s.get("small") or "").replace("//", " "))
        half = sum(words(c["text"]) for c in s.get("chips", [])) + sum(words(d) for d in s.get("dates", [])) + words(s.get("date"))
        if "chart" in s:
            half += 6
        if "bars" in s:
            half += 2 * len(s["bars"]["items"]) + words(s["bars"]["title"])
        need = 1.5 + (full + 0.5 * half) / 1.8          # the slower rule (owner, 1 Dec 2026: «still too fast»)
        last = max([0.0] + list(s.get("small_at", [])) + [c["at"] for c in s.get("chips", [])] + ([s["chart"]["at"]] if "chart" in s else [])
                   + ([s["bars"]["at"]] if "bars" in s else []))
        s["reading"] = dict(words=full + 0.5 * half, need=round(need, 2), last=last)
        import math
        s["length"] = max(s["length"], math.ceil(max(need, last + 4.0) * 2) / 2)      # grows to the reading rule, in 0.5 s steps
        s["length"] = math.ceil(round(s["length"] * 25, 6)) / 25     # whole frames, so the music covers every frame (mux check)
        assert s["length"] >= need - 1e-9, (s["key"], s["length"], need)
        assert s["length"] >= last + 4.0 - 1e-9, (s["key"], s["length"], last)
        if "flips" in s:                                 # the last picture stands a moment, and each date long enough to be read
            assert len(s["dates"]) == len(s["flips"]) + 1 and s["length"] >= s["flips"][-1][1] + 0.9, s["key"]
            mids = [0.0] + [(a + b) / 2 for a, b in s["flips"]] + [s["length"]]
            assert all(mids[j + 1] - mids[j] >= 1.5 for j in range(len(mids) - 1)), (s["key"], mids)


def apply(F: dict) -> dict:
    sc = scenes(F)
    reading(sc)
    t = 0.0
    for s in sc:
        s["start"] = round(t, 3)
        t += s["length"]
    F.update(scenes=sc, end=round(t, 3), size=[1080, 1920], fps=25, tag="هامون و گودِ زره", cover_t=8.6)   # after the last crossing: this year's picture under «امسال»
    F["places"] = dict(hamoun=dict(lat=31.25, lon=61.27, name="هامون"), gowd=dict(lat=29.92, lon=62.22, name="گودِ زره"),
                       kamalkhan=dict(lat=30.322, lon=61.873, name="سدِ کمال‌خان"),
                       hamoun99=dict(lat=31.10, lon=61.30, name="هامون"),                  # on the 1399 water (pic a)
                       gowd2=dict(lat=29.945, lon=62.12, name="گودِ زره"), chahnimeh=dict(lat=30.79, lon=61.63, name="چاه‌نیمه‌ها"))
    return F


def main() -> None:
    path = BUILD / "film.json"
    F = apply(json.loads(path.read_text(encoding="utf-8")))
    path.write_text(json.dumps(F, ensure_ascii=False), encoding="utf-8")
    for s in F["scenes"]:
        r = s["reading"]
        print(f"{s['key']:9s} {s['start']:6.2f} + {s['length']:5.2f} s: {r['words']:4.1f} words need {r['need']:5.2f} s, last string at {r['last']:.1f} s")
    print("dates:", [s.get("dates") or s.get("date") for s in F["scenes"]], "end", F["end"])


if __name__ == "__main__":
    main()
