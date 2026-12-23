"""ส่วนประกอบหน้าตาที่ใช้ซ้ำทุกหน้า: แถบแบรนด์ เมนู ตัวกรอง การ์ด ตาราง และบล็อกคำอธิบาย

ดัดแปลงจาก core/ui.py ของเว็บน้ำท่วม: เปลี่ยนเมนู ตัวกรอง และแบรนด์ ตัดป้ายข้อมูลออกทั้งหมด
"""
from __future__ import annotations

import html as _html

import numpy as np
import pandas as pd
import streamlit as st

from . import data as D
from . import i18n
from .i18n import T
from .theme import MARKS, current, inject_css

# ---------------------------------------------------------------- โครงเมนู
GROUPS = [
    ("ภาพรวม", ["หน้าแรก"]),
    ("สถานการณ์", ["ตามประเภท", "ตามเวลา", "แนวโน้มและฤดูกาล", "รายประเทศ", "ใกล้ไทยและอาเซียน"]),
    ("เจาะลึกตามภัย", ["ไฟป่า", "น้ำท่วม", "พายุ", "น้ำแข็งและภูเขาไฟ"]),
    ("เครื่องมือ", ["ภัยรอบตัวฉัน", "ภัยซ้อนภัย", "ห้องทดลองเกณฑ์การล้าง"]),
    ("คุณภาพข้อมูล", ["ก่อน-หลังทำความสะอาด", "ข้อมูลที่แยกออก", "ตรวจความถูกต้อง", "แหล่งข้อมูลและความลำเอียง"]),
    ("สรุป", ["คำถามและข้อสรุป"]),
    ("ข้อมูลและคู่มือ", ["ตารางและส่งออก", "คู่มือย่อ"]),
]
GROUP_META = {
    "ภาพรวม": (":material/public:", "เริ่มที่นี่ ตอนนี้โลกมีภัยอะไรอยู่บ้าง"),
    "สถานการณ์": (":material/bar_chart:", "ภัยแต่ละประเภท ช่วงเวลา ฤดูกาล รายประเทศ และใกล้ไทยแค่ไหน"),
    "เจาะลึกตามภัย": (":material/travel_explore:", "ไฟป่า น้ำท่วม พายุ น้ำแข็งและภูเขาไฟ ทีละภัย"),
    "เครื่องมือ": (":material/build:", "ภัยรอบตัวฉัน ภัยซ้อนภัย และห้องทดลองเกณฑ์การล้าง"),
    "คุณภาพข้อมูล": (":material/verified:", "ล้างข้อมูลอย่างไร แยกอะไรออก เชื่อได้แค่ไหน"),
    "สรุป": (":material/lightbulb:", "คำถามหลักและคำตอบ"),
    "ข้อมูลและคู่มือ": (":material/database:", "ตาราง ส่งออก เครื่องมือที่ใช้"),
}

# หน้าที่ใช้ตัวกรอง (หน้าคุณภาพข้อมูลแสดงผลการล้างทั้งชุดเสมอ)
FILTERED_PAGES = {"หน้าแรก", "ตามประเภท", "ตามเวลา", "พายุ", "ใกล้ไทยและอาเซียน", "ตารางและส่งออก",
                  "ไฟป่า", "น้ำท่วม", "น้ำแข็งและภูเขาไฟ", "ภัยรอบตัวฉัน", "รายประเทศ"}

GLOSSARY = {
    "จุดเวลา": "ตำแหน่งของเหตุการณ์ ณ เวลาหนึ่ง พายุ 1 ลูกจึงมีหลายจุด",
    "ค่ากลาง": "ค่าที่อยู่ตรงกลางเมื่อเรียงจากน้อยไปมาก ไม่ถูกดึงด้วยค่าสุดโต่ง",
    "นอต": "หน่วยความเร็วลม 1 นอต ประมาณ 1.85 กม./ชม.",
    "เอเคอร์": "หน่วยพื้นที่ 1 เอเคอร์ ประมาณ 2.5 ไร่",
    "กระทบยอด": "ตรวจว่าแถวดิบทุกแถวมีที่ไป คือ อยู่ในตารางสะอาด ถูกลบ หรือถูกแยกออก",
    "แยกออก": "ย้ายไปเก็บอีกตาราง ไม่ลบทิ้ง และไม่ใช้ในหน้าวิเคราะห์",
    "ค่าว่าง": "ไม่มีค่าในข้อมูล ไม่เท่ากับ 0",
    "Polygon": "พิกัดแบบพื้นที่ เช่น ขอบน้ำแข็ง ทีมใช้จุดกึ่งกลางแทน",
}


