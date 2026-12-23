"""ข้อมูลที่แยกออก: แถวที่น่าสงสัย ไม่ลบ แต่ไม่ใช้วิเคราะห์"""
import streamlit as st

from core import data as D
from core import ui
from core.i18n import T

NAME = "ข้อมูลที่แยกออก"
ui.page(NAME)
ui.filters(NAME)
r = D.result()
a = r.set_aside
n_ev = a["id"].nunique() if len(a) else 0

if len(a):
    by = a.groupby(["ขั้น", "เหตุผล"]).size().rename("แถว").reset_index()
    top = by.sort_values("แถว", ascending=False).iloc[0]
    ui.hero(T("คุณภาพข้อมูล · ข้อมูลที่แยกออก", "Data quality · Set-aside data"),
            T(f"แยกแถวที่น่าสงสัยออก {len(a):,} แถว จาก {n_ev:,} เหตุการณ์ "
              f"คิดเป็น {len(a) / len(r.raw):.1%} ของแถวดิบ",
              f"{len(a):,} suspicious rows from {n_ev:,} events were set aside, {len(a) / len(r.raw):.1%} of raw rows"),
            T(f"แปลว่า: แถวเหล่านี้ไม่อยู่ในหน้าวิเคราะห์ใดเลย เหตุผลที่พบมากที่สุดคือ \"{top['เหตุผล']}\" "
              f"{int(top['แถว'])} แถว ถ้าตรวจแล้วถูกต้องสามารถนำกลับมาได้",
              f"Meaning: none of these rows appear on any analysis page. The most common reason is \"{top['เหตุผล']}\" "
              f"({int(top['แถว'])} rows). If checked and found valid, they can be brought back."))
else:
    ui.hero(T("คุณภาพข้อมูล · ข้อมูลที่แยกออก", "Data quality · Set-aside data"),
            T("รอบนี้ไม่มีแถวที่ต้องแยกออก", "No rows needed to be set aside this time"),
            T("แปลว่า: ทุกแถวที่เหลือจากการลบ ผ่านการตรวจค่าผิดปกติ วันที่ขัดกัน และเหตุการณ์ซ้ำต่างรหัส "
              "(ข้อมูลรอบอื่นอาจมีแถวแยกออก หน้านี้จะแสดงให้เห็นทันที)",
              "Meaning: every row left after deletion passed the checks for abnormal values, conflicting dates and duplicate "
              "events under different IDs (other fetches may set rows aside; this page will show them)."))

st.markdown("""
**ทำไมไม่ลบทิ้ง** แถวเหล่านี้อาจถูกก็ได้ เช่น พายุที่แรงผิดปกติจริง ๆ หรือสองหน่วยงานรายงานคนละเหตุการณ์ที่อยู่ใกล้กัน
ทีมจึงเก็บไว้ให้ตรวจ แต่ไม่นำไปคิดตัวเลข เพราะถ้าผิด กราฟทั้งหน้าจะเพี้ยน
""")

RULES = {
    11: ("เหตุการณ์ที่น่าจะซ้ำแต่คนละรหัส", "ประเภทเดียวกัน คนละหน่วยงาน เริ่มห่างกันไม่เกิน 24 ชม. ห่างกันไม่เกิน 25 กม. ชื่อคล้ายกันตั้งแต่ 60%"),
    14: ("ค่าขนาดผิดปกติ", "ค่าติดลบ หรือลมพายุเกิน 200 นอต หรือไฟป่าเกิน 10 ล้านเอเคอร์"),
    15: ("วันที่ขัดกันเอง", "วันสิ้นสุดมาก่อนวันเริ่ม หรือวันที่อยู่ในอนาคต"),
}
cols = st.columns(3)
for col, (k, (t, rule)) in zip(cols, RULES.items()):
    n = int((a["ขั้น"] == k).sum()) if len(a) else 0
    ui.stat(col, f"ขั้น {k} · {t}", f"{n:,}", "แถว", compare=rule, color="amber")

if len(a):
    ui.section("ทุกแถวที่แยกออก", "ค่าในตารางเป็นค่าตามที่ API ส่งมา ยังไม่ได้แก้")
    ui.table(a[["ขั้น", "เหตุผล", "row_no", "id", "title", "date", "coordinates", "magnitudeValue",
                "magnitudeUnit", "closed", "sources"]], height=420)
    ui.download(a, "ข้อมูลที่แยกออก")
    ex = r.examples.get(11)
    if ex is not None and len(ex):
        ui.section("คู่เหตุการณ์ที่น่าจะซ้ำ (ขั้น 11)", "เทียบเหตุการณ์ที่เก็บไว้กับเหตุการณ์ที่แยกออก")
        ui.table(ex, height=260)
ui.link("ก่อน-หลังทำความสะอาด", "← กลับไปดูขั้นตอนการล้างทั้งหมด")
