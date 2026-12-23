"""กล่องนำทางบนหัวหน้า ("หน้านี้สื่ออะไร") และกล่องที่มาท้ายหน้า ดัดแปลงจาก core/tips.py ของเว็บน้ำท่วม"""
from __future__ import annotations

import streamlit as st

from .i18n import is_en

INTRO = {
    "หน้าแรก": ("ตอนนี้โลกมีภัยธรรมชาติอะไร ที่ไหน มากแค่ไหน",
                "อ่านประโยคบนสุด → ดูการ์ดตัวเลข → ดูแผนที่ (จุด = ตำแหน่งล่าสุด เส้น = เส้นทาง) → ดูรายการเหตุการณ์ใหม่"),
    "ตามประเภท": ("ภัยประเภทไหนเกิดมากที่สุด และนานแค่ไหน",
                  "แท่งยาว = เกิดบ่อย ตารางท้ายหน้าบอกระยะเวลาค่ากลางของแต่ละประเภท"),
    "ตามเวลา": ("แต่ละวันมีเหตุการณ์ใหม่กี่ครั้ง ช่วงไหนหนาแน่น",
                "แท่งหนึ่งแท่ง = เหตุการณ์ที่เริ่มในวันนั้น แยกสีตามประเภท กด ▶ ที่แผนที่เพื่อดูภาพเคลื่อนไหวรายวัน"),
    "พายุ": ("พายุลูกไหนแรงที่สุด และเคลื่อนไปทางไหน",
             "เลือกพายุ 1 ลูก ดูเส้นทางบนแผนที่และความเร็วลมตามเวลา"),
    "ใกล้ไทยและอาเซียน": ("มีภัยอะไรใกล้ประเทศไทยบ้าง ห่างแค่ไหน",
                          "กรอบเส้นบนแผนที่ = พื้นที่อาเซียน ตารางเรียงจากใกล้กรุงเทพฯ ที่สุด"),
    "ก่อน-หลังทำความสะอาด": ("ก่อนวิเคราะห์ ทำอะไรกับข้อมูลดิบบ้าง ลบหรือแยกแถวไหนเพราะอะไร",
                              "อ่านจากบนลงล่าง: สรุปจำนวน → ผังขั้นตอน → การ์ดทีละขั้น (ก่อน → หลัง เหตุผล ตัวอย่าง) → ไฟล์ดาวน์โหลด"),
    "ข้อมูลที่แยกออก": ("แถวที่น่าสงสัยมีอะไรบ้าง และทำไมไม่ใช้วิเคราะห์",
                        "แถวเหล่านี้ไม่ได้ลบทิ้ง แต่ไม่อยู่ในหน้าวิเคราะห์ใดเลย แต่ละแถวบอกขั้นและเหตุผลไว้"),
    "ตรวจความถูกต้อง": ("ข้อมูลหลังล้างผ่านเงื่อนไขครบไหม และแถวดิบทุกแถวมีที่ไปหรือเปล่า",
                        "ทุกข้อควรเป็น ผ่าน ข้อที่ไม่ผ่านจะเป็นสีแดง"),
    "แหล่งข้อมูลและความลำเอียง": ("ข้อมูลนี้มาจากใคร และอะไรที่มันไม่ได้บอก",
                                  "ดูว่าหน่วยงานไหนรายงานมาก แล้วอ่านข้อจำกัดก่อนสรุป"),
    "คำถามและข้อสรุป": ("คำถามหลักของงานนี้ และคำตอบจากข้อมูลตอนนี้",
                        "แต่ละกล่อง = คำถาม 1 ข้อ คำตอบคำนวณใหม่ทุกครั้งที่ดึงข้อมูล"),
    "ตารางและส่งออก": ("ขอดูตารางสะอาดและนำไปใช้ต่อ", "เลือกตาราง ค้นหา แล้วกดดาวน์โหลด CSV หรือ Excel"),
    "คู่มือย่อ": ("เว็บนี้ทำงานอย่างไร ใช้เครื่องมืออะไร เพราะอะไร",
                  "อ่านผังการทำงาน แล้วดูเหตุผลของเครื่องมือทีละตัว"),
}