def easy() -> bool:
    return bool(st.session_state.get("easy", True))


def term(name: str) -> str:
    simple = GLOSSARY.get(name, "")
    if not simple:
        return name
    return simple if easy() else f"{name} ({simple})"


def _group_of(page_name: str) -> str:
    for g, pages in GROUPS:
        if page_name in pages:
            return g
    return GROUPS[0][0]


# ---------------------------------------------------------------- เริ่มหน้า
def setup(page_name: str) -> None:
    """เรียกเป็นบรรทัดแรกของทุกหน้า"""
    if "mode" not in st.session_state:
        st.session_state["mode"] = "dark" if st.query_params.get("mode") == "dark" else "light"
    if "lang" not in st.session_state:   # จำภาษาไว้ใน URL (?lang=en) เหมือนโหมดสี เปิดลิงก์ใหม่แล้วภาษาไม่หาย
        st.session_state["lang"] = "en" if st.query_params.get("lang") == "en" else "th"
    st.session_state.setdefault("easy", True)
    st.session_state.setdefault("flt", D.default_filter())
    st.session_state.setdefault("flt_ver", 0)
    st.session_state.setdefault("_pages", {})
    st.session_state["page_name"] = page_name
    try:
        st.query_params["mode"] = st.session_state["mode"]
        st.query_params["lang"] = st.session_state["lang"]
    except Exception:  # noqa: BLE001
        pass
    inject_css()


def hero(kicker: str, lead: str, sub: str = "", focus: tuple | None = None) -> None:
    """แถบหัวหน้า: ประโยคใจความหลักพร้อมตัวเลข บรรทัดแปลว่าอะไร และลูกโลก 3 มิติของหน้านั้น

    วาดลงช่องที่ topbar จองไว้ใต้เมนู ประโยคสรุปจึงเป็นสิ่งแรกที่เห็น แม้โค้ดของหน้าจะเรียกทีหลังตัวกรอง
    focus = (ลองจิจูด, ละติจูด) ให้ลูกโลกหมุนไปหาและปักหมุด
    """
    from . import globe
    page_name = st.session_state.get("page_name", "")
    has_globe = globe.available(page_name)
    slot = st.session_state.get("_hero_slot") or st.container(key="fdhero")
    with slot:
        st.markdown(
            f'<div class="fd-hero{" globe" if has_globe else ""}"><div class="kicker">{kicker}</div>'
            f'<div class="lead">{lead}</div>'
            + (f'<div class="sub">{sub}</div>' if sub else "") + "</div>",
            unsafe_allow_html=True)
        if has_globe:
            with st.container(key="fdglobe"):
                globe.render(page_name, focus)


_BRAND_ICON = ('<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" '
               'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
               '<circle cx="12" cy="12" r="9"/><path d="M3 12h18"/><path d="M12 3a14 14 0 0 1 0 18"/>'
               '<path d="M12 3a14 14 0 0 0 0 18"/></svg>')

_MODE_LABEL = {"light": "สว่าง", "dark": "มืด"}
_LABEL_MODE = {v: k for k, v in _MODE_LABEL.items()}


def _on_mode() -> None:
    v = st.session_state.get("mode_seg")
    if v in _LABEL_MODE:
        st.session_state["mode"] = _LABEL_MODE[v]


def _on_lang() -> None:
    v = st.session_state.get("lang_seg")
    if v in ("th", "en"):
        st.session_state["lang"] = v


DEMO_PAGES = {"ก่อน-หลังทำความสะอาด", "ข้อมูลที่แยกออก", "ตรวจความถูกต้อง", "ห้องทดลองเกณฑ์การล้าง"}


def _on_demo() -> None:
    st.session_state["demo"] = st.session_state.get("demo_seg") == "demo"


