"""สร้างข้อมูลปลอมรูปแบบเดียวกับ NASA EONET v3 สำหรับทดสอบโค้ดเท่านั้น (ไม่ใช่ข้อมูลจริง)

ใส่ปัญหาไว้ให้ครบทุกขั้นของการล้าง เพื่อดูว่าแต่ละขั้นจับได้จริง
python tools/make_fake_sample.py  ->  tools/fake_sample/events.json, sources.json
ใช้กับเว็บ:  EONET_FIXTURE=tools/fake_sample streamlit run app.py
"""
import copy
import json
import os
import random
from datetime import datetime, timedelta, timezone

random.seed(7)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fake_sample")
os.makedirs(OUT, exist_ok=True)
now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
iso = lambda d: d.strftime("%Y-%m-%dT%H:%M:%SZ")

cats = [("wildfires", "Wildfires", "IRWIN"), ("severeStorms", "Severe Storms", "JTWC"),
        ("volcanoes", "Volcanoes", "SIVolcano"), ("seaLakeIce", "Sea and Lake Ice", "BYU_ICE"),
        ("floods", "Floods", "GDACS"), ("dustHaze", "Dust and Haze", "EO"),
        ("earthquakes", "Earthquakes", "USGS_EHP"), ("landslides", "Landslides", "NASA_DISP")]
weights = [30, 18, 10, 8, 8, 6, 6, 4]
events = []
for i in range(110):
    cid, ctitle, src = random.choices(cats, weights)[0]
    start = now - timedelta(days=random.randint(0, 85), hours=random.randint(1, 23))
    lon, lat = random.uniform(-170, 170), random.uniform(-55, 70)
    if i % 7 == 0:
        lon, lat = random.uniform(95, 135), random.uniform(0, 24)   # ใกล้ไทยและอาเซียน
    geoms = []
    npts = random.randint(4, 10) if cid == "severeStorms" else (random.randint(1, 3) if cid == "wildfires" else 1)
    for k in range(npts):
        d = start + timedelta(hours=6 * k)
        if d > now:
            break
        g = {"date": iso(d), "type": "Point", "coordinates": [round(lon - 0.8 * k, 2), round(lat + 0.4 * k, 2)],
             "magnitudeValue": None, "magnitudeUnit": None}
        if cid == "severeStorms":
            g["magnitudeValue"], g["magnitudeUnit"] = float(random.randint(30, 150)), "kts"
        if cid == "wildfires" and random.random() < 0.6:
            g["magnitudeValue"], g["magnitudeUnit"] = float(random.randint(100, 90000)), "acres"
        if cid == "earthquakes":
            g["magnitudeValue"], g["magnitudeUnit"] = round(random.uniform(4.5, 7.4), 1), "M"
        geoms.append(g)
    if cid == "seaLakeIce":
        geoms[0]["type"] = "Polygon"
        geoms[0]["coordinates"] = [[[lon, lat], [lon + 1, lat], [lon + 1, lat + 1], [lon, lat + 1], [lon, lat]]]
    closed = iso(start + timedelta(days=random.randint(1, 20))) if random.random() < 0.45 else None
    if closed and closed > iso(now):
        closed = None
    categories = [{"id": cid, "title": ctitle}]
    events.append({"id": f"FAKE_{i:04d}", "title": f"Fake {ctitle} {i}", "description": None,
                   "link": "", "closed": closed, "categories": categories,
                   "sources": [{"id": src, "url": ""}], "geometry": geoms})

E = {e["id"]: e for e in events}
def ev(i): return events[i]

# ขั้น 3: เหตุการณ์ไม่มีจุดเลย
ev(3)["geometry"] = []
# ขั้น 5: ไม่มีวันที่ / ไม่มีพิกัด
ev(10)["geometry"][0]["date"] = None
ev(11)["geometry"][0]["coordinates"] = None
# ขั้น 7: พิกัดอ่านไม่ได้ / นอกช่วง
ev(12)["geometry"][0]["coordinates"] = ["abc", "xyz"]
ev(13)["geometry"][0]["coordinates"] = [500.0, 95.0]
# ขั้น 8: วันที่อ่านไม่ได้
ev(15)["geometry"][0]["date"] = "not-a-date"
# ขั้น 9: แถวซ้ำทุกคอลัมน์
for i in (20, 21, 22):
    ev(i)["geometry"].append(copy.deepcopy(ev(i)["geometry"][-1]))
# ขั้น 10: รหัส เวลา พิกัด ซ้ำ แต่ค่าขนาดต่างกัน
for i, e in enumerate(events):
    if e["categories"][0]["id"] == "severeStorms" and len(e["geometry"]) > 2 and i not in (20, 21, 22):
        g = copy.deepcopy(e["geometry"][1]); g["magnitudeValue"] = None; g["magnitudeUnit"] = None
        e["geometry"].insert(2, g)
        break
