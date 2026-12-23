"""ธีมเว็บ: สี โหมดสว่าง/มืด ฟอนต์ไทย แอนิเมชัน และธีมกราฟ Plotly

ดัดแปลงจากเว็บน้ำท่วมของทีม เปลี่ยนจานสี ตัดป้ายข้อมูลออก"""
from __future__ import annotations

from pathlib import Path

import streamlit as st

# ---------------------------------------------------------------- จานสี
# สีหลักเป็นส้มอิฐ (ภัยและความร้อน) บนพื้นกรมท่า แทนสีฟ้าของเว็บน้ำท่วม
# ชื่อคีย์ยังใช้ชุดเดิม (water = สีหลัก) เพื่อให้ CSS เดิมใช้ต่อได้ทั้งไฟล์
LIGHT = {
    "name": "light",
    "page": "#F7F4F0",
    "surface": "#FFFFFF",
    "surface2": "#FBF8F5",
    "text": "#1A2233",
    "muted": "#5A6272",
    "border": "rgba(26,34,51,0.14)",
    "deep": "#14213D",
    "deep2": "#1F3A5F",
    "water": "#C2410C",
    "on_water": "#FFFFFF",
    "water_soft": "#FDE8DA",
    "teal": "#0F6E56",
    "amber": "#8F5808",
    "danger": "#B3362F",
    "violet": "#534AB7",
    "grid": "rgba(26,34,51,0.10)",
    "shadow": "0 10px 28px rgba(20,33,61,0.10)",
    "wave_top": "#1F3A5F",
    "zebra": "rgba(26,34,51,0.035)",
}

DARK = {
    "name": "dark",
    "page": "#0B1220",
    "surface": "#141E2E",
    "surface2": "#1A2638",
    "text": "#EEF1F6",
    "muted": "#A9B4C6",
    "border": "rgba(238,241,246,0.16)",
    "deep": "#0A1424",
    "deep2": "#16263D",
    "water": "#F28C4E",
    "on_water": "#1A0D05",
    "water_soft": "#3A2416",
    "teal": "#43C3A2",
    "amber": "#E8AC55",
    "danger": "#F08A83",
    "violet": "#A79CF0",
    "grid": "rgba(238,241,246,0.12)",
    "shadow": "0 10px 28px rgba(0,0,0,0.38)",
    "wave_top": "#16263D",
    "zebra": "rgba(238,241,246,0.05)",
}

# สีประจำประเภทภัย ใช้เหมือนกันทุกกราฟและแผนที่ (โหมดสว่าง, โหมดมืด)
CATEGORY_COLORS = {
    "ไฟป่า": ("#C2410C", "#F28C4E"),
    "พายุรุนแรง": ("#1F5FA8", "#6AA8EC"),
    "ภูเขาไฟ": ("#8A1C1C", "#F07B7B"),
    "น้ำแข็งทะเลและทะเลสาบ": ("#2A8A9E", "#6FD0E0"),
    "น้ำท่วม": ("#0F6E56", "#43C3A2"),
    "ฝุ่นและหมอกควัน": ("#8F5808", "#E8AC55"),
    "แผ่นดินไหว": ("#534AB7", "#A79CF0"),
    "ดินถล่ม": ("#6B4F2A", "#C9A37A"),
    "ภัยแล้ง": ("#A3731A", "#E6C36B"),
    "หิมะ": ("#5B7083", "#B8C7D6"),
    "อุณหภูมิสุดขั้ว": ("#B3362F", "#F08A83"),
    "สีน้ำผิดปกติ": ("#3E7C3A", "#8FD08A"),
    "เหตุจากมนุษย์": ("#4A4A4A", "#BDBDBD"),
    "อื่น ๆ": ("#7A7A7A", "#AAAAAA"),
}

from .i18n import CAT_EN  # noqa: E402

CATEGORY_COLORS.update({CAT_EN[k]: v for k, v in list(CATEGORY_COLORS.items()) if k in CAT_EN})

# สัญลักษณ์การ์ดไฮไลต์ ความหมายเดียวทั้งเว็บ
MARKS = {
    "เด่น": ("▲", "water", "จุดเด่น"),
    "ระวัง": ("◆", "amber", "ข้อควรระวัง"),
    "ทำ": ("■", "teal", "ข้อเสนอที่ควรทำ"),
    "จำกัด": ("▼", "muted", "ข้อจำกัดของข้อมูล"),
}


def cat_color(name: str) -> str:
    pair = CATEGORY_COLORS.get(name, CATEGORY_COLORS["อื่น ๆ"])
    return pair[1] if current()["name"] == "dark" else pair[0]


def cat_color_map() -> dict:
    return {k: cat_color(k) for k in CATEGORY_COLORS}


def current() -> dict:
    """จานสีของโหมดที่เลือกอยู่"""
    return DARK if st.session_state.get("mode", "light") == "dark" else LIGHT


