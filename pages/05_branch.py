"""หน้า 5 เจาะลึกรายสาขา: เลือก 2 สาขามาเทียบเคียงกัน"""
import pandas as pd
import streamlit as st

from core import rv_ui

from core import charts as ch, live as L, ui
from core.config import BRANDS, COLORS as C
from core.data import apply_filters

D = ui.intro("branch")
f = ui.filters(note="ยอดขายรายเดือนและสัดส่วนแบรนด์เปลี่ยนตามแบรนด์/ช่องทาง ส่วนงบกำไรขาดทุนเป็นของทั้งสาขา")
br = D["branch"].set_index("branch_id")
bs = D["bs"].set_index("branch_id")
names = br["name"].to_dict()
mask = pd.Series(True, index=bs.index)
if f["regions"]:
    mask &= bs["ภูมิภาค"].isin(f["regions"])
if f["types"]:
    mask &= bs["ประเภท"].isin(f["types"])
sel = bs[mask]
order = (sel if len(sel) else bs).sort_values("รายได้", ascending=False).index.tolist()
if len(sel) == 0:
    st.caption("ไม่มีสาขาตรงกับภูมิภาค/ประเภทที่เลือก จึงแสดงให้เลือกได้ทุกสาขา")
for k_, d_ in [("brA", order[0]), ("brB", (sel if len(sel) else bs)["คะแนนรวม"].idxmax())]:
    if st.session_state.get(k_) not in order:
        st.session_state[k_] = d_
c = st.columns(2)
A = c[0].selectbox("สาขา A", order, format_func=names.get, key="brA")
B = c[1].selectbox("สาขา B", order, format_func=names.get, key="brB")
pick = [A, B] if A != B else [A]

with ui.safe_section("สรุปสาขา"):
    cols = st.columns(len(pick))
    for col, b in zip(cols, pick):
        r = bs.loc[b]
        with col:
            st.markdown(f'<div class="dc-card"><div style="display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap"><h3 style="margin:0">{names[b]}</h3>{ui.dec_chip(r["การตัดสินใจ"])}</div>'
                        f'<div style="color:{C["muted"]}">{r["ภูมิภาค"]} · {r["ประเภท"]} · อันดับคะแนน {int(r["อันดับ"])} จาก 35</div>'
                        f'<div style="margin-top:6px"><b>เหตุผล:</b> {r["เหตุผล"]}</div></div>', unsafe_allow_html=True)
            k = st.columns(4)
            with k[0]:
                ui.kpi("ยอดขาย 12 เดือน", f"฿{r['รายได้']/1e6:,.0f} ล้าน", f"โต {r['โตเทียบปีก่อน%']:+.1f}%")
            with k[1]:
                ui.kpi("กำไรสุทธิ", f"{r['กำไรสุทธิ%']:.1f}%", f"฿{r['กำไรสุทธิ']/1e6:,.1f} ล้าน", color=C["good"] if r["กำไรสุทธิ"] > 0 else C["bad"])
            with k[2]:
                ui.kpi("ค่าเช่า", f"{r['ค่าเช่า%ของยอดขาย']:.1f}%", "ของยอดขาย", color=C["bad"] if r["ค่าเช่า%ของยอดขาย"] > 3 else C["ink"])
            with k[3]:
                ui.kpi("ค้างสต็อก", f"{r['วันค้างสต็อก']:.0f} วัน", f"GMROI {r['GMROI']:.2f}")

with ui.safe_section("ยอดขายรายเดือน"):
    ui.card_head(D, "br_line")
    fa = apply_filters(D["fact"], dict(f, period="all"))
    m = fa[fa.branch_id.isin(pick)].groupby(["month", "branch_id"]).revenue.sum().unstack().reindex(columns=pick) / 1e6
    m.columns = [names[b] for b in pick]
    m.index = [str(i)[:7] for i in m.index]
    ch.show(ch.line(m, y="ล้านบาท", h=340, colors={names[A]: C["primary"], names.get(B): "#E8710A"}))
    ui.explain_key(D, "br_line", short=f"{names[A]} {'โต' if bs.loc[A, 'โตเทียบปีก่อน%'] > 0 else 'หด'} {bs.loc[A, 'โตเทียบปีก่อน%']:+.0f}% เทียบปีก่อน"
                   + (f" · {names[B]} {bs.loc[B, 'โตเทียบปีก่อน%']:+.0f}%" if B != A else ""))
a, b = st.columns(2)
with a, ui.safe_section("สัดส่วนแบรนด์"):
    ui.card_head(D, "br_mix")
    cur = apply_filters(D["fact"], dict(f, brands=[]))
    mix = cur[cur.branch_id.isin(pick)].groupby(["brand", "branch_id"]).revenue.sum().unstack().reindex(index=BRANDS, columns=pick).fillna(0)
    if mix.sum().min() == 0:
        ui.empty("สาขาที่เลือกไม่มียอดขายของแบรนด์/ช่องทางที่กรองไว้")
        st.stop()
    mix = mix / mix.sum() * 100
    ch.show(ch.bar(mix.index, {names[x]: mix[x] for x in pick}, y="% ของยอดขาย", h=360, fmt=".0f"))
    ui.explain_key(D, "br_mix", short=f"แบรนด์หลักของ {names[A]} คือ {mix[A].idxmax()} ({mix[A].max():.0f}%)")
with b, ui.safe_section("โครงงบ"):
    ui.card_head(D, "br_pl")
    fin = D["fin"]
    lt = fin[fin.month >= "2025-11-01"]
    labs = [x[0] for x in L.PL_ITEMS] + ["กำไรสุทธิ"]
    def pl(df):
        rv = df.revenue.sum()
        return [df[c].sum() * s / rv * 100 for _, c, s in L.PL_ITEMS] + [df.net_profit.sum() / rv * 100]
    t = pd.DataFrame({"เฉลี่ยเครือ": pl(lt), **{names[x]: pl(lt[lt.branch_id == x]) for x in pick}}, index=labs).round(1)
    ui.table(t.reset_index().rename(columns={"index": "รายการ (% ของยอดขาย)"}))
    worst = (t[names[A]] - t["เฉลี่ยเครือ"]).iloc[2:-1].idxmin()
    ui.explain_key(D, "br_pl", short=f"{names[A]} เสียเปรียบเครือมากสุดที่ {worst} ({t.loc[worst, names[A]]:.1f}% เทียบเครือ {t.loc[worst, 'เฉลี่ยเครือ']:.1f}%)")
rv_ui.block(D, "branch")
ui.footer()
