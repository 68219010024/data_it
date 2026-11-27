"""หน้า 16 จำลองสถานการณ์: เปิดสาขาใหม่ (NPV/คืนทุน) ปิดสาขาที่ขาดทุน และจุดคุ้มทุน"""
import pandas as pd
import streamlit as st

from core import rv_ui

from core import charts as ch, live as L, ui
from core.config import COLORS as C

D = ui.intro("scen")
f = ui.filters(brand=False, channel=False, period=False, region=False)
nb = D["R"]["nb"]
t = st.tabs([x[1] for x in D["C"]["pages"]["scen"]["tabs"]])
with t[0], ui.safe_section("เปิดสาขาใหม่"):
    ui.card_head(D, "sc_cf")
    c = st.columns(4)
    sc = c[0].radio("สถานการณ์", list(L.SCEN), index=1, key="sc", horizontal=False)
    cap = c[1].slider("งบลงทุน (% ของประมาณการ)", 60, 160, 100, 10, key="scCap")
    rate = c[2].slider("อัตราคิดลด (% ต่อปี)", 4, 18, 10, 1, key="scRate")
    ramp = c[3].slider("เดือนที่ยอดขายเต็มที่", 4, 24, 10, 1, key="scRamp")
    r = L.new_branch(nb, sc, cap, rate, ramp)
    k = st.columns(4)
    with k[0]:
        ui.kpi("กำไรรวม 5 ปี คิดเป็นเงินวันนี้", f"฿{r['npv']/1e6:,.1f} ล้าน", "มากกว่า 0 = คุ้ม", "prop", C["good"] if r["npv"] > 0 else C["bad"])
    with k[1]:
        ui.kpi("คืนทุน", f"{r['payback']} เดือน" if r["payback"] else "เกิน 60 เดือน", "เงินสะสมกลับมาเป็นบวก", "prop")
    with k[2]:
        ui.kpi("ผลตอบแทนรวม (ROI)", f"{r['roi_pct']:,.0f}%", "กำไรสะสม 5 ปี ÷ เงินลงทุน", "prop")
    with k[3]:
        ui.kpi("เงินลงทุน", f"฿{r['capex']/1e6:,.1f} ล้าน", "ตกแต่ง + มัดจำ", "prop")
    cum = pd.DataFrame({f"สถานการณ์{n}": L.new_branch(nb, n, cap, rate, ramp)["cum"] for n in L.SCEN}) / 1e6
    ch.show(ch.line(cum, y="เงินสะสม (ล้านบาท)", x="เดือนหลังเปิด", h=360, ref=0,
                    colors={"สถานการณ์ดีที่สุด": C["good"], "สถานการณ์ปกติ": C["primary"], "สถานการณ์แย่ที่สุด": C["bad"]},
                    dash={f"สถานการณ์{n}": "solid" if n == sc else "dot" for n in L.SCEN}))
    ui.explain_key(D, "sc_cf", short=f"สถานการณ์{sc}: กำไรรวม 5 ปี (เงินวันนี้) ฿{r['npv']/1e6:,.1f} ล้าน คืนทุน {r['payback'] or 'เกิน 60'} เดือน เงินสะสมเดือนที่ 60 ฿{r['end']/1e6:,.0f} ล้าน",
                   method="ยอดขายเริ่ม 35% ไต่ถึง 100% ตามเดือนที่ตั้ง โต 3%/ปี กำไร = ยอด × (กำไรขั้นต้น + สนับสนุน 2.9% − ค่าบัตร/ผ่อน 3.4%) − ค่าคงที่")
    ui.glossary("NPV", "คืนทุน")
