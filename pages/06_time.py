"""หน้า 6 ช่วงเวลาและยอดขาย: ฤดูกาล เหตุการณ์ วันและชั่วโมง ช่องทางขาย"""
import numpy as np
import pandas as pd
import streamlit as st

from core import rv_ui

from core import charts as ch, live as L, ui
from core.config import CHANNELS, COLORS as C, DAYS_TH, TH_MONTHS
from core.data import apply_filters

D = ui.intro("time")
f = ui.filters(period=False, note="ฤดูกาลต้องใช้ครบ 36 เดือน จึงไม่ใช้ตัวกรองช่วงเวลา (ยกเว้นแผนที่ความร้อนใช้ 12 เดือนล่าสุด)")
s = L.monthly(D, f)
if s.sum() == 0 or len(s) < 24:
    ui.empty()
    st.stop()
idx = pd.to_datetime(pd.Index(s.index))
mm = pd.Series(s.values, index=idx)


def season_index(m):
    fy = np.where(m.index.month >= 11, m.index.year + 1, m.index.year)
    ratio = m / m.groupby(fy).transform("mean")
    si = ratio.groupby(m.index.month).mean()
    return si / si.mean()


def uplift(months_):
    ups = []
    for t_ in mm.index:
        p, n = t_ - pd.DateOffset(months=1), t_ + pd.DateOffset(months=1)
        if t_.month in months_ and p in mm.index and n in mm.index:
            ups.append(mm[t_] / ((mm[p] + mm[n]) / 2) - 1)
    return float(np.mean(ups)) * 100 if ups else np.nan


t = st.tabs([x[1] for x in D["C"]["pages"]["time"]["tabs"]])
with t[0], ui.safe_section("ดัชนีฤดูกาล"):
    ui.card_head(D, "t_m")
    si = season_index(mm)
    order = [11, 12, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
    v = si.reindex(order)
    ch.show(ch.bar([TH_MONTHS[m - 1] for m in order], {"ดัชนี": v.values}, y="ดัชนี (เฉลี่ย = 1.00)", h=360, fmt=".2f",
                   colors=["#4C9A2A" if x >= 1.05 else "#E8710A" if x < .95 else C["primary"] for x in v.values]))
    top3 = ", ".join(TH_MONTHS[m - 1] for m in si.sort_values(ascending=False).index[:3])
    ui.explain_key(D, "t_m", short=f"ขายดีสุด {top3} · เงียบสุด {TH_MONTHS[si.idxmin() - 1]} (ดัชนี {si.min():.2f})", method="ยอดแต่ละเดือนหารค่าเฉลี่ยของปีบัญชีเดียวกัน แล้วเฉลี่ย 3 ปี")
with t[2], ui.safe_section("เหตุการณ์"):
    ui.card_head(D, "t_ev")
    ev = pd.DataFrame([["งานมหกรรมไอที (มี.ค. ส.ค. ต.ค.)", uplift([3, 8, 10]), "จัดโปรรุ่นกำไรดีในงาน เตรียมสต็อกล่วงหน้า 6 สัปดาห์"],
                       ["เปิดเทอม (พ.ค.-มิ.ย.)", uplift([5, 6]), "จับคู่โน้ตบุ๊ก+อุปกรณ์เสริม ให้สาขามหาวิทยาลัย"],
                       ["สงกรานต์ (เม.ย.)", uplift([4]), "ลดพนักงานกะ จัดล้างสต็อกออนไลน์"]],
                      columns=["เหตุการณ์", "ยอดต่างจากเดือนข้างเคียง %", "ควรทำ"])
    ui.table(ev.round(1))
    ch.show(ch.hbar(ev["เหตุการณ์"], ev["ยอดต่างจากเดือนข้างเคียง %"], "%", colors=[C["good"] if x > 0 else C["bad"] for x in ev.iloc[:, 1]], fmt="{:+.1f}"))
    ui.explain_key(D, "t_ev", short=f"งานมหกรรมไอทีดันยอด {ev.iloc[0, 1]:+.0f}% เปิดเทอม {ev.iloc[1, 1]:+.0f}% สงกรานต์ {ev.iloc[2, 1]:+.0f}%",
                   method="ยอดเดือนที่มีเหตุการณ์ เทียบค่าเฉลี่ยเดือนก่อนและเดือนหลัง")
with t[1], ui.safe_section("วันและชั่วโมง"):
    ui.card_head(D, "t_h")
    o = D["orders"]
    br = D["branch"].set_index("branch_id")
    o = o[o.month >= "2025-11-01"].assign(region=lambda x: x.branch_id.map(br.region), btype=lambda x: x.branch_id.map(br.type))
    o = apply_filters(o, dict(f, brands=[]), period=False)
    if o.empty:
        ui.empty()
    else:
        hm = o.groupby(["weekday", "hour"]).size().unstack(fill_value=0).reindex(index=range(7), columns=range(8, 23), fill_value=0)
        ch.show(ch.heat((hm / max(hm.values.max(), 1)).round(2).values, [f"{h}:00" for h in hm.columns], DAYS_TH, h=360, zmin=0, zmax=1,
                        scale=[[0, "#FFFFFF"], [1, "#0B7A6F"]], text=False))
        pk = hm.stack().idxmax()
        ui.explain_key(D, "t_h", short=f"ใบเสร็จมากสุดวัน{DAYS_TH[pk[0]]} {pk[1]}:00 น. · ช่วงเย็น 16-19 น. หนาแน่นทุกวัน", n=f"{len(o):,} ใบเสร็จตัวอย่าง")
with t[3], ui.safe_section("ช่องทาง"):
    ui.card_head(D, "t_ch")
    fa = apply_filters(D["fact"], dict(f, channels=[], period="all"))
    y = np.where(fa.month >= "2025-11-01", "ปีล่าสุด", np.where(fa.month >= "2024-11-01", "ปีก่อน", "ปีแรก"))
    sh = fa.groupby([y, fa.channel]).revenue.sum().unstack().reindex(index=["ปีแรก", "ปีก่อน", "ปีล่าสุด"], columns=CHANNELS).fillna(0)
    sh = sh.div(sh.sum(axis=1), axis=0) * 100
    ch.show(ch.bar(sh.index, {c: sh[c] for c in CHANNELS}, y="% ของยอดขาย", barmode="stack", h=340, fmt=".0f"))
    ui.explain_key(D, "t_ch", short=f"ออนไลน์เพิ่มจาก {sh.iloc[0]['ออนไลน์']:.0f}% เป็น {sh.iloc[-1]['ออนไลน์']:.0f}% ของยอดขาย หน้าร้านลดเหลือ {sh.iloc[-1]['หน้าร้าน']:.0f}%")
rv_ui.block(D, "time")
ui.footer()
