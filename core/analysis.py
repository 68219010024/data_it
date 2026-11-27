# -*- coding: utf-8 -*-
"""ฟังก์ชันวิเคราะห์ (ใช้ซ้ำในเว็บ Streamlit) -- ทุกตัวเลขคำนวณจากข้อมูลสะอาดเท่านั้น"""
import numpy as np, pandas as pd, os, json

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.environ.get("ITONE_DATA") or os.path.join(os.path.dirname(HERE), "data")
LTM_START, LTM_END = "2025-11-01", "2026-10-01"
PRE_START, PRE_END = "2024-11-01", "2025-10-01"

DEFAULT_WEIGHTS = {"ขนาดและการเติบโต": 25, "ทำกำไร": 30, "เงินสด": 20, "ลูกค้า": 10, "ความเสี่ยง": 15}
GROUPS4 = ["ลงทุนเพิ่ม", "รักษาไว้", "ปรับปรุง", "ลด/ปิด"]


def load():
    d = {}
    d["fact"] = pd.read_csv(f"{D}/fact_clean.csv.gz")
    d["fact"] = d["fact"][d["fact"].use == 1].copy()
    d["fin"] = pd.read_csv(f"{D}/finance_clean.csv")
    d["inv"] = pd.read_csv(f"{D}/inventory.csv.gz")
    d["svc"] = pd.read_csv(f"{D}/service.csv.gz")
    d["smp"] = pd.read_csv(f"{D}/sku_month_price.csv.gz")
    d["orders"] = pd.read_csv(f"{D}/orders.csv.gz")
    d["items"] = pd.read_csv(f"{D}/order_items.csv.gz")
    d["cust"] = pd.read_csv(f"{D}/customers.csv")
    d["cmp"] = pd.read_csv(f"{D}/complaints.csv.gz")
    d["branch"] = pd.read_csv(f"{D}/dim_branch.csv")
    d["sku"] = pd.read_csv(f"{D}/dim_sku.csv")
    d["capex"] = pd.read_csv(f"{D}/branch_capex.csv")
    d["fx"] = pd.read_csv(f"{D}/fx_monthly.csv")
    d["quality"] = json.load(open(f"{D}/data_quality_summary.json"))
    return d


def ltm(df, col="month", prior=False):
    a, b = (PRE_START, PRE_END) if prior else (LTM_START, LTM_END)
    return df[(df[col] >= a) & (df[col] <= b)]


def pct_rank(s, inverse=False):
    r = s.rank(pct=True) * 100
    return 100 - r + (100 / len(s)) if inverse else r


