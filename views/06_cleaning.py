"""ก่อน-หลังทำความสะอาด: ทำอะไรกับข้อมูลดิบบ้าง ลบหรือแยกแถวไหนเพราะอะไร"""
import html

import pandas as pd
import streamlit as st

from core import data as D
from core import ui
from core import i18n
from core.i18n import T
from core.theme import current

NAME = "ก่อน-หลังทำความสะอาด"
ui.page(NAME)
ui.filters(NAME)
r = D.result()
log = i18n.log_en(r.log_df())
raw_n, clean_n = len(r.raw), len(r.points)
del_n, aside_n = len(r.deleted), len(r.set_aside)
n_pass = int((r.checks["ผล"] == "ผ่าน").sum())

ui.hero(T("คุณภาพข้อมูล · ก่อน-หลังทำความสะอาด", "Data quality · Before / after cleaning"),
        T(f"ข้อมูลดิบ {raw_n:,} แถว ผ่านการล้าง 18 ขั้น เหลือใช้วิเคราะห์ {clean_n:,} แถว ({clean_n / raw_n:.1%})",
          f"{raw_n:,} raw rows went through 18 cleaning steps, leaving {clean_n:,} rows for analysis ({clean_n / raw_n:.1%})"),
        T(f"แปลว่า: ลบแถวที่ใช้ไม่ได้ {del_n:,} แถว แยกแถวที่น่าสงสัยออก {aside_n:,} แถว "
          f"ทุกแถวมีที่ไป ตรวจกระทบยอดแล้ว {raw_n:,} = {clean_n:,} + {del_n:,} + {aside_n:,}",
          f"Meaning: {del_n:,} unusable rows were deleted and {aside_n:,} suspicious rows were set aside. "
          f"Every row has a destination: {raw_n:,} = {clean_n:,} + {del_n:,} + {aside_n:,}"))

ui.kpis([
    dict(label="แถวดิบ (หลังกาง JSON)", value=f"{raw_n:,}", unit=f"จาก {r.n_events_api:,} เหตุการณ์", color="muted"),
    dict(label="ใช้วิเคราะห์", value=f"{clean_n:,}", unit=f"แถว · {len(r.events):,} เหตุการณ์", color="teal"),
    dict(label="ลบ", value=f"{del_n:,}", unit="แถวที่ใช้ไม่ได้แน่นอน", color="danger"),
    dict(label="แยกออก", value=f"{aside_n:,}", unit="แถวที่น่าสงสัย ไม่ใช้วิเคราะห์", color="amber"),
])

st.markdown("""
**หลักของทีม 3 ข้อ**
1. **ลบ** เมื่อแถวใช้ไม่ได้แน่นอน เช่น ไม่มีพิกัด หรือซ้ำกับแถวอื่นทุกช่อง
2. **แยกออก** เมื่อไม่แน่ใจ เช่น ค่าสูงเกินสถิติโลก แถวเหล่านี้ไม่ลบทิ้ง แต่ย้ายไปอยู่หน้า "ข้อมูลที่แยกออก" และไม่ปนในหน้าวิเคราะห์
3. **ไม่เติม 0** ให้ค่าที่ไม่มี เพราะ 0 แปลว่า "ไม่รุนแรง" ซึ่งไม่จริง
""")

