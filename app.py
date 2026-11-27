"""เว็บเทียบ 5 ร้านไอทีรายใหญ่ JIB · Banana IT · IT City · Advice · Jaymart (ข้อมูลบริษัทจริง + สาขาตัวอย่างจำลอง)

รัน:  streamlit run app.py
เมนู 6 กลุ่ม 21 หน้า มีหน้าล็อกอินทดลอง (demo@it5.co.th / demo1234)
โครงเมนูอยู่ใน core/nav.py · แถบเมนูไอคอนวาดเองใน core/ui.py (ซ่อนเมนูเดิมของ Streamlit)
"""
import streamlit as st

from core import auth, nav as NAV
from core.config import APP_SHORT

st.set_page_config(page_title=APP_SHORT, page_icon=":material/monitoring:", layout="wide", initial_sidebar_state="collapsed")

auth.gate()   # ยังไม่ล็อกอิน = แสดงหน้าล็อกอินแล้วหยุด
GROUPS = {g[1]: [st.Page(NAV.page_path(f), title=t, default=(f == NAV.HOME)) for f, t, _ in g[4]] for g in NAV.GROUPS}
try:
    nav = st.navigation(GROUPS, position="hidden")   # ซ่อนเมนูเดิม ใช้แถบเมนูไอคอนของเราแทน
except Exception:  # noqa: BLE001  รุ่นเก่าที่ยังไม่มี position
    nav = st.navigation(GROUPS)
st.session_state["_page_title"] = getattr(nav, "title", "ภาพรวม")
nav.run()
