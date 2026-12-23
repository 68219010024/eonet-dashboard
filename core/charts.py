"""กราฟทุกใบของเว็บ ดัดแปลงจาก core/charts.py ของเว็บน้ำท่วม

กติกาเดิมของทีม: 1 กราฟตอบ 1 คำถาม ไม่มีแกนคู่ ไม่มีวงกลม ตัวเลขสำคัญเขียนบนกราฟ
"""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from .clean import BANGKOK, SEA_BBOX
from .i18n import T
from .theme import cat_color, current, plotly_layout

CONF = {"displayModeBar": False, "responsive": True}


def _unwrap_lon(lons) -> list:
    """เส้นทางที่ข้ามเส้นวันที่ (ลองจิจูด 180) ถ้าไม่แก้จะถูกวาดเป็นเส้นตรงยาวข้ามทั้งโลก
    จึงบวก 360 ให้จุดฝั่งตะวันตก เส้นจะต่อเนื่อง (ใช้กับเส้นทาง ไม่ใช้กับตำแหน่งจุด)"""
    lons = list(lons)
    if lons and (max(lons) - min(lons)) > 180:
        return [x + 360 if x < 0 else x for x in lons]
    return lons


def show(fig: go.Figure) -> None:
    st.plotly_chart(fig, width="stretch", config=CONF)


def barh(labels, values, xlab: str, height: int | None = None, colors=None, fmt: str = "{:,.0f}") -> go.Figure:
    """แท่งนอนสำหรับจัดอันดับ (ค่ามากอยู่บน)"""
    c = current()
    labels, values = list(labels), list(values)
    cols = list(colors) if colors is not None else [c["water"]] * len(labels)
    h = height or max(240, 34 * len(labels) + 70)
    fig = go.Figure(go.Bar(
        x=values[::-1], y=labels[::-1], orientation="h", marker=dict(color=cols[::-1]),
        text=[fmt.format(v) for v in values[::-1]], textposition="outside",
        textfont=dict(size=12, color=c["muted"]), cliponaxis=False,
        hovertemplate="%{y}<br>%{x:,}<extra></extra>"))
    fig.update_layout(**plotly_layout(height=h, showlegend=False, margin=dict(l=10, r=60, t=10, b=30)))
    fig.update_xaxes(title_text=xlab, rangemode="tozero")
    return fig


def bars(x, y, ylab: str, xlab: str = "", height: int = 330, color: str | None = None,
         text: bool = True) -> go.Figure:
    c = current()
    fig = go.Figure(go.Bar(
        x=list(x), y=list(y), marker=dict(color=color or c["water"]),
        text=[f"{v:,.0f}" for v in y] if text else None, textposition="outside",
        textfont=dict(size=11, color=c["muted"]), cliponaxis=False,
        hovertemplate="%{x}<br>%{y:,}<extra></extra>"))
    fig.update_layout(**plotly_layout(height=height, showlegend=False))
    fig.update_yaxes(title_text=ylab, rangemode="tozero")
    fig.update_xaxes(title_text=xlab)
    return fig


def stacked_daily(df: pd.DataFrame, xcol: str, catcol: str, ylab: str, height: int = 360) -> go.Figure:
    """แท่งซ้อนรายวันแยกสีตามประเภทภัย df มีคอลัมน์ xcol, catcol, n"""
    c = current()
    fig = go.Figure()
    order = df.groupby(catcol)["n"].sum().sort_values(ascending=False).index
    for cat in order:
        d = df[df[catcol] == cat]
        fig.add_trace(go.Bar(x=d[xcol], y=d["n"], name=cat, marker=dict(color=cat_color(cat),
                             line=dict(color=c["surface"], width=0.5)),
                             hovertemplate="%{x|%d/%m/%Y}<br>" + cat + ": %{y}<extra></extra>"))
    fig.update_layout(**plotly_layout(height=height, barmode="stack", showlegend=True, bargap=0.15))
    fig.update_yaxes(title_text=ylab, rangemode="tozero")
    fig.update_xaxes(title_text="วันที่ (เวลาไทย)")
    return fig


def histogram(values, xlab: str, nbins: int = 20, height: int = 300, color: str | None = None) -> go.Figure:
    c = current()
    fig = go.Figure(go.Histogram(x=list(values), nbinsx=nbins, marker=dict(color=color or c["water"],
                                 line=dict(color=c["surface"], width=1)),
                                 hovertemplate="%{x}<br>%{y} เหตุการณ์<extra></extra>"))
    fig.update_layout(**plotly_layout(height=height, showlegend=False))
    fig.update_xaxes(title_text=xlab)
    fig.update_yaxes(title_text="จำนวนเหตุการณ์", rangemode="tozero")
    return fig