def toggle_mode() -> None:
    st.session_state["mode"] = "dark" if st.session_state.get("mode", "light") == "light" else "light"


# ---------------------------------------------------------------- CSS
_CSS_DIR = Path(__file__).resolve().parent


@st.cache_data(show_spinner=False)
def _read_css_cached(name: str, mtime: float) -> str:
    return (_CSS_DIR / name).read_text(encoding="utf-8")


def _read_css(name: str) -> str:
    """อ่านไฟล์ CSS โดยแคชตามเวลาแก้ไฟล์ แก้ CSS แล้วรีเฟรชหน้าก็เห็นผลทันที"""
    return _read_css_cached(name, (_CSS_DIR / name).stat().st_mtime)


def inject_css() -> None:
    """ฉีดตัวแปรสีของโหมดที่เลือก + สไตล์หลัก (style.css) + สไตล์โหมดมืด (style_dark.css)"""
    c = current()
    root = (
        ":root {"
        f" --page: {c['page']}; --surface: {c['surface']}; --surface2: {c['surface2']};"
        f" --text: {c['text']}; --muted: {c['muted']}; --border: {c['border']};"
        f" --deep: {c['deep']}; --deep2: {c['deep2']}; --water: {c['water']};"
        f" --water-soft: {c['water_soft']}; --teal: {c['teal']}; --amber: {c['amber']};"
        f" --danger: {c['danger']}; --violet: {c['violet']}; --shadow: {c['shadow']};"
        f" --zebra: {c['zebra']}; --on-water: {c['on_water']};"
        " }"
    )
    css = _read_css("style.css")
    if c["name"] == "dark":
        css += " " + _read_css("style_dark.css")
    st.markdown(
        "<style>@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Thai:wght@400;500;600;700&display=swap');"
        + root + css + "</style>",
        unsafe_allow_html=True,
    )


def wave_svg() -> str:
    """คลื่น 2 ชั้นท้ายแถบหัว และจุดลอยขึ้นเหมือนประกายไฟ"""
    c = current()
    # ตำแหน่งคงที่ ไม่สุ่ม หน้าจึงเหมือนเดิมทุกครั้งที่เปิด
    rain = "".join(
        f'<i style="left:{(i * 37) % 100}%;animation-duration:{1.1 + (i % 5) * .23:.2f}s;'
        f'animation-delay:{(i * .29) % 2:.2f}s"></i>' for i in range(26))
    bubs = "".join(
        f'<span class="fd-bub" style="left:{x}%;width:{s}px;height:{s}px;animation-duration:{d}s;animation-delay:{dl}s"></span>'
        for x, s, d, dl in [(8, 10, 6, 0), (22, 16, 8, 1.5), (47, 8, 5.5, 2.4), (63, 14, 7, .8), (81, 11, 6.5, 3.1), (92, 18, 9, 1.9)])
    path = ("M0 34 Q 90 8 180 34 T 360 34 T 540 34 T 720 34 T 900 34 "
            "T 1080 34 T 1260 34 T 1440 34 T 1620 34 T 1800 34 V 60 H 0 Z")
    return (
        f'<div class="fd-rain" aria-hidden="true">{rain}{bubs}</div>'
        f'<svg class="fd-wave back" viewBox="0 0 1800 60" preserveAspectRatio="none" aria-hidden="true">'
        f'<path d="{path}" fill="{c["wave_top"]}"/></svg>'
        f'<svg class="fd-wave front" viewBox="0 0 1800 60" preserveAspectRatio="none" aria-hidden="true">'
        f'<path d="{path}" fill="{c["page"]}"/></svg>'
    )


# ---------------------------------------------------------------- ธีมกราฟ
def plotly_layout(height: int = 360, **kw) -> dict:
    """ค่าหน้าตากราฟที่ใช้เหมือนกันทั้งเว็บ"""
    c = current()
    base = dict(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="IBM Plex Sans Thai, Noto Sans Thai, sans-serif", size=14.5, color=c["text"]),
        margin=dict(l=10, r=10, t=10, b=10),
        xaxis=dict(gridcolor=c["grid"], zerolinecolor=c["grid"], linecolor=c["grid"],
                   tickfont=dict(color=c["text"]), title_font=dict(color=c["text"])),
        yaxis=dict(gridcolor=c["grid"], zerolinecolor=c["grid"], linecolor=c["grid"],
                   tickfont=dict(color=c["text"]), title_font=dict(color=c["text"])),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, font=dict(size=14, color=c["text"]), title_font=dict(color=c["text"])),
        hoverlabel=dict(font_family="IBM Plex Sans Thai, sans-serif", font_size=14.5),
        colorway=[c["water"], c["teal"], c["amber"], c["violet"], c["danger"], c["deep2"]],
    )
    base.update(kw)
    return base
