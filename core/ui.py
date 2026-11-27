"""ส่วนหน้าตาที่ใช้ร่วมกันทุกหน้า: ธีม แอนิเมชัน หัว/ท้ายเว็บ เมนูไอคอน ตัวกรอง การ์ดอธิบาย ไฮไลท์

ปรับการตกแต่ง:
- สีทั้งเว็บ: core/config.py (COLORS, DEC_COLORS) และ .streamlit/config.toml
- ฟอนต์: บรรทัด @import ใน THEME_CSS (Kanit + Sarabun จาก Google Fonts)
- แอนิเมชัน: ส่วน @keyframes ใน THEME_CSS (อยู่ใน @media prefers-reduced-motion จึงปิดเองเมื่อผู้ใช้ตั้งลดการเคลื่อนไหว)
- เมนูไอคอน: _nav_css() ด้านล่าง และ core/nav.py (ชื่อกลุ่ม ไอคอน ลำดับหน้า)
- ข้อความทุกการ์ด (สรุปสั้น พูดให้ง่าย What/So What/Now What): data/content.json
"""
from __future__ import annotations

import html
import re
import traceback
from contextlib import contextmanager

import streamlit as st

from . import nav as NAV
from .config import (APP_SUBTITLE, APP_TITLE, BRANDS, CHAINS, CHANNELS, COLORS as C, DEC_COLORS, DEC_SHAPES, DEFAULTS, GLOSSARY,
                     HL_KIND, PERIODS, REGIONS, STRIPE, TAGS)
from .data import DataError, data_asof, filter_text, load_all

