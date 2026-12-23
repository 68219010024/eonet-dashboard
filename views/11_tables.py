"""ตารางและส่งออก + เปิดดูเหตุการณ์ทีละรายการ (เจาะลึกชั้นเหตุการณ์)"""
import html

import pandas as pd
import streamlit as st

from core import charts as K
from core import data as D
from core import ui
from core.i18n import T

NAME = "ตารางและส่งออก"
ui.page(NAME)
ev, pt = ui.filters(NAME)

ui.hero(T("ข้อมูลและคู่มือ · ตารางและส่งออก", "Data & guide · Tables & export"),
        T(f"ตารางสะอาดตามตัวกรองตอนนี้มี {len(ev):,} เหตุการณ์ และ {len(pt):,} จุดเวลา",
          f"With the current filters, the clean tables hold {len(ev):,} events and {len(pt):,} time points"),
        T("แปลว่า: ทุกแถวในหน้านี้ผ่านการล้างครบ 18 ขั้นแล้ว แถวที่ลบหรือแยกออกอยู่หน้าคุณภาพข้อมูล ไม่อยู่ที่นี่",
          "Meaning: every row here passed all 18 cleaning steps. Deleted or set-aside rows are on the data-quality pages, not here."))

tab_tbl, tab_one = st.tabs([T("📋 ตารางและดาวน์โหลด", "📋 Tables & download"),
                            T("🔎 เปิดดูเหตุการณ์ทีละรายการ", "🔎 Open one event")])

