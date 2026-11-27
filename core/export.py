"""ส่งออก CSV / Excel / PDF (ไม่มี streamlit ในไฟล์นี้ ทดสอบได้ด้วย pytest)

ทุกไฟล์มีบันทึกเงื่อนไขการกรองไว้ด้วย เพื่อให้รู้ว่าตัวเลขมาจากตัวกรองใด
"""
from __future__ import annotations

import io
from datetime import datetime

import pandas as pd

try:   # matplotlib ใช้เฉพาะทำ PDF ถ้าเครื่องยังไม่ติดตั้ง หน้าอื่นยังใช้ได้ (ปุ่ม PDF จะแจ้งให้ติดตั้ง)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt  # noqa: E402
    from matplotlib import font_manager as fm  # noqa: E402
    from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402
except ImportError:  # pragma: no cover
    matplotlib = None

from .config import APP_TITLE, FONTS  # noqa: E402
from .data import filter_text  # noqa: E402


def conditions_df(filters: dict) -> pd.DataFrame:
    rows = [("สร้างเมื่อ", datetime.now().strftime("%d/%m/%Y %H:%M")),
            ("ตัวกรองที่ใช้", filter_text(filters or {})),
            ("หมายเหตุ", "ตัวเลขบริษัทเป็นค่าจริง ข้อมูลรายสาขาเป็นข้อมูลจำลองเพื่อซ้อมวิเคราะห์ · ตัวเลขเงินหน่วยบาท เว้นแต่ระบุว่าล้านบาท")]
    return pd.DataFrame(rows, columns=["เงื่อนไข", "ค่า"])


def to_csv(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8-sig")   # utf-8-sig ให้ Excel อ่านภาษาไทยถูก


def to_excel(sheets: dict, filters: dict) -> bytes:
    buf = io.BytesIO()
    try:
        import xlsxwriter  # noqa: F401
    except ImportError:   # ไม่มี xlsxwriter: ใช้ openpyxl แทน (ไม่ปรับความกว้างคอลัมน์)
        with pd.ExcelWriter(buf, engine="openpyxl") as xw:
            conditions_df(filters).to_excel(xw, sheet_name="เงื่อนไขการกรอง", index=False)
            for name, df in sheets.items():
                df.to_excel(xw, sheet_name=name[:31], index=False)
        return buf.getvalue()
    with pd.ExcelWriter(buf, engine="xlsxwriter", engine_kwargs={"options": {"nan_inf_to_errors": True}}) as xw:
        conditions_df(filters).to_excel(xw, sheet_name="เงื่อนไขการกรอง", index=False)
        for name, df in sheets.items():
            df.to_excel(xw, sheet_name=name[:31], index=False)
            ws = xw.sheets[name[:31]]
            for i, c in enumerate(df.columns):
                w = min(45, max(10, len(str(c)) + 2, int(df[c].map(lambda v: len(str(v))).quantile(.9)) + 2 if len(df) else 10))
                ws.set_column(i, i, w)
            ws.freeze_panes(1, 0)
    return buf.getvalue()


def _font():
    for f in sorted(FONTS.glob("*.[ot]tf")):
        try:
            fm.fontManager.addfont(str(f))
        except Exception:  # noqa: BLE001
            pass
    names = {f.name for f in fm.fontManager.ttflist}
    for n in ["TH Sarabun New", "Sarabun", "Leelawadee UI", "Tahoma", "Noto Sans Thai", "Loma"]:
        if n in names:
            return n
    return "DejaVu Sans"


def to_pdf(title: str, points: list[str], tables: dict, filters: dict, rows_per_page=26) -> bytes:
    if matplotlib is None:
        raise RuntimeError("ทำ PDF ต้องติดตั้ง matplotlib ก่อน: pip install -r requirements.txt")
    font = _font()
    plt.rcParams.update({"font.family": font, "pdf.fonttype": 3, "axes.unicode_minus": False})
    buf = io.BytesIO()
    with PdfPages(buf) as pdf:
        fig = plt.figure(figsize=(8.27, 11.69))
        fig.text(.08, .93, APP_TITLE, fontsize=12, color="#56606B")
        fig.text(.08, .89, title, fontsize=20, fontweight="bold", color="#0B2545")
        y = .84
        for c, v in conditions_df(filters).values:
            fig.text(.08, y, f"{c}: {v}", fontsize=10, color="#56606B")
            y -= .022
        y -= .02
        fig.text(.08, y, "ข้อค้นพบสำคัญ", fontsize=14, fontweight="bold")
        y -= .035
        for p in points:
            for i in range(0, len(p), 70):
                fig.text(.1, y, ("• " if i == 0 else "  ") + p[i:i + 70], fontsize=11)
                y -= .026
            y -= .006
        pdf.savefig(fig)
        plt.close(fig)
        for name, df in tables.items():
            for s in range(0, max(len(df), 1), rows_per_page):
                part = df.iloc[s:s + rows_per_page].astype(str).map(lambda v: v if len(v) <= 30 else v[:29] + "…")
                fig, ax = plt.subplots(figsize=(11.69, 8.27))
                ax.axis("off")
                ax.set_title(f"{name}  (แถว {s + 1}-{s + len(part)} จาก {len(df)})", loc="left", fontsize=13)
                if len(part):
                    tb = ax.table(cellText=part.values, colLabels=[str(c) for c in part.columns], loc="upper center", cellLoc="left")
                    tb.auto_set_font_size(False)
                    tb.set_fontsize(8)
                    tb.auto_set_column_width(list(range(len(part.columns))))
                pdf.savefig(fig)
                plt.close(fig)
    return buf.getvalue()
