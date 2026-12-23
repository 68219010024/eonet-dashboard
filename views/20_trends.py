"""แนวโน้มและฤดูกาล: เทียบ 30 วัน วันที่ผิดปกติ ฤดูกาลรายเดือน รายปี และอายุเหตุการณ์"""
import numpy as np
import pandas as pd
import streamlit as st

from core import charts as K
from core import clean as C
from core import data as D
from core import i18n, ui
from core.i18n import T
from core.theme import cat_color

NAME = "แนวโน้มและฤดูกาล"
ui.page(NAME)
ui.filters(NAME)
r = D.result()
ev = r.events
now = r.fetched_at

# ---------------------------------------------------------------- เทียบ 30 วันล่าสุดกับ 30 วันก่อนหน้า
last = ev[ev["first_date"] >= now - pd.Timedelta(days=30)]
prev = ev[(ev["first_date"] >= now - pd.Timedelta(days=60)) & (ev["first_date"] < now - pd.Timedelta(days=30))]
cats = sorted(set(ev["category_th"]))
cmp_ = pd.DataFrame({"cat": cats})
cmp_["prev"] = [int((prev["category_th"] == c).sum()) for c in cats]
cmp_["last"] = [int((last["category_th"] == c).sum()) for c in cats]
cmp_["delta"] = cmp_["last"] - cmp_["prev"]
cmp_["pct"] = np.where(cmp_["prev"] > 0, cmp_["delta"] / cmp_["prev"].where(cmp_["prev"] > 0) * 100, np.nan)
a_n, b_n = len(last), len(prev)
chg = (a_n / b_n - 1) * 100 if b_n else None
big = cmp_.reindex(cmp_["delta"].abs().sort_values(ascending=False).index).iloc[0]
word_th = "เพิ่มขึ้น" if (chg or 0) >= 0 else "ลดลง"
word_en = "up" if (chg or 0) >= 0 else "down"
ui.hero(T("สถานการณ์ · แนวโน้มและฤดูกาล", "Situation · Trends & seasons"),
        T(f"30 วันล่าสุดมีเหตุการณ์เริ่มใหม่ {a_n:,} เหตุการณ์ " + (f"{word_th} {abs(chg):.0f}% จาก 30 วันก่อนหน้า ({b_n:,})" if chg is not None else "ไม่มีข้อมูล 30 วันก่อนหน้าให้เทียบ"),
          f"The last 30 days had {a_n:,} newly started events" + (f", {word_en} {abs(chg):.0f}% from the previous 30 days ({b_n:,})" if chg is not None else "; no earlier 30 days to compare")),
        T(f"แปลว่า: ประเภทที่เปลี่ยนมากที่สุดคือ {i18n.cat(big['cat'])} ({int(big['delta']):+,}) แต่จำนวนที่เปลี่ยนอาจมาจากการที่หน่วยงานรายงานมากขึ้นหรือน้อยลง ไม่จำเป็นต้องเป็นภัยที่เพิ่มหรือลดจริง",
          f"Meaning: the biggest change is {i18n.cat(big['cat'])} ({int(big['delta']):+,}), but a change in counts can come from agencies reporting more or less, not necessarily from real hazard changes."))

t_cmp, t_anom, t_season, t_year, t_life = st.tabs([
    T("↔ เทียบ 30 วัน", "↔ 30-day comparison"), T("⚡ วันที่ผิดปกติ", "⚡ Unusual days"), T("🗓 ฤดูกาลรายเดือน", "🗓 Monthly seasons"),
    T("📈 รายปีและความครอบคลุม", "📈 Yearly & coverage"), T("⏳ อายุเหตุการณ์", "⏳ Event lifespan")])

