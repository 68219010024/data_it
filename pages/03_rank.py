"""หน้า 3 จัดอันดับ: ตั้งเกณฑ์เองว่าอะไรคือ 'ขายไม่ดี' แล้วดูว่าใครอยู่ท้ายตาราง"""
import numpy as np
import pandas as pd
import streamlit as st

from core import rv_ui

from core import charts as ch, live as L, ui
from core.config import COLORS as C, DEC_SHAPES

D = ui.intro("rank")
f = ui.filters(note="ยอดขาย/โต/กำไรขั้นต้น เปลี่ยนตามแบรนด์และช่องทาง ส่วนกำไรสุทธิและค่าเช่าเป็นของทั้งสาขา")
bv = L.branch_view(D, f)
if bv["ยอดขาย"].fillna(0).sum() == 0:
    ui.empty()
    st.stop()

METRICS = {"กำไรสุทธิ%": ("กำไรสุทธิ % (ทั้งสาขา)", -6.0, 10.0, 1.0, 0.5, "%"), "โต%": ("โตเทียบปีก่อน %", -30.0, 60.0, 0.0, 1.0, "%"),
           "กำไรขั้นต้น%": ("กำไรขั้นต้น %", 0.0, 25.0, 9.0, 0.5, "%"), "ยอดขาย": ("ยอดขาย (ล้านบาท)", 0.0, 400.0, 60.0, 5.0, " ล้าน")}
c = st.columns([2, 3, 2])
m = c[0].selectbox("จัดอันดับด้วย", list(METRICS), key="rank_metric", format_func=lambda k: METRICS[k][0])
lab, lo, hi, dv, step, unit = METRICS[m]
if not (lo <= float(st.session_state.get("rank_thr", dv)) <= hi) or st.session_state.get("_rank_m") != m:
    st.session_state["rank_thr"] = dv
st.session_state["_rank_m"] = m
thr = c[1].slider(f"เกณฑ์ 'ขายไม่ดี': ต่ำกว่าเท่านี้", lo, hi, step=step, key="rank_thr")
show_n = c[2].radio("แสดง", [10, 35], horizontal=True, format_func=lambda n: "10 อันดับ" if n == 10 else "ทั้ง 35 สาขา", key="rank_n")
val = bv[m] / (1e6 if m == "ยอดขาย" else 1)
bv = bv.assign(ค่า=val).sort_values("ค่า", ascending=False)
bad = bv[bv["ค่า"] < thr]
st.markdown(f"**ต่ำกว่าเกณฑ์ {thr:g}{unit}: {len(bad)} สาขา** " + (" · ".join(f"{r['ชื่อ']} ({r['ค่า']:,.1f}{unit})" for _, r in bad.tail(8).iterrows()) if len(bad) else "ไม่มี"))

with ui.safe_section("ตารางจัดอันดับ"):
    ui.card_head(D, "r_tbl", title=f"ตารางจัดอันดับตาม{lab}")
    tb = bv.head(show_n) if show_n == 10 else bv
    out = pd.DataFrame({"อันดับ": range(1, len(tb) + 1), "สาขา": tb["ชื่อ"], "ภูมิภาค": tb["ภูมิภาค"], "ประเภท": tb["ประเภท"],
                        "ยอดขาย (ล้านบาท)": (tb["ยอดขาย"] / 1e6).round(1), "โต %": tb["โต%"].round(1), "กำไรขั้นต้น %": tb["กำไรขั้นต้น%"].round(1),
                        "กำไรสุทธิ %": tb["กำไรสุทธิ%"].round(1), "การตัดสินใจ": [f"{DEC_SHAPES.get(d, '')} {d}" for d in tb["การตัดสินใจ"]],
                        "สถานะ": np.where(tb["ค่า"] < thr, "◆ ต่ำกว่าเกณฑ์", "")})
    ui.table(out, height=min(38 * (len(out) + 1), 520))
    ui.explain_key(D, "r_tbl", short=f"เรียงตาม{lab} สูงสุดคือ {bv.iloc[0]['ชื่อ']} ({bv.iloc[0]['ค่า']:,.1f}{unit}) ต่ำสุดคือ {bv.iloc[-1]['ชื่อ']} ({bv.iloc[-1]['ค่า']:,.1f}{unit})")
a, b = st.columns(2)
with a, ui.safe_section("ยอดขาย 10 อันดับ"):
    ui.card_head(D, "r_top")
    top = bv.sort_values("ยอดขาย", ascending=False).head(10)
    ch.show(ch.hbar(top["ชื่อ"], top["ยอดขาย"] / 1e6, " ล้าน", colors=ch.dec_colors(top["การตัดสินใจ"]), fmt="{:,.0f}"))
    ui.explain_key(D, "r_top")
with b, ui.safe_section("กำไรสุทธิต่ำสุด"):
    ui.card_head(D, "r_bot")
    bot = bv.sort_values("กำไรสุทธิ%").head(10)
    ch.show(ch.hbar(bot["ชื่อ"], bot["กำไรสุทธิ%"], "%", colors=[C["bad"] if v < 0 else "#E8710A" for v in bot["กำไรสุทธิ%"]], ref=thr if m == "กำไรสุทธิ%" else None))
    ui.explain_key(D, "r_bot")
ui.dec_legend()
rv_ui.block(D, "rank")
ui.footer()