def _demo_switch() -> None:
    """สลับระหว่างข้อมูลจริงกับข้อมูลตัวอย่างที่มีปัญหาครบทุกขั้นการล้าง (ใช้สาธิตว่าขั้นไหนจับอะไร)"""
    st.session_state["demo_seg"] = "demo" if st.session_state.get("demo") else "real"
    labels = {"real": T("ข้อมูลจริง", "Real data"), "demo": T("ตัวอย่างที่มีปัญหาครบทุกขั้น", "Sample with every problem planted")}
    st.segmented_control(T("ข้อมูลที่แสดง", "Data shown"), list(labels), key="demo_seg", on_change=_on_demo,
                         format_func=lambda v: labels.get(v, v),
                         help=T("ข้อมูลจริงรอบนี้สะอาดมาก จึงมีแถวถูกลบหรือแยกน้อย ตัวอย่างนี้ใส่ปัญหาไว้ทุกขั้นเพื่อให้เห็นการล้างทำงานครบ",
                                "Real data is very clean right now, so few rows are removed or set aside. The sample plants a problem for every step so you can see the cleaning work in full."))


@st.fragment(run_every=4)
def _wait_live(fetched: str) -> None:
    """บอกว่ากำลังรอข้อมูลสด เช็กทุก 4 วินาที พอมาถึงก็โหลดหน้าใหม่ให้เอง ผู้ใช้ไม่ต้องกดรีเฟรช"""
    if not D.refreshing():
        st.rerun()
    st.info(T(f"กำลังดึงข้อมูลสดจาก NASA ระหว่างนี้แสดงไฟล์สำรองของ {fetched} น. หน้าจะเปลี่ยนเป็นข้อมูลสดให้เอง",
              f"Fetching live data from NASA. Showing the backup file from {fetched} until then; "
              "this page switches to live data by itself."))