# ---------------------------------------------------------------- เทียบ
with t_cmp:
    show = cmp_.copy()
    show["cat"] = show["cat"].map(i18n.cat)
    show.columns = [T("ประเภท", "Type"), T("30 วันก่อนหน้า", "Previous 30 days"), T("30 วันล่าสุด", "Last 30 days"), T("เปลี่ยน", "Change"), T("เปลี่ยน (%)", "Change (%)")]
    K.show(K.barh([i18n.cat(c) for c in cmp_["cat"]], cmp_["delta"], T("เหตุการณ์ที่เปลี่ยนจาก 30 วันก่อนหน้า", "Change in events vs the previous 30 days"),
                  colors=[cat_color(c) for c in cmp_["cat"]], fmt="{:+,.0f}"))
    ui.table(show, height=260, fmt={show.columns[4]: "{:+,.0f}"})
    ui.explain(T(f"รวม {a_n:,} เทียบ {b_n:,} เหตุการณ์", f"Total {a_n:,} vs {b_n:,} events"),
               T("ประเภทที่มีเหตุการณ์น้อย (ไม่กี่ครั้ง) เปลี่ยนเป็นเปอร์เซ็นต์ได้มากแม้เปลี่ยนแค่ 1-2 ครั้ง ดูจำนวนควบคู่กับเปอร์เซ็นต์",
                 "Types with few events can swing a lot in percent from just 1-2 events; read counts together with percent."),
               T("อย่าสรุปว่าภัยเพิ่มขึ้นจากตัวเลขนี้อย่างเดียว ดูแท็บรายปีและความครอบคลุมก่อน", "Do not conclude a hazard increased from this alone; check the yearly and coverage tab first."),
               n=a_n + b_n, limit=T("นับตามวันของจุดแรกของแต่ละเหตุการณ์ เวลาไทย", "Counted by each event's first point, Thai time."))

# ---------------------------------------------------------------- วันผิดปกติ
with t_anom:
    d = ev.assign(day=ev["first_date"].dt.tz_localize(None).dt.normalize())
    d = d[d["first_date"] >= now - pd.Timedelta(days=D.DAYS)]
    cnt = d.groupby("day").size()
    full = pd.date_range(cnt.index.min(), cnt.index.max(), freq="D")
    cnt = cnt.reindex(full, fill_value=0)
    med = float(cnt.median())
    mad = float((cnt - med).abs().median())
    scale = mad / 0.6745 if mad > 0 else float(cnt.std() or 1)
    z = (cnt - med) / scale
    flag = z[z > 3.5]
    thr = med + 3.5 * scale
    daily = d.groupby(["day", "category_th"]).size().rename("n").reset_index()
    fig = K.stacked_daily(daily, "day", "category_th", T("เหตุการณ์ที่เริ่ม", "Events started"), height=340)
    fig.add_hline(y=thr, line=dict(color="#B3362F", dash="dash"), annotation_text=T("เกณฑ์ผิดปกติ", "Unusual threshold"))
    K.show(fig)
    if len(flag):
        rows = []
        for day, zz in flag.sort_values(ascending=False).items():
            dd = d[d["day"] == day]
            tc = dd["category_th"].value_counts()
            ctry = dd["country"].dropna().value_counts()
            rows.append({T("วันที่", "Date"): day.strftime("%d/%m/%Y"), T("เหตุการณ์", "Events"): int(cnt[day]),
                         T("เท่าของวันปกติ", "× normal day"): round(cnt[day] / max(med, 1), 1),
                         T("ประเภทหลัก", "Main type"): i18n.cat(tc.index[0]) + f" ({int(tc.iloc[0])})",
                         T("ประเทศหลัก", "Main country"): (i18n.country(ctry.index[0]) + f" ({int(ctry.iloc[0])})") if len(ctry) else "-"})
        ui.table(pd.DataFrame(rows), height=260)
    else:
        st.info(T("ไม่มีวันที่ผิดปกติทางสถิติใน 90 วันล่าสุด", "No statistically unusual day in the last 90 days."))
    ui.explain(T(f"วันปกติมี {med:,.0f} เหตุการณ์ (ค่ากลาง) พบ {len(flag)} วันที่สูงผิดปกติ", f"A normal day has {med:,.0f} events (median); {len(flag)} unusually high days found"),
               T("เกณฑ์ใช้ค่ากลางและ MAD (ทนต่อค่าสุดโต่ง) วันที่เกิน 3.5 หน่วยถือว่าผิดปกติ มักเป็นการรายงานเป็นชุดจากหน่วยงานเดียว",
                 "The rule uses the median and MAD (robust to extremes); days beyond 3.5 units count as unusual, often one agency reporting in a batch."),
               T("ดูประเทศและประเภทหลักของวันนั้น ก่อนตีความว่าเป็นภัยใหญ่", "Check the main country and type of that day before reading it as a big event."),
               n=len(d), limit=T("เกณฑ์ทางสถิติ ไม่ใช่การประเมินความรุนแรง", "A statistical rule, not a severity assessment."))