THEME_CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Kanit:wght@500;600&family=Sarabun:wght@400;600;700&display=swap');
html, body, [class*="css"], .stMarkdown, .stText, button, input, select, textarea {{ font-family: 'Sarabun', 'Leelawadee UI', 'Tahoma', sans-serif; }}
h1, h2, h3, h4 {{ font-family: 'Kanit', 'Sarabun', sans-serif !important; color: {C['navy']}; }}
.block-container {{ padding-top: 3.4rem; max-width: 1320px; }}
header[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stSidebarNav"], [data-testid="stSidebarCollapsedControl"] {{ display:none; }}
.dc-top {{ background:linear-gradient(120deg,{C['navy']} 0%,#13396E 55%,#1E4D9B 100%); background-size:200% 200%; color:#fff; border-radius:16px 16px 0 0;
          padding:16px 22px 30px; position:relative; overflow:hidden; display:flex; flex-wrap:wrap; gap:14px; align-items:center; justify-content:space-between; }}
.dc-top .bar4 {{ position:absolute; left:0; right:0; bottom:0; height:5px; display:flex; }} .dc-top .bar4 > i {{ flex:1; }}
.dc-top .road {{ position:absolute; left:0; right:0; bottom:6px; height:22px; overflow:hidden; pointer-events:none; }}
.dc-top .runner {{ position:absolute; left:0; top:0; display:flex; gap:8px; align-items:center; color:#fff; font-size:.78rem; white-space:nowrap; }}
.dc-top .runner.r2 {{ color:#F59E0B; }}
.dc-logo {{ width:52px; height:52px; border-radius:14px; background:#fff; color:{C['navy']}; display:flex; align-items:center; justify-content:center; flex:none; }}
.dc-brand {{ display:flex; gap:14px; align-items:center; min-width:0; z-index:1; }}
.dc-brand .t {{ font-family:'Kanit','Sarabun',sans-serif; font-size:1.4rem; font-weight:600; line-height:1.2; color:#fff; }}
.dc-brand .s {{ font-size:.86rem; color:#B8C7E0; }}
.dc-pill {{ display:inline-block; border-radius:999px; padding:4px 12px; font-size:.8rem; margin:2px 0 2px 6px; }}
.dc-pill.a {{ background:rgba(255,255,255,.12); border:1px solid rgba(255,255,255,.25); color:#fff; }}
.dc-pill.b {{ background:#F59E0B; color:#3A2400; font-weight:700; }}
.dc-crumb {{ font-size:.9rem; color:{C['muted']}; display:flex; gap:6px; align-items:center; flex-wrap:wrap; padding-top:6px; }}
.dc-crumb b {{ color:{C['navy']}; }} .dc-crumb .cur {{ color:{C['primary']}; background:#E6ECF7; border-radius:999px; padding:1px 12px; }}
.dc-ptitle h1 {{ margin:6px 0 0; font-size:1.75rem; }} .dc-ptitle .d {{ color:{C['muted']}; font-size:.95rem; }}
.dc-ask {{ background:linear-gradient(120deg,#E8F5F2,#EEF3FB); border:1px solid #BFE0DA; border-radius:14px; padding:12px 18px; margin:6px 0 12px; }}
.dc-ask .k {{ font-size:.8rem; color:{C['teal']}; font-weight:700; }}
.dc-ask .q {{ font-family:'Kanit','Sarabun',sans-serif; font-size:1.2rem; font-weight:600; color:{C['navy']}; }}
.dc-ask .a {{ font-size:1rem; }}
.dc-hlc {{ background:#fff; border:1px solid {C['border']}; border-radius:12px; padding:12px 14px; min-height:120px; position:relative; overflow:hidden; }}
.dc-hlc .k {{ display:inline-block; font-size:.8rem; font-weight:700; padding:2px 10px; border-radius:999px; }}
.dc-hlc .t {{ font-family:'Kanit','Sarabun',sans-serif; font-size:1.05rem; font-weight:600; color:{C['navy']}; margin-top:4px; }}
.dc-hlc .d {{ font-size:.9rem; color:{C['muted']}; }}
.dc-plain {{ background:{C['highlight_bg']}; border-left:4px solid {C['highlight']}; border-radius:8px; padding:9px 14px; margin:4px 0 8px; font-size:.96rem; }}
.dc-gloss {{ background:#F1F5F9; border-left:5px solid {C['primary']}; border-radius:10px; padding:10px 16px; margin:4px 0 12px; font-size:.94rem; }}
.dc-hero {{ position:relative; overflow:hidden; border-radius:20px; background:linear-gradient(120deg,{C['navy']},{C['primary']}); color:#fff; padding:22px 28px 16px; margin:6px 0 14px; }}
.dc-hero .h {{ font-family:'Kanit','Sarabun',sans-serif; font-size:1.7rem; font-weight:600; line-height:1.25; color:#fff; }}
.dc-hero .p {{ color:#D6E2F5; font-size:1rem; max-width:780px; }}
.dc-stripe {{ display:flex; height:6px; border-radius:3px; overflow:hidden; margin:4px 0 12px; }} .dc-stripe > div {{ flex:1; }}
.dc-card {{ background:{C['card']}; border:1px solid {C['border']}; border-radius:14px; padding:14px 18px; box-shadow:0 2px 8px rgba(11,37,69,.08); margin-bottom:10px; }}
.dc-kpi .lab {{ font-size:.88rem; color:{C['muted']}; }}
.dc-kpi .val {{ font-family:'Kanit','Sarabun',sans-serif; font-size:1.85rem; font-weight:600; line-height:1.2; }}
.dc-kpi .sub {{ font-size:.86rem; color:{C['muted']}; }}
.dc-tag {{ display:inline-block; padding:1px 10px; border-radius:999px; font-size:.76rem; font-weight:700; }}
.dc-dec {{ display:inline-flex; gap:4px; align-items:center; padding:2px 10px; border-radius:999px; font-size:.85rem; font-weight:700; color:#fff; }}
.dc-src {{ font-size:.8rem; color:{C['muted']}; border-top:1px dashed {C['border']}; padding-top:4px; margin-top:2px; }}
.dc-read {{ font-size:.85rem; color:{C['muted']}; }}
.dc-foot {{ background:{C['navy']}; color:#DCE6F5; border-radius:14px; padding:20px 22px; margin-top:28px; font-size:.9rem; }}
.dc-foot b {{ color:#fff; font-family:'Kanit','Sarabun',sans-serif; }}
.dc-col {{ background:#fff; border:1px solid {C['border']}; border-radius:12px; padding:14px 16px; }}
.dc-col .it {{ border-top:1px solid #E3E7EC; padding-top:8px; margin-top:8px; }}
div[data-testid="stMetric"] {{ background:#fff; border:1px solid {C['border']}; border-radius:12px; padding:10px 14px; }}
.stButton > button, .stDownloadButton > button {{ min-height:44px; border-radius:8px; transition: background-color .15s, transform .12s, box-shadow .15s; }}
.stButton > button:active, .stDownloadButton > button:active {{ transform: scale(.97); }}
button[data-baseweb="tab"] p {{ font-size:.98rem; font-weight:600; }}
@media (prefers-reduced-motion: no-preference) {{
  @keyframes dcUp {{ from {{ opacity:0; transform:translateY(14px); }} to {{ opacity:1; transform:none; }} }}
  @keyframes dcWipe {{ from {{ transform:scaleX(0); }} to {{ transform:scaleX(1); }} }}
  @keyframes dcDrive {{ 0% {{ transform:translateX(-25%); }} 100% {{ transform:translateX(110vw); }} }}
  @keyframes dcDriveBack {{ 0% {{ transform:translateX(110vw) scaleX(-1); }} 100% {{ transform:translateX(-25%) scaleX(-1); }} }}
  @keyframes dcPulse {{ 0% {{ box-shadow:0 0 0 0 rgba(255,255,255,.55); }} 100% {{ box-shadow:0 0 0 14px rgba(255,255,255,0); }} }}
  @keyframes dcBg {{ 0% {{ background-position:0% 50%; }} 50% {{ background-position:100% 50%; }} 100% {{ background-position:0% 50%; }} }}
  @keyframes dcShine {{ 0% {{ left:-40%; }} 100% {{ left:140%; }} }}
  @keyframes dcPop {{ 0% {{ transform:scale(.6); opacity:0; }} 70% {{ transform:scale(1.08); opacity:1; }} 100% {{ transform:scale(1); }} }}
  @keyframes dcDash {{ to {{ stroke-dashoffset:0; }} }}
  .dc-top {{ animation: dcBg 14s ease-in-out infinite; }}
  .dc-logo {{ animation: dcPulse 2.2s ease-out infinite; }}
  .dc-top .runner {{ animation: dcDrive 13s linear infinite; }}
  .dc-top .runner.r2 {{ animation: dcDriveBack 19s linear infinite; animation-delay:-6s; }}
  .dc-card, .dc-hlc, .dc-ask, .dc-col, div[data-testid="stMetric"], div[data-testid="stPlotlyChart"] {{ animation: dcUp .45s ease-out both; }}
  .dc-card, .dc-hlc, div[data-testid="stMetric"] {{ transition: transform .18s, box-shadow .18s; }}
  .dc-card:hover, .dc-hlc:hover, div[data-testid="stMetric"]:hover {{ transform: translateY(-3px); box-shadow:0 8px 20px rgba(11,37,69,.16); }}
  .dc-hlc::after {{ content:''; position:absolute; top:0; bottom:0; width:30%; left:-40%; background:linear-gradient(90deg,transparent,rgba(255,255,255,.7),transparent); animation: dcShine 2.8s 1s ease-in-out 2; }}
  .dc-hlc .k, .dc-dec {{ animation: dcPop .5s ease-out both; }}
  .dc-stripe {{ transform-origin:left; animation: dcWipe .7s ease-out both; }}
  .dc-hero .draw {{ stroke-dasharray:1; stroke-dashoffset:1; animation: dcDash 1.6s .2s ease-out forwards; }}
  .dc-hero, .dc-plain, .dc-gloss, .dc-ptitle {{ animation: dcUp .5s ease-out both; }}
  div[data-testid="stColumn"]:nth-child(2) .dc-card, div[data-testid="stColumn"]:nth-child(2) .dc-hlc {{ animation-delay:.08s; }}
  div[data-testid="stColumn"]:nth-child(3) .dc-card, div[data-testid="stColumn"]:nth-child(3) .dc-hlc {{ animation-delay:.16s; }}
  div[data-testid="stColumn"]:nth-child(4) .dc-card {{ animation-delay:.24s; }}
}}
</style>
"""


def _nav_css() -> str:
    """แถบเมนูไอคอน: ปุ่มของ Streamlit (st.page_link) ตกแต่งด้วย CSS และใส่ไอคอน Lucide ผ่าน mask"""
    P, N = C["primary"], C["navy"]
    css = ["<style>",
           ".st-key-dcnav { background:#fff; border:1px solid #DDE2E8; border-top:0; border-radius:0 0 16px 16px;"
           " box-shadow:0 6px 16px rgba(11,37,69,.07); padding:12px 14px 10px; margin-bottom:4px; gap:8px; }",
           ".st-key-dcnav a[data-testid='stPageLink-NavLink'] { display:flex; align-items:center; gap:10px; min-height:56px;"
           " padding:6px 12px 6px 10px; border-radius:14px; border:2px solid #DDE2E8; background:#fff; color:%s;"
           " transition:background-color .18s, color .18s, border-color .18s, transform .15s, box-shadow .18s; text-decoration:none; }" % N,
           ".st-key-dcnav a[data-testid='stPageLink-NavLink'] * { color:inherit !important; }",
           ".st-key-dcnav a[data-testid='stPageLink-NavLink'] p { font-family:'Kanit','Sarabun',sans-serif; font-size:.98rem; font-weight:600; line-height:1.2; margin:0; }",
           ".st-key-dcnav a[data-testid='stPageLink-NavLink']:hover { background:#EAF0FA; border-color:%s; color:%s; transform:translateY(-1px); }" % (P, P),
           ".st-key-dcnav a[data-testid='stPageLink-NavLink']:active { transform:scale(.97); }",
           ".st-key-dcnav a[data-testid='stPageLink-NavLink']::before { order:-2; content:''; width:26px; height:26px; border-radius:50%%;"
           " flex:none; display:flex; align-items:center; justify-content:center; font-size:.8rem; font-weight:700; background:#E6ECF7; color:%s; }" % P,
           ".st-key-dcnav a[data-testid='stPageLink-NavLink']::after { order:-1; content:''; width:22px; height:22px; flex:none; background:currentColor; }",
           "[class*='st-key-navon_'] a[data-testid='stPageLink-NavLink'] { background:%s; border-color:%s; color:#fff; box-shadow:0 6px 14px rgba(30,77,155,.35); }" % (P, P),
           "[class*='st-key-navon_'] a[data-testid='stPageLink-NavLink']:hover { background:#173F80; border-color:#173F80; color:#fff; }",
           ".st-key-dcnav a[data-testid='stPageLink-NavLink']::before { display:none !important; }",
           ".st-key-dcsub { background:%s; border-radius:12px; padding:6px 8px; gap:6px; }" % C["bg"],
           ".st-key-dcsub a[data-testid='stPageLink-NavLink'] { min-height:40px; padding:0 10px; border-radius:999px; border:1px solid #C9D1DB; background:#fff; color:%s; }" % C["ink"],
           ".st-key-dcsub a[data-testid='stPageLink-NavLink']::before, .st-key-dcsub a[data-testid='stPageLink-NavLink']::after { display:none; }",
           ".st-key-dcsub a[data-testid='stPageLink-NavLink'] p { font-family:'Sarabun',sans-serif; font-size:.9rem; font-weight:400; }",
           ".st-key-dcsub a[data-testid='stPageLink-NavLink']:hover { background:#EAF0FA; border-color:%s; color:%s; }" % (P, P),
           "[class*='st-key-subon_'] a[data-testid='stPageLink-NavLink'], [class*='st-key-subon_'] a[data-testid='stPageLink-NavLink']:hover"
           " { background:%s; border-color:%s; color:#fff; }" % (N, N),
           "[class*='st-key-subon_'] a[data-testid='stPageLink-NavLink'] p { font-weight:700; }",
           "[class*='st-key-hlgo_'] a[data-testid='stPageLink-NavLink'] { min-height:36px; border:1px solid %s; border-radius:8px; padding:0 10px; }" % C["teal"],
           "[class*='st-key-hlgo_'] a[data-testid='stPageLink-NavLink'] p { color:#0B5F58; font-weight:600; font-size:.9rem; }"]
    for i, g in enumerate(NAV.GROUPS):
        u = NAV.data_uri(g[3])
        css.append(f".st-key-navon_{g[0]} a::after, .st-key-navoff_{g[0]} a::after {{ -webkit-mask:url(\"{u}\") center/contain no-repeat; mask:url(\"{u}\") center/contain no-repeat; }}")
    css.append("</style>")
    return "\n".join(css)


def stripe_html() -> str:
    return '<div class="dc-stripe">' + "".join(f'<div style="background:{c}"></div>' for c in STRIPE) + "</div>"


# ------------------------------------------------------------------ data
@st.cache_resource(show_spinner="กำลังโหลดข้อมูล... ครั้งแรกอาจใช้เวลา 3-8 วินาที")
def get_data():
    """โหลดครั้งเดียวต่อเซิร์ฟเวอร์ (ไม่คัดลอกซ้ำทุกครั้ง จึงเร็ว) ห้ามแก้ค่าใน DataFrame ที่ได้"""
    return load_all()


def data_or_stop():
    try:
        return get_data()
    except DataError as e:
        st.error(f"โหลดข้อมูลไม่สำเร็จ: {e}")
        st.stop()
    except Exception as e:  # noqa: BLE001
        st.error("โหลดข้อมูลไม่สำเร็จ ลองรีเฟรชหน้า ถ้ายังไม่หายให้ตรวจโฟลเดอร์ data/")
        with st.expander("รายละเอียดสำหรับทีม"):
            st.code(f"{e}")
        st.stop()


@contextmanager
def safe_section(name: str = "ส่วนนี้"):
    """ถ้าส่วนใดส่วนหนึ่งผิดพลาด ให้แสดงข้อความไทยแทนการล่มทั้งหน้า"""
    try:
        yield
    except Exception as e:  # noqa: BLE001
        if type(e).__name__ in ("StopException", "RerunException", "RerunData"):
            raise
        st.warning(f"{name} แสดงผลไม่สำเร็จ ลองกดล้างตัวกรอง หรือเปลี่ยนไปหน้าอื่นก่อน")
        with st.expander("รายละเอียดสำหรับทีม"):
            st.code(traceback.format_exc())


# ------------------------------------------------------------------ state / filters
def init_state(skip=()):
    for k, v in DEFAULTS.items():
        if k in skip:
            continue
        if k in st.session_state:
            st.session_state[k] = st.session_state[k]   # เขียนกลับ เพื่อให้ค่าคงอยู่ข้ามหน้า
        else:
            st.session_state[k] = list(v) if isinstance(v, list) else v


def reset_state():
    for k, v in DEFAULTS.items():
        if k != "easy":
            st.session_state[k] = list(v) if isinstance(v, list) else v


def full_mode() -> bool:
    return st.session_state.get("mode", "full") == "full"


def current_filters() -> dict:
    return dict(chains=st.session_state.get("f_chains") or [], brands=st.session_state.get("f_brands") or [], regions=st.session_state.get("f_regions") or [],
                types=st.session_state.get("f_types") or [], channels=st.session_state.get("f_channels") or [],
                period=st.session_state.get("f_period", "ltm"))


def filters(brand=True, channel=True, period=True, region=True, note=""):
    """แผงตัวกรอง ใช้ร่วมทุกหน้า (ค่าเก็บใน session_state จึงคงอยู่เมื่อเปลี่ยนหน้า) ว่าง = เลือกทั้งหมด"""
    init_state(skip=("easy",))
    D = get_data()
    types = sorted(D["branch"]["type"].unique().tolist())
    with st.expander("ตัวกรองข้อมูลและการตั้งค่า (ใช้กับทุกหน้า · ว่าง = ทั้งหมด)", expanded=False):
        c = st.columns(5)
        c[0].multiselect("ร้าน (5 เจ้า)", CHAINS, key="f_chains", disabled=not region, placeholder="ทุกร้าน")
        c[1].multiselect("แบรนด์", BRANDS, key="f_brands", disabled=not brand, placeholder="ทุกแบรนด์")
        c[2].multiselect("ภูมิภาค", REGIONS, key="f_regions", disabled=not region, placeholder="ทุกภูมิภาค")
        c[3].multiselect("ประเภทสาขา", types, key="f_types", disabled=not region, placeholder="ทุกประเภท")
        c[4].multiselect("ช่องทางขาย", CHANNELS, key="f_channels", disabled=not channel, placeholder="ทุกช่องทาง")
        d = st.columns([3, 2, 2])
        d[0].radio("ช่วงเวลา", list(PERIODS), key="f_period", horizontal=True, format_func=PERIODS.get, disabled=not period)
        d[1].radio("คำอธิบาย", ["full", "short"], key="mode", horizontal=True, format_func=lambda x: {"full": "เต็ม", "short": "สั้น"}[x])
        with d[2]:
            btn("ล้างตัวกรอง / คืนค่าเริ่มต้น", on_click=reset_state, key="reset_filters")
        msg = "ตัวกรองที่หน้านี้ไม่ใช้จะแสดงเป็นสีจาง" + (f" · {note}" if note else "")
        st.caption(msg)
    f = current_filters()
    if not brand:
        f["brands"] = []
    if not channel:
        f["channels"] = []
    if not region:
        f["regions"], f["types"], f["chains"] = [], [], []
    if not period:
        f["period"] = "ltm"
    if not (brand or channel or period or region):
        st.caption("หน้านี้เป็นผลวิเคราะห์ของทั้ง 5 ร้านรวม 12 เดือนล่าสุด ไม่เปลี่ยนตามตัวกรอง")
        return f
    st.caption(f"กำลังดู: {filter_text(f)}")
    return f


# ------------------------------------------------------------------ รองรับ Streamlit หลายรุ่น
def wide(fn, *a, **k):
    """เรียกคำสั่งแบบเต็มความกว้าง: รุ่นใหม่ใช้ width="stretch" รุ่นเก่าใช้ use_container_width=True"""
    try:
        return fn(*a, width="stretch", **k)
    except TypeError:
        return fn(*a, use_container_width=True, **k)
    except Exception as e:  # noqa: BLE001  StreamlitAPIException เมื่อรุ่นนั้นไม่รับ width="stretch"
        if type(e).__name__ in ("StopException", "RerunException", "RerunData"):
            raise
        return fn(*a, use_container_width=True, **k)


def btn(label, **k):
    return wide(st.button, label, **k)


def dl(label, data, file_name, mime, **k):
    return wide(st.download_button, label, data, file_name, mime, **k)


# ------------------------------------------------------------------ menu / header
def _link(path: str, label: str, help: str | None = None):
    """ปุ่มเมนู: ถ้าเปิดหน้าเดี่ยวโดยไม่ผ่าน app.py (เช่นตอนทดสอบ) ลิงก์จะหาหน้าไม่เจอ ให้แสดงเป็นข้อความแทนการล่ม"""
    try:
        wide(st.page_link, path, label=label, help=help)
    except Exception:  # noqa: BLE001
        st.markdown(f"**{html.escape(label)}**")


def _menu():
    cur_g, cur_p = NAV.find(st.session_state.get("_page_title", ""))
    with st.container(key="dcnav"):
        cols = st.columns(len(NAV.GROUPS))
        for col, g in zip(cols, NAV.GROUPS):
            on = g[0] == cur_g[0]
            with col, st.container(key=f"nav{'on' if on else 'off'}_{g[0]}"):
                _link(NAV.page_path(g[4][0][0]), g[1], g[2])
        if len(cur_g[4]) > 1:
            with st.container(key="dcsub"):
                sc = st.columns([max(len(t), 8) for _, t, _ in cur_g[4]])
                for col, (f, t, _) in zip(sc, cur_g[4]):
                    with col, st.container(key=f"sub{'on' if f == cur_p[0] else 'off'}_{f}"):
                        _link(NAV.page_path(f), t)
        c1, c2 = st.columns([5, 2])
        c1.markdown(f'<div class="dc-crumb">คุณอยู่ที่: <b>{html.escape(cur_g[1])}</b>{NAV.svg("chev", 15)}'
                    f'<span class="cur">{html.escape(cur_p[1])}</span></div>', unsafe_allow_html=True)
        c2.toggle("โหมดอธิบายง่าย", key="easy", help="เปิด: แสดงกล่อง 'พูดให้ง่าย' และคำศัพท์ สำหรับคนที่ไม่มีพื้นฐานสถิติหรือการเงิน")


# ---- ธีมใหม่ให้เข้ากับหน้าเข้าสู่ระบบ (กรมท่าเข้ม + กระจก + แสงเรือง) ไม่มีอิโมจิ ----
MODERN_CSS = f"""
<style>
.stApp {{ background: radial-gradient(1100px 500px at 10% -10%, #E3ECFA 0%, transparent 60%), radial-gradient(900px 420px at 100% 0%, #E6F4F1 0%, transparent 55%), {C['bg']}; }}
.dc-top {{ background: radial-gradient(480px circle at var(--gx,30%) 0%, rgba(76,154,255,.30), transparent 60%), linear-gradient(120deg,#071A33 0%,#0B2545 45%,#12335F 100%) !important;
          border-radius:22px !important; box-shadow:0 18px 40px -18px rgba(7,26,51,.65); border:1px solid rgba(255,255,255,.08); }}
.dc-logo {{ background:rgba(255,255,255,.12) !important; color:#fff !important; border:1px solid rgba(255,255,255,.25); backdrop-filter: blur(6px); }}
.dc-card, .dc-hlc, .dc-col, div[data-testid="stMetric"] {{ border-radius:18px !important; border:1px solid rgba(11,37,69,.08) !important;
          box-shadow:0 10px 30px -14px rgba(11,37,69,.30) !important; background:rgba(255,255,255,.88) !important; backdrop-filter: blur(8px); }}
.dc-kpi {{ position:relative; overflow:hidden; }}
.dc-hlc {{ min-height:150px !important; box-shadow:0 4px 14px -8px rgba(11,37,69,.28) !important; margin-bottom:2px; }}
[class*='st-key-hlgo_'] {{ position:relative; z-index:3; margin-top:2px; }}
[class*='st-key-hlgo_'] a[data-testid='stPageLink-NavLink'] {{ background:#fff !important; border-radius:12px !important; }}
.dc-kpi::before {{ content:''; position:absolute; inset:0 auto 0 0; width:5px; background:linear-gradient(180deg,#1E6FD9,#0B2545); }}
.dc-rv {{ border-top:none !important; background:linear-gradient(120deg,#0B2545,#12335F) !important; color:#fff; }}
.dc-rv b {{ color:#fff; }} .dc-rv div {{ color:#C9D6EA !important; }}
.dc-ask {{ border-radius:18px !important; }}
.dc-foot {{ border-radius:22px !important; background:linear-gradient(120deg,#071A33,#0B2545) !important; }}
div[data-testid="stPlotlyChart"] {{ background:#fff; border-radius:18px; padding:6px 8px; box-shadow:0 10px 30px -16px rgba(11,37,69,.28); border:1px solid rgba(11,37,69,.06); }}
button[data-baseweb="tab"] {{ border-radius:999px !important; padding:4px 14px !important; }}
button[data-baseweb="tab"][aria-selected="true"] {{ background:#0B2545 !important; }}
button[data-baseweb="tab"][aria-selected="true"] p {{ color:#fff !important; }}
div[data-baseweb="tab-highlight"], div[data-baseweb="tab-border"] {{ display:none; }}
@media (prefers-reduced-motion: no-preference) {{
  @keyframes dcGlow {{ 0%,100% {{ --gx:20%; background-position:0 0; }} 50% {{ --gx:80%; }} }}
  @keyframes dcBarY {{ from {{ transform:scaleY(0); }} to {{ transform:scaleY(1); }} }}
  @keyframes dcPie {{ from {{ transform:scale(.4) rotate(-90deg); opacity:0; }} to {{ transform:none; opacity:1; }} }}
  @keyframes dcReveal {{ 0% {{ clip-path:circle(0% at 50% 20%); filter:blur(10px); transform:scale(.94); }} 100% {{ clip-path:circle(150% at 50% 20%); filter:none; transform:none; }} }}
  div[data-testid="stPlotlyChart"] .barlayer .point path {{ transform-box:fill-box; transform-origin:bottom center; animation: dcBarY 1s .3s cubic-bezier(.22,1,.36,1) both; }}
  div[data-testid="stPlotlyChart"] .pielayer .slice path {{ transform-box:view-box; transform-origin:center; animation: dcPie 1.2s .3s cubic-bezier(.22,1,.36,1) both; }}
}}
</style>
"""


def _logout_btn():
    from . import auth
    if auth.required() and st.session_state.get("auth"):
        c = st.columns([8, 1.3])
        c[1].button("ออกจากระบบ", key="logout_btn", on_click=auth.logout, use_container_width=True)


def header(key: str):
    """หัวเว็บ + เมนู + ชื่อหน้า + คำถามของหน้า + แถบไฮไลท์ (ทุกหน้าเรียกบรรทัดเดียว)"""
    st.markdown(THEME_CSS + MODERN_CSS + _nav_css(), unsafe_allow_html=True)
    init_state()
    D = data_or_stop()
    bar = "".join(f'<i style="background:{c}"></i>' for c in STRIPE)
    st.markdown(f'''<div class="dc-top"><div class="bar4">{bar}</div>
<div class="road"><div class="runner">{NAV.svg("truck", 20)}<span style="color:#B8C7E0">5 ร้าน · 35 สาขาตัวอย่าง</span></div>
<div class="runner r2">{NAV.svg("laptop", 18)}</div></div>
<div class="dc-brand"><span class="dc-logo">{NAV.svg("monitor", 28)}</span><span><div class="t">{html.escape(APP_TITLE)}</div>
<div class="s">{html.escape(APP_SUBTITLE)}</div></span></div>
<div style="z-index:1"><span class="dc-pill a">{html.escape(data_asof(D))}</span><span class="dc-pill b">ข้อมูลจำลองติดป้ายทุกจุด</span></div>
</div>''', unsafe_allow_html=True)
    _menu()
    _logout_btn()
    meta = {p[0]: p for p in D["C"]["nav"]}.get(key, [key, key, key, ""])
    st.markdown(f'<div class="dc-ptitle"><h1>{html.escape(meta[2])}</h1><div class="d">{html.escape(meta[3])}</div></div>' + stripe_html(),
                unsafe_allow_html=True)
    return D


def md(s: str) -> str:
    """แปลง **ตัวหนา** ในข้อความ content.json เป็น HTML อย่างปลอดภัย"""
    s = html.escape(str(s))
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)


def ask(D, key: str, answer: str | None = None):
    p = D["C"]["pages"].get(key, {})
    a = answer if answer is not None else p.get("answer", "")
    st.markdown(f'<div class="dc-ask"><div class="k">คำถามของหน้านี้</div><div class="q">{md(p.get("ask", ""))}</div>'
                f'<div class="a"><b>คำตอบสั้น:</b> {md(a)}</div></div>', unsafe_allow_html=True)


def highlights(D, key: str, items: list | None = None):
    """แถบไฮไลท์ 3 ใบ (เด่น / ต้องระวัง / ควรทำ) พร้อมปุ่ม 'ดูต่อ' ไปหน้าที่เกี่ยวข้อง"""
    items = items if items is not None else D["C"]["highlights"].get(key, [])
    if not items:
        return
    cols = st.columns(len(items))
    for i, (col, h) in enumerate(zip(cols, items)):
        lab, c, bg, fg = HL_KIND.get(h["kind"], HL_KIND["do"])
        with col:
            st.markdown(f'<div class="dc-hlc" style="border-left:6px solid {c}"><span class="k" style="background:{bg};color:{fg}">{lab}</span>'
                        f'<div class="t">{md(h["title"])}</div><div class="d">{md(h["text"])}</div></div>', unsafe_allow_html=True)
            if h.get("go") and h["go"] != key:
                with st.container(key=f"hlgo_{key}_{i}"):
                    _link(NAV.path_of(h["go"]), "ดูต่อ →")


def intro(key: str, answer: str | None = None, hl: list | None = None):
    """หัวเว็บ + คำถาม + ไฮไลท์ คืน D"""
    D = header(key)
    ask(D, key, answer)
    highlights(D, key, hl)
    return D


# ------------------------------------------------------------------ building blocks
def easy_mode() -> bool:
    return bool(st.session_state.get("easy", True))


def plain(text: str):
    if text and easy_mode():
        st.markdown(f'<div class="dc-plain"><b>พูดให้ง่าย:</b> {md(text)}</div>', unsafe_allow_html=True)


def glossary(*terms: str):
    if not easy_mode():
        return
    rows = "".join(f"<div><b>{html.escape(t)}</b> = {html.escape(GLOSSARY[t])}</div>" for t in terms if t in GLOSSARY)
    if rows:
        st.markdown(f'<div class="dc-gloss"><b style="color:{C["primary"]}">คำศัพท์ในส่วนนี้</b>{rows}</div>', unsafe_allow_html=True)


def tag(k: str) -> str:
    t, bg, fg = TAGS.get(k, TAGS["calc"])
    return f'<span class="dc-tag" style="background:{bg};color:{fg}">{t}</span>'


def dec_chip(d: str) -> str:
    return f'<span class="dc-dec" style="background:{DEC_COLORS.get(d, C["grey"])}">{DEC_SHAPES.get(d, "")} {html.escape(d)}</span>'


def dec_legend():
    st.markdown(" ".join(dec_chip(d) for d in DEC_COLORS), unsafe_allow_html=True)


def kpi(label, value, sub="", tg="calc", color=None):
    color = color or C["ink"]
    st.markdown(f'<div class="dc-card dc-kpi"><div class="lab">{html.escape(str(label))}</div>'
                f'<div class="val" style="color:{color}">{html.escape(str(value))}</div>'
                f'<div class="sub">{html.escape(str(sub))}</div><div style="margin-top:4px">{tag(tg)}</div></div>',
                unsafe_allow_html=True)


def card_title(title: str, tg: str = "calc"):
    st.markdown(f'<div style="display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;align-items:baseline;margin-top:6px">'
                f'<h3 style="margin:0;font-size:1.12rem">{md(title)}</h3>{tag(tg)}</div>', unsafe_allow_html=True)


def card_head(D, key: str, title: str | None = None):
    """หัวการ์ดจาก content.json (ชื่อ + ป้ายที่มาข้อมูล)"""
    c = D["C"]["cards"].get(key, {})
    card_title(title or c.get("title", key), c.get("tag", "calc"))


def explain(short, what="", so="", now="", limit="", read="", method="", n="", src="", plain_text=""):
    """คำอธิบายใต้กราฟ: สรุปสั้นเสมอ + พูดให้ง่าย (โหมดอธิบายง่าย) + What/So What/Now What เมื่อโหมดเต็ม"""
    if read:
        st.markdown(f'<div class="dc-read">วิธีอ่านกราฟ: {md(read)}</div>', unsafe_allow_html=True)
    nn = f" (n={n})" if n else ""
    st.markdown(f"**สรุปสั้น{nn}:** {short}")
    plain(plain_text)
    if full_mode() and (what or so or now):
        with st.expander("ดูคำอธิบายเพิ่ม: พบอะไร · แปลว่าอะไร · ควรทำอะไรต่อ"):
            if what:
                st.markdown(f"**พบอะไร:** {what}")
            if so:
                st.markdown(f"**แปลว่าอะไร:** {so}")
            if now:
                st.markdown(f"**ควรทำอะไรต่อ:** {now}")
            if limit:
                st.markdown(f"**ข้อจำกัด:** {limit}")
            if method:
                st.caption(f"วิธีคิด: {method}")
    if src:
        st.markdown(f'<div class="dc-src">ที่มา: {html.escape(src)}</div>', unsafe_allow_html=True)


def explain_key(D, key: str, short: str | None = None, method="", n="", src="", **over):
    """คำอธิบายของการ์ดจาก content.json (ข้อความเดียวกับหน้าออกแบบที่อนุมัติ) แทนบางช่องได้ด้วย over"""
    c = dict(D["C"]["cards"].get(key, {}))
    c.update(over)
    explain(short if short is not None else c.get("short", ""), c.get("what", ""), c.get("so", ""), c.get("now", ""), c.get("limit", ""),
            c.get("read", ""), method, n, src, c.get("plain", ""))


def tabs(D, key: str):
    """แท็บย่อยของหน้า (ชื่อแท็บจาก content.json)"""
    labels = [t[1] for t in D["C"]["pages"].get(key, {}).get("tabs", [])]
    return st.tabs(labels)


def empty(msg="ไม่พบข้อมูลตามตัวกรองที่เลือก ลองเลือกแบรนด์/ภูมิภาคเพิ่ม หรือกด \"ล้างตัวกรอง\""):
    st.info(msg)


def footer():
    D = get_data()
    st.markdown(stripe_html(), unsafe_allow_html=True)
    st.markdown(f"""<div class="dc-foot">
<div style="display:flex;gap:28px;flex-wrap:wrap">
<div style="flex:1 1 240px"><b>ที่มาของข้อมูล</b><br>ตัวเลขระดับบริษัทของ 5 ร้าน = ค่าจริงจากแหล่งสาธารณะ (rivals.json)<br>สาขาตัวอย่าง 35 แห่ง (ร้านละ 7) 12 แบรนด์ 168 รุ่น 36 เดือน = ข้อมูลจำลอง (pipeline/gen_data.py seed 59)<br>ช่องที่ไม่มีข้อมูลจริงเติมด้วยข้อมูลจำลอง ติดป้ายทุกจุด</div>
<div style="flex:1 1 240px"><b>ป้ายสีบนการ์ด</b><br>{tag('real')} {tag('calc')} {tag('sim')} {tag('prop')}<br>การตัดสินใจ: ▲ ลงทุนเพิ่ม (เขียว) · ■ รักษาไว้ (น้ำเงิน) · ◆ ปรับปรุง (ส้ม) · ▼ ลด/ปิด (แดง)</div>
<div style="flex:1 1 240px"><b>หลักการทำความสะอาดข้อมูล</b><br>ไม่ลบแถวใด แทนที่ค่าที่ผิดและติดธงค่าสงสัย เก็บคอลัมน์ดิบ (_raw) ไว้ตรวจย้อนได้ทุกแถว</div>
</div>
<div style="border-top:1px solid #2C4A75;margin-top:14px;padding-top:10px;color:#B8C7E0;font-size:.82rem">{html.escape(APP_TITLE)} · โหมดซ้อม · บัญชีทดลองเข้าสู่ระบบ · {html.escape(data_asof(D))}</div>
</div>""", unsafe_allow_html=True)


def table(df, height=None, **kw):
    if height:
        kw["height"] = height
    wide(st.dataframe, df, hide_index=True, **kw)


@st.cache_data(show_spinner="กำลังคำนวณ...")
def calc(name: str, *args):
    """ผลคำนวณที่ใช้เวลานาน เก็บแคชตามอาร์กิวเมนต์ (เช่นน้ำหนักการลงทุน)"""
    from . import analysis as A, live as L
    D = get_data()
    if name == "rfm":
        return A.rfm(D)
    if name == "stability":
        return L.stability(D, list(args[0]))
    if name == "recommend":
        return L.recommendations(D, list(args[0]))
    raise KeyError(name)
