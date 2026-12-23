"""ทดสอบทุกหน้าด้วยข้อมูลปลอม: เปิดได้ สลับหน้าได้ ตัวกรองแคบและตัวกรองว่างไม่ทำให้หน้าล่ม

python -m pytest tools/test_nav.py -q
"""
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))
os.environ.setdefault("EONET_FIXTURE", "tools/fake_sample")

# สร้างข้อมูลปลอมใหม่ทุกครั้ง วันที่จะอยู่ในช่วง 90 วันล่าสุดเสมอ
import subprocess  # noqa: E402

subprocess.run([sys.executable, str(ROOT / "tools" / "make_fake_sample.py")], check=True, capture_output=True)

PAGES = [
    ("หน้าแรก", "01_home.py"), ("ตามประเภท", "02_category.py"), ("ตามเวลา", "03_timeline.py"),
    ("พายุ", "04_storms.py"), ("ใกล้ไทยและอาเซียน", "05_near_thailand.py"),
    ("ก่อน-หลังทำความสะอาด", "06_cleaning.py"), ("ข้อมูลที่แยกออก", "07_set_aside.py"),
    ("ตรวจความถูกต้อง", "08_checks.py"), ("แหล่งข้อมูลและความลำเอียง", "09_sources.py"),
    ("คำถามและข้อสรุป", "10_summary.py"), ("ตารางและส่งออก", "11_tables.py"), ("คู่มือย่อ", "12_guide.py"),
    ("ไฟป่า", "13_fire.py"), ("น้ำท่วม", "14_flood.py"), ("น้ำแข็งและภูเขาไฟ", "15_ice_volcano.py"),
    ("ภัยรอบตัวฉัน", "16_near_me.py"), ("ภัยซ้อนภัย", "17_compound.py"), ("ห้องทดลองเกณฑ์การล้าง", "18_lab.py"),
    ("รายประเทศ", "19_country.py"), ("แนวโน้มและฤดูกาล", "20_trends.py"),
]
FILTERS = {
    "ทั้งหมด": {"window": "90 วัน", "status": "ทั้งหมด", "cats": []},
    "แคบ": {"window": "7 วัน", "status": "ยังเกิดอยู่", "cats": ["ไฟป่า"]},
    "ว่าง": {"window": "7 วัน", "status": "สิ้นสุดแล้ว", "cats": ["หิมะ"]},
}


def _open(fname, flt):
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60)
    at.session_state["_raise"] = True
    at.session_state["flt"] = flt
    at.run()
    if fname != "01_home.py":
        at.switch_page(f"views/{fname}")
        at.run()
    return at


@pytest.mark.parametrize("fname", [f for _, f in PAGES])
@pytest.mark.parametrize("fk", list(FILTERS))
def test_page(fname, fk):
    at = _open(fname, FILTERS[fk])
    assert not at.exception, at.exception[0].value
    assert not at.error, at.error[0].value


def test_clean_reconciles():
    import json
    from core import clean
    r = clean.run(json.load(open("tools/fake_sample/events.json", encoding="utf-8")))
    assert len(r.raw) == len(r.points) + len(r.deleted) + len(r.set_aside)
    assert (r.checks["ผล"] == "ผ่าน").all()
    assert len(r.log) == 18
    for step in (5, 7, 8, 9, 10):
        assert (r.deleted["ขั้น"] == step).any(), f"ขั้น {step} ควรลบอย่างน้อย 1 แถวในข้อมูลทดสอบ"
    for step in (11, 14, 15):
        assert (r.set_aside["ขั้น"] == step).any(), f"ขั้น {step} ควรแยกอย่างน้อย 1 แถวในข้อมูลทดสอบ"
    assert not set(r.points["row_no"]) & set(r.set_aside["row_no"])


def test_swapped_polygon_is_fixed_not_deleted():
    import json
    from core import clean
    r = clean.run(json.load(open("tools/fake_sample/events.json", encoding="utf-8")))
    row = r.points[r.points["id"] == "FAKE_9002"].iloc[0]
    assert abs(row["lat"] - 17.79) < 0.1 and abs(row["lon"] - 97.74) < 0.1
    assert "FAKE_9002" not in set(r.deleted["id"])