# ------------------------------------------------------------------ คะแนนสาขา
def branch_scorecard(d, weights=None):
    w = weights or DEFAULT_WEIGHTS
    f, fin, inv, br = d["fact"], d["fin"], d["inv"], d["branch"].set_index("branch_id")
    cur, pre = ltm(f), ltm(f, prior=True)
    fc, fp = ltm(fin), ltm(fin, prior=True)
    s = pd.DataFrame(index=br.index)
    s["สาขา"] = br.branch_name
    s["ภูมิภาค"] = br.region
    s["ประเภท"] = br.type
    s["รายได้"] = cur.groupby("branch_id").revenue.sum()
    s["รายได้ปีก่อน"] = pre.groupby("branch_id").revenue.sum()
    s["โตเทียบปีก่อน%"] = ((s.รายได้ / s.รายได้ปีก่อน - 1) * 100).replace([np.inf, -np.inf], np.nan)
    g = fc.groupby("branch_id").agg(gp=("gross_profit", "sum"), reb=("rebate", "sum"), np_=("net_profit", "sum"), rent=("rent", "sum"),
                                     cf=("op_cash_flow", "sum"), cogs=("cogs", "sum"))
    s["กำไรขั้นต้น%"] = g.gp / s.รายได้ * 100
    s["กำไรสุทธิ"] = g.np_
    s["กำไรสุทธิ%"] = g.np_ / s.รายได้ * 100
    s["ค่าเช่า%ของยอดขาย"] = g.rent / s.รายได้ * 100
    s["เงินสดจากการดำเนินงาน"] = g.cf
    s["เงินสด%"] = g.cf / s.รายได้ * 100
    iv = ltm(inv)
    avg_inv = fc.groupby("branch_id").inventory_value.mean()
    s["สต็อกเฉลี่ย"] = avg_inv
    s["วันค้างสต็อก"] = avg_inv / (g.cogs / 365)
    s["GMROI"] = (g.gp + g.reb) / avg_inv
    # ลูกค้า: ลูกค้าซื้อซ้ำ + เรื่องร้องเรียน
    o = d["orders"]
    cnt = o.groupby("customer_id").order_id.count()
    o2 = o.assign(rep=o.customer_id.map(cnt) > 1)
    s["ลูกค้าซื้อซ้ำ%"] = o2.groupby("branch_id").rep.mean() * 100
    cm = ltm(d["cmp"]).groupby("branch_id")["count"].sum()
    s["ข้อร้องเรียน/ล้านบาท"] = cm / (s.รายได้ / 1e6)
    # ความเสี่ยง: พึ่งแบรนด์เดียว (HHI) และค่าเช่า
    bs = cur.groupby(["branch_id", "brand"]).revenue.sum().unstack(fill_value=0)
    sh = bs.div(bs.sum(axis=1), axis=0)
    s["พึ่งพาแบรนด์(HHI)"] = (sh ** 2).sum(axis=1) * 10000
    # เป้าหมาย
    b = ltm(fin).groupby("branch_id").agg(rev=("revenue", "sum"), bud=("budget_revenue", "sum"))
    s["ทำได้ตามเป้า%"] = b.rev / b.bud * 100
    # คะแนน 5 กลุ่ม (กลุ่มละไม่เกิน 2 ตัวชี้วัด)
    s["ก_ขนาด/โต"] = (pct_rank(s.รายได้) + pct_rank(s["โตเทียบปีก่อน%"].fillna(s["โตเทียบปีก่อน%"].median()))) / 2
    s["ก_กำไร"] = (pct_rank(s["กำไรสุทธิ%"]) + pct_rank(s.GMROI)) / 2
    s["ก_เงินสด"] = (pct_rank(s["เงินสด%"]) + pct_rank(s.วันค้างสต็อก, True)) / 2
    s["ก_ลูกค้า"] = (pct_rank(s["ลูกค้าซื้อซ้ำ%"]) + pct_rank(s["ข้อร้องเรียน/ล้านบาท"], True)) / 2
    s["ก_ความเสี่ยง"] = (pct_rank(s["ค่าเช่า%ของยอดขาย"], True) + pct_rank(s["พึ่งพาแบรนด์(HHI)"], True)) / 2
    keys = ["ก_ขนาด/โต", "ก_กำไร", "ก_เงินสด", "ก_ลูกค้า", "ก_ความเสี่ยง"]
    wv = np.array([w["ขนาดและการเติบโต"], w["ทำกำไร"], w["เงินสด"], w["ลูกค้า"], w["ความเสี่ยง"]], float)
    s["คะแนนรวม"] = (s[keys].values * wv).sum(axis=1) / wv.sum()
    s = decide(s)
    s["อันดับ"] = s.คะแนนรวม.rank(ascending=False).astype(int)
    return s