def line_points(x, y, ylab: str, xlab: str, height: int = 320, color: str | None = None,
                ref: float | None = None, ref_label: str = "") -> go.Figure:
    c = current()
    col = color or c["water"]
    fig = go.Figure(go.Scatter(x=list(x), y=list(y), mode="lines+markers", line=dict(color=col, width=3),
                               marker=dict(size=8, color=col),
                               hovertemplate="%{x|%d/%m %H:%M}<br>%{y:,.0f}<extra></extra>"))
    if ref is not None:
        fig.add_hline(y=ref, line=dict(color=c["muted"], dash="dash"), annotation_text=ref_label,
                      annotation_font_color=c["muted"])
    fig.update_layout(**plotly_layout(height=height, showlegend=False))
    fig.update_yaxes(title_text=ylab, rangemode="tozero")
    fig.update_xaxes(title_text=xlab)
    return fig


# ---------------------------------------------------------------- แผนที่
def _map_layout(fig: go.Figure, height: int, center=None, zoom=0.6) -> go.Figure:
    c = current()
    style = "carto-darkmatter" if c["name"] == "dark" else "carto-positron"
    lay = plotly_layout(height=height, showlegend=True)
    lay.pop("xaxis", None); lay.pop("yaxis", None)
    fig.update_layout(**lay)
    fig.update_layout(map=dict(style=style, center=center or dict(lat=15, lon=20), zoom=zoom),
                      legend=dict(orientation="h", yanchor="bottom", y=1.0, x=0))
    return fig


def event_map(events: pd.DataFrame, points: pd.DataFrame | None = None, height: int = 520,
              center=None, zoom: float = 0.6, show_bkk: bool = False, sea_box: bool = False) -> go.Figure:
    """จุดเหตุการณ์ (ตำแหน่งล่าสุด) แยกสีตามประเภท และเส้นทางของเหตุการณ์ที่มีหลายจุด"""
    c = current()
    fig = go.Figure()
    if points is not None and len(points):
        multi = points.groupby("id").filter(lambda g: len(g) > 1).sort_values(["id", "date"])
        for cat, g in multi.groupby("category_th"):
            lons, lats = [], []
            for _, gg in g.groupby("id"):
                lons += _unwrap_lon(gg["lon"].tolist()) + [None]
                lats += gg["lat"].tolist() + [None]
            fig.add_trace(go.Scattermap(lon=lons, lat=lats, mode="lines", name=f"เส้นทาง {cat}",
                                        line=dict(color=cat_color(cat), width=2), opacity=0.55,
                                        hoverinfo="skip", showlegend=False))
    for cat, g in events.groupby("category_th"):
        mag = g["magnitude_max"].map(lambda v: "-" if pd.isna(v) else f"{v:,.0f}")
        unit = g["magnitude_unit"].fillna("")
        fig.add_trace(go.Scattermap(
            lon=g["lon"], lat=g["lat"], mode="markers", name=cat,
            marker=dict(size=10, color=cat_color(cat), opacity=0.9),
            customdata=list(zip(g["title"], g["first_date"].dt.strftime("%d/%m/%Y"), g["status_th"], mag, unit,
                                g["dist_bkk_km"].map(lambda v: f"{v:,.0f}"))),
            hovertemplate=("<b>%{customdata[0]}</b><br>" + cat + " · %{customdata[2]}<br>"
                           "เริ่ม %{customdata[1]} · ขนาดสูงสุด %{customdata[3]} %{customdata[4]}<br>"
                           "ห่างกรุงเทพฯ %{customdata[5]} กม.<extra></extra>")))
    if sea_box:
        b = SEA_BBOX
        fig.add_trace(go.Scattermap(
            lon=[b["lon_min"], b["lon_max"], b["lon_max"], b["lon_min"], b["lon_min"]],
            lat=[b["lat_min"], b["lat_min"], b["lat_max"], b["lat_max"], b["lat_min"]],
            mode="lines", line=dict(color=c["muted"], width=1.5), name="กรอบอาเซียน", hoverinfo="skip"))
    if show_bkk:
        fig.add_trace(go.Scattermap(lon=[BANGKOK[1]], lat=[BANGKOK[0]], mode="markers+text",
                                    marker=dict(size=14, color=c["deep"] if c["name"] == "light" else c["text"]),
                                    text=["กรุงเทพฯ"], textposition="top right", name="กรุงเทพฯ",
                                    hoverinfo="skip"))
    return _map_layout(fig, height, center, zoom)