@pytest.mark.parametrize("fname", [f for _, f in PAGES])
def test_page_english(fname):
    """ทุกหน้าเปิดได้เมื่อสลับเป็นภาษาอังกฤษ"""
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60)
    at.session_state["_raise"] = True
    at.session_state["lang"] = "en"
    at.session_state["flt"] = FILTERS["ทั้งหมด"]
    # สลับหน้าก่อนรันครั้งแรก: AppTest เก็บค่า selectbox ที่ใช้ format_func ไม่ได้เมื่อสลับหน้าหลังรันแล้ว
    # (ข้อจำกัดของตัวทดสอบ ในเบราว์เซอร์จริงทำงานปกติ)
    if fname != "01_home.py":
        at.switch_page(f"views/{fname}")
    at.run()
    assert not at.exception, at.exception[0].value
    assert not at.error, at.error[0].value


def test_3d_charts_build():
    """ลูกโลก เส้นทางพายุ 3 มิติ และพื้นผิว 3 มิติ สร้างได้จากตารางสะอาด และพายุไม่เติม 0 ให้ค่าลมที่ว่าง"""
    import json
    from core import charts, clean
    r = clean.run(json.load(open("tools/fake_sample/events.json", encoding="utf-8")))
    assert len(charts.globe(r.events, r.points).data) > 1
    assert len(charts.globe(r.events, r.points).frames) == 36
    st3 = charts.storm_3d(r.points)
    zs = [v for t in st3.data[:-1] for v in t.z]   # ตัดเส้นอ้างอิงกรุงเทพฯ (z=0) ที่เป็นแค่เครื่องหมาย
    assert all(v > 0 for v in zs)
    assert len(charts.surface_3d(r.events).data) == 1


def test_lab_params_change_result_only_when_asked():
    import json
    from core import clean
    data = json.load(open("tools/fake_sample/events.json", encoding="utf-8"))
    base = clean.run(data)
    same = clean.run(data, params=dict(clean.DEFAULT_PARAMS))
    assert len(same.points) == len(base.points) and len(same.set_aside) == len(base.set_aside)
    strict = clean.run(data, params={"max_storm_kts": 50.0})
    assert len(strict.set_aside) >= len(base.set_aside)
    assert len(strict.raw) == len(strict.points) + len(strict.deleted) + len(strict.set_aside)


def test_country_of():
    from core.data import country_of
    assert country_of("Wildfire in Brazil 1032111") == "Brazil"
    assert country_of("Flood in Thailand 1104169") == "Thailand"
    assert country_of("Wildfire in South Sudan, Sudan 1033268") == "South Sudan"
    assert country_of("Hurricane Vance") is None


def test_threshold_lab_form_runs():
    """กดปุ่มในห้องทดลองเกณฑ์แล้วหน้าไม่ล่ม"""
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=90)
    at.session_state["_raise"] = True
    at.switch_page("views/18_lab.py")
    at.run()
    btn = [b for b in at.get("button") if getattr(b.proto, "form_id", "") == "lab_form"]
    assert btn
    btn[0].click()
    at.run()
    assert not at.exception, at.exception[0].value


