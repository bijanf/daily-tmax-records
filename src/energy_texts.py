"""The texts that go with the renewables reel (energy_fa): the caption and the first comment (sources, method, the
credits the licences ask for). Every number comes from the film's own file (outputs/onebit/energy/film.json, which
src/energy.py writes) or is a published figure of src/energy.py's LIT; what the sentences take for granted is asserted.
Limits: the caption at most 2,100 UTF-8 bytes and five hashtags, the comment at most 2,200 characters.

The framing is the owner's of 24 Nov 2026: Iran's potential in renewables, not "Iran after oil". Left out on purpose:
"300 sunny days" (no dataset found), "200 GW of wind" (no source), "Iran can power the world" (14-20 % of its land,
8 times the world's panels), official capacity figures as facts (SATBA's ~6 GW of Oct 2026 is named as official only).

    python -I src/energy_texts.py     # outputs/onebit/social/energy_fa_caption_fa.txt, energy_fa_first_comment_fa.txt
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import energy as E  # noqa: E402
import onebit  # noqa: E402
from onebit import fa  # noqa: E402

dec, thou = E.dec, E.thou


def texts() -> dict:
    F = json.loads((E.BUILD / "film.json").read_text(encoding="utf-8"))
    N, P = F["numbers"], F["photos"]
    em, sq, pv = N["ember"], N["square"], N["pv"]
    kb = pv["kerman"]["yield_"] / pv["berlin"]["yield_"]
    assert round(kb, 1) == 1.6 and 0.85 < N["hour_share"] < 1 and round(N["ghi"], -2) == 2000 and em["ws_share"] < 1
    assert max(sq["iran_share"]) < 0.3                                    # «کمتر از ۰٫۳٪ خاکِ ایران»
    caption = f"""ایران سرزمینِ آفتاب و باد است. انرژیِ خامِ آفتابِ یک ساعت روی ایران (میانگینِ سال) تقریباً برابرِ همه‌ی برقِ یک سالِ کشور است؛ پنل روی کمتر از ۰٫۳٪ خاکِ ایران برقِ یک سال را می‌دهد.

☀️ هر مترمربعِ ایران سالی حدودِ ۲۰۰۰ کیلووات‌ساعت آفتاب می‌گیرد. گرما بازدهِ پنل را کم می‌کند، اما روی فلاتِ بلندِ ایران فقط حدودِ ۱۰٪. پنلی در کرمان یا زاهدان همان‌قدر برق می‌دهد که در ریاض، و {dec(kb)} برابرِ برلین.
💨 کوه‌ها باد را در دره‌ها تند می‌کنند: منجیل، و بادِ ۱۲۰ روزه‌ی خواف و زابل. بادِ شرق در تابستان تندتر است، درست وقتی کولرها روشن‌اند.
🌋 تابستانِ ۱۴۰۵ اولین نیروگاهِ زمین‌گرمایی ایران در مشکین‌شهر، دامنه‌ی سبلان، به شبکه وصل شد ({dec(E.LIT["geo_mw"])} مگاوات). ترکیه روی همین کمربند حدودِ ۱۸۰۰ مگاوات دارد.
🟨 برقِ یک سالِ ایران: پنل روی مربعی حدودِ ۶۰ در ۶۰ کیلومتر؛ برقِ کلِ خاورمیانه حدودِ ۱٪ خاکِ ایران. این حسابِ سالانه است؛ برای شب و زمستان ذخیره و شبکه لازم است.

در ۲۰۲۵ سهمِ خورشید و باد از برقِ ایران کمتر از ۱٪ بود. آفتاب و باد هست؛ باید ساخت.

به نظرِ شما ایران از کدام شروع کند: خورشید، باد یا گرمای زمین؟
این ویدیو را برای کسی بفرستید که فکر می‌کند ایران فقط نفت دارد.

منابع و نامِ عکاس‌ها در اولین کامنت.
#ایران #انرژی_خورشیدی #انرژی_بادی #انرژی_تجدیدپذیر #تغییر_اقلیم
"""
    credit = {k: v["credit"].replace("Photo: ", "") for k, v in P.items()}
    names = dict(lut="کلوت‌های لوت", mills="آسیاب‌های نشتیفان", sabalan="سبلان", manjil="منجیل")
    photo_line = "• عکس‌ها (Wikimedia Commons): " + "؛ ".join(f"{names[k]}: {credit[k]}" for k in ("lut", "mills", "sabalan", "manjil")) + ". بریده شده‌اند."
    i1, i2 = (int(round(x, -2)) for x in sq["iran_km2"])
    s1, s2 = (int(round(x)) for x in sq["iran_side"])
    m1, m2 = (int(round(x, -2)) for x in sq["me_km2"])
    p1, p2 = sq["me_share"]
    comment = f"""منابع و روش 🙏