with t[1], ui.safe_section("ปิดสาขา"):
    ui.card_head(D, "sc_cl")
    bs = D["bs"].set_index("branch_id")
    names = D["branch"].set_index("branch_id")["name"]
    loss = bs[bs["กำไรสุทธิ"] < 0].sort_values("กำไรสุทธิ")
    pick = st.selectbox("เลือกสาขาที่ขาดทุน", loss.index.tolist(), format_func=lambda i: f"{names[i]} (ขาดทุน ฿{-bs.loc[i, 'กำไรสุทธิ']/1e6:,.1f} ล้าน)", key="sc_loss")
    r_ = bs.loc[pick]
    fin = D["fin"]
    lt = fin[(fin.month >= "2025-11-01") & (fin.branch_id == pick)]
    rent, staff, rev, np_ = lt.rent.sum(), lt.staff_cost.sum(), lt.revenue.sum(), lt.net_profit.sum()
    c = st.columns(2)
    rent_cut = c[0].slider("ลดค่าเช่าได้ (%)", 0, 60, 30, 5, key="sc_rent")
    move = c[1].slider("ถ้าปิด ลูกค้าย้ายไปสาขาใกล้เคียง (% ของยอด)", 0, 60, 25, 5, key="sc_move")
    gm = (lt.gross_profit.sum() + lt.rebate.sum()) / rev if rev else 0
    opt = pd.DataFrame([["คงไว้แบบเดิม", np_ / 1e6, "ไม่มี"],
                        [f"เจรจาลดค่าเช่า {rent_cut}%", (np_ + rent * rent_cut / 100) / 1e6, "เวลาเจรจา"],
                        [f"ปิดสาขา (ย้ายลูกค้า {move}%)", (rev * move / 100 * gm * .6 - 4e6) / 1e6, "ค่าปิดสาขา ~฿4 ล้าน (ปีแรก)"]],
                       columns=["ทางเลือก", "กำไรสุทธิต่อปี (ล้านบาท)", "ต้นทุน/เงื่อนไข"])
    best = opt.iloc[opt["กำไรสุทธิต่อปี (ล้านบาท)"].idxmax()]
    ch.show(ch.hbar(opt["ทางเลือก"], opt["กำไรสุทธิต่อปี (ล้านบาท)"], " ล้าน", colors=[C["good"] if v > 0 else C["bad"] for v in opt.iloc[:, 1]], fmt="{:+,.1f}"))
    ui.table(opt.round(2))
    ui.explain_key(D, "sc_cl", short=f"{names[pick]}: ทางเลือกที่ดีที่สุดตามสมมติฐานนี้คือ '{best['ทางเลือก']}' (฿{best.iloc[1]:+,.1f} ล้านต่อปี) · ค่าเช่าปีละ ฿{rent/1e6:,.1f} ล้าน",
                   method="ลูกค้าที่ย้ายสาขาคิดกำไรส่วนเพิ่ม 60% ของกำไรขั้นต้น+สนับสนุน (สาขาที่รับไม่ต้องเพิ่มค่าคงที่เต็ม)")
with t[2], ui.safe_section("จุดคุ้มทุน"):
    ui.card_head(D, "sc_be")
    c = st.columns(2)
    gm_ = c[0].slider("กำไรขั้นต้น (%)", 6.0, 20.0, round(nb["gm_pct"], 1), 0.1, key="be_gm")
    fx_ = c[1].slider("ค่าใช้จ่ายคงที่ต่อเดือน (พันบาท)", 300, 2000, int(round(nb["fixed_month"] / 1000)), 10, key="be_fx")
    cm = (gm_ + 2.9 - 3.4) / 100
    be = fx_ * 1000 / cm if cm > 0 else float("nan")
    k = st.columns(3)
    with k[0]:
        ui.kpi("ยอดขายคุ้มทุนต่อเดือน", f"฿{be/1e6:,.1f} ล้าน", "กำไร = 0", "calc")
    with k[1]:
        ui.kpi("ยอดคาดของสาขาใหม่", f"฿{nb['monthly_revenue']/1e6:,.1f} ล้าน", "เฉลี่ยสาขาห้างต่างจังหวัดที่ดี", "calc")
    with k[2]:
        sf = nb["monthly_revenue"] / be - 1 if be == be else float("nan")
        ui.kpi("ส่วนเผื่อความปลอดภัย", f"{sf*100:,.0f}%", "ยอดคาดสูงกว่าจุดคุ้มทุน", "calc", C["good"] if sf > .3 else C["bad"])
    bs = D["bs"]
    ref = bs.assign(ชื่อ=bs.branch_id.map(D["branch"].set_index("branch_id")["name"]), ต่อเดือน=bs["รายได้"] / 12 / 1e6)
    ref = ref[ref["ประเภท"] == "ห้างสรรพสินค้า"].sort_values("ต่อเดือน", ascending=False)
    ch.show(ch.hbar(ref["ชื่อ"], ref["ต่อเดือน"], " ล้าน", colors=[C["good"] if v * 1e6 > be else C["bad"] for v in ref["ต่อเดือน"]], ref=round(be / 1e6, 1)))
    ui.explain_key(D, "sc_be", short=f"ต้องขายอย่างน้อย ฿{be/1e6:,.1f} ล้านต่อเดือน สาขาห้างที่มีอยู่ {int((ref['ต่อเดือน'] * 1e6 > be).sum())} จาก {len(ref)} แห่งขายได้เกินจุดนี้")
rv_ui.block(D, "scen")
ui.footer()