def test_fire_units_converted_and_checked():
    """ไฟป่าหน่วยเฮกตาร์และเอเคอร์แปลงเป็นเฮกตาร์ และขั้น 14 ตรวจค่าเกินสถิติโลกทั้งสองหน่วย"""
    import pandas as pd
    from core import clean
    data = {"events": [
        {"id": "A", "title": "Wildfire in Brazil 1", "categories": [{"id": "wildfires"}], "sources": [{"id": "S1"}], "closed": None,
         "geometry": [{"date": "2026-12-10T00:00:00Z", "type": "Point", "coordinates": [-50, -10], "magnitudeValue": 1000, "magnitudeUnit": "hectare"}]},
        {"id": "B", "title": "Wildfire X", "categories": [{"id": "wildfires"}], "sources": [{"id": "S2"}], "closed": None,
         "geometry": [{"date": "2026-12-10T00:00:00Z", "type": "Point", "coordinates": [-100, 40], "magnitudeValue": 1000, "magnitudeUnit": "acres"}]},
        {"id": "C", "title": "Wildfire in Chile 3", "categories": [{"id": "wildfires"}], "sources": [{"id": "S1"}], "closed": None,
         "geometry": [{"date": "2026-12-10T00:00:00Z", "type": "Point", "coordinates": [-70, -30], "magnitudeValue": 6_000_000, "magnitudeUnit": "hectare"}]},
    ]}
    r = clean.run(data, fetched_at=pd.Timestamp("2026-12-15", tz="UTC"))
    ha = r.points.set_index("id")["magnitude_ha"]
    assert ha["A"] == 1000 and abs(ha["B"] - 404.686) < 0.01
    assert "C" not in set(r.points["id"]) and "C" in set(r.set_aside["id"])   # 6 ล้านเฮกตาร์ = 14.8 ล้านเอเคอร์ เกินเกณฑ์
    assert (r.checks["ผล"] == "ผ่าน").all()


