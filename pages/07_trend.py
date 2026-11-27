"""หน้า 7 แนวโน้มและพยากรณ์: พยากรณ์ 6 เดือน ทดสอบย้อนหลัง แบรนด์ที่โต และจุดเปลี่ยน"""
import pandas as pd
import streamlit as st

from core import rv_ui

from core import analysis as A, charts as ch, live as L, ui
from core.config import COLORS as C, th_month
from core.data import apply_filters

D = ui.intro("trend")
f = ui.filters(period=False, note="พยากรณ์ใช้ครบ 36 เดือน จึงไม่ใช้ตัวกรองช่วงเวลา")
fa = apply_filters(D["fact"], dict(f, period="all"))
if fa.month.nunique() < 30 or fa.revenue.sum() == 0:
    ui.empty("ข้อมูลตามตัวกรองไม่ครบ 30 เดือน พยากรณ์ไม่ได้ ลองเลือกแบรนด์/ภูมิภาคเพิ่ม")
    st.stop()
fc = A.forecast_total({"fact": fa})
M = 1e6
t = st.tabs([x[1] for x in D["C"]["pages"]["trend"]["tabs"]])
with t[0], ui.safe_section("พยากรณ์"):
    ui.card_head(D, "tr_fc")
    hist_ = pd.Series(fc["history"], index=fc["history_months"]) / M
    fut = pd.Series(fc["forecast"], index=fc["forecast_months"]) / M
    df = pd.DataFrame({"ข้อมูลจริง": hist_, "พยากรณ์": pd.concat([hist_.iloc[-1:], fut])})
    ch.show(ch.line(df, y="ล้านบาท", h=380, dash={"พยากรณ์": "dash"}, colors={"ข้อมูลจริง": C["primary"], "พยากรณ์": "#E8710A"}))
    c = st.columns(len(fut))
    for col, (m, v) in zip(c, fut.items()):
        with col:
            ui.kpi(th_month(m), f"฿{v:,.0f} ล้าน", "พยากรณ์", "calc")
    ui.explain_key(D, "tr_fc", short=f"6 เดือนข้างหน้ายอดรวมราว ฿{fut.sum():,.0f} ล้าน สูงสุด {th_month(fut.idxmax())} (฿{fut.max():,.0f} ล้าน) ต่ำสุด {th_month(fut.idxmin())} (฿{fut.min():,.0f} ล้าน)",
                   method="ถอดฤดูกาล (ดัชนีจากค่าเฉลี่ยเคลื่อนที่ 12 เดือน) + แนวโน้มเลขชี้กำลังแบบหน่วง แล้วใส่ฤดูกาลกลับ")
with t[1], ui.safe_section("ทดสอบย้อนหลัง"):
    a, b = st.columns([3, 1])
    with a:
        ui.card_head(D, "tr_bt")
        bt = pd.DataFrame({"ของจริง": fc["actual"], "โมเดล": fc["pred_model"], "วิธีง่าย (ใช้ค่าปีก่อน)": fc["pred_naive"]}, index=fc["test_months"]) / M
        ch.show(ch.line(bt, y="ล้านบาท", h=340, markers=True, dash={"วิธีง่าย (ใช้ค่าปีก่อน)": "dot"},
                        colors={"ของจริง": C["ink"], "โมเดล": "#E8710A", "วิธีง่าย (ใช้ค่าปีก่อน)": C["grey"]}))
        ui.explain_key(D, "tr_bt")
    with b:
        ui.card_head(D, "tr_kp")
        ui.kpi("โมเดล", f"{fc['mape_model']:.1f}%", "คลาดเคลื่อนเฉลี่ย", "calc", C["good"])
        ui.kpi("วิธีง่าย", f"{fc['mape_naive']:.1f}%", "ใช้ค่าเดือนเดียวกันปีก่อน", "calc", C["muted"])
        ui.explain_key(D, "tr_kp", short=f"โมเดลแม่นกว่าวิธีง่าย {'' if fc['mape_model'] < fc['mape_naive'] else 'ไม่'}ชัดเจน ({fc['mape_model']:.1f}% เทียบ {fc['mape_naive']:.1f}%)")
        ui.glossary("MAPE")
with t[2], ui.safe_section("แบรนด์ที่โต"):
    ui.card_head(D, "tr_br")
    bv = L.brand_view(D, dict(f, period="ltm", brands=[])).sort_values("โต%", ascending=False)
    tot = L.kpis(D, dict(f, period="ltm", brands=[]))["growth_pct"]
    ch.show(ch.hbar(bv.index, bv["โต%"], "%", colors=[C["good"] if v > tot else "#E8710A" if v > 0 else C["bad"] for v in bv["โต%"]], ref=round(tot, 1), fmt="{:+.1f}"))
    ui.explain_key(D, "tr_br", short=f"โตเกินค่าเฉลี่ย ({tot:+.1f}%): {', '.join(bv[bv['โต%'] > tot].index[:4])} · โตช้า/หด: {', '.join(bv.index[-3:])}")
with t[3], ui.safe_section("จุดเปลี่ยน"):
    ui.card_head(D, "tr_yoy")
    s = pd.Series(fc["history"], index=fc["history_months"])
    yoy = ((s / s.shift(12) - 1) * 100).dropna()
    ch.show(ch.bar(yoy.index, {"โตเทียบปีก่อน %": yoy.values}, y="%", h=340, fmt=".0f", colors=[C["good"] if v > 15 else "#E8710A" if v > 5 else C["bad"] for v in yoy.values]))
    last3 = yoy.iloc[-3:].mean()
    ui.explain_key(D, "tr_yoy", short=f"การโตชะลอลง: ช่วงพีค {yoy.max():.0f}% ({th_month(yoy.idxmax())}) เหลือเฉลี่ย {last3:.1f}% ใน 3 เดือนล่าสุด")
rv_ui.block(D, "trend")
ui.footer()
