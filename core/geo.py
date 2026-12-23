"""ประเทศ ทวีป และมหาสมุทรของแต่ละเหตุการณ์ (ข้อมูลที่ได้จากชื่อเหตุการณ์ ไม่ใช่การค้นจากพิกัด)

NASA EONET ไม่มีฟิลด์ประเทศ ทีมจึงอ่านจากชื่อเหตุการณ์ เช่น "Wildfire in Brazil 1032111" หรือ "Krakatau Volcano, Indonesia"
ไฟป่าของสหรัฐฯ (หน่วยงาน IRWIN) ไม่ระบุประเทศในชื่อ จึงใช้หน่วยงานบอกประเทศแทน พายุและภูเขาน้ำแข็งไม่อยู่ในประเทศ
จึงบอกเป็นแอ่งมหาสมุทรโดยประมาณจากพิกัด ค่าที่อ่านไม่ได้จะเป็นค่าว่าง ไม่เดา
"""
from __future__ import annotations

import html
import re

import pandas as pd

# ชื่อมาตรฐาน (อังกฤษ): (ชื่อไทย, ทวีป)
_AS, _EU, _AF, _NA, _SA, _OC = "เอเชีย", "ยุโรป", "แอฟริกา", "อเมริกาเหนือ", "อเมริกาใต้", "โอเชียเนีย"
COUNTRIES = {
    "Afghanistan": ("อัฟกานิสถาน", _AS), "Albania": ("แอลเบเนีย", _EU), "Algeria": ("แอลจีเรีย", _AF), "Andorra": ("อันดอร์รา", _EU),
    "Angola": ("แองโกลา", _AF), "Argentina": ("อาร์เจนตินา", _SA), "Australia": ("ออสเตรเลีย", _OC), "Austria": ("ออสเตรีย", _EU),
    "Azerbaijan": ("อาเซอร์ไบจาน", _AS), "Bangladesh": ("บังกลาเทศ", _AS), "Belarus": ("เบลารุส", _EU), "Belgium": ("เบลเยียม", _EU),
    "Benin": ("เบนิน", _AF), "Bhutan": ("ภูฏาน", _AS), "Bolivia": ("โบลิเวีย", _SA), "Bosnia and Herzegovina": ("บอสเนียและเฮอร์เซโกวีนา", _EU),
    "Botswana": ("บอตสวานา", _AF), "Brazil": ("บราซิล", _SA), "Brunei": ("บรูไน", _AS), "Bulgaria": ("บัลแกเรีย", _EU),
    "Burkina Faso": ("บูร์กินาฟาโซ", _AF), "Cambodia": ("กัมพูชา", _AS), "Cameroon": ("แคเมอรูน", _AF), "Canada": ("แคนาดา", _NA),
    "Central African Republic": ("สาธารณรัฐแอฟริกากลาง", _AF), "Chad": ("ชาด", _AF), "Chile": ("ชิลี", _SA), "China": ("จีน", _AS),
    "Colombia": ("โคลอมเบีย", _SA), "Congo": ("คองโก", _AF), "Costa Rica": ("คอสตาริกา", _NA), "Cote d'Ivoire": ("โกตดิวัวร์", _AF),
    "Croatia": ("โครเอเชีย", _EU), "Cuba": ("คิวบา", _NA), "Cyprus": ("ไซปรัส", _AS), "Czech Republic": ("เช็กเกีย", _EU),
    "Democratic Republic of Congo": ("สาธารณรัฐประชาธิปไตยคองโก", _AF), "Dominican Republic": ("สาธารณรัฐโดมินิกัน", _NA),
    "Ecuador": ("เอกวาดอร์", _SA), "Egypt": ("อียิปต์", _AF), "El Salvador": ("เอลซัลวาดอร์", _NA), "Estonia": ("เอสโตเนีย", _EU),
    "Ethiopia": ("เอธิโอเปีย", _AF), "Fiji": ("ฟิจิ", _OC), "Finland": ("ฟินแลนด์", _EU), "France": ("ฝรั่งเศส", _EU),
    "Gambia": ("แกมเบีย", _AF), "Georgia": ("จอร์เจีย", _AS), "Germany": ("เยอรมนี", _EU), "Ghana": ("กานา", _AF),
    "Greece": ("กรีซ", _EU), "Guatemala": ("กัวเตมาลา", _NA), "Guinea": ("กินี", _AF), "Guyana": ("กายอานา", _SA),
    "Haiti": ("เฮติ", _NA), "Honduras": ("ฮอนดูรัส", _NA), "Hungary": ("ฮังการี", _EU), "Iceland": ("ไอซ์แลนด์", _EU),
    "India": ("อินเดีย", _AS), "Indonesia": ("อินโดนีเซีย", _AS), "Iran": ("อิหร่าน", _AS), "Iraq": ("อิรัก", _AS),
    "Ireland": ("ไอร์แลนด์", _EU), "Israel": ("อิสราเอล", _AS), "Italy": ("อิตาลี", _EU), "Japan": ("ญี่ปุ่น", _AS),
    "Jordan": ("จอร์แดน", _AS), "Kazakhstan": ("คาซัคสถาน", _AS), "Kenya": ("เคนยา", _AF), "Kosovo": ("โคโซโว", _EU),
    "Kyrgyzstan": ("คีร์กีซสถาน", _AS), "Laos": ("ลาว", _AS), "Latvia": ("ลัตเวีย", _EU), "Lebanon": ("เลบานอน", _AS),
    "Liberia": ("ไลบีเรีย", _AF), "Libya": ("ลิเบีย", _AF), "Lithuania": ("ลิทัวเนีย", _EU), "Madagascar": ("มาดากัสการ์", _AF),
    "Malawi": ("มาลาวี", _AF), "Malaysia": ("มาเลเซีย", _AS), "Maldives": ("มัลดีฟส์", _AS), "Mali": ("มาลี", _AF),
    "Mauritania": ("มอริเตเนีย", _AF), "Mexico": ("เม็กซิโก", _NA), "Moldova": ("มอลโดวา", _EU), "Mongolia": ("มองโกเลีย", _AS),
    "Montenegro": ("มอนเตเนโกร", _EU), "Morocco": ("โมร็อกโก", _AF), "Mozambique": ("โมซัมบิก", _AF), "Myanmar": ("เมียนมา", _AS),
    "Namibia": ("นามิเบีย", _AF), "Nepal": ("เนปาล", _AS), "Netherlands": ("เนเธอร์แลนด์", _EU), "New Zealand": ("นิวซีแลนด์", _OC),
    "Nicaragua": ("นิการากัว", _NA), "Niger": ("ไนเจอร์", _AF), "Nigeria": ("ไนจีเรีย", _AF), "North Korea": ("เกาหลีเหนือ", _AS),
    "North Macedonia": ("นอร์ทมาซิโดเนีย", _EU), "Oman": ("โอมาน", _AS), "Pakistan": ("ปากีสถาน", _AS), "Panama": ("ปานามา", _NA),
    "Papua New Guinea": ("ปาปัวนิวกินี", _OC), "Paraguay": ("ปารากวัย", _SA), "Peru": ("เปรู", _SA), "Philippines": ("ฟิลิปปินส์", _AS),
    "Poland": ("โปแลนด์", _EU), "Portugal": ("โปรตุเกส", _EU), "Romania": ("โรมาเนีย", _EU), "Russia": ("รัสเซีย", _EU),
    "Senegal": ("เซเนกัล", _AF), "Serbia": ("เซอร์เบีย", _EU), "Sierra Leone": ("เซียร์ราลีโอน", _AF), "Singapore": ("สิงคโปร์", _AS),
    "Slovakia": ("สโลวาเกีย", _EU), "Slovenia": ("สโลวีเนีย", _EU), "Somalia": ("โซมาเลีย", _AF), "South Africa": ("แอฟริกาใต้", _AF),
    "South Korea": ("เกาหลีใต้", _AS), "South Sudan": ("ซูดานใต้", _AF), "Spain": ("สเปน", _EU), "Sri Lanka": ("ศรีลังกา", _AS),
    "Sudan": ("ซูดาน", _AF), "Suriname": ("ซูรินาเม", _SA), "Syria": ("ซีเรีย", _AS), "Tajikistan": ("ทาจิกิสถาน", _AS),
    "Tanzania": ("แทนซาเนีย", _AF), "Thailand": ("ไทย", _AS), "Timor-Leste": ("ติมอร์-เลสเต", _AS), "Togo": ("โตโก", _AF),
    "Tonga": ("ตองงา", _OC), "Tunisia": ("ตูนิเซีย", _AF), "Turkey": ("ตุรกี", _AS), "Uganda": ("ยูกันดา", _AF),
    "Ukraine": ("ยูเครน", _EU), "United Kingdom": ("สหราชอาณาจักร", _EU), "United States": ("สหรัฐอเมริกา", _NA), "Uruguay": ("อุรุกวัย", _SA),
    "Uzbekistan": ("อุซเบกิสถาน", _AS), "Vanuatu": ("วานูอาตู", _OC), "Venezuela": ("เวเนซุเอลา", _SA), "Vietnam": ("เวียดนาม", _AS),
    "Yemen": ("เยเมน", _AS), "Zambia": ("แซมเบีย", _AF), "Zimbabwe": ("ซิมบับเว", _AF),
}
ALIASES = {
    "bosnia & herzegovina": "Bosnia and Herzegovina", "cote d'ivoire": "Cote d'Ivoire", "côte d'ivoire": "Cote d'Ivoire",
    "the democratic republic of congo": "Democratic Republic of Congo", "islamic republic of iran": "Iran",
    "russian federation": "Russia", "syrian arab republic": "Syria", "the republic of north macedonia": "North Macedonia",
    "türkiye": "Turkey", "viet nam": "Vietnam", "reunion (france)": "France", "usa": "United States",
}
ASEAN = ["Brunei", "Cambodia", "Indonesia", "Laos", "Malaysia", "Myanmar", "Philippines", "Singapore", "Thailand", "Timor-Leste", "Vietnam"]
US_STATES = {"Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut", "Delaware", "Florida", "Georgia",
             "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky", "Louisiana", "Maine", "Maryland", "Massachusetts",
             "Michigan", "Minnesota", "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada", "New Hampshire", "New Jersey",
             "New Mexico", "New York", "North Carolina", "North Dakota", "Ohio", "Oklahoma", "Oregon", "Pennsylvania", "Rhode Island",
             "South Carolina", "South Dakota", "Tennessee", "Texas", "Utah", "Vermont", "Virginia", "Washington", "West Virginia",
             "Wisconsin", "Wyoming"}