def test_polygon_area_and_rapid_intensification():
    import json
    import pandas as pd
    from core import clean, topics
    assert abs(clean.polygon_area_km2(json.dumps([[[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]]])) - 12364) < 50
    mk = lambda hr, w: {"date": (pd.Timestamp("2026-12-01", tz="UTC") + pd.Timedelta(hours=hr)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                        "type": "Point", "coordinates": [130, 15], "magnitudeValue": w, "magnitudeUnit": "kts"}
    data = {"events": [{"id": "S", "title": "Typhoon T", "categories": [{"id": "severeStorms"}], "sources": [{"id": "JTWC"}],
                        "closed": None, "geometry": [mk(0, 40), mk(6, 55), mk(12, 70), mk(18, 85), mk(24, 90), mk(30, 95)]}]}
    r = clean.run(data, fetched_at=pd.Timestamp("2026-12-15", tz="UTC"))
    ri = topics.rapid_intensification(r.points)
    assert len(ri) == 1 and ri.iloc[0]["rise_24h"] == 50 and bool(ri.iloc[0]["is_ri"])
    # จุดไม่ครอบคลุม 24 ชม. ต้องไม่เดา
    data["events"][0]["geometry"] = [mk(0, 40), mk(6, 55)]
    ri2 = topics.rapid_intensification(clean.run(data, fetched_at=pd.Timestamp("2026-12-15", tz="UTC")).points)
    assert pd.isna(ri2.iloc[0]["rise_24h"]) and not bool(ri2.iloc[0]["is_ri"])


def test_pairs_and_source_quality():
    import json
    import pandas as pd
    from core import clean, topics
    r = clean.run(json.load(open("tools/fake_sample/events.json", encoding="utf-8")))
    pr = topics.storm_flood_pairs(r.points, r.events)
    assert list(pr.columns)[:2] == ["storm", "flood"]
    sw = r.examples.get(6)
    q = topics.quality_by_source(r.raw, r.deleted, r.set_aside, sw["row_no"] if sw is not None else pd.Series(dtype=int))
    assert q["rows"].sum() == len(r.raw)              # ทุกแถวดิบอยู่ในหน่วยงานใดหน่วยงานหนึ่ง
    assert q["deleted"].sum() == len(r.deleted) and q["aside"].sum() == len(r.set_aside)


def test_demo_mode_shows_every_step_working():
    """โหมดตัวอย่างต้องมีแถวถูกลบและแยกออก และกระทบยอดผ่าน (ใช้สาธิตการล้างเมื่อข้อมูลจริงสะอาดเกินไป)"""
    from core import data as D
    b = D._fixture_bundle(D.DEMO_FIXTURE, "demo", regenerate=True)
    r = b["result"]
    assert b["mode"] == "demo" and len(r.deleted) > 0 and len(r.set_aside) > 0
    assert (r.checks["ผล"] == "ผ่าน").all()


def test_stale_while_revalidate(monkeypatch):
    """เปิดครั้งแรกแสดงไฟล์สำรองทันที แล้วดึงสดเบื้องหลัง พอเสร็จจึงสลับเป็นข้อมูลสด"""
    import time
    from core import data as D
    monkeypatch.delenv("EONET_FIXTURE", raising=False)
    snap, srcs, _ = D._read_snapshot()

    def slow_fetch(*a, **k):
        time.sleep(1.0)
        return snap, srcs

    monkeypatch.setattr(D, "fetch_live", slow_fetch)
    D.reset()
    try:
        t0 = time.time()
        b = D.load()
        assert b["mode"] == "snapshot" and time.time() - t0 < 8       # ไม่ต้องรอการดึงสด
        assert D.refreshing()
        for _ in range(60):
            if not D.refreshing():
                break
            time.sleep(0.5)
        assert D.load()["mode"] == "live" and not D.refreshing()
    finally:
        D.reset()


def test_geo_helpers():
    from core import geo
    assert geo.country_of("Wildfire in Viet Nam 12") == "Vietnam"
    assert geo.country_of("Flood in Bosnia &amp; Herzegovina 5") == "Bosnia and Herzegovina"
    assert geo.country_of("Wildfire Marsh 2, Yuma, Arizona") == "United States"
    assert geo.country_of("Wildfire Something", "IRWIN") == "United States"
    assert geo.country_of("Krakatau Volcano, Indonesia") == "Indonesia"
    assert geo.country_of("Hurricane Vance") is None
    assert geo.continent_of("Thailand") == "เอเชีย" and geo.basin_of(15, 130, "severeStorms") == "แปซิฟิกตะวันตกเฉียงเหนือ"
    assert geo.basin_of(15, 130, "wildfires") is None


def test_size_comparison_phrases():
    from core import compare as CMP
    assert "35%" in CMP.area_phrase(550) and "กรุงเทพฯ" in CMP.area_phrase(550)
    assert "เท่าของกรุงเทพฯ" in CMP.area_phrase(5000)
    assert "42%" in CMP.area_phrase(213419) and "ประเทศไทย" in CMP.area_phrase(213419)
    assert "ประเทศไทย" in CMP.area_phrase(900000) and "เท่า" in CMP.area_phrase(900000)
    assert CMP.hectare_phrase(55502).startswith("ราว 35%")         # 55,502 เฮกตาร์ = 555 ตร.กม.
    assert CMP.area_phrase(None) == "-" and CMP.length_phrase(1650).startswith("ยาวราว 1.0")


def test_timelapse_builds_and_swap_figures():
    import json
    import pandas as pd
    from core import charts, clean
    r = clean.run(json.load(open("tools/fake_sample/events.json", encoding="utf-8")))
    fig = charts.globe_timelapse(r.points)
    assert len(fig.frames) >= 10 and len(fig.data) == 2 * r.points["category_th"].nunique()
    assert len(fig.layout.sliders[0].steps) == len(fig.frames)
    df = pd.DataFrame([{"title": "Flood in X 1", "lon_raw": 17.8, "lat_raw": 97.7, "lon_fix": 97.7, "lat_fix": 17.8}])
    assert len(charts.swap_before(df).data) == 1 and len(charts.swap_after(df).data) == 1


def test_country_race_builds():
    import json
    from core import charts, clean, geo
    r = clean.run(json.load(open("tools/fake_sample/events.json", encoding="utf-8")))
    ev = geo.add_geo(r.events)
    ev = ev.assign(country=ev["country"].fillna("Thailand"))      # ข้อมูลปลอมไม่มีชื่อประเทศในชื่อเหตุการณ์
    fig = charts.country_race(ev)
    assert len(fig.frames) >= 10 and len(fig.data) == 1


@pytest.mark.parametrize("lang", ["th", "en"])
def test_daily_report_builds(lang):
    """รายงานประจำวัน: HTML ไฟล์เดียว มีหัวข้อครบ และไม่มีแท็กที่ไม่ปิดจากข้อความที่ใส่เข้าไป"""
    import re
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60)
    at.session_state["lang"] = lang
    at.run()
    from core import data as D
    from core import report
    import streamlit as st
    st.session_state["lang"] = lang
    doc = report.build()
    assert doc.startswith("<!doctype html>") and "</html>" in doc and "<svg" in doc
    assert "NASA EONET" in doc and doc.count("<h2>") >= 5
    assert "<script" not in doc.lower()
    assert len(re.findall(r"<table", doc)) == len(re.findall(r"</table>", doc))