# ---------------------------------------------------------------- ฤดูกาล + รายปี (ใช้สถิติย้อนหลัง)
hist, meta = D.history()
STABLE_FROM = {"wildfires": 2024, "floods": 2025}     # ก่อนปีนี้หน่วยงานหลักยังไม่รายงานประเภทนี้ ดูแท็บรายปีและความครอบคลุม
cur = pd.Period(now.tz_convert("UTC").strftime("%Y-%m"), "M")
if hist is not None:
    h = hist.copy()
    h["p"] = pd.PeriodIndex(h["month"], freq="M")
    h = h[h["p"] < cur]                                  # ตัดเดือนปัจจุบันที่ยังไม่ครบ
    h["year"] = h["p"].dt.year
    h["m"] = h["p"].dt.month
    h["cat_th"] = h["category"].map(C.CATEGORY_TH).fillna(C.OTHER_TH)
    built = (meta.get("built_at") or "")[:10]

with t_season:
    if hist is None:
        st.info(T("ยังไม่มีสถิติย้อนหลัง รัน python tools/build_history.py หนึ่งครั้งเพื่อสร้าง data/history_monthly.csv",
                  "No history yet. Run python tools/build_history.py once to build data/history_monthly.csv."))
    else:
        order = h.groupby("category").events.sum().sort_values(ascending=False)
        order = order[order > 100].index.tolist()
        pick = st.selectbox(T("ประเภทภัย", "Hazard type"), order, key="season_cat",
                            format_func=lambda c: i18n.cat(C.CATEGORY_TH.get(c, c)) if c in C.CATEGORY_TH else c)
        only_stable = st.checkbox(T("ใช้เฉพาะปีที่การรายงานครอบคลุมเสถียร (แนะนำ)", "Only years with stable reporting coverage (recommended)"),
                                  value=True, key="season_stable")
        sub = h[h["category"] == pick]
        y0 = STABLE_FROM.get(pick, int(sub["year"].min())) if only_stable else int(sub["year"].min())
        sub = sub[sub["year"] >= y0]
        mon = sub.groupby(["year", "m"])["events"].sum().rename("n").reset_index()
        years = sorted(mon["year"].unique())
        if len(years) == 0 or mon["n"].sum() == 0:
            st.info(T("ไม่มีข้อมูลพอ", "Not enough data."))
        else:
            avg = mon.groupby("m")["n"].mean().reindex(range(1, 13), fill_value=0)
            peak_m = int(avg.idxmax())
            months_th = ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."]
            months_en = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
            mlab = months_en if i18n.is_en() else months_th
            st.markdown(T(f"**เดือนที่มีเหตุการณ์เฉลี่ยสูงสุด: {mlab[peak_m - 1]}** (เฉลี่ย {avg.max():,.0f} เหตุการณ์ต่อเดือน ปี {years[0]} ถึง {years[-1]})",
                          f"**Peak month: {mlab[peak_m - 1]}** (average {avg.max():,.0f} events per month, {years[0]} to {years[-1]})"))
            K.show(K.lines(mon, "m", "n", "year", T("เหตุการณ์ต่อเดือน", "Events per month"), T("เดือน", "Month"),
                           xticks=list(range(1, 13)), ticktext=mlab))
            K.show(K.bars(mlab, avg.values, T("ค่าเฉลี่ยต่อเดือน", "Monthly average"), color=cat_color(C.CATEGORY_TH.get(pick, "")) if pick in C.CATEGORY_TH else None, height=260))
            ui.explain(T(f"เหตุการณ์ประเภทนี้สูงสุดช่วงเดือน {mlab[peak_m - 1]} ของทุกปี", f"This type peaks around {mlab[peak_m - 1]} every year"),
                       T("แพทเทิร์นที่ซ้ำกันทุกปีบ่งชี้ฤดูกาล เช่น ฤดูไต้ฝุ่นหรือฤดูไฟป่า ส่วนเส้นที่ต่างกันมากระหว่างปีอาจมาจากการรายงาน",
                         "A repeating pattern suggests a season, such as typhoon or fire season; lines that differ a lot between years may come from reporting."),
                       T("ใช้วางแผนเตรียมความพร้อมตามช่วงเดือน แต่ตรวจกับหน่วยงานของประเทศนั้นเสมอ", "Use it for seasonal preparedness, but always check the national agency."),
                       n=int(mon["n"].sum()), period=f"{years[0]}-{years[-1]}",
                       limit=T(f"นับจากสถิติรายเดือน (อัปเดต {built}) ยังไม่ผ่านการล้าง 18 ขั้น ตัดเดือนปัจจุบันที่ยังไม่ครบ",
                               f"Counted from monthly statistics (updated {built}), not yet through the 18 cleaning steps; the unfinished current month is dropped."))

