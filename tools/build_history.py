"""สร้างตารางสรุปรายเดือนย้อนหลังหลายปีจาก NASA EONET สำหรับหน้า "แนวโน้มและฤดูกาล"

ดึงเหตุการณ์ทีละช่วง (ปีละครั้งก่อน 2024 ไตรมาสละครั้งหลังจากนั้น) นับต่อ เดือน × ประเภท × ประเทศ × หน่วยงาน
แล้วทิ้งข้อมูลดิบ เก็บแค่ตัวเลขสรุปขนาดเล็กใน data/history_monthly.csv (เว็บไม่ต้องดึงข้อมูลย้อนหลังทุกครั้งที่เปิด)

รัน: python tools/build_history.py   (ใช้เวลาหลายนาที ควรรันเป็นครั้งคราวหรือใน GitHub Actions)
หมายเหตุ: เป็นการนับเหตุการณ์ตามเดือนของจุดแรก ยังไม่ผ่านการล้าง 18 ขั้น เพราะเป็นตัวเลขภาพรวมเท่านั้น
"""
import datetime as dt
import json
import sys
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core import geo  # noqa: E402

API = "https://eonet.gsfc.nasa.gov/api/v3/events"
UA = {"User-Agent": "eonet-student-dashboard/2.0"}
FIRST_YEAR = 2015


def chunks():
    today = dt.date.today()
    for y in range(FIRST_YEAR, 2024):
        yield dt.date(y, 1, 1), dt.date(y, 12, 31)
    y, q = 2024, 0
    while dt.date(y, q * 3 + 1, 1) <= today:
        start = dt.date(y, q * 3 + 1, 1)
        end = (dt.date(y + (q == 3), (q * 3 + 4) if q < 3 else 1, 1) - dt.timedelta(days=1))
        yield start, min(end, today)
        q += 1
        if q == 4:
            y, q = y + 1, 0


def fetch(start, end, tries=3):
    for k in range(tries):
        try:
            r = requests.get(API, params={"start": start.isoformat(), "end": end.isoformat(), "status": "all"},
                             headers=UA, timeout=(10, 150))
            r.raise_for_status()
            return r.json().get("events") or []
        except (requests.RequestException, ValueError) as e:
            print(f"  ลองใหม่ครั้งที่ {k + 1}: {type(e).__name__}", flush=True)
            time.sleep(5 * (k + 1))
    return None


def main():
    seen, rows, failed = set(), [], []
    for a, b in chunks():
        t = time.time()
        evs = fetch(a, b)
        if evs is None:
            failed.append(f"{a}..{b}")
            print(f"{a} {b} ล้มเหลว", flush=True)
            continue
        new = 0
        for e in evs:
            if e["id"] in seen or not e.get("geometry"):
                continue
            seen.add(e["id"])
            new += 1
            first = min(g["date"] for g in e["geometry"] if g.get("date"))
            cat = e["categories"][0]["id"] if e.get("categories") else "unknown"
            srcs = "|".join(s.get("id", "") for s in e.get("sources") or [])
            rows.append({"month": first[:7], "category": cat, "country": geo.country_of(e.get("title"), srcs) or "",
                         "source": (srcs.split("|")[0] if srcs else "") or "ไม่ระบุ"})
        print(f"{a} {b}: {len(evs):,} เหตุการณ์ ใหม่ {new:,} ใช้ {time.time() - t:.0f} วินาที", flush=True)
    df = pd.DataFrame(rows)
    g = df.groupby(["month", "category", "country", "source"]).size().rename("events").reset_index()
    out = ROOT / "data"
    out.mkdir(exist_ok=True)
    g.to_csv(out / "history_monthly.csv", index=False, encoding="utf-8")
    (out / "history_meta.json").write_text(json.dumps({
        "built_at": dt.datetime.now(dt.timezone.utc).isoformat(), "events": int(len(df)), "rows": int(len(g)),
        "from": df["month"].min(), "to": df["month"].max(), "failed_chunks": failed,
        "note": "นับตามเดือนของจุดแรกของเหตุการณ์ ยังไม่ผ่านการล้าง 18 ขั้น"}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"เสร็จ: {len(df):,} เหตุการณ์ {len(g):,} แถวสรุป ช่วง {df['month'].min()} ถึง {df['month'].max()} ล้มเหลว {len(failed)} ช่วง", flush=True)


if __name__ == "__main__":
    main()