def replay_map(points: pd.DataFrame, height: int = 520) -> go.Figure:
    """ภาพเคลื่อนไหวรายวัน: กด ▶ เพื่อดูว่าแต่ละวันมีเหตุการณ์ที่ไหน"""
    import plotly.express as px
    c = current()
    p = points.copy()
    p["วัน"] = p["date"].dt.strftime("%Y-%m-%d")
    p = p.sort_values("วัน")
    cmap = {k: cat_color(k) for k in p["category_th"].unique()}
    fig = px.scatter_map(p, lat="lat", lon="lon", color="category_th", animation_frame="วัน",
                         hover_name="title", color_discrete_map=cmap, zoom=0.6,
                         center=dict(lat=15, lon=20), height=height,
                         labels={"category_th": "ประเภท"})
    fig.update_traces(marker=dict(size=10))
    lay = plotly_layout(height=height, showlegend=True)
    lay.pop("xaxis", None); lay.pop("yaxis", None)
    fig.update_layout(**lay)
    fig.update_layout(map_style="carto-darkmatter" if c["name"] == "dark" else "carto-positron")
    return fig


def flowchart(log: pd.DataFrame) -> str:
    """ผังขั้นตอนล้างข้อมูลแบบ DOT สำหรับ st.graphviz_chart แสดงจำนวนแถวก่อนและหลัง"""
    c = current()
    lines = ['digraph G { rankdir=TB; bgcolor="transparent"; nodesep=0.25; ranksep=0.22;',
             f'node [shape=box style="rounded,filled" fontname="IBM Plex Sans Thai" fontsize=11 '
             f'color="{c["muted"]}" fontcolor="{c["text"]}" fillcolor="{c["surface"]}"];',
             f'edge [color="{c["muted"]}" arrowsize=0.6];']
    for _, r in log.iterrows():
        extra = []
        if r["ลบ"]:
            extra.append(f'ลบ {r["ลบ"]}')
        if r["แยกออก"]:
            extra.append(f'แยกออก {r["แยกออก"]}')
        fill = c["water_soft"] if extra else c["surface"]
        label = f'{r["ขั้น"]}. {r["ชื่อขั้น"]}\\n{r["แถวก่อน"]:,} → {r["แถวหลัง"]:,}'
        if extra:
            label += "\\n(" + ", ".join(extra) + ")"
        lines.append(f's{r["ขั้น"]} [label="{label}" fillcolor="{fill}"];')
    for a, b in zip(log["ขั้น"][:-1], log["ขั้น"][1:]):
        lines.append(f"s{a} -> s{b};")
    lines.append("}")
    return "\n".join(lines)