with t_year:
    if hist is None:
        st.info(T("ยังไม่มีสถิติย้อนหลัง", "No history yet."))
    else:
        hy = h[h["year"] >= 2015]
        ysum = hy.groupby(["year", "cat_th"])["events"].sum().rename("n").reset_index()
        ysum["cat_th"] = ysum["cat_th"].map(i18n.cat)
        ysum["year"] = ysum["year"].astype(str)
        st.markdown(T("**จำนวนเหตุการณ์ต่อปีแยกตามประเภท**", "**Events per year by type**"))
        K.show(K.stacked_bars(ysum, "year", "cat_th", "n", T("เหตุการณ์", "Events"),
                              colors={k: cat_color(k) for k in ysum["cat_th"].unique()}))
        w = hy[hy["category"] == "wildfires"].groupby("year")["events"].sum()
        jump = (w.get(2024, 0) / max(w.get(2023, 1), 1))
        st.warning(T(f"⚠ อย่าอ่านว่าไฟป่าเพิ่มขึ้น {jump:,.0f} เท่าตั้งแต่ปี 2024 ตัวเลขกระโดดเพราะหน่วยงาน (GDACS, IRWIN) เริ่มส่งไฟป่าเข้า EONET จำนวนมาก "
                     f"ไม่ใช่ไฟป่าเพิ่มขึ้นจริง น้ำท่วมก็เพิ่งปรากฏในข้อมูลปี 2025 ส่วนพายุและภูเขาไฟคงที่ทุกปี จึงเทียบข้ามปีได้",
                     f"⚠ Do not read this as wildfires growing {jump:,.0f}× since 2024. The jump happens because agencies (GDACS, IRWIN) began sending many wildfires into EONET, "
                     "not because there were more fires. Floods only appear from 2025. Storms and volcanoes are stable year to year, so they can be compared across years."))
        st.markdown(T("**ใครเป็นผู้รายงาน แต่ละปี (สัดส่วน)**", "**Who reports, by year (share)**"))
        top_src = hy.groupby("source")["events"].sum().sort_values(ascending=False).head(6).index
        ss = hy[hy["source"].isin(top_src)].groupby(["year", "source"])["events"].sum().rename("n").reset_index()
        ss["year"] = ss["year"].astype(str)
        K.show(K.stacked_bars(ss, "year", "source", "n", T("สัดส่วน (%)", "Share (%)"), percent=True))
        stable = hy[hy["category"].isin(["severeStorms", "volcanoes"])].groupby(["year", "cat_th"])["events"].sum().rename("n").reset_index()
        stable["cat_th"] = stable["cat_th"].map(i18n.cat)
        st.markdown(T("**ประเภทที่เทียบข้ามปีได้: พายุและภูเขาไฟ**", "**Types that can be compared across years: storms and volcanoes**"))
        K.show(K.lines(stable, "year", "n", "cat_th", T("เหตุการณ์ต่อปี", "Events per year"), T("ปี", "Year"),
                       colors={k: cat_color(k) for k in stable["cat_th"].unique()}, xticks=sorted(stable["year"].unique()),
                       ticktext=[str(y) for y in sorted(stable["year"].unique())]))
        ui.explain(T("พายุอยู่ราว 74 ถึง 103 ลูกต่อปี คงที่ ส่วนไฟป่ากับน้ำท่วมเปลี่ยนตามการรายงาน",
                     "Storms sit at about 74 to 103 a year, steady; wildfires and floods change with reporting."),
                   T("แนวโน้มระยะยาวที่เชื่อได้จึงมีเฉพาะประเภทที่หน่วยงานรายงานสม่ำเสมอ", "Only types with steady reporting give a trustworthy long-term trend."),
                   T("ถ้าจะเทียบปีต่อปี ใช้พายุหรือภูเขาไฟ หรือเทียบเฉพาะช่วงที่การรายงานคงที่", "For year-on-year comparison use storms or volcanoes, or only periods with steady reporting."),
                   n=int(hy["events"].sum()), period=f"{int(hy['year'].min())}-{int(hy['year'].max())}",
                   limit=T("สถิติรายเดือนยังไม่ผ่านการล้าง 18 ขั้น นับตามเดือนของจุดแรก", "Monthly statistics have not been through the 18 cleaning steps; counted by the month of the first point."))

