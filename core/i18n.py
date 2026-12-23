"""สลับภาษาไทย/อังกฤษ: ใช้ T("ข้อความไทย", "English text") ตรงจุดที่แสดงผล

ภาษาเก็บใน st.session_state["lang"] ('th' หรือ 'en') ตัวเลขและข้อมูลเหมือนกันทั้งสองภาษา
เปลี่ยนเฉพาะข้อความที่ผู้ชมอ่าน (ข้อความที่ยังไม่ได้แปลจะคงเป็นภาษาไทย)
"""
from __future__ import annotations

import streamlit as st

CAT_EN = {
    "ภัยแล้ง": "Drought", "ฝุ่นและหมอกควัน": "Dust and haze", "แผ่นดินไหว": "Earthquakes",
    "น้ำท่วม": "Floods", "ดินถล่ม": "Landslides", "เหตุจากมนุษย์": "Manmade",
    "น้ำแข็งทะเลและทะเลสาบ": "Sea and lake ice", "พายุรุนแรง": "Severe storms", "หิมะ": "Snow",
    "อุณหภูมิสุดขั้ว": "Temperature extremes", "ภูเขาไฟ": "Volcanoes", "สีน้ำผิดปกติ": "Water color",
    "ไฟป่า": "Wildfires", "อื่น ๆ": "Other",
}
STATUS_EN = {"ทั้งหมด": "All", "ยังเกิดอยู่": "Ongoing", "สิ้นสุดแล้ว": "Ended"}
WINDOW_EN = {"7 วัน": "7 days", "30 วัน": "30 days", "60 วัน": "60 days", "90 วัน": "90 days"}
PAGE_EN = {
    "หน้าแรก": "Home", "ตามประเภท": "By type", "ตามเวลา": "Over time", "พายุ": "Storms",
    "ใกล้ไทยและอาเซียน": "Near Thailand & ASEAN", "ก่อน-หลังทำความสะอาด": "Before / after cleaning",
    "ข้อมูลที่แยกออก": "Set-aside data", "ตรวจความถูกต้อง": "Validation checks",
    "แหล่งข้อมูลและความลำเอียง": "Sources & bias", "คำถามและข้อสรุป": "Questions & conclusions",
    "ตารางและส่งออก": "Tables & export", "คู่มือย่อ": "Quick guide",
    "รายประเทศ": "By country", "แนวโน้มและฤดูกาล": "Trends & seasons",
    "ไฟป่า": "Wildfires", "น้ำท่วม": "Floods", "น้ำแข็งและภูเขาไฟ": "Ice & volcanoes",
    "ภัยรอบตัวฉัน": "Hazards around me", "ภัยซ้อนภัย": "Compound hazards", "ห้องทดลองเกณฑ์การล้าง": "Threshold lab",
}
GROUP_EN = {"ภาพรวม": "Overview", "สถานการณ์": "Situation", "เจาะลึกตามภัย": "Deep dive", "เครื่องมือ": "Tools", "คุณภาพข้อมูล": "Data quality",
            "สรุป": "Summary", "ข้อมูลและคู่มือ": "Data & guide"}


def lang() -> str:
    return st.session_state.get("lang", "th")


def is_en() -> bool:
    return lang() == "en"


def T(th: str, en: str | None = None) -> str:
    """คืนข้อความตามภาษาที่เลือก ถ้าไม่มีข้อความอังกฤษจะคงภาษาไทย"""
    return en if (is_en() and en is not None) else th


def page(name: str) -> str:
    return PAGE_EN.get(name, name) if is_en() else name


def group(name: str) -> str:
    return GROUP_EN.get(name, name) if is_en() else name


def cat(name: str) -> str:
    return CAT_EN.get(name, name) if is_en() else name


def status(name: str) -> str:
    return STATUS_EN.get(name, name) if is_en() else name


def window(name: str) -> str:
    return WINDOW_EN.get(name, name) if is_en() else name


def country(name) -> str:
    """ชื่อประเทศสำหรับแสดง: ภาษาไทยหรืออังกฤษตามที่เลือก (ชื่อมาตรฐานเป็นอังกฤษ)"""
    if name is None or (isinstance(name, float) and name != name):
        return T("ไม่ระบุ", "Not stated")
    from . import geo
    return str(name) if is_en() else geo.th_name(str(name))


CONT_EN = {"เอเชีย": "Asia", "ยุโรป": "Europe", "แอฟริกา": "Africa", "อเมริกาเหนือ": "North America",
           "อเมริกาใต้": "South America", "โอเชียเนีย": "Oceania"}
BASIN_EN = {"แปซิฟิกตะวันตกเฉียงเหนือ": "Northwest Pacific", "แปซิฟิกตะวันออกเฉียงเหนือ": "Northeast Pacific",
            "แอตแลนติกเหนือ": "North Atlantic", "มหาสมุทรอินเดียเหนือ": "North Indian Ocean",
            "มหาสมุทรอินเดียใต้": "South Indian Ocean", "แปซิฟิกใต้": "South Pacific", "แอตแลนติกใต้": "South Atlantic",
            "แอนตาร์กติก": "Antarctic", "อาร์กติก": "Arctic", "น้ำแข็งนอกขั้วโลก": "Ice outside polar regions"}