# ---------------------------------------------------------------- 3 มิติ (ลากหมุน เลื่อนซูม ชี้ดูค่าได้)
def globe(events: pd.DataFrame, points: pd.DataFrame | None = None, height: int = 560,
          rotate_lon: float = 100.0, rotate_lat: float = 15.0, spin: bool = True) -> go.Figure:
    """ลูกโลก 3 มิติ: ลากเพื่อหมุน เลื่อนล้อเมาส์เพื่อซูม ปุ่มด้านล่างเล่น/หยุดการหมุนอัตโนมัติ
    ใช้ข้อมูลชุดเดียวกับแผนที่แบน (ตารางสะอาดที่กรองแล้ว) ไม่เพิ่มหรือเติมข้อมูลใด ๆ"""
    c = current()
    dark = c["name"] == "dark"
    fig = go.Figure()
    if points is not None and len(points):
        multi = points.groupby("id").filter(lambda g: len(g) > 1).sort_values(["id", "date"])
        for cat, g in multi.groupby("category_th"):
            lons, lats = [], []
            for _, gg in g.groupby("id"):
                lons += gg["lon"].tolist() + [None]
                lats += gg["lat"].tolist() + [None]
            fig.add_trace(go.Scattergeo(lon=lons, lat=lats, mode="lines", line=dict(color=cat_color(cat), width=2),
                                        opacity=0.7, hoverinfo="skip", showlegend=False))
    for cat, g in events.groupby("category_th"):
        mag = g["magnitude_max"].map(lambda v: "-" if pd.isna(v) else f"{v:,.0f}")
        unit = g["magnitude_unit"].fillna("")
        fig.add_trace(go.Scattergeo(
            lon=g["lon"], lat=g["lat"], mode="markers", name=cat,
            marker=dict(size=6, color=cat_color(cat), opacity=0.92, line=dict(width=0.5, color=c["surface"])),
            customdata=list(zip(g["title"], g["status_th"], mag, unit)),
            hovertemplate="<b>%{customdata[0]}</b><br>" + cat + " · %{customdata[1]}<br>"
                          + T("ขนาดสูงสุด", "Max magnitude") + " %{customdata[2]} %{customdata[3]}<extra></extra>"))
    fig.add_trace(go.Scattergeo(lon=[BANGKOK[1]], lat=[BANGKOK[0]], mode="markers+text",
                                marker=dict(size=9, color=c["text"], symbol="diamond"),
                                text=[T("กรุงเทพฯ", "Bangkok")], textposition="top right", name=T("กรุงเทพฯ", "Bangkok"),
                                hoverinfo="skip"))
    lay = plotly_layout(height=height, showlegend=True)
    lay.pop("xaxis", None); lay.pop("yaxis", None)
    fig.update_layout(**lay)
    fig.update_layout(
        legend=dict(orientation="h", yanchor="bottom", y=1.0, x=0),
        geo=dict(projection=dict(type="orthographic", rotation=dict(lon=rotate_lon, lat=rotate_lat)),
                 showland=True, landcolor="#2B3A52" if dark else "#E9E3DA",
                 showocean=True, oceancolor="#0F1B2D" if dark else "#CFE0EE",
                 showcountries=True, countrycolor="rgba(160,170,190,.45)" if dark else "rgba(90,98,114,.35)",
                 showcoastlines=True, coastlinecolor="rgba(160,170,190,.6)" if dark else "rgba(90,98,114,.5)",
                 showlakes=False, showframe=False, bgcolor="rgba(0,0,0,0)",
                 lataxis=dict(showgrid=True, gridcolor=c["grid"]), lonaxis=dict(showgrid=True, gridcolor=c["grid"])),
        dragmode="pan")
    if spin:
        frames = [go.Frame(layout=dict(geo=dict(projection=dict(rotation=dict(lon=(rotate_lon + k * 10) % 360 - (360 if (rotate_lon + k * 10) % 360 > 180 else 0),
                                                                              lat=rotate_lat))))) for k in range(0, 36)]
        fig.frames = frames
        fig.update_layout(updatemenus=[dict(
            type="buttons", direction="left", x=0.0, y=0.0, xanchor="left", yanchor="bottom", showactive=False,
            bgcolor=c["surface"], bordercolor=c["border"], font=dict(color=c["text"]),
            buttons=[dict(label="▶ " + T("หมุนอัตโนมัติ", "Auto-rotate"), method="animate",
                          args=[None, dict(frame=dict(duration=120, redraw=True), transition=dict(duration=0),
                                           fromcurrent=True, mode="immediate")]),
                     dict(label="⏸ " + T("หยุด", "Pause"), method="animate",
                          args=[[None], dict(frame=dict(duration=0, redraw=False), mode="immediate",
                                             transition=dict(duration=0))])])])
    return fig


def storm_3d(points: pd.DataFrame, height: int = 560) -> go.Figure:
    """เส้นทางพายุ 3 มิติ: แกนตั้ง = ความเร็วลม (นอต) ยิ่งสูงยิ่งแรง จุดที่ไม่มีค่าลมไม่ถูกวาด (ไม่เติม 0)"""
    c = current()
    p = points[points["magnitude"].notna() & (points["magnitude_unit"] == "kts")].sort_values(["id", "date"])
    fig = go.Figure()
    first = True
    for sid, g in p.groupby("id"):
        fig.add_trace(go.Scatter3d(
            x=_unwrap_lon(g["lon"]), y=g["lat"], z=g["magnitude"], mode="lines+markers",
            line=dict(width=5, color=g["magnitude"], colorscale="YlOrRd", cmin=20, cmax=160,
                      colorbar=dict(title=T("ลม (นอต)", "Wind (kt)"), len=0.6, x=1.0) if first else None),
            marker=dict(size=3, color=g["magnitude"], colorscale="YlOrRd", cmin=20, cmax=160),
            name=str(g["title"].iloc[0]), showlegend=False,
            customdata=list(zip(g["title"], g["date"].dt.strftime("%d/%m %H:%M"))),
            hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]}<br>"
                          + T("ลม", "Wind") + " %{z:,.0f} " + T("นอต", "kt") + "<extra></extra>"))
        first = False
    fig.add_trace(go.Scatter3d(x=[BANGKOK[1]], y=[BANGKOK[0]], z=[0], mode="markers+text",
                               marker=dict(size=6, color=c["text"], symbol="diamond"),
                               text=[T("กรุงเทพฯ", "Bangkok")], textposition="top center", showlegend=False,
                               hoverinfo="skip"))
    ax = dict(backgroundcolor="rgba(0,0,0,0)", gridcolor=c["grid"], showbackground=False,
              tickfont=dict(color=c["text"]), title_font=dict(color=c["text"]))
    lay = plotly_layout(height=height, showlegend=False)
    lay.pop("xaxis", None); lay.pop("yaxis", None)
    fig.update_layout(**lay)
    fig.update_layout(scene=dict(
        xaxis=dict(title=T("ลองจิจูด", "Longitude"), **ax), yaxis=dict(title=T("ละติจูด", "Latitude"), **ax),
        zaxis=dict(title=T("ลม (นอต)", "Wind (kt)"), rangemode="tozero", **ax),
        aspectmode="manual", aspectratio=dict(x=1.6, y=1.0, z=0.7),
        camera=dict(eye=dict(x=1.5, y=-1.6, z=0.9))))
    return fig


