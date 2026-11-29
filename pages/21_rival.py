"""หน้า 21 เทียบ 5 ร้านไอทีใหญ่: ขนาด/กำไร การตลาด ที่ตั้งสาขา แบรนด์ และสิ่งที่ควรทำ

ทั้ง 5 ร้านมีน้ำหนักเท่ากัน ตัวเลขบริษัท = ค่าจริงจากแหล่งสาธารณะ (มีลิงก์และปี)
สาขาตัวอย่าง (ร้านละ 7) และทุกช่องที่ไม่มีข้อมูลจริง = ข้อมูลจำลอง ติดป้ายทุกจุด
"""
import html

import pandas as pd
import streamlit as st

from core import charts as ch, rivals as RVL, rv_ui, ui
from core.config import CHAINS, CHAIN_COLORS, COLORS as C, DEC_SHAPES

D0 = ui.get_data()
RV, sim, comp, ov = rv_ui._ctx(D0)
co = rv_ui._co(RV)
SH, COLS = rv_ui.SH, rv_ui.COLS
npm = {c: co[c]["net_profit_mb"] / co[c]["revenue_mb"] * 100 for c in CHAINS}
big = max(CHAINS, key=lambda c: co[c]["revenue_mb"])
fast = max(CHAINS, key=lambda c: co[c]["growth_pct"])
loss = [c for c in CHAINS if co[c]["net_profit_mb"] < 0]

ans = (f"{big} ใหญ่และกำไรสูงสุด ({npm[big]:.1f}%) · {fast} โตเร็วสุด ({co[fast]['growth_pct']:.1f}%) · "
       + (f"{', '.join(loss)} ขาดทุนสุทธิ · " if loss else "") + "JIB ไม่เปิดงบ จึงใช้ตัวเลขประมาณการจำลอง")
HL = [dict(kind="good", title=f"{big} ใหญ่ที่สุด", text=f"รายได้ {co[big]['revenue_mb']:,.0f} ล้านบาท มากกว่าอีก 4 ร้านรวมกัน และมีจุดขาย {co[big]['branches']:,} แห่ง"),
      dict(kind="warn", title="ร้านไอทีล้วนกำไรบาง", text="ขาย 100 บาท เหลือกำไรจริงราว 1-5 บาท ร้านที่กำไรสูงมีธุรกิจสินเชื่อหรือธุรกิจอื่นช่วย"),
      dict(kind="do", title="แข่งด้วยบริการ ไม่ใช่ราคา", text="ราคาของทั้ง 5 ร้านต่างกันไม่เกิน 5% ลูกค้าตัดสินใจจากโปรผ่อน ของแถม และบริการ")]
D = ui.intro("rival", answer=ans, hl=HL)
f = ui.filters(brand=False, channel=False, period=False, region=False, note="หน้านี้เทียบทั้ง 5 ร้านพร้อมกัน จึงไม่ใช้ตัวกรอง")
t = st.tabs([x[1] for x in D["C"]["pages"]["rival"]["tabs"]])

