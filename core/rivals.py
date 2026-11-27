"""ข้อมูลและการคำนวณของหน้า 21 เทียบคู่แข่ง (JIB, Banana IT, IT City, Advice, Jaymart)

ภาพรวมบริษัทของทั้ง 5 ร้านมาจาก data/rivals.json (ค่าจริงจากแหล่งสาธารณะ มี url และปีของข้อมูล) ส่วนผลรายสาขาคำนวณสดจากข้อมูลจำลอง (ร้านละ 7 สาขา)
"""
from __future__ import annotations

import numpy as np
import pandas as pd

KEY = "rival"


def extend_content(C: dict) -> None:
    """เติมชื่อหน้า/คำถาม/แท็บของหน้านี้ลงใน content.json ตอนโหลด (ไม่แก้ไฟล์ออกแบบที่อนุมัติ) เรียกซ้ำได้"""
    if not any(r[0] == KEY for r in C["nav"]):
        C["nav"].append([KEY, "เทียบ 5 ร้าน", "เทียบ 5 ร้านใหญ่", "ขนาด กำไร การตลาด และที่ตั้งสาขาของ JIB, Banana IT, IT City, Advice, Jaymart"])
    if not any(t[0] == "rv" for t in C["pages"]["brand"]["tabs"]):
        C["pages"]["brand"]["tabs"].append(["rv", "แบรนด์ในร้านใหญ่"])
    C["pages"][KEY] = dict(ask="ร้านไอทีรายใหญ่ 5 เจ้าต่างกันตรงไหน ใครใหญ่ ใครกำไรดี ใครแข่งด้วยอะไร และควรสู้หรือเลี่ยงเจ้าไหน",
                           answer="", tabs=[["perf", "ขนาดและผลงาน"], ["mkt", "เทียบการตลาด"], ["where", "สาขาอยู่ที่ไหน"], ["brand", "แบรนด์ของแต่ละร้าน"], ["act", "ควรทำอะไร"]], tables=[], subs={}, top=[])


def chain_sim(D) -> pd.DataFrame:
    """ผลของสาขาตัวอย่างจำลองแยกตามร้าน (ร้านละ 7 สาขา) 12 เดือนล่าสุด  หน่วยบาท (ข้อมูลจำลอง ไม่ใช่ยอดจริงของบริษัท)"""
    from . import live as L
    from .config import CHAINS
    rows = []
    for c in CHAINS:
        k = L.kpis(D, dict(brands=[], channels=[], regions=[], types=[], chains=[c], period="ltm"))
        k["ร้าน"] = c
        rows.append(k)
    return pd.DataFrame(rows).set_index("ร้าน")


def company_table(RV: dict, sim: pd.DataFrame) -> pd.DataFrame:
    """ตารางขนาด/กำไรของทั้ง 5 ร้าน: แถวค่าจริงของบริษัท (ล้านบาท) แล้วตามด้วยแถวสาขาตัวอย่างจำลองของแต่ละร้าน"""
    rows = []
    for c in RV["companies"]:
        rev, npf = c["revenue_mb"], c["net_profit_mb"]
        rows.append({"ร้าน": c["name"], "ที่มาข้อมูล": ("ข้อมูลจำลอง (ประมาณการ)" if c.get("simulated") else "ค่าจริง"), "ปีข้อมูล": c["year"], "รายได้": rev, "โต": c["growth_pct"], "กำไรสุทธิ": npf,
                     "กำไรสุทธิ_pct": (npf / rev * 100 if rev and npf is not None else np.nan),
                     "กำไรขั้นต้น_pct": (c["gross_profit_mb"] / rev * 100 if rev and c.get("gross_profit_mb") else c.get("gm_pct", np.nan)),
                     "สาขา": c["branches"], "รายได้ต่อสาขา": (rev / c["branches"] if rev and c["branches"] else np.nan), "หมายเหตุ": c["scope"]})
    for name, r in sim.iterrows():
        rows.append({"ร้าน": f"{name} (สาขาตัวอย่างจำลอง)", "ที่มาข้อมูล": "ข้อมูลจำลอง", "ปีข้อมูล": "12 เดือนล่าสุด", "รายได้": r["revenue"] / 1e6, "โต": r["growth_pct"],
                     "กำไรสุทธิ": r["net_profit"] / 1e6, "กำไรสุทธิ_pct": r["npm_pct"], "กำไรขั้นต้น_pct": r["gm_pct"], "สาขา": r["n_branches"],
                     "รายได้ต่อสาขา": r["revenue"] / 1e6 / r["n_branches"], "หมายเหตุ": "จำลอง 7 สาขาตัวอย่าง ไม่ใช่ยอดจริงของบริษัท"})
    return pd.DataFrame(rows)