def topbar(pages: dict, page_name: str) -> None:
    """แถบแบรนด์ + เครื่องมือ + เมนู 7 กลุ่ม + หน้าย่อย + ทางเดิน"""
    cur_group = _group_of(page_name)
    gnames = [g for g, _ in GROUPS]
    gi = gnames.index(cur_group)
    subs = [s for s in dict(GROUPS)[cur_group] if pages.get(s) is not None or s == page_name]
    si = subs.index(page_name) if page_name in subs else 0
    c = current()

    # ไฮไลต์กลุ่มและหน้าย่อยที่เปิดอยู่ (page_link ไม่มีสถานะ active จึงชี้ด้วย nth-child)
    st.markdown(
        "<style>"
        f".st-key-fdnav [data-testid='stColumn']:nth-child({gi + 1}) div[data-testid='stPageLink'] a "
        f"{{background:{c['water']} !important;border-color:{c['water']} !important;"
        f"box-shadow:0 0 0 3px {c['water_soft']};}}"
        f".st-key-fdnav [data-testid='stColumn']:nth-child({gi + 1}) div[data-testid='stPageLink'] a *"
        f"{{color:{c['on_water']} !important;}}"
        f".st-key-fdsub [data-testid='stColumn']:nth-child({si + 1}) div[data-testid='stPageLink'] a "
        f"{{background:{c['water_soft']} !important;border-color:{c['water']} !important;}}"
        f".st-key-fdsub [data-testid='stColumn']:nth-child({si + 1}) div[data-testid='stPageLink'] a *"
        f"{{color:{c['deep'] if c['name'] == 'light' else c['water']} !important;font-weight:700 !important;}}"
        "</style>", unsafe_allow_html=True)

    v = D.version_info()
    with st.container(key="fdtools"):
        c1, c2, c3, c4 = st.columns([5.2, 2.2, 1.6, 2.2], gap="small", vertical_alignment="center")
        mode_en = {"ข้อมูลสด": "Live data", "ไฟล์สำรอง": "Backup file", "ข้อมูลทดสอบ": "Test data", "ข้อมูลตัวอย่าง": "Sample data"}
        mode_txt = v["mode"] if not i18n.is_en() else mode_en.get(v["mode"], v["mode"])
        c1.markdown(
            f'<div class="fd-brand"><span class="mark">{_BRAND_ICON}</span>'
            f'<span><div class="ttl">{T("ภัยธรรมชาติทั่วโลกตอนนี้", "Natural hazards worldwide, right now")}'
            f'<span class="fd-chip">{mode_txt} NASA EONET</span></div>'
            f'<div class="sub">' + T(f'ดึงข้อมูลเมื่อ {v["fetched"]} น. · ย้อนหลัง {D.DAYS} วัน · ดึงใหม่ทุก 15 นาที',
                                     f'Fetched {v["fetched"]} (Thai time) · last {D.DAYS} days · refreshed every 15 min')
            + '</div></span></div>',
            unsafe_allow_html=True)
        with c2:
            st.toggle(T("โหมดอธิบายง่าย", "Easy mode"), key="easy",
                      help=T("เปิด = ใช้คำธรรมดาแทนศัพท์  ปิด = แสดงศัพท์และวิธีคิดครบ",
                             "On = plain words instead of jargon. Off = full terms and methods."))
        with c3:
            if st.session_state.get("lang_seg") not in ("th", "en"):
                st.session_state["lang_seg"] = st.session_state.get("lang", "th")
            st.segmented_control("ภาษา / Language", ["th", "en"], key="lang_seg", label_visibility="collapsed",
                                 format_func=lambda x: "ไทย" if x == "th" else "EN", on_change=_on_lang)
        with c4:
            if st.session_state.get("mode_seg") not in _LABEL_MODE:
                st.session_state["mode_seg"] = _MODE_LABEL[st.session_state.get("mode", "light")]
            st.segmented_control(T("โหมดสี", "Color mode"), list(_LABEL_MODE), key="mode_seg", on_change=_on_mode,
                                 label_visibility="collapsed", format_func=lambda x: T(x, "Light" if x == "สว่าง" else "Dark"))

    with st.container(key="fdnav"):
        cols = st.columns(len(GROUPS), gap="small")
        for col, (gname, gpages) in zip(cols, GROUPS):
            icon, hint = GROUP_META[gname]
            with col:
                target = next((pages[p] for p in gpages if pages.get(p) is not None), None)
                if target is not None:
                    st.page_link(target, label=i18n.group(gname), icon=icon, help=hint, width="stretch")

    if len(subs) > 1:
        with st.container(key="fdsub"):
            scols = st.columns(len(subs), gap="small")
            for col, s in zip(scols, subs):
                with col:
                    if pages.get(s) is not None:
                        st.page_link(pages[s], label=i18n.page(s), width="stretch")

    # จองที่ให้แถบหัว (ดู hero) ไว้ก่อนแถบแจ้งเตือน วิธีอ่าน และตัวกรอง
    st.session_state["_hero_slot"] = st.container(key="fdhero")

    st.markdown(
        f'<div class="fd-crumb">{T("คุณอยู่ที่", "You are at")}: <b>{i18n.group(cur_group)}</b> › '
        f'<span class="cur">{i18n.page(page_name)}</span></div>'
        + version_badge(), unsafe_allow_html=True)
    if page_name in DEMO_PAGES:
        _demo_switch()
    if D.mode() == "snapshot" and D.refreshing():
        _wait_live(v["fetched"])
    elif D.mode() == "snapshot":
        st.warning(T("ตอนนี้ดึงข้อมูลจาก NASA ไม่ได้ เว็บจึงแสดงข้อมูลจากไฟล์สำรองที่บันทึกไว้เมื่อ "
                     f"{v['fetched']} น. ทั้งเว็บ (ไม่ปนกับข้อมูลสด) ลองกดรีเฟรชอีกครั้งภายหลัง",
                     "NASA could not be reached right now, so the whole site shows the backup file saved at "
                     f"{v['fetched']} (not mixed with live data). Try refreshing later."))
    elif D.mode() == "demo":
        st.info(T("โหมดตัวอย่าง: ข้อมูลปลอมที่ใส่ปัญหาไว้ครบทุกขั้นการล้าง เพื่อสาธิตว่าแต่ละขั้นจับอะไรได้ ไม่ใช่ข้อมูลจริง "
                  "(สลับกลับที่ปุ่มด้านบนของหน้าคุณภาพข้อมูล)",
                  "Sample mode: fake data with a problem planted for every cleaning step, to show what each step catches. "
                  "It is not real data (switch back with the button at the top of the data-quality pages)."))
    elif D.mode() == "fixture":
        st.info(T("กำลังเปิดด้วยข้อมูลทดสอบ (ไม่ใช่ข้อมูลจริง) เพราะตั้งค่า EONET_FIXTURE ไว้",
                  "Running on test data (not real data) because EONET_FIXTURE is set"))
    try:
        from . import tips
        tips.intro(page_name)
    except Exception:  # noqa: BLE001
        pass


