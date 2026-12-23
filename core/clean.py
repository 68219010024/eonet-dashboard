"""ขั้นตอนล้างข้อมูล NASA EONET 18 ขั้น

ไฟล์นี้ใช้ร่วมกันระหว่างโน้ตบุ๊ก (notebooks/01_clean_eonet.ipynb) และเว็บ
โน้ตบุ๊กใช้ทดลองและอธิบายทีละขั้น ส่วนเว็บเรียกฟังก์ชัน run() ทุกครั้งที่ดึงข้อมูลสด
ตัวเลขทั้งสองฝั่งจึงมาจากโค้ดชุดเดียวกัน

หลักของทีม
- ตารางสะอาดมีแต่แถวที่ผ่านทุกขั้น หน้าวิเคราะห์ใช้ตารางนี้อย่างเดียว
- แถวที่ "ลบ" คือแถวที่ใช้ไม่ได้แน่นอน (ไม่มีพิกัด ซ้ำ ฯลฯ)
- แถวที่ "แยกออก" คือแถวที่น่าสงสัย ไม่ลบทิ้ง แต่ย้ายไปไว้อีกตาราง ไม่ปนกับข้อมูลสะอาด
- ค่าว่างไม่ใช่ 0 จึงไม่เติม 0 ให้ค่าที่ไม่มี
"""
from __future__ import annotations

import difflib
import json
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

TZ_TH = "Asia/Bangkok"
BANGKOK = (13.7563, 100.5018)  # (lat, lon)
SEA_BBOX = {"lon_min": 90.0, "lon_max": 145.0, "lat_min": -12.0, "lat_max": 30.0}

CATEGORY_TH = {
    "drought": "ภัยแล้ง", "dustHaze": "ฝุ่นและหมอกควัน", "earthquakes": "แผ่นดินไหว",
    "floods": "น้ำท่วม", "landslides": "ดินถล่ม", "manmade": "เหตุจากมนุษย์",
    "seaLakeIce": "น้ำแข็งทะเลและทะเลสาบ", "severeStorms": "พายุรุนแรง", "snow": "หิมะ",
    "tempExtremes": "อุณหภูมิสุดขั้ว", "volcanoes": "ภูเขาไฟ", "waterColor": "สีน้ำผิดปกติ",
    "wildfires": "ไฟป่า",
}
OTHER_TH = "อื่น ๆ"

# เกณฑ์ค่าผิดปกติ (ขั้น 14) อิงจากสถิติโลก ไม่ใช่ค่าทางสถิติของข้อมูลรอบนี้
MAX_STORM_KTS = 200        # พายุที่แรงที่สุดที่เคยวัดได้ประมาณ 185 นอต
MAX_FIRE_ACRES = 10_000_000  # ไฟป่าครั้งเดียวที่ใหญ่ที่สุดในโลกยังต่ำกว่านี้มาก
# เกณฑ์เหตุการณ์ซ้ำคนละรหัส (ขั้น 11)
DUP_EVENT_KM = 25
DUP_EVENT_HOURS = 24
DUP_EVENT_TITLE = 0.6

# ค่าเกณฑ์ทั้งหมดรวมไว้ที่เดียว หน้า "ห้องทดลองเกณฑ์" ส่งค่าอื่นเข้า run(params=...) เพื่อลองดูผลได้
DEFAULT_PARAMS = {"max_storm_kts": MAX_STORM_KTS, "max_fire_acres": MAX_FIRE_ACRES,
                  "dup_km": DUP_EVENT_KM, "dup_hours": DUP_EVENT_HOURS, "dup_title": DUP_EVENT_TITLE}

HA_PER_ACRE = 0.404686   # 1 เอเคอร์ = 0.404686 เฮกตาร์
ACRES_PER_HA = 2.47105
AREA_UNITS = {"hectare": 1.0, "acres": HA_PER_ACRE}   # หน่วยพื้นที่ไฟป่าที่ NASA ส่งมา แปลงเป็นเฮกตาร์

RAW_COLUMNS = ["row_no", "id", "title", "description", "closed", "categories", "sources",
               "date", "type", "coordinates", "magnitudeValue", "magnitudeUnit"]


@dataclass
class Result:
    fetched_at: pd.Timestamp
    n_events_api: int
    example_event: dict | None
    raw: pd.DataFrame                 # ตารางดิบหลังกาง JSON (ขั้น 3)
    points: pd.DataFrame              # ตารางสะอาด 1 แถวต่อ 1 จุดเวลา
    events: pd.DataFrame              # ตารางสะอาด 1 แถวต่อ 1 เหตุการณ์
    log: list = field(default_factory=list)        # บันทึกทุกขั้น
    deleted: pd.DataFrame = None      # แถวที่ลบ พร้อมขั้นและเหตุผล
    set_aside: pd.DataFrame = None    # แถวที่แยกออก พร้อมขั้นและเหตุผล
    missing: pd.DataFrame = None      # ค่าว่างรายคอลัมน์ของตารางดิบ (ขั้น 4)
    structure: dict = None            # โครงสร้าง JSON (ขั้น 2)
    examples: dict = field(default_factory=dict)   # ตัวอย่างแถวซ้ำ ฯลฯ ต่อขั้น
    checks: pd.DataFrame = None       # ผลตรวจขั้น 18

    def log_df(self) -> pd.DataFrame:
        return pd.DataFrame(self.log)