with tab_tbl:
    which = st.segmented_control(T("ตาราง", "Table"), ["events", "points"], default="events", key="tbl_which",
                                 format_func=lambda v: {"events": T("รายเหตุการณ์", "Per event"),
                                                        "points": T("รายจุดเวลา", "Per time point")}.get(v, v))
    df = ev if which != "points" else pt
    q = st.text_input(T("ค้นหาจากชื่อเหตุการณ์", "Search by event title"), "", key="tbl_q")
    if q:
        df = df[df["title"].str.contains(q, case=False, na=False)]
    if not ui.guard_empty(df):
        from core.export import thai_columns
        PAGE = 200
        n_pages = max(1, -(-len(df) // PAGE))
        pg = st.number_input(T(f"หน้า (หน้าละ {PAGE} แถว จาก {n_pages:,} หน้า)", f"Page ({PAGE} rows each, of {n_pages:,})"), 1, n_pages, 1,
                             key=f"tbl_page_{which}") if n_pages > 1 else 1
        ui.table(thai_columns(df.iloc[(pg - 1) * PAGE: pg * PAGE]), height=480, max_rows=PAGE)
        ui.download(df, "ตาราง" + (T("รายจุดเวลา", "รายจุดเวลา") if which == "points" else "รายเหตุการณ์"))
        st.caption(T("เวลาทุกช่องเป็นเวลาไทย · ช่องว่าง = ไม่มีค่าในข้อมูล ไม่ใช่ 0",
                     "All times are Thai time · an empty cell = no value in the data, not 0"))

with tab_one:
    st.markdown(T("ค้นหาแล้วเลือกเหตุการณ์ 1 รายการ เพื่อดูเส้นทาง ค่าขนาดตามเวลา ทุกจุดเวลา และลิงก์ไปตรวจเทียบกับ NASA",
                  "Search and pick one event to see its path, magnitude over time, every time point, and a link to check it against NASA."))
    q2 = st.text_input(T("ค้นหาชื่อหรือรหัสเหตุการณ์", "Search event title or ID"), "", key="one_q")
    pool = ev if not q2 else ev[ev["title"].str.contains(q2, case=False, na=False) | ev["id"].str.contains(q2, case=False, na=False)]
    pool = pool.sort_values(["n_points", "first_date"], ascending=[False, False])
    if not len(pool):
        st.info(T("ไม่พบเหตุการณ์ที่ตรงกับคำค้น", "No event matches the search"))
    else:
        st.caption(T(f"พบ {len(pool):,} เหตุการณ์ (แสดง 300 รายการแรกในรายการเลือก เรียงจากจุดเวลามากไปน้อย)",
                     f"{len(pool):,} events found (the first 300 are listed, most time points first)"))
        opts = pool.head(300).set_index("id")
        labels = {i: f"{opts.at[i, 'title']} · {opts.at[i, 'category_th']} · {i}" for i in opts.index}
        pick = st.selectbox(T("เหตุการณ์", "Event"), opts.index.tolist(), key="one_pick",
                            format_func=lambda i: labels.get(i, i))
        row = opts.loc[pick]
        one = D.result().points[D.result().points["id"] == pick].sort_values("date")
        mag = row["magnitude_max"]
        ui.kpis([
            dict(label=T("ประเภท", "Type"), value=html.escape(str(row["category_th"])), unit=T(row["status_th"], {"ยังเกิดอยู่": "Ongoing", "สิ้นสุดแล้ว": "Ended"}.get(row["status_th"], row["status_th"])), color="water"),
            dict(label=T("เริ่ม (เวลาไทย)", "Started (Thai time)"), value=f"{row['first_date']:%d/%m/%Y}",
                 unit=f"{row['first_date']:%H:%M}", color="teal"),
            dict(label=T("ระยะเวลา", "Duration"), value=f"{row['duration_days']:,.1f}", unit=T("วัน", "days"), color="amber"),
            dict(label=T("ขนาดสูงสุด", "Max magnitude"),
                 value=("-" if pd.isna(mag) else f"{mag:,.0f}"),
                 unit=(str(row["magnitude_unit"]) if pd.notna(row["magnitude_unit"]) else T("ไม่มีค่าขนาด (ค่าว่าง ไม่ใช่ 0)", "no magnitude (empty, not 0)")),
                 color="danger"),
        ])
        c1, c2 = st.columns([3, 2])
        with c1:
            ev_one = ev[ev["id"] == pick]
            K.show(K.event_map(ev_one, one, height=400, center=dict(lat=float(one["lat"].mean()), lon=float(one["lon"].mean())),
                               zoom=3 if len(one) > 1 else 4, show_bkk=False))
        with c2:
            if one["magnitude"].notna().any():
                K.show(K.line_points(one["date"], one["magnitude"], f"{T('ค่าขนาด', 'Magnitude')} ({row['magnitude_unit']})",
                                     T("เวลาไทย", "Thai time"), height=400))
            else:
                st.info(T("เหตุการณ์นี้ไม่มีค่าขนาด (ค่าว่าง ไม่ได้เติม 0) จึงไม่มีกราฟ",
                          "This event has no magnitude (empty, not filled with 0), so there is no chart."))
        ui.explain(T(f"{html.escape(str(row['title']))} มี {len(one):,} จุดเวลา ห่างกรุงเทพฯ {row['dist_bkk_km']:,.0f} กม.",
                     f"{html.escape(str(row['title']))} has {len(one):,} time points and is {row['dist_bkk_km']:,.0f} km from Bangkok."),
                   T("จุดเวลามากแปลว่าถูกติดตามต่อเนื่อง จุดเดียวอาจเป็นเหตุการณ์สั้นหรือเพิ่งถูกรายงาน",
                     "Many points mean it was tracked over time; a single point may be a short or newly reported event."),
                   T("ถ้าจะใช้อ้างอิง ให้เทียบกับหน้าเหตุการณ์ของ NASA ด้านล่างทุกครั้ง",
                     "If you cite it, always compare with the NASA event page below."),
                   n=len(one), limit=T("เวลาในเว็บนี้เป็นเวลาไทย (UTC+7) ส่วนของ NASA เป็น UTC", "Times here are Thai time (UTC+7); NASA uses UTC."))
        st.link_button(T("ตรวจเทียบกับ NASA EONET ↗", "Check against NASA EONET ↗"),
                       f"https://eonet.gsfc.nasa.gov/api/v3/events/{pick}")
        t = one[["date", "lon", "lat", "magnitude", "magnitude_unit", "is_polygon"]].copy()
        t["date"] = t["date"].dt.strftime("%d/%m/%Y %H:%M")
        t.columns = [T("เวลาไทย", "Thai time"), T("ลองจิจูด", "Longitude"), T("ละติจูด", "Latitude"),
                     T("ขนาด", "Magnitude"), T("หน่วย", "Unit"), T("เป็นพื้นที่ (ใช้จุดกึ่งกลาง)", "Area (centre point used)")]
        ui.section(T("ทุกจุดเวลาของเหตุการณ์นี้", "Every time point of this event"))
        ui.table(t, height=300)
        ui.download(one, f"เหตุการณ์_{pick}")

st.caption(T("เปิดดูทีละรายการจากภาพรวมได้ที่หน้า ตามประเภท (เจาะลึกตามประเทศ)", "You can also get here from By type (drill down by country)."))
