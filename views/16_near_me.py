"""ภัยรอบตัวฉัน: เลือกจังหวัดหรือพิกัด ดูภัยที่ใกล้ที่สุดแต่ละประเภท"""
import numpy as np
import streamlit as st

from core import charts as K
from core import ui
from core.clean import haversine_km
from core.i18n import T

NAME = "ภัยรอบตัวฉัน"
ui.page(NAME)
ev, pt = ui.filters(NAME)

import html

PLACES = {  # (ชื่อไทย, English, lat, lon) ตำแหน่งตัวเมืองโดยประมาณ
    "bkk": ("กรุงเทพฯ", "Bangkok", 13.7563, 100.5018), "cnx": ("เชียงใหม่", "Chiang Mai", 18.7883, 98.9853),
    "cri": ("เชียงราย", "Chiang Rai", 19.9072, 99.8309), "mhs": ("แม่ฮ่องสอน", "Mae Hong Son", 19.3020, 97.9654),
    "tak": ("ตาก (แม่สอด)", "Tak (Mae Sot)", 16.7140, 98.5740), "pls": ("พิษณุโลก", "Phitsanulok", 16.8211, 100.2659),
    "nsw": ("นครสวรรค์", "Nakhon Sawan", 15.7047, 100.1372), "udn": ("อุดรธานี", "Udon Thani", 17.4138, 102.7872),
    "kkc": ("ขอนแก่น", "Khon Kaen", 16.4322, 102.8236), "nma": ("นครราชสีมา", "Nakhon Ratchasima", 14.9799, 102.0978),
    "ubn": ("อุบลราชธานี", "Ubon Ratchathani", 15.2448, 104.8473), "ayt": ("พระนครศรีอยุธยา", "Ayutthaya", 14.3532, 100.5689),
    "cbi": ("ชลบุรี", "Chonburi", 13.3611, 100.9847), "ryg": ("ระยอง", "Rayong", 12.6814, 101.2816),
    "pkn": ("ประจวบคีรีขันธ์", "Prachuap Khiri Khan", 11.8126, 99.7973), "sni": ("สุราษฎร์ธานี", "Surat Thani", 9.1382, 99.3217),
    "nst": ("นครศรีธรรมราช", "Nakhon Si Thammarat", 8.4304, 99.9631), "hdy": ("หาดใหญ่ (สงขลา)", "Hat Yai (Songkhla)", 7.0086, 100.4747),
    "hkt": ("ภูเก็ต", "Phuket", 7.8804, 98.3923), "kbi": ("กระบี่", "Krabi", 8.0863, 98.9063),
    "custom": ("ระบุพิกัดเอง", "Enter coordinates", None, None),
}

_sel = st.session_state.get("me_place", "bkk")
if _sel == "custom":
    _lat0, _lon0 = st.session_state.get("me_lat", 13.75), st.session_state.get("me_lon", 100.5)
else:
    _lat0, _lon0 = PLACES[_sel][2], PLACES[_sel][3]
_nm = T(PLACES[_sel][0], PLACES[_sel][1])
if len(ev):
    _d = haversine_km(_lat0, _lon0, ev["lat"].to_numpy(float), ev["lon"].to_numpy(float))
    _n5, _n10 = int((_d <= 500).sum()), int((_d <= 1000).sum())
    _near = ev.iloc[int(np.nanargmin(_d))]
    ui.hero(T("เครื่องมือ · ภัยรอบตัวฉัน", "Tools · Hazards around me"),
            T(f"รอบ {_nm} ภายใน 500 กม. มี {_n5:,} เหตุการณ์ ภายใน 1,000 กม. มี {_n10:,} เหตุการณ์ ใกล้ที่สุดคือ {_near['category_th']} ห่าง {np.nanmin(_d):,.0f} กม.",
              f"Around {_nm}: {_n5:,} events within 500 km, {_n10:,} within 1,000 km; the nearest is {_near['category_th']}, {np.nanmin(_d):,.0f} km away"),
            T("แปลว่า: เลือกที่ตั้งด้านล่างเพื่อดูภัยที่ใกล้ตัวคุณ ภัยที่ไม่ปรากฏไม่ได้แปลว่าปลอดภัย เพราะ EONET นับเฉพาะที่หน่วยงานรายงาน",
              "Meaning: pick a place below to see hazards near you. A hazard that is missing does not mean it is safe, because EONET only counts what agencies report."),
            focus=(float(_lon0), float(_lat0)))

