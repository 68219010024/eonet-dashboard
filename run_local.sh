#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
echo "==============================================="
echo " ภัยธรรมชาติทั่วโลกตอนนี้ · NASA EONET"
echo "==============================================="
echo
echo "[1/3] ตรวจไลบรารี"
python -m pip install -q -r requirements.txt
echo
echo "[2/3] ตรวจความพร้อม (ใช้ข้อมูลทดสอบ ไม่ต้องต่อเน็ต)"
python tools/preflight.py
echo
echo "[3/3] เปิดเว็บที่ http://localhost:8501 (ดึงข้อมูลสดจาก NASA)"
python -m streamlit run app.py
