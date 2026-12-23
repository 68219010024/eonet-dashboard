"""ทดสอบสัญญาข้อมูล (NASA เปลี่ยนรูปแบบเงียบ ๆ จะรู้ทันที) และเทียบผลล้างกับตัวเลขที่ตรวจแล้ว

python -m pytest tools/test_contract.py -q
"""
import gzip
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core import clean, data as D  # noqa: E402

KNOWN_CATEGORIES = set(clean.CATEGORY_TH)
KNOWN_UNITS = {"kts", "acres", "hectare", "NM^2", "mph", "kph", "Mw", "MW", "ML", "mb", "Mb"}   # หน่วยที่เคยเห็นหรือเอกสาร API ระบุ
EVENT_KEYS = {"id", "title", "categories", "sources", "geometry"}
GEOM_KEYS = {"date", "type", "coordinates"}


def _golden_sample():
    with gzip.open(ROOT / "tools" / "golden" / "sample_events.json.gz", "rb") as f:
        return json.loads(f.read().decode("utf-8"))


def test_golden_numbers_unchanged():
    """โค้ดล้างข้อมูลต้องให้ตัวเลขเดิมกับตัวอย่างจริง 300 เหตุการณ์ ถ้าตั้งใจเปลี่ยนเกณฑ์ ให้ตรวจแล้วอัปเดต tools/golden/golden.json"""
    g = json.load(open(ROOT / "tools" / "golden" / "golden.json", encoding="utf-8"))
    r = clean.run(_golden_sample(), fetched_at=pd.Timestamp("2026-12-15T10:44:00Z"))
    assert len(r.raw) == g["raw"] and len(r.points) == g["clean"]
    assert len(r.deleted) == g["deleted"] and len(r.set_aside) == g["aside"] and len(r.events) == g["events"]
    assert r.events["category"].value_counts().to_dict() == g["by_category"]
    assert len(r.checks) == g["checks"] and (r.checks["ผล"] == "ผ่าน").all()


def test_snapshot_schema_contract():
    """ไฟล์สำรองล่าสุด: คีย์ที่เว็บต้องใช้ยังอยู่ ประเภทและหน่วยที่ไม่รู้จักถูกแจ้ง และล้างแล้วกระทบยอด"""
    data, sources, fetched = D._read_snapshot()
    evs = data["events"]
    assert evs, "ไฟล์สำรองไม่มีเหตุการณ์"
    for e in evs[:500]:
        assert EVENT_KEYS <= set(e), f"เหตุการณ์ขาดคีย์ {EVENT_KEYS - set(e)}"
        for gm in e["geometry"][:3]:
            assert GEOM_KEYS <= set(gm), f"จุดเวลาขาดคีย์ {GEOM_KEYS - set(gm)}"
    cats = {c["id"] for e in evs for c in e["categories"]}
    assert cats <= KNOWN_CATEGORIES, f"พบประเภทใหม่ที่ยังไม่มีชื่อไทย: {cats - KNOWN_CATEGORIES} (เพิ่มใน core/clean.py CATEGORY_TH)"
    units = {gm.get("magnitudeUnit") for e in evs for gm in e["geometry"] if gm.get("magnitudeUnit")}
    assert units <= KNOWN_UNITS, f"พบหน่วยขนาดใหม่: {units - KNOWN_UNITS} (ตรวจว่าการแปลงหน่วยและเกณฑ์ผิดปกติรองรับหรือยัง)"
    r = clean.run(data, fetched_at=fetched)
    assert (r.checks["ผล"] == "ผ่าน").all()
    assert len(r.raw) == len(r.points) + len(r.deleted) + len(r.set_aside)


def test_gzip_snapshot_roundtrip(tmp_path):
    data, sources, fetched = D._read_snapshot()
    small = {"events": data["events"][:20]}
    p = D.save_snapshot(small, {"sources": []}, fetched, path=tmp_path / "s.json.gz")
    assert p.suffix == ".gz" and p.stat().st_size > 0
