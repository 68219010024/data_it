"""ส่วน "เทียบ 5 ร้าน" ที่แทรกในทุกหน้า  เรียก  rv_ui.block(D, "รหัสหน้า")  บรรทัดเดียวก่อนท้ายหน้า

ทั้ง 5 ร้าน (JIB, Banana IT, IT City, Advice, Jaymart) มีน้ำหนักเท่ากัน ไม่มีร้านหลัก
- ค่าจริง: ตัวเลขระดับบริษัทจากแหล่งสาธารณะ (rivals.json มีลิงก์และปี)
- ข้อมูลจำลอง: สาขาตัวอย่าง 35 แห่ง (ร้านละ 7) และทุกช่องที่ไม่มีข้อมูลจริง (ติดป้ายเสมอ)
ไม่แตะคะแนน/การจัดกลุ่มสาขาเดิม ใช้เป็นข้อมูลประกอบเท่านั้น
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from . import charts as ch, rivals as RVL, ui
from .config import CHAINS, CHAIN_COLORS, COLORS as C, DEC_SHAPES

ALL = dict(brands=[], channels=[], regions=[], types=[], chains=[], period="ltm")
STATUS_ICON = {"ดัน": "◉ ดัน (จริง)", "วางขาย": "● วางขาย (จริง)", "ไม่พบข้อมูล": "· ไม่พบ",
               "วางขาย (จำลอง)": "○ วางขาย (จำลอง)", "ขายน้อย/ไม่วาง (จำลอง)": "– ขายน้อย (จำลอง)"}
SH = {"JIB": "●", "Banana IT": "■", "IT City": "◆", "Advice": "▣", "Jaymart": "◉"}
COLS = [CHAIN_COLORS[c] for c in CHAINS]


def short(name: str) -> str:
    """ชื่อเต็มใน rivals.json -> ชื่อสั้นของร้าน (เช่น 'Banana IT (COM7)' -> 'Banana IT')"""
    return next((c for c in CHAINS if name.startswith(c)), name)


def _ctx(D):
    """ข้อมูลที่ทุกบล็อกใช้ คำนวณครั้งเดียวแล้วเก็บใน D (D ถูกแคชทั้งแอป)"""
    if "_rv_ctx" not in D:
        RV = D["RV"]
        sim = RVL.chain_sim(D)
        D["_rv_ctx"] = (RV, sim, RVL.company_table(RV, sim), RVL.overlap(D))
    return D["_rv_ctx"]


def _co(RV) -> dict:
    return {c["short"]: c for c in RV["companies"]}


def _head(title, tg="real"):
    ui.card_title(title, tg)


def _csv(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8-sig")


def presence_matrix(RV) -> pd.DataFrame:
    df = RVL.presence(RV)
    df["s"] = df["status"].map(STATUS_ICON).fillna(df["status"])
    df["store"] = df["store"].map(short)
    return df.pivot(index="brand", columns="store", values="s").reindex(RV["brands"])[[c for c in CHAINS]]


def brand_block(D, key="brand"):
    RV, sim, ct, ov = _ctx(D)
    _head("แบรนด์ที่แต่ละร้านวางขาย (จริงเมื่อมีหลักฐาน · ช่องที่ไม่มีหลักฐานเติมด้วยข้อมูลจำลอง)", "real")
    ui.table(presence_matrix(RV).reset_index().rename(columns={"brand": "แบรนด์"}))
    st.caption("◉ ดัน = มีหลักฐานว่าร้านจัดงานหรือโปรเน้นแบรนด์นี้ · ● วางขาย = พบในเมนูร้านหรือรายชื่อตัวแทน · "
               "○ / – = ข้อมูลจำลองจากส่วนแบ่งสมมติ (หาหลักฐานจริงไม่เจอ)")
    with st.expander("หลักฐานรายช่อง (ลิงก์)"):
        pr = pd.DataFrame(RV["presence"])
        pr = pr[pr["status"] != "ไม่พบข้อมูล"][["store", "brand", "status", "note", "src"]]
        ui.table(pr.rename(columns={"store": "ร้าน", "brand": "แบรนด์", "status": "สถานะ", "note": "หลักฐาน", "src": "ลิงก์"}))

    _head("ส่วนแบ่งยอดขายรายแบรนด์ ของสาขาตัวอย่างแต่ละร้าน (%)", "sim")
    sh = RVL.chain_brand_share(D).reindex(RV["brands"]).fillna(0)[[c for c in CHAINS if c in RVL.chain_brand_share(D).columns]]
    pick = st.multiselect("เลือกร้าน", list(sh.columns), default=list(sh.columns), key=f"rv_bs_{key}")
    if pick:
        ch.show(ch.bar(sh.index, {c: sh[c] for c in pick}, y="ส่วนแบ่งยอดขาย %", h=400, fmt=".0f", colors=CHAIN_COLORS))
    rows = [{"ร้าน": f"{SH[c]} {c}", "ขายดีที่สุด": f"{sh[c].idxmax()} {sh[c].max():.1f}%", "ขายน้อยที่สุด": f"{sh[c].idxmin()} {sh[c].min():.1f}%"} for c in sh.columns]
    ui.table(pd.DataFrame(rows))
    best = {c: sh[c].idxmax() for c in sh.columns}
    ui.explain("แต่ละร้านมีแบรนด์ขายดีต่างกัน: " + " · ".join(f"{c} ขาย {b} ดีสุด" for c, b in best.items()),
               what="คำนวณจากยอดขายจริงในข้อมูลจำลองของสาขาตัวอย่างร้านละ 7 แห่ง (12 เดือนล่าสุด)",
               so="แบรนด์ที่ร้านหนึ่งขายดีมาก คือแบรนด์ที่ร้านอื่นจะแข่งราคาด้วยยาก",
               now="แต่ละร้านควรใช้แบรนด์ที่ตัวเองขายดีเป็นจุดขาย และหาแบรนด์ที่ร้านอื่นยังไม่เน้นเป็นโอกาส",
               limit="เป็นข้อมูลจำลอง ไม่มีร้านใดเปิดเผยยอดขายรายแบรนด์จริง", method="ยอดขายแบรนด์ ÷ ยอดขายทั้งร้าน × 100",
               plain_text="ดูว่าแต่ละร้านได้เงินจากแบรนด์ไหนมากที่สุด")
    with st.expander("สมมติฐานส่วนแบ่งแบรนด์ระดับบริษัท (จำลองจากจุดเด่นของร้าน)"):
        bs = RV["brand_sim"]
        ui.table(pd.DataFrame({short(s): v["share"] for s, v in bs.items()}).reindex(RV["brands"]).reset_index().rename(columns={"index": "แบรนด์"}))
        st.caption(RV["brand_sim_note"])
    ui.dl("ดาวน์โหลดแม่แบบกรอกยอดขายรายแบรนด์จริง (ถ้าหาได้)",
          _csv(pd.DataFrame([{"ร้าน": c, "แบรนด์": b, "ส่วนแบ่ง_%_จริง": ""} for c in CHAINS for b in RV["brands"]])), "chain_brand_share_template.csv", "text/csv", key=f"rv_tpl_{key}")


def _scale_chart(D):
    RV, sim, ct, ov = _ctx(D)
    co = _co(RV)
    n = [co[c]["branches"] for c in CHAINS]
    c1, c2 = st.columns(2)
    with c1:
        ch.show(ch.hbar([f"{SH[c]} {c}" for c in CHAINS], n, " แห่ง", colors=COLS, fmt="{:,.0f}"))
    with c2:
        rev = [co[c]["revenue_mb"] for c in CHAINS]
        ch.show(ch.donut([f"{SH[c]} {c}" for c in CHAINS], rev, COLS, f"{sum(rev)/1000:,.0f} พันล้านบาท<br>รายได้รวม 5 ร้าน"))
    st.caption("ซ้าย: จำนวนสาขา/จุดขาย (ค่าจริง) · ขวา: สัดส่วนรายได้ (ค่าจริง ยกเว้น JIB เป็นประมาณการจำลอง)")


def block(D, key: str):
    fn = BLOCKS.get(key)
    if fn is None:
        return
    RV, sim, ct, ov = _ctx(D)
    st.markdown("---")
    st.markdown(f'<div class="dc-card dc-rv"><b>เทียบ 5 ร้าน (JIB · Banana IT · IT City · Advice · Jaymart)</b> {ui.tag("real")} {ui.tag("sim")}'
                f'<div style="color:{C["muted"]};font-size:.9rem">ตัวเลขบริษัทเป็นค่าจริง ส่วนสาขาตัวอย่างและช่องที่ไม่มีข้อมูลเป็นข้อมูลจำลอง · ดูละเอียดที่หน้า "เทียบ 5 ร้าน"</div></div>',
                unsafe_allow_html=True)
    with ui.safe_section("เทียบ 5 ร้าน"):
        fn(D, RV, sim, ct, ov)


def _simrow(sim, col, d=1, scale=1.0, u=""):
    return " · ".join(f"{SH[c]} {c} {sim.loc[c, col] * scale:,.{d}f}{u}" for c in CHAINS if c in sim.index)


# ------------------------------------------------------------------ แต่ละหน้า
def _home(D, RV, sim, ct, ov):
    br = D["branch"]
    st.markdown(f'<div class="dc-card"><b>ข้อมูลชุดนี้</b> ร้านไอทีใหญ่ 5 ร้าน ร้านละ 7 สาขาตัวอย่าง รวม {br.shape[0]} สาขา ใน {br["province"].nunique()} จังหวัด '
                f'5 ภูมิภาค ขาย 12 แบรนด์ 168 รุ่น {ui.tag("sim")}</div>', unsafe_allow_html=True)
    _scale_chart(D)
    co = _co(RV)
    big = max(CHAINS, key=lambda c: co[c]["revenue_mb"])
    ui.explain(f"{big} ใหญ่ที่สุดทั้งรายได้และจำนวนจุดขาย ส่วนอีก 4 ร้านขนาดใกล้กัน",
               what=" · ".join(f"{c} {co[c]['branches']:,} แห่ง" for c in CHAINS),
               so="ร้านใหญ่ต่อรองกับแบรนด์ได้ดีกว่า ร้านเล็กกว่าต้องเลือกสู้เฉพาะจุด", now="ดูรายละเอียดที่หน้า \"เทียบ 5 ร้าน\"",
               limit="แต่ละร้านนับสาขาไม่เหมือนกัน (แฟรนไชส์ ร้านมือถือ ตู้คอนเทนเนอร์) · รายได้ JIB เป็นประมาณการจำลอง",
               plain_text="วงกลมยิ่งชิ้นใหญ่ ร้านนั้นยิ่งขายได้มาก")


def _stats(D, RV, sim, ct, ov):
    _head("กำไรสุทธิ % ของบริษัท เทียบสาขาตัวอย่างของแต่ละร้าน", "calc")
    co = _co(RV)
    bs = D["bs"].assign(chain=D["bs"]["branch_id"].map(D["branch"].set_index("branch_id")["chain"]))
    g = bs.groupby("chain")["กำไรสุทธิ%"].agg(["mean", "min", "max"]).reindex(CHAINS)
    t = pd.DataFrame({"ร้าน": [f"{SH[c]} {c}" for c in CHAINS],
                      "บริษัท (ค่าจริง)": [round(co[c]["net_profit_mb"] / co[c]["revenue_mb"] * 100, 1) for c in CHAINS],
                      "สาขาตัวอย่าง เฉลี่ย": g["mean"].round(1).values, "ต่ำสุด": g["min"].round(1).values, "สูงสุด": g["max"].round(1).values})
    ui.table(t)
    ch.show(ch.box({c: bs.loc[bs["chain"] == c, "กำไรสุทธิ%"].tolist() for c in CHAINS}, y="กำไรสุทธิ % (สาขาตัวอย่าง)", h=330))
    ui.explain("สาขาในร้านเดียวกันยังกำไรต่างกันมาก ค่าเฉลี่ยร้านอย่างเดียวจึงไม่พอ",
               what="กล่องแต่ละกล่องคือกำไรของ 7 สาขาตัวอย่างในร้านนั้น", so="ร้านที่กล่องยาวมี สาขาดีและแย่ปนกัน",
               now="ไปดูหน้า \"เจาะลึกรายสาขา\" เพื่อหาสาขาที่ดึงค่าเฉลี่ยลง", limit="กำไรบริษัทรวมธุรกิจอื่นและส่วนกลาง สาขาตัวอย่างคิดเฉพาะหน้าร้าน (จำลอง)",
               read="เส้นกลางกล่อง = ค่ากลาง · กล่องยาว = สาขาในร้านนั้นต่างกันมาก", n=len(bs))


def _rank(D, RV, sim, ct, ov):
    _head("อันดับสาขา พร้อมจำนวนสาขาร้านอื่นในจังหวัดเดียวกัน", "calc")
    o = ov.sort_values("กำไรสุทธิ%").assign(การตัดสินใจ=lambda x: x["การตัดสินใจ"].map(lambda d: f"{DEC_SHAPES[d]} {d}"))
    ui.table(o[["chain", "name", "province", "กำไรสุทธิ%", "rivals", "การตัดสินใจ"]].rename(
        columns={"chain": "ร้าน", "name": "สาขา", "province": "จังหวัด", "กำไรสุทธิ%": "กำไรสุทธิ %", "rivals": "สาขาร้านอื่นในจังหวัด"}).round(1).head(15))
    c = ov["rivals"].corr(ov["กำไรสุทธิ%"])
    ui.explain(f"ความสัมพันธ์ระหว่างจำนวนร้านอื่นในจังหวัด กับกำไรของสาขา r = {c:.2f}",
               what="ตารางแสดง 15 สาขากำไรต่ำสุด และจำนวนสาขาร้านอื่นในจังหวัดเดียวกัน",
               so="ค่า r ใกล้ 0 แปลว่ามีคู่แข่งเยอะไม่ได้ทำให้กำไรลดเสมอไป" if abs(c) < .3 else "มีแนวโน้มว่าคู่แข่งเยอะกำไรต่างไป ควรตรวจเพิ่ม",
               now="อย่าโทษคู่แข่งก่อนตรวจค่าเช่าและต้นทุนของสาขา", limit="JIB นับจากรายชื่อจริง อีก 3 ร้านเป็นจำนวนจำลองรายจังหวัด",
               method="ความสัมพันธ์แบบเพียร์สัน (r อยู่ระหว่าง -1 ถึง 1)", n=len(ov))


def _branch(D, RV, sim, ct, ov):
    _head("แต่ละสาขา มีสาขาร้านใหญ่อื่นกี่แห่งในจังหวัดเดียวกัน", "calc")
    ui.table(ov.sort_values("rivals", ascending=False)[["chain", "name", "province", "region", "jib", "rivals", "รายได้", "กำไรสุทธิ%"]]
             .assign(รายได้=lambda x: (x["รายได้"] / 1e6).round(0))
             .rename(columns={"chain": "ร้าน", "name": "สาขา", "province": "จังหวัด", "region": "ภูมิภาค", "jib": "JIB (จริง)", "rivals": "ร้านอื่นรวม",
                              "รายได้": "ยอดขาย (ล้านบาท)", "กำไรสุทธิ%": "กำไรสุทธิ %"}).round(1))
    ui.explain("สาขาในกรุงเทพฯและเมืองใหญ่เจอคู่แข่งหนาแน่นที่สุด", what="กรุงเทพฯ มีสาขาร้านใหญ่รวมกันหลายร้อยแห่ง",
               so="สาขาในเมืองใหญ่ควรสู้ด้วยบริการและคำแนะนำ ไม่ใช่ราคาอย่างเดียว", now="ทำแผนรักษาลูกค้าสำหรับสาขาที่คู่แข่งหนาแน่น",
               limit="นับระดับจังหวัด ไม่ใช่ระยะทางจริง · 3 ร้านเป็นจำนวนจำลอง")


def _time(D, RV, sim, ct, ov):
    _head("งานมหกรรมไอทีที่ร้านใหญ่ร่วม เทียบฤดูกาลยอดขาย")
    ui.table(pd.DataFrame(RV["events"]).rename(columns={"name": "งาน", "date": "วันที่", "place": "สถานที่", "who": "ร้านที่ร่วม"})[["งาน", "วันที่", "สถานที่", "ร้านที่ร่วม"]])
    st.markdown(f"สาขาตัวอย่างทั้ง 5 ร้าน: ช่วงมหกรรมไอทียอดสูงกว่าปกติ **{D['R']['fair_uplift']:.1f}%** · ช่วงเปิดเทอม **{D['R']['school_uplift']:.1f}%** {ui.tag('sim')}", unsafe_allow_html=True)
    ui.explain("ร้านใหญ่ทุกเจ้ารวมโปรแรงที่ Commart (มี.ค. และ ก.ค.) ซึ่งตรงกับช่วงที่ยอดขึ้นอยู่แล้ว", what="งานมหกรรมดึงลูกค้าไปซื้อที่งาน",
               so="ร้านที่ไม่ร่วมงานหรือไม่มีโปรสู้ จะเสียยอดช่วงนั้น", now="วางสต็อกและโปรล่วงหน้า 4-6 สัปดาห์", limit="ไม่ทราบยอดที่ย้ายไปซื้อที่งานจริง",
               src=RV["sources"]["commart"])


def _trend(D, RV, sim, ct, ov):
    _head("แผนขยายของแต่ละร้าน")
    ui.table(pd.DataFrame([["JIB", "เปิดครบ 77 จังหวัด (มี.ค. 2569) 139 สาขา", "ตั้งเป้า JIB Mobile 80-100 สาขาใน 3 ปี"],
                           ["Banana IT", "1,323 จุดขาย", "ตั้งเป้ารายได้ปี 2569 +10% ขยาย Studio7 อย่างน้อย 30 สาขา/ปี"],
                           ["IT City", "330 แห่ง (ต้นปี 2568)", "ไม่พบแผนที่ยืนยันได้ · จำลอง: เปิดเพิ่มราว 10 สาขา/ปี"],
                           ["Advice", "125 สาขา + แฟรนไชส์ 239", "ตั้งเป้ารายได้ปี 2569 +20-25% ขยาย iStore"],
                           ["Jaymart", "ราว 300 สาขา", "ตั้งเป้า 400 สาขาสิ้นปี 2569"]], columns=["ร้าน", "ตอนนี้", "แผน"]))
    ui.explain("ทุกร้านกำลังขยาย ตลาดต่างจังหวัดจะแน่นขึ้น", what="Advice ตั้งเป้าโตเร็วสุด Jaymart ขยายสาขาเร็วสุด",
               so="การคาดการณ์ยอดขายใช้ข้อมูลอดีต ยังไม่รวมการแข่งที่แรงขึ้น", now="ดูสถานการณ์ \"คู่แข่งลดราคา\" ในหน้าจำลองสถานการณ์",
               limit="เป็นแผนที่บริษัทแถลง ไม่ใช่ผลจริง · แผน IT City เป็นข้อมูลจำลอง", src="ข่าว Infoquest, Prachachat, เว็บ JIB")


def _cust(D, RV, sim, ct, ov):
    _head("เทียบโปรโมชั่นและการผ่อน")
    mk, mask = RVL.marketing(RV)
    names = [k for k in mk if k != "ด้าน"]
    idx = [i for i, a in enumerate(mk["ด้าน"]) if a in ("ราคา/โปรโมชั่น", "ผ่อนชำระ/การเงิน")]
    ui.table(pd.DataFrame({"ด้าน": [mk["ด้าน"][i] for i in idx], **{short(n): [mk[n][i] for i in idx] for n in names}}))
    did = D["R"]["did"]
    st.markdown(f"ผลโปรผ่อน 0% ในสาขาตัวอย่าง: ยอด +{did['uplift_pct']:.0f}% แต่กำไรสุทธิสาขาที่จัดโปรลดจาก {did['margin_treated_pre']:.1f}% เหลือ {did['margin_treated_post']:.1f}% {ui.tag('sim')}", unsafe_allow_html=True)
    ui.explain("ทุกร้านแข่งกันที่การผ่อน ใครผ่อนนานต้องมีเงินทุนหนา", what="JIB ผ่อนนานสุด 36-48 เดือน Banana IT และ Jaymart มีสินเชื่อของตัวเอง",
               so="โปรผ่อนช่วยยอดขาย แต่กินกำไรถ้าใช้ทุกรุ่น", now="ผ่อนนานเฉพาะรุ่นกำไรสูง หรือร่วมกับธนาคาร",
               limit="ข้อความที่มีคำว่า (จำลอง) เป็นข้อมูลเติมแทนช่องที่หาไม่เจอ")


def _price(D, RV, sim, ct, ov):
    _head("ราคาขายรุ่นยอดนิยม แต่ละร้าน (ข้อมูลจำลอง)", "sim")
    pt = RVL.price_table(RV)
    if pt.empty:
        ui.empty("ยังไม่มีข้อมูลราคา")
        return
    idx = {c: (pt[c] / pt["list_price"] * 100).mean() for c in CHAINS}
    ch.show(ch.bar([f"{SH[c]} {c}" for c in CHAINS], {"ราคาเฉลี่ยเทียบราคาตั้ง (%)": [round(idx[c], 1) for c in CHAINS]}, y="% ของราคาตั้ง", h=300, colors=COLS, fmt=".1f"))
    ui.table(pt.rename(columns={"sku_name": "รุ่น", "brand": "แบรนด์", "category": "หมวด", "list_price": "ราคาตั้ง"}).drop(columns=["sku_id"]).head(15))
    cheap = min(idx, key=idx.get)
    ui.explain(f"{cheap} ขายถูกที่สุดโดยเฉลี่ย ({idx[cheap]:.1f}% ของราคาตั้ง)", what="ทุกร้านขายต่างจากราคาตั้งไม่เกิน ±5%",
               so="ราคาแทบไม่ต่างกัน ลูกค้าจึงตัดสินใจจากโปรผ่อน ของแถม และบริการ", now="เก็บราคาจริงจากเว็บร้านเดือนละครั้งแทนข้อมูลจำลอง",
               limit=RV.get("price_sim_note", "ข้อมูลจำลอง"), plain_text="แท่งต่ำกว่า 100 = ขายถูกกว่าราคาตั้ง")
    ui.dl("ดาวน์โหลดแม่แบบเก็บราคาจริง (CSV)", _csv(pd.DataFrame(columns=["วันที่เก็บ", "ร้าน", "แบรนด์", "รุ่น", "ราคาป้าย", "ราคาหลังโปร", "ผ่อน 0% (เดือน)", "ลิงก์"])),
          "chain_price_template.csv", "text/csv", key="rv_price_tpl")


def _fin(D, RV, sim, ct, ov):
    _head("กำไรสุทธิ % และกำไรขั้นต้น % ของบริษัท")
    co = _co(RV)
    npm = [co[c]["net_profit_mb"] / co[c]["revenue_mb"] * 100 for c in CHAINS]
    gm = [co[c]["gross_profit_mb"] / co[c]["revenue_mb"] * 100 if co[c].get("gross_profit_mb") else None for c in CHAINS]
    fig = ch.bar([f"{SH[c]} {c}" for c in CHAINS], {"กำไรขั้นต้น %": gm, "กำไรสุทธิ %": npm}, y="% ของรายได้", h=340, fmt=".1f")
    ch.show(fig)
    note = [("ประมาณการจำลอง" if co[c].get("simulated") else ("กำไรขั้นต้นจำลอง" if co[c].get("gp_simulated") else "ค่าจริง")) for c in CHAINS]
    ui.table(pd.DataFrame({"ร้าน": CHAINS, "กำไรขั้นต้น %": [round(x, 1) if x else None for x in gm], "กำไรสุทธิ %": [round(x, 1) for x in npm], "ที่มา": note}))
    ui.explain("ร้านไอทีล้วนกำไรขั้นต้นราว 10% ร้านที่สูงกว่ามีธุรกิจสินเชื่อหรืออื่น ๆ ช่วย",
               what="Jaymart กำไรขั้นต้นสูงแต่ขาดทุนสุทธิ เพราะรายการบัญชีของธุรกิจสินเชื่อ",
               so="ขาย 100 บาท ร้านไอทีเหลือกำไรจริงแค่ 1-5 บาท", now="ตั้งเป้ากำไรเทียบร้านที่รูปแบบธุรกิจคล้ายกัน",
               limit="JIB เป็นประมาณการ · IT City กำไรขั้นต้นจำลอง · Banana และ Jaymart รวมธุรกิจอื่น")


def _map(D, RV, sim, ct, ov):
    _head("ที่ตั้งสาขาของ 5 ร้าน (จำนวนต่อจังหวัด)", "real")
    pa = RVL.prov_all(RV)
    pick = st.radio("ดูร้าน", CHAINS, horizontal=True, key="rv_map_pick")
    pv = pa[pa["store"] == pick].assign(label=lambda x: x["province"] + f" · {pick} " + x["n"].astype(str) + " สาขา")
    ours = D["branch"].assign(label=lambda x: x["chain"] + " " + x["name"] + " (" + x["province"] + ")")
    ch.show(ch.rival_map(pv, ours, prov_name=f"{pick} (สาขาต่อจังหวัด{'' if pick == 'JIB' else ' จำลอง'})", prov_color=CHAIN_COLORS[pick]))
    st.caption("JIB = รายชื่อสาขาจริงจากเว็บ · Banana IT, IT City, Advice, Jaymart = จำนวนรวมจริง แต่การกระจายรายจังหวัดเป็นข้อมูลจำลอง")
    reg = pa.groupby(["region", "store"])["n"].sum().unstack().reindex(columns=CHAINS).fillna(0).astype(int).reset_index().rename(columns={"region": "ภูมิภาค"})
    ui.table(reg)


def _qual(D, RV, sim, ct, ov):
    _head("ความครบของข้อมูลแต่ละร้าน")
    rows = []
    for c in RV["companies"]:
        rows.append({"ร้าน": c["short"], "ปีข้อมูล": c["year"], "รายได้/กำไร": "ประมาณการจำลอง" if c.get("simulated") else "ค่าจริง",
                     "กำไรขั้นต้น": "จำลอง" if c.get("gp_simulated") or c.get("simulated") else "ค่าจริง",
                     "สาขารายจังหวัด": "ค่าจริง" if c["short"] == "JIB" else "จำลอง", "ราคารายรุ่น": "จำลอง", "แหล่งอ้างอิง": f"{len(c.get('src', []))} แหล่ง"})
    ui.table(pd.DataFrame(rows))
    pf = RVL.presence(RV)
    st.markdown(f"แบรนด์ที่วางขาย: มีหลักฐานจริง {int((~pf['simulated']).sum()) if 'simulated' in pf else len(pf)} ช่อง จาก {len(pf)} ช่อง ที่เหลือเป็นข้อมูลจำลอง · "
                f"รายชื่อสาขา JIB ดึงได้ {len(RV['jib_branches'])} จาก {RV['jib_total_stated']} สาขา · เก็บข้อมูล {RV['asof']}")
    ui.explain("ข้อมูลระดับบริษัทเป็นค่าจริง ข้อมูลละเอียดกว่านั้นเกือบทั้งหมดเป็นข้อมูลจำลอง", what="ตารางบอกว่าช่องไหนจริง ช่องไหนจำลอง",
               so="ใช้เทียบภาพกว้างได้ ใช้ตัดสินเรื่องละเอียดไม่ได้", now="อัปเดตตัวเลขทุกไตรมาส (แก้ที่ pipeline/build_rivals.py)")


def _sum(D, RV, sim, ct, ov):
    co = _co(RV)
    npm = {c: co[c]["net_profit_mb"] / co[c]["revenue_mb"] * 100 for c in CHAINS}
    gr = {c: co[c]["growth_pct"] for c in CHAINS}
    _head("สรุปเทียบ 5 ร้านใน 4 ข้อ", "prop")
    st.markdown(f"""
