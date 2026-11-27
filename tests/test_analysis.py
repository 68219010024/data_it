"""ทดสอบการคำนวณ (ไม่ต้องมี streamlit):  python -m pytest tests/test_analysis.py -q

ครอบคลุม: ไม่ลบแถว, ตัวเลขทุกหน้าตรงกัน, งบกำไรขาดทุนบวกกันได้, กติกา 4 กลุ่ม, เครื่องคำนวณ, NPV, และเทียบคำตอบจริง (ถ้ามี)
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core import analysis as A, live as L  # noqa: E402
from core.data import apply_filters, load_all  # noqa: E402

ALL = dict(brands=[], regions=[], types=[], channels=[], period="ltm")


@pytest.fixture(scope="module")
def D():
    return load_all()


def test_no_rows_deleted(D):
    assert len(D["fact_all"]) == D["quality"]["rows_raw"]
    assert int((D["fact_all"]["use"] == 0).sum()) == D["quality"]["duplicates"]


def test_raw_columns_kept(D):
    for c in ["units_raw", "net_price_raw", "revenue_raw", "cogs_raw", "brand_raw"]:
        assert c in D["fact_all"].columns


def test_reconciliation_all_pass(D):
    r = L.reconciliation(D)
    assert (r["ผล"] == "▲ ผ่าน").all(), r


def test_kpi_matches_scorecard(D):
    k = L.kpis(D, ALL)
    assert abs(k["revenue"] - D["bs"]["รายได้"].sum()) < 1
    assert abs(k["revenue"] - D["F1"]["overview"]["revenue"]) < 1
    assert abs(k["net_profit"] - D["F1"]["overview"]["net_profit"]) < 1


def test_filters_partition(D):
    """ผลรวมของทุกภูมิภาค = ยอดรวม (ตัวกรองไม่ทำให้ยอดหายหรือซ้ำ)"""
    tot = L.kpis(D, ALL)["revenue"]
    parts = sum(L.kpis(D, dict(ALL, regions=[r]))["revenue"] for r in D["branch"]["region"].unique())
    assert abs(tot - parts) < 1
    by_ch = sum(L.kpis(D, dict(ALL, channels=[c]))["revenue"] for c in ["หน้าร้าน", "ออนไลน์", "ลูกค้าองค์กร"])
    assert abs(tot - by_ch) < 1


def test_pl_identity(D):
    items, rev = L.pl_items(D, ALL)
    assert abs(sum(v for _, v in items[:-1]) - items[-1][1]) < 0.01


def test_default_weights_reproduce_groups(D):
    s = L.rescore(D)
    assert (s["กลุ่มใหม่"] == s["การตัดสินใจ"]).all()
    assert L.group_counts(s) == D["bs"]["การตัดสินใจ"].value_counts().reindex(["ลงทุนเพิ่ม", "รักษาไว้", "ปรับปรุง", "ลด/ปิด"]).fillna(0).astype(int).to_dict()


def test_decide_rules_order():
    assert L.decide_one(70, 5, 4, False) == "ลงทุนเพิ่ม"
    assert L.decide_one(30, 0, 0.5, False) == "ลด/ปิด"
    assert L.decide_one(55, 20, 1.0, False) == "ปรับปรุง"     # โตแต่กำไรบาง
    assert L.decide_one(50, 2, 3, False) == "รักษาไว้"
    assert L.decide_one(40, 2, 3, False) == "ปรับปรุง"


def test_stability_range(D):
    st = L.stability(D, n=50)
    assert st.between(0, 100).all() and len(st) == 35


def test_unit_profit_example():
    u = L.unit_profit(24000, 8, 88, 25, 2.5)
    assert round(u["profit"]) == 1156 and round(u["pct"], 1) == 5.2
    assert round(L.extra_volume_needed(24000, 8, 88, 25, 2.5)) == 26
    assert L.extra_volume_needed(10000, 20, 88, 25, 0) is None   # ขาดทุนอยู่แล้ว


def test_new_branch_matches_analysis(D):
    nb = D["R"]["nb"]
    for name in L.SCEN:
        a = L.new_branch(nb, name)
        b = nb["scen"][name]
        assert abs(a["npv"] - b["npv"]) < 1 and a["payback"] == b["payback_months"]


def test_brand_shares_sum_100(D):
    assert abs(L.brand_view(D, ALL)["ส่วนแบ่ง%"].sum() - 100) < 1e-6


def test_forecast_beats_naive(D):
    fc = A.forecast_total(D)
    assert fc["mape_model"] < fc["mape_naive"] and len(fc["forecast"]) == 6


def test_filter_empty_is_safe(D):
    df = apply_filters(D["fact"], dict(ALL, brands=["ไม่มีแบรนด์นี้"]))
    assert df.empty
    k = L.kpis(D, dict(ALL, brands=["ไม่มีแบรนด์นี้"]))
    assert k["rows"] == 0


def test_content_complete(D):
    C = D["C"]
    assert len(C["nav"]) == 21 and len(C["pages"]) == 21
    for k, c in C["cards"].items():
        assert c["title"] and c["short"], k
    assert all(len(v) == 3 for v in C["highlights"].values())


def test_against_answer_key(D):
    """ข้อมูลสะอาดใกล้ 'คำตอบจริง' ที่ตัวสร้างข้อมูลเก็บไว้ (ไม่เกิน 1%) -- ข้ามถ้าไม่มีโฟลเดอร์ data_raw"""
    p = ROOT.parent / "data_raw" / "fact_sales_truth.csv.gz"
    if not p.exists():
        pytest.skip("ไม่มีไฟล์คำตอบจริง (อยู่นอกโฟลเดอร์เว็บ)")
    t = pd.read_csv(p)
    c = D["fact"]
    assert len(t) == len(c)
    assert abs(c["revenue"].sum() / t["revenue"].sum() - 1) < 0.01
    r = (c.groupby("brand")["revenue"].sum() / t.groupby("brand")["revenue"].sum() - 1).abs()
    assert (r < 0.01).all(), r


# ---------------------------------------------------------------- หน้าเทียบคู่แข่ง (rivals.json)
def test_rivals_data_and_overlap(D):
    from core import rivals as RVL
    RV = json.load(open(ROOT / "data" / "rivals.json", encoding="utf-8"))
    assert {c["id"] for c in RV["companies"]} >= {"jib", "banana", "itcity", "advice"}
    for c in RV["companies"]:
        assert c["src"], f"{c['id']} ต้องมีที่มา"
    jb = RV["jib_branches"]
    assert len(jb) <= RV["jib_total_stated"]
    assert all(r["province"] in RV["prov"] for r in jb)
    assert len({r["province"] for r in jb}) == 77
    ov = RVL.overlap(D)
    assert len(ov) == 35 and ov["jib"].notna().all()
    rt = RVL.region_table(D)
    assert rt["สาขาตัวอย่าง (จำลอง)"].sum() == 35 and rt["สาขา JIB (ตามรายชื่อ)"].sum() == len(RV["jib_branches"])
    sim = RVL.chain_sim(D)
    assert list(sim.index) == ["JIB", "Banana IT", "IT City", "Advice", "Jaymart"] and (sim["n_branches"] == 7).all()
    assert abs(sim["revenue"].sum() - L.kpis(D, dict(brands=[], channels=[], regions=[], types=[], chains=[], period="ltm"))["revenue"]) < 1
    ct = RVL.company_table(RV, sim)
    assert len(ct) == len(RV["companies"]) + 5 and (ct["ที่มาข้อมูล"] == "ข้อมูลจำลอง").sum() == 5
    jib = next(c for c in RV["companies"] if c["id"] == "jib")        # JIB ไม่เปิดงบ -> จำลองประมาณการและต้องติดธง
    assert jib["simulated"] and jib["sim_note"] and jib["revenue_mb"] > 0 and jib["est_range_mb"][0] < jib["revenue_mb"] < jib["est_range_mb"][1]
    assert ct.loc[ct["ร้าน"] == "JIB", "ที่มาข้อมูล"].iloc[0] == "ข้อมูลจำลอง (ประมาณการ)"


def test_rivals_brand_tables():
    RV = json.load(open(ROOT / "data" / "rivals.json", encoding="utf-8"))
    names = {c["name"] for c in RV["companies"]}
    assert {p["store"] for p in RV["presence"]} <= names | {"JIB"}
    assert all(p["status"] in ("ดัน", "วางขาย", "ไม่พบข้อมูล") for p in RV["presence"])
    assert all(p["src"] for p in RV["presence"] if p["status"] != "ไม่พบข้อมูล"), "ค่าจริงทุกช่องต้องมีที่มา"
    for s, v in RV["brand_sim"].items():
        assert abs(sum(v["share"].values()) - 100) < 1.0 and v["best"] == v["rank"][0] and v["worst"] == v["rank"][-1]
    assert RV["brand_sim"]["JIB"]["best"] == "ASUS" and RV["brand_sim"]["JIB"]["worst"] == "HP"


def test_login_gate(monkeypatch):
    """หน้าล็อกอิน: บัญชีทดลองผ่าน รหัสผิดไม่ผ่าน ยังไม่ล็อกอินต้องหยุดไม่ให้เห็นเมนู"""
    try:
        import streamlit as st
    except ImportError:                       # เครื่องที่ไม่มี streamlit: ใช้ stub ในโฟลเดอร์ tests
        sys.path.insert(0, str(ROOT / "tests" / "stubs"))
        import streamlit as st
    if not hasattr(st, "SUBMIT"):
        pytest.skip("ทดสอบนี้ใช้ stub ของ streamlit (มี streamlit จริงให้ใช้ tests/test_app.py)")
    from core import auth
    monkeypatch.delenv("APP_USER", raising=False); monkeypatch.delenv("APP_PASS", raising=False); monkeypatch.delenv("APP_LOGIN", raising=False)
    assert auth.check("demo@it5.co.th", "demo1234") and auth.check(" DEMO@it5.co.th ", "demo1234")
    assert not auth.check("demo@it5.co.th", "wrong") and not auth.check("x@y.z", "demo1234") and not auth.check("", "")
    monkeypatch.setenv("APP_USER", "me@x.th"); monkeypatch.setenv("APP_PASS", "pw!")
    assert auth.check("me@x.th", "pw!") and not auth.check("demo@it5.co.th", "demo1234")
    monkeypatch.delenv("APP_USER"); monkeypatch.delenv("APP_PASS")
    st.session_state.clear()
    st.SUBMIT["v"] = False
    with pytest.raises(st.StopException):
        auth.gate()                                   # ยังไม่ล็อกอิน -> หยุด
    st.SUBMIT["v"] = True
    st.session_state["lg_email"], st.session_state["lg_pass"] = "demo@it5.co.th", "bad"
    with pytest.raises(st.StopException):
        auth.gate()
    assert not st.session_state.get("auth")           # รหัสผิดไม่ผ่าน
    st.session_state["lg_pass"] = "demo1234"
    with pytest.raises(st.StopException):
        auth.gate()                                   # ผ่านแล้วสั่ง rerun (stub หยุดรอบนี้)
    assert st.session_state.get("auth") and st.session_state.get("reveal")
    st.SUBMIT["v"] = False
    auth.gate()                                       # ล็อกอินแล้ว ผ่านต่อได้ และเล่นแอนิเมชันครั้งเดียว
    assert not st.session_state.get("reveal")
    auth.logout(); assert not auth.is_authed()
    monkeypatch.setenv("APP_LOGIN", "0"); assert auth.is_authed()
    st.SUBMIT["v"] = False


def test_rivals_gap_fill():
    """ช่องที่ไม่มีข้อมูลจริงต้องถูกเติมด้วยข้อมูลจำลอง และติดป้ายจำลองทุกแถว"""
    import json
    from pathlib import Path
    RV = json.loads((Path(__file__).resolve().parents[1] / "data" / "rivals.json").read_text(encoding="utf-8"))
    assert all(p["status"] != "ไม่พบข้อมูล" for p in RV["presence_fill"])
    assert all(p["simulated"] == ("จำลอง" in p["status"]) for p in RV["presence_fill"])
    tot = {}
    for b in RV["branch_sim"]:
        tot[b["store"]] = tot.get(b["store"], 0) + b["n"]
    for c in RV["companies"]:
        if c["short"] != "JIB":
            assert tot[c["short"]] == c["branches"]
        assert c["revenue_mb"] and c["gross_profit_mb"] and c["net_profit_mb"] is not None
    assert len(RV["price_sim"]) == 30
    for k, v in RV["marketing_fill"].items():
        if k != "ด้าน":
            assert "ไม่พบข้อมูล" not in v
            assert all(("(จำลอง)" in t) == m for t, m in zip(v, RV["marketing_simmask"][k]))


def test_stats_lite_matches_scipy():
    """สูตรสำรองเมื่อไม่มี scipy ต้องให้ค่าสถิติเท่า scipy และค่า p ใกล้เคียง"""
    import numpy as np
    from core import stats_lite as L
    try:
        from scipy import stats as S
    except ImportError:
        return
    rng = np.random.default_rng(1)
    a, b, c = rng.normal(size=35), rng.normal(size=35), rng.normal(.5, 1, 30)
    for f, args in [("spearmanr", (a, b)), ("kruskal", (a, b, c)), ("wilcoxon", (a, b))]:
        x, y = getattr(S, f)(*args), getattr(L, f)(*args)
        assert abs(x.statistic - y.statistic) < 1e-6 and abs(x.pvalue - y.pvalue) < .02