with t[0], ui.safe_section("ขนาดและผลงาน"):
    k = st.columns(5)
    for i, c in enumerate(CHAINS):
        with k[i]:
            ui.kpi(f"{SH[c]} {c}", f"฿{co[c]['revenue_mb']/1000:,.1f} พันล้าน", f"กำไรสุทธิ {npm[c]:.1f}% · {co[c]['branches']:,} สาขา",
                   "sim" if co[c].get("simulated") else "real", CHAIN_COLORS[c])
    rv_ui._scale_chart(D0)
    ui.card_title("ขนาดและกำไรของบริษัท (ค่าจริง · JIB ประมาณการจำลอง)", "real")
    show = pd.DataFrame({"ร้าน": [f"{SH[c]} {c}" for c in CHAINS], "ที่มา": ["ประมาณการจำลอง" if co[c].get("simulated") else "ค่าจริง" for c in CHAINS],
                         "ปีข้อมูล": [co[c]["year"] for c in CHAINS], "รายได้ (ล้านบาท)": [f"{co[c]['revenue_mb']:,.0f}" for c in CHAINS],
                         "โต %": [f"{co[c]['growth_pct']:+.1f}" for c in CHAINS], "กำไรสุทธิ (ล้านบาท)": [f"{co[c]['net_profit_mb']:,.0f}" for c in CHAINS],
                         "กำไรสุทธิ %": [f"{npm[c]:.1f}" for c in CHAINS], "สาขา/จุดขาย": [f"{co[c]['branches']:,}" for c in CHAINS],
                         "หมายเหตุ": [co[c].get("scope", "") for c in CHAINS]})
    ui.table(show)
    c1, c2 = st.columns(2)
    with c1:
        ch.show(ch.bar([f"{SH[c]} {c}" for c in CHAINS], {"กำไรสุทธิ %": [round(npm[c], 2) for c in CHAINS]}, y="กำไรสุทธิ % ของรายได้", h=320, colors=COLS, fmt=".1f"))
    with c2:
        ch.show(ch.bar([f"{SH[c]} {c}" for c in CHAINS], {"โตจากปีก่อน %": [co[c]["growth_pct"] for c in CHAINS]}, y="โตจากปีก่อน %", h=320, colors=COLS, fmt=".1f"))
    ui.explain(f"{big} กำไรสูงสุด {npm[big]:.1f}% · {fast} โตเร็วสุด",
               what="Banana IT และ Jaymart มีธุรกิจสินเชื่อและอื่น ๆ ส่วน IT City และ Advice เป็นร้านไอทีเกือบล้วน",
               so="ร้านไอทีล้วนกำไรสุทธิได้แค่ไม่กี่เปอร์เซ็นต์ ร้านที่กำไรสูงคือร้านที่มีรายได้ทางอื่น",
               now="ตั้งเป้ากำไรโดยเทียบกับร้านที่ทำธุรกิจคล้ายกัน",
               limit="ปีข้อมูลไม่ตรงกันทุกร้าน · JIB เป็นประมาณการจำลองช่วง ±25%",
               method="กำไรสุทธิ % = กำไรสุทธิ ÷ รายได้ × 100", src="; ".join(x for c in RV["companies"] for x in c["src"][:1]),
               read="แท่งสูง = ขายได้ 100 บาท เหลือกำไรมาก", plain_text="ขาย 100 บาท แต่ละร้านเหลือเงินจริงกี่บาท")

    ui.card_title("สาขาตัวอย่าง ร้านละ 7 แห่ง (ข้อมูลจำลอง 12 เดือนล่าสุด)", "sim")
    s = sim.reindex(CHAINS)
    ui.table(pd.DataFrame({"ร้าน": [f"{SH[c]} {c}" for c in CHAINS], "ยอดขาย (ล้านบาท)": (s["revenue"] / 1e6).round(0).values,
                           "โต %": s["growth_pct"].round(1).values, "กำไรขั้นต้น %": s["gm_pct"].round(1).values, "กำไรสุทธิ %": s["npm_pct"].round(1).values,
                           "สาขาขาดทุน": s["loss_branches"].values}))
    dec = pd.crosstab(ov["chain"], ov["การตัดสินใจ"]).reindex(CHAINS).fillna(0).astype(int)
    from core.config import DEC_COLORS
    ch.show(ch.bar(CHAINS, {f"{DEC_SHAPES[d]} {d}": (dec[d] if d in dec else [0] * 5) for d in DEC_COLORS}, y="จำนวนสาขา", h=320, fmt="d", barmode="stack",
                   colors={f"{DEC_SHAPES[d]} {d}": c for d, c in DEC_COLORS.items()}))
    ui.explain(f"สาขาตัวอย่างของ {s['npm_pct'].idxmax()} กำไรเฉลี่ยสูงสุด {s['npm_pct'].max():.1f}% ส่วน {s['npm_pct'].idxmin()} ต่ำสุด {s['npm_pct'].min():.1f}%",
               what="กราฟแท่งซ้อนนับสาขาของแต่ละร้านในแต่ละกลุ่มการตัดสินใจ", so="ร้านที่มีสาขา ▲ มากคือร้านที่สาขาน่าลงทุนต่อ",
               now="เลือกตัวกรอง \"ร้าน\" ด้านบนของหน้าอื่นเพื่อดูเฉพาะร้านที่สนใจ", limit="สาขาตัวอย่างสร้างขึ้นเพื่อซ้อมวิเคราะห์ ไม่ใช่ยอดจริง", n=len(ov))
    with st.expander("ที่มาของตัวเลขทุกค่า (ลิงก์)"):
        for c in RV["companies"]:
            st.markdown(f"**{c['short']}** · ปีข้อมูล: {c['year']} · " + " · ".join(f"[แหล่งที่ {i+1}]({u})" for i, u in enumerate(c["src"])))
            if c.get("sim_note"):
                st.caption(c["sim_note"])
            if c.get("gm_note") and c.get("gp_simulated"):
                st.caption(c["gm_note"])

