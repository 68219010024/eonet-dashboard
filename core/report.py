"""รายงานสรุปสถานการณ์ประจำวัน 4 รูปแบบจากชุดข้อมูลเดียวกัน: PDF · Excel · CSV · HTML

collect() รวบรวมตัวเลขครั้งเดียว (ใช้ตารางสะอาดทั้งชุด ไม่ผ่านตัวกรองของผู้ชม) แล้วแต่ละรูปแบบเรียบเรียงจากข้อมูลนั้น
ตัวเลขทุกรูปแบบจึงตรงกันเสมอ ภาษาไทย/อังกฤษตามที่ผู้ชมเลือก
"""
from __future__ import annotations

import datetime as dt
import html
import io
from pathlib import Path

import pandas as pd

from . import data as D
from . import i18n, topics
from .export import thai_columns
from .i18n import T
from .theme import CATEGORY_COLORS, LIGHT

FONT_DIR = Path(__file__).resolve().parent.parent / "assets" / "fonts"


def _e(x) -> str:
    return html.escape(str(x))


# ---------------------------------------------------------------- รวบรวมข้อมูล
def collect() -> dict:
    r = D.result()
    v = D.version_info()
    ev, pt = r.events, r.points
    now = r.fetched_at
    n = len(ev)
    open_n = int((ev["status_th"] == "ยังเกิดอยู่").sum())
    new7 = int((ev["first_date"] >= now - pd.Timedelta(days=7)).sum())
    asean = ev[ev["in_sea"]]
    cats = ev["category_th"].value_counts()
    known = ev.dropna(subset=["country"])
    pop = D.population()
    ctry = known["country"].value_counts()
    ri = topics.rapid_intensification(pt)
    ri_ok = ri[ri["rise_24h"].notna()]
    sw = r.examples.get(6)
    n_sw = len(sw) if sw is not None else 0
    n_pass = int((r.checks["ผล"] == "ผ่าน").sum())
    src = ev["sources"].fillna("-").str.split("|").str[0].value_counts()
    top_src, top_src_n = (src.index[0], int(src.iloc[0])) if len(src) else ("-", 0)

    top_name = cats.index[0] if len(cats) else "-"
    lead = (T(f"ใน 90 วันล่าสุด โลกมีภัยธรรมชาติ {n:,} เหตุการณ์ {i18n.cat(top_name)} มากที่สุด {int(cats.iloc[0]):,} เหตุการณ์ ({cats.iloc[0] / n:.0%})",
              f"In the last 90 days the world had {n:,} natural events; {i18n.cat(top_name)} led with {int(cats.iloc[0]):,} ({cats.iloc[0] / n:.0%}).")
            if n else T("ไม่มีเหตุการณ์", "No events"))

    highlights = []
    if len(ri_ok):
        s0 = ri.sort_values("wind_max", ascending=False).iloc[0]
        highlights.append(T(f"พายุที่แรงที่สุดคือ {s0['title']} ลมสูงสุด {s0['wind_max']:,.0f} นอต มี {int(ri['is_ri'].sum())} จาก {len(ri_ok)} ลูกที่แรงขึ้นเกิน {topics.RI_KTS} นอตใน 24 ชั่วโมง",
                            f"The strongest storm is {s0['title']} with peak wind {s0['wind_max']:,.0f} kt; {int(ri['is_ri'].sum())} of {len(ri_ok)} storms rose by more than {topics.RI_KTS} kt in 24 hours."))
    if len(asean):
        n0 = asean.sort_values("dist_bkk_km").iloc[0]
        highlights.append(T(f"อาเซียนมี {len(asean):,} เหตุการณ์ ใกล้กรุงเทพฯ ที่สุดคือ {n0['title']} ห่าง {n0['dist_bkk_km']:,.0f} กม.",
                            f"ASEAN has {len(asean):,} events; the nearest to Bangkok is {n0['title']}, {n0['dist_bkk_km']:,.0f} km away."))
    fires = ev[(ev["category"] == "wildfires") & ev["size_ha_max"].notna()]
    if len(fires):
        from . import compare as CMP
        big = fires.sort_values("size_ha_max", ascending=False).iloc[0]
        highlights.append(T(f"ไฟป่าที่ใหญ่ที่สุดคือ {big['title']} {big['size_ha_max']:,.0f} เฮกตาร์ ({CMP.hectare_phrase(big['size_ha_max'])})",
                            f"The largest wildfire is {big['title']}, {big['size_ha_max']:,.0f} ha ({CMP.hectare_phrase(big['size_ha_max'])})."))

    quality = [T(f"ข้อมูลดิบ {len(r.raw):,} แถว ผ่านการล้าง 18 ขั้น เหลือใช้วิเคราะห์ {len(pt):,} แถว ลบ {len(r.deleted):,} แยกออก {len(r.set_aside):,} ตรวจผ่าน {n_pass} จาก {len(r.checks)} ข้อ",
                 f"{len(r.raw):,} raw rows went through 18 cleaning steps, leaving {len(pt):,} for analysis; deleted {len(r.deleted):,}, set aside {len(r.set_aside):,}, {n_pass} of {len(r.checks)} checks pass.")]
    if n_sw:
        quality.append(T(f"พิกัดสลับด้านที่แก้ให้ถูก {n_sw} พื้นที่ (ไม่ลบทิ้ง)", f"{n_sw} areas with swapped coordinates were fixed rather than deleted."))
    quality.append(T("ขนาดไฟป่าที่ NASA ส่งมาสองหน่วย (เฮกตาร์ เอเคอร์) แปลงเป็นเฮกตาร์ทั้งหมด", "Wildfire sizes arrive in two units (hectares, acres); all converted to hectares."))

    notes = [T(f"หน่วยงาน {top_src} รายงานเหตุการณ์ {top_src_n / max(n, 1):.0%} ภาพที่เห็นขึ้นกับว่าใครรายงาน ไม่ใช่ภัยทั้งหมดของโลก",
               f"Agency {top_src} reported {top_src_n / max(n, 1):.0%} of events; the picture depends on who reports, not on all hazards in the world."),
             T("จำนวนเหตุการณ์ที่เพิ่มหรือลดอาจมาจากการรายงาน ไม่จำเป็นต้องเป็นภัยที่เพิ่มหรือลดจริง (ไฟป่าดูเหมือนเพิ่มหลายสิบเท่าตั้งแต่ปี 2024 เพราะหน่วยงานเริ่มส่งข้อมูล)",
               "A rise or fall in counts may come from reporting, not from real hazard change (wildfires look dozens of times higher since 2024 only because agencies began sending data)."),
             T("ข้อมูลบอกได้แค่ที่ไหนและเมื่อไร ไม่มีความเสียหายหรือผู้ได้รับผลกระทบ", "The data says where and when only; it has no damage or affected-people figures.")]
    source = T("ที่มา: NASA Earth Observatory Natural Event Tracker (EONET) v3 NASA ระบุว่าไม่ใช่แหล่งทางการสำหรับตำแหน่งและเวลาที่แม่นยำ ใช้ดูภาพรวมเพื่อการศึกษา ไม่ใช่ระบบเตือนภัย",
               "Source: NASA Earth Observatory Natural Event Tracker (EONET) v3. NASA states it is not an official source for exact place and time. For educational overview only, not a warning system.")

    log = i18n.log_en(r.log_df())
    return {
        "title": T("รายงานภัยธรรมชาติประจำวัน", "Daily natural-hazard report"),
        "as_of": f"{now:%d/%m/%Y %H:%M}", "as_of_label": T("ข้อมูลเมื่อ", "Data as of"), "tz": T("เวลาไทย", "Thai time"),
        "mode": v["mode"] if not i18n.is_en() else {"ข้อมูลสด": "Live data", "ไฟล์สำรอง": "Backup file", "ข้อมูลทดสอบ": "Test data",
                                                    "ข้อมูลตัวอย่าง": "Sample data"}.get(v["mode"], v["mode"]),
        "lead": lead, "n": n,
        "kpis": [(T("เหตุการณ์ (90 วัน)", "Events (90 days)"), n), (T("ยังเกิดอยู่", "Ongoing"), open_n),
                 (T("เริ่มใน 7 วันล่าสุด", "Started in 7 days"), new7), (T("อยู่ในอาเซียน", "In ASEAN"), len(asean))],
        "by_type": [(i18n.cat(k), int(c), c / n if n else 0, CATEGORY_COLORS.get(k, CATEGORY_COLORS["อื่น ๆ"])[0]) for k, c in cats.items()],
        "countries": [(i18n.country(k), int(c), (c / pop[k] * 1e6) if pop.get(k) else None) for k, c in ctry.head(30).items()],
        "country_note": T(f"อ่านประเทศได้ {len(known):,} จาก {n:,} เหตุการณ์ จากชื่อเหตุการณ์", f"Country read for {len(known):,} of {n:,} events, from event titles"),
        "highlights": highlights, "quality": quality, "notes": notes, "source": source,
        "generated": f"{dt.datetime.now():%d/%m/%Y %H:%M}", "generated_label": T("สร้างเมื่อ", "Generated"),
        "log": log, "events": thai_columns(ev),
        "h": {k: T(*v_) for k, v_ in {
            "by_type": ("ตามประเภทภัย", "By hazard type"), "countries": ("ประเทศที่มีเหตุการณ์มากที่สุด", "Countries with the most events"),
            "highlights": ("จุดที่น่าสนใจ", "Highlights"), "quality": ("คุณภาพข้อมูล", "Data quality"), "notes": ("อ่านอย่างไรให้ถูก", "How to read this"),
            "country": ("ประเทศ", "Country"), "events": ("เหตุการณ์", "Events"), "share": ("สัดส่วน", "Share"), "type": ("ประเภท", "Type"),
            "per_m": ("ต่อประชากรล้านคน", "Per million people")}.items()},
    }


