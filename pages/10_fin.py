"""หน้า 10 การเงินและกระแสเงินสด: งบกำไรขาดทุน สาขาขาดทุน เงินสด สต็อก งบประมาณ ผ่อน/หนี้เสีย ค่าเงิน"""
import pandas as pd
import streamlit as st

from core import rv_ui

from core import charts as ch, live as L, ui
from core.config import COLORS as C
from core.data import apply_filters

D = ui.intro("fin")
f = ui.filters(brand=False, channel=False, note="งบการเงินมีระดับสาขา จึงกรองได้ตามภูมิภาค ประเภทสาขา และช่วงเวลา")
fin = apply_filters(D["fin"], f)
if fin.empty:
    ui.empty()
    st.stop()
R, F2 = D["R"], D["F2"]
t = st.tabs([x[1] for x in D["C"]["pages"]["fin"]["tabs"]])
with t[0], ui.safe_section("งบกำไรขาดทุน"):
    ui.card_head(D, "f_wf")
    items, rev = L.pl_items(D, f)
    ch.show(ch.waterfall(items, h=420))
    tb = pd.DataFrame(items, columns=["รายการ", "ล้านบาท"]).assign(**{"% ของยอดขาย": lambda x: x["ล้านบาท"] / rev * 100})
    ui.table(pd.concat([pd.DataFrame([["ยอดขาย", rev, 100.0]], columns=tb.columns), tb]).round(1))
    ui.explain_key(D, "f_wf", short=f"ยอดขาย ฿{rev:,.0f} ล้าน เหลือกำไรสุทธิ ฿{items[-1][1]:,.1f} ล้าน ({items[-1][1] / rev * 100:.1f}%)")
with t[1], ui.safe_section("สาขาขาดทุน"):
    ui.card_head(D, "f_loss")
    g = fin.groupby("name").agg(**{"ยอด (ล้านบาท)": ("revenue", "sum"), "np": ("net_profit", "sum"), "rent": ("rent", "sum")})
    g["กำไรสุทธิ %"] = g["np"] / g["ยอด (ล้านบาท)"] * 100
    g["ค่าเช่า %"] = g["rent"] / g["ยอด (ล้านบาท)"] * 100
    g["กำไรสุทธิ (ล้านบาท)"] = g["np"] / 1e6
    g["ยอด (ล้านบาท)"] /= 1e6
    loss = g[g["np"] < 0].sort_values("กำไรสุทธิ %")
    if loss.empty:
        st.success("ไม่มีสาขาขาดทุนตามตัวกรองนี้")
    else:
        ch.show(ch.hbar(loss.index, loss["กำไรสุทธิ (ล้านบาท)"], " ล้าน", colors=C["bad"]))
        ui.table(loss[["ยอด (ล้านบาท)", "กำไรสุทธิ (ล้านบาท)", "กำไรสุทธิ %", "ค่าเช่า %"]].round(1).reset_index().rename(columns={"name": "สาขา"}))
    ui.explain_key(D, "f_loss", short=f"สาขาขาดทุน {len(loss)} แห่ง รวมขาดทุน ฿{-loss['กำไรสุทธิ (ล้านบาท)'].sum():,.1f} ล้าน" if len(loss) else "ไม่มีสาขาขาดทุน")
with t[2], ui.safe_section("เงินสดและสต็อก"):
    a, b = st.columns(2)
    m = apply_filters(D["fin"], dict(f, period="all")).groupby("month")[["op_cash_flow", "inventory_value", "net_profit"]].sum() / 1e6
    m.index = [str(i)[:7] for i in m.index]
    with a:
        ui.card_head(D, "f_cf")
        ch.show(ch.bar(m.index, {"เงินสดจากการดำเนินงาน": m["op_cash_flow"]}, y="ล้านบาท", h=340, text=False,
                       colors=[C["good"] if v >= 0 else C["bad"] for v in m["op_cash_flow"]]))
        ui.explain_key(D, "f_cf", short=f"เงินสด 12 เดือนล่าสุด ฿{fin.op_cash_flow.sum()/1e6:,.0f} ล้าน ติดลบ {int((m['op_cash_flow'] < 0).sum())} เดือนจาก 36 เดือน")
    with b:
        ui.card_head(D, "f_inv")
        ch.show(ch.line(m[["inventory_value"]].rename(columns={"inventory_value": "มูลค่าสต็อก"}), y="ล้านบาท", h=340))
        ui.explain_key(D, "f_inv", short=f"สต็อกเดือนล่าสุด ฿{m['inventory_value'].iloc[-1]:,.0f} ล้าน เทียบ ฿{m['inventory_value'].iloc[0]:,.0f} ล้านเมื่อ 3 ปีก่อน")
