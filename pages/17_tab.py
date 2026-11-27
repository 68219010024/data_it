"""หน้า 17 ตารางข้อมูลและพจนานุกรม: ดูข้อมูลสะอาดจริง ค้นหา กรองธง และความหมายของทุกคอลัมน์"""
import pandas as pd
import streamlit as st

from core import rv_ui

from core import dictionary as DIC, ui
from core.data import apply_filters

D = ui.intro("tab")
f = ui.filters()
t = st.tabs(["ข้อมูลรายการขาย", "ตารางคะแนนสาขา", "ตารางคะแนนแบรนด์", "พจนานุกรมตัวชี้วัด", "ความหมายคอลัมน์"])
with t[0], ui.safe_section("ตารางข้อมูล"):
    ui.card_head(D, "tb_t", title="ข้อมูลรายการขาย (ข้อมูลสะอาด ตามตัวกรอง)")
    c = st.columns([2, 2, 1])
    flag = c[0].selectbox("แสดงเฉพาะแถวที่", ["ทุกแถวที่ใช้วิเคราะห์", "ถูกแทนค่า/แก้ไข", "แถวซ้ำ (ติดธง ไม่นับ)"], key="tb_flag")
    q = c[1].text_input("ค้นหารุ่น เช่น NB-10", key="tb_q")
    n = c[2].selectbox("จำนวนแถว", [100, 500, 2000], key="tb_n")
    base = D["fact_all"] if flag != "ทุกแถวที่ใช้วิเคราะห์" else D["fact"]
    df = apply_filters(base, f)
    if flag == "ถูกแทนค่า/แก้ไข":
        df = df[(df.spike_flag + df.negprice_flag + df.missprice_flag + df.cogs_filled_flag + df.brand_fixed_flag) > 0]
    elif flag.startswith("แถวซ้ำ"):
        df = df[df.is_dup == 1]
    if q:
        df = df[df.sku_name.str.contains(q, case=False, na=False)]
    st.caption(f"พบ {len(df):,} แถว แสดง {min(n, len(df)):,} แถวแรก")
    cols = ["month", "branch_id", "sku_name", "brand", "category", "channel", "units", "list_price", "net_price", "revenue", "gross_profit",
            "units_raw", "net_price_raw", "brand_raw", "is_dup", "spike_flag", "negprice_flag", "missprice_flag", "cogs_filled_flag", "brand_fixed_flag", "use"]
    ui.table(df[cols].head(n), height=420)
    ui.explain_key(D, "tb_t", short="ทุกแถวมีคอลัมน์ค่าดิบ (_raw) และธงบอกว่าถูกแก้หรือไม่ ตรวจย้อนได้ทุกแถว")
with t[1], ui.safe_section("ตารางคะแนนสาขา"):
    ui.table(D["bs"].round(2), height=460)
with t[2], ui.safe_section("ตารางคะแนนแบรนด์"):
    ui.table(D["bd"].round(2))
with t[3], ui.safe_section("พจนานุกรม"):
    ui.card_head(D, "tb_g")
    g = D["C"]["pages"]["tab"]["tables"][1]
    ui.table(pd.DataFrame(g["rows"], columns=g["head"]))
    ui.explain_key(D, "tb_g")
with t[4], ui.safe_section("ความหมายคอลัมน์"):
    for name, rows in DIC.COLUMNS.items():
        st.markdown(f"**{name}**")
        ui.table(pd.DataFrame(rows, columns=["คอลัมน์", "ความหมาย"]))
rv_ui.block(D, "tab")
ui.footer()