# ---------------------------------------------------------------- CSV
def build_csv(d: dict | None = None) -> bytes:
    """ตารางยาว 1 ไฟล์ (หมวด, รายการ, ค่า, หมายเหตุ) เปิดใน Excel ได้ภาษาไทยไม่เพี้ยน (UTF-8 มี BOM)"""
    d = d or collect()
    h = d["h"]
    rows = [(T("ข้อมูลทั่วไป", "General"), T("ชื่อรายงาน", "Report"), d["title"], ""),
            (T("ข้อมูลทั่วไป", "General"), d["as_of_label"], d["as_of"], f"{d['tz']} · {d['mode']} · NASA EONET v3"),
            (T("ข้อมูลทั่วไป", "General"), T("ใจความหลัก", "Main point"), d["lead"], "")]
    rows += [(T("ตัวเลขหลัก", "Key numbers"), lab, val, "") for lab, val in d["kpis"]]
    rows += [(h["by_type"], lab, c, f"{s:.1%}") for lab, c, s, _ in d["by_type"]]
    rows += [(h["countries"], name, c, (f"{pm:,.1f} {h['per_m']}" if pm is not None else "")) for name, c, pm in d["countries"][:15]]
    rows += [(h["highlights"], f"{i}", t, "") for i, t in enumerate(d["highlights"], 1)]
    rows += [(h["quality"], f"{i}", t, "") for i, t in enumerate(d["quality"], 1)]
    rows += [(h["notes"], f"{i}", t, "") for i, t in enumerate(d["notes"], 1)]
    rows.append((T("ที่มา", "Source"), "", d["source"], ""))
    df = pd.DataFrame(rows, columns=[T("หมวด", "Section"), T("รายการ", "Item"), T("ค่า", "Value"), T("หมายเหตุ", "Note")])
    return df.to_csv(index=False).encode("utf-8-sig")