# ---------------------------------------------------------------------------
# ตัวช่วย
# ---------------------------------------------------------------------------
def haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dphi = p2 - p1
    dl = np.radians(np.asarray(lon2, dtype=float) - np.asarray(lon1, dtype=float))
    a = np.sin(dphi / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * r * np.arcsin(np.sqrt(a))


def _parse_point(coord_text, gtype):
    """คืน (lon, lat) ถ้าเป็น Polygon ใช้จุดกึ่งกลางของขอบนอก"""
    try:
        c = json.loads(coord_text)
        if gtype == "Point":
            return float(c[0]), float(c[1])
        if gtype == "Polygon":
            ring = np.asarray(c[0], dtype=float)
            if len(ring) > 1 and np.allclose(ring[0], ring[-1]):
                ring = ring[:-1]   # จุดสุดท้ายซ้ำกับจุดแรก ไม่นับซ้ำ
            return float(ring[:, 0].mean()), float(ring[:, 1].mean())
    except (TypeError, ValueError, IndexError, KeyError):
        pass
    return np.nan, np.nan


def polygon_area_km2(coord_text, swapped: bool = False) -> float:
    """พื้นที่ของ Polygon (ตร.กม.) จากขอบนอก ใช้การฉายแบบ equirectangular รอบจุดกึ่งกลางแล้วสูตรรองเท้า
    แม่นพอสำหรับพื้นที่ระดับน้ำท่วม (ไม่กี่พันตร.กม.) ไม่ใช่การวัดทางภูมิศาสตร์ที่ละเอียด"""
    try:
        ring = np.asarray(json.loads(coord_text)[0], dtype=float)
        if swapped:
            ring = ring[:, ::-1]
        if len(ring) < 4:
            return np.nan
        lon, lat = ring[:, 0], ring[:, 1]
        r = 6371.0
        x = np.radians(lon - lon.mean()) * np.cos(np.radians(lat.mean())) * r
        y = np.radians(lat - lat.mean()) * r
        return float(abs(np.sum(x[:-1] * y[1:] - x[1:] * y[:-1])) / 2)
    except (TypeError, ValueError, IndexError, KeyError):
        return np.nan


def _title_key(s) -> str:
    return " ".join(str(s or "").lower().split())


# ---------------------------------------------------------------------------
# ขั้น 2-3: สำรวจโครงสร้างและกาง JSON
# ---------------------------------------------------------------------------
def explore_structure(data: dict) -> dict:
    evs = data.get("events") or []
    n_geom = [len(e.get("geometry") or []) for e in evs]
    types = pd.Series([g.get("type") for e in evs for g in (e.get("geometry") or [])]).value_counts()
    return {
        "top_keys": list(data.keys()),
        "event_keys": sorted({k for e in evs for k in e.keys()}),
        "geometry_keys": sorted({k for e in evs for g in (e.get("geometry") or []) for k in g.keys()}),
        "n_events": len(evs),
        "n_geometry": int(sum(n_geom)),
        "geom_per_event_max": int(max(n_geom)) if n_geom else 0,
        "events_no_geometry": int(sum(1 for n in n_geom if n == 0)),
        "geometry_types": types.to_dict(),
    }


def flatten(data: dict) -> pd.DataFrame:
    """1 แถว = 1 จุดเวลา (geometry) เก็บค่าตามที่ API ส่งมา วันที่และพิกัดยังเป็นข้อความ"""
    rows = []
    for ev in data.get("events") or []:
        cats = ev.get("categories") or []
        srcs = ev.get("sources") or []
        base = {
            "id": ev.get("id"), "title": ev.get("title"), "description": ev.get("description"),
            "closed": ev.get("closed"),
            "categories": "|".join(str(c.get("id", "")) for c in cats) or None,
            "sources": "|".join(str(s.get("id", "")) for s in srcs) or None,
        }
        geoms = ev.get("geometry") or []
        if not geoms:
            rows.append({**base, "date": None, "type": None, "coordinates": None,
                         "magnitudeValue": None, "magnitudeUnit": None})
        for g in geoms:
            coords = g.get("coordinates")
            rows.append({**base, "date": g.get("date"), "type": g.get("type"),
                         "coordinates": json.dumps(coords) if coords is not None else None,
                         "magnitudeValue": g.get("magnitudeValue"), "magnitudeUnit": g.get("magnitudeUnit")})
    df = pd.DataFrame(rows, columns=RAW_COLUMNS[1:])
    df.insert(0, "row_no", np.arange(1, len(df) + 1))
    return df


def missing_table(df: pd.DataFrame) -> pd.DataFrame:
    n = len(df)
    m = df.isna().sum()
    return pd.DataFrame({
        "คอลัมน์": m.index,
        "ชนิดข้อมูล": df.dtypes.astype(str).values,
        "ค่าว่าง (แถว)": m.values,
        "ค่าว่าง (%)": (m.values / n * 100).round(1) if n else 0.0,
    })


# ---------------------------------------------------------------------------
# ตัวรันหลัก
# ---------------------------------------------------------------------------
class _Run:
    def __init__(self, raw: pd.DataFrame):
        self.raw = raw
        self.log: list[dict] = []
        self.deleted: list[pd.DataFrame] = []
        self.aside: list[pd.DataFrame] = []
        self.examples: dict = {}

    def record(self, no, name, what, cols, before, after, *, deleted=0, aside=0, changed=0,
               result="", why=""):
        self.log.append({
            "ขั้น": no, "ชื่อขั้น": name, "ทำอะไร": what, "คอลัมน์ที่ใช้": cols,
            "แถวก่อน": int(before), "แถวหลัง": int(after), "ลบ": int(deleted),
            "แยกออก": int(aside), "แก้ค่า": int(changed), "ผลรอบนี้": result, "เหตุผล": why,
        })

    def drop(self, df, mask, no, reason, kind="ลบ"):
        """ตัดแถวตาม mask ออกจาก df แล้วเก็บไว้ในรายการลบหรือแยกออก พร้อมขั้นและเหตุผล"""
        gone = df.loc[mask, ["row_no"]].copy()
        if isinstance(reason, pd.Series):
            gone["เหตุผล"] = reason[mask].values
        else:
            gone["เหตุผล"] = reason
        gone.insert(0, "ขั้น", no)
        (self.deleted if kind == "ลบ" else self.aside).append(gone)
        return df.loc[~mask].copy(), int(mask.sum())

    def gather(self, parts):
        if not parts:
            return pd.DataFrame(columns=["ขั้น", "เหตุผล"] + RAW_COLUMNS)
        g = pd.concat(parts, ignore_index=True)
        return g.merge(self.raw, on="row_no", how="left")[["ขั้น", "เหตุผล"] + RAW_COLUMNS]


def run(data: dict, fetched_at: pd.Timestamp | None = None, params: dict | None = None) -> Result:
    """ล้างข้อมูลครบ 18 ขั้น คืนค่า Result  params = เกณฑ์ที่ต้องการเปลี่ยน (ไม่ใส่ = ค่าของทีม)"""
    P = {**DEFAULT_PARAMS, **(params or {})}
    MAX_STORM_KTS, MAX_FIRE_ACRES = P["max_storm_kts"], P["max_fire_acres"]
    DUP_EVENT_KM, DUP_EVENT_HOURS, DUP_EVENT_TITLE = P["dup_km"], P["dup_hours"], P["dup_title"]
    now = (fetched_at or pd.Timestamp.now(tz="UTC")).tz_convert(TZ_TH)
    evs = data.get("events") or []

    # ขั้น 1 ------------------------------------------------------------------
    structure = explore_structure(data)
    raw = flatten(data)
    R = _Run(raw)
    R.record(1, "ดึงข้อมูลจาก API", "เรียก GET /api/v3/events แล้วเก็บ JSON ดิบไว้ทั้งก้อน",
             "-", 0, len(evs), result=f"ได้ {len(evs):,} เหตุการณ์",
             why="เก็บของดิบไว้ก่อนแก้ จะได้ย้อนตรวจได้ทุกขั้น")

    # ขั้น 2 ------------------------------------------------------------------
    R.record(2, "สำรวจโครงสร้าง JSON", "นับชั้นข้อมูล คีย์ และจำนวนจุดเวลาต่อเหตุการณ์",
             "events, geometry", len(evs), len(evs),
             result=(f"{structure['n_events']:,} เหตุการณ์ มี {structure['n_geometry']:,} จุดเวลา "
                     f"(มากสุด {structure['geom_per_event_max']} จุดต่อเหตุการณ์) "
                     f"ไม่มีจุดเลย {structure['events_no_geometry']} เหตุการณ์"),
             why="ต้องรู้ว่าข้อมูลซ้อนกันอย่างไร ก่อนตัดสินใจว่าจะทำตารางแบบไหน")

    # ขั้น 3 ------------------------------------------------------------------
    R.record(3, "กาง JSON เป็นตาราง", "แตกเหตุการณ์ออกเป็น 1 แถวต่อ 1 จุดเวลา ใส่เลขแถวดิบ (row_no) ทุกแถว",
             "ทุกคอลัมน์", len(evs), len(raw),
             result=f"จาก {len(evs):,} เหตุการณ์ เป็น {len(raw):,} แถว",
             why="พายุ 1 ลูกมีหลายตำแหน่งตามเวลา ถ้าเก็บแค่จุดเดียวจะเสียเส้นทาง เลขแถวดิบใช้ตามรอยว่าแถวไหนถูกลบ")

    # ขั้น 4 ------------------------------------------------------------------
    miss = missing_table(raw)
    worst = miss.sort_values("ค่าว่าง (%)", ascending=False).head(3)
    R.record(4, "ตรวจชนิดข้อมูลและค่าว่าง", "นับค่าว่างและดูชนิดข้อมูลทุกคอลัมน์ ยังไม่แก้อะไร",
             "ทุกคอลัมน์", len(raw), len(raw),
             result="ว่างมากสุด: " + ", ".join(f"{r['คอลัมน์']} {r['ค่าว่าง (%)']:.0f}%" for _, r in worst.iterrows()),
             why="วันที่และพิกัดเป็นข้อความ คำนวณไม่ได้ และบางคอลัมน์ว่างเกือบทั้งหมด")

    df = raw.copy()

    # ขั้น 5 ------------------------------------------------------------------
    n0 = len(df)
    no_date, no_coord = df["date"].isna(), df["coordinates"].isna()
    reason = pd.Series(np.where(no_date & no_coord, "ไม่มีทั้งวันที่และพิกัด",
                                np.where(no_date, "ไม่มีวันที่", "ไม่มีพิกัด")), index=df.index)
    df, k = R.drop(df, no_date | no_coord, 5, reason)
    R.record(5, "ลบแถวที่ไม่มีวันที่หรือพิกัด", "ลบแถวที่ date หรือ coordinates ว่าง",
             "date, coordinates", n0, len(df), deleted=k,
             result=f"ลบ {k:,} แถว" if k else "ไม่พบแถวแบบนี้",
             why="ไม่มีตำแหน่งวางบนแผนที่ไม่ได้ ไม่มีวันที่นับตามเวลาไม่ได้")

    # ขั้น 6 ------------------------------------------------------------------
    n0 = len(df)
    pts = [_parse_point(c, t) for c, t in zip(df["coordinates"], df["type"])]
    df["lon"] = [p[0] for p in pts]
    df["lat"] = [p[1] for p in pts]
    n_poly = int((df["type"] == "Polygon").sum())
    df["is_polygon"] = df["type"] == "Polygon"
    # NASA ส่งพื้นที่น้ำท่วมบางรายการมาเป็น [lat, lon] (สลับกับรายการอื่น) ถ้า lat หลุดช่วง
    # แต่สลับแล้วอยู่ในช่วงพอดี ให้สลับกลับ ไม่ลบทิ้ง
    swap = (df["is_polygon"] & ~df["lat"].between(-90, 90) & df["lat"].between(-180, 180)
            & df["lon"].between(-90, 90))
    n_swap = int(swap.sum())
    df["area_km2"] = [polygon_area_km2(c, sw) if t == "Polygon" else np.nan
                      for c, t, sw in zip(df["coordinates"], df["type"], swap)]
    n_area = int(df["area_km2"].notna().sum())
    if n_swap:
        R.examples[6] = df.loc[swap, ["row_no", "id", "title", "coordinates"]].assign(
            coordinates=lambda t: t["coordinates"].str.slice(0, 60))
        df.loc[swap, ["lon", "lat"]] = df.loc[swap, ["lat", "lon"]].values
    R.record(6, "แปลงพิกัดเป็นตัวเลข",
             "อ่านข้อความ JSON ของพิกัด แยกเป็น lon และ lat ถ้าเป็นพื้นที่ (Polygon) ใช้จุดกึ่งกลาง "
             "ถ้าพื้นที่ใดส่งมาเป็น [lat, lon] (lat หลุดช่วงแต่สลับแล้วอยู่ในช่วง) สลับกลับให้ถูก",
             "coordinates, type", n0, len(df), changed=len(df),
             result=(f"แปลง {len(df):,} แถว ในนั้นเป็นพื้นที่ {n_poly:,} แถว"
                     + (f" สลับ lat/lon ที่ NASA ส่งมากลับด้าน {n_swap} แถว" if n_swap else "")
                     + (f" คำนวณพื้นที่ (ตร.กม.) ของพื้นที่ {n_area:,} แถว" if n_area else "")),
             why="ต้องเป็นตัวเลขจึงวาดแผนที่และคำนวณระยะทางได้ ทุกแถวต้องมี 1 จุด "
                 "และพิกัดที่แค่สลับด้านไม่ควรถูกลบทิ้งเพราะเป็นเหตุการณ์จริง")

    # ขั้น 7 ------------------------------------------------------------------
    n0 = len(df)
    bad_parse = df["lon"].isna() | df["lat"].isna()
    out_range = ~bad_parse & ~(df["lat"].between(-90, 90) & df["lon"].between(-180, 180))
    reason = pd.Series(np.where(bad_parse, "อ่านพิกัดไม่ได้", "พิกัดอยู่นอกช่วงที่เป็นไปได้"), index=df.index)
    df, k = R.drop(df, bad_parse | out_range, 7, reason)
    R.record(7, "ลบพิกัดที่เป็นไปไม่ได้", "ลบแถวที่อ่านพิกัดไม่ได้ หรือ lat ไม่อยู่ใน -90 ถึง 90 หรือ lon ไม่อยู่ใน -180 ถึง 180",
             "lon, lat", n0, len(df), deleted=k,
             result=(f"ลบ {k:,} แถว (อ่านไม่ได้ {int(bad_parse.sum())} อยู่นอกช่วง {int(out_range.sum())})"
                     if k else "ไม่พบแถวแบบนี้"),
             why="พิกัดนอกช่วงไม่มีอยู่จริงบนโลก ถ้าเก็บไว้จะวาดผิดที่และคำนวณระยะทางผิด")

    # ขั้น 8 ------------------------------------------------------------------
    n0 = len(df)
    parsed = pd.to_datetime(df["date"], utc=True, errors="coerce")
    bad = parsed.isna()
    df["date_th"] = parsed.dt.tz_convert(TZ_TH)
    df, k = R.drop(df, bad, 8, "อ่านวันที่ไม่ได้")
    R.record(8, "แปลงวันที่เป็นเวลาไทย", "แปลงข้อความวันที่ UTC เป็นวันเวลา แล้วบวก 7 ชั่วโมงเป็นเวลาไทย",
             "date", n0, len(df), deleted=k, changed=len(df),
             result=f"แปลง {len(df):,} แถว" + (f" ลบ {k} แถวที่อ่านวันที่ไม่ได้" if k else ""),
             why="ข้อความเรียงตามเวลาไม่ได้ และเหตุที่เกิดหลัง 17:00 น. UTC เป็นวันถัดไปของไทย ถ้าไม่แปลงจะนับวันผิด")

    # ขั้น 9 ------------------------------------------------------------------
    n0 = len(df)
    all_cols = [c for c in RAW_COLUMNS if c != "row_no"]
    dmask = df.duplicated(subset=all_cols, keep="first")
    if dmask.any():
        keys = df.loc[dmask, all_cols].drop_duplicates().head(3)
        ex = df.merge(keys, on=all_cols)[["row_no"] + all_cols]
        R.examples[9] = ex
    df, k = R.drop(df, dmask, 9, "ซ้ำกับแถวก่อนหน้าทุกคอลัมน์")
    R.record(9, "ลบแถวที่ซ้ำกันทุกคอลัมน์", "หาแถวที่ค่าเหมือนกันทุกคอลัมน์ เก็บแถวแรกไว้ ลบแถวที่ตามมา",
             "ทุกคอลัมน์ ยกเว้น row_no", n0, len(df), deleted=k,
             result=f"ลบ {k:,} แถว" if k else "ไม่พบแถวซ้ำแบบนี้",
             why="แถวซ้ำทำให้นับจุดเกินจริง และเส้นทางพายุมีจุดทับกัน")

    # ขั้น 10 -----------------------------------------------------------------
    n0 = len(df)
    key = ["id", "date_th", "lon", "lat"]
    df["_has_mag"] = df["magnitudeValue"].notna()
    df = df.sort_values(["_has_mag", "row_no"], ascending=[False, True])
    dmask = df.duplicated(subset=key, keep="first")
    diff_note = ""
    if dmask.any():
        dup_all = df[df.duplicated(subset=key, keep=False)].sort_values(key + ["row_no"])
        R.examples[10] = dup_all.head(6)[["row_no", "id", "title", "date", "coordinates", "magnitudeValue", "magnitudeUnit"]]
        differ = []
        for c in ["magnitudeValue", "magnitudeUnit", "title", "sources", "closed"]:
            g = dup_all.groupby(key, dropna=False)[c].nunique(dropna=False)
            if (g > 1).any():
                differ.append(c)
        diff_note = (" ต่างกันที่ " + ", ".join(differ)) if differ else ""
    df, k = R.drop(df, dmask, 10, "รหัส เวลา และพิกัดซ้ำกับอีกแถว" + diff_note)
    df = df.drop(columns="_has_mag").sort_values("row_no")
    R.record(10, "ลบแถวที่ซ้ำกันที่ รหัส เวลา พิกัด",
             "หาแถวที่เป็นเหตุการณ์เดียวกัน เวลาเดียวกัน ตำแหน่งเดียวกัน แม้คอลัมน์อื่นต่างกัน เก็บแถวที่มีค่าขนาดไว้",
             "id, date, lon, lat", n0, len(df), deleted=k,
             result=(f"ลบ {k:,} แถว{diff_note}" if k else "ไม่พบแถวซ้ำแบบนี้"),
             why="จุดเดียวกันถูกส่งมา 2 ครั้ง ถ้าเก็บไว้ทั้งคู่จะนับซ้ำ เลือกเก็บแถวที่ข้อมูลครบกว่า")

    # ขั้น 11 -----------------------------------------------------------------
    n0 = len(df)
    cat0 = df["categories"].fillna("").str.split("|").str[0]
    firsts = (df.assign(_cat=cat0).sort_values("date_th").groupby("id")
              .agg(cat=("_cat", "first"), t=("date_th", "first"), lat=("lat", "first"),
                   lon=("lon", "first"), title=("title", "first"), src=("sources", "first"),
                   n=("row_no", "size")).reset_index())
    pairs = []
    for cat, g in firsts.groupby("cat"):
        g = g.sort_values("t").reset_index(drop=True)
        tt = g["t"].dt.tz_convert("UTC").dt.tz_localize(None).values.astype("datetime64[s]").astype("int64") / 3600.0
        lat, lon = g["lat"].to_numpy(float), g["lon"].to_numpy(float)
        for i in range(len(g)):
            hi = np.searchsorted(tt, tt[i] + DUP_EVENT_HOURS, side="right")
            if hi <= i + 1:
                continue
            j = np.arange(i + 1, hi)
            km = haversine_km(lat[i], lon[i], lat[j], lon[j])
            for jj, k_ in zip(j[km <= DUP_EVENT_KM], km[km <= DUP_EVENT_KM]):
                # หน่วยงานเดียวกันไม่ส่งเหตุการณ์เดียวกันซ้ำคนละรหัส ชื่อแม่แบบอย่าง
                # "Wildfire in Brazil 1032111" จึงไม่ใช่หลักฐานว่าซ้ำ เทียบเฉพาะต่างหน่วยงาน
                if g.at[i, "src"] == g.at[jj, "src"]:
                    continue
                sim = difflib.SequenceMatcher(None, _title_key(g.at[i, "title"]),
                                              _title_key(g.at[jj, "title"])).ratio()
                if sim >= DUP_EVENT_TITLE:
                    a_, b_ = g.loc[i], g.loc[jj]
                    keep, drop_ = (a_, b_) if a_["n"] >= b_["n"] else (b_, a_)
                    pairs.append({"รหัสที่เก็บ": keep["id"], "รหัสที่แยกออก": drop_["id"],
                                  "ชื่อที่เก็บ": keep["title"], "ชื่อที่แยกออก": drop_["title"],
                                  "ห่างกัน (กม.)": round(float(k_), 1),
                                  "เวลาห่าง (ชม.)": round(float(tt[jj] - tt[i]), 1),
                                  "ชื่อคล้ายกัน (%)": round(sim * 100)})
    pair_df = pd.DataFrame(pairs).drop_duplicates(subset="รหัสที่แยกออก") if pairs else pd.DataFrame()
    if len(pair_df):
        R.examples[11] = pair_df
        to_aside = set(pair_df["รหัสที่แยกออก"])
        m = df["id"].isin(to_aside)
        kept_of = dict(zip(pair_df["รหัสที่แยกออก"], pair_df["รหัสที่เก็บ"]))
        reason = df["id"].map(lambda i: f"น่าจะเป็นเหตุการณ์เดียวกับ {kept_of.get(i, '')}")
        df, k = R.drop(df, m, 11, reason, kind="แยกออก")
    else:
        k = 0
    R.record(11, "แยกเหตุการณ์ที่น่าจะซ้ำแต่คนละรหัส",
             f"เทียบเหตุการณ์ประเภทเดียวกันที่เริ่มห่างกันไม่เกิน {DUP_EVENT_HOURS} ชม. อยู่ห่างกันไม่เกิน {DUP_EVENT_KM} กม. "
             f"และชื่อคล้ายกันตั้งแต่ {int(DUP_EVENT_TITLE * 100)}% ขึ้นไป เทียบเฉพาะคู่ที่มาจากคนละหน่วยงาน เก็บเหตุการณ์ที่มีจุดมากกว่า",
             "categories, date, lon, lat, title", n0, len(df), aside=k,
             result=(f"แยกออก {k:,} แถว จาก {len(pair_df)} เหตุการณ์" if k else "ไม่พบเหตุการณ์ที่น่าจะซ้ำ"),
             why="หน่วยงานต่างกันอาจรายงานเหตุเดียวกันคนละรหัส ไม่แน่ใจ 100% จึงไม่ลบ แต่แยกไปไว้อีกหน้าให้ตรวจ")

    # ขั้น 12 -----------------------------------------------------------------
    n0 = len(df)
    split = df["categories"].fillna("").str.split("|")
    df["n_categories"] = np.where(df["categories"].notna(), split.str.len(), 0).astype(int)
    df["category"] = split.str[0].replace("", np.nan)
    df["category_th"] = df["category"].map(CATEGORY_TH).fillna(OTHER_TH)
    n_multi = int((df["n_categories"] > 1).sum())
    R.record(12, "เลือกประเภทหลัก", "ใช้ประเภทแรกเป็นประเภทหลัก และแปลชื่อประเภทเป็นภาษาไทย",
             "categories", n0, len(df), changed=n_multi,
             result=f"มี {n_multi:,} แถวที่มีหลายประเภท" if n_multi else "ทุกแถวมีประเภทเดียว",
             why="ถ้านับทุกประเภท เหตุการณ์เดียวจะถูกนับ 2 ครั้ง ยอดรวมจะเกินจำนวนเหตุการณ์จริง")

    # ขั้น 13 -----------------------------------------------------------------
    n0 = len(df)
    df["magnitude"] = pd.to_numeric(df["magnitudeValue"], errors="coerce")
    df["magnitude_unit"] = df["magnitudeUnit"].astype("string").str.strip().replace("", pd.NA)
    # ไฟป่า NASA ส่งมาสองหน่วย (hectare และ acres) แปลงเป็นเฮกตาร์ให้เทียบกันได้ ค่าเดิมยังอยู่ใน magnitude
    df["magnitude_ha"] = df["magnitude"].astype(float) * pd.to_numeric(df["magnitude_unit"].map(AREA_UNITS), errors="coerce").astype(float)
    n_ha = int(df["magnitude_ha"].notna().sum())
    n_nan = int(df["magnitude"].isna().sum())
    units = df.groupby("category_th")["magnitude_unit"].agg(lambda s: ", ".join(sorted(s.dropna().unique())) or "-")
    R.examples[13] = units.rename("หน่วยที่พบ").reset_index().rename(columns={"category_th": "ประเภท"})
    R.record(13, "แปลงค่าขนาดเป็นตัวเลข", "แปลง magnitudeValue เป็นตัวเลข แยกหน่วยไว้คอลัมน์ของตัวเอง ค่าว่างคงเป็นค่าว่าง",
             "magnitudeValue, magnitudeUnit", n0, len(df), changed=n0 - n_nan,
             result=(f"มีค่าขนาด {n0 - n_nan:,} แถว ไม่มี {n_nan:,} แถว"
                     + (f" แปลงขนาดไฟป่าเป็นเฮกตาร์ {n_ha:,} แถว" if n_ha else "")),
             why="ไม่เติม 0 เพราะ 0 แปลว่าไม่รุนแรง ซึ่งไม่จริง และแต่ละประเภทใช้หน่วยต่างกัน เทียบข้ามประเภทไม่ได้")

    # ขั้น 14 -----------------------------------------------------------------
    n0 = len(df)
    neg = df["magnitude"] < 0
    storm = (df["category"] == "severeStorms") & (df["magnitude_unit"] == "kts") & (df["magnitude"] > MAX_STORM_KTS)
    fire = ((df["category"] == "wildfires") & (df["magnitude_ha"] * ACRES_PER_HA > MAX_FIRE_ACRES)).fillna(False).astype(bool)   # ทั้ง hectare และ acres
    reason = pd.Series(np.select([neg, storm, fire],
                                 ["ค่าขนาดติดลบ", f"ลมพายุเกิน {MAX_STORM_KTS} นอต", f"ไฟป่าเกิน {MAX_FIRE_ACRES:,} เอเคอร์"],
                                 default=""), index=df.index)
    df, k = R.drop(df, neg | storm | fire, 14, reason, kind="แยกออก")
    R.record(14, "แยกค่าขนาดที่ผิดปกติ",
             f"ค่าติดลบ ลมพายุเกิน {MAX_STORM_KTS} นอต (สถิติโลกประมาณ 185 นอต) หรือไฟป่าเกิน {MAX_FIRE_ACRES:,.0f} เอเคอร์ "
             f"(ไฟป่าหน่วยเฮกตาร์แปลงเป็นเอเคอร์ก่อนเทียบ)",
             "magnitude, magnitude_unit", n0, len(df), aside=k,
             result=f"แยกออก {k:,} แถว" if k else "ไม่พบค่าผิดปกติ",
             why="ค่าที่เกินสถิติโลกน่าจะพิมพ์ผิด ถ้าเก็บไว้กราฟความแรงจะเพี้ยน ไม่แน่ใจจึงแยกไว้ ไม่ลบ")

    # ขั้น 15 -----------------------------------------------------------------
    n0 = len(df)
    df["closed_th"] = pd.to_datetime(df["closed"], utc=True, errors="coerce").dt.tz_convert(TZ_TH)
    first_date = df.groupby("id")["date_th"].transform("min")
    closed_early = df["closed_th"].notna() & (df["closed_th"] < first_date - pd.Timedelta(days=1))
    future = df["date_th"] > now + pd.Timedelta(days=1)
    reason = pd.Series(np.where(closed_early, "วันสิ้นสุดมาก่อนวันเริ่ม", "วันที่อยู่ในอนาคต"), index=df.index)
    df, k = R.drop(df, closed_early | future, 15, reason, kind="แยกออก")
    R.record(15, "แยกแถวที่วันที่ขัดกันเอง",
             "วันสิ้นสุด (closed) มาก่อนจุดแรกของเหตุการณ์เกิน 1 วัน หรือวันที่ของจุดอยู่หลังเวลาที่ดึงข้อมูลเกิน 1 วัน",
             "closed, date", n0, len(df), aside=k,
             result=(f"แยกออก {k:,} แถว (สิ้นสุดก่อนเริ่ม {int(closed_early.sum())} อนาคต {int(future.sum())})"
                     if k else "ไม่พบวันที่ขัดกัน"),
             why="เป็นไปไม่ได้ในความจริง ถ้าเก็บไว้ระยะเวลาของเหตุการณ์จะติดลบหรือยาวผิด")

    # ขั้น 16 -----------------------------------------------------------------
    n0 = len(df)
    desc_missing = float(raw["description"].isna().mean() * 100) if len(raw) else 0.0
    drop_cols = ["description", "coordinates", "type", "categories", "magnitudeValue", "magnitudeUnit",
                 "date", "closed"]
    df = df.drop(columns=drop_cols).rename(columns={"date_th": "date", "closed_th": "closed"})
    df["status_th"] = np.where(df["closed"].isna(), "ยังเกิดอยู่", "สิ้นสุดแล้ว")
    df = df[["row_no", "id", "title", "category", "category_th", "n_categories", "status_th", "sources",
             "date", "closed", "lon", "lat", "is_polygon", "area_km2", "magnitude", "magnitude_unit", "magnitude_ha"]]
    df = df.sort_values(["id", "date"]).reset_index(drop=True)
    R.record(16, "ตัดคอลัมน์ที่ไม่ใช้และจัดตาราง",
             "ตัดคอลัมน์ข้อความดิบที่แปลงเป็นคอลัมน์ใหม่แล้ว เพิ่มคอลัมน์สถานะ และเรียงคอลัมน์",
             ", ".join(drop_cols), n0, len(df),
             result=f"เหลือ {df.shape[1]} คอลัมน์ (description ว่าง {desc_missing:.0f}%)",
             why="ตารางสะอาดควรมีแต่คอลัมน์ที่ใช้วิเคราะห์ อ่านง่ายและไม่สับสน")

    # ขั้น 17 -----------------------------------------------------------------
    events = events_table(df)
    R.record(17, "รวมเป็นตารางรายเหตุการณ์",
             "รวมจุดของเหตุการณ์เดียวกันเป็น 1 แถว คำนวณวันเริ่ม วันล่าสุด ระยะเวลา ขนาดสูงสุด และระยะห่างจากกรุงเทพฯ",
             "id", len(df), len(events),
             result=f"{len(df):,} จุด รวมเป็น {len(events):,} เหตุการณ์",
             why="คำถามส่วนใหญ่ถามเป็นรายเหตุการณ์ เช่น เกิดกี่ครั้ง นานแค่ไหน อยู่ใกล้ไทยแค่ไหน")

    # ขั้น 18 -----------------------------------------------------------------
    deleted = R.gather(R.deleted)
    aside = R.gather(R.aside)
    checks = run_checks(raw, df, events, deleted, aside, now)
    n_pass = int((checks["ผล"] == "ผ่าน").sum())
    R.record(18, "ตรวจผลด้วยชุดเงื่อนไข", "ตรวจตารางสะอาดซ้ำทุกเงื่อนไข และกระทบยอด แถวดิบ = สะอาด + ลบ + แยกออก",
             "ทุกคอลัมน์", len(df), len(df),
             result=f"ผ่าน {n_pass} จาก {len(checks)} ข้อ",
             why="ยืนยันว่าทุกขั้นทำงานถูก ไม่มีแถวหายไปโดยไม่รู้ว่าไปไหน")

    return Result(
        fetched_at=now, n_events_api=len(evs), example_event=evs[0] if evs else None,
        raw=raw, points=df, events=events, log=R.log, deleted=deleted, set_aside=aside,
        missing=miss, structure=structure, examples=R.examples, checks=checks,
    )


# ---------------------------------------------------------------------------
# ขั้น 17: ตารางรายเหตุการณ์
# ---------------------------------------------------------------------------
EVENT_COLUMNS = ["id", "title", "category", "category_th", "status_th", "sources", "closed",
                 "first_date", "last_date", "n_points", "magnitude_max", "magnitude_unit", "size_ha_max", "area_km2_max",
                 "lat", "lon", "duration_days", "dist_bkk_km", "in_sea", "hemisphere"]


def events_table(points: pd.DataFrame) -> pd.DataFrame:
    if points.empty:
        return pd.DataFrame(columns=EVENT_COLUMNS)
    p = points.sort_values("date")
    g = p.groupby("id", sort=False)
    ev = g.agg(
        title=("title", "first"), category=("category", "first"), category_th=("category_th", "first"),
        status_th=("status_th", "first"), sources=("sources", "first"), closed=("closed", "first"),
        first_date=("date", "min"), last_date=("date", "max"), n_points=("date", "size"),
        magnitude_max=("magnitude", "max"), size_ha_max=("magnitude_ha", "max"), area_km2_max=("area_km2", "max"),
        magnitude_unit=("magnitude_unit", lambda s: s.dropna().iloc[0] if s.notna().any() else pd.NA),
    )
    ev = ev.join(g[["lat", "lon"]].last()).reset_index()
    end = ev["closed"].where(ev["closed"].notna(), ev["last_date"])
    ev["duration_days"] = ((end - ev["first_date"]).dt.total_seconds() / 86400).clip(lower=0).round(1)
    ev["dist_bkk_km"] = haversine_km(BANGKOK[0], BANGKOK[1], ev["lat"], ev["lon"]).round(0)
    b = SEA_BBOX
    ev["in_sea"] = ev["lon"].between(b["lon_min"], b["lon_max"]) & ev["lat"].between(b["lat_min"], b["lat_max"])
    ev["hemisphere"] = np.where(ev["lat"] >= 0, "ซีกโลกเหนือ", "ซีกโลกใต้")
    return ev[EVENT_COLUMNS]


# ---------------------------------------------------------------------------
# ขั้น 18: ชุดตรวจ
# ---------------------------------------------------------------------------
def run_checks(raw, points, events, deleted, aside, now) -> pd.DataFrame:
    rows = []

    def add(name, ok, detail):
        rows.append({"เงื่อนไข": name, "ผล": "ผ่าน" if ok else "ไม่ผ่าน", "รายละเอียด": detail})

    nn = points[["id", "date", "lon", "lat"]].isna().sum()
    add("ไม่มีค่าว่างใน id, date, lon, lat", int(nn.sum()) == 0, f"ค่าว่างรวม {int(nn.sum())} ช่อง")
    d = int(points.duplicated(subset=["id", "date", "lon", "lat"]).sum())
    add("ไม่มีแถวซ้ำ (id, date, lon, lat)", d == 0, f"ซ้ำ {d} แถว")
    out = int((~points["lat"].between(-90, 90) | ~points["lon"].between(-180, 180)).sum())
    add("พิกัดอยู่ในช่วงที่เป็นไปได้", out == 0, f"นอกช่วง {out} แถว")
    nc = int(points["category"].isna().sum())
    add("ทุกแถวมีประเภทภัย", nc == 0, f"ไม่มีประเภท {nc} แถว")
    fire_pts = points[points["category"] == "wildfires"]
    unk = int((fire_pts["magnitude"].notna() & fire_pts["magnitude_ha"].isna()).sum())
    add("ขนาดไฟป่าทุกแถวแปลงเป็นเฮกตาร์ได้", unk == 0, f"หน่วยที่ไม่รู้จัก {unk} แถว")
    neg = int((points["magnitude"] < 0).sum())
    add("ไม่มีค่าขนาดติดลบ", neg == 0, f"ติดลบ {neg} แถว")
    fut = int((points["date"] > now + pd.Timedelta(days=1)).sum())
    add("ไม่มีวันที่ในอนาคต", fut == 0, f"อนาคต {fut} แถว")
    total = len(points) + len(deleted) + len(aside)
    add("กระทบยอด: แถวดิบ = สะอาด + ลบ + แยกออก", total == len(raw),
        f"{len(raw):,} = {len(points):,} + {len(deleted):,} + {len(aside):,}")
    overlap = len(set(points["row_no"]) & (set(deleted["row_no"]) | set(aside["row_no"])))
    add("แถวที่ลบหรือแยกออก ไม่อยู่ในตารางสะอาด", overlap == 0, f"ทับกัน {overlap} แถว")
    add("จำนวนเหตุการณ์ = จำนวนรหัสไม่ซ้ำในตารางสะอาด", len(events) == points["id"].nunique(),
        f"{len(events):,} เหตุการณ์ · {points['id'].nunique():,} รหัส")
    return pd.DataFrame(rows)
