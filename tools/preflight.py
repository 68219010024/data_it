"""ตรวจความพร้อมก่อนรัน/ก่อนวันแข่ง:  python tools/preflight.py

1. Python และไลบรารีครบไหม  2. ไฟล์ข้อมูลครบไหม  3. คำนวณได้ไหม  4. ทุกหน้ารันผ่านไหม  5. ทดสอบผ่านไหม (ถ้ามี pytest)
"""
import importlib
import importlib.util
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
ok = True


def check(label, fn):
    global ok
    try:
        r = fn()
        print(f"[ผ่าน] {label}" + (f": {r}" if r else ""))
    except Exception as e:  # noqa: BLE001
        ok = False
        print(f"[ไม่ผ่าน] {label}: {e}")


def _py():
    if sys.version_info < (3, 10):
        raise RuntimeError(f"ต้องใช้ Python 3.10 ขึ้นไป (ตอนนี้ {sys.version.split()[0]})")
    return sys.version.split()[0]


check("Python >= 3.10", _py)
for m in ["streamlit", "plotly", "pandas", "numpy", "scipy", "matplotlib", "xlsxwriter", "openpyxl"]:
    check(f"ไลบรารี {m}", lambda m=m: getattr(importlib.import_module(m), "__version__", "ok"))


def _load():
    from core.data import load_all
    t = time.perf_counter()
    D = load_all()
    return f"{len(D)} ตาราง ใช้เวลา {time.perf_counter() - t:.2f} วินาที"


check("โหลดข้อมูล", _load)


def _calc():
    from core import analysis as A, live as L
    from core.data import load_all
    D = load_all()
    r = L.reconciliation(D)
    if not (r["ผล"] == "▲ ผ่าน").all():
        raise RuntimeError("ตัวเลขบางหน้าไม่ตรงกัน")
    L.rescore(D), A.forecast_total(D), A.rfm(D)
    return "คำนวณทุกส่วนได้ และตัวเลขทุกหน้าตรงกัน"


check("คำนวณ", _calc)
r = subprocess.run([sys.executable, str(ROOT / "tests" / "smoke_pages.py")], capture_output=True, text=True, cwd=ROOT)
print(("[ผ่าน]" if r.returncode == 0 else "[ไม่ผ่าน]") + " รันทุกหน้า 5 แบบตัวกรอง: " + (r.stdout.strip().splitlines() or ["-"])[-1])
ok = ok and r.returncode == 0
if importlib.util.find_spec("pytest"):
    r = subprocess.run([sys.executable, "-m", "pytest", str(ROOT / "tests"), "-q"], capture_output=True, text=True, cwd=ROOT)
    print(r.stdout[-1200:])
    ok = ok and r.returncode == 0
print("\nพร้อมใช้งาน" if ok else "\nยังไม่พร้อม: แก้ข้อที่ไม่ผ่านก่อน (ดู DEPLOY.md)")
sys.exit(0 if ok else 1)