def surface_3d(ev: pd.DataFrame, height: int = 480) -> go.Figure:
    """พื้นผิว 3 มิติ: วัน (แกน x) × แถบละติจูด (แกน y) × จำนวนเหตุการณ์ที่เริ่ม (ความสูง) นับตามจุดแรก"""
    c = current()
    d = ev.assign(day=ev["first_date"].dt.tz_localize(None).dt.normalize())
    bands = list(range(-90, 90, 30))
    d["band"] = pd.cut(d["lat"], bins=bands + [90], labels=bands, include_lowest=True).astype(float)
    pv = d.pivot_table(index="band", columns="day", values="id", aggfunc="size", fill_value=0)
    pv = pv.reindex(index=bands, fill_value=0).sort_index()
    labels = [f"{int(b)}° ~ {int(b) + 30}°" for b in pv.index]
    fig = go.Figure(go.Surface(
        x=list(pv.columns), y=list(range(len(pv.index))), z=pv.values, colorscale="YlOrRd",
        colorbar=dict(title=T("เหตุการณ์", "Events"), len=0.6),
        hovertemplate=T("วันที่", "Date") + " %{x|%d/%m/%Y}<br>" + T("จำนวน", "Count") + " %{z}<extra></extra>"))
    ax = dict(backgroundcolor="rgba(0,0,0,0)", gridcolor=c["grid"], showbackground=False,
              tickfont=dict(color=c["text"]), title_font=dict(color=c["text"]))
    lay = plotly_layout(height=height, showlegend=False)
    lay.pop("xaxis", None); lay.pop("yaxis", None)
    fig.update_layout(**lay)
    fig.update_layout(scene=dict(
        xaxis=dict(title=T("วันที่", "Date"), **ax),
        yaxis=dict(title=T("แถบละติจูด", "Latitude band"), tickmode="array", tickvals=list(range(len(pv.index))),
                   ticktext=labels, **ax),
        zaxis=dict(title=T("เหตุการณ์ที่เริ่ม", "Events started"), **ax),
        aspectmode="manual", aspectratio=dict(x=1.8, y=1.0, z=0.7),
        camera=dict(eye=dict(x=1.6, y=-1.5, z=0.8))))
    return fig


# ---------------------------------------------------------------- กราฟทั่วไปสำหรับหน้าแนวโน้ม
def lines(df: pd.DataFrame, x: str, y: str, group: str, ylab: str, xlab: str = "", height: int = 340,
          colors: dict | None = None, xticks: list | None = None, ticktext: list | None = None) -> go.Figure:
    """เส้นหลายเส้นแยกตามกลุ่ม (เช่น ปี) df มีคอลัมน์ x, y, group"""
    c = current()
    fig = go.Figure()
    cw = [c["water"], c["teal"], c["amber"], c["violet"], c["danger"], c["deep2"], c["muted"]]
    for i, (gname, g) in enumerate(df.groupby(group, sort=True)):
        col = (colors or {}).get(gname, cw[i % len(cw)])
        fig.add_trace(go.Scatter(x=g[x], y=g[y], mode="lines+markers", name=str(gname), line=dict(width=2.5, color=col),
                                 marker=dict(size=6, color=col), hovertemplate=f"{gname}<br>%{{x}}: %{{y:,}}<extra></extra>"))
    fig.update_layout(**plotly_layout(height=height, showlegend=True))
    fig.update_yaxes(title_text=ylab, rangemode="tozero")
    fig.update_xaxes(title_text=xlab)
    if xticks is not None:
        fig.update_xaxes(tickmode="array", tickvals=xticks, ticktext=ticktext)
    return fig