INTRO_EN = {
    "รายประเทศ": ("Which hazards each country has, how many, and how that compares with population", "Pick a tab: ranking, country profile, ASEAN or continents. Country is read from event titles."),
    "แนวโน้มและฤดูกาล": ("Did hazards change from last month, is there a season, is this year really different", "Start with the 30-day comparison, then seasons and yearly; always read the reporting warning."),
    "หน้าแรก": ("What natural hazards are happening now, where, and how many",
                "Read the top sentence → the number cards → the map (dot = latest position, line = path) → the new-event list"),
    "ตามประเภท": ("Which hazard type is most common, and how long does each last",
                  "A longer bar = more frequent. The table at the bottom gives the median duration per type; pick a type to drill down."),
    "ตามเวลา": ("How many new events start each day, and when it is busiest",
                "One bar = events that started that day, colored by type. Open the 3D view or play the daily map animation."),
    "พายุ": ("Which storm is strongest and where it moves",
             "Pick one storm to see its path and wind over time, or switch to the 3D path (height = wind speed)"),
    "ใกล้ไทยและอาเซียน": ("What hazards are near Thailand and how far",
                          "The box on the map = ASEAN area. Use 'Hazards around me' to pick a place and see the nearest events."),
    "ก่อน-หลังทำความสะอาด": ("Before analysis: what was done to the raw data, which rows were removed or set aside, and why",
                              "Read top to bottom: summary → flow chart → step cards → downloads → threshold lab"),
    "ข้อมูลที่แยกออก": ("Which suspicious rows exist and why they are not used", "Set-aside rows are not deleted, but no analysis page uses them. Each row lists its step and reason."),
    "ตรวจความถูกต้อง": ("Does the cleaned data pass every check, and does every raw row have a destination",
                        "Every line should say pass. Failed lines are red."),
    "แหล่งข้อมูลและความลำเอียง": ("Who reported this data, and what it cannot tell us", "See which agencies report most, then read the limits before concluding."),
    "คำถามและข้อสรุป": ("The main questions and answers from the current data", "Each box = one question; answers are recomputed on every fetch."),
    "ตารางและส่งออก": ("Browse the clean tables, open one event in detail, and download", "Pick a table, search, open an event, then download CSV or Excel."),
    "คู่มือย่อ": ("How this site works, which tools it uses and why", "Read the flow, then the reason for each tool."),
    "ไฟป่า": ("How large are wildfires and where are most", "Sizes are all converted to hectares. See the top fires, the size spread, and countries."),
    "น้ำท่วม": ("How wide is each flood outline", "Extent is computed from the outline an agency drew; use it for relative size, not actual flooded land."),
    "น้ำแข็งและภูเขาไฟ": ("Where do icebergs drift and which volcanoes are active", "Switch tabs between icebergs and volcanoes; pick a berg to see its path and area over time."),
    "ภัยรอบตัวฉัน": ("What hazards are near where I am", "Pick a province or enter coordinates; the table lists the nearest hazard of each type."),
    "ภัยซ้อนภัย": ("Do storms and floods happen close together", "The table pairs them by distance and time; it is spatial coincidence, not cause."),
    "ห้องทดลองเกณฑ์การล้าง": ("How much does the result change if the cleaning thresholds change", "Move the sliders, run, and compare with the team's thresholds. Analysis pages are never affected."),
}

INTRO.update({
    "รายประเทศ": ("แต่ละประเทศมีภัยอะไร มากน้อยแค่ไหน เทียบกับประชากร", "เลือกแท็บ อันดับ โปรไฟล์ประเทศ อาเซียน หรือทวีป ประเทศอ่านจากชื่อเหตุการณ์"),
    "แนวโน้มและฤดูกาล": ("ภัยเปลี่ยนไปจากเดือนก่อนไหม มีฤดูกาลไหม ปีนี้ต่างจากปีก่อนจริงหรือเปล่า", "เริ่มที่แท็บเทียบ 30 วัน แล้วดูฤดูกาลและรายปี อ่านคำเตือนเรื่องการรายงานเสมอ"),
    "ไฟป่า": ("ไฟป่าใหญ่แค่ไหน ที่ไหนมาก", "ขนาดแปลงเป็นเฮกตาร์ทั้งหมดแล้ว ดูอันดับไฟใหญ่ กระจายขนาด และรายประเทศ"),
    "น้ำท่วม": ("น้ำท่วมแต่ละครั้งมีขอบเขตกว้างแค่ไหน", "ขอบเขตคำนวณจากเส้นขอบที่หน่วยงานวาด ใช้เทียบขนาดสัมพัทธ์ ไม่ใช่พื้นที่ท่วมจริง"),
    "น้ำแข็งและภูเขาไฟ": ("ภูเขาน้ำแข็งลอยไปไหน และภูเขาไฟลูกไหนมีกิจกรรม", "สลับแท็บระหว่างภูเขาน้ำแข็งกับภูเขาไฟ เลือกก้อนเพื่อดูเส้นทางและพื้นที่ตามเวลา"),
    "ภัยรอบตัวฉัน": ("มีภัยอะไรอยู่ใกล้ที่ที่ฉันอยู่", "เลือกจังหวัดหรือใส่พิกัด ตารางบอกภัยที่ใกล้ที่สุดแต่ละประเภท"),
    "ภัยซ้อนภัย": ("พายุกับน้ำท่วมเกิดใกล้กันไหม", "ตารางจับคู่ตามระยะทางและช่วงเวลา เป็นความบังเอิญเชิงตำแหน่ง ไม่ใช่สาเหตุ"),
    "ห้องทดลองเกณฑ์การล้าง": ("ถ้าเปลี่ยนเกณฑ์การล้าง ผลจะเปลี่ยนแค่ไหน", "เลื่อนแถบเกณฑ์ กดรัน แล้วเทียบกับเกณฑ์ของทีม ผลไม่กระทบหน้าวิเคราะห์"),
})

