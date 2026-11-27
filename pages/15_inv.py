"""หน้า 15 สาขาและแบรนด์ไหนน่าลงทุน: ปรับน้ำหนัก 5 ด้านแล้วดูว่ากลุ่ม 4 กลุ่มเปลี่ยนไหม"""
import pandas as pd
import streamlit as st

from core import rv_ui

from core import charts as ch, live as L, ui
from core.config import COLORS as C, DEC_COLORS, DEC_SHAPES, GROUPS4

D = ui.intro("inv")
f = ui.filters(brand=False, channel=False, period=False, region=False)


def reset_w():
    for i, v in enumerate(L.DEFAULT_W):
        st.session_state[f"w{i}"] = v


t = st.tabs([x[1] for x in D["C"]["pages"]["inv"]["tabs"]])
with t[0], ui.safe_section("สาขา"):
    st.markdown("**ปรับน้ำหนักของแต่ละด้าน** (รวมเท่าไรก็ได้ ระบบแปลงเป็นสัดส่วนให้)")
    for i, v in enumerate(L.DEFAULT_W):
        st.session_state.setdefault(f"w{i}", v)
    c = st.columns(6)
    w = [c[i].slider(lab, 0, 50, step=5, key=f"w{i}") for i, lab in enumerate(L.W_LABELS)]
    with c[5]:
        ui.btn("คืนค่าเริ่มต้น", on_click=reset_w, key="reset_w")
    ws = sum(w) or 1
    st.caption(f"สัดส่วนจริง: {' / '.join(f'{x / ws * 100:.0f}' for x in w)}% ({' / '.join(L.W_LABELS)})")
    s = L.rescore(D, w)
    stab = ui.calc("stability", tuple(w))
    s["ความมั่นใจ%"] = stab.reindex(s.index)
    cnt = L.group_counts(s)
    base = L.group_counts(L.rescore(D), "กลุ่มใหม่")
    k = st.columns(4)
    for col, g in zip(k, GROUPS4):
        with col:
            diff = cnt[g] - base[g]
            ui.kpi(f"{DEC_SHAPES[g]} {g}", f"{cnt[g]} สาขา", "เท่าเกณฑ์เดิม" if diff == 0 else f"{diff:+d} จากน้ำหนักเริ่มต้น", "calc", DEC_COLORS[g])
    cols = st.columns(4)
    for col, g in zip(cols, GROUPS4):
        sub = s[s["กลุ่มใหม่"] == g]
        items = "".join(f'<div style="display:flex;justify-content:space-between;border-top:1px solid #EEF0F3;padding:3px 0"><span>{n}</span><span style="color:{C["muted"]}">{sc:.1f} · มั่นใจ {st_:.0f}%</span></div>'
                        for n, sc, st_ in zip(sub["ชื่อ"], sub["คะแนนใหม่"], sub["ความมั่นใจ%"]))
        col.markdown(f'<div class="dc-col" style="border-top:6px solid {DEC_COLORS[g]}"><b style="color:{DEC_COLORS[g]}">{DEC_SHAPES[g]} {g} ({len(sub)})</b>{items}</div>', unsafe_allow_html=True)
    changed = s[s["กลุ่มใหม่"] != s["การตัดสินใจ"]]
    if len(changed):
        st.warning("สาขาที่เปลี่ยนกลุ่มเมื่อปรับน้ำหนัก: " + ", ".join(f"{r['ชื่อ']} ({r['การตัดสินใจ']} → {r['กลุ่มใหม่']})" for _, r in changed.iterrows()))
    else:
        st.success("ทุกสาขาอยู่กลุ่มเดิม ผลการจัดกลุ่มไม่ไวต่อน้ำหนักชุดนี้")
    ui.card_head(D, "iv_st")
    lo = s.sort_values("ความมั่นใจ%").head(10)
    ch.show(ch.hbar(lo["ชื่อ"], lo["ความมั่นใจ%"], "%", colors=ch.dec_colors(lo["กลุ่มใหม่"]), ref=75, fmt="{:.0f}"))
    ui.explain_key(D, "iv_st", short=f"{int((s['ความมั่นใจ%'] >= 75).sum())} จาก 35 สาขาอยู่กลุ่มเดิมอย่างน้อย 75% ของการสุ่ม · ไม่แน่นอนสุด: {', '.join(lo['ชื่อ'].head(3))}",
                   method="สุ่มน้ำหนัก 400 ชุดจากการแจกแจง Dirichlet(4) แล้วนับว่าสาขาอยู่กลุ่มเดิมกี่ %")
with t[1], ui.safe_section("แบรนด์"):
    ui.card_head(D, "iv_br")
    bd = D["bd"].sort_values("คะแนนรวม", ascending=False)
    ch.show(ch.hbar(bd["brand"], bd["คะแนนรวม"], "", colors=ch.dec_colors(bd["การตัดสินใจ"]), fmt="{:.1f}"))
    ui.table(pd.DataFrame({"แบรนด์": bd["brand"], "กลุ่มแบรนด์": bd["BCG"], "การตัดสินใจ": [f"{DEC_SHAPES[d]} {d}" for d in bd["การตัดสินใจ"]],
                           "คะแนน": bd["คะแนนรวม"].round(1), "กำไรส่วนเกิน %": bd["กำไรส่วนเกิน%"].round(1), "เหตุผล": bd["เหตุผล"]}))
    ui.explain_key(D, "iv_br")
with t[2], ui.safe_section("กติกา"):
    ui.card_head(D, "iv_rule")
    r = D["C"]["pages"]["inv"]["tables"][0]
    ui.table(pd.DataFrame(r["rows"], columns=r["head"]))
    st.markdown("**คะแนน 5 ด้าน (เปอร์เซ็นไทล์ 0-100 เทียบ 35 สาขา ด้านละ 2 ตัวชี้วัด)**")
    ui.table(pd.DataFrame([["ขนาดและการเติบโต", "ยอดขาย 12 เดือน + โตเทียบปีก่อน"], ["ทำกำไร", "กำไรสุทธิ % + GMROI"], ["เงินสด", "เงินสด % ของยอด + วันค้างสต็อก (ยิ่งน้อยยิ่งดี)"],
                           ["ลูกค้า", "ลูกค้าซื้อซ้ำ % + ข้อร้องเรียนต่อล้านบาท (ยิ่งน้อยยิ่งดี)"], ["ความเสี่ยง", "ค่าเช่า % (ยิ่งน้อยยิ่งดี) + พึ่งพาแบรนด์เดียว HHI (ยิ่งน้อยยิ่งดี)"]],
                          columns=["ด้าน", "ตัวชี้วัด"]))
    ui.explain_key(D, "iv_rule")
ui.dec_legend()
rv_ui.block(D, "inv")
ui.footer()
