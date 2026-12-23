"""ส่งออกตาราง CSV และ Excel หัวคอลัมน์ภาษาไทยพร้อมหน่วย ค่าว่างคงเป็นค่าว่าง (ไม่แปลงเป็น 0)

ดัดแปลงจาก core/export.py ของเว็บน้ำท่วม
"""
from __future__ import annotations

import datetime as _dt
import io

import numpy as np
import pandas as pd
import streamlit as st

SOURCE = "ที่มา: NASA Earth Observatory Natural Event Tracker (EONET) v3 · ประมวลผลโดยทีม"

COLS = {
    "row_no": "เลขแถวดิบ", "id": "รหัสเหตุการณ์", "title": "ชื่อเหตุการณ์", "category": "รหัสประเภท",
    "category_th": "ประเภทภัย", "n_categories": "จำนวนประเภท", "status_th": "สถานะ", "sources": "หน่วยงานที่รายงาน",
    "date": "วันเวลา (เวลาไทย)", "closed": "วันสิ้นสุด (เวลาไทย)", "lon": "ลองจิจูด", "lat": "ละติจูด",
    "is_polygon": "เป็นพื้นที่", "magnitude": "ขนาด", "magnitude_unit": "หน่วยขนาด",
    "first_date": "เริ่ม (เวลาไทย)", "last_date": "จุดล่าสุด (เวลาไทย)", "n_points": "จำนวนจุด",
    "magnitude_max": "ขนาดสูงสุด", "duration_days": "ระยะเวลา (วัน)", "dist_bkk_km": "ห่างจากกรุงเทพฯ (กม.)",
    "in_sea": "อยู่ในอาเซียน", "hemisphere": "ซีกโลก", "magnitude_ha": "ขนาดไฟป่า (เฮกตาร์)", "size_ha_max": "ขนาดไฟป่าสูงสุด (เฮกตาร์)", "area_km2": "พื้นที่ (ตร.กม.)", "area_km2_max": "พื้นที่สูงสุด (ตร.กม.)", "description": "คำอธิบาย", "type": "ชนิดพิกัด",
    "coordinates": "พิกัดดิบ", "magnitudeValue": "ขนาดดิบ", "magnitudeUnit": "หน่วยดิบ", "categories": "ประเภทดิบ",
}


def _th_now() -> str:
    return (_dt.datetime.utcnow() + _dt.timedelta(hours=7)).strftime("%d/%m/%Y %H:%M")


def thai_columns(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy().reset_index(drop=True)
    for c in out.columns:
        if isinstance(out[c].dtype, pd.DatetimeTZDtype):
            out[c] = out[c].dt.strftime("%Y-%m-%d %H:%M")
    out.columns = [COLS.get(str(c), str(c)) for c in out.columns]
    return out.loc[:, ~pd.Index(out.columns).duplicated()]


def _is_int_col(s: pd.Series) -> bool:
    if not pd.api.types.is_numeric_dtype(s) or pd.api.types.is_bool_dtype(s):
        return False
    v = s.dropna()
    return len(v) > 0 and bool(np.all(np.isclose(v, np.round(v))))


@st.cache_data(show_spinner=False)
def csv_bytes(df: pd.DataFrame) -> bytes:
    """CSV แบบ UTF-8 มี BOM เปิดใน Excel แล้วภาษาไทยไม่เพี้ยน"""
    t = thai_columns(df)
    for c in t.columns:
        if _is_int_col(t[c]):
            t[c] = t[c].round().astype("Int64")
    return t.to_csv(index=False).encode("utf-8-sig")


@st.cache_data(show_spinner=False)
def excel_bytes(df: pd.DataFrame, title: str) -> bytes:
    """Excel 2 ชีต: ข้อมูล (จัดรูปแบบ) + ที่มา"""
    t = thai_columns(df)
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="xlsxwriter") as xw:
        t.to_excel(xw, sheet_name="ข้อมูล", index=False, startrow=2)
        wb, ws = xw.book, xw.sheets["ข้อมูล"]
        f_title = wb.add_format({"bold": True, "font_size": 14, "font_color": "#14213D"})
        f_sub = wb.add_format({"italic": True, "font_color": "#5A6272"})
        f_head = wb.add_format({"bold": True, "bg_color": "#14213D", "font_color": "#FFFFFF", "border": 1,
                                "text_wrap": True, "valign": "vcenter", "align": "center"})
        f_int = wb.add_format({"num_format": "#,##0"})
        f_dec = wb.add_format({"num_format": "#,##0.00"})
        ws.write(0, 0, title, f_title)
        ws.write(1, 0, f"{SOURCE} · สร้างไฟล์ {_th_now()} · ช่องว่าง = ไม่มีค่าในข้อมูล (ไม่ใช่ 0)", f_sub)
        for j, c in enumerate(t.columns):
            ws.write(2, j, c, f_head)
            s = t[c]
            if pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s):
                fmt = None if c in ("เลขแถวดิบ", "ขั้น") else f_int if _is_int_col(s) else f_dec
                ws.set_column(j, j, min(max(len(c) + 2, 12), 34), fmt)
            else:
                width = max([len(str(c))] + [len(str(x)) for x in s.astype(str).head(300)])
                ws.set_column(j, j, min(max(width + 2, 10), 60))
        ws.set_row(2, 34)
        ws.freeze_panes(3, 0)
        if len(t):
            ws.autofilter(2, 0, 2 + len(t), len(t.columns) - 1)
        meta = pd.DataFrame({"หัวข้อ": ["ชื่อตาราง", "ที่มาข้อมูล", "จำนวนแถว", "สร้างไฟล์เมื่อ", "หมายเหตุ"],
                             "ค่า": [title, SOURCE, len(t), _th_now(),
                                     "เวลาทุกช่องเป็นเวลาไทย (UTC+7) · ค่าว่าง = ไม่มีค่า ไม่ใช่ 0 · "
                                     "NASA ระบุว่า EONET ไม่ใช่แหล่งทางการสำหรับตำแหน่งและเวลาที่แม่นยำ"]})
        meta.to_excel(xw, sheet_name="ที่มา", index=False)
        xw.sheets["ที่มา"].set_column(0, 0, 18)
        xw.sheets["ที่มา"].set_column(1, 1, 90)
    return buf.getvalue()
