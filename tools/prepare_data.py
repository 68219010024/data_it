"""สร้างข้อมูลทั้งหมดใหม่ตั้งแต่ต้น (ปกติไม่ต้องรัน เพราะโฟลเดอร์ data/ มีไฟล์พร้อมแล้ว)

    python tools/prepare_data.py          (รันจากโฟลเดอร์ dashboard)

ลำดับ: สร้างข้อมูลดิบจำลอง -> ทำความสะอาด -> ตารางคะแนน -> ตัวเลขเพิ่มเติม -> ผลวิเคราะห์ -> ข้อความทุกหน้า
ต้องมีโฟลเดอร์ pipeline/ และ design_mockup/ อยู่ข้างโฟลเดอร์ dashboard (ตามไฟล์ zip)
"""
import subprocess
import sys
from pathlib import Path

PROJ = Path(__file__).resolve().parents[2]
STEPS = [PROJ / "pipeline" / "gen_data.py", PROJ / "pipeline" / "build_clean.py", PROJ / "pipeline" / "compute_figures.py",
         PROJ / "pipeline" / "compute_more.py", PROJ / "pipeline" / "build_report.py", PROJ / "pipeline" / "build_rivals.py",
         PROJ / "design_mockup" / "generator" / "extract_content.py"]  # rivals ก่อน เพราะหน้าออกแบบ 5 ร้านอ่าน rivals.json
for s in STEPS:
    if not s.exists():
        sys.exit(f"ไม่พบ {s} (ต้องแตก zip ทั้งโฟลเดอร์ ไม่ใช่เฉพาะ dashboard)")
    print(f"กำลังรัน {s.relative_to(PROJ)} ...", flush=True)
    r = subprocess.run([sys.executable, str(s)], cwd=s.parent)
    if r.returncode:
        sys.exit(f"ขั้น {s.name} ไม่สำเร็จ")
print("สร้างข้อมูลครบแล้ว ไฟล์อยู่ใน dashboard/data/")