# ---------------------------------------------------------------- ภาพก่อน-หลังแก้พิกัดสลับด้าน
_ex6 = r.examples.get(6)
if _ex6 is not None and len(_ex6):
    from core import clean as _C
    from core import charts as K
    _raw = r.raw.set_index("row_no")
    _fix = r.points.set_index("row_no")
    _rows = []
    for _no, _title in zip(_ex6["row_no"], _ex6["title"]):
        _lo, _la = _C._parse_point(_raw.at[_no, "coordinates"], "Polygon")
        if _no in _fix.index:
            _rows.append({"title": _title, "lon_raw": _lo, "lat_raw": _la, "lon_fix": _fix.at[_no, "lon"], "lat_fix": _fix.at[_no, "lat"]})
    if _rows:
        _sw = pd.DataFrame(_rows)
        ui.section(T("ภาพก่อน-หลังแก้พิกัดสลับด้าน", "Before / after fixing swapped coordinates"),
                   T(f"NASA ส่งพื้นที่น้ำท่วม {len(_sw)} รายการมาโดยสลับลองจิจูดกับละติจูด ซ้าย: ตำแหน่งตามที่ส่งมา วาดบนกรอบโลก จุดที่หลุดกรอบ (ละติจูดเกิน ±90) "
                     "ไม่มีอยู่จริง ถ้าไม่แก้ ขั้น 7 จะลบทิ้ง ขวา: หลังสลับกลับ จุดกลับไปอยู่ที่ถูกต้อง",
                     f"NASA sent {len(_sw)} flood areas with longitude and latitude swapped. Left: positions as sent, drawn on the Earth's frame; points outside it "
                     "(latitude beyond ±90) cannot exist, and without the fix step 7 would delete them. Right: after swapping back, the points land in the right place."))
        _c1, _c2 = st.columns(2)
        with _c1:
            st.markdown(T("**ก่อนแก้ (ตามที่ NASA ส่งมา)**", "**Before (as NASA sent)**"))
            K.show(K.swap_before(_sw))
        with _c2:
            st.markdown(T("**หลังแก้ (สลับกลับแล้ว)**", "**After (swapped back)**"))
            K.show(K.swap_after(_sw))
        ui.explain(T(f"{len(_sw)} พื้นที่น้ำท่วมหลุดกรอบโลก แต่ทั้งหมดอยู่ในประเทศจริงเมื่อสลับกลับ รวมน้ำท่วมในไทยและประเทศเพื่อนบ้าน",
                     f"{len(_sw)} flood areas fell outside the Earth's frame, yet all land in real countries once swapped back, including floods in Thailand and its neighbours."),
                   T("พิกัดผิดเพราะลำดับ ไม่ใช่เหตุการณ์ปลอม การลบทิ้งจะทำให้น้ำท่วมไทยหายไปจากเว็บ", "The coordinates are wrong in order only; the events are real. Deleting them would have removed Thailand's flood from the site."),
                   T("ถ้าสลับแล้วค่ายังอยู่ในช่วง ตรวจไม่ได้ จึงเป็นข้อจำกัดที่ต้องบอกไว้", "If a swapped pair still falls in range it cannot be detected, which is a limit to state."),
                   n=len(_sw), limit=T("ตรวจจากละติจูดที่หลุด ±90 เท่านั้น", "Detected only through latitude beyond ±90."))

# ---------------------------------------------------------------- ต้นไม้ปลายทางของแถวดิบ
ui.section("แถวดิบทุกแถวไปอยู่ไหน")
by_del = r.deleted.groupby("ขั้น").size()
by_aside = r.set_aside.groupby("ขั้น").size()
names = dict(zip(log["ขั้น"], log["ชื่อขั้น"]))
ui.htree({
    "label": "แถวดิบ", "value": f"{raw_n:,}", "sub": "1 แถว = 1 จุดเวลา", "color": "muted",
    "children": [
        {"label": "ใช้วิเคราะห์", "value": f"{clean_n:,}", "sub": f"{clean_n / raw_n:.1%}", "color": "teal"},
        {"label": "ลบ", "value": f"{del_n:,}", "sub": f"{del_n / raw_n:.1%}", "color": "danger",
         "children": [{"label": f"ขั้น {k}", "value": f"{v:,}", "sub": names[k], "color": "danger"}
                      for k, v in by_del.items()]},
        {"label": "แยกออก", "value": f"{aside_n:,}", "sub": f"{aside_n / raw_n:.1%}", "color": "amber",
         "children": [{"label": f"ขั้น {k}", "value": f"{v:,}", "sub": names[k], "color": "amber"}
                      for k, v in by_aside.items()]},
    ]})

