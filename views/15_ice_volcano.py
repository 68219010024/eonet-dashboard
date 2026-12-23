"""น้ำแข็งและภูเขาไฟ: ภูเขาน้ำแข็งลอยตามเวลา และภูเขาไฟที่มีกิจกรรม"""
import numpy as np
import pandas as pd
import streamlit as st

from core import charts as K
from core import ui
from core.clean import haversine_km
from core.i18n import T

NAME = "น้ำแข็งและภูเขาไฟ"
ui.page(NAME)
ev, pt = ui.filters(NAME)

n_ice = int((ev["category"] == "seaLakeIce").sum())
vol_ev = ev[ev["category"] == "volcanoes"].sort_values("dist_bkk_km")
ui.hero(T("เจาะลึกตามภัย · น้ำแข็งและภูเขาไฟ", "Deep dive · Ice and volcanoes"),
        T(f"ติดตามภูเขาน้ำแข็ง {n_ice:,} ก้อน และภูเขาไฟที่มีกิจกรรม {len(vol_ev):,} ลูก"
          + (f" ใกล้กรุงเทพฯ สุดคือ {vol_ev['title'].iloc[0]} ห่าง {vol_ev['dist_bkk_km'].iloc[0]:,.0f} กม." if len(vol_ev) else ""),
          f"Tracking {n_ice:,} icebergs and {len(vol_ev):,} active volcanoes"
          + (f"; nearest to Bangkok is {vol_ev['title'].iloc[0]}, {vol_ev['dist_bkk_km'].iloc[0]:,.0f} km away" if len(vol_ev) else "")),
        T("แปลว่า: ภูเขาน้ำแข็งบอกได้ว่าลอยไปไหนและเล็กลงแค่ไหน ส่วนภูเขาไฟข้อมูลไม่มีค่าขนาด จึงบอกได้แค่ว่าที่ไหนมีกิจกรรม ไม่ได้บอกความรุนแรง",
          "Meaning: icebergs show where they drifted and how much they shrank; volcano records carry no magnitude, so they only say where activity was reported, not how severe."))
t_ice, t_volc = st.tabs([T("🧊 ภูเขาน้ำแข็ง", "🧊 Icebergs"), T("🌋 ภูเขาไฟ", "🌋 Volcanoes")])