# ---------------------------------------------------------------- Excel
def build_xlsx(d: dict | None = None) -> bytes:
    """สมุดงานหลายแผ่น: สรุป (มีกราฟ) · ตามประเภท · ตามประเทศ · ขั้นตอนการล้าง · รายเหตุการณ์ · อ่านอย่างไรให้ถูก"""
    d = d or collect()
    h = d["h"]
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="xlsxwriter", engine_kwargs={"options": {"nan_inf_to_errors": True}}) as xw:
        wb = xw.book
        f_title = wb.add_format({"bold": True, "font_size": 18, "font_color": LIGHT["deep"]})
        f_sub = wb.add_format({"font_color": LIGHT["muted"]})
        f_lead = wb.add_format({"bold": True, "font_size": 13, "text_wrap": True, "valign": "top"})
        f_head = wb.add_format({"bold": True, "bg_color": LIGHT["deep"], "font_color": "#FFFFFF", "border": 1, "text_wrap": True, "valign": "vcenter"})
        f_wrap = wb.add_format({"text_wrap": True, "valign": "top"})
        f_num = wb.add_format({"num_format": "#,##0"})
        f_pct = wb.add_format({"num_format": "0.0%"})
        f_dec = wb.add_format({"num_format": "#,##0.0"})
        f_kv = wb.add_format({"bold": True, "font_size": 14, "font_color": LIGHT["water"], "num_format": "#,##0"})
        f_h2 = wb.add_format({"bold": True, "font_size": 13, "bottom": 2, "bottom_color": LIGHT["water"]})

        # --- สรุป
        ws = wb.add_worksheet(T("สรุป", "Summary"))
        xw.sheets[T("สรุป", "Summary")] = ws
        ws.set_column("A:A", 34); ws.set_column("B:B", 16); ws.set_column("C:H", 14)
        ws.write("A1", d["title"], f_title)
        ws.write("A2", f"{d['as_of_label']} {d['as_of']} ({d['tz']}) · {d['mode']} · NASA EONET v3", f_sub)
        ws.merge_range("A4:H5", d["lead"], f_lead)
        row = 6
        for lab, val in d["kpis"]:
            ws.write(row, 0, lab); ws.write_number(row, 1, val, f_kv); row += 1
        row += 1
        ws.write(row, 0, h["by_type"], f_h2); row += 1
        first = row
        ws.write(row, 0, h["type"], f_head); ws.write(row, 1, h["events"], f_head); ws.write(row, 2, h["share"], f_head); row += 1
        for lab, c, s, _ in d["by_type"]:
            ws.write(row, 0, lab); ws.write_number(row, 1, c, f_num); ws.write_number(row, 2, s, f_pct); row += 1
        last = row - 1
        if last > first:
            ch = wb.add_chart({"type": "bar"})
            ch.add_series({"categories": [T("สรุป", "Summary"), first + 1, 0, last, 0], "values": [T("สรุป", "Summary"), first + 1, 1, last, 1],
                           "fill": {"color": LIGHT["water"]}, "data_labels": {"value": True}, "gap": 60})
            ch.set_legend({"none": True}); ch.set_title({"name": h["by_type"]}); ch.set_y_axis({"reverse": True})
            ch.set_size({"width": 560, "height": 280})
            ws.insert_chart(first - 1, 4, ch)
        row += 1
        for key in ("highlights", "quality", "notes"):
            ws.write(row, 0, h[key], f_h2); row += 1
            for t in d[key]:
                ws.merge_range(row, 0, row, 7, "• " + t, f_wrap); ws.set_row(row, 32); row += 1
            row += 1
        ws.merge_range(row, 0, row + 1, 7, d["source"], f_sub)

        # --- ตามประเภท / ประเทศ
        t1 = pd.DataFrame([(a, b, c) for a, b, c, _ in d["by_type"]], columns=[h["type"], h["events"], h["share"]])
        t1.to_excel(xw, sheet_name=h["by_type"][:31], index=False)
        w1 = xw.sheets[h["by_type"][:31]]
        w1.set_column("A:A", 30); w1.set_column("B:B", 14, f_num); w1.set_column("C:C", 12, f_pct)
        t2 = pd.DataFrame(d["countries"], columns=[h["country"], h["events"], h["per_m"]])
        sn = h["countries"][:31]
        t2.to_excel(xw, sheet_name=sn, index=False)
        w2 = xw.sheets[sn]
        w2.set_column("A:A", 28); w2.set_column("B:B", 14, f_num); w2.set_column("C:C", 22, f_dec)
        w2.write(len(t2) + 2, 0, d["country_note"], f_sub)

        # --- ขั้นตอนการล้าง
        lg = d["log"][["ขั้น", "ชื่อขั้น", "แถวก่อน", "แถวหลัง", "ลบ", "แยกออก", "แก้ค่า", "ผลรอบนี้", "เหตุผล"]].copy()
        lg.columns = [T("ขั้น", "Step"), T("ชื่อขั้น", "Step name"), T("แถวก่อน", "Rows before"), T("แถวหลัง", "Rows after"), T("ลบ", "Deleted"),
                      T("แยกออก", "Set aside"), T("แก้ค่า", "Changed"), T("ผลรอบนี้", "This run"), T("เหตุผล", "Why")]
        sn = T("ขั้นตอนการล้าง", "Cleaning steps")
        lg.to_excel(xw, sheet_name=sn, index=False)
        w3 = xw.sheets[sn]
        w3.set_column("A:A", 7); w3.set_column("B:B", 36, f_wrap); w3.set_column("C:G", 12, f_num); w3.set_column("H:H", 48, f_wrap); w3.set_column("I:I", 60, f_wrap)

        # --- รายเหตุการณ์
        ev = d["events"].copy()
        for col in ev.columns:
            if isinstance(ev[col].dtype, pd.DatetimeTZDtype):
                ev[col] = ev[col].dt.strftime("%Y-%m-%d %H:%M")
        sn = T("รายเหตุการณ์", "Events")
        ev.to_excel(xw, sheet_name=sn, index=False)
        w4 = xw.sheets[sn]
        w4.freeze_panes(1, 2); w4.autofilter(0, 0, len(ev), len(ev.columns) - 1)
        w4.set_column(0, len(ev.columns) - 1, 16)
        w4.write(len(ev) + 2, 0, T("ช่องว่าง = ไม่มีค่าในข้อมูล ไม่ใช่ 0 เวลาเป็นเวลาไทย", "An empty cell = no value in the data, not 0. Times are Thai time."), f_sub)

        for sh in xw.sheets.values():
            sh.set_row(0, 22) if sh.name != T("สรุป", "Summary") else None
    return buf.getvalue()