# ---------------------------------------------------------------- ผังขั้นตอน
ui.section("ผังขั้นตอนทั้ง 18 ขั้น", "ตัวเลขในกล่อง = จำนวนแถวก่อน → หลังขั้นนั้น กล่องสีเข้มคือขั้นที่ลบหรือแยกแถวออก")
c = current()
tiles = []
for _, s in log.iterrows():
    acted = s["ลบ"] or s["แยกออก"]
    badge = ""
    if s["ลบ"]:
        badge += f'<span style="color:{c["danger"]};font-weight:700">ลบ {s["ลบ"]:,}</span> '
    if s["แยกออก"]:
        badge += f'<span style="color:{c["amber"]};font-weight:700">แยก {s["แยกออก"]:,}</span>'
    tiles.append(
        f'<div style="border:1px solid {c["water"] if acted else c["border"]};border-radius:12px;padding:8px 10px;'
        f'background:{c["water_soft"] if acted else c["surface"]};min-height:92px">'
        f'<div style="font-size:12.5px;color:{c["muted"]}">ขั้น {s["ขั้น"]}</div>'
        f'<div style="font-weight:700;font-size:14.5px;line-height:1.35">{html.escape(s["ชื่อขั้น"])}</div>'
        f'<div style="font-size:13px;color:{c["muted"]}">{s["แถวก่อน"]:,} → {s["แถวหลัง"]:,}</div>'
        f'<div style="font-size:13px">{badge}</div></div>')
st.markdown('<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px;'
            'margin-bottom:12px">' + "".join(tiles) + "</div>", unsafe_allow_html=True)

# ---------------------------------------------------------------- การ์ดทีละขั้น
ui.section("รายละเอียดทีละขั้น", "แต่ละขั้นบอก ทำอะไร ใช้คอลัมน์ไหน ผลรอบนี้ และทำไมต้องทำ กดเปิดดูแถวจริงที่ถูกลบหรือแยกออกได้")
EX_TITLE = {6: "พื้นที่ที่ NASA ส่งพิกัดมาเป็น [lat, lon] ซึ่งสลับกลับให้ถูกแล้ว (ค่าในตารางคือค่าดิบ)",
            9: "ตัวอย่างแถวที่ซ้ำกันทุกคอลัมน์ (row_no ต่างกันอย่างเดียว)",
            10: "ตัวอย่างคู่ที่รหัส เวลา และพิกัดซ้ำกัน แต่คอลัมน์อื่นต่างกัน",
            11: "คู่เหตุการณ์ที่น่าจะเป็นเหตุการณ์เดียวกัน",
            13: "หน่วยของค่าขนาดที่พบในแต่ละประเภท (ต่างกัน จึงเทียบข้ามประเภทไม่ได้)"}


