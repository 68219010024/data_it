"""หน้า 12 คุณภาพข้อมูล: 4 ด้านคุณภาพ บัญชีปัญหา (วิธีแก้ + ผู้รับผิดชอบ) ความสอดคล้อง และรายละเอียดแต่ละปัญหา

หลักการ: ไม่ลบแถวใด แทนค่าที่ผิดและเก็บค่าเดิมในคอลัมน์ _raw ติดธงค่าสงสัย จึงตรวจย้อนได้ทุกแถว
"""
import pandas as pd
import streamlit as st

from core import rv_ui

from core import charts as ch, live as L, ui
from core.config import COLORS as C

D = ui.intro("qual")
f = ui.filters(brand=False, channel=False, period=False, region=False)
Q, FA = D["quality"], D["fact_all"]
BRG = Q["bridge"]
tot = Q["rows_raw"]
n_fix = Q["brand_variants"] + Q["spikes"] + Q["neg_price"] + Q["missing_price"] + Q["missing_cogs"]
# ป้องกันไม่ให้เกิดซ้ำ + ผู้รับผิดชอบ (ข้อเสนอของทีม)
PREVENT = {"Q1": ("ระบบนำเข้าตรวจคีย์ซ้ำก่อนบันทึก และเก็บประวัติไฟล์ที่นำเข้าแล้ว", "ฝ่ายไอที (ทีมข้อมูล)", "30 วัน"),
           "Q2": ("ให้เลือกแบรนด์จากรายการใน POS แทนการพิมพ์เอง", "ฝ่ายจัดซื้อ + ฝ่ายไอที", "30 วัน"),
           "Q3": ("ตั้งเตือนเมื่อจำนวนต่อแถวเกิน 5 เท่าของค่าปกติ ให้ผู้จัดการสาขายืนยัน", "ผู้จัดการสาขา", "30 วัน"),
           "Q4": ("บันทึกส่วนลดครั้งเดียว ระบบไม่ยอมให้ราคาติดลบ", "ฝ่ายบัญชี", "30 วัน"),
           "Q5": ("บังคับกรอกราคาก่อนปิดบิล", "ฝ่ายไอที", "30 วัน"),
           "Q6": ("ดึงต้นทุนจากใบสั่งซื้ออัตโนมัติทุกเดือน", "ฝ่ายบัญชี + จัดซื้อ", "90 วัน"),
           "Q7": ("บันทึกปฏิทินงานมหกรรม/โปรคู่กับยอดขาย เพื่ออธิบายค่าสูงผิดปกติ", "ฝ่ายการตลาด", "90 วัน"),
           "Q8": ("บันทึกวันเปิด-ปิดสาขาในตารางสาขา และแยกสาขาใหม่ออกจากการเทียบการโต", "ทีมข้อมูล", "ทำแล้ว"),
           "Q9": ("เก็บใบเสร็จทุกใบจาก POS พร้อมเวลา", "ฝ่ายไอที", "365 วัน"),
           "Q10": ("เชื่อมข้อมูลจริง: ค่าเงิน ธปท. รายได้ครัวเรือน สสช. ราคาคู่แข่ง", "ทีมข้อมูล", "90 วัน")}
iss = pd.DataFrame(D["C"]["issues"])
iss["ป้องกันครั้งต่อไป"] = iss["id"].map(lambda i: PREVENT.get(i, ("", "", ""))[0])
iss["ผู้รับผิดชอบ"] = iss["id"].map(lambda i: PREVENT.get(i, ("", "", ""))[1])
iss["กำหนดเสร็จ"] = iss["id"].map(lambda i: PREVENT.get(i, ("", "", ""))[2])
ACT = {"ติดธง": "#244A8A", "แทนค่า": "#8A4204", "ปล่อยไว้": "#3A444F", "ติดป้าย": "#0B5F58"}