def decide(s):
    """กติกา 4 กลุ่ม (เรียงลำดับ) -- เก็บเหตุผลไว้ทุกสาขา"""
    grp, why = [], []
    rev_top = s.รายได้.rank(pct=True) >= .6
    for i, r in s.iterrows():
        gr = r["โตเทียบปีก่อน%"] if pd.notna(r["โตเทียบปีก่อน%"]) else 0
        if r.คะแนนรวม >= 60 and gr > 0 and r["กำไรสุทธิ%"] >= 3:
            grp.append("ลงทุนเพิ่ม"); why.append("คะแนนสูง กำลังโต และกำไรสุทธิตั้งแต่ 3%")
        elif r.คะแนนรวม < 38 and r["กำไรสุทธิ%"] < 1 and gr < 5:
            grp.append("ลด/ปิด"); why.append("คะแนนต่ำ กำไรสุทธิต่ำกว่า 1% และไม่โตชัดเจน")
        elif r["กำไรสุทธิ%"] < 2.5 and (rev_top[i] or gr > 8):
            grp.append("ปรับปรุง"); why.append("ยอดขายสูงหรือกำลังโต แต่กำไรสุทธิต่ำกว่า 2.5% ควรแก้ต้นทุน/ค่าเช่า")
        elif r.คะแนนรวม >= 48:
            grp.append("รักษาไว้"); why.append("ผลงานอยู่ระดับกลางถึงดี ไม่มีสัญญาณต้องปรับ")
        else:
            grp.append("ปรับปรุง"); why.append("คะแนนต่ำกว่าเกณฑ์ ควรแก้ก่อนตัดสินใจลด")
    s["การตัดสินใจ"] = grp
    s["เหตุผล"] = why
    return s


# ------------------------------------------------------------------ แบรนด์
def brand_scorecard(d):
    f, fin, inv, sku = d["fact"], d["fin"], d["inv"], d["sku"].set_index("sku_id")
    cur, pre = ltm(f), ltm(f, prior=True)
    s = pd.DataFrame()
    s["รายได้"] = cur.groupby("brand").revenue.sum()
    s["รายได้ปีก่อน"] = pre.groupby("brand").revenue.sum()
    s["ส่วนแบ่ง%"] = s.รายได้ / s.รายได้.sum() * 100
    s["โตเทียบปีก่อน%"] = (s.รายได้ / s.รายได้ปีก่อน - 1) * 100
    gp = cur.groupby("brand").gross_profit.sum()
    s["กำไรขั้นต้น%"] = gp / s.รายได้ * 100
    REB = dict(Apple=.010, ASUS=.030, Acer=.035, Lenovo=.030, HP=.035, Dell=.025, MSI=.040, Gigabyte=.035, Samsung=.025, Logitech=.045, Kingston=.040, Epson=.030)
    reb = s.รายได้ * pd.Series(REB)
    ins = (cur.revenue * cur.installment_share).groupby(cur.brand).sum()
    var = s.รายได้ * (.0105 * 1.3 + .46 * .0175) + ins * (.030 + .011)       # การตลาด + ค่าธรรมเนียมบัตร + ต้นทุนผ่อน/หนี้เสีย (ประมาณ)
    s["กำไรส่วนเกิน"] = gp + reb - var
    s["กำไรส่วนเกิน%"] = s["กำไรส่วนเกิน"] / s.รายได้ * 100
    iv = ltm(inv).merge(sku[["brand"]], left_on="sku_id", right_index=True)
    avg_inv = iv.groupby(["brand", "month"]).stock_cost_value.sum().groupby("brand").mean()
    s["สต็อกเฉลี่ย"] = avg_inv
    cogs = cur.groupby("brand").cogs.sum()
    s["วันค้างสต็อก"] = avg_inv / (cogs / 365)
    s["GMROI"] = (gp + reb) / avg_inv
    ret = cur.groupby("brand").returned_units.sum() / cur.groupby("brand").units.sum() * 100
    s["คืนสินค้า%"] = ret
    sv = ltm(d["svc"])
    s["วันเคลมเฉลี่ย"] = (sv.assign(w=sv.claims * sv.avg_claim_days).groupby("brand").w.sum() / sv.groupby("brand").claims.sum())
    s["ติดตั้ง/ผ่อน%"] = ins / s.รายได้ * 100
    # BCG
    share_cut = 100 / len(s)
    g_cut = (cur.revenue.sum() / pre.revenue.sum() - 1) * 100
    def q(r):
        hi_s, hi_g = r["ส่วนแบ่ง%"] >= share_cut, r["โตเทียบปีก่อน%"] >= g_cut
        return "ดาวเด่น" if hi_s and hi_g else "วัวเงินสด" if hi_s else "เครื่องหมายคำถาม" if hi_g else "ภาระ"
    s["BCG"] = s.apply(q, axis=1)
    s["ค่าตัดสิน_โตตลาด%"] = g_cut
    # คะแนน
    s["คะแนนรวม"] = (0.25 * (pct_rank(s["ส่วนแบ่ง%"]) + pct_rank(s["โตเทียบปีก่อน%"])) / 2 * 1 +
                     0.35 * (pct_rank(s["กำไรส่วนเกิน%"]) + pct_rank(s.GMROI)) / 2 +
                     0.20 * (pct_rank(s.วันค้างสต็อก, True) + pct_rank(s["คืนสินค้า%"], True)) / 2 +
                     0.20 * pct_rank(s.วันเคลมเฉลี่ย, True))
    return s


