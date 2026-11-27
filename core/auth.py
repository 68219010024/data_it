"""หน้าล็อกอินทดลอง (ดีไซน์เดียวกับหน้าออกแบบ) และตัวคุมการเข้าเว็บ

บัญชีทดลอง: demo@it5.co.th / demo1234  (เปลี่ยนได้ที่ตัวแปรสภาพแวดล้อม APP_USER, APP_PASS หรือ .streamlit/secrets.toml หัวข้อ [login] user, password)
ปิดหน้าล็อกอิน: ตั้ง APP_LOGIN=0   ไม่เก็บรหัสผ่านไว้ที่ใด นอกจากเทียบกับค่าที่ตั้งไว้ในเครื่อง
หมายเหตุ: นี่คือประตูกั้นแบบง่ายสำหรับการซ้อมแข่ง ไม่ใช่ระบบความปลอดภัยระดับใช้งานจริง
"""
from __future__ import annotations

import hashlib
import hmac
import os
import time

import streamlit as st

DEMO_USER, DEMO_PASS = "demo@it5.co.th", "demo1234"

LOGIN_CSS = """
<style>
[data-testid="stSidebar"],[data-testid="stHeader"]{display:none}
.stApp{background:#071A33 !important;color:#fff}
.block-container{max-width:1180px;padding-top:2.6rem;position:relative;z-index:1}
.lg-bg{position:fixed;inset:0;z-index:0;pointer-events:none;overflow:hidden;
 background:radial-gradient(700px circle at calc(var(--mx,.5)*100%) calc(var(--my,.5)*100%),rgba(30,111,217,.35),transparent 60%),
 linear-gradient(140deg,#071A33 0%,#0B2545 50%,#0E2E57 100%)}
.lg-bg i{position:absolute;border-radius:50%;filter:blur(40px);opacity:.55;transition:transform .25s ease-out}
.lg-bg i:nth-child(1){width:340px;height:340px;left:8%;top:12%;background:#1E6FD9;transform:translate(calc((var(--mx,.5) - .5)*-80px),calc((var(--my,.5) - .5)*-80px))}
.lg-bg i:nth-child(2){width:260px;height:260px;right:10%;top:8%;background:#0E8F9A;transform:translate(calc((var(--mx,.5) - .5)*60px),calc((var(--my,.5) - .5)*60px))}
.lg-bg i:nth-child(3){width:300px;height:300px;right:24%;bottom:6%;background:#7A3FB5;transform:translate(calc((var(--mx,.5) - .5)*-50px),calc((var(--my,.5) - .5)*40px))}
.lg-bg b{position:absolute;inset:-40px;background-image:linear-gradient(rgba(255,255,255,.05) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.05) 1px,transparent 1px);
 background-size:44px 44px;transform:translate(calc((var(--mx,.5) - .5)*-24px),calc((var(--my,.5) - .5)*-24px))}
.lg-brand{background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.14);backdrop-filter:blur(14px);color:#fff;border-radius:24px;padding:40px 44px;min-height:520px;
 display:flex;flex-direction:column;justify-content:space-between;gap:28px;position:relative;overflow:hidden}
.lg-brand h1{font-size:2.3rem;line-height:1.25;margin:0;color:#fff}
.lg-brand p{color:#D3E4FF;font-size:1.05rem;line-height:1.7;margin:0}
.lg-brand .sm{font-size:.82rem;color:#B8C7E0}
.lg-logo{display:flex;align-items:center;gap:12px;font-weight:700;font-size:1.2rem}
.lg-logo i{width:44px;height:44px;border-radius:12px;background:rgba(255,255,255,.14);border:1px solid rgba(255,255,255,.3);color:#fff;display:grid;place-items:center;font-style:normal}
.lg-chips{display:flex;flex-wrap:wrap;gap:8px}
.lg-chips span{border:1px solid rgba(255,255,255,.25);border-radius:999px;padding:3px 12px;font-size:.85rem;color:#E6EEFA}
.lg-brand{gap:22px !important;padding:34px 38px !important;background:linear-gradient(155deg,rgba(255,255,255,.10),rgba(255,255,255,.03)) !important;box-shadow:0 30px 60px -30px rgba(0,0,0,.6)}
.lg-logo span{display:flex;flex-direction:column;line-height:1.25}
.lg-logo small{font-weight:400;font-size:.8rem;color:#9FB4D6}
.lg-chart{display:flex;gap:22px;align-items:center;background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.12);border-radius:16px;padding:14px 18px}
.lg-mid h1 span{background:linear-gradient(90deg,#7FB2FF,#6EE7D8);-webkit-background-clip:text;background-clip:text;color:transparent}
.lg-mid p{max-width:380px;margin-top:12px !important}
.lg-donut{position:relative;flex:none}
.lg-donut .c{position:absolute;inset:0;display:grid;place-items:center;text-align:center;font-size:.8rem;color:#C9D6EA;line-height:1.3}
.lg-tiles{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}
.lg-tile{background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.14);border-radius:14px;padding:12px 14px}
.lg-tile .v{font-family:'Kanit','Sarabun',sans-serif;font-size:1.5rem;font-weight:600;color:#fff;line-height:1.1}
.lg-tile .v small{font-size:.75rem;font-weight:400;color:#9FB4D6}
.lg-tile .l{font-size:.8rem;color:#C9D6EA;margin-top:2px}
.lg-legend{display:grid;grid-template-columns:1fr;gap:6px;font-size:.92rem;color:#E6EEFA;flex:1}
.lg-legend span{display:flex;gap:8px;align-items:center}
.lg-legend em{margin-left:auto}
.lg-legend em{font-style:normal;color:#9FB4D6;font-weight:600}
.lg-hint{background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.18);border-radius:14px;padding:12px 16px;color:#E6EEFA;font-size:.92rem;line-height:1.6;margin-top:6px}
.lg-hint b{color:#fff}
.stApp [data-testid="stAlert"] p{color:#fff !important}
@media (prefers-reduced-motion:no-preference){ .lg-seg{animation:lgSeg 1.4s .3s cubic-bezier(.22,1,.36,1) backwards} @keyframes lgSeg{from{stroke-dasharray:0 400}} }
.lg-stripe{display:flex;height:5px;border-radius:3px;overflow:hidden;margin:6px 0 14px}
.lg-stripe i{flex:1}
.stApp h2,.stApp label,.stApp label p,.stApp [data-testid="stCaptionContainer"],.stApp [data-testid="stWidgetLabel"] p{color:#E6EEFA !important}
[data-testid="stForm"]{background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.16) !important;border-radius:20px;backdrop-filter:blur(14px);padding:18px 18px 8px}
.stApp input{background:rgba(255,255,255,.92) !important;border-radius:10px !important}
@media (prefers-reduced-motion:no-preference){
 .lg-brand,[data-testid="stForm"]{animation:lgIn .8s cubic-bezier(.22,1,.36,1) both}
 @keyframes lgIn{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}
 .lg-bg i{animation:lgFloat 9s ease-in-out infinite}
 .lg-bg i:nth-child(2){animation-delay:-3s} .lg-bg i:nth-child(3){animation-delay:-6s}
 @keyframes lgFloat{0%,100%{margin-top:0}50%{margin-top:-24px}}
}
</style>
<div class="lg-bg" aria-hidden="true"><b></b><i></i><i></i><i></i></div>"""

