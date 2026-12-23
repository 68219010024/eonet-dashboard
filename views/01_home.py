"""หน้าแรก: ตอนนี้โลกมีภัยธรรมชาติอะไร ที่ไหน มากแค่ไหน"""
import pandas as pd
import streamlit as st

from core import charts as K
from core import data as D
from core import ui
from core.i18n import T

NAME = "หน้าแรก"
ui.page(NAME)
ev, pt = ui.filters(NAME)
r = D.result()

if not ui.guard_empty(ev):
    n = len(ev)
    open_n = int((ev["status_th"] == "ยังเกิดอยู่").sum())
    top = ev["category_th"].value_counts()
    top_cat, top_n = top.index[0], int(top.iloc[0])
    # NASA เผยแพร่ช้าราว 2-4 วัน ช่วง 24 ชั่วโมงจึงเป็น 0 เกือบเสมอ ใช้ 7 วันแทน
    new7 = ev[ev["first_date"] >= r.fetched_at - pd.Timedelta(days=7)]
    near = ev[ev["in_sea"]]
    win = st.session_state["flt"]["window"]

    ui.hero(T("ภัยธรรมชาติทั่วโลก · ข้อมูลจาก NASA EONET", "Natural hazards worldwide · data from NASA EONET"),
            T(f"ช่วง {win} ล่าสุด โลกมีภัยธรรมชาติ {n:,} เหตุการณ์ "
              f"และ {top_cat} มากที่สุด {top_n:,} เหตุการณ์ ({top_n / n:.0%})",
              f"In the last {win}, the world had {n:,} natural events, and {top_cat} led with {top_n:,} ({top_n / n:.0%})"),
            T(f"แปลว่า: ยังเกิดอยู่ตอนนี้ {open_n:,} เหตุการณ์ อยู่ในอาเซียน {len(near):,} เหตุการณ์ "
              f"ข้อมูลผ่านการล้าง 18 ขั้นแล้ว และแถวที่น่าสงสัยถูกแยกออกไม่นำมาคิด",
              f"Meaning: {open_n:,} events are ongoing now and {len(near):,} are in ASEAN. "
              f"The data went through 18 cleaning steps; suspicious rows are set aside and not counted."))

    ui.kpis([
        dict(label=T("เหตุการณ์ทั้งหมด", "All events"), value=f"{n:,}", unit=T(f"ช่วง {win}", f"last {win}")),
        dict(label=T("ยังเกิดอยู่", "Ongoing"), value=f"{open_n:,}", unit=T("เหตุการณ์", "events"), color="danger",
             compare=T(f"{open_n / n:.0%} ของทั้งหมด", f"{open_n / n:.0%} of all")),
        dict(label=T("เริ่มใน 7 วันล่าสุด", "Started in last 7 days"), value=f"{len(new7):,}",
             unit=T("เหตุการณ์", "events"), color="amber",
             compare=T("NASA เผยแพร่ช้าราว 2–4 วัน", "NASA publishes about 2–4 days late")),
        dict(label=T("อยู่ในอาเซียน", "In ASEAN"), value=f"{len(near):,}", unit=T("เหตุการณ์", "events"), color="teal",
             compare=(T(f"ใกล้กรุงเทพฯ สุด {near['dist_bkk_km'].min():,.0f} กม.",
                        f"Nearest to Bangkok {near['dist_bkk_km'].min():,.0f} km") if len(near) else T("ไม่มี", "None"))),
    ])

    from core import report as _report
    st.markdown("**" + T("ดาวน์โหลดรายงานสรุปสถานการณ์", "Download the situation report") + "**")
    _stamp = f"{r.fetched_at:%Y-%m-%d}"
    _d1, _d2, _d3, _d4 = st.columns(4)
    _d1.download_button(T("⬇ PDF", "⬇ PDF"), lambda: _report.build_pdf(), file_name=f"hazard-report-{_stamp}.pdf",
                        mime="application/pdf", key="dl_rep_pdf", on_click="ignore", width="stretch",
                        help=T("สรุป 1–2 หน้า A4 พร้อมกราฟและคำเตือน", "1–2 A4 pages with a chart and cautions"))
    _d2.download_button(T("⬇ Excel", "⬇ Excel"), lambda: _report.build_xlsx(), file_name=f"hazard-report-{_stamp}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key="dl_rep_xlsx", on_click="ignore",
                        width="stretch", help=T("หลายแผ่น: สรุปพร้อมกราฟ ตามประเภท ตามประเทศ ขั้นตอนการล้าง และรายเหตุการณ์ทั้งหมด",
                                                "Several sheets: summary with chart, by type, by country, cleaning steps and every event"))
    _d3.download_button(T("⬇ CSV", "⬇ CSV"), lambda: _report.build_csv(), file_name=f"hazard-report-{_stamp}.csv",
                        mime="text/csv", key="dl_rep_csv", on_click="ignore", width="stretch",
                        help=T("ตารางเดียว (หมวด รายการ ค่า หมายเหตุ) เปิดใน Excel ได้ภาษาไทยไม่เพี้ยน", "One table (section, item, value, note); opens in Excel with Thai intact"))
    _d4.download_button(T("⬇ HTML", "⬇ HTML"), lambda: _report.build_html().encode("utf-8"), file_name=f"hazard-report-{_stamp}.html",
                        mime="text/html", key="dl_rep_html", on_click="ignore", width="stretch",
                        help=T("ไฟล์เดียว เปิดในเบราว์เซอร์", "Single file; opens in a browser"))
    ui.section(T("แผนที่เหตุการณ์", "Event map"),
               T("จุด = ตำแหน่งล่าสุดของแต่ละเหตุการณ์ เส้น = เส้นทางของเหตุการณ์ที่มีหลายจุด เช่น พายุ",
                 "Dot = latest position of each event. Line = path of events with several points, such as storms."))
    view = st.segmented_control(T("มุมมอง", "View"), ["flat", "globe", "time"], default="flat", key="home_view",
                                format_func=lambda v: {"flat": T("🗺 แผนที่แบน", "🗺 Flat map"),
                                                       "globe": T("🌐 ลูกโลก 3 มิติ", "🌐 3D globe"),
                                                       "time": T("⏱ ไทม์แลปส์ 90 วัน", "⏱ 90-day time-lapse")}.get(v, v))
    if view == "time":
        st.markdown('<div class="fd-3d-note">' + T("กด ▶ เพื่อเล่นย้อนหลังทีละ 2 วัน หรือลากแถบวันที่ จุดสว่างใหญ่คือจุดใหม่ใน 4 วันล่าสุดของวันนั้น จุดจางคือจุดเก่าที่สะสมมา ลากเพื่อหมุนลูกโลกได้ "
                                                    "(เครื่องช้าอาจกระตุก ใช้ลูกโลกธรรมดาแทนได้)",
                                                    "Press ▶ to replay in 2-day steps or drag the date bar. Bright large dots are points of the last 4 days up to that day; faint dots are older ones. "
                                                    "Drag to rotate (a slow device may stutter; use the plain globe instead).") + "</div>",
                    unsafe_allow_html=True)
        K.show(K.globe_timelapse(pt, height=600))
    elif view == "globe":
        st.markdown('<div class="fd-3d-note">' + T("ลากเพื่อหมุนลูกโลก เลื่อนล้อเมาส์เพื่อซูม ชี้จุดเพื่อดูรายละเอียด",
                                                    "Drag to rotate, scroll to zoom, hover a dot for details") + "</div>",
                    unsafe_allow_html=True)
        K.show(K.globe(ev, pt, height=580))
    else:
        K.show(K.event_map(ev, pt, height=540))
    with st.expander(T("▶ ดูภาพเคลื่อนไหวรายวัน (กดปุ่มเล่นใต้แผนที่)", "▶ Daily animation (press play under the map)")):
        K.show(K.replay_map(pt, height=520))

    ui.section(T("เหตุการณ์ที่เริ่มใน 7 วันล่าสุด", "Events started in the last 7 days"))
    if len(new7):
        t = new7.sort_values("first_date", ascending=False)[["title", "category_th", "first_date", "dist_bkk_km"]]
        t = t.assign(first_date=t["first_date"].dt.strftime("%d/%m %H:%M"))
        t.columns = [T("ชื่อเหตุการณ์", "Event"), T("ประเภท", "Type"), T("เริ่ม (เวลาไทย)", "Started (Thai time)"), T("ห่างกรุงเทพฯ (กม.)", "From Bangkok (km)")]
        ui.table(t, height=300)
    else:
        st.info(T("ไม่มีเหตุการณ์ใหม่ใน 7 วันล่าสุดตามตัวกรองนี้", "No new events in the last 7 days for this filter"))

    c1, c2 = st.columns(2)
    ui.highlight(c1, "เด่น", T(f"{top_cat} เป็นภัยที่พบมากที่สุด {top_n:,} จาก {n:,} เหตุการณ์", f"{top_cat} is the most common hazard: {top_n:,} of {n:,} events"))
    ui.highlight(c2, "จำกัด", T("NASA ใช้ EONET ดูภาพรวม ไม่ใช่แหล่งทางการสำหรับตำแหน่งและเวลาที่แม่นยำ "
                 "และนับได้เฉพาะเหตุการณ์ที่มีหน่วยงานรายงานเข้ามา",
                 "EONET is for an overview, not an official source for exact place and time, "
                 "and only counts events that an agency reported."))
    ui.link("ก่อน-หลังทำความสะอาด", T("ดูว่าล้างข้อมูลอะไรไปบ้างก่อนได้ตัวเลขนี้ →", "See what was cleaned before these numbers →"))