with t[1], ui.safe_section("เทียบการตลาด"):
    co_list = [co[c] for c in CHAINS]
    c1, c2, c3 = st.columns(3)
    with c1:
        ui.card_title("จำนวนสาขา/จุดขาย", "real")
        ch.show(ch.hbar([f"{SH[c]} {c}" for c in CHAINS], [x["branches"] for x in co_list], " แห่ง", colors=COLS, fmt="{:,.0f}"), key="rv_mkt_branches")
    with c2:
        ui.card_title("รายได้เฉลี่ยต่อสาขา (ล้านบาท)", "real")
        ch.show(ch.bar(CHAINS, {"ล้านบาท/สาขา": [round(x["revenue_mb"] / x["branches"], 1) for x in co_list]}, y="ล้านบาท", h=300, colors=COLS, fmt=",.0f"), key="rv_mkt_rev_per_branch")
    mk, mask = RVL.marketing(RV)
    names = [n for n in mk if n != "ด้าน"]
    with c3:
        ui.card_title("ข้อมูลการตลาดที่ยืนยันได้ (จาก 6 ด้าน)", "calc")
        ok = [sum(1 for m in mask[n] if not m) for n in names]
        ch.show(ch.hbar([f"{SH[rv_ui.short(n)]} {rv_ui.short(n)}" for n in names], ok, " ด้าน", colors=[CHAIN_COLORS[rv_ui.short(n)] for n in names], fmt="{:g}"), key="rv_mkt_verified")
    ui.card_title("เทียบการตลาด 4P + บริการ", "real")
    pick = st.multiselect("เลือกร้านที่จะเทียบ", names, default=names, key="rv_pick", format_func=rv_ui.short)
    if pick:
        ui.table(pd.DataFrame({"ด้าน": mk["ด้าน"], **{rv_ui.short(n): mk[n] for n in pick}}))
    else:
        ui.empty("เลือกร้านอย่างน้อย 1 ร้าน")
    st.caption("ข้อความที่ลงท้ายด้วย (จำลอง) = หาข้อมูลจริงไม่เจอ จึงเติมด้วยข้อมูลสมมติตามรูปแบบธุรกิจของร้าน")
    ui.explain("ทุกร้านแข่งกันที่ 3 เรื่อง: ผ่อนนาน โปรเปิดสาขา และงาน Commart",
               what="JIB เด่นโปรเปิดสาขาและผ่อนนาน Banana IT เด่นส่งเร็วและสินเชื่อของตัวเอง Advice เด่นค้าส่งและแฟรนไชส์ Jaymart เด่นสินเชื่อมือถือ",
               so="ชนะด้วยราคาอย่างเดียวยาก เพราะทุกร้านลดได้ใกล้กัน", now="หาจุดต่างที่ทำได้จริง เช่น บริการหลังขาย ติดตั้ง ช่วยเลือกสเปค",
               limit="สรุปจากข่าวและเว็บบริษัท ไม่ใช่ข้อมูลยอดขาย", src="เว็บ JIB, COM7/ตลท., Brand Buffet, Insider, Infoquest")
    ui.card_title("งานมหกรรมที่ร้านใหญ่ร่วม", "real")
    ev = pd.DataFrame(RV["events"]).rename(columns={"name": "งาน", "date": "วันที่", "place": "สถานที่", "who": "ร้านที่ร่วม"})
    ui.table(ev[["งาน", "วันที่", "สถานที่", "ร้านที่ร่วม"]])
    rv_ui._price(D0, RV, sim, comp, ov)

with t[2], ui.safe_section("สาขาอยู่ที่ไหน"):
    rv_ui._map(D0, RV, sim, comp, ov)
    ui.card_title("สาขาตัวอย่างแต่ละแห่ง: มีสาขาร้านอื่นกี่แห่งในจังหวัดเดียวกัน", "calc")
    o = ov.assign(การตัดสินใจ=lambda x: x["การตัดสินใจ"].map(lambda d: f"{DEC_SHAPES[d]} {d}"))
    ui.table(o[["chain", "name", "province", "region", "jib", "rivals", "การตัดสินใจ", "กำไรสุทธิ%"]].rename(
        columns={"chain": "ร้าน", "name": "สาขา", "province": "จังหวัด", "region": "ภูมิภาค", "jib": "JIB (จริง)", "rivals": "ร้านอื่นรวม",
                 "กำไรสุทธิ%": "กำไรสุทธิ %"}).sort_values("ร้านอื่นรวม", ascending=False).round(1))
    ui.explain("กรุงเทพฯและปริมณฑลคือจุดที่ทั้ง 5 ร้านแข่งกันหนาแน่นที่สุด",
               what="JIB มีสาขาครบ 77 จังหวัด ส่วนร้านอื่นกระจายตามจำนวนรวม (จำลองรายจังหวัด)",
               so="สาขาที่กำไรต่ำไม่จำเป็นต้องเป็นเพราะคู่แข่งเยอะ ต้องดูค่าเช่าและต้นทุนด้วย",
               now="ก่อนปิดสาขา ตรวจค่าเช่าและต้นทุนก่อน", limit="ระดับจังหวัด ไม่ใช่ระยะทางจริง",
               method="นับสาขาต่อจังหวัด แล้วจับคู่กับจังหวัดของสาขาตัวอย่าง", src=RV["sources"].get("jib_branches", ""))

