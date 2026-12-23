"""สร้าง data/land_dots.json: จุดบนแผ่นดินสำหรับวาดลูกโลก 3 มิติหน้าเว็บ

ที่มา: Natural Earth 1:110m land (สาธารณสมบัติ ใช้ได้ฟรี)
วิธีคิด: ไล่ละติจูดทีละ STEP องศา แต่ละแถววางจุดห่างเท่ากันบนผิวโลกจริง (แถวใกล้ขั้วจึงมีจุดน้อยลง)
แล้วเก็บเฉพาะจุดที่อยู่ในรูปหลายเหลี่ยมแผ่นดิน
รัน: python tools/build_land.py   (ทำครั้งเดียว แผ่นดินไม่เปลี่ยน)
"""
import json
import math
from pathlib import Path

import numpy as np
import requests

URL = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_land.geojson"
OUT = Path(__file__).resolve().parent.parent / "data" / "land_dots.json"
STEP = 1.5


def inside(lon: np.ndarray, lat: float, ring: np.ndarray) -> np.ndarray:
    """จุดอยู่ในรูปไหม: ลากเส้นไปทางขวา ถ้าตัดขอบเป็นจำนวนคี่ = อยู่ข้างใน (ray casting)"""
    x1, y1 = ring[:-1, 0], ring[:-1, 1]
    x2, y2 = ring[1:, 0], ring[1:, 1]
    hit = (y1 > lat) != (y2 > lat)
    if not hit.any():
        return np.zeros(len(lon), bool)
    cross = x1[hit] + (lat - y1[hit]) / (y2[hit] - y1[hit]) * (x2[hit] - x1[hit])
    return (cross[None, :] > lon[:, None]).sum(axis=1) % 2 == 1


def main() -> None:
    geo = requests.get(URL, timeout=60).json()
    rings = []
    for f in geo["features"]:
        g = f["geometry"]
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        rings += [np.array(r, float) for p in polys for r in p]
    dots = []
    for lat in np.arange(-88.5, 84.01, STEP):
        n = max(1, round(360 * math.cos(math.radians(lat)) / STEP))
        lon = -180 + (np.arange(n) + .5) * 360 / n
        land = np.zeros(n, bool)
        for r in rings:
            land ^= inside(lon, lat, r)   # XOR ทำให้รูในแผ่นดิน (ทะเลสาบ) ถูกตัดออกเอง
        dots += [v for x in lon[land] for v in (round(float(x), 1), round(float(lat), 1))]
    OUT.write_text(json.dumps(dots, separators=(",", ":")), encoding="utf-8")
    print(f"{len(dots) // 2:,} จุด บันทึกที่ {OUT} ({OUT.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
