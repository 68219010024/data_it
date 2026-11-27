"""การคำนวณที่เปลี่ยนตามตัวกรอง/แถบเลื่อนบนเว็บ (ไม่มี streamlit ในไฟล์นี้ ทดสอบได้ด้วย pytest)

ตัวเลขทุกตัวคำนวณจากข้อมูลสะอาด (data/*.csv.gz) ณ ตอนเปิดหน้า
กติกาเดียวกับ core/analysis.py (ที่ใช้สร้างตารางคะแนน) และหน้าออกแบบ เพื่อให้ตัวเลขทุกที่ตรงกัน
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import GROUPS4
from .data import LTM_END, LTM_START, PRE_END, PRE_START, apply_filters

G5 = ["ก_ขนาด/โต", "ก_กำไร", "ก_เงินสด", "ก_ลูกค้า", "ก_ความเสี่ยง"]
W_LABELS = ["ขนาดและการเติบโต", "ทำกำไร", "เงินสด", "ลูกค้า", "ความเสี่ยง"]
DEFAULT_W = [25, 30, 20, 10, 15]
SCEN = {"ดีที่สุด": 1.15, "ปกติ": 1.0, "แย่ที่สุด": 0.78}


def _ltm(df, prior=False):
    a, b = (PRE_START, PRE_END) if prior else (LTM_START, LTM_END)
    return df[(df["month"] >= a) & (df["month"] <= b)]


# ------------------------------------------------------------------ ภาพรวม
def kpis(D, f) -> dict:
    """ตัวเลขหลักตามตัวกรอง: ยอดขาย กำไรขั้นต้น จำนวนชิ้น (จาก fact) และกำไรสุทธิ/เงินสด (จากงบ ระดับสาขา)"""
    nf = dict(f, period="all")
    fa = apply_filters(D["fact"], nf)
    per = f.get("period", "ltm")
    cur = _ltm(fa, prior=(per == "prev")) if per != "all" else fa
    pre = _ltm(fa, prior=True) if per == "ltm" else (fa[(fa["month"] >= "2023-11-01") & (fa["month"] <= "2024-10-01")] if per == "prev" else None)
    fin = apply_filters(D["fin"], dict(nf, brands=[], channels=[]))
    fcur = _ltm(fin, prior=(per == "prev")) if per != "all" else fin
    rev, gp, units = cur["revenue"].sum(), cur["gross_profit"].sum(), cur["units"].sum()
    out = dict(revenue=rev, gross_profit=gp, gm_pct=gp / rev * 100 if rev else np.nan, units=units,
               revenue_prev=pre["revenue"].sum() if pre is not None else np.nan,
               net_profit=fcur["net_profit"].sum(), fin_revenue=fcur["revenue"].sum(), cash=fcur["op_cash_flow"].sum(),
               n_branches=fcur["branch_id"].nunique(), rows=len(cur))
    out["growth_pct"] = (rev / out["revenue_prev"] - 1) * 100 if out["revenue_prev"] else np.nan
    out["npm_pct"] = out["net_profit"] / out["fin_revenue"] * 100 if out["fin_revenue"] else np.nan
    bl = fcur.groupby("branch_id")["net_profit"].sum()
    out["loss_branches"] = int((bl < 0).sum())
    return out


def monthly(D, f, col="revenue") -> pd.Series:
    """ยอดรายเดือนทั้ง 36 เดือนตามตัวกรอง (ไม่ใช้ตัวกรองช่วงเวลา)"""
    fa = apply_filters(D["fact"], dict(f, period="all"))
    return fa.groupby("month")[col].sum()


def by_year_month(s: pd.Series) -> pd.DataFrame:
    """แปลงยอดรายเดือน 36 เดือนเป็นตาราง 12 เดือน (พ.ย.-ต.ค.) x 3 ปี"""
    idx = pd.to_datetime(pd.Index(s.index))
    lab = np.where(idx >= "2025-11-01", "ปีล่าสุด (พ.ย.68-ต.ค.69)", np.where(idx >= "2024-11-01", "ปีก่อน (พ.ย.67-ต.ค.68)", "ปีแรก (พ.ย.66-ต.ค.67)"))
    df = pd.DataFrame({"v": s.values, "y": lab, "m": [(m - 11) % 12 for m in idx.month]})
    t = df.pivot_table(index="m", columns="y", values="v", aggfunc="sum").sort_index()
    from .config import TH_MONTHS
    t.index = [TH_MONTHS[(i + 10) % 12] for i in t.index]
    return t[[c for c in ["ปีแรก (พ.ย.66-ต.ค.67)", "ปีก่อน (พ.ย.67-ต.ค.68)", "ปีล่าสุด (พ.ย.68-ต.ค.69)"] if c in t]]


# ------------------------------------------------------------------ สาขา / แบรนด์ ตามตัวกรอง
def branch_view(D, f) -> pd.DataFrame:
    """ตารางสาขาตามตัวกรอง: ยอดขาย/โต/กำไรขั้นต้นจากรายการขายที่กรองแล้ว + ตัวชี้วัดการเงินจากตารางคะแนน (12 เดือนล่าสุด)"""
    fa = apply_filters(D["fact"], dict(f, period="all"))
    per = f.get("period", "ltm")
    cur = fa if per == "all" else _ltm(fa, prior=(per == "prev"))
    pre = _ltm(fa, prior=True) if per == "ltm" else (fa[(fa["month"] >= "2023-11-01") & (fa["month"] <= "2024-10-01")] if per == "prev" else None)
    g = cur.groupby("branch_id").agg(**{"ยอดขาย": ("revenue", "sum"), "กำไรขั้นต้น": ("gross_profit", "sum"), "ชิ้น": ("units", "sum")})
    if pre is not None:
        g["ยอดช่วงก่อน"] = pre.groupby("branch_id")["revenue"].sum()
        g["โต%"] = (g["ยอดขาย"] / g["ยอดช่วงก่อน"] - 1) * 100
    else:
        g["โต%"] = np.nan
    g["กำไรขั้นต้น%"] = g["กำไรขั้นต้น"] / g["ยอดขาย"] * 100
    bs = D["bs"].set_index("branch_id")
    out = g.join(bs[["สาขา", "ภูมิภาค", "ประเภท", "กำไรสุทธิ%", "ค่าเช่า%ของยอดขาย", "วันค้างสต็อก", "GMROI", "ลูกค้าซื้อซ้ำ%",
                     "คะแนนรวม", "การตัดสินใจ", "เหตุผล"]], how="left")
    out["ชื่อ"] = out.index.map(D["branch"].set_index("branch_id")["name"])
    return out.replace([np.inf, -np.inf], np.nan).sort_values("ยอดขาย", ascending=False)


def brand_view(D, f) -> pd.DataFrame:
    fa = apply_filters(D["fact"], dict(f, period="all"))
    per = f.get("period", "ltm")
    cur = fa if per == "all" else _ltm(fa, prior=(per == "prev"))
    pre = _ltm(fa, prior=True) if per == "ltm" else None
    g = cur.groupby("brand").agg(**{"ยอดขาย": ("revenue", "sum"), "กำไรขั้นต้น": ("gross_profit", "sum"), "ชิ้น": ("units", "sum"), "ส่วนลด": ("discount_amt", "sum")})
    g["ส่วนแบ่ง%"] = g["ยอดขาย"] / g["ยอดขาย"].sum() * 100
    g["กำไรขั้นต้น%"] = g["กำไรขั้นต้น"] / g["ยอดขาย"] * 100
    g["โต%"] = (g["ยอดขาย"] / pre.groupby("brand")["revenue"].sum() - 1) * 100 if pre is not None else np.nan
    return g.sort_values("ยอดขาย", ascending=False)


# ------------------------------------------------------------------ คะแนนลงทุน (ปรับน้ำหนักได้)
def decide_one(score, g, npm, rev_top) -> str:
    """กติกา 4 กลุ่ม ตรวจตามลำดับ (เหมือน core/analysis.decide และหน้าออกแบบ)"""
    g = 0 if pd.isna(g) else g
    if score >= 60 and g > 0 and npm >= 3:
        return "ลงทุนเพิ่ม"
    if score < 38 and npm < 1 and g < 5:
        return "ลด/ปิด"
    if npm < 2.5 and (rev_top or g > 8):
        return "ปรับปรุง"
    if score >= 48:
        return "รักษาไว้"
    return "ปรับปรุง"


def rescore(D, weights=None) -> pd.DataFrame:
    w = np.array(weights or DEFAULT_W, float)
    w = w / (w.sum() or 1)
    bs = D["bs"].set_index("branch_id").copy()
    bs["คะแนนใหม่"] = bs[G5].values @ w
    top = bs["รายได้"].rank(pct=True) >= .6
    bs["กลุ่มใหม่"] = [decide_one(s, g, n, t) for s, g, n, t in zip(bs["คะแนนใหม่"], bs["โตเทียบปีก่อน%"], bs["กำไรสุทธิ%"], top)]
    bs["ชื่อ"] = bs.index.map(D["branch"].set_index("branch_id")["name"])
    return bs.sort_values("คะแนนใหม่", ascending=False)


def stability(D, weights=None, n=400, seed=3) -> pd.Series:
    """สุ่มน้ำหนัก n ชุด (Dirichlet) แล้วนับว่ากี่ % ที่สาขายังอยู่กลุ่มเดิม"""
    base = rescore(D, weights)
    g5 = base[G5].values
    top = (base["รายได้"].rank(pct=True) >= .6).values
    rng = np.random.default_rng(seed)
    same = np.zeros(len(base))
    for _ in range(n):
        sc = g5 @ rng.dirichlet(np.ones(5) * 4)
        same += np.array([decide_one(s, g, m, t) for s, g, m, t in zip(sc, base["โตเทียบปีก่อน%"], base["กำไรสุทธิ%"], top)]) == base["กลุ่มใหม่"].values
    return pd.Series(same / n * 100, index=base.index)


def group_counts(df, col="กลุ่มใหม่") -> dict:
    return {g: int((df[col] == g).sum()) for g in GROUPS4}


# ------------------------------------------------------------------ เครื่องคำนวณ
def unit_profit(price, disc_pct, cost_pct, inst_pct, rebate_pct):
    """กำไรต่อชิ้น: ราคาป้าย ส่วนลด% ต้นทุน% ของราคาป้าย ลูกค้าผ่อน% และเงินสนับสนุนแบรนด์%
    ค่าธรรมเนียม = บัตร 1.75% x 46% ของใบเสร็จที่จ่ายบัตร + ต้นทุนผ่อน 4.1% x สัดส่วนผ่อน (ค่าเฉลี่ยจากข้อมูล)"""
    net = price * (1 - disc_pct / 100)
    gross = net - price * cost_pct / 100
    fee = net * (0.0175 * 0.46 + inst_pct / 100 * 0.041)
    adj = -fee + price * rebate_pct / 100
    return dict(net=net, gross=gross, adj=adj, profit=gross + adj, pct=(gross + adj) / net * 100 if net else np.nan)


def extra_volume_needed(price, disc_pct, cost_pct, inst_pct, rebate_pct, more=1.0):
    """ลดราคาเพิ่ม more% ต้องขายเพิ่มกี่ % จึงได้กำไรรวมเท่าเดิม (None = ไม่มีทางคุ้ม)"""
    u0 = unit_profit(price, disc_pct, cost_pct, inst_pct, rebate_pct)["profit"]
    u1 = unit_profit(price, disc_pct + more, cost_pct, inst_pct, rebate_pct)["profit"]
    if u0 <= 0 or u1 <= 0:
        return None
    return (u0 / u1 - 1) * 100


# ------------------------------------------------------------------ สาขาใหม่
def new_branch(nb: dict, scen="ปกติ", capex_pct=100, rate=10.0, ramp=10, months=60):
    """จำลองกระแสเงินสดสาขาใหม่ (สูตรเดียวกับ analysis.npv_scenarios) คืนผลรวมและเงินสะสมรายเดือน"""
    capex = nb["capex"] * capex_pct / 100
    k = SCEN[scen]
    flows, cum, pay, cums = [-capex], -capex, None, [-capex]
    for m in range(1, months + 1):
        r = min(1.0, .35 + .65 * m / ramp)
        rev = nb["monthly_revenue"] * k * r * 1.03 ** ((m - 1) // 12)
        pr = rev * (nb["gm_pct"] + 2.9 - 3.4) / 100 - nb["fixed_month"] * 1.03 ** ((m - 1) // 12)
        flows.append(pr)
        cum += pr
        cums.append(cum)
        if pay is None and cum >= 0:
            pay = m
    mr = (1 + rate / 100) ** (1 / 12) - 1
    npv = sum(c / (1 + mr) ** i for i, c in enumerate(flows))
    return dict(capex=capex, npv=npv, roi_pct=sum(flows[1:]) / capex * 100, payback=pay, cum=cums, end=cums[-1])


# ------------------------------------------------------------------ คุณภาพ / ความสอดคล้อง
def reconciliation(D) -> pd.DataFrame:
    """ตรวจว่าตัวเลขทุกหน้าตรงกัน (ล้านบาท) เกณฑ์ผ่าน: ต่างไม่เกิน 0.01 ล้านบาท"""
    f = D["fact"]
    cur = _ltm(f)
    tot = cur["revenue"].sum() / 1e6
    by_br = cur.groupby("branch_id")["revenue"].sum().sum() / 1e6
    by_bd = cur.groupby("brand")["revenue"].sum().sum() / 1e6
    bs_sum = D["bs"]["รายได้"].sum() / 1e6
    fin = _ltm(D["fin"])
    parts = ["gross_profit", "rebate"]
    costs = ["rent", "staff_cost", "utilities", "marketing", "other_opex", "card_fee", "installment_cost", "bad_debt"]
    pl_sum = (fin[parts].sum().sum() - fin[costs].sum().sum()) / 1e6
    np_ = fin["net_profit"].sum() / 1e6
    q = D["quality"]["bridge"]
    br = (q["revenue_raw"] + q["duplicates_removed_from_use"] + q["spike_replaced"] + q["price_replaced"] + q["rounding_other"]) / 1e6
    all_f = kpis(D, dict(brands=[], regions=[], types=[], channels=[], period="ltm"))["revenue"] / 1e6
    rows = [("ยอดรวมทุกสาขา = ยอดรวมเครือ", by_br, tot), ("ยอดรวมทุกแบรนด์ = ยอดรวมเครือ", by_bd, tot),
            ("ตารางคะแนนสาขา = ยอดรวมเครือ", bs_sum, tot), ("งบกำไรขาดทุน: ผลรวมรายการ = กำไรสุทธิ", pl_sum, np_),
            ("ยอดดิบ − ซ้ำ − ยอดพุ่ง + ราคาแทน = ยอดสะอาด (36 เดือน)", br, q["revenue_clean"] / 1e6),
            ("ตัวกรอง 'ทั้งหมด' = ยอดรวมเครือ", all_f, tot)]
    df = pd.DataFrame(rows, columns=["การทดสอบ", "ค่าที่คำนวณ", "ค่าอ้างอิง"])
    df["ต่าง"] = (df["ค่าที่คำนวณ"] - df["ค่าอ้างอิง"]).abs()
    df["ผล"] = np.where(df["ต่าง"] <= 0.01, "▲ ผ่าน", "▼ ไม่ตรง")
    return df


def recommendations(D, weights=None) -> pd.DataFrame:
    """รายการแนะนำรายสาขา (ไฟล์สำหรับประชุม)"""
    s = rescore(D, weights)
    st_ = stability(D, weights, n=200)
    out = pd.DataFrame({"สาขา": s["ชื่อ"], "ภูมิภาค": s["ภูมิภาค"], "ประเภท": s["ประเภท"], "การตัดสินใจ": s["กลุ่มใหม่"],
                        "คะแนนรวม": s["คะแนนใหม่"].round(1), "ความมั่นใจ%": st_.reindex(s.index).round(0),
                        "ยอดขาย (ล้านบาท)": (s["รายได้"] / 1e6).round(1), "โต%": s["โตเทียบปีก่อน%"].round(1),
                        "กำไรสุทธิ%": s["กำไรสุทธิ%"].round(1), "ค่าเช่า%": s["ค่าเช่า%ของยอดขาย"].round(1),
                        "วันค้างสต็อก": s["วันค้างสต็อก"].round(0), "เหตุผล (เกณฑ์เดิม)": s["เหตุผล"]})
    act = {"ลงทุนเพิ่ม": "เพิ่มสต็อกแบรนด์กำไรดี ขยายพื้นที่/พนักงานขาย", "รักษาไว้": "รักษาระดับ ติดตามกำไรและสต็อกรายเดือน",
           "ปรับปรุง": "ทบทวนค่าเช่า ส่วนลด และสต็อกค้าง ตั้งเป้ากำไรสุทธิ 3% ใน 2 ไตรมาส", "ลด/ปิด": "ลดพื้นที่/เจรจาค่าเช่า ถ้าไม่ดีขึ้นใน 6 เดือนให้ปิดหรือย้าย"}
    out["สิ่งที่ควรทำ"] = out["การตัดสินใจ"].map(act)
    return out.reset_index(drop=True)


PL_ITEMS = [("กำไรขั้นต้น", "gross_profit", 1), ("เงินสนับสนุนแบรนด์", "rebate", 1), ("ค่าเช่า", "rent", -1), ("เงินเดือน", "staff_cost", -1),
            ("ค่าไฟและสาธารณูปโภค", "utilities", -1), ("การตลาด", "marketing", -1), ("ค่าใช้จ่ายอื่น", "other_opex", -1),
            ("ค่าธรรมเนียมบัตร", "card_fee", -1), ("ต้นทุนผ่อน 0%", "installment_cost", -1), ("หนี้เสีย", "bad_debt", -1)]


def pl_items(D, f):
    """งบกำไรขาดทุนแบบน้ำตก (ล้านบาท) ตามภูมิภาค/ประเภทสาขาและช่วงเวลา (งบมีเฉพาะระดับสาขา ไม่แยกแบรนด์)"""
    fin = apply_filters(D["fin"], dict(f, brands=[], channels=[]))
    items = [(lab, fin[col].sum() * sign / 1e6) for lab, col, sign in PL_ITEMS]
    items.append(("กำไรสุทธิ", fin["net_profit"].sum() / 1e6))
    return items, fin["revenue"].sum() / 1e6