1. **ขนาด:** {max(CHAINS, key=lambda c: co[c]['revenue_mb'])} ใหญ่สุด รายได้มากกว่าอีก 4 ร้านรวมกัน
2. **กำไร:** {max(npm, key=npm.get)} กำไรสุทธิสูงสุด {max(npm.values()):.1f}% · {min(npm, key=npm.get)} ต่ำสุด {min(npm.values()):.1f}%
3. **การเติบโต:** {max(gr, key=gr.get)} โตเร็วสุด {max(gr.values()):.1f}%
4. **สาขาตัวอย่าง (จำลอง):** {sim['npm_pct'].idxmax()} กำไรสุทธิเฉลี่ยสูงสุด {sim['npm_pct'].max():.1f}% · {sim['npm_pct'].idxmin()} ต่ำสุด {sim['npm_pct'].min():.1f}%""")


def _prob(D, RV, sim, ct, ov):
    _head("ปัญหาร่วมของทั้ง 5 ร้าน: แข่งกันลดราคาและผ่อนนาน", "prop")
    did = D["R"]["did"]
    st.markdown(f'<div class="dc-card" style="border-left:6px solid {C["warn"]}"><b>ปัญหา:</b> ทุกร้านแข่งโปรผ่อน 0% และลดราคาช่วงเปิดสาขา/งานมหกรรม สาขาตัวอย่างที่จัดโปรยอดขึ้น {did["uplift_pct"]:.0f}% แต่กำไรลดเหลือ {did["margin_treated_post"]:.1f}%'
                f'<div><b>แนวทาง:</b> จำกัดโปรลดราคา ผ่อนนานเฉพาะรุ่นกำไรสูง เน้นบริการ {ui.tag("prop")}</div><div><b>ผู้รับผิดชอบ:</b> ฝ่ายการตลาด + บัญชีของแต่ละร้าน · <b>กำหนด:</b> 90 วัน</div></div>',
                unsafe_allow_html=True)


def _inv(D, RV, sim, ct, ov):
    _head("ผลการจัดกลุ่มสาขา แยกตามร้าน (ไม่เปลี่ยนคะแนน)", "calc")
    t = pd.crosstab(ov["chain"], ov["การตัดสินใจ"]).reindex(CHAINS).fillna(0).astype(int)
    t.columns = [f"{DEC_SHAPES[c]} {c}" for c in t.columns]
    ui.table(t.reset_index().rename(columns={"chain": "ร้าน"}))
    g = ov.groupby("การตัดสินใจ")["rivals"].mean().round(0)
    st.caption("จำนวนสาขาร้านอื่นในจังหวัดเฉลี่ย: " + " · ".join(f"{DEC_SHAPES[d]} {d} {v:,.0f}" for d, v in g.items()))
    ui.explain("ทุกร้านมีทั้งสาขาที่ควรลงทุนเพิ่มและสาขาที่ควรปรับ", what="ตารางนับจำนวนสาขาในแต่ละกลุ่มของแต่ละร้าน",
               so="ร้านที่มีสาขากลุ่ม ▼ มาก ควรตรวจต้นทุนก่อนขยาย", now="เลือกตัวกรองร้านด้านบนเพื่อดูรายชื่อสาขา", limit="7 สาขาต่อร้าน เป็นข้อมูลจำลอง")


def _scen(D, RV, sim, ct, ov):
    _head("สถานการณ์: ร้านอื่นลดราคาหนัก (สมมติฐาน)", "prop")
    st.caption("โมเดลง่าย ๆ ใช้ฝึกคิด ทุกตัวเลขในแถบเลื่อนเป็นสมมติฐาน")
    who = st.selectbox("ร้านที่ถูกแข่ง", CHAINS, key="pw_who")
    c = st.columns(4)
    gap = c[0].slider("ร้านอื่นลดราคากว่า (%)", 0, 30, 10, 1, key="pw_gap")
    loss = c[1].slider("ยอดที่เสียเมื่อราคาห่าง 10% (% ของยอด)", 0, 20, 6, 1, key="pw_loss")
    share = c[2].slider("สัดส่วนสินค้าที่ถูกแข่ง (%)", 5, 100, 40, 5, key="pw_share")
    resp = c[3].slider("ลดราคาสู้กลับ (%)", 0, 30, 5, 1, key="pw_resp")
    me = sim.loc[who]
    rev, gp, npf = me["revenue"] / 1e6, me["gross_profit"] / 1e6, me["net_profit"] / 1e6
    lost = rev * share / 100 * (gap / 10 * loss / 100)
    a = npf - lost * (gp / rev)
    b = npf - rev * share / 100 * resp / 100
    ui.table(pd.DataFrame([["ตอนนี้", rev, npf], ["ไม่สู้ราคา (เสียยอด)", rev - lost, a], [f"ลดราคาสู้ {resp}%", rev - rev * share / 100 * resp / 100, b]],
                          columns=["สถานการณ์", "ยอดขาย (ล้านบาท)", "กำไรสุทธิ (ล้านบาท)"]).round(1))
    ch.show(ch.bar(["ตอนนี้", "ไม่สู้ราคา", "ลดราคาสู้"], {"กำไรสุทธิ (ล้านบาท)": [npf, a, b]}, y="ล้านบาท", h=300, fmt=",.1f", colors=[CHAIN_COLORS[who]] * 3))
    ui.explain(f"{who} (สาขาตัวอย่าง): ไม่สู้เหลือกำไร ฿{a:,.1f} ล้าน ลดราคาสู้เหลือ ฿{b:,.1f} ล้าน จาก ฿{npf:,.1f} ล้าน",
               so="ถ้าสองทางเสียหายใกล้กัน ลดเฉพาะบางรุ่นคุ้มกว่าลดทั้งร้าน", now="ลองเลื่อนแถบเพื่อหาจุดที่การลดราคาสู้ไม่คุ้ม",
               method="ยอดที่เสีย = ยอดขาย × สัดส่วนที่ถูกแข่ง × (ราคาห่าง ÷ 10 × อัตราเสีย)", limit="ไม่รวมลูกค้าย้ายกลับ ฤดูกาล และการสู้กลับซ้ำ")


def _tab(D, RV, sim, ct, ov):
    _head("ตารางข้อมูล 5 ร้าน")
    t = st.tabs(["ขนาดและกำไร", "สาขารายจังหวัด", "แบรนด์ที่วางขาย", "ราคา (จำลอง)"])
    with t[0]:
        ui.table(ct.round(2))
    with t[1]:
        ui.table(RVL.prov_all(RV).drop(columns=["lat", "lon"]).rename(columns={"store": "ร้าน", "province": "จังหวัด", "region": "ภูมิภาค", "n": "สาขา", "simulated": "จำลอง"}))
    with t[2]:
        ui.table(RVL.presence(RV).drop(columns=["src"]))
    with t[3]:
        ui.table(RVL.price_table(RV))


def _exp(D, RV, sim, ct, ov):
    _head("ดาวน์โหลดข้อมูล 5 ร้าน")
    c = st.columns(4)
    with c[0]:
        ui.dl("ขนาดและกำไร (CSV)", _csv(ct), "chains_company.csv", "text/csv", key="rv_x1")
    with c[1]:
        ui.dl("สาขารายจังหวัด (CSV)", _csv(RVL.prov_all(RV)), "chains_branches_by_province.csv", "text/csv", key="rv_x2")
    with c[2]:
        ui.dl("แบรนด์ที่วางขาย (CSV)", _csv(RVL.presence(RV)), "chains_brand_presence.csv", "text/csv", key="rv_x3")
    with c[3]:
        ui.dl("ราคาจำลอง (CSV)", _csv(RVL.price_table(RV)), "chains_price_sim.csv", "text/csv", key="rv_x4")
    st.caption(f"ข้อมูลเก็บเมื่อ {RV['asof']} · ทุกไฟล์มีคอลัมน์บอกว่าแถวไหนเป็นข้อมูลจำลอง")


def _guide(D, RV, sim, ct, ov):
    _head("คำศัพท์เรื่องการเทียบ 5 ร้าน", "prop")
    st.markdown("""
- **ค่าจริง (ป้ายเขียว):** ตัวเลขบริษัทจากแหล่งสาธารณะ มีลิงก์และปีกำกับ
- **ข้อมูลจำลอง (ป้ายส้ม):** สาขาตัวอย่าง 35 แห่ง และช่องที่หาข้อมูลจริงไม่เจอ (เช่น งบ JIB ราคารายรุ่น)
- **จุดขาย/สาขา:** แต่ละร้านนับไม่เหมือนกัน (แฟรนไชส์ ร้านมือถือ ตู้คอนเทนเนอร์)
- **รูปทรงประจำร้าน:** ● JIB · ■ Banana IT · ◆ IT City · ▣ Advice · ◉ Jaymart (คนละชุดกับ ▲■◆▼ ของการตัดสินใจสาขา)""")


BLOCKS = {"home": _home, "stats": _stats, "rank": _rank, "branch": _branch, "time": _time, "trend": _trend, "cust": _cust, "price": _price, "fin": _fin,
          "map": _map, "qual": _qual, "sum": _sum, "prob": _prob, "inv": _inv, "scen": _scen, "tab": _tab, "exp": _exp, "guide": _guide}