def stacked_bars(df: pd.DataFrame, x: str, group: str, y: str, ylab: str, xlab: str = "", height: int = 340,
                 colors: dict | None = None, percent: bool = False) -> go.Figure:
    """แท่งซ้อนตามกลุ่ม df มีคอลัมน์ x, group, y ถ้า percent=True แสดงสัดส่วนเต็ม 100%"""
    c = current()
    fig = go.Figure()
    d = df.copy()
    if percent:
        d[y] = d[y] / d.groupby(x)[y].transform("sum") * 100
    order = d.groupby(group)[y].sum().sort_values(ascending=False).index
    cw = [c["water"], c["teal"], c["amber"], c["violet"], c["danger"], c["deep2"], c["muted"]]
    for i, gname in enumerate(order):
        g = d[d[group] == gname]
        fig.add_trace(go.Bar(x=g[x], y=g[y], name=str(gname), marker=dict(color=(colors or {}).get(gname, cw[i % len(cw)]),
                             line=dict(color=c["surface"], width=0.5)),
                             hovertemplate=f"{gname}<br>%{{x}}: %{{y:,.1f}}{'%' if percent else ''}<extra></extra>"))
    fig.update_layout(**plotly_layout(height=height, barmode="stack", showlegend=True, bargap=0.2))
    fig.update_yaxes(title_text=ylab, rangemode="tozero")
    fig.update_xaxes(title_text=xlab, type="category")
    return fig


# ---------------------------------------------------------------- ก่อน-หลังแก้พิกัดสลับด้าน
def swap_before(df: pd.DataFrame, height: int = 380) -> go.Figure:
    """พิกัดตามที่ NASA ส่งมา วาดบนกรอบโลก (ลองจิจูด ±180 ละติจูด ±90) จุดที่ละติจูดเกิน ±90 หลุดกรอบ = ไม่มีอยู่จริง"""
    c = current()
    fig = go.Figure()
    fig.add_shape(type="rect", x0=-180, x1=180, y0=-90, y1=90, line=dict(color=c["muted"], width=2),
                  fillcolor=c["water_soft"], layer="below")
    fig.add_annotation(x=0, y=-84, text=T("กรอบโลก (ละติจูด -90 ถึง 90)", "Earth's frame (latitude -90 to 90)"),
                       showarrow=False, font=dict(color=c["muted"], size=13))
    out = (df["lat_raw"].abs() > 90) | (df["lon_raw"].abs() > 180)
    names = df["title"].str.replace(r" \d+$", "", regex=True)
    thai = names.str.contains("Thailand")
    fig.add_trace(go.Scatter(x=df["lon_raw"], y=df["lat_raw"], mode="markers+text", text=names.where(thai, ""), customdata=names,
                             textposition="middle right", textfont=dict(size=13, color=c["text"]),
                             marker=dict(size=[18 if t else 12 for t in thai], color=[c["danger"] if o else c["teal"] for o in out], symbol="x"),
                             hovertemplate="<b>%{customdata}</b><br>lon %{x:.2f} · lat %{y:.2f}<extra></extra>", showlegend=False))
    lay = plotly_layout(height=height, showlegend=False)
    fig.update_layout(**lay)
    fig.update_xaxes(range=[-200, 200], title_text=T("ลองจิจูดที่ NASA ส่งมา", "Longitude as sent by NASA"), zeroline=False)
    fig.update_yaxes(range=[-190, 190], title_text=T("ละติจูดที่ NASA ส่งมา", "Latitude as sent by NASA"), zeroline=False)
    return fig


def swap_after(df: pd.DataFrame, height: int = 380) -> go.Figure:
    """ตำแหน่งหลังสลับกลับให้ถูก วางบนแผนที่โลก"""
    c = current()
    dark = c["name"] == "dark"
    names = df["title"].str.replace(r" \d+$", "", regex=True)
    thai = names.str.contains("Thailand")
    fig = go.Figure(go.Scattergeo(lon=df["lon_fix"], lat=df["lat_fix"], mode="markers+text", text=names.where(thai, ""), customdata=names,
                                  textposition="middle right", textfont=dict(size=13, color=c["text"]),
                                  marker=dict(size=[16 if t else 10 for t in thai], color=c["teal"], line=dict(width=1, color=c["surface"])),
                                  hovertemplate="<b>%{customdata}</b><br>lon %{lon:.2f} · lat %{lat:.2f}<extra></extra>"))
    lay = plotly_layout(height=height, showlegend=False)
    lay.pop("xaxis", None); lay.pop("yaxis", None)
    fig.update_layout(**lay)
    fig.update_layout(geo=dict(projection=dict(type="natural earth"), lonaxis=dict(range=[-180, 180]), lataxis=dict(range=[-60, 85]), showland=True, landcolor="#2B3A52" if dark else "#E9E3DA",
                               showocean=True, oceancolor="#0F1B2D" if dark else "#CFE0EE", showcountries=True,
                               countrycolor="rgba(160,170,190,.45)" if dark else "rgba(90,98,114,.35)", showframe=False,
                               bgcolor="rgba(0,0,0,0)"))
    return fig


