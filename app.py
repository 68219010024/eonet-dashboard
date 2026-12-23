"""เว็บ "ภัยธรรมชาติทั่วโลกตอนนี้" ดึงข้อมูลสดจาก NASA EONET

ข้อมูล: NASA Earth Observatory Natural Event Tracker (EONET) v3
รัน: streamlit run app.py
ทดสอบด้วยข้อมูลปลอม: EONET_FIXTURE=tools/fake_sample streamlit run app.py
"""
import sys
import time
from pathlib import Path

import streamlit as st

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

st.set_page_config(page_title="ภัยธรรมชาติทั่วโลกตอนนี้ · NASA EONET", page_icon="🌍",
                   layout="wide", initial_sidebar_state="collapsed")

V = HERE / "views"
SPEC = [
    # (ชื่อหน้า, ไฟล์, หน้าเริ่มต้นไหม) ชื่อหน้าต้องตรงกับ GROUPS ใน core/ui.py
    ("หน้าแรก", "01_home.py", True),
    ("ตามประเภท", "02_category.py", False),
    ("ตามเวลา", "03_timeline.py", False),
    ("พายุ", "04_storms.py", False),
    ("ใกล้ไทยและอาเซียน", "05_near_thailand.py", False),
    ("รายประเทศ", "19_country.py", False),
    ("แนวโน้มและฤดูกาล", "20_trends.py", False),
    ("ไฟป่า", "13_fire.py", False),
    ("น้ำท่วม", "14_flood.py", False),
    ("น้ำแข็งและภูเขาไฟ", "15_ice_volcano.py", False),
    ("ภัยรอบตัวฉัน", "16_near_me.py", False),
    ("ภัยซ้อนภัย", "17_compound.py", False),
    ("ห้องทดลองเกณฑ์การล้าง", "18_lab.py", False),
    ("ก่อน-หลังทำความสะอาด", "06_cleaning.py", False),
    ("ข้อมูลที่แยกออก", "07_set_aside.py", False),
    ("ตรวจความถูกต้อง", "08_checks.py", False),
    ("แหล่งข้อมูลและความลำเอียง", "09_sources.py", False),
    ("คำถามและข้อสรุป", "10_summary.py", False),
    ("ตารางและส่งออก", "11_tables.py", False),
    ("คู่มือย่อ", "12_guide.py", False),
]
pages = {
    name: st.Page(str(V / fname), title=name, url_path=fname[3:-3], default=is_default)
    for name, fname, is_default in SPEC
    if (V / fname).exists()
}
st.session_state["_pages"] = pages

_t0 = time.perf_counter()
_nav = st.navigation(list(pages.values()), position="hidden")
try:
    with st.spinner("กำลังโหลดหน้า..."):
        # container ที่มี key ตามหน้า ทำให้ทุกหน้าสร้างใหม่และเล่นแอนิเมชันเปิดหน้า (ดู style.css)
        with st.container(key=f"pg_{_nav.url_path or 'home'}"):
            _nav.run()
except Exception as _err:  # noqa: BLE001  สัญญาณ rerun/stop ของ Streamlit ไม่ถูกจับที่นี่
    if st.session_state.get("_raise"):
        raise
    import traceback

    st.error("ขออภัย หน้านี้แสดงผลไม่สำเร็จ ลองทางเลือกด้านล่างได้เลย "
             "(ถ้าเพิ่งเปิดเว็บ อาจเป็นเพราะดึงข้อมูลจาก NASA ไม่ได้ชั่วคราว)")
    _c1, _c2, _c3 = st.columns(3)
    if _c1.button("ล้างตัวกรองแล้วลองใหม่", width="stretch", key="err_clear"):
        from core import data as _D
        st.session_state["flt"] = _D.default_filter()
        st.session_state["flt_ver"] = st.session_state.get("flt_ver", 0) + 1
        st.rerun()
    if _c2.button("ดึงข้อมูลใหม่แล้วลองอีกครั้ง", width="stretch", key="err_retry"):
        from core import data as _D2
        st.cache_data.clear()
        _D2.reset()
        st.rerun()
    if "หน้าแรก" in pages:
        _c3.page_link(pages["หน้าแรก"], label="กลับหน้าแรก", icon=":material/home:")
    with st.expander("รายละเอียดสำหรับผู้พัฒนา"):
        st.code(f"{type(_err).__name__}: {_err}\n\n" + traceback.format_exc()[-1500:])

from core import tips as _tips  # noqa: E402

_tips.render(st.session_state.get("page_name", ""))
_ms = (time.perf_counter() - _t0) * 1000
_log = st.session_state.setdefault("_timing", [])
_log.append(_ms)
del _log[:-50]
_med = sorted(_log)[len(_log) // 2]
st.markdown(
    f'<div class="fd-foot"><span>⏱ หน้านี้คำนวณเสร็จใน <b>{_ms / 1000:.2f} วินาที</b> '
    f'(ค่ากลางของ {len(_log)} ครั้งล่าสุด {_med / 1000:.2f} วินาที)</span>'
    '<span>วิธีที่ทำให้เร็ว: ดึงข้อมูลและล้างครั้งเดียว เก็บไว้ในหน่วยความจำ 15 นาที แล้วทุกคนใช้ร่วมกัน</span>'
    '<span>ที่มา: NASA EONET v3 · ใช้ดูภาพรวม ไม่ใช่แหล่งทางการสำหรับตำแหน่งและเวลาที่แม่นยำ</span></div>',
    unsafe_allow_html=True)
