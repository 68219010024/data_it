"""หน้า 4 วิเคราะห์แบรนด์: BCG ตารางคะแนน กำไร vs ยอดขาย เคลม/คืนสินค้า และเทียบ 2 แบรนด์"""
import pandas as pd
import streamlit as st

from core import rv_ui

from core import charts as ch, live as L, ui
from core.config import BCG_COLORS, BRAND_COLORS, BRANDS, COLORS as C, DEC_SHAPES

D = ui.intro("brand")
f = ui.filters(brand=False, note="หน้านี้เทียบทุกแบรนด์ จึงไม่ใช้ตัวกรองแบรนด์")
bd = D["bd"].set_index("brand")
bv = L.brand_view(D, f)
if bv.empty:
    ui.empty()
    st.stop()
bd = bd.join(bv[["ยอดขาย", "ส่วนแบ่ง%", "กำไรขั้นต้น%", "โต%"]].rename(columns=lambda c: "กรอง_" + c), how="left")
filtered = any(f[k] for k in ("regions", "types", "channels")) or f["period"] != "ltm"
t = st.tabs([x[1] for x in D["C"]["pages"]["brand"]["tabs"]])
with t[0], ui.safe_section("จัดกลุ่มแบรนด์"):
    ui.card_head(D, "b_bcg")
    x = bd["กรอง_ส่วนแบ่ง%"] if filtered else bd["ส่วนแบ่ง%"]
    y = bd["กรอง_โต%"] if filtered and f["period"] == "ltm" else bd["โตเทียบปีก่อน%"]
    df = pd.DataFrame({"x": x, "y": y, "n": bd.index, "bcg": bd["BCG"], "rev": bd["รายได้"]})
    cut = D["R"]["bcg_cut"]
    ch.show(ch.scatter(df, "x", "y", "n", "bcg", "ส่วนแบ่งยอดขาย %", "โตเทียบปีก่อน %", h=460, vline=cut[0], hline=cut[1], size="rev", colors=BCG_COLORS))
    st.caption(f"เส้นประ: ส่วนแบ่งเฉลี่ย {cut[0]}% (100/12 แบรนด์) และการโตของทั้งตลาด {cut[1]}% · ขนาดจุด = ยอดขาย · กลุ่ม BCG คิดจากข้อมูลทั้งหมด 12 เดือนล่าสุด")
    ui.explain_key(D, "b_bcg", method="BCG matrix: ส่วนแบ่ง x การเติบโต แบ่ง 4 ช่อง")
    ui.glossary("BCG")
with t[1], ui.safe_section("ตารางคะแนน"):
    ui.card_head(D, "b_tbl")
    out = pd.DataFrame({"แบรนด์": bd.index, "ยอดขาย (ล้านบาท)": (bd["กรอง_ยอดขาย"] / 1e6).round(0), "ส่วนแบ่ง %": bd["กรอง_ส่วนแบ่ง%"].round(1),
                        "โต %": bd["กรอง_โต%"].round(1), "กำไรขั้นต้น %": bd["กรอง_กำไรขั้นต้น%"].round(1), "กำไรส่วนเกิน %": bd["กำไรส่วนเกิน%"].round(1),
                        "GMROI": bd["GMROI"].round(2), "ค้างสต็อก (วัน)": bd["วันค้างสต็อก"].round(0), "คะแนน": bd["คะแนนรวม"].round(1),
                        "การตัดสินใจ": [f"{DEC_SHAPES[d]} {d}" for d in bd["การตัดสินใจ"]], "เหตุผล": bd["เหตุผล"]}).sort_values("คะแนน", ascending=False)
    ui.table(out)
    ui.explain_key(D, "b_tbl", method="คะแนนจากส่วนแบ่ง การโต กำไรส่วนเกิน GMROI วันค้างสต็อก คืนสินค้า และวันเคลม (เปอร์เซ็นไทล์)")
    ui.glossary("กำไรส่วนเกิน", "GMROI")
