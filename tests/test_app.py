"""ทดสอบเปิดทุกหน้าด้วย Streamlit AppTest (ต้องติดตั้ง streamlit แล้ว)

    python -m pytest tests/test_app.py -q

ตรวจว่า: ทุกหน้าเปิดได้ไม่มี error และตัวกรองหลายแบบไม่ทำให้หน้าล่ม
(เครื่องที่ไม่มี streamlit ใช้ python tests/smoke_pages.py แทน)
"""
import sys
from pathlib import Path

import pytest

st = pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
PAGES = sorted((ROOT / "pages").glob("*.py"))
SCENARIOS = [{}, {"f_brands": ["MSI", "Apple"], "f_regions": ["ภาคใต้"], "mode": "short", "easy": False},
             {"f_period": "prev", "f_channels": ["ออนไลน์"], "f_types": ["มหาวิทยาลัย"]}]


@pytest.mark.parametrize("page", PAGES, ids=lambda p: p.name)
@pytest.mark.parametrize("scen", range(len(SCENARIOS)))
def test_page_runs(page, scen):
    at = AppTest.from_file(str(page), default_timeout=90)
    for k, v in SCENARIOS[scen].items():
        at.session_state[k] = v
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    bad = [w.value for w in at.warning if "แสดงผลไม่สำเร็จ" in str(w.value)]
    assert not bad, bad


def test_app_entry():
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=90)
    at.run()
    assert not at.exception