def canonical(name) -> str | None:
    """ชื่อประเทศมาตรฐานจากชื่อที่หน่วยงานเขียนมา (แก้ HTML entity และชื่อเรียกต่างกัน) ไม่รู้จัก = ค่าว่าง"""
    if not name:
        return None
    n = html.unescape(str(name)).strip()
    if n in COUNTRIES:
        return n
    low = n.lower()
    if low in ALIASES:
        return ALIASES[low]
    for k in COUNTRIES:
        if k.lower() == low:
            return k
    return None


_IN = re.compile(r"^(?:Wildfire|Flood|Fire)\w* in (.+?)(?: \d+)?$")


def country_of(title, sources: str | None = None) -> str | None:
    """ประเทศของเหตุการณ์: จากรูปแบบ "X in Country 123" หรือ "ชื่อ, Country" (ภูเขาไฟ) หรือชื่อรัฐของสหรัฐฯ หรือหน่วยงาน IRWIN"""
    t = html.unescape(str(title or ""))
    m = _IN.match(t)
    if m:
        c = canonical(m.group(1).split(",")[0])
        if c:
            return c
    if "," in t:
        last = t.rsplit(",", 1)[-1].strip()
        c = canonical(last)
        if c:
            return c
        if last in US_STATES:
            return "United States"
    if sources and "IRWIN" in str(sources).split("|"):
        return "United States"
    return None


