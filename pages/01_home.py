"""หน้า 1 ภาพรวมธุรกิจ: ตัวเลขหลัก ไฮไลท์ และกำไรมาจากไหน"""
import pandas as pd
import streamlit as st

from core import rv_ui

from core import charts as ch, live as L, nav as NAV, ui
from core.config import COLORS as C, REGIONS
from core.data import apply_filters

D = ui.header("home")
ui.ask(D, "home")
F2, did = D["F2"], D["R"]["did"]
siam = D["bs"].set_index("branch_id").loc["B01"]
ui.highlights(D, "home", [
    dict(kind="warn", title=f"ส่วนลดกัดกำไร: {F2['discount_pct_ltm']:.1f}%", text=f"ส่วนลดเฉลี่ยต่อราคาป้ายเพิ่มจาก {F2['discount_pct_prev']:.1f}% กำไรขั้นต้นลด {F2['by_year']['ปีก่อน']['gm%'] - F2['by_year']['LTM']['gm%']:.1f} จุด", go="price"),
    dict(kind="warn", title="ยอดสูงสุดแต่ขาดทุน: สาขาสยาม", text=f"รายได้ ฿{siam['รายได้']/1e6:,.0f} ล้าน กำไรสุทธิ {siam['กำไรสุทธิ%']:.1f}% ค่าเช่า {siam['ค่าเช่า%ของยอดขาย']:.1f}% ของยอด", go="branch"),
    dict(kind="do", title=f"โปรผ่อน 0%: ยอด +{did['uplift_pct']:.0f}% แต่กำไร ฿{did['profit_effect_baht']/1e6:.1f} ล้าน", text="จำกัดโปรเฉพาะรุ่นกำไรขั้นต้นเกิน 12% และให้แบรนด์ร่วมออกต้นทุนผ่อน", go="cust")])
f = ui.filters()

with ui.safe_section("ตัวเลขหลัก"):
    k = L.kpis(D, f)
    if k["rows"] == 0:
        ui.empty()
        st.stop()
    st.markdown(f'''<div class="dc-hero"><div class="h">ยอดขายโต {k["growth_pct"]:+.1f}% แต่กำไรสุทธิเหลือ {k["npm_pct"]:.1f}% ของยอดขาย</div>
<div class="p">ร้านไอทีใหญ่ 5 ร้าน สาขาตัวอย่างร้านละ 7 รวม 35 สาขา 12 แบรนด์ (ข้อมูลจำลอง) ขายดีขึ้นทุกปี แต่ส่วนลด ค่าเช่า และสต็อกค้างกินกำไร เว็บนี้ตอบว่าใครขายดี ใครแย่ ควรลงทุนเพิ่มหรือลดตรงไหน</div>
<svg aria-hidden="true" viewBox="0 0 1000 60" preserveAspectRatio="none" style="width:100%;height:44px;margin-top:6px">
<path class="draw" pathLength="1" d="M0 50 L120 44 L220 46 L320 36 L420 38 L520 28 L620 30 L720 20 L820 22 L920 10 L1000 12" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round" opacity=".9"/>
<g fill="#F59E0B"><circle cx="320" cy="36" r="6"/><circle cx="620" cy="30" r="6"/><circle cx="920" cy="10" r="7"/></g></svg>
<div>{ui.dec_chip("ลงทุนเพิ่ม")} {ui.dec_chip("รักษาไว้")} {ui.dec_chip("ปรับปรุง")} {ui.dec_chip("ลด/ปิด")}</div></div>''', unsafe_allow_html=True)
    c = st.columns(6)
    with c[0]:
        ui.kpi("ยอดขาย", f"฿{k['revenue']/1e6:,.0f} ล้าน", "ตามตัวกรอง", "sim")
    with c[1]:
        g = k["growth_pct"]
        ui.kpi("โตเทียบปีก่อน", "-" if pd.isna(g) else f"{g:+.1f}%", "ช่วงเดียวกันปีก่อน", "calc", C["good"] if (g or 0) > 0 else C["bad"])
    with c[2]:
        ui.kpi("กำไรขั้นต้น", f"{k['gm_pct']:.1f}%", f"฿{k['gross_profit']/1e6:,.0f} ล้าน", "calc")
    with c[3]:
        ui.kpi("กำไรสุทธิ", f"฿{k['net_profit']/1e6:,.0f} ล้าน", f"{k['npm_pct']:.1f}% ของยอดขาย (ระดับสาขา)", "calc",
               C["good"] if k["net_profit"] > 0 else C["bad"])
    with c[4]:
        ui.kpi("เงินสดจากการดำเนินงาน", f"฿{k['cash']/1e6:,.0f} ล้าน", "หลังเงินจมสต็อก", "calc", C["good"] if k["cash"] > 0 else C["bad"])
    with c[5]:
        ui.kpi("สาขาขาดทุน", f"{k['loss_branches']} จาก {k['n_branches']}", "กำไรสุทธิติดลบ", "calc", C["bad"] if k["loss_branches"] else C["good"])
    if f["brands"] or f["channels"]:
        st.caption("กำไรสุทธิ เงินสด และจำนวนสาขาขาดทุนมาจากงบการเงินรายสาขา จึงไม่เปลี่ยนตามแบรนด์/ช่องทาง (กรองได้ตามภูมิภาคและประเภทสาขา)")

