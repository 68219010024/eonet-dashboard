"""การคำนวณสำหรับหัวข้อเฉพาะประเภท: พายุเร่งกำลัง ฯลฯ (ใช้ตารางสะอาดเท่านั้น)"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .clean import BANGKOK, haversine_km

RI_KTS = 30        # เกณฑ์ที่ศูนย์พายุใช้: ลมแรงขึ้นอย่างน้อย 30 นอตใน 24 ชั่วโมง เรียกว่าเร่งกำลังเร็ว
RI_HOURS = 24
RI_TOL_HOURS = 3   # จุดอ้างอิง 24 ชม. ก่อนหน้า คลาดเคลื่อนได้ไม่เกินนี้ ถ้าไม่มีจุดใกล้พอ ไม่คำนวณ (ไม่เดา)


def rapid_intensification(points: pd.DataFrame) -> pd.DataFrame:
    """ต่อพายุ 1 ลูก 1 แถว: ลมสูงสุด ลมที่เพิ่มมากสุดใน 24 ชม. เวลาที่เกิด เข้าใกล้กรุงเทพฯ ที่สุด

    ใช้เฉพาะจุดที่มีค่าลมหน่วยนอต (ค่าว่างไม่เติม 0) เทียบกับจุดเมื่อ 24 ชม. ก่อน
    ถ้าพายุมีจุดห่างเกิน 3 ชม. จากเวลาอ้างอิง จะไม่นับจุดนั้น"""
    cols = ["id", "title", "wind_max", "n_wind", "rise_24h", "rise_at", "is_ri", "min_bkk_km"]
    p = points[(points["category"] == "severeStorms") & (points["magnitude_unit"] == "kts")
               & points["magnitude"].notna()].sort_values(["id", "date"])
    if p.empty:
        return pd.DataFrame(columns=cols)
    rows = []
    for sid, g in p.groupby("id"):
        g = g.reset_index(drop=True)
        t = g["date"].dt.tz_convert("UTC").dt.tz_localize(None).to_numpy("datetime64[s]").astype("int64") / 3600.0
        w = g["magnitude"].to_numpy(float)
        best, best_at = np.nan, pd.NaT
        for i in range(len(g)):
            j = int(np.argmin(np.abs(t - (t[i] - RI_HOURS))))
            if t[i] - t[j] < RI_HOURS - RI_TOL_HOURS or abs(t[i] - t[j] - RI_HOURS) > RI_TOL_HOURS:
                continue
            d = w[i] - w[j]
            if np.isnan(best) or d > best:
                best, best_at = d, g.at[i, "date"]
        km = float(np.nanmin(haversine_km(BANGKOK[0], BANGKOK[1], g["lat"].to_numpy(float), g["lon"].to_numpy(float))))
        rows.append({"id": sid, "title": g["title"].iloc[0], "wind_max": float(w.max()), "n_wind": len(g),
                     "rise_24h": best, "rise_at": best_at, "is_ri": bool(best >= RI_KTS) if not np.isnan(best) else False,
                     "min_bkk_km": round(km)})
    return pd.DataFrame(rows, columns=cols).sort_values("rise_24h", ascending=False, na_position="last").reset_index(drop=True)


# ---------------------------------------------------------------- ภัยซ้อนภัย
PAIR_KM = 500
PAIR_DAYS = 7


def storm_flood_pairs(points: pd.DataFrame, events: pd.DataFrame, km: float = PAIR_KM, days: float = PAIR_DAYS) -> pd.DataFrame:
    """คู่ พายุ-น้ำท่วม ที่เกิดใกล้กัน: จุดกึ่งกลางน้ำท่วมอยู่ห่างจุดใดจุดหนึ่งของเส้นทางพายุไม่เกิน km
    และเวลาของจุดพายุนั้นห่างจากวันเริ่มน้ำท่วมไม่เกิน days วัน คืนคู่ที่ใกล้ที่สุดของแต่ละคู่ ใช้ดูความบังเอิญ ไม่ได้บอกว่าพายุเป็นสาเหตุ"""
    cols = ["storm", "flood", "storm_id", "flood_id", "km", "days", "storm_cat_wind"]
    sp = points[(points["category"] == "severeStorms")]
    fl = events[events["category"] == "floods"]
    if sp.empty or fl.empty:
        return pd.DataFrame(columns=cols)
    s_lat, s_lon = sp["lat"].to_numpy(float), sp["lon"].to_numpy(float)
    s_t = sp["date"].dt.tz_convert("UTC").dt.tz_localize(None).to_numpy("datetime64[s]").astype("int64") / 86400.0
    rows = []
    for _, f in fl.iterrows():
        ft = f["first_date"].tz_convert("UTC").tz_localize(None).to_datetime64().astype("datetime64[s]").astype("int64") / 86400.0
        dt = np.abs(s_t - ft)
        d = haversine_km(f["lat"], f["lon"], s_lat, s_lon)
        ok = (dt <= days) & (d <= km)
        if not ok.any():
            continue
        i = np.where(ok)[0][np.argmin(d[ok])]
        rows.append({"storm": sp["title"].iloc[i], "flood": f["title"], "storm_id": sp["id"].iloc[i], "flood_id": f["id"],
                     "km": round(float(d[i])), "days": round(float(dt[i]), 1),
                     "storm_cat_wind": sp["magnitude"].iloc[i]})
    return pd.DataFrame(rows, columns=cols).sort_values("km").reset_index(drop=True)


# ---------------------------------------------------------------- คุณภาพรายหน่วยงาน
def quality_by_source(raw: pd.DataFrame, deleted: pd.DataFrame, set_aside: pd.DataFrame, swapped_rows: pd.Series) -> pd.DataFrame:
    """ต่อหน่วยงานหลัก (แหล่งแรกของแต่ละเหตุการณ์) 1 แถว: แถวดิบ ลบ แยกออก พิกัดสลับ และสัดส่วนค่าขนาดว่าง
    ใช้ตารางดิบและบันทึกการล้าง ไม่เกี่ยวกับตารางสะอาดที่ใช้วิเคราะห์"""
    r = raw.copy()
    r["src"] = r["sources"].fillna("ไม่ระบุ").str.split("|").str[0]
    r["deleted"] = r["row_no"].isin(set(deleted["row_no"]))
    r["aside"] = r["row_no"].isin(set(set_aside["row_no"]))
    r["swapped"] = r["row_no"].isin(set(swapped_rows))
    r["no_mag"] = r["magnitudeValue"].isna()
    g = r.groupby("src").agg(rows=("row_no", "size"), events=("id", "nunique"), deleted=("deleted", "sum"),
                             aside=("aside", "sum"), swapped=("swapped", "sum"), no_mag=("no_mag", "mean")).reset_index()
    g["no_mag"] = (g["no_mag"] * 100).round(1)
    return g.sort_values("rows", ascending=False).reset_index(drop=True)
