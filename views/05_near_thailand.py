"""ใกล้ไทยและอาเซียน: มีภัยอะไรใกล้ประเทศไทยบ้าง"""

import streamlit as st

from core import charts as K
from core import ui
from core.i18n import T
from core.theme import cat_color

NAME = "ใกล้ไทยและอาเซียน"
ui.page(NAME)
ev, pt = ui.filters(NAME)

if not ui.guard_empty(ev):
    near = ev[ev["in_sea"]].sort_values("dist_bkk_km")
    within = ev[ev["dist_bkk_km"] <= 1000]
    if len(near):
        c = near.iloc[0]
        lead = (f"อาเซียนมีภัยธรรมชาติ {len(near):,} เหตุการณ์ ใกล้กรุงเทพฯ ที่สุดคือ "
                f"{c['category_th']} ห่าง {c['dist_bkk_km']:,.0f} กม.")
    else:
        lead = "ช่วงนี้ไม่มีเหตุการณ์ในกรอบอาเซียน"
    lead_en = (f"ASEAN has {len(near):,} natural events; the nearest to Bangkok is {c['category_th']}, "
               f"{c['dist_bkk_km']:,.0f} km away" if len(near) else "No events in the ASEAN box at the moment")
    ui.hero(T("สถานการณ์ · ใกล้ไทยและอาเซียน", "Situation · Near Thailand & ASEAN"), T(lead, lead_en),
            T(f"แปลว่า: ในรัศมี 1,000 กม. จากกรุงเทพฯ มี {len(within):,} เหตุการณ์ "
              f"คิดเป็น {len(near) / len(ev):.0%} ของทั้งโลกที่อยู่ในอาเซียน",
              f"Meaning: {len(within):,} events lie within 1,000 km of Bangkok, "
              f"and the ASEAN box holds {len(near) / len(ev):.0%} of all events worldwide."))

    ui.section("แผนที่อาเซียน", "กรอบเส้น = พื้นที่ที่ทีมนับเป็นอาเซียน (ลองจิจูด 90 ถึง 145 ละติจูด -12 ถึง 30)")
    K.show(K.event_map(near if len(near) else ev.head(0), pt[pt["id"].isin(near["id"])], height=520,
                       center=dict(lat=12, lon=112), zoom=2.6, show_bkk=True, sea_box=True))
    if len(near):
        g = near["category_th"].value_counts()
        c1, c2 = st.columns([2, 3])
        with c1:
            ui.section("ประเภทภัยในอาเซียน")
            K.show(K.barh(g.index, g.values, "เหตุการณ์", colors=[cat_color(x) for x in g.index]))
        with c2:
            ui.section("เรียงจากใกล้กรุงเทพฯ")
            t = near[["title", "category_th", "status_th", "dist_bkk_km", "first_date"]].copy()
            t["first_date"] = t["first_date"].dt.strftime("%d/%m/%Y")
            t.columns = ["ชื่อเหตุการณ์", "ประเภท", "สถานะ", "ห่างกรุงเทพฯ (กม.)", "เริ่ม"]
            ui.table(t, height=380)
            ui.download(t, "ภัยในอาเซียน")
    ui.highlight(st.container(), "จำกัด", "EONET ไม่ได้รวมภัยขนาดเล็กในประเทศ เช่น น้ำท่วมในจังหวัด "
                 "ข้อมูลภัยในไทยที่ครบกว่าอยู่ที่กรมป้องกันและบรรเทาสาธารณภัย")


    ui.link("ภัยรอบตัวฉัน", T("เลือกจังหวัดของคุณ ดูภัยที่ใกล้ที่สุด →", "Pick your province and see the nearest hazards →"))
