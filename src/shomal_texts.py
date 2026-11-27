"""The texts that go with the Caspian rain reel (shomal_fa, «یک کوه، دو دنیا»): the caption and the first comment (sources,
method, what is drawn, the credits the licences ask for). Every number comes from the film's own file (outputs/onebit/
shomal/film.json, src/shomal3d.py) or from a check in src/shomal_checks/, and is asserted here against it.
Limits: the caption at most 2,100 UTF-8 bytes and five hashtags; the comment at most 2,200 characters.

Left out on purpose: "rain falls less with height on the north slope" (two mountain stations and Khalili 1973 say so for
the central Alborz, other sources disagree; not a general law); "the longest fetch makes Gilan wettest" (an inference);
any cloud height or sea temperature in degrees (not measured for the film).

    python -I src/shomal_texts.py     # outputs/onebit/social/shomal_fa_caption_fa.txt, shomal_fa_first_comment_fa.txt
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import shomal3d as S  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SOCIAL = ROOT / "outputs" / "onebit" / "social"


def texts() -> dict:
    F = json.loads((S.BUILD / "film.json").read_text(encoding="utf-8"))
    W = F["wmo"]
    sc = {s["key"]: s for s in F["scenes"]}
    g = {x["key"]: x for x in sc["gauges"]["gauges"]}
    assert g["anzali"]["label"] == "۱٫۷ متر" and g["tehran"]["label"] == "۲۴ سانتی‌متر" and g["semnan"]["label"] == "۱۴ سانتی‌متر"
    seas = sc["autumn"]["seasons"]["share"]
    assert 0.44 < seas["autumn"] < 0.50
    assert F["veil"]["days"] == 246
    jy, jm, jd = S.jalali(*map(int, F["sat_day"].split("-")))
    sat = f"{S.fa(jd)} {S.FA_MONTHS[jm - 1]} {S.fa(jy)}"
    assert sat == "۲۳ مرداد ۱۳۹۷"
    an, te, se = (S.fa(f"{W[k]['year']:,.0f}".replace(",", "٬")) for k in ("anzali", "tehran", "semnan"))
    assert (an, te, se) == ("۱٬۷۱۴", "۲۳۹", "۱۳۷")

    caption = "\n".join([
        "یک کوه، دو دنیا ⛰️🌧️",
        "چرا شمالِ ایران سبز و بارانی است و آن‌سوی البرز، خاک و آفتاب؟",
        "",
        "۱. دریای کاسپین بخار می‌دهد. روزها نسیمِ دریا هوای مرطوب را به سوی کوه می‌برد و شب‌ها بادی ضعیف به سوی دریا می‌وزد "
        "(ایستگاه‌های ساحلیِ مازندران، تابستان‌های ۲۰۰۱ تا ۲۰۲۰).",
        "۲. البرز هوا را بالا می‌برد؛ هوا سرد می‌شود، بخار ابر می‌شود و می‌بارد. آن‌سوی کوه، هوای خشک پایین می‌آید.",
        "۳. در پاییز دریا هنوز از هوا گرم‌تر است و هوای خنک‌تر از شمال می‌رسد: تقریباً نیمِ بارشِ سالِ انزلی در پاییز است.",
        f"۴. بارشِ یک سال در انزلی ({an} میلی‌متر)، اگر روی زمین بماند، ۱٫۷ متر آب می‌شود؛ تهران (مهرآباد) ۲۴ سانتی‌متر و سمنان ۱۴.",
        "۵. جنگلِ هیرکانی تقریباً تا همان ارتفاعی بالا می‌آید که ابرهای صبح‌های تابستان می‌رسند "
        "(۲۴۶ صبحِ تابستان در تصاویرِ ماهواره، ۲۰۱۷ تا ۲۰۲۲).",
        "",
        f"ابرِ اولِ ویدیو، تصویرِ واقعیِ ماهواره است: {sat}.",
        "",
        "اگر می‌خواهید ادامه بدهم، با بازنشر انگیزه بدهید 🙏 با هم آگاهی را بیشتر می‌کنیم.",
        "برای کسی بفرستید که شمال را دوست دارد.",
        "",
        "منابع و روش در اولین کامنت.",
        "#شمال #جنگل_هیرکانی #البرز #گیلان #مازندران",
    ])
    comment = "\n".join([
        "منابع و روش:",
        f"• بارش: نرمال‌های اقلیمیِ ۱۹۹۱ تا ۲۰۲۰ که سازمانِ هواشناسیِ ایران به WMO داده (بایگانیِ NOAA NCEI): انزلی {an}، "
        f"تهران (مهرآباد) {te}، سمنان {se} میلی‌متر در سال (شمالِ تهران پرباران‌تر است). سهمِ پاییز در انزلی حدودِ ۴۶ تا ۴۹٪ "
        "(ماه‌ها بر حسبِ روز تقسیم و با داده‌ی روزانه‌ی GHCN بررسی شد).",
        "• نسیمِ دریا: گزارش‌های ساعتی و سه‌ساعتیِ NOAA ISD، تابستان‌های ۲۰۰۱ تا ۲۰۲۰ (رامسر، بابلسر و رشت ۲۰ تابستان، نوشهر ۱۷، "
        "فرودگاهِ ساری ۱۳): روز باد از دریا؛ شب بادی ضعیف به سوی دریا یا آرام. خطوطِ جریانِ بعدازظهر از ERA5 (کوپرنیکوس، "
        "۲۰۰۱ تا ۲۰۲۰، ساعتِ ۱۴:۳۰).",
        "• پاییز: در ERA5 (۱۹۹۱ تا ۲۰۲۰) جنوبِ دریای کاسپین در پاییز و زمستان به‌روشنی گرم‌تر از هوای رویش است، بیشتر از همه در "
        "آبان و آذر، و در بهار تقریباً هم‌دما؛ در روزهای پربارانِ انزلی باد از دریا (شمالِ شمال‌غربی) می‌وزد (ISD). "
        "سازوکار: خلیلی ۱۹۷۳؛ توروپوف و همکاران ۲۰۱۹.",
        f"• ابر: NASA MODIS Terra (GIBS)، {sat}؛ بسامدِ ابرِ صبح‌های تابستان از ۲۴۶ صبح، خرداد تا اوایلِ مهرِ ۲۰۱۷ تا ۲۰۲۲ "
        "(شوره‌زار و ماسه‌ی روشن، که شبیهِ ابر دیده می‌شوند، حذف شدند): یک نوار است، نه خطی تیز. ابرهای کاسپین: راشدی و همکاران ۲۰۲۲.",
        "• جنگل: ESA WorldCover 2021؛ خطِ طلایی لبه‌ی بالاییِ پوششِ درختی است.",
        "• یونسکو، جنگل‌های هیرکانی (۲۰۱۹): «تاریخچه‌ی این جنگل‌ها به ۲۵ تا ۵۰ میلیون سال پیش می‌رسد».",
        "• ارتفاع‌ها ۲٫۵ تا ۳ برابر بزرگ‌نمایی شده‌اند. ابر و بارانِ صحنه‌های برش و پاییز، مسیرِ هوا و مه نقاشی‌اند "
        "(جای‌شان از داده)، نه اندازه‌گیری؛ ابرِ ماهواره‌ی اولِ ویدیو واقعی است، ولی ارتفاعش نقاشی است.",
        "تصویرِ زمین: Sentinel-2 cloudless 2016 by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2016, "
        "CC BY 4.0) · © ESA WorldCover project 2021 · Contains modified Copernicus Climate Change Service information (ERA5) · "
        "NASA GIBS/MODIS · NOAA NCEI · SRTM via GMT · 3D: Blender (open source)",
    ])
    return dict(caption=caption, comment=comment)


def main() -> None:
    t = texts()
    cap_b, com_c = len(t["caption"].encode("utf-8")), len(t["comment"])
    tags = t["caption"].count("#")
    print(f"caption {cap_b} bytes, {tags} hashtags; comment {com_c} characters")
    assert cap_b <= 2100 and tags <= 5 and com_c <= 2200, (cap_b, tags, com_c)
    SOCIAL.mkdir(parents=True, exist_ok=True)
    (SOCIAL / "shomal_fa_caption_fa.txt").write_text(t["caption"] + "\n", encoding="utf-8")
    (SOCIAL / "shomal_fa_first_comment_fa.txt").write_text(t["comment"] + "\n", encoding="utf-8")
    print("saved", SOCIAL / "shomal_fa_caption_fa.txt", SOCIAL / "shomal_fa_first_comment_fa.txt")


if __name__ == "__main__":
    main()