def continent(name) -> str:
    return CONT_EN.get(name, name) if is_en() else name


def basin(name) -> str:
    return BASIN_EN.get(name, name) if is_en() else name


# คำอธิบาย 18 ขั้นการล้างเป็นภาษาอังกฤษ (ชื่อขั้น, ทำอะไร, เหตุผล) ส่วน "ผลรอบนี้" เป็นข้อความที่สร้างตอนรัน ยังเป็นภาษาไทย
STEP_EN = {
    1: ("Fetch from the API", "Call GET /api/v3/events and keep the raw JSON whole.", "Keep the raw data before touching it so every step can be traced back."),
    2: ("Explore the JSON structure", "Count the layers, keys and time points per event.", "We need to know how the data is nested before choosing a table shape."),
    3: ("Flatten JSON into a table", "Split events into 1 row per time point and give every row a raw row number (row_no).", "A storm has many positions over time, so keeping one point would lose its path; row_no tells which row was removed where."),
    4: ("Check types and empty values", "Count empty values and look at the type of every column. Nothing is changed yet.", "Dates and coordinates are text and cannot be computed, and some columns are almost entirely empty."),
    5: ("Delete rows with no date or coordinates", "Delete rows where date or coordinates is empty.", "Without a position a row cannot be mapped; without a date it cannot be counted over time."),
    6: ("Convert coordinates to numbers", "Parse the JSON coordinate text into lon and lat; use the centre of an area (Polygon). Polygons sent as [lat, lon] are swapped back.", "Numbers are needed to draw maps and compute distance; a swapped-order area is a real event and should not be deleted."),
    7: ("Delete impossible coordinates", "Delete rows that cannot be parsed or have lat outside -90..90 or lon outside -180..180.", "Out-of-range coordinates do not exist on Earth and would be drawn in the wrong place."),
    8: ("Convert dates to Thai time", "Convert UTC date text to date-times and add 7 hours for Thai time.", "Text cannot be sorted by time, and events after 17:00 UTC fall on the next Thai day."),
    9: ("Delete fully duplicated rows", "Find rows identical in every column; keep the first and delete the rest.", "Duplicates inflate counts and put overlapping points on storm paths."),
    10: ("Delete duplicates by id, time, position", "Find rows of the same event, time and place even if other columns differ; keep the row with a magnitude.", "The same point sent twice would be counted twice; keep the more complete row."),
    11: ("Set aside likely duplicate events with different ids", "Compare events of the same type reported by different agencies that start within a set time and distance and have similar titles; keep the one with more points.", "Different agencies may report the same event under different ids; we are not 100% sure, so we set them aside instead of deleting."),
    12: ("Pick the main type", "Use the first category as the main type and give it a Thai name.", "Counting every category would count one event twice."),
    13: ("Convert magnitude to numbers", "Convert magnitudeValue to a number, keep the unit in its own column, and convert wildfire sizes to hectares. Empty stays empty.", "We never fill 0 because 0 would mean not severe; units differ by type, so types cannot be compared directly."),
    14: ("Set aside abnormal magnitudes", "Negative values, storm wind above 200 kt, or a wildfire above 10 million acres (hectares converted first).", "Values beyond world records are probably errors; we set them aside instead of deleting."),
    15: ("Set aside rows with conflicting dates", "End date more than 1 day before the first point, or a point more than 1 day after the fetch time.", "Impossible in reality; it would make durations negative or absurdly long."),
    16: ("Drop unused columns and tidy the table", "Drop raw text columns already converted, add the status column and order the columns.", "The clean table should hold only columns used for analysis."),
    17: ("Aggregate to one row per event", "Merge points of one event into one row: start, last, duration, max magnitude, distance from Bangkok.", "Most questions are per event: how many, how long, how close to Thailand."),
    18: ("Verify with a set of checks", "Re-check the clean table against every rule and reconcile: raw rows = clean + deleted + set aside.", "Confirms every step worked and no row vanished without a known destination."),
}


def log_en(log):
    """สลับชื่อขั้น/ทำอะไร/เหตุผลเป็นอังกฤษเมื่อเลือก EN (คอลัมน์อื่นไม่เปลี่ยน)"""
    if not is_en():
        return log
    out = log.copy()
    for i, row in out.iterrows():
        e = STEP_EN.get(int(row["ขั้น"]))
        if e:
            out.at[i, "ชื่อขั้น"], out.at[i, "ทำอะไร"], out.at[i, "เหตุผล"] = e
    return out


CELL_EN = {"ยังเกิดอยู่": "Ongoing", "สิ้นสุดแล้ว": "Ended", "ผ่าน": "Pass", "ไม่ผ่าน": "Fail", "ซีกโลกเหนือ": "Northern", "ซีกโลกใต้": "Southern",
           "ใช่": "Yes", "ไม่": "No", "ลบ": "Deleted", "แยกออก": "Set aside"}
