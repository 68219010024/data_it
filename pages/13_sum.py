"""หน้า 13 สรุปผลการวิเคราะห์: คำตอบ 3 ข้อสำคัญพร้อมหลักฐาน และคำถาม-คำตอบสั้น"""
import pandas as pd
import streamlit as st

from core import rv_ui

from core import nav as NAV, ui
from core.config import COLORS as C

D = ui.intro("sum")
f = ui.filters(brand=False, channel=False, period=False, region=False)
C_ = D["C"]
go = [[("แบรนด์", "brand"), ("ช่วงเวลา", "time")], [("ปัญหาและแนวทาง", "prob"), ("ราคา สต็อก กำไร", "price")], [("น่าลงทุนหรือไม่", "inv"), ("จำลองคุ้มทุน", "scen")]]
cols = st.columns(3)
for i, (col, q) in enumerate(zip(cols, C_["qcards"])):
    with col, ui.safe_section(f"คำตอบข้อ {i + 1}"):
        ev = "".join(f"<li>{ui.md(e)}</li>" for e in q["evid"])
        st.markdown(f'''<div class="dc-card" style="border-top:6px solid {[C['good'], '#E8710A', C['primary']][i]};min-height:330px">
<div style="display:flex;gap:10px;align-items:center"><span style="width:34px;height:34px;border-radius:50%;background:{C['primary']};color:#fff;display:flex;align-items:center;justify-content:center;font-weight:700;flex:none">{i + 1}</span>
<h3 style="margin:0">{ui.md(q["q"])}</h3></div><div style="font-size:1.05rem;margin:8px 0">{ui.md(q["a"])}</div><ul style="margin:0;padding-left:20px">{ev}</ul>
<div style="margin-top:6px">{ui.tag("calc")}</div></div>''', unsafe_allow_html=True)
        g = st.columns(2)
        for gc, (lab, key) in zip(g, go[i]):
            with gc, st.container(key=f"hlgo_sum_{i}_{key}"):
                ui._link(NAV.path_of(key), f"{lab} →")
with ui.safe_section("คำถาม-คำตอบ"):
    ui.card_title("คำถาม-คำตอบสั้นๆ (เตรียมตอบกรรมการ)", "calc")
    qa = C_["pages"]["sum"]["tables"][0]
    ui.table(pd.DataFrame(qa["rows"], columns=qa["head"]))
    ui.plain("ทั้งหมดนี้สรุปได้ประโยคเดียว: ร้านขายได้มากขึ้นทุกปี แต่ลดราคามากไป ของค้างเยอะ และบางสาขาค่าเช่าแพงเกิน จึงเหลือกำไรน้อย ต้องแก้สามเรื่องนี้ก่อนลงทุนเพิ่ม")
rv_ui.block(D, "sum")
ui.footer()
