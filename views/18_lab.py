"""ห้องทดลองเกณฑ์การล้าง: ปรับเกณฑ์ขั้น 11 และ 14 แล้วดูว่ากี่แถวย้ายที่"""
import pandas as pd
import streamlit as st

from core import data as D
from core import ui
from core.i18n import T

NAME = "ห้องทดลองเกณฑ์การล้าง"
ui.page(NAME)
ui.filters(NAME)

r = D.result()
log = r.log_df()
clean_n = len(r.points)
_d11 = log.set_index("ขั้น")
ui.hero(T("เครื่องมือ · ห้องทดลองเกณฑ์การล้าง", "Tools · Cleaning threshold lab"),
        T(f"เกณฑ์ของทีมแยกแถวออก {int(_d11.at[11, 'แยกออก'] + _d11.at[14, 'แยกออก']):,} แถวในขั้น 11 และ 14 เหลือใช้วิเคราะห์ {clean_n:,} แถว ลองปรับเกณฑ์ดูได้",
          f"With the team's thresholds, steps 11 and 14 set aside {int(_d11.at[11, 'แยกออก'] + _d11.at[14, 'แยกออก']):,} rows, leaving {clean_n:,} for analysis; try your own thresholds"),
        T("แปลว่า: เกณฑ์ที่ใช้วิจารณญาณเปลี่ยนผลได้จริง ทีมเลือกเกณฑ์จากสถิติโลกและพฤติกรรมของข้อมูล ผลที่ลองที่นี่ไม่กระทบหน้าวิเคราะห์",
          "Meaning: judgement-based thresholds really change the result. The team picked them from world records and data behaviour; trying others here never changes the analysis pages."))
ui.section(T("ปรับเกณฑ์แล้วดูผล", "Adjust and see the effect"),
           T("ลองปรับเกณฑ์ของขั้นที่ใช้วิจารณญาณ (ขั้น 11, 14) แล้วดูว่ากี่แถวย้ายที่ ผลที่นี่ใช้ดูเท่านั้น "
             "ไม่ไปเปลี่ยนตัวเลขในหน้าวิเคราะห์ใด ๆ ตัวเลขของเว็บยังใช้เกณฑ์ของทีมเสมอ",
             "Change the judgement-based thresholds (steps 11 and 14) and see how many rows move. Results here are for "
             "exploration only and never change the analysis pages; the site always uses the team's thresholds."))
from core import clean as _C  # noqa: E402

_d = _C.DEFAULT_PARAMS
with st.form("lab_form"):
    f1, f2, f3 = st.columns(3)
    p_km = f1.slider(T("ขั้น 11: ห่างกันไม่เกิน (กม.)", "Step 11: within (km)"), 1, 150, int(_d["dup_km"]))
    p_hr = f2.slider(T("ขั้น 11: เริ่มห่างกันไม่เกิน (ชม.)", "Step 11: start within (hours)"), 1, 96, int(_d["dup_hours"]))
    p_ti = f3.slider(T("ขั้น 11: ชื่อคล้ายกันอย่างน้อย (%)", "Step 11: title similarity at least (%)"), 30, 100,
                     int(_d["dup_title"] * 100), step=5)
    f4, f5, _ = st.columns(3)
    p_st = f4.slider(T("ขั้น 14: ลมพายุสูงสุดที่ยอมรับ (นอต)", "Step 14: max storm wind accepted (kt)"), 100, 300,
                     int(_d["max_storm_kts"]), step=5)
    p_fi = f5.select_slider(T("ขั้น 14: ไฟป่าใหญ่สุดที่ยอมรับ (เอเคอร์)", "Step 14: max wildfire size accepted (acres)"),
                            [100_000, 500_000, 1_000_000, 5_000_000, 10_000_000, 20_000_000], int(_d["max_fire_acres"]))
    go_lab = st.form_submit_button(T("รันด้วยเกณฑ์นี้", "Run with these thresholds"))
if go_lab:
    params = {"dup_km": float(p_km), "dup_hours": float(p_hr), "dup_title": p_ti / 100, "max_storm_kts": float(p_st),
              "max_fire_acres": float(p_fi)}
    with st.spinner(T("กำลังล้างข้อมูลใหม่ด้วยเกณฑ์นี้...", "Re-cleaning with these thresholds...")):
        lab = D.lab_run(tuple(sorted(params.items())))
    base_log, lab_log = log.set_index("ขั้น"), lab.log_df().set_index("ขั้น")
    rows = []
    for k in (7, 10, 11, 14, 15):
        rows.append({T("ขั้น", "Step"): k, T("ชื่อขั้น", "Name"): base_log.at[k, "ชื่อขั้น"],
                     T("ลบ/แยก (เกณฑ์ทีม)", "Deleted/set aside (team)"): int(base_log.at[k, "ลบ"] + base_log.at[k, "แยกออก"]),
                     T("ลบ/แยก (เกณฑ์ที่ลอง)", "Deleted/set aside (your test)"): int(lab_log.at[k, "ลบ"] + lab_log.at[k, "แยกออก"])})
    moved = len(lab.points) - clean_n
    st.markdown(T(f"**ผล:** ใช้วิเคราะห์ได้ {len(lab.points):,} แถว (เกณฑ์ทีม {clean_n:,}) "
                  f"{'เพิ่มขึ้น' if moved >= 0 else 'ลดลง'} {abs(moved):,} แถว · {len(lab.events):,} เหตุการณ์ (เกณฑ์ทีม {len(r.events):,})",
                  f"**Result:** {len(lab.points):,} rows usable (team: {clean_n:,}), "
                  f"{'up' if moved >= 0 else 'down'} {abs(moved):,} · {len(lab.events):,} events (team: {len(r.events):,})"))
    ui.table(pd.DataFrame(rows), height=240)
    new_aside = lab.set_aside[~lab.set_aside["row_no"].isin(r.set_aside["row_no"])]
    if len(new_aside):
        st.caption(T(f"แถวที่เกณฑ์ใหม่แยกออกเพิ่ม {len(new_aside):,} แถว (แสดง 15 แถวแรก)",
                     f"{len(new_aside):,} extra rows set aside by your thresholds (first 15 shown)"))
        ui.table(new_aside[["ขั้น", "เหตุผล", "id", "title"]].head(15), height=260)
    st.caption(T("ถ้าเกณฑ์หลวมจนแยกเหตุการณ์ที่ไม่ได้ซ้ำกันจริงออกไปมาก ๆ ข้อมูลจะหาย ถ้าเกณฑ์เข้มเกินไป ข้อมูลซ้ำจะหลุดเข้ามาในหน้าวิเคราะห์ "
                 "ทีมจึงเลือกเกณฑ์จากสถิติโลกและพฤติกรรมของข้อมูลจริง ไม่ใช่ค่าที่ทำให้ตัวเลขสวย",
                 "Too loose and real events are set aside; too strict and duplicates leak into the analysis. The team chose "
                 "thresholds from world records and real data behaviour, not to make numbers look nice."))

ui.link("ก่อน-หลังทำความสะอาด", T("← กลับไปดูการล้างทั้ง 18 ขั้น", "← Back to the 18 cleaning steps"))
