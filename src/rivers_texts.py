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
    aq = {k: w for k, (_, w) in R.AQUASTAT.items()}
    assert (aq["gulf"], aq["caspian"], aq["central"], aq["urmia"], aq["karakum"], aq["east"]) == (46, 15, 29, 5, 3, 2)
    tot = sum(MAJLIS.values())
    mj = {k: round(100 * v / tot) for k, v in MAJLIS.items()}
    assert tot == 109_877 and mj["gulf"] == 52 and mj["central"] == 20
    f = R.fa
    caption = "\n".join([
        "آبِ رودهای ایران کجا می‌رود؟ 🌊🏜️",
        "سه‌چهارمِ خاکِ ایران هیچ راهی به اقیانوس ندارد.",
        "",
        f"۱. فقط حوضهٔ خلیج فارس و دریای عمان ({f(pct['gulf'])}٪ خاکِ ایران) به اقیانوس می‌ریزد.",
        f"۲. {f(pct['caspian'])}٪ به خزر می‌ریزد؛ و خزر، بزرگ‌ترین دریاچهٔ جهان، به هیچ اقیانوسی راه ندارد.",
        f"۳. آبِ {f(sh['closed']['pct'])}٪ خاکِ ایران به دریاچه‌های نمک و کویرها می‌رسد: دریاچهٔ نمک، گاوخونی، بختگان، "
        "دشت کویر، لوت، جازموریان، هامون، ارومیه و قره‌قوم.",
        f"۴. اما نزدیکِ نیمی از آبِ تجدیدپذیرِ ایران ({f(aq['gulf'])}٪ به گفتهٔ فائو) در همان یک‌چهارمی است که به اقیانوس می‌رسد؛ "
        "فلاتِ مرکزی نیمی از خاک را دارد و کمتر از یک‌سومِ آب را.",
        "",
        "اگر می‌خواهید ادامه بدهم، با بازنشر انگیزه بدهید 🙏",
        "برای کسی بفرستید که فکر می‌کند همهٔ رودها به دریا می‌ریزند.",
        "",
        "منابع و روش در اولین کامنت.",
        "#رودخانه #آب #خلیج_فارس #دریای_خزر #کویر",
    ])
    comment = "\n".join([
        "منابع و روش:",
        "• حوضه‌ها: HydroSHEDS (HydroBASINS و HydroRIVERS، WWF؛ لِنر و گریل ۲۰۱۳): هر تکه از خاکِ ایران تا جایی دنبال شد که "
        f"آبش به آن می‌رسد. سهم‌ها: خلیج فارس و دریای عمان {f(pct['gulf'])}٪، خزر {f(pct['caspian'])}٪، فلاتِ مرکزی "
        f"{f(pct['central'])}٪، مرزیِ شرق {f(pct['east'])}٪، ارومیه {f(pct['urmia'])}٪، قره‌قوم {f(pct['karakum'])}٪؛ "
        "هر شش تا کمتر از ۱٪ با مساحت‌های رسمیِ شش حوضهٔ اصلیِ کشور فاصله دارند (Fanack، فائو ۱۹۹۷ و AQUASTAT 2008).",
        f"• آب: فائو (AQUASTAT 2008)، سهمِ حوضه‌ها از آبِ تجدیدپذیرِ کشور: خلیج فارس و دریای عمان {f(aq['gulf'])}٪، خزر "
        f"{f(aq['caspian'])}٪، فلاتِ مرکزی {f(aq['central'])}٪، ارومیه {f(aq['urmia'])}٪، قره‌قوم {f(aq['karakum'])}٪، "
        f"مرزیِ شرق {f(aq['east'])}٪. بیلانِ ۴۵ سالهٔ آبِ کشور تا ۱۳۹۰ (گزارشِ مرکزِ پژوهش‌های مجلس) همین تصویر را می‌دهد: "
        f"خلیج فارس و دریای عمان {f(mj['gulf'])}٪، فلاتِ مرکزی {f(mj['central'])}٪.",
        "• دیواره‌ها حجمِ آب نیستند: بلندیِ هر دیواره به وسعتِ زمینی از ایران بسته است که آبش از آن رود می‌گذرد "
        "(۰٫۱۴ × مساحت به توانِ ۰٫۶، کیلومتر). مدلِ جهانیِ جریانِ رود (GloFAS) برای رودهای سددار، مثلِ کارون در اهواز، "
        "آبی بسیار بیشتر از ایستگاه‌ها می‌دهد؛ برای همین از آن استفاده نشد. اروندرود (بیشترش آبِ دجله و فرات) کشیده نشده.",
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