c1, c2 = st.columns([3, 2])
with c1, ui.safe_section("กราฟน้ำตกกำไร"):
    ui.card_head(D, "h_wf")
    items, rev = L.pl_items(D, f)
    ch.show(ch.waterfall(items, h=400))
    gp_reb = items[0][1] + items[1][1]
    ui.explain_key(D, "h_wf", short=f"กำไรขั้นต้น + เงินสนับสนุนแบรนด์ รวม ฿{gp_reb:,.0f} ล้าน ถูกค่าเช่าและเงินเดือนกินไปมากที่สุด เหลือกำไรสุทธิ ฿{items[-1][1]:,.0f} ล้าน",
                   method="รวมงบกำไรขาดทุนรายสาขา-รายเดือน (finance_clean) ช่วงที่เลือก", src="finance_clean.csv")
with c2, ui.safe_section("ยอดขายตามภูมิภาค"):
    ui.card_head(D, "h_reg")
    fa = apply_filters(D["fact"], dict(f, period="all"))
    cur = fa[(fa.month >= "2025-11-01")].groupby("region").revenue.sum().reindex(REGIONS).fillna(0) / 1e6
    pre = fa[(fa.month >= "2024-11-01") & (fa.month <= "2025-10-01")].groupby("region").revenue.sum().reindex(REGIONS).fillna(0) / 1e6
    ch.show(ch.bar([r.replace("และปริมณฑล", "ฯ").replace("ภาคกลางและตะวันออก", "กลาง/ตะวันออก") for r in REGIONS],
                   {"ปีก่อน": pre.values, "12 เดือนล่าสุด": cur.values}, y="ล้านบาท", h=400, fmt=",.0f"))
    gr = (cur / pre - 1) * 100
    ui.explain_key(D, "h_reg", short=f"กรุงเทพฯ ยังใหญ่สุด ฿{cur.iloc[0]:,.0f} ล้าน แต่ภูมิภาคที่โตเร็วสุดคือ {gr.idxmax()} ({gr.max():+.0f}%)")

with ui.safe_section("ยอดขายรายเดือน 3 ปี"):
    ui.card_head(D, "h_line")
    t = L.by_year_month(L.monthly(D, f)) / 1e6
    ch.show(ch.line(t, y="ล้านบาท", h=360, markers=True, colors={t.columns[0]: C["grey"], t.columns[1]: "#6C8EBF", t.columns[-1]: C["primary"]}))
    ui.explain_key(D, "h_line", short=f"ปีล่าสุดสูงกว่าปีก่อนทุกเดือน ยอดสูงสุดเดือน {t.iloc[:, -1].idxmax()} และต่ำสุดเดือน {t.iloc[:, -1].idxmin()} (สงกรานต์)")

ui.glossary("กำไรขั้นต้น", "กำไรสุทธิ", "เงินสนับสนุนแบรนด์", "ข้อมูลจำลอง")
st.markdown("#### ไปต่อที่ไหนดี")
g = st.columns(4)
for col, (lab, key) in zip(g, [("ใครขายดี ใครแย่", "rank"), ("แบรนด์ไหนควรดัน", "brand"), ("กำไรรั่วตรงไหน", "price"), ("ควรลงทุนอะไร", "inv")]):
    with col:
        ui._link(NAV.path_of(key), f"{lab} →")
rv_ui.block(D, "home")
ui.footer()