# ------------------------------------------------------------------ ภาพรวม
def overview(d):
    f, fin = d["fact"], d["fin"]
    cur, pre = ltm(fin), ltm(fin, prior=True)
    o = dict(
        revenue=cur.revenue.sum(), revenue_prev=pre.revenue.sum(),
        net_profit=cur.net_profit.sum(), net_profit_prev=pre.net_profit.sum(),
        gross_profit=cur.gross_profit.sum(), rebate=cur.rebate.sum(),
        cash=cur.op_cash_flow.sum(), cash_prev=pre.op_cash_flow.sum(),
        units=ltm(f).units.sum(), units_prev=ltm(f, prior=True).units.sum())
    o["growth_pct"] = (o["revenue"] / o["revenue_prev"] - 1) * 100
    o["net_margin_pct"] = o["net_profit"] / o["revenue"] * 100
    o["net_margin_prev_pct"] = o["net_profit_prev"] / o["revenue_prev"] * 100
    o["gross_margin_pct"] = o["gross_profit"] / o["revenue"] * 100
    br = cur.groupby("branch_id").net_profit.sum()
    o["loss_branches"] = int((br < 0).sum())
    o["n_branches"] = int(fin.branch_id.nunique())
    # ต้นไม้กำไร (บาท LTM)
    cols = ["rent", "staff_cost", "utilities", "marketing", "other_opex", "card_fee", "installment_cost", "bad_debt"]
    o["waterfall"] = dict(revenue=cur.revenue.sum(), cogs=-cur.cogs.sum(), rebate=cur.rebate.sum(), **{c: -cur[c].sum() for c in cols}, net=cur.net_profit.sum())
    return o


# ------------------------------------------------------------------ RFM
def rfm(d, asof="2026-10-31"):
    o = d["orders"].copy()
    o["dt"] = pd.to_datetime(o.order_date)
    t = pd.Timestamp(asof)
    g = o.groupby("customer_id").agg(recency=("dt", lambda s: (t - s.max()).days), frequency=("order_id", "count"), monetary=("amount", "sum"))
    g["R"] = pd.qcut(g.recency.rank(method="first", ascending=False), 5, labels=False) + 1
    g["F"] = pd.qcut(g.frequency.rank(method="first"), 5, labels=False) + 1
    g["M"] = pd.qcut(g.monetary.rank(method="first"), 5, labels=False) + 1
    def seg(r):
        if r.R >= 4 and r.F >= 4 and r.M >= 4: return "แชมเปี้ยน"
        if r.F >= 4 and r.R >= 3: return "ลูกค้าประจำ"
        if r.R >= 4 and r.F <= 2: return "ลูกค้าใหม่"
        if r.R <= 2 and r.F >= 3 and r.M >= 3: return "เสี่ยงหาย (เคยซื้อมาก)"
        if r.R <= 2: return "หลับไปแล้ว"
        return "ทั่วไป"
    g["กลุ่ม"] = g.apply(seg, axis=1)
    g = g.merge(d["cust"].set_index("customer_id")[["segment"]], left_index=True, right_index=True)
    return g


