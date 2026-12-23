"""ไฟป่า: ขนาดไฟที่แปลงเป็นเฮกตาร์ จัดอันดับ และรายประเทศ"""
import streamlit as st

from core import charts as K
from core import data as D
from core import compare as CMP
from core import ui
from core.i18n import T
from core.theme import cat_color

NAME = "ไฟป่า"
ui.page(NAME)
ev, pt = ui.filters(NAME)

fires = ev[(ev["category"] == "wildfires") & ev["size_ha_max"].notna()].copy()
if not len(fires):
    ui.hero(T("เจาะลึกตามภัย · ไฟป่า", "Deep dive · Wildfires"),
            T("ไม่มีไฟป่าที่มีค่าขนาดตามตัวกรองนี้", "No wildfires with a size value under these filters"),
            T("แปลว่า: ลองขยายช่วงเวลาหรือล้างตัวกรอง ค่าว่างไม่ได้เติม 0", "Meaning: widen the period or clear the filters; empty values are not filled with 0."))
else:
    n_ha = int((fires["magnitude_unit"] == "hectare").sum())
    n_ac = int((fires["magnitude_unit"] == "acres").sum())
    big = fires.sort_values("size_ha_max", ascending=False)
    q1, q3 = fires["size_ha_max"].quantile([.25, .75])
    ui.hero(T("เจาะลึกตามภัย · ไฟป่า", "Deep dive · Wildfires"),
            T(f"ไฟป่า {len(fires):,} เหตุการณ์มีค่าขนาด ค่ากลาง {fires['size_ha_max'].median():,.0f} เฮกตาร์ ใหญ่ที่สุด {big.iloc[0]['size_ha_max']:,.0f} เฮกตาร์",
              f"{len(fires):,} wildfires have a size: median {fires['size_ha_max'].median():,.0f} ha, largest {big.iloc[0]['size_ha_max']:,.0f} ha"),
            T(f"แปลว่า: ไฟครึ่งหนึ่งมีขนาดใกล้กันมาก ({q1:,.0f} ถึง {q3:,.0f} เฮกตาร์) ไฟที่ใหญ่ผิดปกติมีน้อย และขนาดอาจเป็นค่าประมาณของหน่วยงาน",
              f"Meaning: half of the fires are very close in size ({q1:,.0f} to {q3:,.0f} ha), unusually large fires are rare, and sizes may be agency estimates."))
    ui.kpis([
        dict(label=T("ไฟป่าที่มีค่าขนาด", "Fires with a size"), value=f"{len(fires):,}", unit=T("เหตุการณ์", "events")),
        dict(label=T("ค่ากลางขนาด", "Median size"), value=f"{fires['size_ha_max'].median():,.0f}",
             unit=T("เฮกตาร์", "hectares"), color="teal", compare=CMP.hectare_phrase(fires["size_ha_max"].median())),
        dict(label=T("ใหญ่ที่สุด", "Largest"), value=f"{big.iloc[0]['size_ha_max']:,.0f}", unit=T("เฮกตาร์", "hectares"),
             color="danger",
             compare=str(big.iloc[0]["title"])[:34] + " · " + CMP.hectare_phrase(big.iloc[0]["size_ha_max"])),
        dict(label=T("ส่วนใหญ่อยู่ระหว่าง", "Middle half between"), value=f"{q1:,.0f}–{q3:,.0f}",
             unit=T("เฮกตาร์ (ควอร์ไทล์ที่ 25 ถึง 75)", "hectares (25th to 75th percentile)"), color="amber"),
    ])
    st.caption(T(f"NASA ส่งขนาดไฟป่ามาสองหน่วย: {n_ha:,} รายการเป็นเฮกตาร์ และ {n_ac:,} รายการเป็นเอเคอร์ "
                 f"เว็บแปลงเป็นเฮกตาร์ทั้งหมด (1 เอเคอร์ = 0.4047 เฮกตาร์) เพื่อเทียบกันได้ ค่าเดิมยังอยู่ในตารางที่ดาวน์โหลด",
                 f"NASA sends wildfire size in two units: {n_ha:,} in hectares and {n_ac:,} in acres. "
                 f"All are converted to hectares (1 acre = 0.4047 ha) so they can be compared; the original values stay in the downloadable table."))
    top = big.head(10)
    ui.section(T("ไฟป่าที่ใหญ่ที่สุด 10 อันดับ", "10 largest wildfires"))
    K.show(K.barh(top["title"], top["size_ha_max"], T("เฮกตาร์", "Hectares"),
                  colors=[cat_color(top["category_th"].iloc[0])] * len(top)))
    tt = top[["title", "size_ha_max"]].copy()
    tt["cmp"] = tt["size_ha_max"].map(CMP.hectare_phrase)
    tt.columns = [T("ไฟป่า", "Wildfire"), T("ขนาด (เฮกตาร์)", "Size (ha)"), T("เทียบขนาด", "Size comparison")]
    ui.table(tt, height=300, fmt={tt.columns[1]: "{:,.0f}"})
    st.caption(CMP.note())
    ui.section(T("กระจายขนาดไฟป่า", "Wildfire size distribution"))
    K.show(K.histogram(fires["size_ha_max"], T("ขนาด (เฮกตาร์)", "Size (hectares)"), nbins=30))
    fires["country"] = fires["title"].map(D.country_of).fillna(T("ไม่ระบุประเทศ", "Country not stated"))
    byc = (fires.groupby("country").agg(n=("id", "size"), total=("size_ha_max", "sum"),
                                        med=("size_ha_max", "median"), mx=("size_ha_max", "max"))
           .sort_values("total", ascending=False).head(10).reset_index())
    byc.columns = [T("ประเทศ", "Country"), T("เหตุการณ์", "Events"), T("ขนาดรวม (เฮกตาร์)", "Total size (ha)"),
                   T("ค่ากลาง (เฮกตาร์)", "Median (ha)"), T("ใหญ่สุด (เฮกตาร์)", "Largest (ha)")]
    ui.section(T("ประเทศที่มีพื้นที่ไฟป่ารวมมากที่สุด", "Countries with the largest total burned size"))
    ui.table(byc, height=340)
    ui.explain(T(f"ไฟป่าครึ่งหนึ่งมีขนาดระหว่าง {q1:,.0f} ถึง {q3:,.0f} เฮกตาร์ ใกล้กันมาก ส่วนที่ใหญ่สุดคือ {big.iloc[0]['size_ha_max']:,.0f} เฮกตาร์",
                 f"Half of the fires are between {q1:,.0f} and {q3:,.0f} hectares, very close together; the largest is {big.iloc[0]['size_ha_max']:,.0f} ha."),
               T("ค่าที่กระจุกแคบแบบนี้อาจเป็นค่าประมาณของหน่วยงาน ไม่ใช่การวัดขอบไฟจริง",
                 "A cluster this narrow may be an agency estimate rather than a measured burn perimeter."),
               T("ใช้จัดอันดับคร่าว ๆ ได้ แต่ก่อนอ้างขนาดไฟลูกใดให้เปิดดูที่มาในหน้า ตารางและส่งออก",
                 "Fine for rough ranking, but open the event in Tables & export to check its source before citing a size."),
               n=len(fires), limit=T("ขนาดเป็นค่าสูงสุดของแต่ละเหตุการณ์ ประเทศอ่านจากชื่อเหตุการณ์",
                                     "Size is each event's maximum; country is read from the event title."))

ui.link("ตามประเภท", T("← กลับไปดูทุกประเภท", "← Back to all types"))