with t[3], ui.safe_section("งบประมาณ"):
    ui.card_head(D, "f_bud")
    b_ = fin.groupby("name").agg(rev=("revenue", "sum"), bud=("budget_revenue", "sum"))
    b_["a"] = b_.rev / b_.bud * 100
    b_ = b_.sort_values("a").head(8)
    ch.show(ch.hbar(b_.index, b_["a"], "%", colors=[C["bad"] if v < 95 else "#E8710A" if v < 100 else C["good"] for v in b_["a"]], ref=100))
    ui.explain_key(D, "f_bud", short=f"ต่ำกว่าเป้ามากสุด: {', '.join(f'{i} {v:.0f}%' for i, v in b_['a'].head(3).items())}")
with t[4], ui.safe_section("ผ่อนและหนี้เสีย"):
    ui.card_head(D, "f_ins")
    ins = R["ins"]
    c = st.columns(4)
    with c[0]:
        ui.kpi("ยอดขายแบบผ่อน", f"{ins['share']:.1f}%", f"฿{ins['rev']:,.0f} ล้าน")
    with c[1]:
        ui.kpi("ต้นทุนผ่อน 0%", f"฿{fin.installment_cost.sum()/1e6:,.1f} ล้าน", "ตามตัวกรอง", "calc", C["warn"])
    with c[2]:
        ui.kpi("หนี้เสีย", f"฿{fin.bad_debt.sum()/1e6:,.1f} ล้าน", f"{F2['bad_debt_pct_ins']:.1f}% ของยอดผ่อน", "calc", C["bad"])
    with c[3]:
        ui.kpi("ค่าธรรมเนียมบัตร", f"฿{fin.card_fee.sum()/1e6:,.1f} ล้าน", "ตามตัวกรอง")
    ui.explain_key(D, "f_ins")
with t[5], ui.safe_section("ค่าเงิน"):
    ui.card_head(D, "f_fx")
    fx = D["fx"]
    sens = F2["fx_sens_per_baht"]
    d = st.slider("ค่าเงินบาทเปลี่ยน (บาทต่อ 1 ดอลลาร์: บวก = บาทอ่อน)", -3.0, 3.0, 0.0, 0.25, key="fxD")
    np_ = fin.net_profit.sum() if f["period"] == "ltm" and not (f["regions"] or f["types"]) else D["F1"]["overview"]["net_profit"]
    imp = d * sens
    c = st.columns(3)
    with c[0]:
        ui.kpi("ค่าเงินที่สมมติ", f"{R['fx_last'] + d:.2f} บาท", f"ล่าสุด {R['fx_last']:.2f} บาท")
    with c[1]:
        ui.kpi("กำไรสุทธิเปลี่ยน", f"฿{imp/1e6:+,.0f} ล้าน", "ต่อปี (ต้นทุนนำเข้า)", "calc", C["bad"] if imp < 0 else C["good"])
    with c[2]:
        ui.kpi("กำไรสุทธิใหม่ (ทั้ง 5 ร้านรวม)", f"฿{(np_ + imp)/1e6:,.0f} ล้าน", f"{(np_ + imp) / D['F1']['overview']['revenue'] * 100:.1f}% ของยอดขาย", "calc")
    s = fx.set_index(fx.month.str[:7])[["usd_thb"]].rename(columns={"usd_thb": "บาทต่อดอลลาร์"})
    ch.show(ch.line(s, y="บาท", h=280))
    ui.explain_key(D, "f_fx", method="ต้นทุนสินค้า 12 เดือนล่าสุดส่วนที่ผูกกับดอลลาร์ × การเปลี่ยนค่าเงิน (ไม่ปรับราคาขาย)")
rv_ui.block(D, "fin")
ui.footer()