# ขั้น 11: เหตุการณ์เดียวกันแต่คนละรหัส
src_ev = next(e for e in events if e["categories"][0]["id"] == "wildfires" and len(e["geometry"]) >= 2)
twin = copy.deepcopy(src_ev)
twin["id"] = "FAKE_9001"; twin["title"] = src_ev["title"] + " Fire"
twin["sources"] = [{"id": "InciWeb", "url": ""}]
twin["geometry"] = twin["geometry"][:1]
twin["geometry"][0]["coordinates"] = [round(twin["geometry"][0]["coordinates"][0] + 0.05, 2),
                                      round(twin["geometry"][0]["coordinates"][1] + 0.05, 2)]
events.append(twin)
# ขั้น 6: พื้นที่น้ำท่วมที่ NASA ส่งมาเป็น [lat, lon] (สลับด้าน) ต้องถูกสลับกลับ ไม่ถูกลบ
_sw = copy.deepcopy(next(e for e in events if e["categories"][0]["id"] == "wildfires"))
_sw["id"] = "FAKE_9002"; _sw["title"] = "Flood in Thailand 9002"
_sw["categories"] = [{"id": "floods", "title": "Floods"}]
_sw["sources"] = [{"id": "GDACS", "url": ""}]
_sw["geometry"] = [{"date": _sw["geometry"][0]["date"], "type": "Polygon", "magnitudeValue": None,
                    "magnitudeUnit": None,
                    "coordinates": [[[17.78, 97.74], [17.79, 97.75], [17.80, 97.74], [17.78, 97.74]]]}]
events.append(_sw)
# หัวข้อใหม่: ภูเขาน้ำแข็ง (Polygon หลายจุด หน่วย NM^2) และภูเขาไฟ (ไม่มีค่าขนาด) ให้ทดสอบแท็บเหล่านี้ได้
_base = next(e for e in events if e["categories"][0]["id"] == "wildfires")
_d0 = _base["geometry"][0]["date"]
_ice = copy.deepcopy(_base)
_ice.update(id="FAKE_9003", title="Iceberg Z99", categories=[{"id": "seaLakeIce", "title": "Sea and Lake Ice"}],
            sources=[{"id": "NATICE", "url": ""}])
_sq = lambda lon, lat, w: [[[lon, lat], [lon + w, lat], [lon + w, lat + w], [lon, lat + w], [lon, lat]]]
_ice["geometry"] = [{"date": _d0, "type": "Polygon", "magnitudeValue": 500.0, "magnitudeUnit": "NM^2", "coordinates": _sq(-50, -60, 0.4)},
                    {"date": _d0, "type": "Polygon", "magnitudeValue": 420.0, "magnitudeUnit": "NM^2", "coordinates": _sq(-49, -60.5, 0.4)}]
import pandas as _pd
_ice["geometry"][1]["date"] = (_pd.Timestamp(_d0) + _pd.Timedelta(hours=12)).strftime("%Y-%m-%dT%H:%M:%SZ")
events.append(_ice)
_vol = copy.deepcopy(_base)
_vol.update(id="FAKE_9004", title="Krakatau Volcano, Indonesia", categories=[{"id": "volcanoes", "title": "Volcanoes"}],
            sources=[{"id": "SIVolcano", "url": ""}])
_vol["geometry"] = [{"date": _d0, "type": "Point", "magnitudeValue": None, "magnitudeUnit": None, "coordinates": [105.42, -6.1]}]
events.append(_vol)
# ขั้น 12: หลายประเภท
for i in (30, 31):
    ev(i)["categories"].append({"id": "floods", "title": "Floods"})
# ขั้น 13: ค่าขนาดเป็นข้อความ
for e in events:
    if e["categories"][0]["id"] == "wildfires" and e["geometry"] and e["geometry"][0]["magnitudeValue"]:
        e["geometry"][0]["magnitudeValue"] = str(int(e["geometry"][0]["magnitudeValue"]))
        break
# ขั้น 14: ค่าผิดปกติ
storm = next(e for e in events if e["categories"][0]["id"] == "severeStorms" and e["id"] != "FAKE_0020")
storm["geometry"][-1]["magnitudeValue"] = 950.0
fire = next(e for e in events if e["categories"][0]["id"] == "wildfires" and e["geometry"]
            and e["geometry"][0]["magnitudeValue"] and e is not src_ev)
fire["geometry"][0]["magnitudeValue"] = -40.0
# ขั้น 15: วันสิ้นสุดก่อนวันเริ่ม / วันที่ในอนาคต
ev(40)["closed"] = iso(datetime.fromisoformat(ev(40)["geometry"][0]["date"].replace("Z", "+00:00")) - timedelta(days=10))
ev(41)["geometry"][0]["date"] = iso(now + timedelta(days=30))

json.dump({"title": "FAKE EONET sample for tests (ไม่ใช่ข้อมูลจริง)", "events": events},
          open(os.path.join(OUT, "events.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
srcs = sorted({s["id"] for e in events for s in e["sources"]})
json.dump({"sources": [{"id": s, "title": f"Fake source {s}", "link": ""} for s in srcs]},
          open(os.path.join(OUT, "sources.json"), "w", encoding="utf-8"), indent=1)
print("wrote", len(events), "fake events to", OUT)
