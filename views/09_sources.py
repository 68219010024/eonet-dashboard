"""แหล่งข้อมูลและความลำเอียง: ข้อมูลมาจากใคร และอะไรที่มันไม่ได้บอก"""
import pandas as pd
import streamlit as st

from core import charts as K
from core import data as D
from core import topics as TP
from core import ui
from core.i18n import T
from core.i18n import T

NAME = "แหล่งข้อมูลและความลำเอียง"
ui.page(NAME)
ui.filters(NAME)
b = D.bundle()
r = b["result"]
ev = r.events
src = ev["sources"].fillna("ไม่ระบุ").str.split("|").explode().value_counts()
top, top_n = src.index[0], int(src.iloc[0])
north = float((ev["hemisphere"] == "ซีกโลกเหนือ").mean())

ui.hero(T("คุณภาพข้อมูล · แหล่งข้อมูลและความลำเอียง", "Data quality · Sources & bias"),
        T(f"หน่วยงาน {top} รายงานมากที่สุด {top_n:,} จาก {len(ev):,} เหตุการณ์ ({top_n / len(ev):.0%})",
          f"Agency {top} reported the most: {top_n:,} of {len(ev):,} events ({top_n / len(ev):.0%})"),
        T(f"แปลว่า: ภาพที่เห็นในเว็บขึ้นกับว่าใครรายงาน ไม่ใช่ภาพภัยทั้งหมดของโลก "
          f"และเหตุการณ์ {north:.0%} อยู่ซีกโลกเหนือ",
          f"Meaning: what you see depends on who reports, not on all hazards in the world, "
          f"and {north:.0%} of events are in the northern hemisphere."))

names = {}
if len(b["sources"]) and "id" in b["sources"]:
    names = dict(zip(b["sources"]["id"], b["sources"].get("title", b["sources"]["id"])))
ui.section("หน่วยงานที่รายงาน")
K.show(K.barh([f"{s} · {names.get(s, '')}".strip(" ·") for s in src.index[:12]], src.values[:12], "เหตุการณ์"))

ui.section("สิ่งที่ข้อมูลนี้ไม่ได้บอก")
c1, c2 = st.columns(2)
ui.highlight(c1, "จำกัด", "ไม่มีจำนวนผู้เสียชีวิต ความเสียหาย หรือคนที่ได้รับผลกระทบ บอกได้แค่ว่าเกิดที่ไหน เมื่อไร")
ui.highlight(c2, "จำกัด", "ประเทศที่มีหน่วยงานติดตามมาก (เช่น สหรัฐฯ) จะมีเหตุการณ์มากกว่าความจริงเมื่อเทียบประเทศอื่น")
c3, c4 = st.columns(2)
ui.highlight(c3, "ระวัง", "แต่ละประเภทใช้หน่วยต่างกัน (นอต เอเคอร์ ริกเตอร์) จึงเทียบความรุนแรงข้ามประเภทไม่ได้")
ui.highlight(c4, "ระวัง", "NASA ระบุว่า EONET ไม่ใช่แหล่งทางการสำหรับตำแหน่งและเวลาที่แม่นยำ")

ui.section("ค่าที่หายไปในข้อมูลดิบ")
miss = r.missing.sort_values("ค่าว่าง (%)", ascending=False)
K.show(K.barh(miss["คอลัมน์"], miss["ค่าว่าง (%)"], "ค่าว่าง (%)", fmt="{:,.0f}%"))
ui.explain(f"คอลัมน์ที่ว่างมากที่สุดคือ {miss.iloc[0]['คอลัมน์']} ({miss.iloc[0]['ค่าว่าง (%)']:.0f}%)",
           "ค่าขนาดว่างไม่ได้แปลว่าภัยเล็ก แค่ไม่มีการวัดหรือไม่ได้รายงาน",
           "เทียบความรุนแรงเฉพาะเหตุการณ์ที่มีค่าขนาดเท่านั้น และบอกจำนวนที่ใช้ทุกครั้ง",
           n=len(r.raw), limit="นับจากตารางดิบหลังกาง JSON (ขั้น 4)")

ui.section(T("ใครส่งข้อมูลที่ต้องแก้ มากที่สุด", "Who sends the data that needs fixing"),
           T("นับจากตารางดิบ แยกตามหน่วยงานหลักของแต่ละเหตุการณ์ ดูว่าการล้างต้องลบ แยก หรือสลับพิกัดแถวของหน่วยงานไหน และค่าขนาดว่างกี่ %",
             "Counted from the raw table by each event's main agency: which agency's rows were deleted, set aside or had coordinates swapped, and what share has no magnitude."))
_sw = r.examples.get(6)
_q = TP.quality_by_source(r.raw, r.deleted, r.set_aside, _sw["row_no"] if _sw is not None and len(_sw) else pd.Series(dtype=int))
_names = dict(zip(b["sources"]["id"], b["sources"].get("title", b["sources"]["id"]))) if len(b["sources"]) and "id" in b["sources"] else {}
_q.insert(1, "name", _q["src"].map(lambda x: _names.get(x, "")))
_q.columns = [T("หน่วยงาน", "Agency"), T("ชื่อ", "Name"), T("แถวดิบ", "Raw rows"), T("เหตุการณ์", "Events"), T("ลบ", "Deleted"),
              T("แยกออก", "Set aside"), T("พิกัดสลับด้านที่แก้", "Swapped coords fixed"), T("ค่าขนาดว่าง (%)", "No magnitude (%)")]
ui.table(_q, height=300, fmt={_q.columns[7]: "{:,.1f}"})
_top_sw = _q.sort_values(_q.columns[6], ascending=False).iloc[0]
ui.explain(T(f"พิกัดสลับด้านทั้งหมดมาจาก {_top_sw[_q.columns[0]]} ({int(_top_sw[_q.columns[6]])} แถว) และค่าขนาดว่างสูงสุดอยู่ที่ {_q.sort_values(_q.columns[7], ascending=False).iloc[0][_q.columns[0]]}",
             f"All swapped coordinates come from {_top_sw[_q.columns[0]]} ({int(_top_sw[_q.columns[6]])} rows), and the highest share without magnitude is {_q.sort_values(_q.columns[7], ascending=False).iloc[0][_q.columns[0]]}"),
           T("ปัญหาคุณภาพกระจุกที่บางหน่วยงาน ไม่ได้กระจายเท่ากัน", "Quality problems cluster at some agencies rather than spreading evenly."),
           T("ถ้าใช้ข้อมูลหน่วยงานนั้นต่อ ให้ตรวจพิกัดและค่าขนาดก่อนเสมอ", "If you reuse that agency's data, check coordinates and magnitude first."),
           n=len(r.raw), limit=T("ค่าขนาดว่างของภูเขาไฟ 100% เป็นธรรมชาติของข้อมูลชนิดนี้ ไม่ใช่ความผิดของหน่วยงาน",
                                  "A volcano's 100% empty magnitude is the nature of that data type, not the agency's fault."))