with t[3], ui.safe_section("แบรนด์ของแต่ละร้าน"):
    rv_ui.brand_block(D0, "rival")

with t[4], ui.safe_section("ควรทำอะไร"):
    did = D0["R"]["did"]
    ui.card_title("ข้อเสนอสำหรับแต่ละร้าน (ข้อเสนอของทีม จากผลวิเคราะห์)", "prop")
    s = sim.reindex(CHAINS)
    sh = RVL.chain_brand_share(D0)
    props = [
        ("JIB", "รักษาจุดเด่นแบรนด์เกม (ASUS/MSI) และผ่อนนาน", f"สาขาตัวอย่างกำไรเฉลี่ย {s.loc['JIB','npm_pct']:.1f}% ขาย {sh['JIB'].idxmax()} ดีสุด", "ผ่อนนานเฉพาะรุ่นกำไรสูง และเปิดเผยงบเพื่อให้เทียบได้จริง"),
        ("Banana IT", "ใช้ความใหญ่ต่อรองแบรนด์ และขยายร้าน Apple", f"ใหญ่สุด รายได้ {co['Banana IT']['revenue_mb']:,.0f} ล้านบาท ขาย {sh['Banana IT'].idxmax()} ดีสุด", "ปิดสาขาเล็กที่ขายต่ำ ย้ายไปร้านเรือธง"),
        ("IT City", "เน้นลูกค้าสำนักงานและหมึก/อุปกรณ์", f"กำไรสุทธิบริษัท {npm['IT City']:.1f}% สาขาตัวอย่าง {s.loc['IT City','npm_pct']:.1f}%", "เพิ่มบริการลูกค้าองค์กร สัญญาซื้อประจำ"),
        ("Advice", "ใช้ค้าส่งและแฟรนไชส์ขยายต่างจังหวัด", f"โตเร็วสุด {co['Advice']['growth_pct']:.1f}% ขาย {sh['Advice'].idxmax()} ดีสุด", "คุมกำไรขั้นต้น เพราะโตด้วยราคาย่อมเยา"),
        ("Jaymart", "แยกผลค้าปลีกออกจากสินเชื่อให้ชัด", f"ขาดทุนสุทธิ {co['Jaymart']['net_profit_mb']:,.0f} ล้านบาท สาขาตัวอย่าง {s.loc['Jaymart','npm_pct']:.1f}%", "ลดหนี้เสียของสินเชื่อมือถือ ก่อนขยายสาขาเพิ่ม"),
        ("ทุกร้าน", "อย่าแข่งด้วยราคาอย่างเดียว", f"สาขาตัวอย่างที่จัดโปรผ่อน 0% ยอด +{did['uplift_pct']:.0f}% แต่กำไรลดเหลือ {did['margin_treated_post']:.1f}%", "จำกัดโปรลดราคาเฉพาะของค้างสต็อก และเตรียมสต็อกก่อนงาน Commart 4-6 สัปดาห์"),
    ]
    for who, ti, why, do in props:
        col = CHAIN_COLORS.get(who, C["primary"])
        st.markdown(f'<div class="dc-card" style="border-left:6px solid {col}"><b>{html.escape(SH.get(who, "■"))} {html.escape(who)}: {html.escape(ti)}</b> {ui.tag("prop")}'
                    f'<div style="margin-top:4px"><b>เพราะ:</b> {html.escape(why)}</div><div><b>ควรทำ:</b> {html.escape(do)}</div></div>', unsafe_allow_html=True)
    st.markdown("**ข้อจำกัดของหน้านี้**")
    st.markdown("\n".join(f"- {x}" for x in RV["limits"]))
ui.footer()