def cross_sell(d):
    it = d["items"].drop_duplicates(["order_id", "category"])
    n = it.order_id.nunique()
    sup = it.groupby("category").order_id.nunique() / n
    a = it.merge(it, on="order_id")
    a = a[a.category_x != a.category_y]
    p = a.groupby(["category_x", "category_y"]).order_id.nunique().reset_index(name="n")
    p["support"] = p.n / n
    p["confidence"] = p.n / p.category_x.map(it.groupby("category").order_id.nunique())
    p["lift"] = p.confidence / p.category_y.map(sup)
    return p.sort_values("lift", ascending=False)


def elasticity(d):
    f = d["fact"][d["fact"].channel == "หน้าร้าน"].copy()
    f = f[(f.units > 0) & (f.net_price > 0)]
    out = {}
    f["lp"], f["lu"] = np.log(f.net_price), np.log(f.units)
    key = ["branch_id", "sku_id"]
    f["lp_d"] = f.lp - f.groupby(key).lp.transform("mean")
    f["lu_d"] = f.lu - f.groupby(key).lu.transform("mean")
    f["lp_d"] = f.lp_d - f.groupby(["category", "month"]).lp_d.transform("mean")
    f["lu_d"] = f.lu_d - f.groupby(["category", "month"]).lu_d.transform("mean")
    for c, g in f.groupby("category"):
        x, y = g.lp_d.values, g.lu_d.values
        b = (x * y).sum() / (x * x).sum()
        out[c] = float(b)
    return out


# ------------------------------------------------------------------ DiD โปรผ่อน 0%
def did_campaign(d, treated_ids, cats=("โน้ตบุ๊ก", "จอภาพ")):
    f = d["fact"][d["fact"].category.isin(cats)]
    u = f.groupby(["branch_id", "month"]).units.sum().unstack(fill_value=0)
    pre = ["2025-05-01", "2025-06-01", "2025-07-01"]
    post = ["2025-08-01", "2025-09-01", "2025-10-01"]
    bt = d["branch"].set_index("branch_id").type
    keep = [b for b in u.index if (b in treated_ids) or bt[b] != "มหาวิทยาลัย"]
    u = u.loc[keep]
    br = u.index
    tr = br.isin(treated_ids)
    pre_m, post_m = u[pre].mean(axis=1), u[post].mean(axis=1)
    chg = np.log(post_m.clip(lower=1)) - np.log(pre_m.clip(lower=1))
    est = chg[tr].mean() - chg[~tr].mean()
    rng = np.random.default_rng(7)
    bs = []
    ti, ci = np.where(tr)[0], np.where(~tr)[0]
    arr = chg.values
    for _ in range(2000):
        a = rng.choice(ti, len(ti)); b = rng.choice(ci, len(ci))
        bs.append(arr[a].mean() - arr[b].mean())
    lo, hi = np.percentile(bs, [2.5, 97.5])
    # ผลกำไร: ผลต่างกำไรสุทธิต่อบาทรายได้
    fin = d["fin"]
    fin = fin[fin.month.isin(post + pre) & fin.branch_id.isin(keep)].copy()
    fin["period"] = np.where(fin.month.isin(post), "post", "pre")
    fin["grp"] = np.where(fin.branch_id.isin(treated_ids), "treated", "control")
    m = fin.groupby(["grp", "period"]).apply(lambda g: g.net_profit.sum() / g.revenue.sum() * 100).unstack()
    pf = fin.groupby(["grp", "period"]).net_profit.sum().unstack()
    cf_ratio = pf.loc["control", "post"] / pf.loc["control", "pre"]
    prof_effect = pf.loc["treated", "post"] - pf.loc["treated", "pre"] * cf_ratio     # กำไรสุทธิ 3 เดือนที่ต่างจากที่ควรเป็น
    return dict(profit_effect_baht=float(prof_effect), uplift_pct=(np.exp(est) - 1) * 100, ci_lo=(np.exp(lo) - 1) * 100, ci_hi=(np.exp(hi) - 1) * 100,
                margin_treated_pre=float(m.loc["treated", "pre"]), margin_treated_post=float(m.loc["treated", "post"]),
                margin_control_pre=float(m.loc["control", "pre"]), margin_control_post=float(m.loc["control", "post"]),
                n_treated=int(tr.sum()), n_control=int((~tr).sum()))