# ---------------------------------------------------------------- ไทม์แลปส์ลูกโลก
def globe_timelapse(points: pd.DataFrame, height: int = 600, step_days: int = 2, trail_days: int = 4,
                    rotate_lon: float = 100.0, rotate_lat: float = 15.0) -> go.Figure:
    """ลูกโลกเล่นย้อนหลังทีละ step_days วัน จุดสะสมตามวันที่ของจุดเวลา จุดใหม่ (ภายใน trail_days วัน) ใหญ่และสว่าง จุดเก่าจางลง
    ใช้ตารางสะอาดที่กรองแล้วเท่านั้น กดปุ่มเล่นหรือลากแถบวันที่ได้"""
    c = current()
    dark = c["name"] == "dark"
    p = points.dropna(subset=["lat", "lon", "date"]).copy()
    p["day"] = p["date"].dt.tz_localize(None).dt.normalize()
    fig = go.Figure()
    if p.empty:
        return fig
    last = p["day"].max()
    first = max(p["day"].min(), last - pd.Timedelta(days=90))
    p = p[p["day"] >= first]
    days = list(pd.date_range(first, last, freq=f"{step_days}D"))
    if days[-1] != last:
        days.append(last)
    cats = sorted(p["category_th"].unique())

    def traces_for(d):
        out = []
        upto = p[p["day"] <= d]
        for cat in cats:
            g = upto[upto["category_th"] == cat]
            old = g[g["day"] <= d - pd.Timedelta(days=trail_days)]
            new = g[g["day"] > d - pd.Timedelta(days=trail_days)]
            out.append(go.Scattergeo(lon=old["lon"], lat=old["lat"], mode="markers", name=cat, legendgroup=cat, showlegend=True,
                                     marker=dict(size=4, color=cat_color(cat), opacity=0.45), hoverinfo="skip"))
            out.append(go.Scattergeo(lon=new["lon"], lat=new["lat"], mode="markers", name=cat, legendgroup=cat, showlegend=False,
                                     marker=dict(size=9, color=cat_color(cat), opacity=1, line=dict(width=0.6, color=c["surface"])),
                                     text=new["title"], hovertemplate="<b>%{text}</b><extra></extra>"))
        return out

    def note(d):
        n = int((p["day"] <= d).sum())
        return [dict(x=0.02, y=0.98, xref="paper", yref="paper", showarrow=False, align="left",
                     text=f"<b>{d:%d/%m/%Y}</b><br>" + T(f"จุดเวลาสะสม {n:,}", f"Cumulative points {n:,}"),
                     font=dict(size=16, color=c["text"]))]

    for t in traces_for(days[0]):
        fig.add_trace(t)
    fig.frames = [go.Frame(data=traces_for(d), name=f"{d:%d/%m}", layout=dict(annotations=note(d))) for d in days]
    lay = plotly_layout(height=height, showlegend=True)
    lay.pop("xaxis", None); lay.pop("yaxis", None)
    fig.update_layout(**lay)
    fig.update_layout(
        annotations=note(days[0]), legend=dict(orientation="h", yanchor="bottom", y=1.0, x=0),
        geo=dict(projection=dict(type="orthographic", rotation=dict(lon=rotate_lon, lat=rotate_lat)),
                 showland=True, landcolor="#2B3A52" if dark else "#E9E3DA", showocean=True, oceancolor="#0F1B2D" if dark else "#CFE0EE",
                 showcountries=True, countrycolor="rgba(160,170,190,.45)" if dark else "rgba(90,98,114,.35)",
                 showcoastlines=True, coastlinecolor="rgba(160,170,190,.6)" if dark else "rgba(90,98,114,.5)",
                 showframe=False, bgcolor="rgba(0,0,0,0)"),
        updatemenus=[dict(type="buttons", direction="left", x=0.0, y=0.0, xanchor="left", yanchor="bottom", showactive=False,
                          bgcolor=c["surface"], bordercolor=c["border"], font=dict(color=c["text"]),
                          buttons=[dict(label="▶ " + T("เล่น", "Play"), method="animate",
                                        args=[None, dict(frame=dict(duration=260, redraw=True), transition=dict(duration=0), fromcurrent=True, mode="immediate")]),
                                   dict(label="⏸ " + T("หยุด", "Pause"), method="animate",
                                        args=[[None], dict(frame=dict(duration=0, redraw=False), mode="immediate", transition=dict(duration=0))])])],
        sliders=[dict(active=0, x=0.14, y=0.02, len=0.84, currentvalue=dict(visible=False), pad=dict(t=0, b=0),
                      bgcolor=c["border"], bordercolor=c["border"], font=dict(color=c["muted"], size=11),
                      steps=[dict(method="animate", label=f"{d:%d/%m}",
                                  args=[[f"{d:%d/%m}"], dict(mode="immediate", frame=dict(duration=0, redraw=True), transition=dict(duration=0))])
                             for d in days])],
        dragmode="pan")
    return fig


