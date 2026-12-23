"""ดึงข้อมูล NASA EONET แล้วส่งเข้าตัวล้างข้อมูล (core/clean.py)

ลำดับการหาข้อมูล
1. ถ้าตั้งค่า EONET_FIXTURE ไว้ (ใช้ตอนทดสอบ) อ่านไฟล์ปลอมจากโฟลเดอร์นั้น
2. ปกติดึงสดจาก NASA EONET ทุก 15 นาที (เก็บผลไว้ในแคช)
3. ถ้า NASA ไม่ตอบ ใช้ไฟล์สำรอง snapshot/events_raw.json.gz ที่โน้ตบุ๊กหรือ GitHub Actions บันทึกไว้
   และขึ้นแถบเตือนทุกหน้าว่าเป็นข้อมูลสำรอง ไม่ปนกับข้อมูลสด
"""
from __future__ import annotations

import gzip
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import pandas as pd
import requests
import streamlit as st

from . import clean as C
from . import geo
from .i18n import cat, is_en

API = "https://eonet.gsfc.nasa.gov/api/v3"
DAYS = 90            # ดึงย้อนหลังครั้งเดียว 90 วัน แล้วค่อยกรองในเว็บ
TTL = 900            # ดึงใหม่ทุก 15 นาที
VERSION = "2.0"
ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT = ROOT / "snapshot" / "events_raw.json.gz"
SNAPSHOT_JSON = ROOT / "snapshot" / "events_raw.json"   # รูปแบบเดิม ยังอ่านได้
UA = {"User-Agent": "eonet-student-dashboard/2.0"}


def fetch_live(days: int = DAYS) -> tuple[dict, dict]:
    """ดึงเหตุการณ์และรายชื่อแหล่งข้อมูลจาก API คืน (events_json, sources_json)"""
    r = requests.get(f"{API}/events", params={"days": days, "status": "all"}, headers=UA, timeout=(10, 75))
    r.raise_for_status()
    data = r.json()
    try:
        s = requests.get(f"{API}/sources", headers=UA, timeout=(10, 30))
        s.raise_for_status()
        sources = s.json()
    except (requests.RequestException, ValueError):
        sources = {"sources": []}
    return data, sources


def _read_fixture(folder: str) -> tuple[dict, dict]:
    p = Path(folder)
    if not p.is_absolute():
        p = ROOT / p
    data = json.loads((p / "events.json").read_text(encoding="utf-8"))
    sp = p / "sources.json"
    sources = json.loads(sp.read_text(encoding="utf-8")) if sp.exists() else {"sources": []}
    return data, sources


def _snapshot_path() -> Path | None:
    for p in (SNAPSHOT, SNAPSHOT_JSON):
        if p.exists():
            return p
    return None


def save_snapshot(data: dict, sources: dict, fetched_at: pd.Timestamp, path: Path = SNAPSHOT) -> Path:
    """บันทึกไฟล์สำรอง (บีบอัด .gz เล็กกว่าเดิมราว 7 เท่า เหมาะกับการ push ขึ้น GitHub เป็นประจำ)"""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"fetched_at": fetched_at.isoformat(), "events": data, "sources": sources}
    raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    if path.suffix == ".gz":
        with gzip.open(path, "wb", compresslevel=6) as f:
            f.write(raw)
    else:
        path.write_bytes(raw)
    return path


def _read_snapshot() -> tuple[dict, dict, pd.Timestamp]:
    p = _snapshot_path()
    raw = gzip.open(p, "rb").read() if p.suffix == ".gz" else p.read_bytes()
    d = json.loads(raw.decode("utf-8"))
    return d["events"], d.get("sources", {"sources": []}), pd.Timestamp(d["fetched_at"])


# ---------------------------------------------------------------- ชั้นข้อมูล: แสดงไฟล์สำรองทันที แล้วอัปเดตสดเบื้องหลัง
# เดิมเปิดครั้งแรกต้องรอ NASA 20-60 วินาทีก่อนเห็นหน้า ตอนนี้ถ้ามีไฟล์สำรองจะแสดงทันที (ราว 1 วินาที) แล้วดึงสดในเธรดเบื้องหลัง
# พอเสร็จ หน้าถัดไปที่เปิดหรือรีเฟรชจะใช้ข้อมูลสด ผลเก็บในหน่วยความจำของเซิร์ฟเวอร์ ใช้ร่วมกันทุกหน้า
# (ไม่คัดลอกทุกครั้ง) จึงห้ามแก้ตารางโดยตรง ให้ .copy() ก่อนเสมอ
_LOCK = threading.Lock()
_SLOTS: dict = {}
DEMO_FIXTURE = "tools/fake_sample"


