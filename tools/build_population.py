"""ดึงประชากรรายประเทศจาก World Bank (SP.POP.TOTL) บันทึก data/population.csv ใช้คำนวณ "เหตุการณ์ต่อประชากร"

รัน: python tools/build_population.py    ที่มา: World Bank Open Data (CC BY 4.0) https://data.worldbank.org/indicator/SP.POP.TOTL
"""
import json
import sys
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core import geo  # noqa: E402

WB_ALIASES = {  # ชื่อของ World Bank -> ชื่อมาตรฐานของทีม
    "russian federation": "Russia", "viet nam": "Vietnam", "iran, islamic rep.": "Iran", "egypt, arab rep.": "Egypt",
    "turkiye": "Turkey", "congo, dem. rep.": "Democratic Republic of Congo", "congo, rep.": "Congo", "lao pdr": "Laos",
    "korea, rep.": "South Korea", "korea, dem. people's rep.": "North Korea", "syrian arab republic": "Syria",
    "yemen, rep.": "Yemen", "gambia, the": "Gambia", "venezuela, rb": "Venezuela", "kyrgyz republic": "Kyrgyzstan",
    "slovak republic": "Slovakia", "brunei darussalam": "Brunei", "czechia": "Czech Republic", "cote d'ivoire": "Cote d'Ivoire",
    "côte d'ivoire": "Cote d'Ivoire",
}


def main(year=2023):
    r = requests.get("https://api.worldbank.org/v2/country/all/indicator/SP.POP.TOTL",
                     params={"format": "json", "date": f"{year - 3}:{year}", "per_page": 2000}, timeout=60)
    r.raise_for_status()
    rows = r.json()[1]
    out = []
    for x in rows:
        if x["value"] is None:
            continue
        name = x["country"]["value"]
        c = WB_ALIASES.get(name.lower()) or geo.canonical(name)
        if c:
            out.append({"country": c, "population": int(x["value"]), "year": int(x["date"])})
    # ใช้ปีล่าสุดที่มีค่าของแต่ละประเทศ (บางประเทศ World Bank ยังไม่มีค่าปีล่าสุด)
    df = pd.DataFrame(out).sort_values("year").drop_duplicates("country", keep="last").sort_values("country")
    (ROOT / "data").mkdir(exist_ok=True)
    df.to_csv(ROOT / "data" / "population.csv", index=False, encoding="utf-8")
    missing = sorted(set(geo.COUNTRIES) - set(df["country"]))
    print(f"บันทึก {len(df)} ประเทศ (ปี {year}) ไม่พบใน World Bank: {missing}")


if __name__ == "__main__":
    main()
