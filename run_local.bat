@echo off
cd /d "%~dp0"
echo [1/3] Installing libraries (first time takes a while)...
python -m pip install -r requirements.txt
echo [2/3] Preflight check...
python tools\preflight.py
echo [3/3] Opening dashboard at http://localhost:8501
python -m streamlit run app.py
pause