# ตัวช่วยให้พื้นหลังขยับตามเมาส์: สคริปต์เล็ก ๆ ใน iframe ของ components ตั้งค่า --mx/--my ที่หน้าหลัก
# ถ้าเบราว์เซอร์ไม่อนุญาต พื้นหลังยังลอยขึ้นลงเองด้วย CSS (ไม่มีข้อผิดพลาด)
MOUSE_JS = """<script>
try{const d=window.parent.document,r=d.documentElement;
if(!r.dataset.lgmouse){r.dataset.lgmouse=1;d.addEventListener('mousemove',e=>{r.style.setProperty('--mx',(e.clientX/window.parent.innerWidth).toFixed(3));
r.style.setProperty('--my',(e.clientY/window.parent.innerHeight).toFixed(3));});}}catch(e){}
</script>"""


REVEAL_CSS = """
<style>
@media (prefers-reduced-motion:no-preference){
 .stApp{animation:revealIn 1.6s cubic-bezier(.22,1,.36,1) backwards}
 @keyframes revealIn{0%{clip-path:circle(0% at 50% 26%);transform:scale(.92);filter:blur(10px)}100%{clip-path:circle(150% at 50% 26%);transform:none;filter:blur(0)}}
 .dc-top{animation:itemIn .9s .35s cubic-bezier(.22,1,.36,1) backwards}
 [data-testid="stVerticalBlock"]>div{animation:itemIn .85s .8s cubic-bezier(.22,1,.36,1) backwards}
 @keyframes itemIn{from{opacity:0;transform:translateY(16px)}to{opacity:1;transform:none}}
}
</style>"""