def version_badge() -> str:
    v = D.version_info()
    if i18n.is_en():
        m = {"ข้อมูลสด": "Live data", "ไฟล์สำรอง": "Backup file", "ข้อมูลทดสอบ": "Test data", "ข้อมูลตัวอย่าง": "Sample data"}.get(v["mode"], v["mode"])
        return (f'<div class="fd-ver"><span><i class="live"></i>{m}, fetched {v["fetched"]}</span>'
                f'<span>Source: {v["source"]}</span>'
                f'<span>{v["events"]:,} events · {v["points"]:,} time points (after cleaning)</span>'
                f'<span>Version {v["version"]}</span></div>')
    return (f'<div class="fd-ver"><span><i class="live"></i>{v["mode"]} ดึงเมื่อ {v["fetched"]} น.</span>'
            f'<span>ที่มา: {v["source"]}</span>'
            f'<span>{v["events"]:,} เหตุการณ์ · {v["points"]:,} จุดเวลา (หลังล้าง)</span>'
            f'<span>เวอร์ชัน {v["version"]}</span></div>')


# ---------------------------------------------------------------- ตัวกรอง
def filters(page_name: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """คืน (events, points) ที่กรองแล้ว หน้าที่ไม่กรองจะขึ้นแถบบอกไว้"""
    if page_name not in FILTERED_PAGES:
        st.markdown('<div class="fd-note">' + T("หน้านี้แสดงผลการล้างข้อมูลทั้งชุด ตัวกรองไม่มีผลกับหน้านี้",
                                                "This page shows the whole cleaning run; filters do not apply here.") + '</div>',
                    unsafe_allow_html=True)
        r = D.result()
        return r.events, r.points

    flt = st.session_state["flt"]
    ver = st.session_state["flt_ver"]
    cats_all = D.category_list()
    with st.expander(T("ตัวกรอง (ค่าคงอยู่เมื่อสลับหน้า)", "Filters (kept when you change page)"), expanded=False):
        c1, c2, c3, c4 = st.columns([2, 2, 4, 1.2])
        with c1:
            window = st.selectbox(T("ช่วงเวลา", "Period"), list(D.WINDOWS), index=list(D.WINDOWS).index(flt["window"]),
                                  key=f"w_win_{ver}", format_func=i18n.window)
        with c2:
            status = st.selectbox(T("สถานะ", "Status"), D.STATUSES, index=D.STATUSES.index(flt["status"]),
                                  key=f"w_st_{ver}", format_func=i18n.status)
        with c3:
            cats = st.multiselect(T("ประเภทภัย (ว่าง = ทุกประเภท)", "Hazard type (empty = all types)"), cats_all,
                                  default=[x for x in flt["cats"] if x in cats_all], key=f"w_cat_{ver}",
                                  format_func=i18n.cat)
        with c4:
            st.write("")
            if st.button(T("ล้างตัวกรอง", "Clear filters"), width="stretch", key=f"w_clear_{ver}"):
                st.session_state["flt"] = D.default_filter()
                st.session_state["flt_ver"] = ver + 1
                st.rerun()
    st.session_state["flt"] = {"window": window, "status": status, "cats": list(cats)}
    return D.filtered(st.session_state["flt"])


def link(page_name: str, label: str) -> None:
    target = st.session_state.get("_pages", {}).get(page_name)
    if target is not None:
        st.page_link(target, label=label)


def guard_empty(df: pd.DataFrame) -> bool:
    """ไม่มีข้อมูลหลังกรอง: ข้อความไทย + ปุ่มล้างตัวกรอง (ไม่ใช่หน้าล่ม)"""
    if len(df):
        return False
    st.warning(T("ไม่มีเหตุการณ์ตามตัวกรองที่เลือก ลองขยายช่วงเวลาหรือเลือกประเภทเพิ่ม",
                 "No events match the filters. Try a longer period or more types."))
    page = st.session_state.get("page_name", "x")
    if st.button(T("ล้างตัวกรอง", "Clear filters"), key=f"empty_clear_{page}"):
        st.session_state["flt"] = D.default_filter()
        st.session_state["flt_ver"] = st.session_state["flt_ver"] + 1
        st.rerun()
    return True


# ---------------------------------------------------------------- การ์ด
def _roll(value: str) -> str:
    """ครอบตัวเลขทีละหลักให้หมุนขึ้นเหมือนมิเตอร์ (style.css) ข้อความจริงยังเป็นตัวเลขเดิม คัดลอกและอ่านออกเสียงได้"""
    value = str(value)
    if "<" in value or len(value) > 14:
        return value
    return "".join(f'<span class="d"><span style="--i:{i}">{ch}</span></span>' if ch.isdigit() else ch
                   for i, ch in enumerate(value))


def stat(col, label: str, value: str, unit: str = "", compare: str = "", color: str = "water") -> None:
    c = current()
    html = (f'<div class="fd-stat" style="--accent:{c[color]}">'
            f'<div class="lab">{label}</div><div class="val">{_roll(value)}</div>')
    if unit:
        html += f'<div class="unit">{unit}</div>'
    if compare:
        html += f'<div class="cmp">{compare}</div>'
    html += "</div>"
    col.markdown(html, unsafe_allow_html=True)


def kpis(items: list, per_row: int | None = None) -> None:
    """แถวการ์ดตัวเลข items = [dict(label, value, unit, compare, color)]"""
    per_row = per_row or len(items)
    for i in range(0, len(items), per_row):
        chunk = items[i:i + per_row]
        cols = st.columns(len(chunk))
        for col, it in zip(cols, chunk):
            stat(col, it["label"], it["value"], it.get("unit", ""), it.get("compare", ""), it.get("color", "water"))


def highlight(col, kind: str, text: str) -> None:
    mark, color_key, title = MARKS[kind]
    c = current()
    col.markdown(
        f'<div class="fd-hl" style="--accent:{c[color_key]}">'
        f'<div class="t">{mark} {title}</div><div class="b">{text}</div></div>',
        unsafe_allow_html=True)


def marks_legend() -> None:
    c = current()
    parts = []
    for _, (mark, ck, title) in MARKS.items():
        parts.append(f'<span style="color:{c[ck]};margin-right:20px;font-size:15px;font-weight:600">'
                     f'{mark} {title}</span>')
    st.markdown('<div style="margin:4px 0 10px">' + "".join(parts) + "</div>", unsafe_allow_html=True)


def section(title: str, lead: str = "") -> None:
    st.markdown(f"## {title}")
    if lead:
        st.markdown(lead)


def question(q: str, a: str) -> None:
    st.markdown(f'<div class="fd-q"><div class="q">คำถาม: {q}</div><div class="a">{a}</div></div>',
                unsafe_allow_html=True)


def explain(what: str, so_what: str, now_what: str, n=None, period: str = "", limit: str = "") -> None:
    meta = []
    if n is not None:
        meta.append(f"n = {n:,}" if isinstance(n, (int, float)) else f"n = {n}")
    if period:
        meta.append(period)
    html = '<div class="fd-ex">'
    if meta:
        html += f'<div class="lim">ข้อมูล: {" | ".join(meta)}</div>'
    html += (f'<div><b>เห็นอะไร</b> {what}</div>'
             f'<div><b>แปลว่าอะไร</b> {so_what}</div>'
             f'<div><b>ควรทำอะไร</b> {now_what}</div>')
    if limit:
        html += f'<div class="lim">ข้อจำกัด: {limit}</div>'
    html += "</div>"
    st.markdown(html, unsafe_allow_html=True)


def how(title: str, body: str, expanded: bool | None = None) -> None:
    """ส่วนกดขยาย: วิธีคิด สูตร ที่มา ข้อจำกัด (โหมดปกติเปิดไว้ให้เลย โหมดง่ายพับไว้)"""
    with st.expander(title, expanded=(not easy()) if expanded is None else expanded):
        st.markdown(body)


def download(df: pd.DataFrame, name: str) -> None:
    """ปุ่มดาวน์โหลด CSV และ Excel (หัวคอลัมน์ไทย ดู core/export.py) ไฟล์สร้างตอนกดปุ่มเท่านั้น"""
    from . import export as X
    title = name.replace("_", " ")
    snap = df.copy()
    c1, c2, _ = st.columns([1, 1, 2])
    with c1:
        st.download_button("⬇ CSV", lambda: X.csv_bytes(snap), file_name=f"{name}.csv", mime="text/csv",
                           key=f"dl_{name}", on_click="ignore", width="stretch")
    with c2:
        st.download_button("⬇ Excel", lambda: X.excel_bytes(snap, title), file_name=f"{name}.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                           key=f"dlx_{name}", on_click="ignore", width="stretch")


def num(x, digits: int = 0) -> str:
    try:
        f = float(x)
        if np.isnan(f):
            return "-"
        return f"{f:,.{digits}f}"
    except (TypeError, ValueError):
        return "-"


# ---------------------------------------------------------------- ตาราง HTML (สีตามโหมดได้)
_PLAIN_NUM_COLS = ("ปี", "year", "อันดับ", "ลำดับ", "ข้อ", "บรรทัด")
_OK = ("ตรง", "ผ่าน", "ใช่", "เหมือน", "สูง")
_BAD = ("ไม่ตรง", "ไม่ผ่าน", "ต่าง")
_MUTED = ("ไม่มี", "-", "ไม่ใช่")


def table(df: pd.DataFrame, height: int = 380, fmt: dict | None = None, max_rows: int = 200,
          wrap: bool = True) -> None:
    """ตารางข้อมูลแบบ HTML: หัวตารางติดบน เลื่อนได้ ตัวเลขชิดขวา ค่าสถานะระบายสี
    fmt = {ชื่อคอลัมน์: "{:,.1f}"} ใช้กำหนดทศนิยมเอง"""
    if df is None or len(df) == 0:
        st.info("ไม่มีข้อมูลให้แสดงในตารางนี้")
        return
    fmt = fmt or {}
    show = df.head(max_rows)
    head = []
    kinds = {}
    for col in show.columns:
        is_num = pd.api.types.is_numeric_dtype(show[col]) and not pd.api.types.is_bool_dtype(show[col])
        kinds[col] = is_num
        head.append(f'<th class="{"n" if is_num else ""}">{_html.escape(str(col))}</th>')
    rows = []
    for _, r in show.iterrows():
        tds = []
        for col in show.columns:
            v = r[col]
            if kinds[col]:
                if pd.isna(v):
                    cell, cls = "ว่าง", "n fd-mu"
                elif col in fmt:
                    cell, cls = fmt[col].format(v), "n"
                elif any(k in str(col) for k in _PLAIN_NUM_COLS):
                    cell, cls = f"{int(v)}", "n"
                else:
                    whole = float(v).is_integer()
                    cell, cls = (f"{v:,.0f}" if whole else f"{v:,.2f}"), "n"
            else:
                if pd.isna(v):
                    cell, cls = "ว่าง", "fd-mu"
                else:
                    s = str(v)
                    if i18n.is_en():
                        s = i18n.CELL_EN.get(s, s)
                    cell = _html.escape(s)
                    cls = ""
                    if s.endswith(" ไม่ผ่าน"):
                        cls = "fd-bad"
                    elif s.endswith(" ระวัง"):
                        cls = "fd-warn"
                    elif s.endswith(" ผ่าน") or s.endswith(" ครบ"):
                        cls = "fd-ok"
                    elif s in _BAD or s.startswith("ไม่ตรง") or s.startswith("ไม่ผ่าน"):
                        cls = "fd-bad"
                    elif s in _OK or s.startswith("ตรง ") or s == "ตรง":
                        cls = "fd-ok"
                    elif s.startswith("ไม่มี") or s in _MUTED:
                        cls = "fd-mu"
            tds.append(f'<td class="{cls}">{cell}</td>')
        rows.append("<tr>" + "".join(tds) + "</tr>")
    html = (f'<div class="fd-tbl-wrap" style="max-height:{height}px">'
            f'<table class="fd-tbl"><thead><tr>{"".join(head)}</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')
    st.markdown(html, unsafe_allow_html=True)
    if len(df) > max_rows:
        st.caption(T(f"แสดง {max_rows:,} แถวแรกจาก {len(df):,} แถว ดาวน์โหลดเพื่อดูทั้งหมด", f"Showing the first {max_rows:,} of {len(df):,} rows; download to see all"))


# ---------------------------------------------------------------- สูตร / ต้นไม้ตัวชี้วัด
def formula(terms: list, ops: list | None = None) -> None:
    """แสดงสูตร terms = [(ข้อความ, คำอธิบายใต้)] ops = ตัวเชื่อม เช่น ['=', 'x']"""
    ops = ops or ["=", "x"] + ["x"] * max(0, len(terms) - 3)
    parts = []
    for i, (txt, sub) in enumerate(terms):
        parts.append(f'<span class="term">{_html.escape(txt)}<span class="sub">{_html.escape(sub)}</span></span>')
        if i < len(terms) - 1:
            parts.append(f'<span class="op">{ops[i]}</span>')
    st.markdown(f'<div class="fd-formula">{"".join(parts)}</div>', unsafe_allow_html=True)


def tree(levels: list) -> None:
    """ต้นไม้ตัวชี้วัด levels = [[(ป้าย, ค่า, หน่วย, สีคีย์)...], ...] บนลงล่าง"""
    c = current()
    out = ['<div class="fd-tree">']
    for li, lv in enumerate(levels):
        out.append('<div class="lv">')
        for lab, val, unit, ck in lv:
            out.append(f'<div class="nd" style="--accent:{c.get(ck, c["water"])}">'
                       f'<div class="l">{_html.escape(lab)}</div><div class="v">{val}</div>'
                       f'<div class="u">{_html.escape(unit)}</div></div>')
        out.append("</div>")
        if li < len(levels) - 1:
            out.append('<div class="ar">&#9660;</div>')
    out.append("</div>")
    st.markdown("".join(out), unsafe_allow_html=True)


# ---------------------------------------------------------------- แผนผังต้นไม้แนวนอน (ตามชุดออกแบบ หน้าต้นไม้)
def _htree_node(n: dict) -> str:
    c = current()
    col = c.get(n.get("color", "water"), n.get("color", c["water"]))
    card = (f'<div class="ht-card" style="--accent:{col}">'
            f'<div class="ht-top"><span class="ht-lab">{_html.escape(str(n["label"]))}</span>'
            f'<span class="ht-dot"></span></div>'
            f'<div class="ht-val">{n.get("value", "")}</div>'
            + (f'<div class="ht-sub">{n["sub"]}</div>' if n.get("sub") else "") + '</div>')
    kids = n.get("children") or []
    if not kids:
        return f'<div class="ht">{card}</div>'
    inner = "".join(f'<div class="ht-kid">{_htree_node(k)}</div>' for k in kids)
    return f'<div class="ht">{card}<div class="ht-kids">{inner}</div></div>'


def htree(root: dict, legend: list | None = None) -> None:
    """ต้นไม้แนวนอน: ราก (ซ้าย) แตกเป็นกิ่งไปทางขวา
    root = {label, value, sub, color(คีย์สีธีมหรือรหัสสี), children:[...]}  legend = [(สีคีย์, คำอธิบาย)]"""
    c = current()
    leg = ""
    if legend:
        leg = '<div class="ht-legend">' + "".join(
            f'<span><i style="background:{c.get(k, k)}"></i>{_html.escape(t)}</span>' for k, t in legend) + "</div>"
    st.markdown(f'<div class="ht-wrap">{leg}{_htree_node(root)}</div>', unsafe_allow_html=True)


def sources(items: list, title: str = "ดูที่มาของตัวเลข") -> None:
    """แถวปุ่ม "ที่มา" ใต้การ์ด/ตาราง items = [(ข้อความปุ่ม, ชื่อหน้า)] หน้าที่ยังไม่มีไฟล์จะถูกข้าม"""
    pages = st.session_state.get("_pages", {})
    items = [(lab, p) for lab, p in items if pages.get(p) is not None]
    if not items:
        return
    with st.container(key=f"fdsrc_{abs(hash((title,) + tuple(items))) % 10**8}"):
        st.markdown(f'<div class="fd-src-t">🔎 {_html.escape(title)}</div>', unsafe_allow_html=True)
        cols = st.columns(min(len(items), 5))
        for i, (lab, p) in enumerate(items):
            with cols[i % len(cols)]:
                st.page_link(pages[p], label=lab, icon=":material/arrow_outward:", width="stretch")


# ---------------------------------------------------------------- การ์ดขั้นตอน
def step_card(col, n, title: str, text: str) -> None:
    col.markdown(f'<div class="fd-step"><span class="n">{n}</span><div class="t">{_html.escape(title)}</div>'
                 f'<div class="d">{text}</div></div>', unsafe_allow_html=True)


def main_point(text: str, meaning: str) -> None:
    """กล่องใจความหลักกลางหน้า (ใช้เมื่อหน้ามีหลายส่วน)"""
    st.markdown(f'<div class="fd-q"><div class="q">{text}</div><div class="a">{meaning}</div></div>',
                unsafe_allow_html=True)


def page(page_name: str) -> None:
    """บรรทัดแรกของทุกไฟล์ใน views/: ตั้งค่าหน้า + แถบเมนู"""
    setup(page_name)
    topbar(st.session_state.get("_pages", {}), page_name)
