"""หน้า 2 สถิติเบื้องต้น: ค่าสถิติ การกระจาย ความสัมพันธ์ เทียบกลุ่ม ค่าผิดปกติ และการทดสอบ"""
import numpy as np
import pandas as pd
import streamlit as st

from core import rv_ui
try:
    from scipy import stats as ss
except ImportError:  # เครื่องที่ยังไม่ติดตั้ง scipy: ใช้สูตรสำรอง (ค่า p ประมาณ) หน้าไม่พัง
    from core import stats_lite as ss

from core import charts as ch, ui
from core.config import COLORS as C
from core.data import apply_filters

D = ui.intro("stats")
f = ui.filters(note="หน้านี้ใช้ข้อมูลรายสาขา-รายเดือน จึงกรองได้ตามภูมิภาค ประเภทสาขา และช่วงเวลา")
fm = apply_filters(D["fin"], dict(f, brands=[], channels=[]))
fm = fm[fm.revenue > 0].assign(npm=lambda x: x.net_profit / x.revenue * 100, gm=lambda x: x.gross_profit / x.revenue * 100,
                               rentp=lambda x: x.rent / x.revenue * 100, rev_m=lambda x: x.revenue / 1e6)
fl = apply_filters(D["fact"], f)
fl = fl[fl.units > 0]
if len(fm) < 8:
    ui.empty("ข้อมูลตามตัวกรองน้อยเกินไปสำหรับสถิติ (ต้องมีอย่างน้อย 8 สาขา-เดือน) ลองเลือกภูมิภาค/ประเภทเพิ่ม")
    st.stop()


def desc(x):
    x = pd.Series(x).dropna()
    return [x.mean(), x.median(), x.std(), x.min(), x.max(), x.std() / abs(x.mean()) * 100 if x.mean() else np.nan]


t = st.tabs([x[1] for x in D["C"]["pages"]["stats"]["tabs"]])
with t[0], ui.safe_section("สรุปค่าสถิติ"):
    ui.card_head(D, "s_sum")
    rows = [("ยอดขายต่อสาขาต่อเดือน (ล้านบาท)", fm.rev_m), ("กำไรขั้นต้น (%)", fm.gm), ("กำไรสุทธิ (%)", fm.npm), ("ค่าเช่าต่อยอดขาย (%)", fm.rentp),
            ("ราคาขายต่อชิ้น (บาท)", fl.net_price), ("ส่วนลดต่อชิ้น (%)", (1 - fl.net_price / fl.list_price) * 100)]
    tab = pd.DataFrame([[a, *desc(b)] for a, b in rows], columns=["ตัวชี้วัด", "ค่าเฉลี่ย", "ค่ากลาง", "ส่วนเบี่ยงเบน", "ต่ำสุด", "สูงสุด", "ความผันแปร %"])
    ui.table(tab.round(2))
    ui.explain_key(D, "s_sum", n=f"{len(fm):,} สาขา-เดือน", method="ค่าเฉลี่ย ค่ากลาง ส่วนเบี่ยงเบนมาตรฐาน และสัมประสิทธิ์ความผันแปร (CV)")
    ui.glossary("ค่ากลาง")
with t[1], ui.safe_section("การกระจาย"):
    a, b = st.columns(2)
    with a:
        ui.card_head(D, "s_d1")
        ch.show(ch.hist(fm.rev_m.clip(upper=70), 14, "ล้านบาทต่อเดือน", marker=float(fm.rev_m.median())))
        ui.explain_key(D, "s_d1", short=f"เบ้ขวา (ความเบ้ {ss.skew(fm.revenue):.2f}) สาขาส่วนใหญ่ขายราว ฿{fm.rev_m.median():.0f} ล้านต่อเดือน มีไม่กี่สาขาที่ขายสูงมาก")
    with b:
        ui.card_head(D, "s_d2")
        ch.show(ch.hist(fm.npm.clip(-15, 15), 15, "กำไรสุทธิ % ต่อเดือน", col="#0E8F9A", marker=float(fm.npm.median())))
        ui.explain_key(D, "s_d2", short=f"ค่ากลาง {fm.npm.median():.1f}% เบ้ซ้าย (ความเบ้ {ss.skew(fm.npm):.2f}) มีเดือนที่ขาดทุนหนักไม่กี่สาขา")
