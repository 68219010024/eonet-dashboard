"""คำถามและข้อสรุป"""
import html

import streamlit as st

from core import data as D
from core import ui
from core import i18n
from core.i18n import T

NAME = "คำถามและข้อสรุป"
ui.page(NAME)
ui.filters(NAME)
r = D.result()
ev = r.events
n = len(ev)
cat = ev["category_th"].value_counts()
open_n = int((ev["status_th"] == "ยังเกิดอยู่").sum())
near = ev[ev["in_sea"]].sort_values("dist_bkk_km")
storms = ev[(ev["category"] == "severeStorms") & (ev["magnitude_unit"] == "kts")]
med_dur = ev.groupby("category_th")["duration_days"].median().sort_values(ascending=False)

ui.hero(T("สรุป · คำถามและข้อสรุป", "Summary · Questions & conclusions"),
        T(f"ใน {D.DAYS} วันล่าสุด โลกมีภัยธรรมชาติ {n:,} เหตุการณ์ ยังเกิดอยู่ {open_n:,} เหตุการณ์",
          f"In the last {D.DAYS} days the world had {n:,} natural events, {open_n:,} still ongoing"),
        T("แปลว่า: คำตอบทุกข้อด้านล่างคำนวณใหม่ทุก 15 นาทีจากข้อมูลสด ไม่ได้พิมพ์ค้างไว้",
          "Meaning: every answer below is recomputed every 15 minutes from live data; nothing is typed in by hand. "
          "(Detailed answers below are in Thai for now.)"))

ui.question(T("ภัยประเภทไหนเกิดบ่อยที่สุด", "Which hazard type is most frequent?"),
            T(f"{cat.index[0]} {int(cat.iloc[0]):,} เหตุการณ์ ({cat.iloc[0] / n:.0%}) "
              + (f"รองลงมาคือ {cat.index[1]} {int(cat.iloc[1]):,} เหตุการณ์" if len(cat) > 1 else ""),
              f"{i18n.cat(cat.index[0])} with {int(cat.iloc[0]):,} events ({cat.iloc[0] / n:.0%}). "
              + (f"Next is {i18n.cat(cat.index[1])} with {int(cat.iloc[1]):,}." if len(cat) > 1 else "")))
ui.question(T("ภัยประเภทไหนอยู่นานที่สุด", "Which hazard type lasts longest?"),
            T(f"{med_dur.index[0]} ค่ากลาง {med_dur.iloc[0]:,.1f} วันต่อเหตุการณ์ "
              f"ภัยที่เกิดบ่อยกับภัยที่อยู่นาน เป็นคนละประเภทกันได้",
              f"{i18n.cat(med_dur.index[0])}, median {med_dur.iloc[0]:,.1f} days per event. "
              f"The most frequent hazard and the longest-lasting one can be different types."))
ui.question(T("ประเทศไทยและอาเซียนเสี่ยงแค่ไหนตอนนี้", "How exposed are Thailand and ASEAN right now?"),
            T((f"อาเซียนมี {len(near):,} เหตุการณ์ ({len(near) / n:.0%} ของโลก) ใกล้กรุงเทพฯ ที่สุดคือ "
               f"{near.iloc[0]['category_th']} ห่าง {near.iloc[0]['dist_bkk_km']:,.0f} กม."
               if len(near) else "ช่วงนี้ไม่มีเหตุการณ์ในกรอบอาเซียน"),
              (f"ASEAN has {len(near):,} events ({len(near) / n:.0%} of the world); the nearest to Bangkok is "
               f"{i18n.cat(near.iloc[0]['category_th'])}, {near.iloc[0]['dist_bkk_km']:,.0f} km away."
               if len(near) else "No events in the ASEAN box right now.")))
if len(storms):
    s = storms.sort_values("magnitude_max", ascending=False).iloc[0]
    ui.question(T("พายุลูกไหนแรงที่สุด", "Which storm is strongest?"),
                T(f"{html.escape(str(s['title']))} ลมสูงสุด {s['magnitude_max']:,.0f} นอต จากพายุที่มีค่าลม {len(storms):,} ลูก",
                  f"{html.escape(str(s['title']))}, peak wind {s['magnitude_max']:,.0f} kt, out of {len(storms):,} storms with wind data"))
ui.question(T("ข้อมูลเชื่อได้แค่ไหน", "How far can the data be trusted?"),
            T(f"ล้างข้อมูล 18 ขั้น ลบ {len(r.deleted):,} แถว แยกออก {len(r.set_aside):,} แถว "
              f"ตรวจผ่าน {int((r.checks['ผล'] == 'ผ่าน').sum())} จาก {len(r.checks)} ข้อ "
              "แต่ข้อมูลบอกได้แค่ที่ไหนและเมื่อไร ไม่บอกความเสียหาย",
              f"18 cleaning steps deleted {len(r.deleted):,} rows and set aside {len(r.set_aside):,}; "
              f"{int((r.checks['ผล'] == 'ผ่าน').sum())} of {len(r.checks)} checks pass. "
              "The data says where and when, not the damage."))

ui.section(T("ข้อเสนอของทีม", "The team's recommendations"))
ui.marks_legend()
c1, c2 = st.columns(2)
ui.highlight(c1, "ทำ", T("ใช้เว็บนี้เป็นจุดเริ่มดูภาพรวม แล้วตามต่อที่หน่วยงานทางการของแต่ละประเทศ "
             "สำหรับไทยคือกรมอุตุนิยมวิทยาและกรมป้องกันและบรรเทาสาธารณภัย",
             "Use this site as a starting overview, then follow up with each country's official agency; "
             "for Thailand that is the Meteorological Department and the Department of Disaster Prevention and Mitigation."))
ui.highlight(c2, "ทำ", T("ถ้านำไปใช้จริง ควรเพิ่มข้อมูลประชากรรอบจุดเกิดเหตุ เพื่อบอกว่าภัยไหนกระทบคนมาก",
             "For real use, add population around each event to show which hazards affect many people."))
c3, c4 = st.columns(2)
ui.highlight(c3, "จำกัด", T("ข้อมูลหน้านี้ย้อนหลัง 90 วัน สรุปแนวโน้มระยะยาว เช่น โลกร้อนทำให้ภัยมากขึ้น ไม่ได้ (ดูหน้าแนวโน้มและฤดูกาลสำหรับสถิติหลายปี ซึ่งมีข้อจำกัดเรื่องการรายงาน)",
             "These pages cover 90 days, so they cannot support long-term claims such as warming causing more hazards (see Trends & seasons for multi-year statistics, which have reporting limits)."))
ui.highlight(c4, "ระวัง", T("จำนวนเหตุการณ์ขึ้นกับว่าหน่วยงานไหนรายงาน ไม่ใช่จำนวนภัยทั้งหมดของโลก",
             "Event counts depend on which agencies report; they are not all hazards in the world."))
