#!/usr/bin/env bash
cd "$(dirname "$0")"
echo "[1/3] ติดตั้งไลบรารี (ครั้งแรกใช้เวลาสักครู่)"
python3 -m pip install -r requirements.txt
echo "[2/3] ตรวจความพร้อม"
python3 tools/preflight.py
echo "[3/3] เปิดเว็บที่ http://localhost:8501"
python3 -m streamlit run app.py