# ---------------------------------------------------------------- HTML
def _bars_svg(items, width: int = 640) -> str:
    if not items:
        return ""
    mx = max(v for _, v, _ in items) or 1
    row, pad_l = 30, 190
    out = [f'<svg viewBox="0 0 {width} {row * len(items) + 8}" width="100%" role="img" aria-label="chart">']
    for i, (lab, val, col) in enumerate(items):
        y = i * row + 4
        w = max(2, (width - pad_l - 70) * val / mx)
        out.append(f'<text x="{pad_l - 10}" y="{y + 18}" text-anchor="end" font-size="14" fill="#1A2233">{_e(lab)}</text>'
                   f'<rect x="{pad_l}" y="{y + 3}" width="{w:.0f}" height="20" rx="4" fill="{col}"/>'
                   f'<text x="{pad_l + w + 8:.0f}" y="{y + 18}" font-size="14" fill="#5A6272">{val:,}</text>')
    return "".join(out) + "</svg>"


def build_html(d: dict | None = None) -> str:
    d = d or collect()
    h, c = d["h"], LIGHT
    css = f"""body{{font-family:'IBM Plex Sans Thai','Noto Sans Thai',Tahoma,sans-serif;color:{c['text']};background:#fff;max-width:900px;margin:24px auto;padding:0 18px;line-height:1.65}}
h1{{font-size:28px;margin:0}} h2{{font-size:20px;margin:26px 0 8px;border-left:5px solid {c['water']};padding-left:10px}}
.sub{{color:{c['muted']};font-size:14px}} .lead{{font-size:20px;font-weight:600;margin:14px 0}}
.kpis{{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin:12px 0}} .k{{border:1px solid #ddd;border-radius:12px;padding:10px 12px}}
.k b{{display:block;font-size:26px;color:{c['deep']}}} .k span{{color:{c['muted']};font-size:13px}}
table{{border-collapse:collapse;width:100%;font-size:14px}} td,th{{border-bottom:1px solid #e5e5e5;padding:6px 8px;text-align:left}}
.box{{background:{c['water_soft']};border-radius:12px;padding:12px 16px;margin:10px 0}} .foot{{color:{c['muted']};font-size:12.5px;margin-top:28px;border-top:1px solid #ddd;padding-top:10px}}
@media print{{body{{margin:0}} .k{{break-inside:avoid}} h2{{break-after:avoid}}}}"""
    ul = lambda xs: "<ul>" + "".join(f"<li>{_e(x)}</li>" for x in xs) + "</ul>"
    kp = "".join(f'<div class="k"><b>{val:,}</b><span>{_e(lab)}</span></div>' for lab, val in d["kpis"])
    ctab = "".join(f"<tr><td>{_e(k)}</td><td>{c_:,}</td></tr>" for k, c_, _ in d["countries"][:5])
    return f"""<!doctype html><html lang="{'en' if i18n.is_en() else 'th'}"><head><meta charset="utf-8"><title>{_e(d['title'])} {d['as_of'][:10]}</title><style>{css}</style></head><body>
<h1>{_e(d['title'])}</h1><div class="sub">{_e(d['as_of_label'])} {d['as_of']} ({_e(d['tz'])}) · {_e(d['mode'])} · NASA EONET v3</div>
<p class="lead">{_e(d['lead'])}</p><div class="kpis">{kp}</div>
<h2>{_e(h['by_type'])}</h2>{_bars_svg([(a, b, col) for a, b, _, col in d['by_type']])}
<h2>{_e(h['countries'])}</h2><table><tr><th>{_e(h['country'])}</th><th>{_e(h['events'])}</th></tr>{ctab}</table><div class="sub">{_e(d['country_note'])}</div>
<h2>{_e(h['highlights'])}</h2>{ul(d['highlights'])}<h2>{_e(h['quality'])}</h2><div class="box">{ul(d['quality'])}</div>
<h2>{_e(h['notes'])}</h2>{ul(d['notes'])}
<div class="foot">{_e(d['source'])}<br>{_e(d['generated_label'])} {d['generated']}</div></body></html>"""


