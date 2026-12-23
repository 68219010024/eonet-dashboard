"""ตามประเภท: ภัยประเภทไหนเกิดมากที่สุด และนานแค่ไหน"""
import streamlit as st

from core import charts as K
from core import data as D
from core import ui
from core.i18n import T
from core.theme import cat_color

NAME = "ตามประเภท"
ui.page(NAME)
ev, pt = ui.filters(NAME)

if not ui.guard_empty(ev):
    g = (ev.groupby("category_th")
         .agg(n=("id", "size"), open_=("status_th", lambda s: int((s == "ยังเกิดอยู่").sum())),
              med_days=("duration_days", "median"), max_days=("duration_days", "max"),
              points=("n_points", "sum"))
         .sort_values("n", ascending=False).reset_index())
    n = len(ev)
    top = g.iloc[0]
    share = top["n"] / n
    longest = g.sort_values("med_days", ascending=False).iloc[0]

    ui.hero(T("สถานการณ์ · ตามประเภท", "Situation · By type"),
            T(f"{top['category_th']} มีมากที่สุด {int(top['n']):,} จาก {n:,} เหตุการณ์ ({share:.0%})",
              f"Most common hazard: {top['category_th']}, {int(top['n']):,} of {n:,} events ({share:.0%})"),
            T(f"แปลว่า: ภัยที่เกิดบ่อยไม่ใช่ภัยที่นานที่สุด {longest['category_th']} อยู่นานที่สุด "
              f"ค่ากลาง {longest['med_days']:,.1f} วันต่อเหตุการณ์",
              f"Meaning: the most frequent hazard is not the longest-lasting one. {longest['category_th']} lasts longest, "
              f"median {longest['med_days']:,.1f} days per event."))

    ui.section("จำนวนเหตุการณ์ตามประเภท")
    K.show(K.barh(g["category_th"], g["n"], "จำนวนเหตุการณ์", colors=[cat_color(x) for x in g["category_th"]]))
    ui.explain(f"{top['category_th']} มี {int(top['n']):,} เหตุการณ์ มากกว่าประเภทอื่นทั้งหมด",
               "ข้อมูลส่วนใหญ่ของโลกช่วงนี้มาจากภัยประเภทนี้ ภาพรวมของเว็บจึงเอียงไปทางภัยนี้",
               "ดูแต่ละประเภทแยกกันด้วยตัวกรอง ก่อนสรุปว่าภัยไหนสำคัญ",
               n=n, limit="นับตามประเภทหลัก 1 ประเภทต่อเหตุการณ์ (ล้างข้อมูลขั้น 12)")

    ui.section("ระยะเวลาของแต่ละประเภท",
               f"ใช้{ui.term('ค่ากลาง')} เพราะบางเหตุการณ์ยาวมากผิดปกติ ค่าเฉลี่ยจะถูกดึงขึ้น")
    t = g.rename(columns={"category_th": "ประเภท", "n": "เหตุการณ์", "open_": "ยังเกิดอยู่",
                          "med_days": "ค่ากลางระยะเวลา (วัน)", "max_days": "นานสุด (วัน)", "points": "จุดเวลารวม"})
    ui.table(t, height=420, fmt={"ค่ากลางระยะเวลา (วัน)": "{:,.1f}", "นานสุด (วัน)": "{:,.1f}"})
    ui.download(t, "สรุปตามประเภท")


    # ---------------------------------------------------------------- เจาะลึก: ประเภท → ประเทศ → เหตุการณ์
    ui.section(T("เจาะลึก: ประเภท → ประเทศ → เหตุการณ์", "Drill down: type → country → event"),
               T("เลือกประเภท แล้วดูว่าเหตุการณ์กระจุกอยู่ประเทศไหน จากนั้นเลือกประเทศเพื่อดูรายเหตุการณ์ "
                 "(ประเทศอ่านจากชื่อเหตุการณ์ ใช้ได้กับไฟป่าและน้ำท่วมเป็นส่วนใหญ่)",
                 "Pick a type, see which countries it clusters in, then pick a country to list its events. "
                 "Country is read from the event title, which works for most wildfires and floods."))
    pick_cat = st.selectbox(T("ประเภทภัย", "Hazard type"), g["category_th"].tolist(), key="drill_cat")
    sub = ev[ev["category_th"] == pick_cat].copy()
    sub["country"] = sub["title"].map(D.country_of)
    n_known = int(sub["country"].notna().sum())
    unknown = T("ไม่ระบุประเทศ", "Country not stated")
    sub["country"] = sub["country"].fillna(unknown)
    byc = sub["country"].value_counts()
    if n_known == 0:
        st.info(T("ประเภทนี้ชื่อเหตุการณ์ไม่ระบุประเทศ จึงเจาะลึกตามประเทศไม่ได้ ดูรายเหตุการณ์ด้านล่างแทน",
                  "Titles of this type do not state a country, so no country drill-down. See the event list below."))
        picked = unknown
    else:
        c1, c2 = st.columns([3, 2])
        with c1:
            top10 = byc.head(10)
            K.show(K.barh(top10.index, top10.values, T("เหตุการณ์", "Events"),
                          colors=[cat_color(pick_cat)] * len(top10)))
        with c2:
            st.markdown(T(f"อ่านประเทศได้ **{n_known:,}** จาก {len(sub):,} เหตุการณ์ ({n_known / len(sub):.0%})",
                          f"Country read for **{n_known:,}** of {len(sub):,} events ({n_known / len(sub):.0%})"))
            picked = st.selectbox(T("ประเทศ", "Country"), [T("ทุกประเทศ", "All countries")] + byc.index.tolist(),
                                  key="drill_country")
    all_lbl = T("ทุกประเทศ", "All countries")
    show = sub if (n_known == 0 or picked == all_lbl) else sub[sub["country"] == picked]
    t = show.sort_values("first_date", ascending=False)[["title", "country", "status_th", "first_date", "duration_days",
                                                        "n_points", "dist_bkk_km"]].copy()
    t["first_date"] = t["first_date"].dt.strftime("%d/%m/%Y %H:%M")
    t.columns = [T("ชื่อเหตุการณ์", "Event"), T("ประเทศ", "Country"), T("สถานะ", "Status"), T("เริ่ม", "Started"),
                 T("ระยะเวลา (วัน)", "Duration (days)"), T("จุดเวลา", "Points"), T("ห่างกรุงเทพฯ (กม.)", "From Bangkok (km)")]
    st.caption(T(f"{len(t):,} เหตุการณ์ · เปิดดูทีละรายการได้ที่หน้า ตารางและส่งออก",
                 f"{len(t):,} events · open any one in detail on the Tables & export page"))
    ui.table(t, height=360, fmt={T("ระยะเวลา (วัน)", "Duration (days)"): "{:,.1f}"})
    ui.link("ตารางและส่งออก", T("เปิดดูเหตุการณ์ทีละรายการ →", "Open one event in detail →"))



    ui.link("ไฟป่า", T("เจาะลึกไฟป่า: ขนาดที่แปลงเป็นเฮกตาร์ →", "Wildfire deep dive: size in hectares →"))
    ui.link("น้ำท่วม", T("เจาะลึกน้ำท่วม: ขอบเขตพื้นที่ →", "Flood deep dive: outline extent →"))
    ui.link("น้ำแข็งและภูเขาไฟ", T("เจาะลึกภูเขาน้ำแข็งและภูเขาไฟ →", "Icebergs and volcanoes deep dive →"))
