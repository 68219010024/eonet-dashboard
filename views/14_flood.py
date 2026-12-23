"""น้ำท่วม: ขอบเขตพื้นที่ที่คำนวณจากขอบ Polygon"""

import streamlit as st

from core import charts as K
from core import data as D
from core import compare as CMP
from core import i18n
from core import ui
from core.i18n import T
from core.theme import cat_color

NAME = "น้ำท่วม"
ui.page(NAME)
ev, pt = ui.filters(NAME)

fl = ev[(ev["category"] == "floods") & ev["area_km2_max"].notna()].copy()
if not len(fl):
    ui.hero(T("เจาะลึกตามภัย · น้ำท่วม", "Deep dive · Floods"),
            T("ไม่มีน้ำท่วมที่มีข้อมูลขอบเขตตามตัวกรองนี้", "No floods with outline data under these filters"),
            T("แปลว่า: ลองขยายช่วงเวลาหรือล้างตัวกรอง", "Meaning: widen the period or clear the filters."))
else:
    fl["country"] = fl["title"].map(D.country_of).fillna(T("ไม่ระบุประเทศ", "Country not stated"))
    wide = fl.sort_values("area_km2_max", ascending=False)
    ui.hero(T("เจาะลึกตามภัย · น้ำท่วม", "Deep dive · Floods"),
            T(f"น้ำท่วม {len(fl):,} เหตุการณ์มีขอบเขต ค่ากลาง {fl['area_km2_max'].median():,.0f} ตร.กม. กว้างที่สุด {wide.iloc[0]['area_km2_max']:,.0f} ตร.กม.",
              f"{len(fl):,} floods have an outline: median {fl['area_km2_max'].median():,.0f} km², widest {wide.iloc[0]['area_km2_max']:,.0f} km²"),
            T("แปลว่า: ขอบเขตที่กว้างมากอาจเป็นพื้นที่เฝ้าระวังที่หน่วยงานวาด ไม่ใช่น้ำที่ท่วมจริง ใช้เทียบขนาดสัมพัทธ์เท่านั้น",
              "Meaning: a very wide outline may be a watch area an agency drew, not land actually underwater; use it for relative comparison only."))
    ui.kpis([
        dict(label=T("น้ำท่วมที่มีขอบเขต", "Floods with an outline"), value=f"{len(fl):,}", unit=T("เหตุการณ์", "events")),
        dict(label=T("ค่ากลางพื้นที่", "Median extent"), value=f"{fl['area_km2_max'].median():,.0f}", unit=T("ตร.กม.", "km²"), color="teal", compare=CMP.area_phrase(fl["area_km2_max"].median())),
        dict(label=T("กว้างที่สุด", "Widest"), value=f"{wide.iloc[0]['area_km2_max']:,.0f}", unit=T("ตร.กม.", "km²"),
             color="danger",
             compare=str(wide.iloc[0]["title"])[:34] + " · " + CMP.area_phrase(wide.iloc[0]["area_km2_max"])),
        dict(label=T("กว้างเกิน 1,000 ตร.กม.", "Larger than 1,000 km²"), value=f"{int((fl['area_km2_max'] > 1000).sum()):,}",
             unit=T("เหตุการณ์", "events"), color="amber"),
    ])
    top = wide.head(10)
    ui.section(T("น้ำท่วมที่ขอบเขตกว้างที่สุด 10 อันดับ", "10 floods with the widest outline"))
    K.show(K.barh(top["title"], top["area_km2_max"], T("ตร.กม.", "km²"), colors=[cat_color(top["category_th"].iloc[0])] * len(top)))
    t = wide[["title", "country", "status_th", "first_date", "area_km2_max"]].copy()
    t["first_date"] = t["first_date"].dt.strftime("%d/%m/%Y")
    t["เทียบขนาด"] = t["area_km2_max"].map(CMP.area_phrase)
    t["country"] = t["country"].map(i18n.country)
    t.columns = [T("เหตุการณ์", "Event"), T("ประเทศ", "Country"), T("สถานะ", "Status"), T("เริ่ม", "Started"), T("ขอบเขต (ตร.กม.)", "Outline (km²)"),
                 T("เทียบขนาด", "Size comparison")]
    ui.table(t, height=340, fmt={T("ขอบเขต (ตร.กม.)", "Outline (km²)"): "{:,.1f}"})
    st.caption(CMP.note())
    ui.explain(T(f"{wide.iloc[0]['title']} มีขอบเขตกว้างที่สุด {wide.iloc[0]['area_km2_max']:,.0f} ตร.กม. ค่ากลางของทุกเหตุการณ์ {fl['area_km2_max'].median():,.0f} ตร.กม.",
                 f"{wide.iloc[0]['title']} has the widest outline, {wide.iloc[0]['area_km2_max']:,.0f} km²; the median of all floods is {fl['area_km2_max'].median():,.0f} km²."),
               T("ขอบเขตที่กว้างมากอาจเป็นพื้นที่เฝ้าระวังที่หน่วยงานวาดไว้ ไม่ใช่พื้นที่ที่น้ำท่วมจริง",
                 "A very wide outline may be a watch area drawn by the agency, not the land actually underwater."),
               T("ใช้เทียบขนาดสัมพัทธ์เท่านั้น ห้ามเอาไปรายงานเป็นพื้นที่ความเสียหาย",
                 "Use for relative comparison only; do not report it as damaged area."),
               n=len(fl), limit=T("เราคำนวณเองจากขอบนอกของ Polygon (ประมาณ ±2%) NASA ไม่ได้ให้ค่าพื้นที่มาตรง ๆ",
                                  "Computed by us from the outer Polygon ring (about ±2%); NASA does not supply area directly."))

ui.link("ภัยรอบตัวฉัน", T("ดูน้ำท่วมที่ใกล้ตัวคุณ →", "See floods near you →"))