def _step(s):
    no = int(s["ขั้น"])
    with st.container(border=True):
        st.markdown(f"#### ขั้น {no} · {s['ชื่อขั้น']}")
        a, b, cc, d = st.columns(4)
        a.metric("แถวก่อน", f"{s['แถวก่อน']:,}")
        b.metric("แถวหลัง", f"{s['แถวหลัง']:,}", delta=(f"{s['แถวหลัง'] - s['แถวก่อน']:,}"
                                                     if s["แถวหลัง"] != s["แถวก่อน"] and no > 3 else None))
        cc.metric("ลบ", f"{s['ลบ']:,}")
        d.metric("แยกออก", f"{s['แยกออก']:,}")
        st.markdown(f"**ทำอะไร** {s['ทำอะไร']}  \n**คอลัมน์ที่ใช้** `{s['คอลัมน์ที่ใช้']}`  \n"
                    f"**ผลรอบนี้** {s['ผลรอบนี้']}  \n**ทำไม** {s['เหตุผล']}")
        if no == 2:
            stc = r.structure
            ui.table(pd.DataFrame({"หัวข้อ": ["คีย์ชั้นบนสุด", "คีย์ของเหตุการณ์", "คีย์ของจุดเวลา", "ชนิดพิกัด"],
                                   "ที่พบ": [", ".join(stc["top_keys"]), ", ".join(stc["event_keys"]),
                                             ", ".join(stc["geometry_keys"]),
                                             ", ".join(f"{k} {v:,}" for k, v in stc["geometry_types"].items())]}),
                     height=220)
        if no == 3:
            st.caption("ตัวอย่าง 5 แถวแรกของตารางดิบ")
            ui.table(r.raw.head(5)[["row_no", "id", "title", "date", "type", "coordinates", "magnitudeValue"]],
                     height=230)
        if no == 4:
            ui.table(r.missing, height=320, fmt={"ค่าว่าง (%)": "{:,.1f}"})
        if no == 18:
            ui.table(r.checks, height=360)
        ex = r.examples.get(no)
        if ex is not None and len(ex):
            st.caption(EX_TITLE.get(no, "ตัวอย่าง"))
            ui.table(ex, height=240)
        gone = pd.concat([r.deleted[r.deleted["ขั้น"] == no].assign(ผลลัพธ์="ลบ"),
                          r.set_aside[r.set_aside["ขั้น"] == no].assign(ผลลัพธ์="แยกออก")])
        if len(gone):
            with st.expander(f"ดูแถวจริงที่ขั้นนี้{('ลบ' if s['ลบ'] else 'แยกออก')} ({len(gone):,} แถว) ค่าตามที่ API ส่งมา"):
                ui.table(gone[["ผลลัพธ์", "เหตุผล", "row_no", "id", "title", "date", "coordinates",
                               "magnitudeValue", "magnitudeUnit", "closed"]], height=300)


PHASES = [("อ่านและสำรวจ (ขั้น 1-4)", range(1, 5)), ("ลบสิ่งที่ใช้ไม่ได้ (ขั้น 5-10)", range(5, 11)),
          ("แยกสิ่งที่น่าสงสัย (ขั้น 11-15)", range(11, 16)), ("จัดรูปและตรวจ (ขั้น 16-18)", range(16, 19))]
tabs = st.tabs([p for p, _ in PHASES])
for tab, (_, rng) in zip(tabs, PHASES):
    with tab:
        for _, s in log[log["ขั้น"].isin(list(rng))].iterrows():
            _step(s)

# ---------------------------------------------------------------- ตารางสรุปและไฟล์
ui.section("ตารางสรุปทุกขั้น")
ui.table(log[["ขั้น", "ชื่อขั้น", "แถวก่อน", "แถวหลัง", "ลบ", "แยกออก", "แก้ค่า", "ผลรอบนี้"]], height=420)
st.markdown("**ดาวน์โหลด** บันทึกการล้างข้อมูลทุกขั้น")
ui.download(log, "บันทึกการล้างข้อมูล")
st.markdown("**ดาวน์โหลด** แถวที่ถูกลบทั้งหมด พร้อมขั้นและเหตุผล")
ui.download(r.deleted, "แถวที่ถูกลบ")
st.caption("โค้ดทุกขั้นอยู่ที่ core/clean.py ใช้ร่วมกันระหว่างโน้ตบุ๊ก notebooks/01_clean_eonet.ipynb และเว็บนี้ "
           "ตัวเลขในหน้านี้จึงคำนวณใหม่ทุกครั้งที่ดึงข้อมูล ตรงกับที่รันในโน้ตบุ๊ก")

ui.link("ห้องทดลองเกณฑ์การล้าง", T("ลองปรับเกณฑ์การล้างเอง แล้วดูว่ากี่แถวย้ายที่ →", "Try your own cleaning thresholds and see how many rows move →"))
ui.link("ข้อมูลที่แยกออก", T("ดูแถวที่แยกออกทั้งหมด →", "See all set-aside rows →"))