# ---------------------------------------------------------------- PDF
def build_pdf(d: dict | None = None) -> bytes:
    """PDF A4 ภาษาไทยด้วยฟอนต์ TH SarabunPSK ที่แนบในโปรเจกต์ (assets/fonts) 1–2 หน้า"""
    from reportlab.graphics.shapes import Drawing, Rect, String
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    d = d or collect()
    h = d["h"]
    for name, fn in (("THS", "THSarabun-Regular.ttf"), ("THS-B", "THSarabun-Bold.ttf")):
        if name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(name, str(FONT_DIR / fn)))
    pdfmetrics.registerFontFamily("THS", normal="THS", bold="THS-B", italic="THS", boldItalic="THS-B")
    col = lambda hx: colors.HexColor(hx)
    deep, water, muted = col(LIGHT["deep"]), col(LIGHT["water"]), col(LIGHT["muted"])

    body = ParagraphStyle("b", fontName="THS", fontSize=13.5, leading=16.5, alignment=TA_LEFT, textColor=col(LIGHT["text"]))
    small = ParagraphStyle("s", parent=body, fontSize=12, leading=15, textColor=muted)
    lead = ParagraphStyle("l", parent=body, fontName="THS-B", fontSize=16, leading=20, spaceBefore=4, spaceAfter=6)
    title = ParagraphStyle("t", parent=body, fontName="THS-B", fontSize=26, leading=30, textColor=deep)
    h2 = ParagraphStyle("h2", parent=body, fontName="THS-B", fontSize=16, leading=19, textColor=deep, spaceBefore=8, spaceAfter=3)
    cell = ParagraphStyle("c", parent=body, fontSize=13, leading=16)
    p = lambda t, st=body: Paragraph(_e(t), st)

    story = [p(d["title"], title), p(f"{d['as_of_label']} {d['as_of']} ({d['tz']}) · {d['mode']} · NASA EONET v3", small), p(d["lead"], lead)]

    kcells = [[Paragraph(f'<font name="THS-B" size="22" color="{LIGHT["deep"]}">{val:,}</font>', body), ] for _, val in d["kpis"]]
    kt = Table([[Paragraph(f'<font name="THS-B" size="22" color="{LIGHT["deep"]}">{val:,}</font><br/><font size="12" color="{LIGHT["muted"]}">{_e(lab)}</font>', body)
                 for lab, val in d["kpis"]]], colWidths=[43 * mm] * 4)
    kt.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, col("#CCCCCC")), ("INNERGRID", (0, 0), (-1, -1), 0.6, col("#CCCCCC")),
                            ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    story += [kt, p(h["by_type"], h2)]

    items = d["by_type"][:6]
    bar_h = 18
    dr = Drawing(170 * mm, bar_h * len(items) + 6)
    mx = max((c_ for _, c_, _, _ in items), default=1) or 1
    for i, (lab, c_, _s, hx) in enumerate(items):
        y = (len(items) - 1 - i) * bar_h + 4
        w = max(2, 95 * mm * c_ / mx)
        dr.add(String(48 * mm, y + 5, lab, fontName="THS", fontSize=13, textAnchor="end", fillColor=col(LIGHT["text"])))
        dr.add(Rect(51 * mm, y, w, 14, fillColor=col(hx), strokeColor=None))
        dr.add(String(51 * mm + w + 3, y + 3, f"{c_:,}", fontName="THS", fontSize=12, fillColor=muted))
    story.append(dr)

    story.append(p(h["countries"], h2))
    rows = [[Paragraph(f'<font name="THS-B">{_e(h["country"])}</font>', cell), Paragraph(f'<font name="THS-B">{_e(h["events"])}</font>', cell),
             Paragraph(f'<font name="THS-B">{_e(h["per_m"])}</font>', cell)]]
    for name, c_, pm in d["countries"][:6]:
        rows.append([Paragraph(_e(name), cell), Paragraph(f"{c_:,}", cell), Paragraph("-" if pm is None else f"{pm:,.1f}", cell)])
    ct = Table(rows, colWidths=[80 * mm, 40 * mm, 52 * mm])
    ct.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), col("#F3EDE6")), ("LINEBELOW", (0, 0), (-1, -1), 0.4, col("#DDDDDD")),
                            ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    story += [ct, p(d["country_note"], small)]

    def bullets(key):
        return [Paragraph("• " + _e(t), body) for t in d[key]]

    story += [p(h["highlights"], h2)] + bullets("highlights")
    qbox = Table([[bullets("quality")]], colWidths=[172 * mm])
    qbox.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), col(LIGHT["water_soft"])), ("LEFTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 6)]))
    story += [KeepTogether([p(h["quality"], h2), qbox]), KeepTogether([p(h["notes"], h2)] + bullets("notes")), Spacer(1, 8), p(d["source"], small),
              p(f"{d['generated_label']} {d['generated']}", small)]

    buf = io.BytesIO()

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("THS", 11)
        canvas.setFillColor(muted)
        canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"{d['title']} · {doc.page}")
        canvas.restoreState()

    SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=13 * mm, bottomMargin=16 * mm,
                      title=d["title"], author="NASA EONET dashboard").build(story, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()


def build(*args, **kw) -> str:        # ชื่อเดิม (HTML) ยังใช้ได้
    return build_html(*args, **kw)