t = st.tabs([x[1] for x in D["C"]["pages"]["qual"]["tabs"]])
with t[0], ui.safe_section("สรุป 4 ด้าน"):
    rec = L.reconciliation(D)
    dims = [("ความครบถ้วน", "ผ่าน มีข้อจำกัด", C["warn"], "#FDF0E1", f"ราคาว่าง {Q['missing_price']/tot*100:.2f}% ต้นทุนว่าง {Q['missing_cogs']/tot*100:.2f}%", "เกณฑ์ว่างไม่เกิน 5% · สาขาเปิดใหม่ 2 แห่งไม่มีข้อมูลก่อนเปิด"),
            ("ความถูกต้อง", "ผ่าน หลังแก้", "#0B5F58", "#E3F3F0", f"แถวซ้ำ {Q['duplicates']:,} · ยอดพุ่ง {Q['spikes']} · ราคาติดลบ {Q['neg_price']}", "แก้ด้วยการติดธงและแทนค่า ค่าเดิมเก็บไว้ทุกแถว"),
            ("ความสอดคล้อง", "ผ่าน" if (rec["ผล"] == "▲ ผ่าน").all() else "ไม่ผ่าน", "#0B5F58" if (rec["ผล"] == "▲ ผ่าน").all() else C["bad"], "#E3F3F0",
             f"ตัวเลขทุกหน้าตรงกัน (ผ่าน {(rec['ผล'] == '▲ ผ่าน').sum()} จาก {len(rec)} ข้อ)", "ยอดสาขา แบรนด์ งบกำไรขาดทุน และกระทบยอดก่อน-หลัง"),
            ("ความเป็นปัจจุบัน", "ข้อมูลจำลอง", C["warn"], "#FDF0E1", "ข้อมูล พ.ย. 2566 - ต.ค. 2569", "ค่าเงิน ราคาออนไลน์ และดัชนีทำเล เป็นข้อมูลจำลอง")]
    cols = st.columns(4)
    for col, (tt, s_, c_, bg, l1, l2) in zip(cols, dims):
        col.markdown(f'<div class="dc-card" style="border-top:6px solid {c_}"><div style="color:{C["muted"]}">{tt}</div>'
                     f'<span class="dc-tag" style="background:{bg};color:{c_};font-size:.9rem">{s_}</span><div style="margin-top:6px">{l1}</div>'
                     f'<div style="font-size:.85rem;color:{C["muted"]}">{l2}</div></div>', unsafe_allow_html=True)
    k = st.columns(4)
    with k[0]:
        ui.kpi("แถวที่ลบทิ้ง", "0", "ไม่ลบแถวใด ใช้ติดธงและแทนค่า", "calc", "#0B5F58")
    with k[1]:
        ui.kpi("แถวที่แทนค่า", f"{n_fix:,}", f"{n_fix/tot*100:.1f}% ของ {tot:,} แถว ค่าเดิมเก็บไว้", "calc", "#244A8A")
    with k[2]:
        ui.kpi("แถวติดธงไม่นับ", f"{Q['duplicates']:,}", "แถวซ้ำ ยังอยู่ในตาราง", "calc", "#E8710A")
    with k[3]:
        ui.kpi("ผลต่างกระทบยอด", f"{BRG['check_diff']:.2f} บาท", "ก่อน-หลังทำความสะอาด ต้องเป็น 0", "calc", "#0B5F58")
    ui.card_head(D, "q_sum")
    cnt = iss.groupby(["dim", "action"]).size().unstack(fill_value=0)
    ch.show(ch.bar(cnt.index, {a: cnt[a] for a in cnt.columns}, y="จำนวนปัญหา", barmode="stack", h=300, fmt=".0f"))
    ui.explain_key(D, "q_sum")
