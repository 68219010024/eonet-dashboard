"""ภัยซ้อนภัย: พายุกับน้ำท่วมที่เกิดใกล้กัน"""
import streamlit as st

from core import data as D
from core import ui
from core.i18n import T

NAME = "ภัยซ้อนภัย"
ui.page(NAME)
ev, pt = ui.filters(NAME)

from core import topics as TP

_r = D.result()
pairs = TP.storm_flood_pairs(_r.points, _r.events)
if len(pairs):
    ui.hero(T("เครื่องมือ · ภัยซ้อนภัย", "Tools · Compound hazards"),
            T(f"พบพายุกับน้ำท่วมที่เกิดใกล้กัน {len(pairs):,} คู่ ใกล้ที่สุดคือ {pairs.iloc[0]['storm']} กับ {pairs.iloc[0]['flood']} ห่าง {pairs.iloc[0]['km']:,.0f} กม.",
              f"{len(pairs):,} storm-flood pairs found close together; the closest is {pairs.iloc[0]['storm']} and {pairs.iloc[0]['flood']}, {pairs.iloc[0]['km']:,.0f} km apart"),
            T(f"แปลว่า: ภัยสองชนิดเกิดซ้อนกันในพื้นที่เดียวกันได้ แต่ที่นี่นับเฉพาะความใกล้กันของตำแหน่งและเวลา ไม่ได้บอกว่าพายุเป็นสาเหตุ",
              "Meaning: two hazards can stack in one area, but this only counts closeness in place and time; it does not say the storm caused the flood."))
else:
    ui.hero(T("เครื่องมือ · ภัยซ้อนภัย", "Tools · Compound hazards"),
            T("รอบนี้ไม่พบพายุกับน้ำท่วมที่เกิดใกล้กัน", "No storm-flood pairs close together this time"),
            T(f"แปลว่า: ไม่มีน้ำท่วมที่อยู่ห่างเส้นทางพายุไม่เกิน {TP.PAIR_KM} กม. ในช่วง ±{TP.PAIR_DAYS} วัน ข้อมูลรอบอื่นอาจพบ",
              f"Meaning: no flood lay within {TP.PAIR_KM} km of a storm track within ±{TP.PAIR_DAYS} days; other fetches may find some."))
ui.section(T("ภัยซ้อนภัย: พายุกับน้ำท่วมที่เกิดใกล้กัน", "Compound hazards: storms and floods close together"),
           T(f"หาน้ำท่วมที่จุดกึ่งกลางอยู่ห่างเส้นทางพายุไม่เกิน {TP.PAIR_KM} กม. ในช่วง ±{TP.PAIR_DAYS} วันจากวันเริ่มน้ำท่วม "
             "(ใช้ข้อมูลสะอาดทั้งหมด ไม่ผ่านตัวกรองประเภท)",
             f"Floods whose centre lies within {TP.PAIR_KM} km of a storm track and within ±{TP.PAIR_DAYS} days of the flood start "
             "(uses all clean data, not the type filter)."))
if not len(pairs):
    st.info(T("รอบนี้ไม่พบคู่พายุกับน้ำท่วมที่เกิดใกล้กัน", "No storm-flood pairs close together this time."))
else:
    t = pairs[["storm", "flood", "km", "days", "storm_cat_wind"]].copy()
    t.columns = [T("พายุ", "Storm"), T("น้ำท่วม", "Flood"), T("ห่างกัน (กม.)", "Distance (km)"), T("ห่างกัน (วัน)", "Time gap (days)"),
                 T("ลมพายุจุดนั้น (นอต)", "Storm wind there (kt)")]
    ui.table(t, height=240)
    ui.explain(T(f"พบ {len(pairs)} คู่ ใกล้ที่สุดคือ {pairs.iloc[0]['storm']} กับ {pairs.iloc[0]['flood']} ห่าง {pairs.iloc[0]['km']:,.0f} กม.",
                 f"{len(pairs)} pairs found; the closest is {pairs.iloc[0]['storm']} and {pairs.iloc[0]['flood']}, {pairs.iloc[0]['km']:,.0f} km apart."),
               T("เกิดใกล้กันอาจเป็นความบังเอิญ ไม่ได้แปลว่าพายุทำให้น้ำท่วม", "Being close may be coincidence; it does not mean the storm caused the flood."),
               T("ตรวจสาเหตุจริงกับหน่วยงานของประเทศนั้น", "Check the real cause with that country's agency."),
               n=len(pairs), limit=T("ใช้จุดกึ่งกลางของพื้นที่น้ำท่วม ไม่ใช่ขอบเขตทั้งหมด", "Uses the flood's centre point, not its whole outline."))

ui.link("พายุ", T("← กลับไปหน้าพายุ", "← Back to Storms"))