# ---------------------------------------------------------------- อายุเหตุการณ์
with t_life:
    g = ev.groupby("category_th").agg(n=("id", "size"), med=("duration_days", "median"), p90=("duration_days", lambda s: s.quantile(.9)),
                                      open_=("status_th", lambda s: (s == "ยังเกิดอยู่").mean() * 100)).reset_index().sort_values("n", ascending=False)
    t = g.copy()
    t["category_th"] = t["category_th"].map(i18n.cat)
    t.columns = [T("ประเภท", "Type"), T("เหตุการณ์", "Events"), T("ค่ากลางระยะเวลา (วัน)", "Median duration (days)"),
                 T("90% จบภายใน (วัน)", "90% end within (days)"), T("ยังเกิดอยู่ (%)", "Still ongoing (%)")]
    ui.table(t, height=260, fmt={t.columns[2]: "{:,.1f}", t.columns[3]: "{:,.1f}", t.columns[4]: "{:,.0f}"})
    pk = st.selectbox(T("ดูการกระจายระยะเวลาของประเภท", "See the duration spread of type"), g["category_th"].tolist(), key="life_cat",
                      format_func=i18n.cat)
    vals = ev[ev["category_th"] == pk]["duration_days"].dropna()
    vals = vals[vals <= vals.quantile(.99)] if len(vals) > 20 else vals
    K.show(K.histogram(vals, T("ระยะเวลา (วัน)", "Duration (days)"), nbins=30, color=cat_color(pk)))
    fire = g[g["category_th"].map(lambda x: x in ("ไฟป่า", "Wildfires"))]
    ui.explain(T("ไฟป่าส่วนใหญ่จบภายในไม่กี่วัน ส่วนน้ำแข็งทะเลถูกติดตามยาวเป็นปี", "Most wildfires end within days, while sea ice is tracked for years."),
               T("ค่ากลางบอกอายุปกติ ส่วน 90% จบภายในบอกว่าเหตุการณ์ยาวผิดปกติเริ่มที่เท่าไร", "The median gives the typical life; the 90% mark shows where unusually long events begin."),
               T("เหตุการณ์ที่ยังเกิดอยู่นานเกินช่วง 90% ควรถูกจับตา", "Events still ongoing past the 90% mark deserve attention."),
               n=len(ev), limit=T("ระยะเวลา = วันสิ้นสุด (หรือจุดล่าสุดถ้ายังไม่จบ) ลบจุดแรก ตัดค่าสูงสุด 1% ออกจากกราฟเพื่อให้อ่านง่าย",
                                  "Duration = end date (or last point if not ended) minus first point; the top 1% is trimmed from the chart for readability."))