def basin_of(lat, lon, category: str | None) -> str | None:
    """แอ่งมหาสมุทรโดยประมาณ ใช้กับพายุ และขั้วโลกสำหรับน้ำแข็ง ไม่ใช่เขตทางการ"""
    if pd.isna(lat) or pd.isna(lon):
        return None
    if category == "seaLakeIce":
        return "แอนตาร์กติก" if lat < -50 else ("อาร์กติก" if lat > 55 else "น้ำแข็งนอกขั้วโลก")
    if category != "severeStorms":
        return None
    if lat >= 0:
        if lon >= 100 or lon < -170:
            return "แปซิฟิกตะวันตกเฉียงเหนือ"
        if lon < -100:
            return "แปซิฟิกตะวันออกเฉียงเหนือ"
        if lon < 0:
            return "แอตแลนติกเหนือ"
        return "มหาสมุทรอินเดียเหนือ" if lon >= 40 else "แอตแลนติกเหนือ"
    if 30 <= lon < 135:
        return "มหาสมุทรอินเดียใต้"
    if lon >= 135 or lon < -120:
        return "แปซิฟิกใต้"
    return "แอตแลนติกใต้"


def th_name(country) -> str | None:
    return COUNTRIES[country][0] if country in COUNTRIES else country


def continent_of(country) -> str | None:
    return COUNTRIES[country][1] if country in COUNTRIES else None


def add_geo(events: pd.DataFrame) -> pd.DataFrame:
    """เพิ่มคอลัมน์ country, country_th, continent, basin ให้ตารางรายเหตุการณ์ (ค่าที่อ่านไม่ได้เป็นค่าว่าง)"""
    ev = events.copy()
    ev["country"] = [country_of(t, s) for t, s in zip(ev["title"], ev["sources"])]
    ev["country_th"] = ev["country"].map(th_name)
    ev["continent"] = ev["country"].map(continent_of)
    ev["basin"] = [basin_of(la, lo, c) for la, lo, c in zip(ev["lat"], ev["lon"], ev["category"])]
    ev["is_asean"] = ev["country"].isin(ASEAN)
    return ev