• آفتاب: Global Solar Atlas 2.0 (Solargis و بانکِ جهانی، CC BY 4.0). میانگینِ ایران {thou(int(round(N["ghi"])))} کیلووات‌ساعت بر مترمربع در سال؛ روی {thou(int(round(N["area_iran"], -3)))} کیلومترمربع حدودِ {thou(int(round(N["sun_twh"], -4)))} تراوات‌ساعت، یعنی ساعتی {fa(int(round(N["hour_twh"])))} تراوات‌ساعت به‌طورِ میانگین؛ تولیدِ برقِ ۲۰۲۵ ایران {fa(int(round(em["gen"])))} تراوات‌ساعت (Ember). این انرژیِ خام است: نیروگاهِ خورشیدی، با فاصله‌ی ردیف‌ها، {dec(100 * N["plant_share"][0])} تا {dec(100 * N["plant_share"][1])}٪ آفتابِ زمینش را برق می‌کند.
• پنل: PVGIS 5.3 (اتحادیه‌ی اروپا، SARAH-3)، یک کیلووات پنلِ ثابت با زاویه‌ی بهینه و ۱۴٪ اتلاف: زاهدان و ریاض {fa(round(pv["riyadh"]["yield_"]))}، کرمان {fa(round(pv["kerman"]["yield_"]))}، مادرید {fa(round(pv["madrid"]["yield_"]))}، برلین {fa(round(pv["berlin"]["yield_"]))} کیلووات‌ساعت در سال. اتلافِ دما و نورِ کم: کرمان {dec(-pv["kerman"]["heat"])}٪، زاهدان {dec(-pv["zahedan"]["heat"])}٪، اهواز {dec(-pv["ahvaz"]["heat"])}٪، برلین {dec(-pv["berlin"]["heat"])}٪.
• باد: Global Wind Atlas 4 (DTU و بانکِ جهانی، CC BY 4.0)، میانگین در ارتفاعِ ۱۰۰ متر. دکلِ خواف: {fa(int(E.LIT["khaf_ms"]))} متر بر ثانیه در ارتفاعِ {fa(E.LIT["khaf_m"])} متر (۲۰۰۷ تا ۲۰۰۹)، تندترین از ۲۲ دکلِ شرقِ ایران؛ فروردین تا شهریور تندتر (Mohamadi و همکاران ۲۰۲۱، Heliyon).
• مربع: مصرفِ برقِ ۲۰۲۵ ایران {fa(int(round(em["demand"])))} و خاورمیانه (۱۴ کشورِ Ember) {thou(int(round(em["me_demand"])))} تراوات‌ساعت، ۸۶٫۵ مگاوات پنل در هر کیلومترمربع (LBNL ۲۰۲۲) و با احتیاط {fa(50)}: ایران {thou(i1)} تا {thou(i2)} کیلومترمربع (ضلعِ {fa(s1)} تا {fa(s2)}؛ {dec(sq["iran_share"][0], 2)} تا {dec(sq["iran_share"][1], 2)}٪ خاک)، خاورمیانه {thou(m1)} تا {thou(m2)} ({dec(p1)} تا {dec(p2)}٪ خاکِ ایران). جای مربع‌ها فقط برای مقایسه است.
• زمین‌گرمایی: ThinkGeoEnergy، تابستانِ ۱۴۰۵ (مشکین‌شهر، {dec(E.LIT["geo_mw"])} مگاوات، اولین نیروگاهِ فعالِ ایران)؛ ترکیه {thou(E.LIT["turkey_mw"])} مگاوات در پایانِ ۲۰۲۵.
• سهمِ ۲۰۲۵: Ember، خورشید و باد {dec(em["ws_share"], 2)}٪. آمارِ رسمیِ ساتبا برای ۱۴۰۵ ظرفیتِ بیشتری می‌گوید.
• جریانِ باد: ERA5-Land (Copernicus C3S)، باد در ۱۰ متری، میانگینِ ژوئن تا سپتامبرِ ۱۹۹۱ تا ۲۰۲۰؛ خط‌ها فقط جهتِ جریان را نشان می‌دهند.
• نقشه‌های سه‌بعدی: ارتفاع از GMT (SRTM15+ و SRTM)، تصویر Sentinel-2 cloudless 2016 (EOX، CC BY 4.0)؛ ارتفاع‌ها ۲ تا ۶ برابر بزرگ‌نمایی شده‌اند.
{photo_line}
"""
    return dict(caption=caption, first_comment=comment)


def main() -> None:
    social = onebit.OUT / "social"
    T = texts()
    for k, v in T.items():
        (social / f"energy_fa_{k}_fa.txt").write_text(v, encoding="utf-8")
    c = T["caption"]
    print(f"caption: {len(c)} characters, {len(c.encode('utf-8'))} bytes (limit 2,100), {c.count('#')} hashtags")
    assert len(c.encode("utf-8")) <= 2100 and c.count("#") <= 5
    print(f"first comment: {len(T['first_comment'])} characters (limit 2,200)")
    assert len(T["first_comment"]) <= 2200
    for banned in ("بعد از نفت", "۳۰۰ روز", "۲۰۰ گیگاوات", "کلِ دنیا", "تمامِ جهان"):
        assert not any(banned in v for v in T.values()), banned
    print("\n" + c + "\n" + T["first_comment"])


if __name__ == "__main__":
    main()
