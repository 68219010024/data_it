"""หน้า 11 แผนที่และทำเล: สาขาบนแผนที่ สาขาแย่งลูกค้ากัน และคะแนนทำเลสาขาใหม่"""
import pandas as pd
import streamlit as st

from core import rv_ui

from core import charts as ch, ui
from core.config import COLORS as C

D = ui.intro("map")
f = ui.filters(brand=False, channel=False, period=False)
R = D["R"]
br = D["branch"].merge(D["bs"][["branch_id", "รายได้", "กำไรสุทธิ%", "การตัดสินใจ"]], on="branch_id")
if f["regions"]:
    br = br[br.region.isin(f["regions"])]
if f["types"]:
    br = br[br.type.isin(f["types"])]
t = st.tabs([x[1] for x in D["C"]["pages"]["map"]["tabs"]])
with t[0], ui.safe_section("แผนที่"):
    ui.card_head(D, "m_map")
    show_c = st.toggle("แสดงทำเลที่น่าเปิด 3 อันดับแรก (◎)", value=True, key="map_cand")
    cand = pd.DataFrame(R["cand"]).head(3).assign(name=lambda x: "◎ " + x["name"] + " (คะแนน " + x["score"].astype(str) + ")")
    br = br.assign(label=br["name"] + " · " + br["การตัดสินใจ"] + " · ยอด ฿" + (br["รายได้"] / 1e6).round(0).astype(int).astype(str) + " ล้าน · กำไร " + br["กำไรสุทธิ%"].round(1).astype(str) + "%")
    if br.empty:
        ui.empty()
    else:
        ch.show(ch.map_points(br, text="label", color_col="การตัดสินใจ", size_col="รายได้", extra=cand if show_c else None))
    ui.dec_legend()
    ui.explain_key(D, "m_map", n=f"{len(br)} สาขา")
with t[1], ui.safe_section("แย่งลูกค้า"):
    ui.card_head(D, "m_cn")
    cn = R["cann"]
    rows = pd.DataFrame([["รังสิต (หลังเปิดดอนเมือง มี.ค. 2568)", cn[0]["victim_change_pct"], cn[0]["control_change_pct"], cn[0]["effect_pct"]],
                         ["เชียงใหม่-นิมมาน (หลังเปิดสาขาใหม่ในเมือง)", cn[1]["victim_change_pct"], cn[1]["control_change_pct"], cn[1]["effect_pct"]]],
                        columns=["สาขาเดิม", "ยอดเปลี่ยน 6 เดือน %", "สาขาเทียบ %", "ผลสุทธิ %"])
    ch.show(ch.bar(rows["สาขาเดิม"], {"สาขาเดิม": rows["ยอดเปลี่ยน 6 เดือน %"], "สาขาเทียบ (ไม่มีสาขาใหม่ใกล้)": rows["สาขาเทียบ %"]}, y="%", h=320))
    ui.table(rows.round(1))
    ui.explain_key(D, "m_cn", method="เทียบยอด 6 เดือนก่อน-หลังเปิดสาขาใหม่ กับสาขากรุงเทพฯ อื่นในช่วงเดียวกัน (difference-in-differences)")
with t[2], ui.safe_section("คะแนนทำเล"):
    ui.card_head(D, "m_site")
    st.caption("ปรับน้ำหนักได้: คะแนน = ประชากร + รายได้ครัวเรือน + ระยะห่างจากสาขาเดิม − คู่แข่ง (ดัชนีประชากร/รายได้เป็นข้อมูลจำลอง)")
    c = st.columns(4)
    w1 = c[0].slider("ประชากร", 0, 50, 35, 5, key="ws1")
    w2 = c[1].slider("รายได้ครัวเรือน", 0, 50, 25, 5, key="ws2")
    w3 = c[2].slider("ห่างสาขาเดิม", 0, 50, 25, 5, key="ws3")
    w4 = c[3].slider("หักคู่แข่ง", 0, 50, 15, 5, key="ws4")
    cd = pd.DataFrame(R["cand"])
    cd["คะแนนทำเล"] = (w1 * cd["pop"] + w2 * cd["inc"].clip(upper=115) / 115 * 100 + w3 * cd["dist"].clip(upper=120) / 120 * 100 - w4 * cd["comp"] * 25) / 100
    cd = cd.sort_values("คะแนนทำเล", ascending=False)
    out = cd.rename(columns={"name": "ทำเล", "pop": "ประชากร (ดัชนี)", "inc": "รายได้ครัวเรือน (ดัชนี)", "dist": "ห่างสาขาเดิม (กม.)", "comp": "คู่แข่งหลัก"})
    out.insert(0, "#", range(1, len(out) + 1))
    ui.table(out[["#", "ทำเล", "ประชากร (ดัชนี)", "รายได้ครัวเรือน (ดัชนี)", "ห่างสาขาเดิม (กม.)", "คู่แข่งหลัก", "คะแนนทำเล"]].round(1))
    ch.show(ch.hbar(cd["name"], cd["คะแนนทำเล"], "", colors=[C["highlight"] if i < 3 else C["primary"] for i in range(len(cd))]))
    ui.explain_key(D, "m_site", short=f"ทำเลอันดับ 1 ตามน้ำหนักนี้: {cd.iloc[0]['name']} ({cd.iloc[0]['คะแนนทำเล']:.1f}) ตามด้วย {cd.iloc[1]['name']} และ {cd.iloc[2]['name']}")
rv_ui.block(D, "map")
ui.footer()