with t[2], ui.safe_section("ความสัมพันธ์"):
    bs = D["bs"]
    a, b = st.columns([3, 2])
    with a:
        ui.card_head(D, "s_c1")
        ch.show(ch.dec_scatter(bs.assign(n=bs.branch_id.map(D["branch"].set_index("branch_id")["name"])), "ค่าเช่า%ของยอดขาย", "กำไรสุทธิ%", "การตัดสินใจ", "n",
                               "ค่าเช่า % ของยอดขาย", "กำไรสุทธิ %", h=420, size="รายได้", hline=0))
        r, p = ss.spearmanr(bs["ค่าเช่า%ของยอดขาย"], bs["กำไรสุทธิ%"])
        ui.explain_key(D, "s_c1", short=f"ค่าเช่ายิ่งสูง กำไรยิ่งต่ำ (r = {r:.2f}, p = {p:.4f}) สาขาค่าเช่าเกิน 3% ของยอดขายมักขาดทุน", n="35 สาขา")
    with b:
        ui.card_head(D, "s_c2")
        pairs = [("ค่าเช่า% กับ กำไรสุทธิ%", "ค่าเช่า%ของยอดขาย"), ("วันค้างสต็อก กับ กำไรสุทธิ%", "วันค้างสต็อก"), ("โตเทียบปีก่อน กับ กำไรสุทธิ%", "โตเทียบปีก่อน%"),
                 ("ลูกค้าซื้อซ้ำ% กับ กำไรสุทธิ%", "ลูกค้าซื้อซ้ำ%"), ("รายได้ กับ กำไรสุทธิ%", "รายได้")]
        rows = []
        for lab, col in pairs:
            r, p = ss.spearmanr(bs[col], bs["กำไรสุทธิ%"], nan_policy="omit")
            rows.append([lab, round(float(r), 2), "สัมพันธ์จริง ไม่ใช่บังเอิญ" if p < .05 else "ไม่ชัดเจน", f"{p:.4f}"])
        ui.table(pd.DataFrame(rows, columns=["คู่ตัวเลข", "ค่าความสัมพันธ์ (r)", "ผล", "โอกาสเป็นแค่บังเอิญ (p)"]))
        ui.explain_key(D, "s_c2", n="35 สาขา", method="สหสัมพันธ์สเปียร์แมน (ไม่ต้องสมมติว่าข้อมูลเป็นโค้งปกติ)")
        ui.glossary("สหสัมพันธ์", "p-value")
with t[3], ui.safe_section("เทียบกลุ่ม"):
    a, b = st.columns(2)
    with a:
        ui.card_head(D, "s_g1")
        ch.show(ch.box({k: v.npm.clip(-15, 15) for k, v in fm.groupby("btype")}, y="กำไรสุทธิ %"))
        med = fm.groupby("btype").npm.median().sort_values()
        ui.explain_key(D, "s_g1", short=f"มหาวิทยาลัย/ห้างกำไรดีสุด (ค่ากลาง {med.max():.1f}%) {med.index[0]} ต่ำสุด ({med.iloc[0]:.1f}%)")
    with b:
        ui.card_head(D, "s_g2")
        ch.show(ch.box({k.replace("และปริมณฑล", "ฯ"): v.npm.clip(-15, 15) for k, v in fm.groupby("region")}, y="กำไรสุทธิ %"))
        ui.explain_key(D, "s_g2")
