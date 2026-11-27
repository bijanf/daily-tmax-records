"""The texts that go with the drying-lakes reel (lakes_fa, «آبِ بختگان کجا رفت؟»): the caption and the first comment
(sources, method, what is drawn, the credits the licences ask for). Every claim is one the film makes, as the independent
audit checked it (checks/lakes_number_audit.md, 27 Nov 2026); the only facts the film does not show are Urmia's levels
behind its two lines, quoted from the two offices that published them. Limits: the caption at most 2,100 UTF-8 bytes and
five hashtags; the comment at most 2,200 characters.

Left out on purpose: any lake area (our classifier reads salt as water), the CRU rain changes (src/rivers_checks/
lakes_basins.py; not on screen, not checked independently), and any weights between low rain and withdrawal (contested).

    python -I src/lakes_texts.py     # outputs/onebit/social/lakes_fa_caption_fa.txt, lakes_fa_first_comment_fa.txt
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import rivers3d as R  # noqa: E402  (fa)

ROOT = Path(__file__).resolve().parents[1]
FILM = ROOT / "outputs" / "onebit" / "lakes" / "film.json"
SOCIAL = ROOT / "outputs" / "onebit" / "social"
# Urmia's level, metres above sea level: the lowest on record, Aban 1404 (Dept. of Environment of West Azerbaijan, Aftab
# News 1051479, 19 Khordad 1405: «حداقل تراز دریاچه نیز در آبان‌ماه سال ۱۴۰۴ با ۱۲۶۹.۴۴ متر»; its ecological level
# 1,274.10 m); Aban 1405 (West Azerbaijan Regional Water Co., IRIB 5963578, 20 Aban 1405: 1,270.60 m, +116 cm on
# mid-Aban 1404; no survey date, the level unchanged since 1 Mehr; Mehr News dates the last survey 30 Mehr, 1,270.59 m)
URMIA_MIN_1404, URMIA_ABAN_1405, URMIA_ECOLOGICAL = 1269.44, 1270.60, 1274.10


def dec(x: float) -> str:
    """1269.44 -> ۱۲۶۹٫۴۴ (the Persian decimal separator)."""
    return R.fa(f"{x:.2f}").replace(".", "٫")


def texts() -> dict:
    F = json.loads(FILM.read_text(encoding="utf-8"))
    sh = F["shares"]
    assert sh["closed"]["pct"] == 63 and sh["caspian"]["pct"] == 11 and sh["gulf"]["pct"] == 26
    sc = {s["key"]: s for s in F["scenes"]}
    f = R.fa
    line_map = f"{f(sh['closed']['pct'])}٪ خاکِ ایران آبش به سوی دریاچه یا کویری بسته می‌رود"
    assert sc["map"]["small"] == line_map                                       # the caption says what the film says
    assert sc["neighbours"]["small"] == "حوضهٔ ارومیه هم بیش از ۹۸٪ در ایران است"
    assert "آبی را می‌گیرد که بالادست باقی بگذارد" in sc["logic"]["small"]
    assert "اواخرِ تابستان و اوایلِ پاییز" in sc["hook"]["small"]
    assert round(100 * (URMIA_ABAN_1405 - URMIA_MIN_1404)) == 116
    assert URMIA_ABAN_1405 < URMIA_ECOLOGICAL
    caption = "\n".join([
        "آبِ بختگان کجا رفت؟ 🏜️",
        "",
        "۱. دریاچه‌های بختگان و طشک در فارس، در تصویرِ ماهواره‌ایِ ۱۳۷۵ آب دارند و در ۱۴۰۵ تقریباً آبی در آن‌ها دیده نمی‌شود "
        "(اواخرِ تابستان و اوایلِ پاییزِ هر دو سال).",
        "۲. دریاچهٔ ارومیه در آبانِ ۱۴۰۴ به کمترین ترازِ ثبت‌شده‌اش رسید و در ۱۴۰۵ بخشی از آبش برگشت؛ هنوز زیرِ ترازِ اکولوژیک است.",
        f"۳. \u061c{line_map}، نه به دریا. دریاچه‌ای مثلِ بختگان آخرِ صف است: آبی را می‌گیرد که بالادست باقی بگذارد. "
        "کم‌بارشی و برداشت، هر دو از سهمش کم می‌کنند؛ سهمِ هر کدام محلِ بحث است.",
        "۴. بالادستِ بختگان و گاوخونی هیچ کشورِ دیگری نیست؛ حوضهٔ ارومیه هم بیش از ۹۸٪ در ایران است.",
        "",
        "بلندیِ دیواره‌ها در ویدیو وسعتِ آبریز در ایران است، نه مقدارِ آب.",
        "",
        "اگر می‌خواهید ادامه بدهم، با بازنشر انگیزه بدهید 🙏",
        "برای کسی بفرستید که می‌پرسد آبِ دریاچه‌ها کجا رفت.",
        "",
        "منابع و روش در اولین کامنت.",
        "#بختگان #دریاچه_ارومیه #گاوخونی #آب #تالاب",
    ])
    comment = "\n".join([
        "منابع و روش:",
        "• تصویرها: Landsat 5، 8 و 9 (USGS)، از Microsoft Planetary Computer؛ برای هر سال میانهٔ کم‌ابرترین صحنه‌های "
        "۲۰ اوت تا ۱۰ اکتبر، با رنگِ طبیعی. مساحتی اندازه نگرفته‌ام: در این تصویرها نمک و آب "
        "گاهی شبیهِ هم‌اند.",
        f"• ترازِ ارومیه: کمترینِ ثبت‌شده {dec(URMIA_MIN_1404)} متر در آبانِ ۱۴۰۴ (ادارهٔ کلِ حفاظتِ محیطِ زیستِ "
        f"آذربایجانِ غربی، به نقلِ آفتاب‌نیوز، ۱۹ خردادِ ۱۴۰۵)؛ {dec(URMIA_ABAN_1405)} متر در آبانِ ۱۴۰۵، "
        f"{f(116)} سانتی‌متر بالاتر از یک سال پیش (شرکتِ آبِ منطقه‌ایِ آذربایجانِ غربی، به نقلِ خبرگزاریِ صداوسیما، "
        f"۲۰ آبانِ ۱۴۰۵). ترازِ اکولوژیک، به گفتهٔ همان ادارهٔ محیطِ زیست، {dec(URMIA_ECOLOGICAL)} متر است.",
        "• حوضه‌ها: HydroSHEDS (HydroBASINS و HydroRIVERS، WWF؛ Lehner و Grill ۲۰۱۳): آبِ هر تکه از خاکِ ایران تا جایی دنبال شد که به آن "
        f"می‌رسد. حوضه‌های بسته (ارومیه، فلاتِ مرکزی، مرزیِ شرق، قره‌قوم) {f(sh['closed']['pct'])}٪ خاکِ ایران‌اند، "
        "همان درصدِ سالنامهٔ آماریِ ۱۳۹۷ (به نقلِ Fanack) و فائو ۱۹۹۷. آبِ کاسپین هم به اقیانوس نمی‌ریزد، اما در این ویدیو "
        "«دریا» شمرده شده است.",
        "• مرزها: سهمِ هر حوضه در ایران با دو مرز (Natural Earth و GMT DCW): بختگان و گاوخونی ۱۰۰٪، ارومیه "
        "۹۸٫۷ تا ۹۹٫۳٪. آبی که تونل‌های کوهرنگ از کارون به زاینده‌رود می‌برند هم از ایران است.",
        "• دیواره‌ها مقدارِ آب نیستند: بلندی (کیلومتر) = ۰٫۱۴ × (مساحتِ آبریز در ایران، کیلومترمربع) به توانِ ۰٫۶.",
        "• ارتفاعِ کوه‌ها ۲۰ برابر بزرگ‌نمایی شده است.",
        "• نقشهٔ رودها با الهام از ویدیوی «رودهای آلمان کجا می‌روند»، از tulparmaps.",
        "تصویرِ زمین: Sentinel-2 cloudless 2016 by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2016, "
        "CC BY 4.0) · Landsat (USGS) · HydroSHEDS (WWF) · SRTM15+ via GMT · Natural Earth · 3D: Blender (open source)",
    ])
    assert "\u061c" + f(sh["closed"]["pct"]) in caption       # «٪» on the number's left, as in item 4 (audit T-3b)
    assert "خزر" not in caption + comment                                       # the owner's rule: «کاسپین», never «خزر»
    return dict(caption=caption, comment=comment)


def main() -> None:
    t = texts()
    cap_b, com_c = len(t["caption"].encode("utf-8")), len(t["comment"])
    tags = t["caption"].count("#")
    print(f"caption {cap_b} bytes, {tags} hashtags; comment {com_c} characters")
    assert cap_b <= 2100 and tags <= 5 and com_c <= 2200, (cap_b, tags, com_c)
    SOCIAL.mkdir(parents=True, exist_ok=True)
    (SOCIAL / "lakes_fa_caption_fa.txt").write_text(t["caption"] + "\n", encoding="utf-8")
    (SOCIAL / "lakes_fa_first_comment_fa.txt").write_text(t["comment"] + "\n", encoding="utf-8")
    print("saved", SOCIAL / "lakes_fa_caption_fa.txt", SOCIAL / "lakes_fa_first_comment_fa.txt")


if __name__ == "__main__":
    main()
