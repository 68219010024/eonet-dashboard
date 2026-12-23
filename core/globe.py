"""ลูกโลก 3 มิติในหัวของหน้าวิเคราะห์ วาดจากข้อมูลที่ล้างและกรองแล้วเท่านั้น

Python (ไฟล์นี้) เตรียมข้อมูล -> JavaScript (globe.js) วาดด้วย Canvas ของเบราว์เซอร์ ไม่ใช้ไลบรารีภายนอก

อ่านลูกโลกอย่างไร
- แท่ง 1 แท่ง = ช่องขนาด CELL องศา ของภัย 1 ประเภท ยิ่งสูงยิ่งมีเหตุการณ์ในช่องนั้นมาก
- เส้น = เส้นทางพายุ
- วงกระเพื่อม = ช่องที่มีเหตุการณ์ยังเกิดอยู่
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

from . import data as D
from .i18n import T
from .theme import CATEGORY_COLORS

_DIR = Path(__file__).resolve().parent
CELL = 3.0                    # ขนาดช่องที่รวมเหตุการณ์ (องศา ประมาณ 330 กม. ที่เส้นศูนย์สูตร)
MAX_TRACK_POINTS = 60

# หน้าไหนมีลูกโลก: รหัสประเภทภัยที่แสดง (None = ทุกประเภท) และจุดกึ่งกลาง (ลองจิจูด, ละติจูด, ขยาย)
HOME_VIEW = (100.0, 14.0, 1.0)
PAGES = {
    "หน้าแรก": (None, HOME_VIEW),
    "ตามประเภท": (None, HOME_VIEW),
    "ตามเวลา": (None, HOME_VIEW),
    "รายประเทศ": (None, HOME_VIEW),
    "คำถามและข้อสรุป": (None, HOME_VIEW),
    "ใกล้ไทยและอาเซียน": (None, (106.0, 8.0, 1.5)),
    "ภัยรอบตัวฉัน": (None, (100.5, 13.75, 1.7)),
    "ไฟป่า": ({"wildfires"}, (20.0, -4.0, 1.0)),
    "น้ำท่วม": ({"floods"}, (90.0, 14.0, 1.0)),
    "พายุ": ({"severeStorms"}, (140.0, 16.0, 1.1)),
    "น้ำแข็งและภูเขาไฟ": ({"seaLakeIce", "volcanoes"}, (-30.0, -42.0, 1.0)),
    "ภัยซ้อนภัย": ({"severeStorms", "floods"}, (110.0, 14.0, 1.1)),
}


@lru_cache(maxsize=1)
def _land() -> list:
    return json.loads((_DIR.parent / "data" / "land_dots.json").read_text(encoding="utf-8"))


def payload(ev: pd.DataFrame, pt: pd.DataFrame, now: pd.Timestamp, days: int) -> dict:
    """ย่อเหตุการณ์เป็นแท่งและเส้นทาง พร้อมเลขวัน (0 = วันแรกของช่วง) เพื่อให้เล่นย้อนหลังได้

    เหตุการณ์ที่เริ่มก่อนช่วงที่เลือกได้เลขวัน 0 คือมีอยู่แล้วตั้งแต่ภาพแรก
    """
    start = (now - pd.Timedelta(days=days)).normalize()

    def day_no(s: pd.Series) -> pd.Series:
        return (s.dt.normalize() - start).dt.days.clip(0, days).astype(int)

    e = ev.dropna(subset=["lat", "lon"])
    cats = e["category_th"].value_counts().index.tolist()
    e = e.assign(_d=day_no(e["first_date"]), _x=np.floor(e["lon"] / CELL), _y=np.floor(e["lat"] / CELL))
    bins = []
    for (c, _, _), g in e.sort_values("_d", ascending=False).groupby(["category_th", "_x", "_y"], sort=False):
        bins.append({
            "c": cats.index(c),
            "p": [round(float(g["lon"].mean()), 2), round(float(g["lat"].mean()), 2)],
            "d": sorted(g["_d"].tolist()),
            "o": int((g["status_th"] == "ยังเกิดอยู่").sum()),
            "t": g["title"].astype(str).head(3).tolist(),
        })

    tracks = []
    s = pt[pt["category"] == "severeStorms"].dropna(subset=["lat", "lon"]).sort_values("date")
    for _, g in s.assign(_d=day_no(s["date"])).groupby("id", sort=False):
        if len(g) < 3:
            continue
        if len(g) > MAX_TRACK_POINTS:   # เส้นยาวมาก เลือกจุดห่างเท่ากัน โดยเก็บจุดแรกและจุดสุดท้ายไว้
            g = g.iloc[np.unique(np.linspace(0, len(g) - 1, MAX_TRACK_POINTS).round().astype(int))]
        name = g["category_th"].iloc[0]
        tracks.append({"c": cats.index(name) if name in cats else 0,
                       "p": [[int(d), round(float(x), 2), round(float(y), 2)]
                             for d, x, y in zip(g["_d"], g["lon"], g["lat"])]})
    return {
        "cats": [{"name": c, "color": CATEGORY_COLORS.get(c, CATEGORY_COLORS["อื่น ๆ"])[1],
                  "n": int((e["category_th"] == c).sum())} for c in cats],
        "bins": bins, "tracks": tracks, "days": days, "start": f"{start:%Y-%m-%d}", "total": len(e),
    }


def _renderer():
    # ลงทะเบียนทุกรอบ: Streamlit จำชื่อไว้ให้ และการแก้ไฟล์ JS จะเห็นผลเมื่อรีเฟรช
    from streamlit.components import v2
    return v2.component("eonet_globe", html=(_DIR / "globe.html").read_text(encoding="utf-8"),
                        css=(_DIR / "globe.css").read_text(encoding="utf-8"),
                        js=(_DIR / "globe.js").read_text(encoding="utf-8"))


def available(page: str) -> bool:
    return page in PAGES


def render(page: str, focus: tuple | None = None) -> None:
    """วาดลูกโลกของหน้านี้ ถ้าวาดไม่ได้ให้ข้ามไป หน้าเว็บส่วนอื่นต้องยังใช้ได้"""
    codes, view = PAGES[page]
    flt = st.session_state.get("flt") or D.default_filter()
    ev, pt = D.filtered(flt)
    if codes:
        ev, pt = ev[ev["category"].isin(codes)], pt[pt["category"].isin(codes)]
    if not len(ev):
        return
    if focus:
        view = (focus[0], focus[1], view[2])
    d = payload(ev, pt, D.result().fetched_at, D.WINDOWS.get(flt["window"], D.DAYS))
    d.update(land=_land(), view=view, pin=list(focus) if focus else None, intro=page == "หน้าแรก", text={
        "aria": T(f"ลูกโลก 3 มิติแสดงตำแหน่ง {d['total']:,} เหตุการณ์ ตัวเลขเดียวกันมีในกราฟและตารางของหน้านี้",
                  f"3D globe showing {d['total']:,} events. The same numbers are in the charts and tables on this page."),
        "play": T("เล่นย้อนหลัง", "Replay"), "pause": T("หยุด", "Pause"),
        "date": T("เลือกวันที่", "Choose a date"),
        "events": T("เหตุการณ์", "events"), "event1": T("เหตุการณ์", "event"), "ongoing": T("ยังเกิดอยู่", "ongoing"),
        "upto": T("สะสมถึง", "Up to"), "more": T("และอีก", "and"), "more2": T("เหตุการณ์", "more"),
        "hint": T("ลากเพื่อหมุน · แท่งสูง = เกิดในบริเวณนั้นมาก", "Drag to rotate · taller bar = more events in that area"),
    })
    _renderer()(data=d, key="globe_" + str(list(PAGES).index(page)))