HOW = {
    "_": "ตัวเลขทุกตัวคำนวณตอนเปิดหน้า จากข้อมูลที่ดึงจาก NASA EONET แล้วผ่านการล้าง 18 ขั้น (core/clean.py) ไม่ได้พิมพ์ค้างไว้",
    "หน้าแรก": "นับเหตุการณ์ = จำนวนรหัสเหตุการณ์ไม่ซ้ำในตารางสะอาด · ยังเกิดอยู่ = ไม่มีวันสิ้นสุด (closed ว่าง) · ใหม่ใน 24 ชม. = จุดแรกอยู่หลังเวลาดึงข้อมูลลบ 24 ชั่วโมง",
    "ตามประเภท": "แต่ละเหตุการณ์นับครั้งเดียวด้วยประเภทหลัก (ขั้น 12) · ระยะเวลา = วันสิ้นสุด (หรือจุดล่าสุดถ้ายังไม่จบ) ลบจุดแรก",
    "ตามเวลา": "นับเหตุการณ์ตามวันที่ของจุดแรก หลังแปลงเป็นเวลาไทย (ขั้น 8)",
    "พายุ": "ความเร็วลมจาก magnitudeValue หน่วย kts (นอต) · ระยะทางเคลื่อนที่ = ผลรวมระยะระหว่างจุดต่อเนื่อง (สูตรฮาเวอร์ไซน์)",
    "ใกล้ไทยและอาเซียน": "ระยะห่างจากกรุงเทพฯ ใช้สูตรฮาเวอร์ไซน์จากตำแหน่งล่าสุด · อาเซียน = กรอบลองจิจูด 90 ถึง 145 ละติจูด -12 ถึง 30 (ทีมกำหนดเอง)",
    "ก่อน-หลังทำความสะอาด": "แถวก่อน/หลัง/ลบ/แยกออก มาจากบันทึกที่ทุกขั้นเขียนไว้ตอนทำงาน แถวดิบ = สะอาด + ลบ + แยกออก ตรวจในขั้น 18",
}


def intro(page: str) -> None:
    it = INTRO.get(page)
    if not it:
        return
    q, how = it
    if is_en():
        q, how = INTRO_EN.get(page, (q, how))
        st.markdown(
            '<div class="fd-q" style="margin:6px 0 10px"><div class="q">What this page says: ' + q + '</div>'
            '<div class="a">How to read: ' + how + '</div></div>', unsafe_allow_html=True)
        return
    st.markdown(
        '<div class="fd-q" style="margin:6px 0 10px"><div class="q">หน้านี้สื่ออะไร: ' + q + '</div>'
        '<div class="a">วิธีอ่าน: ' + how + '</div></div>', unsafe_allow_html=True)


def render(page: str) -> None:
    """กล่องที่มาและวิธีคิดท้ายหน้า"""
    if page not in INTRO:
        return
    if is_en():
        with st.expander("Where the numbers come from and how they are computed"):
            st.markdown("**Method:** every number is computed when the page opens from NASA EONET data that went through "
                        "18 cleaning steps (core/clean.py); nothing is typed in by hand.")
            st.caption("Source: NASA Earth Observatory Natural Event Tracker (EONET) v3 · NASA states EONET is not an "
                       "official source for exact location or time; use it for an overview only.")
        return
    with st.expander("ดูที่มาและวิธีคิดของตัวเลขในหน้านี้"):
        st.markdown("**วิธีคิด:** " + HOW.get(page, HOW["_"]) + "  \n" + HOW["_"])
        st.caption("ที่มา: NASA Earth Observatory Natural Event Tracker (EONET) v3 · "
                   "NASA ระบุว่า EONET ไม่ใช่แหล่งทางการสำหรับตำแหน่งและเวลาที่แม่นยำ ใช้ดูภาพรวมเท่านั้น")