with t_ice:
    ip = pt[(pt["category"] == "seaLakeIce") & pt["magnitude"].notna()].sort_values(["id", "date"])
    if not len(ip):
        st.info(T("ไม่มีข้อมูลภูเขาน้ำแข็งตามตัวกรองนี้", "No iceberg data under these filters."))
    else:
        def _one(g):
            km = float(np.nansum(haversine_km(g["lat"].values[:-1], g["lon"].values[:-1], g["lat"].values[1:], g["lon"].values[1:]))) if len(g) > 1 else 0.0
            return pd.Series({"title": g["title"].iloc[0], "points": len(g), "first": g["magnitude"].iloc[0], "last": g["magnitude"].iloc[-1],
                              "drift_km": km, "days": (g["date"].iloc[-1] - g["date"].iloc[0]).total_seconds() / 86400})
        ib = ip.groupby("id").apply(_one, include_groups=False).reset_index()
        ib["change"] = (ib["last"] / ib["first"] - 1) * 100
        ib = ib.sort_values("points", ascending=False)
        shrink = ib[ib["points"] > 1]
        ui.kpis([
            dict(label=T("ภูเขาน้ำแข็งที่ติดตาม", "Tracked icebergs"), value=f"{len(ib):,}", unit=T("ก้อน", "bergs")),
            dict(label=T("ลอยไกลที่สุด", "Longest drift"), value=f"{ib['drift_km'].max():,.0f}", unit=T("กม.", "km"), color="teal",
                 compare=str(ib.sort_values("drift_km", ascending=False).iloc[0]["title"])),
            dict(label=T("เล็กลงมากที่สุด", "Shrank the most"),
                 value=(f"{shrink['change'].min():,.0f}%" if len(shrink) else "-"), unit=T("เทียบจุดแรก", "vs first point"), color="danger",
                 compare=(str(shrink.sort_values("change").iloc[0]["title"]) if len(shrink) else "")),
        ])
        pick_ib = st.selectbox(T("เลือกภูเขาน้ำแข็ง", "Pick an iceberg"), ib["id"].tolist(), key="ice_pick",
                               format_func=lambda i: dict(zip(ib["id"], ib["title"])).get(i, i))
        one = ip[ip["id"] == pick_ib]
        c1, c2 = st.columns([3, 2])
        with c1:
            K.show(K.event_map(ev[ev["id"] == pick_ib], one, height=380,
                               center=dict(lat=float(one["lat"].mean()), lon=float(one["lon"].mean())), zoom=2))
        with c2:
            K.show(K.line_points(one["date"], one["magnitude"], T("พื้นที่ (ตารางไมล์ทะเล)", "Area (square nautical miles)"),
                                 T("เวลาไทย", "Thai time"), height=380))
        t = ib[["title", "points", "first", "last", "change", "drift_km", "days"]].copy()
        t.columns = [T("ก้อน", "Berg"), T("จุดเวลา", "Points"), T("พื้นที่จุดแรก (NM²)", "First area (NM²)"), T("พื้นที่จุดล่าสุด (NM²)", "Latest area (NM²)"),
                     T("เปลี่ยน (%)", "Change (%)"), T("ลอยไป (กม.)", "Drift (km)"), T("ติดตาม (วัน)", "Tracked (days)")]
        ui.table(t, height=300, fmt={t.columns[2]: "{:,.0f}", t.columns[3]: "{:,.0f}", t.columns[4]: "{:,.1f}", t.columns[5]: "{:,.0f}", t.columns[6]: "{:,.0f}"})
        ui.explain(T(f"ติดตามภูเขาน้ำแข็ง {len(ib)} ก้อน ก้อนที่ลอยไกลที่สุดเคลื่อนไป {ib['drift_km'].max():,.0f} กม.",
                     f"{len(ib)} icebergs tracked; the longest drift is {ib['drift_km'].max():,.0f} km."),
                   T("พื้นที่ที่ลดลงสะท้อนว่าก้อนน้ำแข็งแตกหรือละลาย แต่ก็อาจเป็นเพราะวิธีวัดเปลี่ยน",
                     "A falling area suggests the berg broke up or melted, but it can also be a change in how it was measured."),
                   T("เทียบเฉพาะก้อนที่มีหลายจุด และอ่านพร้อมช่วงเวลาที่ติดตาม", "Compare only bergs with several points, together with the tracking period."),
                   n=len(ip), limit=T("ตำแหน่งเป็นจุดกึ่งกลางของพื้นที่ (Polygon) ระยะลอยเป็นเส้นตรงระหว่างจุด",
                                      "Position is the centre of the area (Polygon); drift is the straight-line distance between points."))


with t_volc:
    vv = ev[ev["category"] == "volcanoes"].copy()
    if not len(vv):
        st.info(T("ไม่มีภูเขาไฟตามตัวกรองนี้", "No volcanoes under these filters."))
    else:
        vv["country"] = vv["title"].str.rsplit(",", n=1).str[-1].str.strip()
        vv = vv.sort_values("dist_bkk_km")
        ui.kpis([
            dict(label=T("ภูเขาไฟที่มีกิจกรรม", "Active volcanoes"), value=f"{len(vv):,}", unit=T("ลูก", "volcanoes")),
            dict(label=T("ใกล้กรุงเทพฯ สุด", "Nearest to Bangkok"), value=f"{vv['dist_bkk_km'].iloc[0]:,.0f}", unit=T("กม.", "km"), color="teal",
                 compare=str(vv["title"].iloc[0])),
            dict(label=T("อยู่ในอินโดนีเซีย", "In Indonesia"), value=f"{int((vv['country'] == 'Indonesia').sum()):,}", unit=T("ลูก", "volcanoes"), color="amber"),
        ])
        K.show(K.event_map(vv, None, height=380))
        t = vv[["title", "country", "status_th", "first_date", "dist_bkk_km"]].copy()
        t["first_date"] = t["first_date"].dt.strftime("%d/%m/%Y")
        t.columns = [T("ภูเขาไฟ", "Volcano"), T("ประเทศ", "Country"), T("สถานะ", "Status"), T("รายงานเมื่อ", "Reported"), T("ห่างกรุงเทพฯ (กม.)", "From Bangkok (km)")]
        ui.table(t, height=300)
        st.caption(T("ข้อมูลภูเขาไฟไม่มีค่าขนาดหรือระดับเตือน (ว่างทั้งหมด ไม่ใช่ 0) จึงบอกได้แค่ว่าที่ไหนมีกิจกรรมที่หน่วยงานรายงาน ไม่ได้บอกความรุนแรง",
                     "Volcano records carry no magnitude or alert level (all empty, not 0), so this only says where an agency reported activity, not how severe it is."))


ui.link("ตามประเภท", T("← กลับไปดูทุกประเภท", "← Back to all types"))
