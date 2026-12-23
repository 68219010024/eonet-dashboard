"""ตามเวลา: แต่ละวันมีเหตุการณ์ใหม่กี่ครั้ง"""
import pandas as pd
import streamlit as st

from core import charts as K
from core import data as D
from core import ui
from core.i18n import T

NAME = "ตามเวลา"
ui.page(NAME)
ev, pt = ui.filters(NAME)
# นับวันเริ่มเฉพาะเหตุการณ์ที่เริ่มในช่วงที่เลือก (เหตุการณ์เก่าที่ยังเกิดอยู่ เช่น น้ำแข็งทะเล ไม่ถูกนับเป็นวันเริ่มใหม่)
_since = D.result().fetched_at - pd.Timedelta(days=D.WINDOWS.get(st.session_state["flt"]["window"], 90))
_old = int((ev["first_date"] < _since).sum())
ev = ev[ev["first_date"] >= _since]

if not ui.guard_empty(ev):
    d = ev.assign(day=ev["first_date"].dt.tz_localize(None).dt.normalize())
    daily = d.groupby(["day", "category_th"]).size().rename("n").reset_index()
    per_day = d.groupby("day").size()
    peak_day, peak_n = per_day.idxmax(), int(per_day.max())
    med = float(per_day.median())
    wk = d.assign(wd=d["day"].dt.day_of_week).groupby("wd").size()

    ui.hero(T("สถานการณ์ · ตามเวลา", "Situation · Over time"),
            T(f"วันที่มีเหตุการณ์เริ่มมากที่สุดคือ {peak_day:%d/%m/%Y} มี {peak_n:,} เหตุการณ์ "
              f"สูงกว่าวันปกติ ({med:,.0f} เหตุการณ์) {peak_n / max(med, 1):.1f} เท่า",
              f"The busiest day was {peak_day:%d/%m/%Y} with {peak_n:,} events, "
              f"{peak_n / max(med, 1):.1f} times a normal day ({med:,.0f} events)"),
            T("แปลว่า: ภัยไม่ได้เกิดสม่ำเสมอทุกวัน มีบางวันที่เกิดพร้อมกันมาก ควรดูว่าวันนั้นเป็นภัยประเภทไหน",
              "Meaning: hazards do not occur evenly; some days have many at once. Check which type drove that day."))

    ui.section("เหตุการณ์ที่เริ่มในแต่ละวัน")
    K.show(K.stacked_daily(daily, "day", "category_th", "เหตุการณ์ที่เริ่ม"))
    with st.expander(T("🧊 ดูแบบ 3 มิติ: วัน × แถบละติจูด × จำนวน (ลากหมุนได้)",
                       "🧊 3D view: day × latitude band × count (drag to rotate)")):
        K.show(K.surface_3d(ev))
        st.caption(T("ความสูง = จำนวนเหตุการณ์ที่เริ่มในวันนั้นของแถบละติจูดนั้น แถบ 0° ถึง 30° คือเขตร้อนซีกเหนือ รวมไทย",
                     "Height = events started that day in that latitude band. The 0° to 30° band is the northern tropics, including Thailand."))
    top_cat = daily[daily["day"] == peak_day].sort_values("n", ascending=False).iloc[0]
    ui.explain(f"วันที่ {peak_day:%d/%m} มี {peak_n:,} เหตุการณ์ ส่วนใหญ่เป็น{top_cat['category_th']} "
               f"{int(top_cat['n'])} เหตุการณ์",
               "วันที่สูงผิดปกติมักมาจากภัยประเภทเดียวที่รายงานเข้ามาพร้อมกัน",
               "ก่อนสรุปว่าวันนั้นอันตราย ให้ดูว่าหน่วยงานรายงานเป็นชุดหรือไม่ (หน้าแหล่งข้อมูล)",
               n=len(ev), limit=f"นับตามวันของจุดแรก เวลาไทย ไม่รวม {_old:,} เหตุการณ์ที่เริ่มก่อนช่วงนี้แต่ยังมีจุดในช่วง")

    names = ["จันทร์", "อังคาร", "พุธ", "พฤหัสบดี", "ศุกร์", "เสาร์", "อาทิตย์"]
    wk = wk.reindex(range(7), fill_value=0)
    ui.section("แยกตามวันในสัปดาห์",
               "ภัยธรรมชาติไม่รู้จักวันหยุด ถ้าวันเสาร์-อาทิตย์ต่ำกว่าวันทำงานมาก อาจเป็นเพราะคนรายงานน้อยลง")
    K.show(K.bars(names, wk.values, "เหตุการณ์ที่เริ่ม", height=300))