with t[2], ui.safe_section("ขายดีไม่เท่ากับกำไรดี"):
    ui.card_head(D, "b_vs")
    o = bd.sort_values("รายได้", ascending=False)
    ch.show(ch.bar(o.index, {"ส่วนแบ่งยอดขาย %": o["ส่วนแบ่ง%"], "กำไรส่วนเกิน %": o["กำไรส่วนเกิน%"]}, y="%", h=380))
    ui.explain_key(D, "b_vs")
    gm_prev, gm_now = D["F2"]["gm_by_brand_prev"], D["F2"]["gm_by_brand_ltm"]
    chg = pd.Series({b: gm_now[b] - gm_prev[b] for b in BRANDS}).sort_values()
    ui.card_title("กำไรขั้นต้นเปลี่ยนจากปีก่อน (จุด %)", "calc")
    ch.show(ch.hbar(chg.index, chg.values, " จุด", colors=[C["bad"] if v < 0 else C["good"] for v in chg.values], fmt="{:+.1f}"))
with t[3], ui.safe_section("เคลมและคืนสินค้า"):
    a, b = st.columns(2)
    with a:
        ui.card_head(D, "b_claim")
        o = bd.sort_values("วันเคลมเฉลี่ย", ascending=False)
        ch.show(ch.hbar(o.index, o["วันเคลมเฉลี่ย"], " วัน", colors=[C["bad"] if v > 7 else C["primary"] for v in o["วันเคลมเฉลี่ย"]], ref=7))
        ui.explain_key(D, "b_claim")
    with b:
        ui.card_head(D, "b_ret")
        o = bd.sort_values("คืนสินค้า%", ascending=False)
        ch.show(ch.hbar(o.index, o["คืนสินค้า%"], "%", colors=[BRAND_COLORS[i] for i in o.index]))
        ui.explain_key(D, "b_ret")
with t[4], ui.safe_section("เทียบ 2 แบรนด์"):
    ui.card_head(D, "b_cmp")
    c = st.columns(2)
    A = c[0].selectbox("แบรนด์ A", BRANDS, index=BRANDS.index("Lenovo"), key="bA")
    B = c[1].selectbox("แบรนด์ B", BRANDS, index=BRANDS.index("MSI"), key="bB")
    rows = [("ยอดขาย (ล้านบาท)", "รายได้", 1e6, ",.0f", True), ("ส่วนแบ่ง %", "ส่วนแบ่ง%", 1, ".1f", True), ("โต %", "โตเทียบปีก่อน%", 1, "+.1f", True),
            ("กำไรขั้นต้น %", "กำไรขั้นต้น%", 1, ".1f", True), ("กำไรส่วนเกิน %", "กำไรส่วนเกิน%", 1, ".1f", True), ("GMROI", "GMROI", 1, ".2f", True),
            ("ค้างสต็อก (วัน)", "วันค้างสต็อก", 1, ".0f", False), ("คืนสินค้า %", "คืนสินค้า%", 1, ".1f", False), ("วันเคลมเฉลี่ย", "วันเคลมเฉลี่ย", 1, ".1f", False),
            ("คะแนนรวม", "คะแนนรวม", 1, ".1f", True)]
    tb = []
    for lab, col, div, fm, hi_good in rows:
        va, vb = bd.loc[A, col] / div, bd.loc[B, col] / div
        win = A if (va > vb) == hi_good else B
        tb.append([lab, format(va, fm), format(vb, fm), "เสมอ" if va == vb else f"ชนะ: {win}"])
    ui.table(pd.DataFrame(tb, columns=["ตัวชี้วัด", A, B, "ดีกว่า"]))
    st.markdown(f"**{A}:** {ui.dec_chip(bd.loc[A, 'การตัดสินใจ'])} {bd.loc[A, 'เหตุผล']}<br>**{B}:** {ui.dec_chip(bd.loc[B, 'การตัดสินใจ'])} {bd.loc[B, 'เหตุผล']}", unsafe_allow_html=True)
    m = L.monthly(D, dict(f, brands=[A])).rename(A).to_frame().join(L.monthly(D, dict(f, brands=[B])).rename(B)) / 1e6
    m.index = [str(i)[:7] for i in m.index]
    ch.show(ch.line(m, y="ล้านบาทต่อเดือน", h=320))
    ui.explain_key(D, "b_cmp")
ui.dec_legend()
with t[-1], ui.safe_section("แบรนด์ในร้านใหญ่"):
    rv_ui.brand_block(D)
ui.footer()