def _cfg() -> tuple[str, str]:
    user, pw = os.environ.get("APP_USER"), os.environ.get("APP_PASS")
    if not user:
        try:
            user, pw = st.secrets["login"]["user"], st.secrets["login"]["password"]
        except Exception:  # noqa: BLE001  ไม่มี secrets ก็ใช้บัญชีทดลอง
            user, pw = DEMO_USER, DEMO_PASS
    return str(user), str(pw)


def check(email: str, password: str) -> bool:
    """เทียบแบบเวลาคงที่ (ไม่รั่วว่าผิดช่องไหน)"""
    u, p = _cfg()
    h = lambda s: hashlib.sha256(s.strip().encode("utf-8")).digest()  # noqa: E731
    return hmac.compare_digest(h(email.lower()), h(u.lower())) & hmac.compare_digest(h(password), h(p))


def required() -> bool:
    return os.environ.get("APP_LOGIN", "1") != "0"


def is_authed() -> bool:
    return (not required()) or bool(st.session_state.get("auth"))


def logout():
    st.session_state["auth"] = False



def _brand_html() -> str:
    """แผงซ้ายของหน้าเข้าสู่ระบบ: โลโก้ หัวข้อ ตัวเลขเด่น 3 ช่อง (ค่าจริงจาก rivals.json) วงกลมสัดส่วนรายได้ และรายชื่อร้าน"""
    import json
    import math
    from .config import CHAINS, CHAIN_COLORS, DATA
    from .nav import svg
    try:
        co = {c["short"]: c for c in json.loads((DATA / "rivals.json").read_text(encoding="utf-8"))["companies"]}
        rev = [co[c]["revenue_mb"] for c in CHAINS]
        stores = sum(co[c]["branches"] for c in CHAINS)
    except Exception:  # noqa: BLE001  ไม่มีไฟล์ก็แสดงแบบไม่มีตัวเลข
        rev, stores = [1] * 5, 0
    tot = sum(rev)
    r, C0, off, segs = 52, 2 * math.pi * 52, 0.0, ""
    for c, v in zip(CHAINS, rev):
        ln = v / tot * C0
        segs += (f'<circle cx="70" cy="70" r="{r}" fill="none" stroke="{CHAIN_COLORS[c]}" stroke-width="18" '
                 f'stroke-dasharray="{max(ln - 2, 0):.1f} {C0 - ln + 2:.1f}" stroke-dashoffset="{-off:.1f}" transform="rotate(-90 70 70)" class="lg-seg"/>')
        off += ln
    shp = {"JIB": "●", "Banana IT": "■", "IT City": "◆", "Advice": "▣", "Jaymart": "◉"}
    legend = "".join(f'<span><b style="color:{CHAIN_COLORS[c]};filter:brightness(1.5)">{shp[c]}</b> {c} <em>{v / tot * 100:.0f}%</em></span>' for c, v in zip(CHAINS, rev))
    stats = [(f"{tot / 1000:,.0f}", "พันล้านบาท", "รายได้รวม 5 ร้าน"), (f"{stores:,}", "แห่ง", "สาขาและจุดขายรวม"), ("35", "สาขา", "สาขาตัวอย่างให้เจาะลึก")]
    tiles = "".join(f'<div class="lg-tile"><div class="v">{v}<small> {u}</small></div><div class="l">{l}</div></div>' for v, u, l in stats)
    return f'''<div class="lg-brand">
<div class="lg-logo"><i>{svg("monitor", 24, "#fff")}</i><span>เทียบ 5 ร้านไอที<small>แดชบอร์ดวิเคราะห์ข้อมูล · รายการที่ 59</small></span></div>
<div class="lg-mid"><h1>เห็น 5 ร้านใหญ่ชัด<br><span>ตัดสินใจได้เร็วขึ้น</span></h1>
<p>เทียบขนาด กำไร การตลาด แบรนด์ และสาขา ของ JIB, Banana IT, IT City, Advice และ Jaymart ในที่เดียว</p></div>
<div class="lg-chart"><div class="lg-donut"><svg viewBox="0 0 140 140" width="140" height="140" aria-label="สัดส่วนรายได้ 5 ร้าน">{segs}</svg><div class="c">สัดส่วน<br>รายได้</div></div>
<div class="lg-legend">{legend}</div></div>
<div class="lg-tiles">{tiles}</div>
<div class="sm">ตัวเลขบริษัทเป็นค่าจริงจากแหล่งสาธารณะ (JIB เป็นประมาณการ) · ข้อมูลรายสาขาเป็นข้อมูลจำลองเพื่อซ้อมวิเคราะห์</div>
</div>'''

