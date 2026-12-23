"""ดึงข้อมูลสดจาก NASA แล้วบันทึกไฟล์สำรอง snapshot/events_raw.json.gz (GitHub Actions เรียกทุกสัปดาห์)

รัน: python tools/refresh_snapshot.py   ถ้าดึงไม่สำเร็จ จะไม่แตะไฟล์เดิมและจบด้วยรหัสผิดพลาด
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core import clean, data as D  # noqa: E402

if __name__ == "__main__":
    data, sources = D.fetch_live()
    now = pd.Timestamp.now(tz="UTC")
    r = clean.run(data, fetched_at=now)           # ล้างลองก่อนบันทึก ถ้าการล้างพังหรือกระทบยอดไม่ตรง จะไม่ทับไฟล์เดิม
    assert (r.checks["ผล"] == "ผ่าน").all(), r.checks[r.checks["ผล"] != "ผ่าน"]
    p = D.save_snapshot(data, sources, now)
    print(f"บันทึก {p.relative_to(ROOT)}: {len(data['events']):,} เหตุการณ์ ล้างแล้ว {len(r.points):,} แถว")