def cannibalization(d, victim, newb, open_month, ctrl_ids):
    f = d["fact"].groupby(["branch_id", "month"]).revenue.sum().unstack(fill_value=0)
    months = list(f.columns)
    i0 = months.index(open_month)
    pre = months[max(0, i0 - 6):i0]
    post = months[i0 + 1:i0 + 7]
    r = lambda ids: np.log(f.loc[ids, post].sum(axis=1).sum() / f.loc[ids, pre].sum(axis=1).sum())
    vv = np.log(f.loc[victim, post].sum() / f.loc[victim, pre].sum())
    cc = r(ctrl_ids)
    return dict(victim_change_pct=(np.exp(vv) - 1) * 100, control_change_pct=(np.exp(cc) - 1) * 100, effect_pct=(np.exp(vv - cc) - 1) * 100)


# ------------------------------------------------------------------ พยากรณ์
def forecast_total(d, test=6, horizon=6):
    s = d["fact"].groupby("month").revenue.sum()
    s.index = pd.to_datetime(s.index)
    y = s.values.astype(float)
    n = len(y)
    def seas_naive(train, h):
        return np.array([train[-12 + (i % 12)] for i in range(h)])
    def trend_seas(train, h):
        k = len(train)
        t = np.arange(k)
        mon = pd.DatetimeIndex(s.index[:k]).month.values
        # ดัชนีฤดูกาลจากอัตราส่วนต่อค่าเฉลี่ยเคลื่อนที่ 12 เดือน
        ma = pd.Series(train).rolling(12, center=True, min_periods=6).mean().values
        ratio = train / ma
        si = np.array([np.nanmean(ratio[mon == m]) for m in range(1, 13)]); si = si / si.mean()
        des = train / si[mon - 1]
        # แนวโน้มแบบเลขชี้กำลังหน่วงจากช่วง 18 เดือนหลัง
        tt = t[-18:]; yy = np.log(des[-18:])
        b, a = np.polyfit(tt, yy, 1)
        b = b * .75
        fut = np.arange(k, k + h)
        fm = pd.date_range(s.index[k - 1] + pd.offsets.MonthBegin(1), periods=h, freq="MS").month.values
        return np.exp(a + b * fut + (np.log(des[-1]) - (a + b * (k - 1))) * np.exp(-0.25 * np.arange(1, h + 1))) * si[fm - 1]
    train, test_y = y[:n - test], y[n - test:]
    mape = lambda p: float(np.mean(np.abs(p - test_y) / test_y) * 100)
    p1, p2 = seas_naive(train, test), trend_seas(train, test)
    fut = trend_seas(y, horizon)
    fm = pd.date_range(s.index[-1] + pd.offsets.MonthBegin(1), periods=horizon, freq="MS")
    return dict(mape_naive=mape(p1), mape_model=mape(p2), test_months=[m.strftime("%Y-%m") for m in s.index[n - test:]],
                actual=list(test_y), pred_model=list(p2), pred_naive=list(p1),
                forecast_months=[m.strftime("%Y-%m") for m in fm], forecast=list(fut),
                history_months=[m.strftime("%Y-%m") for m in s.index], history=list(y))