def login_screen():
    st.markdown(LOGIN_CSS, unsafe_allow_html=True)
    try:
        import streamlit.components.v1 as components
        components.html(MOUSE_JS, height=0)
    except Exception:  # noqa: BLE001  ไม่มี components ก็ใช้พื้นหลังแบบลอยเอง
        pass
    left, right = st.columns([1.1, 1])
    with left:
        st.markdown(_brand_html(), unsafe_allow_html=True)
    with right:
        st.markdown("## เข้าสู่ระบบ")
        st.caption("กรอกบัญชีผู้ใช้เพื่อเข้าดูแดชบอร์ดเทียบ 5 ร้าน")
        st.markdown('<div class="lg-stripe"><i style="background:#4C9A2A"></i><i style="background:#1E4D9B"></i><i style="background:#E8710A"></i><i style="background:#C8102E"></i></div>', unsafe_allow_html=True)
        with st.form("login_form", clear_on_submit=False):
            email = st.text_input("อีเมล", value=DEMO_USER, placeholder="name@company.co.th", key="lg_email")
            pw = st.text_input("รหัสผ่าน", value=DEMO_PASS, type="password", placeholder="••••••••", key="lg_pass")
            st.checkbox("จดจำการเข้าสู่ระบบ", value=True, key="lg_remember")
            ok = st.form_submit_button("เข้าสู่ระบบ", type="primary", use_container_width=True)
        if ok:
            if not email.strip() or not pw.strip():
                st.error("▼ กรุณากรอกอีเมลและรหัสผ่านให้ครบถ้วน")
            else:
                with st.spinner("กำลังตรวจสอบ..."):
                    time.sleep(0.8)
                if check(email, pw):
                    st.session_state["auth"] = True
                    st.session_state["reveal"] = True
                    st.rerun()
                else:
                    st.error("▼ อีเมลหรือรหัสผ่านไม่ถูกต้อง")
        st.markdown(f'<div class="lg-hint"><b>บัญชีทดลอง</b> {DEMO_USER} · รหัสผ่าน {DEMO_PASS}<br>'
                    'กรอกไว้ให้แล้ว กด "เข้าสู่ระบบ" ได้เลย · ลองลบช่องใดช่องหนึ่งเพื่อดูการแจ้งเตือน</div>', unsafe_allow_html=True)


def gate():
    """เรียกใน app.py ก่อนแสดงเมนู: ยังไม่ล็อกอิน = แสดงหน้าล็อกอินแล้วหยุด · ล็อกอินครั้งแรก = เล่นแอนิเมชันเปิดหน้า"""
    if is_authed():
        if st.session_state.pop("reveal", False):
            st.markdown(REVEAL_CSS, unsafe_allow_html=True)
        return
    login_screen()
    st.stop()