def jib_by_province(RV: dict) -> pd.DataFrame:
    df = pd.DataFrame(RV["jib_branches"])
    g = df.groupby(["province", "region"]).size().rename("jib").reset_index()
    g["lat"] = g["province"].map(lambda p: RV["prov"][p]["lat"])
    g["lon"] = g["province"].map(lambda p: RV["prov"][p]["lon"])
    return g


def prov_all(RV: dict) -> pd.DataFrame:
    """จำนวนสาขาของทั้ง 5 ร้านต่อจังหวัด: JIB = ค่าจริงจากรายชื่อ, อีก 4 ร้าน = จำลอง (กระจายจากจำนวนรวมที่บริษัทแจ้ง)"""
    j = jib_by_province(RV).rename(columns={"jib": "n"}).assign(store="JIB", simulated=False)[["store", "province", "region", "n", "simulated"]]
    o = pd.DataFrame(RV.get("branch_sim", []))
    if len(o):
        o = o.assign(simulated=True)[["store", "province", "region", "n", "simulated"]]
    out = pd.concat([j, o], ignore_index=True)
    out["lat"] = out["province"].map(lambda p: RV["prov"].get(p, {}).get("lat", np.nan))
    out["lon"] = out["province"].map(lambda p: RV["prov"].get(p, {}).get("lon", np.nan))
    return out


def overlap(D) -> pd.DataFrame:
    """สาขาตัวอย่างแต่ละแห่ง: จำนวนสาขา JIB (ค่าจริง) และสาขาร้านใหญ่อื่นทั้งหมด (JIB จริง + อีก 3 ร้านจำลอง ไม่นับร้านตัวเอง) ในจังหวัดเดียวกัน"""
    jb = jib_by_province(D["RV"]).set_index("province")["jib"]
    br = D["branch"].merge(D["bs"][["branch_id", "รายได้", "กำไรสุทธิ%", "การตัดสินใจ"]], on="branch_id")
    br["jib"] = br["province"].map(jb).fillna(0).astype(int)
    pa = prov_all(D["RV"]).pivot_table(index="province", columns="store", values="n", aggfunc="sum").fillna(0)
    def _others(r):
        if r["province"] not in pa.index:
            return 0
        row = pa.loc[r["province"]]
        return int(row.drop(labels=[r.get("chain")], errors="ignore").sum())
    br["rivals"] = br.apply(_others, axis=1)
    return br


def presence(RV: dict) -> pd.DataFrame:
    """แบรนด์ที่แต่ละร้านวางขาย: ใช้ค่าจริงเมื่อมีหลักฐาน ช่องที่ไม่พบ = จำลอง (presence_fill)"""
    return pd.DataFrame(RV.get("presence_fill") or RV["presence"])


def marketing(RV: dict) -> tuple[dict, dict]:
    """ตารางการตลาดที่เติมช่องว่างแล้ว + ตัวบอกว่าช่องไหนจำลอง"""
    mk = RV.get("marketing_fill") or RV["marketing"]
    mask = RV.get("marketing_simmask") or {k: [False] * len(mk["ด้าน"]) for k in mk if k != "ด้าน"}
    return mk, mask


def price_table(RV: dict) -> pd.DataFrame:
    """ราคาจำลองของ 30 รุ่นยอดนิยมในแต่ละร้าน (ไม่มีข้อมูลราคาจริงรายรุ่น)"""
    return pd.DataFrame(RV.get("price_sim", []))


def chain_brand_share(D) -> pd.DataFrame:
    """ส่วนแบ่งยอดขายรายแบรนด์ของสาขาตัวอย่างแต่ละร้าน (%) จากข้อมูลจำลอง 12 เดือนล่าสุด"""
    fa = D["fact"]
    m = fa["month"].max()
    last = fa[pd.to_datetime(fa["month"]) > pd.to_datetime(m) - pd.DateOffset(months=12)]
    g = last.groupby(["chain", "brand"])["revenue"].sum().unstack(0).fillna(0)
    return (g / g.sum() * 100).round(1)


def region_table(D) -> pd.DataFrame:
    jb = jib_by_province(D["RV"])
    regs = list(dict.fromkeys(D["branch"]["region"].tolist()))
    out = pd.DataFrame({"ภูมิภาค": regs})
    out["สาขาตัวอย่าง (จำลอง)"] = out["ภูมิภาค"].map(D["branch"].groupby("region").size()).fillna(0).astype(int)
    out["สาขา JIB (ตามรายชื่อ)"] = out["ภูมิภาค"].map(jb.groupby("region")["jib"].sum()).fillna(0).astype(int)
    out["จังหวัดที่ JIB มีสาขา"] = out["ภูมิภาค"].map(jb.groupby("region").size()).fillna(0).astype(int)
    out["JIB ต่อ 1 สาขาตัวอย่าง"] = (out["สาขา JIB (ตามรายชื่อ)"] / out["สาขาตัวอย่าง (จำลอง)"].replace(0, np.nan)).round(1)
    return out