def _build(data: dict, sources: dict, fetched: pd.Timestamp, mode: str, error: str = "") -> dict:
    res = C.run(data, fetched_at=fetched)
    res.events = geo.add_geo(res.events)   # ประเทศ ทวีป แอ่งมหาสมุทร (ข้อมูลเสริม ไม่ใช่ขั้นล้าง)
    src = pd.DataFrame(sources.get("sources") or [])
    return {"result": res, "mode": mode, "error": error, "sources": src, "data": data, "fetched": fetched}


def _fixture_bundle(folder: str, mode: str, regenerate: bool = False) -> dict:
    if regenerate:
        # ข้อมูลปลอมมีวันที่เทียบกับวันที่สร้าง จึงสร้างใหม่ทุกครั้งที่เปิดโหมดตัวอย่าง วันที่จะอยู่ในช่วง 90 วันล่าสุดเสมอ
        # (ถ้าเขียนไฟล์ไม่ได้ เช่นบนเซิร์ฟเวอร์ที่เป็นแบบอ่านอย่างเดียว ใช้ไฟล์ที่มีอยู่)
        try:
            subprocess.run([sys.executable, str(ROOT / "tools" / "make_fake_sample.py")], check=True, capture_output=True, timeout=60)
        except Exception:  # noqa: BLE001
            pass
    data, sources = _read_fixture(folder)
    return _build(data, sources, pd.Timestamp.now(tz="UTC"), mode)


def _refresh(key: str) -> None:
    """เธรดเบื้องหลัง: ดึงสดแล้วสลับเข้าใช้เมื่อเสร็จ ถ้าล้มเหลวก็คงของเดิมไว้และจดว่าพลาด"""
    try:
        data, sources = fetch_live()
        b = _build(data, sources, pd.Timestamp.now(tz="UTC"), "live")
        with _LOCK:
            _SLOTS[key].update(bundle=b, at=time.monotonic(), refreshing=False)
    except Exception as e:  # noqa: BLE001  ไม่ให้เธรดตายเงียบ ๆ
        with _LOCK:
            sl = _SLOTS.get(key)
            if sl is not None:
                sl.update(at=time.monotonic(), refreshing=False)
                sl["bundle"] = {**sl["bundle"], "error": type(e).__name__}


def _start_refresh(key: str) -> None:
    _SLOTS[key]["refreshing"] = True
    threading.Thread(target=_refresh, args=(key,), daemon=True).start()


def _key() -> str:
    if os.environ.get("EONET_FIXTURE"):
        return "fixture"
    return "demo" if st.session_state.get("demo") else "live"


def load() -> dict:
    """คืน dict: result (ผลล้างข้อมูล), mode ('live'|'snapshot'|'fixture'|'demo'), error, sources, data, fetched"""
    key = _key()
    with _LOCK:
        sl = _SLOTS.get(key)
        if sl is not None:
            if key == "live" and not sl["refreshing"] and time.monotonic() - sl["at"] > TTL:
                _start_refresh(key)
            return sl["bundle"]
    # ยังไม่มีในหน่วยความจำ: สร้างครั้งแรก (นอกล็อก เพราะใช้เวลา)
    if key == "fixture":
        b = _fixture_bundle(os.environ["EONET_FIXTURE"], "fixture")
    elif key == "demo":
        b = _fixture_bundle(DEMO_FIXTURE, "demo", regenerate=True)
    elif _snapshot_path() is not None:
        data, sources, fetched = _read_snapshot()
        b = _build(data, sources, fetched, "snapshot")
    else:
        try:
            data, sources = fetch_live()
        except (requests.RequestException, ValueError) as e:
            raise RuntimeError("ดึงข้อมูลจาก NASA ไม่ได้ และยังไม่มีไฟล์สำรอง "
                               "(รันโน้ตบุ๊ก notebooks/01_clean_eonet.ipynb หนึ่งครั้งเพื่อสร้าง)") from e
        b = _build(data, sources, pd.Timestamp.now(tz="UTC"), "live")
    with _LOCK:
        if key not in _SLOTS:
            _SLOTS[key] = {"bundle": b, "at": time.monotonic(), "refreshing": False}
            if key == "live" and b["mode"] == "snapshot":
                _start_refresh(key)       # ไฟล์สำรองแสดงไปก่อน แล้วดึงสดตามหลัง
        return _SLOTS[key]["bundle"]


def refreshing() -> bool:
    """กำลังดึงข้อมูลสดอยู่เบื้องหลังหรือไม่ (ใช้บอกผู้ชมว่าแถบเตือนไฟล์สำรองเป็นแค่ชั่วคราว)"""
    with _LOCK:
        sl = _SLOTS.get(_key())
        return bool(sl and sl["refreshing"])


