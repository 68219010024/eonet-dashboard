"""รายประเทศ: อันดับ โปรไฟล์ประเทศ อาเซียน และทวีป (ประเทศอ่านจากชื่อเหตุการณ์ ดู core/geo.py)"""
import pandas as pd
import streamlit as st

from core import charts as K
from core import data as D
from core import geo, ui
from core import i18n
from core.i18n import T
from core.theme import cat_color

NAME = "รายประเทศ"
ui.page(NAME)
ev, pt = ui.filters(NAME)

pop = D.population()
known = ev[ev["country"].notna()]


def cn(c):
    return i18n.country(c)


def per_million(country, n):
    p = pop.get(country)
    return (n / p * 1e6) if p else None


if not ui.guard_empty(known):
    byc = known["country"].value_counts()
    top, top_n = byc.index[0], int(byc.iloc[0])
    share_known = len(known) / len(ev)
    ui.hero(T("สถานการณ์ · รายประเทศ", "Situation · By country"),
            T(f"อ่านประเทศได้ {len(known):,} จาก {len(ev):,} เหตุการณ์ ({share_known:.0%}) ครอบคลุม {len(byc):,} ประเทศ "
              f"{cn(top)} มีมากที่สุด {top_n:,} เหตุการณ์ ({top_n / len(known):.0%} ของที่อ่านประเทศได้)",
              f"Country could be read for {len(known):,} of {len(ev):,} events ({share_known:.0%}), covering {len(byc):,} countries. "
              f"{cn(top)} has the most with {top_n:,} events ({top_n / len(known):.0%} of those)"),
            T("แปลว่า: ประเทศที่มีเหตุการณ์มากไม่ได้แปลว่าเสี่ยงที่สุด เพราะขึ้นกับขนาดประเทศและว่าหน่วยงานไหนรายงาน "
              "จึงมีมุมมองต่อประชากรล้านคนช่วยเทียบ",
              "Meaning: a country with many events is not necessarily the riskiest, because counts depend on country size and which "
              "agency reports. A per-million-people view helps to compare."))

    t_rank, t_prof, t_asean, t_cont = st.tabs([T("🏆 อันดับประเทศ", "🏆 Ranking"), T("🔎 โปรไฟล์ประเทศ", "🔎 Country profile"),
                                              T("🌏 อาเซียน", "🌏 ASEAN"), T("🌍 ทวีปและมหาสมุทร", "🌍 Continents & oceans")])

    # ---------------------------------------------------------------- อันดับ
    with t_rank:
        basis = st.segmented_control(T("นับแบบ", "Count by"), ["n", "pm"], default="n", key="rank_basis",
                                     format_func=lambda v: {"n": T("จำนวนเหตุการณ์", "Number of events"),
                                                            "pm": T("ต่อประชากรล้านคน", "Per million people")}.get(v, v))
        g = known.groupby("country").size().rename("n").reset_index()
        g["pm"] = [per_million(c, n) for c, n in zip(g["country"], g["n"])]
        use_pm = basis == "pm"
        gg = g.dropna(subset=["pm"]) if use_pm else g
        gg = gg.sort_values("pm" if use_pm else "n", ascending=False).head(15)
        if use_pm:
            st.caption(T("ประชากรจาก World Bank (ปีล่าสุดที่มี) ประเทศเล็กที่มีเหตุการณ์ไม่กี่ครั้งอาจขึ้นอันดับสูงเพราะตัวหารน้อย",
                         "Population from the World Bank (latest year available). Small countries with a few events can rank high because the divisor is small."))
        K.show(K.barh([cn(c) for c in gg["country"]], gg["pm" if use_pm else "n"],
                      T("เหตุการณ์ต่อประชากรล้านคน", "Events per million people") if use_pm else T("เหตุการณ์", "Events"),
                      fmt="{:,.1f}" if use_pm else "{:,.0f}"))
        top20 = byc.head(20).index
        mix = known[known["country"].isin(top20)].groupby(["country", "category_th"]).size().rename("n").reset_index()
        t = mix.pivot_table(index="country", columns="category_th", values="n", aggfunc="sum", fill_value=0)
        t["รวม"] = t.sum(axis=1)
        t = t.sort_values("รวม", ascending=False).reset_index()
        t["country"] = t["country"].map(cn)
        t = t.rename(columns={"country": T("ประเทศ", "Country"), "รวม": T("รวม", "Total")})
        st.markdown(T("**20 ประเทศแรก แยกตามประเภทภัย**", "**Top 20 countries by hazard type**"))
        ui.table(t, height=420)
        ui.download(t, "อันดับประเทศ")
        with st.expander(T("▶ แข่งอันดับประเทศ: เล่นย้อนหลังตามเหตุการณ์สะสม", "▶ Country race: replay by cumulative events"), expanded=False):
            st.caption(T("กด ▶ ใต้กราฟเพื่อดูว่าประเทศไหนแซงขึ้นมาเมื่อไร นับตามวันที่เหตุการณ์เริ่ม เฉพาะประเทศที่อ่านได้",
                         "Press ▶ under the chart to see when each country overtakes others, counted by the day an event started, only for countries that could be read."))
            K.show(K.country_race(known, labeler=cn))
        ui.explain(T(f"{cn(top)} นำด้วย {top_n:,} เหตุการณ์ ประเทศอันดับสองคือ {cn(byc.index[1]) if len(byc) > 1 else '-'}",
                     f"{cn(top)} leads with {top_n:,} events; second is {cn(byc.index[1]) if len(byc) > 1 else '-'}"),
                   T("อันดับตามจำนวนสะท้อนทั้งความถี่ของภัย ขนาดประเทศ และความพร้อมของหน่วยงานที่รายงาน",
                     "A count ranking reflects hazard frequency, country size, and how well agencies report."),
                   T("เปรียบเทียบสองมุมมอง (จำนวนกับต่อประชากร) ก่อนสรุปว่าประเทศไหนเสี่ยงกว่า",
                     "Compare both views (count and per-capita) before concluding which country is more at risk."),
                   n=len(known), limit=T("ประเทศอ่านจากชื่อเหตุการณ์ พายุและภูเขาน้ำแข็งไม่นับรวม (ดูแท็บทวีปและมหาสมุทร)",
                                         "Country is read from event titles; storms and icebergs are not included (see the oceans tab)."))

    # ---------------------------------------------------------------- โปรไฟล์ประเทศ
    with t_prof:
        opts = byc.index.tolist()
        default = opts.index("Thailand") if "Thailand" in opts else 0
        pick = st.selectbox(T("ประเทศ", "Country"), opts, index=default, key="prof_country",
                            format_func=lambda c: cn(c) if c in byc.index else c)
        sub = known[known["country"] == pick]
        open_n = int((sub["status_th"] == "ยังเกิดอยู่").sum())
        pm = per_million(pick, len(sub))
        ui.kpis([
            dict(label=T("เหตุการณ์", "Events"), value=f"{len(sub):,}", unit=T(f"{len(sub) / len(known):.1%} ของที่อ่านประเทศได้", f"{len(sub) / len(known):.1%} of those with a country")),
            dict(label=T("ยังเกิดอยู่", "Ongoing"), value=f"{open_n:,}", unit=T("เหตุการณ์", "events"), color="danger"),
            dict(label=T("ต่อประชากรล้านคน", "Per million people"), value=("-" if pm is None else f"{pm:,.1f}"),
                 unit=(T("ไม่มีข้อมูลประชากร", "no population data") if pm is None else T("เหตุการณ์", "events")), color="teal"),
            dict(label=T("ห่างกรุงเทพฯ (ค่ากลาง)", "From Bangkok (median)"), value=f"{sub['dist_bkk_km'].median():,.0f}", unit=T("กม.", "km"), color="amber"),
        ])
        c1, c2 = st.columns([2, 3])
        with c1:
            by_t = sub["category_th"].value_counts()
            K.show(K.barh(by_t.index, by_t.values, T("เหตุการณ์", "Events"), colors=[cat_color(x) for x in by_t.index]))
        with c2:
            K.show(K.event_map(sub, pt[pt["id"].isin(sub["id"])], height=330,
                               center=dict(lat=float(sub["lat"].mean()), lon=float(sub["lon"].mean())), zoom=3))
        d = sub.assign(day=sub["first_date"].dt.tz_localize(None).dt.normalize())
        daily = d.groupby(["day", "category_th"]).size().rename("n").reset_index()
        if len(daily):
            st.markdown(T("**เหตุการณ์ที่เริ่มในแต่ละวัน**", "**Events started each day**"))
            K.show(K.stacked_daily(daily, "day", "category_th", T("เหตุการณ์ที่เริ่ม", "Events started"), height=300))
        t = sub.sort_values("first_date", ascending=False)[["title", "category_th", "status_th", "first_date", "duration_days", "n_points"]].copy()
        t["first_date"] = t["first_date"].dt.strftime("%d/%m/%Y")
        t.columns = [T("เหตุการณ์", "Event"), T("ประเภท", "Type"), T("สถานะ", "Status"), T("เริ่ม", "Started"),
                     T("ระยะเวลา (วัน)", "Duration (days)"), T("จุดเวลา", "Points")]
        ui.table(t, height=320, max_rows=200, fmt={t.columns[4]: "{:,.1f}"})
        ui.download(t, f"ประเทศ_{pick}")
        ui.link("ตารางและส่งออก", T("เปิดดูเหตุการณ์ทีละรายการ →", "Open one event in detail →"))

    # ---------------------------------------------------------------- อาเซียน
    with t_asean:
        rows = []
        for c in geo.ASEAN:
            s_ = known[known["country"] == c]
            rows.append({"c": c, "n": len(s_), "open": int((s_["status_th"] == "ยังเกิดอยู่").sum()),
                         "fires": int((s_["category"] == "wildfires").sum()), "floods": int((s_["category"] == "floods").sum()),
                         "pm": per_million(c, len(s_)), "near": (s_["dist_bkk_km"].min() if len(s_) else None)})
        a = pd.DataFrame(rows).sort_values("n", ascending=False)
        n_asean = int(a["n"].sum())
        st.markdown(T(f"อาเซียน 11 ประเทศ มี **{n_asean:,}** เหตุการณ์ที่อ่านประเทศได้ ไทยอยู่อันดับ "
                      f"**{int((a['n'] > a[a['c'] == 'Thailand']['n'].iloc[0]).sum()) + 1}** จาก 11",
                      f"The 11 ASEAN countries have **{n_asean:,}** events with a country. Thailand ranks "
                      f"**{int((a['n'] > a[a['c'] == 'Thailand']['n'].iloc[0]).sum()) + 1}** of 11."))
        K.show(K.barh([cn(c) for c in a["c"]], a["n"], T("เหตุการณ์", "Events"),
                      colors=[cat_color(T("น้ำท่วม", "Floods")) if c == "Thailand" else cat_color(T("ไฟป่า", "Wildfires")) for c in a["c"]]))
        t = a.copy()
        t["c"] = t["c"].map(cn)
        t.columns = [T("ประเทศ", "Country"), T("เหตุการณ์", "Events"), T("ยังเกิดอยู่", "Ongoing"), T("ไฟป่า", "Wildfires"),
                     T("น้ำท่วม", "Floods"), T("ต่อประชากรล้านคน", "Per million"), T("ใกล้กรุงเทพฯ สุด (กม.)", "Nearest to Bangkok (km)")]
        ui.table(t, height=420, fmt={t.columns[5]: "{:,.1f}", t.columns[6]: "{:,.0f}"})
        st.caption(T("ประเทศที่ไม่มีเหตุการณ์ในตัวกรองนี้แสดงเป็น 0 ไม่ได้แปลว่าปลอดภัย แค่ไม่มีหน่วยงานรายงานในช่วงนี้",
                     "A country at 0 under these filters is not necessarily safe; it only means no agency reported in this period."))
        ui.link("ใกล้ไทยและอาเซียน", T("ดูแผนที่อาเซียนและเหตุการณ์ใกล้กรุงเทพฯ →", "See the ASEAN map and events near Bangkok →"))

    # ---------------------------------------------------------------- ทวีปและมหาสมุทร
    with t_cont:
        cont = ev.dropna(subset=["continent"]).groupby(["continent", "category_th"]).size().rename("n").reset_index()
        cont["continent"] = cont["continent"].map(i18n.continent)
        st.markdown(T("**เหตุการณ์ตามทวีป (เฉพาะที่อ่านประเทศได้)**", "**Events by continent (only those with a country)**"))
        K.show(K.stacked_bars(cont, "continent", "category_th", "n", T("เหตุการณ์", "Events"),
                              colors={k: cat_color(k) for k in cont["category_th"].unique()}))
        sea = ev.dropna(subset=["basin"]).groupby(["basin", "category_th"]).size().rename("n").reset_index()
        if len(sea):
            sea["basin"] = sea["basin"].map(i18n.basin)
            st.markdown(T("**พายุและน้ำแข็งตามแอ่งมหาสมุทร (ประมาณจากพิกัด)**", "**Storms and ice by ocean basin (estimated from coordinates)**"))
            K.show(K.stacked_bars(sea, "basin", "category_th", "n", T("เหตุการณ์", "Events"),
                                  colors={k: cat_color(k) for k in sea["category_th"].unique()}))
        noc = int(ev["country"].isna().sum() - ev["basin"].notna().sum())
        st.caption(T(f"อ่านประเทศหรือแอ่งไม่ได้ {max(noc, 0):,} เหตุการณ์ (ไม่เดา) แอ่งมหาสมุทรเป็นเส้นแบ่งโดยประมาณของทีม ไม่ใช่เขตทางการของศูนย์พายุ",
                     f"{max(noc, 0):,} events have no country or basin (not guessed). Ocean basins are the team's rough boundaries, not official forecast-centre regions."))
