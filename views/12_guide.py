"""คู่มือย่อ: เว็บทำงานอย่างไร ใช้เครื่องมืออะไร เพราะอะไร"""
import pandas as pd
import streamlit as st

from core import i18n, ui
from core.i18n import T

NAME = "คู่มือย่อ"
ui.page(NAME)
ui.filters(NAME)

ui.hero(T("ข้อมูลและคู่มือ · คู่มือย่อ", "Data & guide · Quick guide"),
        T("เว็บนี้ดึงข้อมูลภัยธรรมชาติจาก NASA ทุก 15 นาที ล้าง 18 ขั้น แล้วแสดงเฉพาะข้อมูลที่ผ่านการล้าง",
          "This site fetches natural-hazard data from NASA every 15 minutes, cleans it in 18 steps, and shows only cleaned data"),
        T("แปลว่า: ตัวเลขทุกตัวในเว็บเปลี่ยนตามสถานการณ์จริง และย้อนดูได้ว่าล้างอะไรไปบ้าง",
          "Meaning: every number follows the real situation, and you can trace what was cleaned. "
          "(The tool-by-tool reasons below are in Thai for now.)"))

ui.section("การทำงานของเว็บ 4 ขั้น")
cols = st.columns(4)
ui.step_card(cols[0], 1, "ดึงข้อมูล", "เรียก NASA EONET API ย้อนหลัง 90 วัน ได้ JSON ดิบ")
ui.step_card(cols[1], 2, "ล้างข้อมูล", "18 ขั้นใน core/clean.py ลบแถวที่ใช้ไม่ได้ แยกแถวที่น่าสงสัย")
ui.step_card(cols[2], 3, "วิเคราะห์", "ใช้เฉพาะตารางสะอาด นับ จัดอันดับ คำนวณระยะทาง")
ui.step_card(cols[3], 4, "แสดงผล", "20 หน้า 7 กลุ่ม เก็บแคช 15 นาทีแล้วดึงใหม่")
st.markdown("""
- **ถ้า NASA ไม่ตอบ** เว็บใช้ไฟล์สำรองที่โน้ตบุ๊กบันทึกไว้ และขึ้นแถบเตือนทุกหน้า ไม่ปนกับข้อมูลสด
- **โน้ตบุ๊กกับเว็บใช้โค้ดล้างข้อมูลชุดเดียวกัน** ตัวเลขจึงตรงกันเสมอ โน้ตบุ๊กใช้อธิบายทีละขั้นและบันทึกไฟล์ ส่วนเว็บรันขั้นตอนเดิมทุกครั้งที่ดึงข้อมูลใหม่
""")

ui.section("เครื่องมือที่ใช้ และทำไมถึงเลือก",
           "ทุกเครื่องมือฟรี และเลือกให้ตรงกับงาน ไม่ใช่เพราะเป็นที่นิยมอย่างเดียว")
