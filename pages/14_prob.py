"""หน้า 14 ปัญหาและแนวทางแก้: ปัญหาลูกค้า ปัญหาผู้ประกอบการ (วิธีแก้ + ผู้รับผิดชอบ) และแผน 30-90-365 วัน"""
import pandas as pd
import streamlit as st

from core import rv_ui

from core import charts as ch, nav as NAV, ui
from core.config import COLORS as C

D = ui.intro("prob")
f = ui.filters(brand=False, channel=False, period=False, region=False)
tb = D["C"]["pages"]["prob"]["tables"]
SEV = {"สูง": "▼ สูง", "กลาง": "◆ กลาง", "ต่ำ": "▲ ต่ำ"}
GO = {"เคลม": "brand", "ผ่อน": "cust", "ราคาแพง": "price", "ขาดสต็อก": "price", "พนักงาน": "cust", "รอคิว": "time",
      "ส่วนลด": "price", "สต็อกค้าง": "price", "ค่าเช่า": "fin", "ค่าเงิน": "fin", "โปรผ่อน": "cust", "แย่งลูกค้า": "map", "เงินสด": "fin"}


def frame(t):
    df = pd.DataFrame(t["rows"], columns=t["head"]).drop(columns=["ดูกราฟ"])
    df["ปัญหา"] = df["ปัญหา"].str.replace("**", "", regex=False)
    df["ความรุนแรง"] = df["ความรุนแรง"].map(lambda s: SEV.get(s, s))
    return df


def goto(df, prefix):
    keys = []
    for p in df["ปัญหา"]:
        k = next((v for w, v in GO.items() if w in p), None)
        if k and k not in keys:
            keys.append(k)
    cols = st.columns(len(keys))
    for i, (c, k) in enumerate(zip(cols, keys)):
        with c, st.container(key=f"hlgo_{prefix}_{i}"):
            ui._link(NAV.path_of(k), f"ดูกราฟ: {NAV.BY_KEY[k][1][1]} →")


t = st.tabs([x[1] for x in D["C"]["pages"]["prob"]["tabs"]])
with t[0], ui.safe_section("ปัญหาลูกค้า"):
    ui.card_head(D, "pr_c")
    df = frame(tb[0])
    cmp_ = pd.Series(D["F2"]["complaints"]).sort_values(ascending=False)
    ch.show(ch.hbar(cmp_.index, cmp_.values, " ครั้ง", colors=[C["bad"] if v > 2000 else "#E8710A" if v > 1000 else C["primary"] for v in cmp_.values], fmt="{:,.0f}"))
    ui.table(df)
    goto(df, "c")
    ui.explain_key(D, "pr_c")
with t[1], ui.safe_section("ปัญหาผู้ประกอบการ"):
    ui.card_head(D, "pr_e")
    df = frame(tb[1])
    ui.table(df)
    goto(df, "e")
    ui.explain_key(D, "pr_e")
with t[2], ui.safe_section("แผนปฏิบัติ"):
    ui.card_head(D, "pr_p")
    cols = st.columns(3)
    for col, (tt, c_, items) in zip(cols, D["C"]["acts"]):
        body = "".join(f'<div class="it"><b>{ui.md(a)}</b><br><span style="font-size:.85rem;color:{C["muted"]}">ผู้รับผิดชอบ: {ui.md(b)} · ต้นทุน: {ui.md(cc)}</span>'
                       f'<br><span style="color:{C["good"]};font-weight:700;font-size:.9rem">ผลที่คาด: {ui.md(d)}</span></div>' for a, b, cc, d in items)
        col.markdown(f'<div class="dc-col" style="border-top:6px solid {c_}"><h3 style="margin:0;color:{c_}">{tt}</h3>{body}</div>', unsafe_allow_html=True)
    ui.explain_key(D, "pr_p")
    rows = [[tt, a, b, cc, d] for tt, _, items in D["C"]["acts"] for a, b, cc, d in items]
    ui.dl("ดาวน์โหลดแผนปฏิบัติ (CSV)", pd.DataFrame(rows, columns=["ช่วงเวลา", "สิ่งที่ทำ", "ผู้รับผิดชอบ", "ต้นทุน", "ผลที่คาด"]).to_csv(index=False).encode("utf-8-sig"),
                       "แผนปฏิบัติ_30_90_365.csv", "text/csv")
rv_ui.block(D, "prob")
ui.footer()
