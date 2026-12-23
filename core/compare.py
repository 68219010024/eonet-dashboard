"""เทียบขนาดกับสิ่งที่คนรู้จัก: กรุงเทพฯ และประเทศไทย (ตัวเลขอ้างอิงจากข้อมูลสาธารณะ ปัดแล้ว ใช้ให้เห็นภาพ ไม่ใช่การวัดทางการ)"""
from __future__ import annotations

from .i18n import T

BANGKOK_KM2 = 1569.0        # กรุงเทพมหานคร ราว 1,569 ตร.กม.
THAILAND_KM2 = 513120.0     # ประเทศไทย ราว 513,120 ตร.กม.
THAILAND_LEN_KM = 1650.0    # ความยาวเหนือ-ใต้ของประเทศไทย ราว 1,650 กม.
NOTE = ("ตัวเทียบ: กรุงเทพฯ ≈ 1,569 ตร.กม. ประเทศไทย ≈ 513,120 ตร.กม. ยาวเหนือ-ใต้ ≈ 1,650 กม. (ค่าประมาณจากข้อมูลสาธารณะ ใช้ให้เห็นภาพ)",
        "Yardsticks: Bangkok ≈ 1,569 km², Thailand ≈ 513,120 km², about 1,650 km north to south (approximate public figures, for intuition only)")


def area_phrase(km2) -> str:
    """ "ราว 35% ของกรุงเทพฯ" / "ราว 2.4 เท่าของกรุงเทพฯ" / "ราว 42% ของประเทศไทย" """
    if km2 is None or km2 != km2 or km2 <= 0:
        return "-"
    if km2 < BANGKOK_KM2 * 0.95:
        return T(f"ราว {km2 / BANGKOK_KM2:.0%} ของกรุงเทพฯ", f"about {km2 / BANGKOK_KM2:.0%} of Bangkok")
    if km2 < THAILAND_KM2 * 0.02:
        return T(f"ราว {km2 / BANGKOK_KM2:.1f} เท่าของกรุงเทพฯ", f"about {km2 / BANGKOK_KM2:.1f}× Bangkok")
    r = km2 / THAILAND_KM2
    return T(f"ราว {r:.0%} ของประเทศไทย" if r < 1.5 else f"ราว {r:.1f} เท่าของประเทศไทย",
             f"about {r:.0%} of Thailand" if r < 1.5 else f"about {r:.1f}× Thailand")


def hectare_phrase(ha) -> str:
    return area_phrase(ha / 100.0)      # 100 เฮกตาร์ = 1 ตร.กม.


def length_phrase(km) -> str:
    """ "ยาวราว 1.2 เท่าของประเทศไทย (เหนือ-ใต้)" """
    if km is None or km != km or km <= 0:
        return "-"
    r = km / THAILAND_LEN_KM
    return T(f"ยาวราว {r:.1f} เท่าของความยาวประเทศไทย", f"about {r:.1f}× the length of Thailand")


def note() -> str:
    return T(*NOTE)