def test_report_four_formats_agree():
    """PDF / Excel / CSV / HTML มาจากชุดข้อมูลเดียวกัน ตัวเลขต้องตรงกัน และไฟล์เปิดได้จริง"""
    import io
    import openpyxl
    import pandas as pd
    from core import report
    d = report.collect()
    n = d["kpis"][0][1]
    # CSV
    csv = pd.read_csv(io.BytesIO(report.build_csv(d)), encoding="utf-8-sig")
    assert list(csv.columns)[0] and len(csv) >= 10
    assert str(n) in set(csv.iloc[:, 2].astype(str))                           # จำนวนเหตุการณ์รวมอยู่ในไฟล์
    # Excel
    wb = openpyxl.load_workbook(io.BytesIO(report.build_xlsx(d)))
    assert len(wb.sheetnames) >= 5
    assert any(len(ws._charts) for ws in wb)                                   # มีกราฟในแผ่นสรุป
    ev_ws = wb[wb.sheetnames[-1]] if "Events" in wb.sheetnames[-1] or "เหตุการณ์" in wb.sheetnames[-1] else None
    assert ev_ws is not None and ev_ws.max_row - 3 >= n - 1                    # แผ่นรายเหตุการณ์มีครบทุกแถว (เผื่อแถวหมายเหตุท้าย)
    # HTML
    assert f"{n:,}" in report.build_html(d)
    # PDF
    pdf = report.build_pdf(d)
    assert pdf[:5] == b"%PDF-" and len(pdf) > 5000
    pdfium = pytest.importorskip("pypdfium2")      # ตรวจข้อความใน PDF ถ้ามี (ใช้เฉพาะตอนพัฒนา ไม่อยู่ใน requirements)
    doc = pdfium.PdfDocument(pdf)
    text = "".join(doc[i].get_textpage().get_text_range() for i in range(len(doc)))
    flat = "".join(text.split())
    assert f"{n:,}" in text and "".join(d["title"].split()) in flat
    assert len(doc) <= 2


def test_globe_payload_matches_table():
    """ตัวเลขบนลูกโลกต้องตรงกับตาราง: ทุกเหตุการณ์อยู่ในแท่งพอดี 1 ครั้ง และเลขวันอยู่ในช่วง"""
    import json
    from core import clean, globe
    data = json.loads((ROOT / "tools/fake_sample/events.json").read_text(encoding="utf-8"))
    import pandas as pd
    now = pd.Timestamp.now(tz="Asia/Bangkok")
    r = clean.run(data, now)
    p = globe.payload(r.events, r.points, now, 90)
    days = [d for b in p["bins"] for d in b["d"]]
    assert len(days) == p["total"] == len(r.events) == sum(c["n"] for c in p["cats"])
    assert all(0 <= d <= 90 for d in days) and all(b["d"] == sorted(b["d"]) for b in p["bins"])
    assert sum(b["o"] for b in p["bins"]) == int((r.events["status_th"] == "ยังเกิดอยู่").sum())
    json.dumps(p, allow_nan=False)   # ส่งให้เบราว์เซอร์ได้ ไม่มีค่าว่างหลุดไป


def test_globe_pages_exist():
    from core import globe
    names = {n for n, _ in PAGES}
    assert set(globe.PAGES) <= names
    land = globe._land()
    assert len(land) % 2 == 0 and len(land) > 8000