# ------------------------------------------------------------------ จำลองคุ้มทุน / NPV
def npv_scenarios(capex, monthly_revenue_mature, gm_pct, opex_fixed_month, ramp_months=10, years=5, rate=0.10,
                  scen=None, rebate_pct=2.9, var_cost_pct=3.4):
    scen = scen or {"ดีที่สุด": 1.15, "ปกติ": 1.0, "แย่ที่สุด": 0.78}
    res = {}
    for name, k in scen.items():
        flows = [-capex]
        cum = -capex
        pay = None
        for m in range(1, years * 12 + 1):
            ramp = min(1.0, .35 + .65 * m / ramp_months)
            rev = monthly_revenue_mature * k * ramp * (1 + .03) ** ((m - 1) // 12)
            profit = rev * (gm_pct + rebate_pct - var_cost_pct) / 100 - opex_fixed_month * (1.03 ** ((m - 1) // 12))
            flows.append(profit)
            cum += profit
            if pay is None and cum >= 0:
                pay = m
        mr = (1 + rate) ** (1 / 12) - 1
        npv = sum(cf / (1 + mr) ** i for i, cf in enumerate(flows))
        roi = sum(flows[1:]) / capex
        res[name] = dict(npv=npv, roi_pct=roi * 100, payback_months=pay, total_profit=sum(flows[1:]))
    return res


def breakeven_revenue(gm_pct, opex_fixed_month, rebate_pct=2.9, var_cost_pct=3.4):
    cm = (gm_pct + rebate_pct - var_cost_pct) / 100
    return opex_fixed_month / cm


def brand_decide(b):
    med_m = b["กำไรส่วนเกิน%"].median()
    out, why = [], []
    for k, r in b.iterrows():
        if r.BCG == "ดาวเด่น" and r["กำไรส่วนเกิน%"] >= med_m:
            out.append("ลงทุนเพิ่ม"); why.append("ส่วนแบ่งสูง โตเร็ว และกำไรส่วนเกินสูงกว่ากลาง")
        elif r.BCG == "เครื่องหมายคำถาม" and r["กำไรส่วนเกิน%"] >= med_m:
            out.append("ลงทุนเพิ่ม"); why.append("ยังเล็กแต่โตเร็วและกำไรดี ควรเพิ่มรุ่นและพื้นที่โชว์")
        elif r.BCG == "ดาวเด่น":
            out.append("ปรับปรุง"); why.append("ขายดีและโตเร็วแต่กำไรส่วนเกินต่ำ ควรต่อรองราคาซื้อ/เงินสนับสนุน")
        elif r.BCG == "วัวเงินสด" and r["คะแนนรวม"] >= 40:
            out.append("รักษาไว้"); why.append("ฐานยอดขายใหญ่ โตช้า รักษาส่วนแบ่งและเก็บกระแสเงินสด")
        elif r.BCG == "วัวเงินสด":
            out.append("ปรับปรุง"); why.append("ยอดใหญ่แต่ปัญหาคืนสินค้า/เคลมสูง กดคะแนน ควรแก้คุณภาพบริการก่อน")
        elif r.BCG == "ภาระ" and r["คะแนนรวม"] >= 55:
            out.append("ปรับปรุง"); why.append("ยอดหดแต่กำไรและสต็อกดี ควรเติมรุ่นใหม่แทนการลดทันที")
        elif r["โตเทียบปีก่อน%"] < 0 or r["คะแนนรวม"] < 40:
            out.append("ลด/ปิด"); why.append("ส่วนแบ่งต่ำและยอดหด ควรลดรุ่นและสต็อก")
        else:
            out.append("รักษาไว้"); why.append("ผลงานปานกลาง")
    b = b.copy(); b["การตัดสินใจ"] = out; b["เหตุผล"] = why
    return b
