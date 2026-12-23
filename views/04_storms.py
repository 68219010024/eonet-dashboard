"""พายุ: ลูกไหนแรงที่สุด และเคลื่อนไปทางไหน"""
import html

import numpy as np
import streamlit as st

from core import charts as K
from core import topics as TP
from core import compare as CMP
from core import ui
from core.i18n import T
from core.theme import cat_color
from core.clean import haversine_km

NAME = "พายุ"
ui.page(NAME)
ev, pt = ui.filters(NAME)
storms = ev[ev["category"] == "severeStorms"]

if ui.guard_empty(storms):
    st.info("ไม่มีพายุตามตัวกรองนี้ ลองเลือกประเภท \"พายุรุนแรง\" หรือขยายช่วงเวลา")
else:
    sp = pt[pt["id"].isin(storms["id"])].sort_values(["id", "date"])

    def _track_km(g):
        if len(g) < 2:
            return 0.0
        return float(np.nansum(haversine_km(g["lat"].values[:-1], g["lon"].values[:-1],
                                             g["lat"].values[1:], g["lon"].values[1:])))

    dist = sp.groupby("id").apply(_track_km, include_groups=False).rename("track_km")
    s = storms.set_index("id").join(dist).reset_index()
    has_kts = s[s["magnitude_unit"] == "kts"].sort_values("magnitude_max", ascending=False)
    strong = has_kts.iloc[0] if len(has_kts) else None
    n_cat = int((has_kts["magnitude_max"] >= 64).sum())

    lead = (f"พายุที่แรงที่สุดคือ {html.escape(str(strong['title']))} ลมสูงสุด {strong['magnitude_max']:,.0f} นอต "
            f"(ประมาณ {strong['magnitude_max'] * 1.852:,.0f} กม./ชม.)" if strong is not None
            else f"มีพายุ {len(s):,} ลูก แต่ไม่มีค่าความเร็วลม")
    ui.hero(T("เจาะลึกตามภัย · พายุ", "Deep dive · Storms"),
            T(lead, (f"The strongest storm is {html.escape(str(strong['title']))} with peak wind "
                     f"{strong['magnitude_max']:,.0f} kt (about {strong['magnitude_max'] * 1.852:,.0f} km/h)"
                     if strong is not None else f"There are {len(s):,} storms but none has a wind speed")),
            T(f"แปลว่า: จาก {len(s):,} ลูก มี {n_cat} ลูกที่ลมแรงถึงระดับไต้ฝุ่นหรือเฮอริเคน (64 นอตขึ้นไป) "
              f"ส่วนที่เหลือเป็นพายุที่อ่อนกว่า",
              f"Meaning: of {len(s):,} storms, {n_cat} reached typhoon/hurricane strength (64 kt or more); "
              f"the rest are weaker."))

    ui.kpis([
        dict(label="พายุทั้งหมด", value=f"{len(s):,}", unit="ลูก"),
        dict(label="ถึงระดับไต้ฝุ่น/เฮอริเคน", value=f"{n_cat:,}", unit="ลูก (64 นอตขึ้นไป)", color="danger"),
        dict(label="ค่ากลางระยะทางที่เคลื่อน", value=f"{s['track_km'].median():,.0f}", unit="กม. ต่อลูก", color="teal",
             compare=CMP.length_phrase(s["track_km"].median())),
        dict(label="ค่ากลางระยะเวลา", value=f"{s['duration_days'].median():,.1f}", unit="วัน", color="amber"),
    ])

    # ---------------------------------------------------------------- พายุเร่งกำลังเร็ว
    ri = TP.rapid_intensification(sp)
    n_ri = int(ri["is_ri"].sum())
    ok = ri[ri["rise_24h"].notna()]
    ui.section(T("พายุที่แรงขึ้นเร็ว", "Rapidly intensifying storms"),
               T(f"เกณฑ์ที่ศูนย์พายุใช้: ลมแรงขึ้น {TP.RI_KTS} นอตขึ้นไปภายใน {TP.RI_HOURS} ชั่วโมง เรียกว่า เร่งกำลังเร็ว ซึ่งทำนายยากและอันตราย "
                 f"เพราะพายุอาจแรงขึ้นก่อนคนเตรียมตัวทัน เว็บเทียบลมแต่ละจุดกับจุดเมื่อ {TP.RI_HOURS} ชั่วโมงก่อน (คลาดได้ไม่เกิน {TP.RI_TOL_HOURS} ชั่วโมง)",
                 f"The threshold used by forecast centres: wind rises by {TP.RI_KTS} kt or more within {TP.RI_HOURS} hours, called rapid intensification. "
                 f"It is hard to forecast and dangerous. Each point is compared with the point {TP.RI_HOURS} h earlier (tolerance {TP.RI_TOL_HOURS} h)."))
    if not len(ok):
        st.info(T("ไม่มีพายุที่มีจุดค่าลมห่างกัน 24 ชั่วโมงพอให้คำนวณ", "No storm has wind points 24 hours apart to compute this."))
    else:
        top_ri = ok.iloc[0]
        ui.kpis([
            dict(label=T("เร่งกำลังเร็ว", "Rapidly intensified"), value=f"{n_ri:,}", unit=T(f"จาก {len(ok):,} ลูกที่คำนวณได้", f"of {len(ok):,} computable storms"), color="danger",
                 compare=f"{n_ri / len(ok):.0%}"),
            dict(label=T("แรงขึ้นมากสุดใน 24 ชม.", "Biggest 24 h rise"), value=f"+{top_ri['rise_24h']:,.0f}", unit=T("นอต", "kt"), color="amber",
                 compare=str(top_ri["title"])),
            dict(label=T("คำนวณไม่ได้", "Not computable"), value=f"{int(ri['rise_24h'].isna().sum()):,}",
                 unit=T("ลูก (จุดไม่ครบ 24 ชม.)", "storms (points do not span 24 h)"), color="muted"),
        ])
        top10 = ok.head(10)
        K.show(K.barh(top10["title"], top10["rise_24h"], T(f"ลมที่เพิ่มสูงสุดใน {TP.RI_HOURS} ชม. (นอต) เส้นเกณฑ์ = {TP.RI_KTS}", f"Max wind rise in {TP.RI_HOURS} h (kt), threshold = {TP.RI_KTS}"),
                      colors=[cat_color(sp["category_th"].iloc[0])] * len(top10)))
        t = ri[["title", "wind_max", "rise_24h", "rise_at", "is_ri", "min_bkk_km"]].copy()
        t["rise_at"] = t["rise_at"].dt.strftime("%d/%m/%Y %H:%M")
        t["is_ri"] = t["is_ri"].map({True: T("ใช่", "Yes"), False: T("ไม่", "No")})
        t.columns = [T("พายุ", "Storm"), T("ลมสูงสุด (นอต)", "Peak wind (kt)"), T("เพิ่มสูงสุดใน 24 ชม. (นอต)", "Max 24 h rise (kt)"),
                     T("ช่วงที่เพิ่ม (เวลาไทย)", "When (Thai time)"), T("เร่งกำลังเร็ว", "Rapid intensification"),
                     T("เข้าใกล้กรุงเทพฯ สุด (กม.)", "Closest to Bangkok (km)")]
        ui.table(t, height=340, fmt={T("เพิ่มสูงสุดใน 24 ชม. (นอต)", "Max 24 h rise (kt)"): "{:,.0f}"})
        ui.explain(T(f"{n_ri} จาก {len(ok)} ลูกแรงขึ้นเกิน {TP.RI_KTS} นอตใน 24 ชั่วโมง แรงที่สุดคือ {top_ri['title']} เพิ่ม {top_ri['rise_24h']:,.0f} นอต",
                     f"{n_ri} of {len(ok)} storms rose by more than {TP.RI_KTS} kt in 24 h; the largest was {top_ri['title']} at +{top_ri['rise_24h']:,.0f} kt."),
                   T("พายุจำนวนมากแรงขึ้นเร็วในช่วงที่ติดตามอยู่ แปลว่าการดูแค่ลมตอนนี้ไม่พอ ต้องดูแนวโน้มด้วย",
                     "Many storms strengthened quickly while tracked, so the current wind alone is not enough; the trend matters."),
                   T("ใช้ดูภาพรวมเท่านั้น การเตือนภัยจริงต้องดูศูนย์พายุและกรมอุตุนิยมวิทยา",
                     "Overview only; real warnings come from forecast centres and the weather service."),
                   n=len(ok), limit=T("ค่าลมจากหน่วยงานต่างกัน (JTWC นาทีเดียว NHC) ต้องระวังเมื่อเทียบข้ามภูมิภาค",
                                      "Winds come from different agencies (JTWC, NHC); take care comparing across regions."))

    ui.link("ภัยซ้อนภัย", T("ดูพายุกับน้ำท่วมที่เกิดใกล้กัน →", "See storms and floods close together →"))

    ui.section(T("เส้นทางพายุทุกลูก", "Paths of all storms"))
    sview = st.segmented_control(T("มุมมอง", "View"), ["flat", "3d"], default="flat", key="storm_view",
                                 format_func=lambda v: {"flat": T("🗺 แผนที่แบน", "🗺 Flat map"),
                                                        "3d": T("🧊 3 มิติ (ความสูง = ความเร็วลม)", "🧊 3D (height = wind speed)")}.get(v, v))
    if sview == "3d":
        n_w = int(sp["magnitude"].notna().sum())
        st.markdown('<div class="fd-3d-note">' + T(
            f"ลากเพื่อหมุน เลื่อนล้อเพื่อซูม ยิ่งสูงยิ่งแรง วาดเฉพาะ {n_w:,} จุดที่มีค่าลม (จุดที่ไม่มีค่าไม่ถูกเติม 0)",
            f"Drag to rotate, scroll to zoom. Higher = stronger. Only the {n_w:,} points with wind data are drawn "
            f"(missing values are not filled with 0).") + "</div>", unsafe_allow_html=True)
        K.show(K.storm_3d(sp, height=560))
    else:
        K.show(K.event_map(s, sp, height=480))

    ui.section("เลือกพายุ 1 ลูก")
    opts = s.sort_values("magnitude_max", ascending=False, na_position="last")
    pick = st.selectbox("พายุ", opts["id"], format_func=lambda i: opts.set_index("id").at[i, "title"])
    one = sp[sp["id"] == pick]
    row = s.set_index("id").loc[pick]
    c1, c2 = st.columns([3, 2])
    with c1:
        K.show(K.event_map(s[s["id"] == pick], one, height=380,
                           center=dict(lat=float(one["lat"].mean()), lon=float(one["lon"].mean())), zoom=3))
    with c2:
        if one["magnitude"].notna().any():
            K.show(K.line_points(one["date"], one["magnitude"], "ลม (นอต)", "เวลาไทย", height=380,
                                 ref=64, ref_label="ระดับไต้ฝุ่น 64 นอต"))
        else:
            st.info("พายุลูกนี้ไม่มีค่าความเร็วลม (ค่าว่าง ไม่ได้เติม 0)")
    ui.explain(f"{html.escape(str(row['title']))} มี {int(row['n_points'])} จุด เคลื่อนที่ {row['track_km']:,.0f} กม. "
               f"ใน {row['duration_days']:,.1f} วัน",
               "จุดยิ่งถี่ ยิ่งเห็นเส้นทางชัด พายุที่จุดน้อยอาจเพิ่งเริ่มหรือรายงานไม่ครบ",
               "ใช้ดูทิศทางคร่าว ๆ เท่านั้น การเตือนภัยจริงต้องดูกรมอุตุนิยมวิทยา",
               n=int(row["n_points"]), limit="ระยะทางคำนวณเป็นเส้นตรงระหว่างจุด ไม่ใช่เส้นทางจริงทุกนาที")
