"""หน้า 18 ส่งออกข้อมูล: ไฟล์สะอาด ตารางคะแนน รายการแนะนำรายสาขา รายงาน Excel และ PDF"""
import pandas as pd
import streamlit as st

from core import rv_ui

from core import export as EX, live as L, ui
from core.config import DATA
from core.data import apply_filters

D = ui.intro("exp")
f = ui.filters()
w = [st.session_state.get(f"w{i}", v) for i, v in enumerate(L.DEFAULT_W)]
rec = ui.calc("recommend", tuple(w))
with ui.safe_section("ดาวน์โหลด"):
    ui.card_head(D, "ex_c")
    c = st.columns(3)
    with c[0]:
        st.markdown("**ข้อมูลสะอาด**")
        ui.dl("fact_clean.csv.gz (ทั้งหมด 36 เดือน)", (DATA / "fact_clean.csv.gz").read_bytes(), "fact_clean.csv.gz", "application/gzip")
        ui.dl("finance_clean.csv (งบรายสาขา-เดือน)", (DATA / "finance_clean.csv").read_bytes(), "finance_clean.csv", "text/csv")
        if ui.btn("เตรียมไฟล์ข้อมูลตามตัวกรอง (CSV)", key="prep_csv"):
            st.session_state["_csv_ready"] = True
        if st.session_state.get("_csv_ready"):
            df = apply_filters(D["fact"], f)
            ui.dl(f"ดาวน์โหลด {len(df):,} แถว", EX.to_csv(df), "ข้อมูลตามตัวกรอง.csv", "text/csv")
    with c[1]:
        st.markdown("**ตารางคะแนนและการตัดสินใจ**")
        ui.dl("branch_scorecard.csv", EX.to_csv(D["bs"]), "branch_scorecard.csv", "text/csv")
        ui.dl("brand_scorecard.csv", EX.to_csv(D["bd"]), "brand_scorecard.csv", "text/csv")
        ui.dl("รายการแนะนำรายสาขา.xlsx", EX.to_excel({"รายการแนะนำรายสาขา": rec}, f), "รายการแนะนำรายสาขา.xlsx",
                           "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        st.caption("ใช้น้ำหนักที่ตั้งไว้ในหน้า 'น่าลงทุนหรือไม่' " + "/".join(str(x) for x in w))
    with c[2]:
        st.markdown("**รายงานสรุป**")
        k = L.kpis(D, f)
        bv = L.brand_view(D, f).reset_index().round(2)
        sheets = {"ตัวเลขหลัก": pd.DataFrame([(a, round(b, 2)) for a, b in k.items()], columns=["ตัวชี้วัด", "ค่า"]),
                  "รายการแนะนำรายสาขา": rec, "สาขาตามตัวกรอง": L.branch_view(D, f).reset_index().round(2), "แบรนด์ตามตัวกรอง": bv,
                  "ความสอดคล้อง": L.reconciliation(D).round(3), "บัญชีปัญหาข้อมูล": pd.DataFrame(D["C"]["issues"])}
        ui.dl("รายงานสรุปผล.xlsx (หลายชีต)", EX.to_excel(sheets, f), "รายงานสรุปผล.xlsx",
                           "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        if ui.btn("สร้างรายงาน PDF", key="prep_pdf"):
            st.session_state["_pdf_ready"] = True
        if st.session_state.get("_pdf_ready"):
            pts = [f"{q['q']}: {q['a']}" for q in D["C"]["qcards"]]
            pts.append(f"ตามตัวกรอง: ยอดขาย {k['revenue']/1e6:,.0f} ล้านบาท โต {k['growth_pct']:+.1f}% กำไรสุทธิ {k['npm_pct']:.1f}%")
            pdf = EX.to_pdf("สรุปผลการวิเคราะห์ 5 ร้านไอที", pts, {"รายการแนะนำรายสาขา": rec[["สาขา", "การตัดสินใจ", "คะแนนรวม", "ยอดขาย (ล้านบาท)", "กำไรสุทธิ%", "สิ่งที่ควรทำ"]]}, f)
            ui.dl("ดาวน์โหลด รายงานสรุปผล.pdf", pdf, "รายงานสรุปผล.pdf", "application/pdf")
    ui.explain_key(D, "ex_c")
with ui.safe_section("ตัวอย่างรายการแนะนำ"):
    ui.card_head(D, "ex_r")
    ui.table(rec.head(10))
    ui.explain_key(D, "ex_r")
rv_ui.block(D, "exp")
ui.footer()
