"""โหลดข้อมูลทั้งหมด (ไม่มี streamlit ในไฟล์นี้ จึงทดสอบได้ด้วย pytest)

load_all() คืน dict ชื่อตาราง -> DataFrame / dict
หน้าเว็บเรียกผ่าน core.ui.get_data() ซึ่งเก็บแคชไว้ (โหลดครั้งเดียวต่อการเปิดเซิร์ฟเวอร์)

ตารางหลัก
- fact      รายการขายรายเดือน-สาขา-รุ่น-ช่องทาง (ข้อมูลสะอาด เฉพาะแถวที่ใช้ use==1)
- fact_all  ข้อมูลสะอาดทุกแถว รวมแถวซ้ำที่ติดธงไว้ (ใช้ในหน้าคุณภาพข้อมูล)
- fin       งบการเงินรายเดือน-สาขา   - inv สต็อกรายเดือน   - orders/items ใบเสร็จตัวอย่าง
- bs / bd   ตารางคะแนนสาขา / แบรนด์ (คำนวณโดย pipeline/compute_figures.py)
- R         ผลวิเคราะห์ที่คำนวณล่วงหน้า (pipeline/build_report.py) - C ข้อความทุกหน้า (content.json)
"""
from __future__ import annotations

import json

import pandas as pd

from . import rivals as _rivals
from .config import DATA, PERIODS

LTM_START, LTM_END = "2025-11-01", "2026-10-01"
PRE_START, PRE_END = "2024-11-01", "2025-10-01"

REQUIRED = {
    "fact_clean.csv.gz": ["month", "branch_id", "sku_id", "brand", "category", "channel", "units", "revenue", "cogs", "gross_profit", "use"],
    "finance_clean.csv": ["branch_id", "month", "revenue", "gross_profit", "net_profit", "op_cash_flow"],
    "dim_branch.csv": ["branch_id", "name", "region", "type", "lat", "lon", "chain"],
}


class DataError(Exception):
    """ข้อความภาษาไทยสำหรับแสดงบนเว็บเมื่อโหลดข้อมูลไม่ได้"""


def _read(name, **kw):
    p = DATA / name
    try:
        return pd.read_csv(p, low_memory=False, **kw)
    except FileNotFoundError as e:
        raise DataError(f"ไม่พบไฟล์ข้อมูล {name} ในโฟลเดอร์ data/ ให้รัน python tools/prepare_data.py ก่อน") from e
    except Exception as e:  # noqa: BLE001
        raise DataError(f"อ่านไฟล์ {name} ไม่สำเร็จ: {e}") from e


def _json(name):
    try:
        return json.load(open(DATA / name, encoding="utf-8"))
    except FileNotFoundError as e:
        raise DataError(f"ไม่พบไฟล์ {name} ในโฟลเดอร์ data/ ให้รัน python tools/prepare_data.py ก่อน") from e


def load_all() -> dict:
    D = {}
    for name, cols in REQUIRED.items():
        df = _read(name)
        miss = [c for c in cols if c not in df.columns]
        if miss:
            raise DataError(f"ไฟล์ {name} ไม่มีคอลัมน์ {', '.join(miss)}")
        D[name.split(".")[0]] = df
    D["fact_all"] = D.pop("fact_clean")
    D["fin"] = D.pop("finance_clean")
    D["branch"] = D.pop("dim_branch")
    br = D["branch"].set_index("branch_id")
    fa = D["fact_all"]
    fa["region"] = fa["branch_id"].map(br["region"])
    fa["btype"] = fa["branch_id"].map(br["type"])
    fa["chain"] = fa["branch_id"].map(br["chain"])
    D["fact"] = fa[fa["use"] == 1]
    fin = D["fin"]
    fin["region"] = fin["branch_id"].map(br["region"])
    fin["btype"] = fin["branch_id"].map(br["type"])
    fin["chain"] = fin["branch_id"].map(br["chain"])
    fin["name"] = fin["branch_id"].map(br["name"])
    for key, name in [("inv", "inventory.csv.gz"), ("svc", "service.csv.gz"), ("smp", "sku_month_price.csv.gz"),
                      ("orders", "orders.csv.gz"), ("items", "order_items.csv.gz"), ("cust", "customers.csv"),
                      ("cmp", "complaints.csv.gz"), ("sku", "dim_sku.csv"), ("capex", "branch_capex.csv"), ("fx", "fx_monthly.csv")]:
        D[key] = _read(name)
    D["bs"] = _read("branch_scorecard.csv")
    D["bd"] = _read("brand_scorecard.csv")
    D["quality"] = _json("data_quality_summary.json")
    D["R"] = _json("report.json")
    D["C"] = _json("content.json")
    D["F1"] = _json("figures.json")
    D["F2"] = _json("figures2.json")
    D["RV"] = _json("rivals.json")
    _rivals.extend_content(D["C"])
    return D


def period_range(period: str):
    return {"ltm": (LTM_START, LTM_END), "prev": (PRE_START, PRE_END)}.get(period, ("2000-01-01", "2100-01-01"))


def apply_filters(df: pd.DataFrame, f: dict, period=True, brand=True, channel=True) -> pd.DataFrame:
    """กรองตารางตามตัวกรองกลาง (ว่าง = ทั้งหมด) คอลัมน์ไหนไม่มีในตารางก็ข้ามไป"""
    m = pd.Series(True, index=df.index)
    if f.get("regions") and "region" in df:
        m &= df["region"].isin(f["regions"])
    if f.get("chains") and "chain" in df:
        m &= df["chain"].isin(f["chains"])
    if f.get("types") and "btype" in df:
        m &= df["btype"].isin(f["types"])
    if brand and f.get("brands") and "brand" in df:
        m &= df["brand"].isin(f["brands"])
    if channel and f.get("channels") and "channel" in df:
        m &= df["channel"].isin(f["channels"])
    if period and "month" in df:
        a, b = period_range(f.get("period", "ltm"))
        m &= (df["month"] >= a) & (df["month"] <= b)
    return df[m]


def filter_text(f: dict) -> str:
    parts = [PERIODS.get(f.get("period", "ltm"), "")]
    for k, lab in [("chains", "ร้าน"), ("brands", "แบรนด์"), ("regions", "ภูมิภาค"), ("types", "ประเภทสาขา"), ("channels", "ช่องทาง")]:
        if f.get(k):
            parts.append(f"{lab}: {', '.join(f[k])}")
    return " · ".join(p for p in parts if p) if len(parts) > 1 else parts[0] + " · ทุกร้าน ทุกแบรนด์ ทุกสาขา ทุกช่องทาง"


def data_asof(D) -> str:
    m = str(D["fact"]["month"].max())[:7]
    return f"ข้อมูลจำลองถึง {m}"
