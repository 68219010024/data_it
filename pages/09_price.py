"""หน้า 9 ราคา สต็อก และกำไร: เครื่องคำนวณ สต็อกค้าง ของขาด ราคาเทียบออนไลน์ วงจรชีวิตสินค้า"""
import pandas as pd
import streamlit as st

from core import rv_ui

from core import charts as ch, live as L, ui
from core.config import BRAND_COLORS, COLORS as C
from core.data import apply_filters

D = ui.intro("price")
f = ui.filters(channel=False, note="สต็อกค้าง/ของขาด/ราคาออนไลน์ เป็นผลวิเคราะห์ทั้ง 5 ร้านรวม 12 เดือนล่าสุด")
R, F2 = D["R"], D["F2"]
t = st.tabs([x[1] for x in D["C"]["pages"]["price"]["tabs"]])
with t[0], ui.safe_section("เครื่องคำนวณ"):
    ui.card_head(D, "p_calc")
    c = st.columns(5)
    P = c[0].number_input("ราคาป้าย (บาท)", 500, 200000, 24000, 500, key="cP")
    Dd = c[1].slider("ส่วนลด (%)", 0, 30, 8, key="cD")
    Cc = c[2].slider("ต้นทุน (% ของราคาป้าย)", 50, 99, 88, key="cC")
    I = c[3].slider("ลูกค้าผ่อน 0% (%)", 0, 100, 25, 5, key="cI")
    Rb = c[4].slider("เงินสนับสนุนแบรนด์ (%)", 0.0, 6.0, 2.5, 0.5, key="cR")
    u = L.unit_profit(P, Dd, Cc, I, Rb)
    k = st.columns(4)
    with k[0]:
        ui.kpi("ราคาขายจริง", f"฿{u['net']:,.0f}", f"หลังส่วนลด {Dd}%")
    with k[1]:
        ui.kpi("กำไรขั้นต้น", f"฿{u['gross']:,.0f}", "ราคาขาย − ต้นทุน")
    with k[2]:
        ui.kpi("ค่าบัตร/ผ่อน และเงินสนับสนุน", f"{'+' if u['adj'] >= 0 else '-'}฿{abs(u['adj']):,.0f}", "ปรับเพิ่ม/ลด")
    with k[3]:
        ui.kpi("กำไรต่อชิ้น", f"฿{u['profit']:,.0f}", f"{u['pct']:.1f}% ของราคาขาย", "calc", C["good"] if u["profit"] > 0 else C["bad"])
    need = L.extra_volume_needed(P, Dd, Cc, I, Rb)
    msg = ("ตอนนี้ขายแล้วขาดทุนต่อชิ้น การลดราคาเพิ่มไม่มีทางคุ้ม ควรปรับราคาหรือต้นทุนก่อน" if u["profit"] <= 0 else
           "ถ้าลดราคาเพิ่มอีก 1% จะขาดทุนต่อชิ้น ขายเพิ่มเท่าไรก็ไม่คุ้ม" if need is None else
           f"ถ้าลดราคาเพิ่มอีก 1% ต้องขายเพิ่มอีกราว {need:.0f}% จึงได้กำไรเท่าเดิม")
    (st.success if need is not None and need < 15 else st.warning)(msg)
    ui.explain_key(D, "p_calc", short=f"ตัวอย่างโน้ตบุ๊ก ฿{P:,.0f} ลด {Dd}% เหลือกำไรต่อชิ้น ฿{u['profit']:,.0f} ({u['pct']:.1f}%) · {msg}",
                   method="ค่าบัตร 1.75% × 46% ของใบเสร็จที่จ่ายบัตร และต้นทุนผ่อน 4.1% × สัดส่วนผ่อน (ค่าเฉลี่ยจากข้อมูล)")
