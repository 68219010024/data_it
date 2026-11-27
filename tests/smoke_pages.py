"""ทดสอบหน้าเว็บทุกหน้าโดยไม่ต้องมี streamlit/plotly (ใช้ stub ใน tests/stubs)

รัน:  python tests/smoke_pages.py
แต่ละหน้ารันหลายแบบ (ค่าเริ่มต้น / กรองแบรนด์+ภูมิภาค / ปีก่อน / ทั้ง 36 เดือน / โหมดสั้น) ถ้ามีข้อผิดพลาดจะพิมพ์ออกมาและจบด้วยรหัส 1
"""
import os
import runpy
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).parent / "stubs"))
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
import streamlit as st  # noqa: E402  (stub)

from core import nav as NAV  # noqa: E402

SCEN = [{}, {"f_brands": ["MSI", "Apple"], "f_regions": ["ภาคใต้", "ภาคเหนือ"]}, {"f_period": "prev", "f_channels": ["ออนไลน์"]},
        {"f_period": "all", "f_types": ["มหาวิทยาลัย"], "easy": False}, {"mode": "short", "f_brands": ["Epson"], "f_regions": ["ภาคอีสาน"]}]
only = sys.argv[1:]
bad = 0
for g in NAV.GROUPS:
    for f, title, key in g[4]:
        if only and key not in only and f not in only:
            continue
        for i, sc in enumerate(SCEN):
            st.session_state.clear()
            st.session_state.update(sc)
            st.session_state["_page_title"] = title
            st.ERRORS.clear()
            t = time.perf_counter()
            try:
                runpy.run_path(str(ROOT / "pages" / f"{f}.py"), run_name="__main__")
            except st.StopException:
                pass
            except Exception:  # noqa: BLE001
                st.ERRORS.append(traceback.format_exc())
            dt = time.perf_counter() - t
            if st.ERRORS:
                bad += 1
                print(f"[ไม่ผ่าน] {f} แบบที่ {i}: {sc}")
                for e in st.ERRORS:
                    print("   ", e.strip().splitlines()[-1][:300])
                    print("\n".join("      " + x for x in e.strip().splitlines()[-6:-1]))
            else:
                print(f"[ผ่าน] {f} แบบที่ {i} ({dt:.2f} วินาที)")
print("\nทุกหน้าผ่าน" if not bad else f"\nไม่ผ่าน {bad} ครั้ง")
sys.exit(1 if bad else 0)
