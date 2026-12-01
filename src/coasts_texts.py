"""TWO COASTS (coasts_fa): every word, number and cue of the reel (Persian; {..} is the headline's red key, // breaks lines),
computed from the checked numbers, with the house reading rule (src/shomal3d.py: 1 s + words / 2.5 a second, and 3 s after
the last string). Story approved by the owner 29 Nov 2026; changes since his yes are in feas_coasts/README.md.

    python -I src/coasts_texts.py          # prints each scene's reading time and writes them into outputs/onebit/coasts/film.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from shomal3d import fa, words  # noqa: E402

BUILD = ROOT / "outputs" / "onebit" / "coasts"
A = json.loads((ROOT / "data" / "coasts" / "analysis.json").read_text())
# WMO 1991-2020 (checks: src/coasts_ghcn_check.py; Bushehr's GHCN shortfall is missing wet days, 17.7 against 22.1 a year)
MM = dict(anzali=1713.8, bushehr=260.0, yasuj=816.8)
PLACE_FA = dict(anzali="انزلی", bushehr="بوشهر", yasuj="یاسوج", rasht="رشت", bandarabbas="بندرعباس", kuhrang="کوهرنگ")


def mehr(key: str) -> float:
    """The Persian month of Mehr (23 Sep - 22 Oct) from ERA5 monthly means: 8 days of September, 22 of October."""
    v = A[key]
    return (8 * v[8] + 22 * v[9]) / 30.0


def scenes() -> list[dict]:
    rh_c, rh_g = mehr("H2b_RH700_era5_caspian_sea"), mehr("H2b_RH700_era5_gulf_sea")
    sst, t850 = mehr("sst_caspian_sea"), mehr("t850_caspian_sea")
    assert round(rh_c) == 50 and round(rh_g) == 24 and 0.45 < rh_g / rh_c < 0.52, (rh_c, rh_g)          # «حدودِ نصف»
    assert round(sst) == 24 and round(t850) == 14 and 9.5 < sst - t850 < 10.5, (sst, t850)             # «حدودِ ۱۰ درجه»
    m = {k: v / 1000.0 for k, v in MM.items()}
    assert MM["yasuj"] / MM["bushehr"] > 3.0 and 816.8 / 203.4 > 3.0                                   # «بیش از سه برابر»
    lab = dict(anzali=f"{fa('1.7')} متر", bushehr=f"{fa(round(100 * m['bushehr']))} سانتی‌متر",
               yasuj=f"{fa(round(100 * m['yasuj']))} سانتی‌متر")
    assert lab["bushehr"] == "۲۶ سانتی‌متر" and lab["yasuj"] == "۸۲ سانتی‌متر"
    gauge = lambda k: dict(key=k, name=PLACE_FA[k], m=m[k], label=lab[k])     # noqa: E731
    return [
        dict(key="hook", length=8.5, title="چرا ساحلِ خلیجِ فارس // مثلِ ساحلِ کاسپین // {باران ندارد}؟",
             small=None, small_at=[], pins=["anzali", "bushehr"],          # slower pace (owner 1 Dec): the title says it
             sources="EOX Sentinel-2 2016 · SRTM15+ / GMT"),
        dict(key="gauges", length=7.5, title="بارانِ یک سال، // اگر روی زمین {بماند}", small=None, small_at=[],
             gauges=[gauge("anzali"), gauge("bushehr")], person_m=1.75,
             sources="WMO normals 1991-2020 (IRIMO, via NOAA NCEI)"),
        dict(key="north", length=12.5, title="شمال: {هوای سرد} // روی دریای گرم",
             small="هوا ناپایدار می‌شود و کنارِ ساحل می‌بارد",          # the bars carry the two temperatures (slower pace, 1 Dec)
             small_at=[4.2], pins=[],          # Anzali leaves the frame; Rasht would sit under the card (audit 2)
             bars=dict(title="کاسپین در مهر", unit="درجه", at=2.2, items=[
                 dict(name="سطحِ دریا", v=sst, label=f"{fa(round(sst))} درجه", colour="#2F6E99"),
                 dict(name="هوا، ۱٫۵ کیلومتر بالاتر", v=t850, label=f"{fa(round(t850))} درجه", colour="#B9AE9F", ink="#6E6458")]),
             sources="ERA5 1991-2020 · Nouri et al. 2013 · drawn: wind, cloud, rain"),
        dict(key="south", length=12.0, title="جنوب: هوا // {پایین می‌آید}",
             small="دریا گرم است، ولی ابر بالا نمی‌رود", small_at=[6.2],   # title and chip say the air sinks (slower pace, 1 Dec)
             chips=[dict(text="خط‌های طلایی: هوای پایین‌رو", at=0.8, slot=0)],
             bars=dict(title="رطوبتِ هوا، ۳ کیلومتر بالاتر، مهر", unit="درصد", at=3.4, items=[
                 dict(name="کاسپین", v=rh_c, label=f"{fa(round(rh_c))} درصد", colour="#2F6E99"),
                 dict(name="خلیجِ فارس", v=rh_g, label=f"{fa(round(rh_g))} درصد", colour="#C98A12", ink="#8C5F0B")]),
             sources="ERA5 1991-2020 · Al Senafi 2022 · drawn: lines"),
        dict(key="winter", length=13.5, title="زمستان: {رودباد} // روی خلیجِ فارس",
             small="روزهای پربارش، جریانِ بخار حدودِ دو برابر می‌شود // و رو به کوه می‌رود",      # slower pace (1 Dec)
             small_at=[6.4, 6.4],
             chips=[dict(text="طلایی: رودباد، حدودِ ۱۰ تا ۱۲ کیلومتر بالا", at=0.8, slot=0, until=6.0),
                    dict(text="آبی: جریانِ بخار، روزهای پربارش", at=6.2, slot=0)],
             sources="ERA5 · GHCN Shahrekord · Rousta 2023 · drawn: streaks, line ends, cloud"),
        dict(key="zagros", length=8.5, title="و بیشترش روی {زاگرس} می‌بارد، // نه روی ساحل", small="یاسوج، بیش از سه برابرِ بوشهر",
             small_at=[1.4], gauges=[gauge("bushehr"), gauge("yasuj")], person_m=1.75,
             sources="WMO normals 1991-2020 · Raziei et al. 2008 · drawn: cloud"),
        dict(key="end", length=10.0, title="دریا به‌تنهایی {باران نمی‌سازد}؛ // هوای بالای آن و کوهِ پشتِ ساحل // تصمیم می‌گیرند",
             small="سؤالِ بعدی‌تان چیست؟ // در کامنت بنویسید", small_at=[3.2, 3.2], sources=""),
    ]


def reading(sc: list[dict]) -> None:
    for s in sc:
        full = words(s["title"].replace("//", " ")) + words((s.get("small") or "").replace("//", " "))
        half = sum(words(c["text"]) for c in s.get("chips", [])) + sum(words(PLACE_FA[p]) for p in s.get("pins", []))
        half += sum(words(g["name"]) + words(g["label"]) for g in s.get("gauges", []))
        if "bars" in s:
            half += words(s["bars"]["title"]) + sum(words(b["name"]) + words(b["label"]) for b in s["bars"]["items"])
        # the slower rule (owner, 1 Dec 2026: «still too fast»): 1.5 s + words / 1.8 a second, 4 s after the last string;
        # a scene grows to it in whole frames (the camera holds still after its last key)
        need = 1.5 + (full + 0.5 * half) / 1.8
        last = max([0.0] + list(s.get("small_at", [])) + [c["at"] for c in s.get("chips", [])] + ([s["bars"]["at"]] if "bars" in s else []))
        s["reading"] = dict(words=full + 0.5 * half, need=round(need, 2), last=last)
        import math
        s["length"] = math.ceil(round(max(s["length"], need, last + 4.0) * 25, 6)) / 25
        assert s["length"] >= need - 1e-9, (s["key"], s["length"], need)
        assert s["length"] >= last + 4.0 - 1e-9, (s["key"], s["length"], last)


def apply(F: dict) -> dict:
    sc = scenes()
    reading(sc)
    t = 0.0
    for s in sc:
        s["start"] = round(t, 3)
        t += s["length"]
    F.update(scenes=sc, end=round(t, 3), size=[1080, 1920], fps=25, tag="دو ساحلِ ایران", cover_t=0.4)
    F["places"] = {k: dict(lat=v["lat"], lon=v["lon"], name=PLACE_FA.get(k, v.get("fa", k))) for k, v in F["places"].items()}
    return F


def main() -> None:
    path = BUILD / "film.json"
    F = apply(json.loads(path.read_text(encoding="utf-8")))
    path.write_text(json.dumps(F, ensure_ascii=False), encoding="utf-8")
    for s in F["scenes"]:
        r = s["reading"]
        print(f"{s['key']:7s} {s['start']:6.2f} + {s['length']:5.2f} s: {r['words']:4.1f} words need {r['need']:5.2f} s, last string at {r['last']:.1f} s")
    print(f"end {F['end']:.2f} s")


if __name__ == "__main__":
    main()
