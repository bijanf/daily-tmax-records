"""The texts that go with the rivers reel (rivers_fa, «آبِ رودهای ایران کجا می‌رود؟»): the caption and the first comment
(sources, method, what is drawn, the credits the licences ask for, and the idea's credit to tulparmaps). Every number comes
from the film's own file (outputs/onebit/rivers/film.json, src/rivers3d.py) or from a source quoted in src/rivers3d.py,
and is asserted here. Limits: the caption at most 2,100 UTF-8 bytes and five hashtags; the comment at most 2,200
characters.

Left out on purpose: any river flow in m3/s (GloFAS v4 gave the Karun at Ahvaz about 550 m3/s for 1387-1395 where the GRDC
gauge record has every year under 400, and 26 m3/s in the Zayandeh Rud at Isfahan, 1997-2020: src/rivers_checks/
glofas_points.py); the water year 1404-05 (a normal year by both the Ministry of Energy and IRIMO; not part of this film).

    python -I src/rivers_texts.py     # outputs/onebit/social/rivers_fa_caption_fa.txt, rivers_fa_first_comment_fa.txt
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import rivers3d as R  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SOCIAL = ROOT / "outputs" / "onebit" / "social"
MAJLIS = dict(gulf=56_929, caspian=22_465, central=22_290, urmia=5_071, karakum=1_675, east=1_447)   # million m3 a year


def texts() -> dict:
    F = json.loads((R.BUILD / "film.json").read_text(encoding="utf-8"))
    sh = F["shares"]
    pct = {k: sh[k]["pct"] for k in R.DEST}
    assert (pct["gulf"], pct["caspian"], pct["central"], pct["east"], pct["urmia"], pct["karakum"]) == (26, 11, 51, 6, 3, 3), pct
    assert sh["closed"]["pct"] == 63 and sh["no_ocean"]["pct"] == 74
    # the official areas (Iran Statistical Yearbook 1397 via Fanack): the same whole percents as HydroSHEDS'
    off = R.OFFICIAL_KM2
    off_pct = {k: round(100 * v / sum(off.values())) for k, v in off.items()}
    assert off_pct == dict(gulf=26, caspian=11, urmia=3, central=51, east=6, karakum=3), off_pct
    aq = {k: w for k, (_, w) in R.AQUASTAT.items()}
    assert (aq["gulf"], aq["caspian"], aq["central"], aq["urmia"], aq["karakum"], aq["east"]) == (46, 15, 29, 5, 3, 2)
    aq_closed = aq["urmia"] + aq["central"] + aq["east"] + aq["karakum"]
    assert aq_closed == 39
    tot = sum(MAJLIS.values())
    mj = {k: round(100 * v / tot) for k, v in MAJLIS.items()}
    mj_closed = round(100 * (MAJLIS["central"] + MAJLIS["urmia"] + MAJLIS["karakum"] + MAJLIS["east"]) / tot)
    assert tot == 109_877 and (mj["gulf"], mj["caspian"], mj["central"], mj_closed) == (52, 20, 20, 28)
    ws = {x["key"]: (x["wlo"], x["whi"]) for x in F["tally"]}
    assert ws == dict(gulf=(46, 52), caspian=(15, 20), closed=(28, 39)), ws
    # GloFAS against the Ahvaz gauge (GRDC 2423500 via UNH Composite Runoff: "Mean Discharge: 575 m3/s", 1965-1984)
    import pandas as pd
    gp = pd.read_csv(ROOT / "outputs" / "onebit" / "rivers" / "checks" / "glofas_points.csv").set_index("gauge")
    assert gp.loc["Karun at Ahvaz", "mean_1997_2020"] > 575.0
    # the Shatt al-Arab: share of its catchment inside Iran (src/get_rivers.py iranup: 165,332 of 829,645 km2)
    assert round(100 * (1 - 165_332 / 829_645)) == 80
    f = R.fa
    caption = "\n".join([
        "آبِ رودهای ایران کجا می‌رود؟ 🌊🏜️",
        "سه‌چهارمِ خاکِ ایران هیچ راهی به اقیانوس ندارد.",
        "",
        f"۱. فقط حوضهٔ خلیج فارس و دریای عمان، {f(pct['gulf'])}٪ خاکِ ایران، به اقیانوس می‌ریزد.",
        f"۲. از خاکِ ایران {f(pct['caspian'])}٪ آبش به خزر می‌ریزد؛ و آبِ خزر، بزرگ‌ترین دریاچهٔ جهان، به هیچ اقیانوسی نمی‌ریزد.",
        f"۳. از خاکِ ایران {f(sh['closed']['pct'])}٪ آبش به دریاچه‌های نمک و کویرها می‌رسد: دریاچهٔ نمک، گاوخونی، بختگان، "
        "دشت کویر، لوت، جازموریان، هامون و ارومیه، و قره‌قومِ ترکمنستان.",
        f"۴. اما حدودِ نیمی از آبِ تجدیدپذیرِ ایران ({f(ws['gulf'][0])} تا {f(ws['gulf'][1])}٪ در دو برآوردِ رسمی) در همان "
        f"یک‌چهارمی است که به اقیانوس می‌رسد؛ و حوضه‌های بسته، با {f(sh['closed']['pct'])}٪ خاک، حدودِ یک‌سومِ آب را دارند.",
        "",
        "این نقشه راهِ طبیعیِ آب است؛ بسیاری از این دریاچه‌ها و تالاب‌ها امروز کم‌آب یا خشک‌اند.",
        "",
        "اگر می‌خواهید ادامه بدهم، با بازنشر انگیزه بدهید 🙏",
        "برای کسی بفرستید که فکر می‌کند همهٔ رودها به دریا می‌ریزند.",
        "",
        "منابع و روش در اولین کامنت.",
        "#رودخانه #آب #خلیج_فارس #دریای_خزر #کویر",
    ])
    comment = "\n".join([
        "منابع و روش:",
        "• حوضه‌ها: HydroSHEDS (HydroBASINS و HydroRIVERS، WWF؛ Lehner و Grill ۲۰۱۳): هر تکه از خاکِ ایران تا جایی دنبال شد "
        "که آبش به آن می‌رسد. سهم‌ها همان درصدهای گردِ رسمی‌اند: خلیج فارس و دریای عمان "
        f"{f(pct['gulf'])}٪، خزر {f(pct['caspian'])}٪، فلاتِ مرکزی {f(pct['central'])}٪، مرزیِ شرق {f(pct['east'])}٪، "
        f"ارومیه {f(pct['urmia'])}٪، قره‌قوم {f(pct['karakum'])}٪ (سالنامهٔ آماریِ ۱۳۹۷ به نقلِ Fanack؛ فائو ۱۹۹۷). "
        "مرزِ فلاتِ مرکزی و مرزیِ شرق در شرقِ ایران با خطِ ۶۰٫۶ درجهٔ شرقی گذاشته شد.",
        "• آب: سهمِ هر حوضه از آبِ تجدیدپذیر (رود و آبِ زیرزمینی، میانگینِ بلندمدت) در دو برآوردِ رسمی: فائو (AQUASTAT 2008): "
        f"خلیج فارس و دریای عمان {f(aq['gulf'])}٪، خزر {f(aq['caspian'])}٪، حوضه‌های بسته {f(aq_closed)}٪ (فلاتِ مرکزی "
        f"{f(aq['central'])}٪)؛ بیلانِ ۴۵ سالهٔ منابع و مصارفِ آبِ کشور تا سالِ آبیِ ۱۳۸۹–۹۰ (دنیای اقتصاد، ۳۱ خرداد ۱۴۰۲، "
        f"به نقل از گزارشِ مرکزِ پژوهش‌های مجلس): {f(mj['gulf'])}٪، {f(mj['caspian'])}٪ و {f(mj_closed)}٪ (فلاتِ مرکزی "
        f"{f(mj['central'])}٪). نوارِ ویدیو هر دو را نشان می‌دهد. سهمِ خاک از HydroSHEDS است و سهمِ آب از این دو منبع.",
        "• این نقشه راهِ طبیعیِ آب است؛ بسیاری از این دریاچه‌ها و تالاب‌ها امروز کم‌آب یا خشک‌اند.",
        "• دیواره‌ها مقدارِ آب نیستند: بلندی (کیلومتر) = ۰٫۱۴ × (مساحتِ آبریز در ایران، کیلومترمربع) به توانِ ۰٫۶. "
        "مدلِ جهانیِ جریانِ رود (GloFAS) برای کارون در اهواز در ۱۹۹۷ تا ۲۰۲۰ آبی بیشتر از میانگینِ ایستگاهِ اهواز در ۱۹۶۵ "
        "تا ۱۹۸۴ (GRDC، ۵۷۵ مترمکعب در ثانیه) می‌دهد؛ برای همین از آن استفاده نشد.",
        "• اروندرود کشیده نشده: ۸۰٪ آبریزش بیرون از ایران است.",
        "• ارتفاعِ کوه‌ها ۲۰ برابر بزرگ‌نمایی شده است.",
        "• ایده از ویدیوی «رودهای آلمان کجا می‌روند»، از tulparmaps.",
        "تصویرِ زمین: Sentinel-2 cloudless 2016 by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2016, "
        "CC BY 4.0) · HydroSHEDS (WWF) · SRTM15+ via GMT · Natural Earth · 3D: Blender (open source)",
    ])
    return dict(caption=caption, comment=comment)


def main() -> None:
    t = texts()
    cap_b, com_c = len(t["caption"].encode("utf-8")), len(t["comment"])
    tags = t["caption"].count("#")
    print(f"caption {cap_b} bytes, {tags} hashtags; comment {com_c} characters")
    assert cap_b <= 2100 and tags <= 5 and com_c <= 2200, (cap_b, tags, com_c)
    SOCIAL.mkdir(parents=True, exist_ok=True)
    (SOCIAL / "rivers_fa_caption_fa.txt").write_text(t["caption"] + "\n", encoding="utf-8")
    (SOCIAL / "rivers_fa_first_comment_fa.txt").write_text(t["comment"] + "\n", encoding="utf-8")
    print("saved", SOCIAL / "rivers_fa_caption_fa.txt", SOCIAL / "rivers_fa_first_comment_fa.txt")


if __name__ == "__main__":
    main()
