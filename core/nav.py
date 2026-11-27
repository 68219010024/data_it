"""โครงเมนูของเว็บ 6 กลุ่ม 21 หน้า (ใช้ร่วมกันระหว่าง app.py และแถบเมนูใน core/ui.py)

แต่ละกลุ่ม: (รหัส, ชื่อกลุ่ม, คำอธิบายสั้น, ไอคอน Lucide, [(ไฟล์, ชื่อหน้า, รหัสหน้า), ...])
เพิ่มหรือย้ายหน้าได้ที่นี่ที่เดียว เมนูบน แถบหน้าย่อย และ "คุณอยู่ที่" จะเปลี่ยนตามเอง
"""
GROUPS = [
    ("g1", "ภาพรวม", "เริ่มที่นี่", "home", [("01_home", "ภาพรวม", "home")]),
    ("g2", "ยอดขายและตลาด", "ใครขายดี ขายไม่ดี", "chart", [
        ("02_stats", "สถิติเบื้องต้น", "stats"), ("03_rank", "จัดอันดับ", "rank"), ("04_brand", "วิเคราะห์แบรนด์", "brand"),
        ("05_branch", "เจาะลึกรายสาขา", "branch"), ("06_time", "ช่วงเวลาและยอดขาย", "time"), ("07_trend", "แนวโน้มและพยากรณ์", "trend"),
        ("21_rival", "เทียบคู่แข่ง", "rival")]),
    ("g3", "ลูกค้าและการเงิน", "เงินเข้า เงินออก", "wallet", [
        ("08_cust", "ลูกค้าและโปรโมชั่น", "cust"), ("09_price", "ราคา สต็อก กำไร", "price"), ("10_fin", "การเงินและเงินสด", "fin"),
        ("11_map", "แผนที่และทำเล", "map")]),
    ("g4", "คุณภาพข้อมูล", "เชื่อถือได้แค่ไหน", "shield", [("12_qual", "คุณภาพข้อมูล", "qual")]),
    ("g5", "ตัดสินใจ", "ควรทำอะไร", "bulb", [
        ("13_sum", "สรุปผล", "sum"), ("14_prob", "ปัญหาและแนวทาง", "prob"), ("15_inv", "น่าลงทุนหรือไม่", "inv"),
        ("16_scen", "จำลองสถานการณ์", "scen")]),
    ("g6", "ข้อมูลและไฟล์", "ตารางและส่งออก", "data", [
        ("17_tab", "ตารางข้อมูล", "tab"), ("18_exp", "ส่งออก", "exp"), ("19_miss", "ข้อมูลที่ไม่มี", "miss"), ("20_guide", "คู่มือย่อ", "guide")]),
]
HOME = "01_home"
BY_KEY = {p[2]: (g, p) for g in GROUPS for p in g[4]}


def page_path(f: str) -> str:
    return f"pages/{f}.py"


def path_of(key: str) -> str:
    """รหัสหน้า (เช่น 'inv') -> ที่อยู่ไฟล์ สำหรับปุ่ม 'ดูต่อ'"""
    return page_path(BY_KEY[key][1][0]) if key in BY_KEY else page_path(HOME)


def find(title: str):
    """คืน (กลุ่ม, หน้า) ของหน้าที่เปิดอยู่ จากชื่อหน้า"""
    for g in GROUPS:
        for p in g[4]:
            if p[1] == title:
                return g, p
    return GROUPS[0], GROUPS[0][4][0]


# ไอคอน Lucide (https://lucide.dev, ใบอนุญาต ISC) เก็บเป็น path ของ SVG ขนาด 24x24
ICONS = {
    "home": '<path d="M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8"/><path d="M3 10a2 2 0 0 1 .709-1.528l7-5.999a2 2 0 0 1 2.582 0l7 5.999A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
    "chart": '<path d="M3 3v16a2 2 0 0 0 2 2h16"/><path d="M18 17V9"/><path d="M13 17V5"/><path d="M8 17v-3"/>',
    "wallet": '<path d="M19 7V4a1 1 0 0 0-1-1H5a2 2 0 0 0 0 4h15a1 1 0 0 1 1 1v4h-3a2 2 0 0 0 0 4h3a1 1 0 0 0 1-1v-2a1 1 0 0 0-1-1"/><path d="M3 5v14a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-4"/>',
    "shield": '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>',
    "bulb": '<path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5"/><path d="M9 18h6"/><path d="M10 22h4"/>',
    "data": '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5V19A9 3 0 0 0 21 19V5"/><path d="M3 12A9 3 0 0 0 21 12"/>',
    "monitor": '<rect width="20" height="14" x="2" y="3" rx="2"/><line x1="8" x2="16" y1="21" y2="21"/><line x1="12" x2="12" y1="17" y2="21"/>',
    "truck": '<path d="M14 18V6a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v11a1 1 0 0 0 1 1h2"/><path d="M15 18H9"/><path d="M19 18h2a1 1 0 0 0 1-1v-3.65a1 1 0 0 0-.22-.624l-3.48-4.35A1 1 0 0 0 17.52 8H14"/><circle cx="17" cy="18" r="2"/><circle cx="7" cy="18" r="2"/>',
    "laptop": '<path d="M18 5a2 2 0 0 1 2 2v8.526a2 2 0 0 0 .212.897l1.068 2.127a1 1 0 0 1-.9 1.45H3.62a1 1 0 0 1-.9-1.45l1.068-2.127A2 2 0 0 0 4 15.526V7a2 2 0 0 1 2-2z"/><path d="M20.054 15.987H3.946"/>',
    "chev": '<path d="m9 18 6-6-6-6"/>',
}


def svg(name: str, size: int = 20, color: str = "currentColor") -> str:
    return (f'<svg aria-hidden="true" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" '
            f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="flex:none;vertical-align:middle">{ICONS[name]}</svg>')


def data_uri(name: str) -> str:
    """ไอคอนเป็น data URI สำหรับ CSS mask (ใช้กับปุ่มเมนูของ Streamlit ที่ใส่ SVG ตรงๆ ไม่ได้)"""
    from urllib.parse import quote
    s = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="black" stroke-width="2" '
         f'stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>')
    return "data:image/svg+xml," + quote(s)