def reset() -> None:
    """ล้างข้อมูลในหน่วยความจำ ให้ดึงใหม่ (ปุ่ม "ดึงข้อมูลใหม่" ตอนหน้าพัง)"""
    with _LOCK:
        _SLOTS.clear()


def bundle() -> dict:
    return load()


def result() -> C.Result:
    return load()["result"]


def mode() -> str:
    return load()["mode"]


def version_info() -> dict:
    b = load()
    r = b["result"]
    label = {"live": "ข้อมูลสด", "snapshot": "ไฟล์สำรอง", "fixture": "ข้อมูลทดสอบ", "demo": "ข้อมูลตัวอย่าง"}[b["mode"]]
    return {
        "fetched": r.fetched_at.strftime("%d/%m/%Y %H:%M"),
        "mode": label,
        "events": len(r.events),
        "points": len(r.points),
        "source": "NASA EONET v3",
        "version": VERSION,
    }


# ---------------------------------------------------------------- สถิติย้อนหลังและประชากร (ไฟล์ใน data/ สร้างด้วย tools/)
@st.cache_data(show_spinner=False)
def history() -> tuple[pd.DataFrame | None, dict]:
    """ตารางสรุปรายเดือนย้อนหลัง (month, category, country, source, events) และข้อมูลกำกับ ถ้ายังไม่ได้สร้างคืน (None, {})"""
    p, m = ROOT / "data" / "history_monthly.csv", ROOT / "data" / "history_meta.json"
    if not p.exists():
        return None, {}
    df = pd.read_csv(p, keep_default_na=False)
    df["country"] = df["country"].replace("", pd.NA)
    meta = json.loads(m.read_text(encoding="utf-8")) if m.exists() else {}
    return df, meta


@st.cache_data(show_spinner=False)
def population() -> dict:
    """ประชากรรายประเทศ {ชื่อมาตรฐาน: คน} จาก World Bank ถ้าไม่มีไฟล์คืน {}"""
    p = ROOT / "data" / "population.csv"
    if not p.exists():
        return {}
    df = pd.read_csv(p)
    return dict(zip(df["country"], df["population"]))


# ---------------------------------------------------------------- ตัวกรอง (ใช้กับตารางสะอาดเท่านั้น)
WINDOWS = {"7 วัน": 7, "30 วัน": 30, "60 วัน": 60, "90 วัน": 90}
STATUSES = ["ทั้งหมด", "ยังเกิดอยู่", "สิ้นสุดแล้ว"]


def default_filter() -> dict:
    return {"window": "90 วัน", "status": "ทั้งหมด", "cats": []}


def category_list() -> list:
    ev = result().events
    return ev["category_th"].value_counts().index.tolist()


def filtered(flt: dict | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """คืน (events, points) ที่ผ่านตัวกรอง

    ช่วงเวลา: เหตุการณ์ที่มีจุดอย่างน้อย 1 จุดในช่วงนั้น
    """
    flt = flt or st.session_state.get("flt") or default_filter()
    r = result()
    ev, pt = r.events, r.points
    since = r.fetched_at - pd.Timedelta(days=WINDOWS.get(flt["window"], 90))
    ev = ev[ev["last_date"] >= since]
    if flt["status"] != "ทั้งหมด":
        ev = ev[ev["status_th"] == flt["status"]]
    if flt["cats"]:
        ev = ev[ev["category_th"].isin(flt["cats"])]
    pt = pt[pt["id"].isin(ev["id"])]
    ev, pt = ev.copy(), pt.copy()
    if is_en():   # แปลชื่อประเภทเพื่อแสดงผล (ตรรกะอื่นใช้คอลัมน์ category ซึ่งเป็นรหัสอยู่แล้ว)
        ev["category_th"] = ev["category_th"].map(cat)
        pt["category_th"] = pt["category_th"].map(cat)
    return ev, pt


def country_of(title, sources=None):
    """อ่านประเทศจากชื่อเหตุการณ์ (ดู core/geo.py)"""
    return geo.country_of(title, sources)


def lab_run(params_key: tuple) -> C.Result:
    """รันการล้างใหม่ด้วยเกณฑ์ที่ผู้ใช้ปรับ (ใช้ในห้องทดลองเท่านั้น ไม่กระทบหน้าวิเคราะห์)"""
    b = load()
    return _lab_cached(params_key, b["fetched"].isoformat())


@st.cache_data(ttl=TTL, show_spinner=False, max_entries=20)
def _lab_cached(params_key: tuple, stamp: str) -> C.Result:
    b = load()
    return C.run(b["data"], fetched_at=b["fetched"], params=dict(params_key))