if not ui.guard_empty(ev):
    ui.section(T("ภัยรอบตัวฉัน", "Hazards around me"),
               T("เลือกจังหวัดหรือใส่พิกัด แล้วดูว่าภัยแต่ละประเภทที่ใกล้ที่สุดอยู่ห่างกี่ กม. และยังเกิดอยู่ไหม "
                 "(ใช้เหตุการณ์ตามตัวกรองด้านบน และพิกัดตัวเมืองโดยประมาณ)",
                 "Pick a province or enter coordinates to see the nearest event of each type, how far it is, and whether it is "
                 "still ongoing (uses the events under the filters above and approximate city-centre coordinates)."))
    cc1, cc2, cc3 = st.columns([2, 1, 1])
    with cc1:
        pk = st.selectbox(T("ที่ตั้ง", "Place"), list(PLACES), key="me_place",
                          format_func=lambda k: T(PLACES[k][0], PLACES[k][1]) if k in PLACES else k)
    if pk == "custom":
        with cc2:
            my_lat = st.number_input(T("ละติจูด", "Latitude"), -90.0, 90.0, 13.75, 0.01, key="me_lat")
        with cc3:
            my_lon = st.number_input(T("ลองจิจูด", "Longitude"), -180.0, 180.0, 100.5, 0.01, key="me_lon")
    else:
        my_lat, my_lon = PLACES[pk][2], PLACES[pk][3]
    d_me = haversine_km(my_lat, my_lon, ev["lat"].to_numpy(float), ev["lon"].to_numpy(float))
    mine = ev.assign(km=d_me.round(0))
    nearest = mine.sort_values("km").groupby("category_th").head(1).sort_values("km")
    if len(nearest):
        n1 = nearest.iloc[0]
        st.markdown(T(f"**ใกล้ที่สุด:** {html.escape(str(n1['title']))} ({n1['category_th']}) ห่าง **{n1['km']:,.0f} กม.** "
                      f"· ภายใน 500 กม. มี {int((mine['km'] <= 500).sum()):,} เหตุการณ์ · ภายใน 1,000 กม. มี {int((mine['km'] <= 1000).sum()):,} เหตุการณ์",
                      f"**Nearest:** {html.escape(str(n1['title']))} ({n1['category_th']}) **{n1['km']:,.0f} km** away "
                      f"· {int((mine['km'] <= 500).sum()):,} events within 500 km · {int((mine['km'] <= 1000).sum()):,} within 1,000 km"))
        t = nearest[["category_th", "title", "status_th", "km", "first_date"]].copy()
        t["first_date"] = t["first_date"].dt.strftime("%d/%m/%Y")
        t.columns = [T("ประเภท", "Type"), T("เหตุการณ์ที่ใกล้ที่สุด", "Nearest event"), T("สถานะ", "Status"),
                     T("ห่าง (กม.)", "Distance (km)"), T("เริ่ม", "Started")]
        ui.table(t, height=260)
        K.show(K.event_map(nearest, None, height=380, center=dict(lat=float(my_lat), lon=float(my_lon)), zoom=3))
        st.caption(T("ภัยที่ไม่ปรากฏในตารางแปลว่าไม่มีเหตุการณ์ประเภทนั้นในตัวกรองตอนนี้ ไม่ได้แปลว่าปลอดภัย "
                     "เพราะ EONET นับเฉพาะภัยที่หน่วยงานรายงาน",
                     "A type missing from the table means no event of that type under the current filters. It does not mean "
                     "it is safe, because EONET only counts what agencies report."))
