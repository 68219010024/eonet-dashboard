"""ตรวจความถูกต้อง: ผลตรวจขั้น 18 และกระทบยอด"""
import streamlit as st

from core import data as D
from core import ui
from core.i18n import T

NAME = "ตรวจความถูกต้อง"
ui.page(NAME)
ui.filters(NAME)
r = D.result()
ch = r.checks
n_pass = int((ch["ผล"] == "ผ่าน").sum())
fail = ch[ch["ผล"] != "ผ่าน"]

ui.hero(T("คุณภาพข้อมูล · ตรวจความถูกต้อง", "Data quality · Validation checks"),
        T(f"ตารางสะอาดผ่านการตรวจ {n_pass} จาก {len(ch)} ข้อ", f"The clean table passed {n_pass} of {len(ch)} checks"),
        T(("แปลว่า: ไม่มีค่าว่างในคอลัมน์สำคัญ ไม่มีแถวซ้ำ และแถวดิบทุกแถวมีที่ไป ใช้วิเคราะห์ต่อได้"
           if not len(fail) else f"แปลว่า: มี {len(fail)} ข้อที่ไม่ผ่าน ต้องแก้โค้ดล้างข้อมูลก่อนเชื่อตัวเลข"),
          ("Meaning: no empty key columns, no duplicate rows, and every raw row has a destination, so it is safe to analyse."
           if not len(fail) else f"Meaning: {len(fail)} checks failed; fix the cleaning code before trusting the numbers.")))

ui.formula([("แถวดิบ", f"{len(r.raw):,}"), ("ใช้วิเคราะห์", f"{len(r.points):,}"), ("ลบ", f"{len(r.deleted):,}"),
            ("แยกออก", f"{len(r.set_aside):,}")], ops=["=", "+", "+"])
ui.section("ผลตรวจทุกข้อ")
ui.table(ch, height=420)
ui.download(ch, "ผลตรวจความถูกต้อง")

ui.section("ตรวจซ้ำด้วยตัวเอง", "ลองสุ่มเหตุการณ์ 1 รายการ แล้วเทียบกับหน้าเว็บของ NASA EONET")
ev = r.events
if len(ev):
    s = ev.sample(1, random_state=st.session_state.get("_seed", 1)).iloc[0]
    st.markdown(f"รหัส `{s['id']}` · {s['title']} · {s['category_th']} · "
                f"เริ่ม {s['first_date']:%d/%m/%Y %H:%M} (เวลาไทย) · {int(s['n_points'])} จุด")
    if st.button("สุ่มใหม่"):
        st.session_state["_seed"] = st.session_state.get("_seed", 1) + 1
        st.rerun()
    st.caption("วิธีเทียบ: เปิด eonet.gsfc.nasa.gov/api/v3/events/รหัส แล้วดูว่าชื่อ วันที่ และจำนวนจุดตรงกันไหม "
               "วันที่ในเว็บนี้เป็นเวลาไทย (UTC+7) ส่วนของ NASA เป็น UTC")