TOOLS = pd.DataFrame([
    ("NASA EONET API", "แหล่งข้อมูลภัยธรรมชาติทั่วโลก",
     "ฟรี ไม่ต้องสมัครหรือใช้รหัส อัปเดตตลอด รวมหลายหน่วยงานไว้ที่เดียว",
     "ข้อมูลกรม ปภ. ละเอียดกว่าแต่เป็นไฟล์รายปี ไม่สด · USGS มีแค่แผ่นดินไหว"),
    ("Python", "ภาษาที่เขียนทั้งโปรเจกต์",
     "มีเครื่องมือวิเคราะห์ข้อมูลครบ และเป็นภาษาเดียวกับที่ใช้ในการแข่งขัน",
     "Excel ดึง API สดและล้างข้อมูลซ้ำทุก 15 นาทีอัตโนมัติไม่ได้"),
    ("pandas", "ทำตาราง ล้างข้อมูล รวมกลุ่ม",
     "หาแถวซ้ำ แปลงวันที่ นับค่าว่าง ได้ในบรรทัดเดียว และบันทึกได้ว่าลบกี่แถว",
     "เขียน Python ธรรมดาเองต้องใช้โค้ดยาวกว่าและผิดง่าย"),
    ("Jupyter Notebook", "ทดลองและอธิบายการล้างทีละขั้น",
     "เห็นผลทุกขั้นทันที ใส่คำอธิบายภาษาไทยคู่กับโค้ดได้ กรรมการเปิดอ่านตามได้",
     "ไฟล์ .py อย่างเดียวไม่เห็นผลระหว่างทาง"),
    ("Streamlit", "สร้างเว็บจากโค้ด Python",
     "ใช้ Python เกือบทั้งงาน เขียน JavaScript เฉพาะลูกโลก 3 มิติ และขึ้นเว็บฟรีได้",
     "Power BI/Tableau ดึง API สดแบบฟรีและแสดงขั้นตอนล้างข้อมูลแบบนี้ได้ยาก"),
    ("Plotly", "กราฟและแผนที่",
     "ชี้ดูค่าได้ แผนที่ไม่ต้องใช้รหัส API และทำภาพเคลื่อนไหวรายวันได้",
     "matplotlib เป็นภาพนิ่ง ชี้ดูรายละเอียดไม่ได้"),
    ("JavaScript Canvas", "ลูกโลก 3 มิติในหัวของหน้า",
     "วาดจุดราว 5,000 จุดลื่นในเบราว์เซอร์ ใช้แค่ sin/cos ไม่ต้องโหลดไลบรารี เล่นย้อนหลังได้",
     "ลูกโลกของ Plotly หมุนช้ากว่าและวาดแท่งตั้งบนผิวโลกไม่ได้ ส่วน Three.js ไฟล์ใหญ่เกินจำเป็น"),
    ("Streamlit Community Cloud", "ที่ขึ้นเว็บ",
     "ฟรี เชื่อมกับ GitHub แก้โค้ดแล้วเว็บอัปเดตเอง",
     "เช่าเซิร์ฟเวอร์ต้องเสียเงินและดูแลเอง"),
], columns=["เครื่องมือ", "ใช้ทำอะไร", "ทำไมเลือก", "ทำไมไม่ใช้ตัวอื่น"])
TOOLS_EN = pd.DataFrame([
    ("NASA EONET API", "Source of worldwide natural-hazard data", "Free, no sign-up or key, always updating, gathers several agencies in one place",
     "Thai disaster-department data is more detailed but yearly files, not live; USGS only covers earthquakes"),
    ("Python", "The language of the whole project", "A full data-analysis toolkit and the same language used in the competition",
     "Excel cannot fetch a live API and re-clean every 15 minutes automatically"),
    ("pandas", "Tables, cleaning, grouping", "Finds duplicates, converts dates, counts empties in one line, and records how many rows were removed",
     "Plain Python needs longer code and is easier to get wrong"),
    ("Jupyter Notebook", "Experiment with and explain cleaning step by step", "Shows the result of every step, with Thai explanations beside the code; judges can read along",
     "A .py file alone does not show intermediate results"),
    ("Streamlit", "Build the site from Python code", "Almost everything is Python; only the 3D globe needs JavaScript; free hosting",
     "Power BI/Tableau cannot easily fetch a live API for free or show the cleaning steps this way"),
    ("Plotly", "Charts and maps", "Hover for values, no API key for maps, daily animation and 3D",
     "matplotlib draws still images with no hover details"),
    ("JavaScript Canvas", "The 3D globe at the top of pages", "Draws about 5,000 dots smoothly in the browser with plain sin/cos, no library to download, and can replay the period",
     "Plotly's globe is slower to spin and cannot stand bars on the surface; Three.js is larger than needed"),
    ("Streamlit Community Cloud", "Hosting", "Free, linked to GitHub, updates automatically on every code change",
     "Renting a server costs money and needs maintenance"),
], columns=["Tool", "What it does", "Why we chose it", "Why not the alternatives"])
ui.table(TOOLS_EN if i18n.is_en() else TOOLS, height=520)

ui.section("วิธีอ่านเว็บ")
st.markdown("""
- **ประโยคบนสุดของทุกหน้า** คือใจความหลักพร้อมตัวเลข บรรทัดถัดมาบอกว่าแปลว่าอะไร
- **ตัวกรอง** อยู่ใต้เมนู ใช้ได้กับหน้าในกลุ่มภาพรวมและสถานการณ์ ค่าคงอยู่เมื่อสลับหน้า
- **โหมดอธิบายง่าย** เปิดไว้จะใช้คำธรรมดาแทนศัพท์ ปิดจะเห็นศัพท์และวิธีคิดครบ
- **ปุ่มภาษา ไทย/EN** อยู่แถบบนสุด ภาษาที่เลือกจำไว้ใน URL
- **ลูกโลกด้านบน** แท่ง 1 แท่ง = พื้นที่ 3 × 3 องศาของภัย 1 ประเภท ยิ่งสูงยิ่งเกิดมาก วงกระเพื่อม = ยังเกิดอยู่ เส้น = เส้นทางพายุ กดเล่นย้อนหลังหรือลากวันที่ได้
- **มุมมอง 3 มิติ** ลูกโลกที่หน้าแรก และเส้นทางพายุที่หน้าพายุ ลากเพื่อหมุน เลื่อนล้อเพื่อซูม สลับกลับเป็นแผนที่แบนได้เสมอ
- **เจาะลึก** หน้า ตามประเภท (ประเภท → ประเทศ → เหตุการณ์) และหน้า ตารางและส่งออก (เปิดดูเหตุการณ์ทีละรายการ)
- **สัญลักษณ์การ์ด**
""")
ui.marks_legend()
ui.section("คำศัพท์")
ui.table(pd.DataFrame({"คำ": list(ui.GLOSSARY), "ความหมาย": list(ui.GLOSSARY.values())}), height=360)