# ---------------------------------------------------------------- แข่งอันดับประเทศ
def country_race(ev: pd.DataFrame, labeler=lambda x: x, top: int = 10, step_days: int = 2, height: int = 460) -> go.Figure:
    """อันดับประเทศตามจำนวนเหตุการณ์สะสม เล่นย้อนหลังทีละ step_days วัน เฉพาะเหตุการณ์ที่อ่านประเทศได้"""
    c = current()
    d = ev.dropna(subset=["country"]).copy()
    d["day"] = d["first_date"].dt.tz_localize(None).dt.normalize()
    fig = go.Figure()
    if d.empty:
        return fig
    last = d["day"].max()
    d = d[d["day"] >= last - pd.Timedelta(days=90)]
    full = pd.date_range(d["day"].min(), last, freq="D")
    piv = d.groupby(["day", "country"]).size().unstack(fill_value=0).reindex(full, fill_value=0).cumsum()
    days = list(full[::step_days])
    if days[-1] != full[-1]:
        days.append(full[-1])
    palette = [c["water"], c["teal"], c["amber"], c["violet"], c["danger"], c["deep2"], "#2A8A9E", "#8A1C1C", "#6B4F2A", "#3E7C3A"]
    cmap = {k: palette[i % len(palette)] for i, k in enumerate(piv.sum().sort_values(ascending=False).index)}
    xmax = float(piv.iloc[-1].max()) * 1.18

    def bars(day):
        row = piv.loc[day].nlargest(top)[::-1]
        return go.Bar(x=row.values, y=list(range(len(row))), orientation="h", marker=dict(color=[cmap[k] for k in row.index]),
                      text=[f"{labeler(k)}  {int(v):,}" for k, v in row.items()], textposition="inside", insidetextanchor="start",
                      textfont=dict(size=14, color="#FFFFFF"), hoverinfo="skip", showlegend=False)

    fig.add_trace(bars(days[0]))
    fig.frames = [go.Frame(data=[bars(x)], name=f"{x:%d/%m}",
                           layout=dict(annotations=[dict(x=0.98, y=0.06, xref="paper", yref="paper", showarrow=False, xanchor="right",
                                                        text=f"<b>{x:%d/%m/%Y}</b>", font=dict(size=26, color=c["muted"]))]))
                  for x in days]
    lay = plotly_layout(height=height, showlegend=False)
    fig.update_layout(**lay)
    fig.update_xaxes(range=[0, xmax], title_text=T("เหตุการณ์สะสม", "Cumulative events"))
    fig.update_yaxes(visible=False, range=[-0.6, top - 0.4])
    fig.update_layout(
        annotations=[dict(x=0.98, y=0.06, xref="paper", yref="paper", showarrow=False, xanchor="right",
                          text=f"<b>{days[0]:%d/%m/%Y}</b>", font=dict(size=26, color=c["muted"]))],
        updatemenus=[dict(type="buttons", direction="left", x=0.0, y=-0.18, xanchor="left", yanchor="top", showactive=False,
                          bgcolor=c["surface"], bordercolor=c["border"], font=dict(color=c["text"]),
                          buttons=[dict(label="▶ " + T("เล่น", "Play"), method="animate",
                                        args=[None, dict(frame=dict(duration=300, redraw=True), transition=dict(duration=0), fromcurrent=True, mode="immediate")]),
                                   dict(label="⏸ " + T("หยุด", "Pause"), method="animate",
                                        args=[[None], dict(frame=dict(duration=0, redraw=False), mode="immediate", transition=dict(duration=0))])])],
        sliders=[dict(active=0, x=0.14, y=-0.1, len=0.84, currentvalue=dict(visible=False), pad=dict(t=0, b=0), bgcolor=c["border"],
                      bordercolor=c["border"], font=dict(color=c["muted"], size=11),
                      steps=[dict(method="animate", label=f"{x:%d/%m}",
                                  args=[[f"{x:%d/%m}"], dict(mode="immediate", frame=dict(duration=0, redraw=True), transition=dict(duration=0))])
                             for x in days])])
    return fig