with t[4], ui.safe_section("ค่าผิดปกติ"):
    ui.card_head(D, "s_o1")
    q1, q3 = fm.npm.quantile(.25), fm.npm.quantile(.75)
    lo, hi = q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)
    out = fm[(fm.npm < lo) | (fm.npm > hi)]
    c = st.columns(3)
    with c[0]:
        ui.kpi("เดือนที่ผิดจากปกติมาก", f"{len(out)} จาก {len(fm):,}", "สาขา-เดือน", "calc", C["warn"])
    with c[1]:
        ui.kpi("ขอบล่าง", f"{lo:.1f}%", "ต่ำกว่านี้ = ผิดปกติ", "calc")
    with c[2]:
        ui.kpi("ขอบบน", f"{hi:.1f}%", "สูงกว่านี้ = ผิดปกติ", "calc")
    ui.table(out.sort_values("npm").head(10)[["name", "month", "rev_m", "npm"]].rename(columns={"name": "สาขา", "month": "เดือน", "rev_m": "ยอดขาย (ล้านบาท)", "npm": "กำไรสุทธิ %"}).round(1))
    ui.explain_key(D, "s_o1", method="IQR: ต่ำกว่า Q1 − 1.5×IQR หรือสูงกว่า Q3 + 1.5×IQR ติดธงไว้ ไม่ลบ")
    ui.glossary("ค่าผิดปกติ")
with t[5], ui.safe_section("การทดสอบทางสถิติ"):
    ui.card_head(D, "s_t1")
    rows = []
    gt = [v.npm.values for _, v in fm.groupby("btype") if len(v) > 2]
    gr = [v.npm.values for _, v in fm.groupby("region") if len(v) > 2]
    if len(gt) > 1:
        k = ss.kruskal(*gt)
        rows.append(["กำไรสุทธิต่างกันตามประเภทสาขาไหม", "Kruskal-Wallis", f"H={k.statistic:.1f}", "< 0.0001" if k.pvalue < 1e-4 else f"{k.pvalue:.4f}", "ต่างกัน" if k.pvalue < .05 else "ไม่ต่าง"])
    if len(gr) > 1:
        k = ss.kruskal(*gr)
        rows.append(["กำไรสุทธิต่างกันตามภูมิภาคไหม", "Kruskal-Wallis", f"H={k.statistic:.1f}", "< 0.0001" if k.pvalue < 1e-4 else f"{k.pvalue:.4f}", "ต่างกัน" if k.pvalue < .05 else "ไม่ต่าง"])
    fin = D["fin"]
    a_ = fin[fin.month >= "2025-11-01"].groupby("branch_id")[["net_profit", "revenue"]].sum()
    b_ = fin[(fin.month >= "2024-11-01") & (fin.month <= "2025-10-01")].groupby("branch_id")[["net_profit", "revenue"]].sum()
    pa, pb = a_.net_profit / a_.revenue * 100, (b_.net_profit / b_.revenue * 100).reindex(a_.index)
    ok = pb.notna()
    w = ss.wilcoxon(pa[ok], pb[ok])
    rows.append(["กำไรสุทธิ % ปีนี้ต่ำกว่าปีก่อนจริงไหม (สาขาเดิม)", "Wilcoxon จับคู่", f"ต่างเฉลี่ย {(pa[ok] - pb[ok]).mean():+.2f} จุด", f"{w.pvalue:.2g}", "ลดลงจริง" if w.pvalue < .05 else "ไม่ชัด"])
    r, p = ss.spearmanr(D["bs"]["ค่าเช่า%ของยอดขาย"], D["bs"]["กำไรสุทธิ%"])
    rows.append(["ค่าเช่าสัมพันธ์กับกำไรไหม", "Spearman", f"r={r:.2f}", f"{p:.4f}", "สัมพันธ์" if p < .05 else "ไม่ชัด"])
    ui.table(pd.DataFrame(rows, columns=["คำถาม", "วิธีทดสอบ", "ค่าที่ได้", "โอกาสเป็นแค่บังเอิญ (p)", "ผล"]))
    ui.explain_key(D, "s_t1", method="เลือกวิธีไม่อิงพารามิเตอร์ เพราะข้อมูลเบ้และมีค่าผิดปกติ")
rv_ui.block(D, "stats")
ui.footer()
