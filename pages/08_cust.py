"""หน้า 8 ลูกค้าและโปรโมชั่น: RFM ซื้อพ่วง ความไวต่อราคา ผลโปรผ่อน 0% และวิธีจ่ายเงิน"""
import pandas as pd
import streamlit as st

from core import rv_ui

from core import charts as ch, export as EX, ui
from core.config import COLORS as C

D = ui.intro("cust")
f = ui.filters(brand=False, channel=False, period=False, region=False)
R = D["R"]
t = st.tabs([x[1] for x in D["C"]["pages"]["cust"]["tabs"]])
with t[0], ui.safe_section("กลุ่มลูกค้า"):
    g = ui.calc("rfm")
    seg = g.groupby("กลุ่ม").agg(**{"จำนวนลูกค้า": ("monetary", "size"), "ยอดรวม (ล้านบาท)": ("monetary", "sum"), "ซื้อล่าสุด (วันก่อน)": ("recency", "median"),
                                   "ครั้งที่ซื้อ": ("frequency", "mean")})
    seg["ยอดรวม (ล้านบาท)"] /= 1e6
    seg = seg.sort_values("ยอดรวม (ล้านบาท)", ascending=False)
    a, b = st.columns([3, 2])
    with a:
        ui.card_head(D, "c_rfm")
        cols = {"แชมเปี้ยน": C["good"], "ลูกค้าประจำ": C["primary"], "เสี่ยงหาย (เคยซื้อมาก)": "#C8102E", "หลับไปแล้ว": C["grey"], "ลูกค้าใหม่": "#0E8F9A", "ทั่วไป": "#6C8EBF"}
        ch.show(ch.hbar(seg.index, seg["จำนวนลูกค้า"], " คน", colors=[cols.get(i, C["primary"]) for i in seg.index], fmt="{:,.0f}"))
        ui.table(seg.round(1).reset_index())
        risk = g[g["กลุ่ม"] == "เสี่ยงหาย (เคยซื้อมาก)"]
        ui.explain_key(D, "c_rfm", short=f"กลุ่มเสี่ยงหาย {len(risk):,} คน เคยใช้เงินรวม ฿{risk.monetary.sum()/1e6:,.0f} ล้าน คือกลุ่มที่ควรดึงกลับก่อน",
                       method="RFM แบ่ง 5 ระดับด้วยควินไทล์ แล้วจัดกลุ่มตามกติกา", n=f"{len(g):,} ลูกค้า")
        ui.dl("ดาวน์โหลดรายชื่อลูกค้าเสี่ยงหาย (CSV)", EX.to_csv(risk.reset_index()[["customer_id", "segment", "recency", "frequency", "monetary"]]),
                           "ลูกค้าเสี่ยงหาย.csv", "text/csv")
        ui.glossary("RFM")
    with b:
        ui.card_head(D, "c_rfm2")
        s2 = pd.DataFrame(R["rfm_seg"], columns=["อาชีพ", "จำนวน", "ใช้จ่ายเฉลี่ย"]).sort_values("ใช้จ่ายเฉลี่ย", ascending=False)
        ch.show(ch.hbar(s2["อาชีพ"], s2["ใช้จ่ายเฉลี่ย"] / 1000, " พัน", fmt="{:,.1f}"))
        ui.explain_key(D, "c_rfm2")
with t[1], ui.safe_section("ซื้อพ่วง"):
    ui.card_head(D, "c_cx")
    cx = pd.DataFrame(R["cross"], columns=["ซื้อ", "แล้วมักซื้อ", "จำนวนใบเสร็จ", "ความน่าจะเป็น %", "ค่ายก (lift)"])
    ui.table(cx)
    ui.explain_key(D, "c_cx", method="กฎความสัมพันธ์ (association rules): support, confidence, lift จากใบเสร็จตัวอย่าง")
    ui.glossary("ค่ายก (lift)")
with t[2], ui.safe_section("ความไวต่อราคา"):
    ui.card_head(D, "c_el")
    el = pd.Series(R["elast"]).sort_values()
    cat = {r[0]: r for r in R["cat"]}
    d = st.slider("ลองลดราคา (%)", 1, 15, 5, key="el_d")
    rows = []
    for k_, e in el.items():
        gm = cat[k_][2]
        u = 1 + abs(e) * d / 100
        prof = u * (gm - d) / gm * 100 - 100 if gm else float("nan")
        rows.append([k_, round(e, 2), f"{(u - 1) * 100:+.1f}%", f"{prof:+.0f}%", "คุ้ม" if prof > 0 else "ไม่คุ้ม"])
    ch.show(ch.hbar(el.index, -el.values, " เท่า", colors=[C["good"] if v < -1 else C["grey"] for v in el.values], ref=1, fmt="{:.2f}"))
    ui.table(pd.DataFrame(rows, columns=["หมวด", "ความยืดหยุ่น", f"ชิ้นเพิ่มเมื่อลด {d}%", "กำไรขั้นต้นรวมเปลี่ยน", "ผล"]))
    ui.explain_key(D, "c_el", method="log-log regression ของจำนวนชิ้นกับราคาสุทธิ (หักค่าเฉลี่ยรายรุ่น-สาขา) · กำไรเปลี่ยน = ชิ้นที่เพิ่ม × (กำไรขั้นต้น% − ส่วนลด%)")
    ui.glossary("ความไวต่อราคา")
with t[3], ui.safe_section("ผลโปรผ่อน 0%"):
    ui.card_head(D, "c_did")
    did = R["did"]
    a, b = st.columns([3, 2])
    with a:
        df = pd.DataFrame({"สาขาที่จัดโปร": R["did_t"], "สาขาที่ไม่จัด": R["did_c"]}, index=R["did_months"])
        ch.show(ch.line(df, y="ดัชนียอดชิ้น (พ.ค.-ก.ค. = 100)", h=340, markers=True, colors={"สาขาที่จัดโปร": "#E8710A", "สาขาที่ไม่จัด": C["primary"]}))
    with b:
        ui.kpi("ยอดชิ้นเพิ่มจากโปร", f"{did['uplift_pct']:+.0f}%", f"ช่วงมั่นใจ 95%: {did['ci_lo']:.0f}% ถึง {did['ci_hi']:.0f}%", "calc", C["good"])
        ui.kpi("กำไรสุทธิที่เปลี่ยน 3 เดือน", f"฿{did['profit_effect_baht']/1e6:+.1f} ล้าน", f"กำไรสุทธิ% สาขาจัดโปร {did['margin_treated_pre']:.1f}% → {did['margin_treated_post']:.1f}%", "calc", C["bad"])
    ui.explain_key(D, "c_did", method=f"Difference-in-differences (สาขาจัดโปร {did['n_treated']} แห่ง เทียบ {did['n_control']} แห่ง ไม่รวมสาขามหาวิทยาลัย) + bootstrap 1,000 รอบ")
    ui.glossary("DiD")
with t[4], ui.safe_section("วิธีจ่ายเงิน"):
    ui.card_head(D, "c_pay")
    labs = ["เงินสด/โอน", "QR/พร้อมเพย์", "บัตรเครดิต", "ผ่อนชำระ"]
    ch.show(ch.bar(labs, {"ช่วงปกติ": R["pay_mix"]["0"], "ช่วงโปรผ่อน 0%": R["pay_mix"]["1"]}, y="% ของใบเสร็จ", h=340))
    ui.explain_key(D, "c_pay")
rv_ui.block(D, "cust")
ui.footer()