with t[1], ui.safe_section("สต็อกค้างและของขาด"):
    a, b = st.columns(2)
    with a:
        ui.card_head(D, "p_dead")
        s = pd.Series(R["dead_by_branch"]).sort_values(ascending=False)
        ch.show(ch.hbar(s.index, s.values, " ล้าน", colors="#E8710A"))
        ui.explain_key(D, "p_dead")
    with b:
        ui.card_head(D, "p_lost")
        s = pd.Series(R["lost_by_brand"]).sort_values(ascending=False)
        ch.show(ch.hbar(s.index, s.values, " ล้าน", colors=[BRAND_COLORS[i] for i in s.index]))
        ui.explain_key(D, "p_lost")
    inv = D["inv"]
    last = inv[inv.month == inv.month.max()]
    ui.card_title("รุ่นที่สต็อกค้างนานสุด (ณ เดือนล่าสุด) ควรล้างก่อน", "calc")
    sk = D["sku"].set_index("sku_id")
    agg = last.groupby("sku_id").agg(**{"มูลค่าสต็อก": ("stock_cost_value", "sum"), "ขายเฉลี่ย 3 เดือน": ("avg_sold_3m", "sum"), "ชิ้นคงเหลือ": ("stock_units_end", "sum")})
    agg["เดือนที่ขายหมด"] = agg["ชิ้นคงเหลือ"] / agg["ขายเฉลี่ย 3 เดือน"].replace(0, float("nan"))
    agg = agg.join(sk[["sku_name", "brand", "category"]]).sort_values("มูลค่าสต็อก", ascending=False)
    agg = agg[agg["เดือนที่ขายหมด"] > 6].head(12)
    ui.table(agg.assign(**{"มูลค่าสต็อก": (agg["มูลค่าสต็อก"] / 1e6).round(2)}).rename(columns={"sku_name": "รุ่น", "brand": "แบรนด์", "category": "หมวด", "มูลค่าสต็อก": "มูลค่าสต็อก (ล้านบาท)"})
             [["รุ่น", "แบรนด์", "หมวด", "มูลค่าสต็อก (ล้านบาท)", "ชิ้นคงเหลือ", "ขายเฉลี่ย 3 เดือน", "เดือนที่ขายหมด"]].round(1))
    ui.glossary("วันค้างสต็อก", "GMROI")
with t[2], ui.safe_section("ราคาเทียบออนไลน์"):
    ui.card_head(D, "p_gap")
    s = pd.Series(R["gap_by_brand"]).sort_values(ascending=False)
    ch.show(ch.hbar(s.index, s.values, "%", colors=[C["bad"] if v > 5 else "#E8710A" if v > 3 else C["primary"] for v in s.values], ref=round(F2["price_gap_total_pct"], 1)))
    ui.explain_key(D, "p_gap")
with t[3], ui.safe_section("วงจรชีวิตสินค้า"):
    a, b = st.columns(2)
    with a:
        ui.card_head(D, "p_age")
        ag = pd.DataFrame(R["age"], columns=["อายุรุ่น", "ส่วนลด %", "กำไรขั้นต้น %", "ยอดขาย (ล้านบาท)"])
        ch.show(ch.bar(ag["อายุรุ่น"], {"ส่วนลด %": ag["ส่วนลด %"], "กำไรขั้นต้น %": ag["กำไรขั้นต้น %"]}, y="%", h=340))
        ui.explain_key(D, "p_age")
    with b:
        ui.card_head(D, "p_cat")
        cur = apply_filters(D["fact"], f)
        cg = cur.groupby("category").agg(**{"ยอดขาย (ล้านบาท)": ("revenue", "sum"), "gp": ("gross_profit", "sum"), "ราคาเฉลี่ย": ("net_price", "mean"), "ผ่อน %": ("installment_share", "mean")})
        cg["กำไรขั้นต้น %"] = cg["gp"] / cg["ยอดขาย (ล้านบาท)"] * 100
        cg["ยอดขาย (ล้านบาท)"] /= 1e6
        cg["ผ่อน %"] *= 100
        cg = cg.drop(columns="gp").sort_values("ยอดขาย (ล้านบาท)", ascending=False)
        if cg.empty:
            ui.empty()
        else:
            ui.table(cg.round(1).reset_index().rename(columns={"category": "หมวด"}))
            ui.explain_key(D, "p_cat", short=f"หมวดกำไรขั้นต้นสูงสุด {cg['กำไรขั้นต้น %'].idxmax()} ({cg['กำไรขั้นต้น %'].max():.1f}%) ต่ำสุด {cg['กำไรขั้นต้น %'].idxmin()} ({cg['กำไรขั้นต้น %'].min():.1f}%)")
rv_ui.block(D, "price")
ui.footer()