with t[1], ui.safe_section("บัญชีปัญหา"):
    ui.card_title("บัญชีปัญหาข้อมูล: เลือกปัญหาเพื่อดูรายละเอียด วิธีแก้ และผู้รับผิดชอบ", "calc")
    act = st.radio("กรองตามวิธีจัดการ", ["ทั้งหมด", "ติดธง", "แทนค่า", "ปล่อยไว้", "ติดป้าย"], horizontal=True, key="q_act")
    view = iss if act == "ทั้งหมด" else iss[iss.action == act]
    ui.table(view[["id", "dim", "title", "n", "action", "ผู้รับผิดชอบ", "กำหนดเสร็จ"]].rename(
        columns={"id": "รหัส", "dim": "ด้าน", "title": "ปัญหา", "n": "จำนวน", "action": "วิธีจัดการ"}))
    if len(view):
        pick = st.selectbox("ดูรายละเอียดปัญหา", view["id"].tolist(), format_func=lambda i: f"{i}: {iss.set_index('id').loc[i, 'title']}", key="q_pick")
        r = iss.set_index("id").loc[pick]
        st.markdown(f'''<div class="dc-card" style="border-left:6px solid {ACT.get(r["action"], C["primary"])}">
<h3 style="margin:0 0 6px">{pick}: {r["title"]} <span class="dc-tag" style="background:#EEF0F3;color:{ACT.get(r["action"])}">{r["action"]}</span></h3>
<div><b>ด้านคุณภาพ:</b> {r["dim"]} · <b>อยู่ที่ไหน:</b> {r["table"]} · {r["where"]}</div>
<div><b>จำนวนที่พบ:</b> {r["n"]}</div><div><b>ตัวอย่างจุดที่พบ:</b> {r["example"]}</div>
<div><b>จัดการอย่างไร (ทำแล้ว):</b> {r["how"]}</div><div><b>ผลกระทบต่อตัวเลข:</b> {r["impact"]}</div>
<div style="margin-top:8px;padding-top:8px;border-top:1px dashed #DDE2E8"><b>ป้องกันครั้งต่อไป:</b> {r["ป้องกันครั้งต่อไป"]}<br>
<b>ผู้รับผิดชอบ:</b> {r["ผู้รับผิดชอบ"]} · <b>กำหนดเสร็จ:</b> {r["กำหนดเสร็จ"]} {ui.tag("prop")}</div></div>''', unsafe_allow_html=True)
    st.caption("หลักการ: ไม่ลบแถวใด แก้ค่าที่ผิดด้วยการแทนค่าและเก็บค่าเดิมไว้ ค่าที่น่าสงสัยให้ติดธง จึงตรวจย้อนได้ทุกแถว")
with t[2], ui.safe_section("ความสอดคล้อง"):
    ui.card_head(D, "q_rec")
    rec = L.reconciliation(D)
    ui.table(rec.round(3))
    ui.explain_key(D, "q_rec", short=f"ผ่าน {(rec['ผล'] == '▲ ผ่าน').sum()} จาก {len(rec)} ข้อ (เกณฑ์: ต่างไม่เกิน 0.01 ล้านบาท) ตัวเลขทุกหน้ามาจากข้อมูลชุดเดียวกัน",
                   method="คำนวณสดทุกครั้งที่เปิดหน้า จากข้อมูลสะอาด งบการเงิน และตารางคะแนน")
with t[3], ui.safe_section("ข้อมูลซ้ำ"):
    ui.card_head(D, "q_dup")
    dup = FA[FA.is_dup == 1]
    m = dup.groupby("month").size()
    m.index = [str(i)[:7] for i in m.index]
    ch.show(ch.bar(m.index, {"แถวซ้ำ": m.values}, y="แถว", h=300, text=False, colors="#E8710A"))
    ui.table(dup.head(8)[["row_id", "month", "branch_id", "sku_name", "channel", "units", "net_price", "revenue", "is_dup", "use"]])
    ui.explain_key(D, "q_dup", short=f"พบ {len(dup):,} แถว ยอดรวม ฿{dup.revenue.sum()/1e6:,.0f} ล้าน ติดธง is_dup=1 และ use=0 (ไม่นับ แต่ไม่ลบ)")
