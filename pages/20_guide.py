"""หน้า 20 คู่มือย่อ: ใช้เว็บนี้ใน 2 นาที"""
import streamlit as st

from core import rv_ui

from core import nav as NAV, ui
from core.config import COLORS as C

D = ui.intro("guide")
f = ui.filters(brand=False, channel=False, period=False, region=False)
a, b = st.columns([3, 2])
with a, ui.safe_section("คู่มือ"):
    ui.card_head(D, "gd_s")
    for t, d in D["C"]["guide"]:
        st.markdown(f'<div style="border-left:4px solid {C["teal"]};padding:6px 12px;background:#F4F6F8;border-radius:6px;margin-bottom:8px"><b>{ui.md(t)}</b><div>{ui.md(d)}</div></div>',
                    unsafe_allow_html=True)
    ui.explain_key(D, "gd_s")
with b, ui.safe_section("ข้อควรรู้"):
    ui.card_head(D, "gd_k")
    st.markdown("""
- ข้อมูลทั้งหมดเป็นข้อมูลจำลอง ติดป้ายทุกจุด
- ข้อมูลไม่เคยถูกลบ ใช้ติดธงและแทนค่า
- ตัวเลขทุกหน้ามาจากข้อมูลชุดเดียวกัน (ตรวจได้ที่หน้าคุณภาพข้อมูล > ตรวจความสอดคล้อง)
- โหลดข้อมูลครั้งเดียวต่อเซิร์ฟเวอร์ เปลี่ยนหน้าเร็ว (เป้าไม่เกิน 3 วินาทีต่อหน้า)
- ขึ้นออนไลน์ได้ฟรีด้วย Streamlit Community Cloud (ดู DEPLOY.md)
""")
    st.markdown("**ป้ายสีบนการ์ด**  " + " ".join(ui.tag(k) for k in ["real", "calc", "sim", "prop"]), unsafe_allow_html=True)
    ui.dec_legend()
st.markdown("#### ทุกหน้าในเว็บ")
for g in NAV.GROUPS:
    cols = st.columns(len(g[4]) + 1)
    cols[0].markdown(f"**{g[1]}**")
    for col, (fp, tt, _) in zip(cols[1:], g[4]):
        with col:
            ui._link(NAV.page_path(fp), f"→ {tt}")
rv_ui.block(D, "guide")
ui.footer()