with t[4], ui.safe_section("ค่าว่างและราคาผิด"):
    ui.card_head(D, "q_miss")
    c = st.columns(3)
    with c[0]:
        ui.kpi("ราคาว่าง → แทนค่า", f"{int(FA.missprice_flag.sum()):,} แถว", "missprice_flag = 1")
    with c[1]:
        ui.kpi("ราคาติดลบ → แทนค่า", f"{int(FA.negprice_flag.sum()):,} แถว", "negprice_flag = 1")
    with c[2]:
        ui.kpi("ต้นทุนว่าง → คำนวณ", f"{int(FA.cogs_filled_flag.sum()):,} แถว", "cogs_filled_flag = 1")
    ex = FA[(FA.missprice_flag == 1) | (FA.negprice_flag == 1)].head(8)
    ui.table(ex[["row_id", "month", "sku_name", "net_price_raw", "net_price", "revenue_raw", "revenue", "missprice_flag", "negprice_flag"]])
    ui.explain_key(D, "q_miss")
with t[5], ui.safe_section("ยอดพุ่ง"):
    ui.card_head(D, "q_out")
    sp = FA[FA.spike_flag == 1]
    ch.show(ch.scatter(sp.assign(n=sp.sku_name), "units_raw", "units", "n", xl="จำนวนเดิม (ผิด)", yl="จำนวนหลังแทนค่า", h=340))
    ui.table(sp.head(8)[["row_id", "month", "branch_id", "sku_name", "units_raw", "units", "revenue_raw", "revenue"]])
    ui.explain_key(D, "q_out", short=f"{len(sp)} แถวที่จำนวนเกินปกติราว 10 เท่า ลดยอดรวม ฿{abs(BRG['spike_replaced'])/1e6:,.0f} ล้าน หลังแทนด้วยค่ากลาง (เก็บค่าเดิมใน units_raw)")
with t[6], ui.safe_section("ชื่อแบรนด์"):
    ui.card_head(D, "q_br")
    bf = FA[FA.brand_fixed_flag == 1].groupby(["brand_raw", "brand"]).size().reset_index(name="แถว").sort_values(["brand", "แถว"], ascending=[True, False])
    ui.table(bf.rename(columns={"brand_raw": "ชื่อที่พบ", "brand": "แปลงเป็น"}), height=360)
    ui.explain_key(D, "q_br", short=f"{len(bf)} รูปแบบการสะกด รวม {int(bf['แถว'].sum()):,} แถว แปลงเป็นชื่อมาตรฐาน 12 แบรนด์ ชื่อเดิมเก็บใน brand_raw")
with t[7], ui.safe_section("กระทบยอด"):
    ui.card_head(D, "q_br2")
    items = [("ยอดดิบ", BRG["revenue_raw"] / 1e6), ("ตัดแถวซ้ำ", BRG["duplicates_removed_from_use"] / 1e6), ("แทนยอดพุ่ง", BRG["spike_replaced"] / 1e6),
             ("แทนราคาว่าง/ติดลบ", BRG["price_replaced"] / 1e6), ("ยอดสะอาด", BRG["revenue_clean"] / 1e6)]
    ch.show(ch.waterfall(items, h=360))
    ui.table(pd.DataFrame(items, columns=["ขั้น", "ล้านบาท (36 เดือน)"]).round(1))
    ui.explain_key(D, "q_br2", short=f"ยอดดิบ ฿{items[0][1]:,.1f} ล้าน − ซ้ำ ฿{-items[1][1]:,.1f} − ยอดพุ่ง ฿{-items[2][1]:,.1f} + ราคาแทน ฿{items[3][1]:,.1f} = ยอดสะอาด ฿{items[-1][1]:,.1f} ล้าน (ผลต่าง {BRG['check_diff']:.2f} บาท)")
rv_ui.block(D, "qual")
ui.footer()
