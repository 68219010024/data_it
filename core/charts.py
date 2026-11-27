"""กราฟ Plotly ที่ใช้ร่วมกัน (สีการตัดสินใจ / สีแบรนด์ เดียวกันทุกกราฟ)

แต่ละฟังก์ชันคืน figure แล้วหน้าเว็บเรียก show(fig)
"""
from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

from .config import BRAND_COLORS, COLORS as C, DEC_COLORS, DEC_SHAPES, DEC_SYMBOL

FONT = "Sarabun, Leelawadee UI, Tahoma, sans-serif"
CONFIG = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"], "responsive": True}
PAL = [C["primary"], "#E8710A", "#4C9A2A", "#C8102E", "#0E8F9A", "#7A3FB5", C["grey"]]


def _layout(fig, title="", y="", x="", h=360, legend=True):
    fig.update_layout(
        title=dict(text=title, font=dict(size=15, color=C["navy"])) if title else None,
        font=dict(family=FONT, size=14, color=C["ink"]), height=h, margin=dict(l=10, r=10, t=40 if title else 14, b=10),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#FFFFFF", showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0), hoverlabel=dict(font_family=FONT),
        transition=dict(duration=500, easing="cubic-in-out"),
    )
    fig.update_yaxes(title_text=y, gridcolor="#E6EAEE", zeroline=False)
    fig.update_xaxes(title_text=x, showgrid=False)
    return fig


def color(name, i=0):
    return DEC_COLORS.get(name) or BRAND_COLORS.get(name) or PAL[i % len(PAL)]


def show(fig, key=None):
    try:
        st.plotly_chart(fig, width="stretch", config=CONFIG, key=key)
    except TypeError:
        st.plotly_chart(fig, use_container_width=True, config=CONFIG, key=key)
    except Exception as e:  # noqa: BLE001  รุ่นเก่าที่ไม่รับ width="stretch"
        if type(e).__name__ in ("StopException", "RerunException", "RerunData"):
            raise
        st.plotly_chart(fig, use_container_width=True, config=CONFIG, key=key)


def bar(cats, series: dict, title="", y="", x="", h=340, text=True, fmt=",.1f", barmode="group", colors=None):
    fig = go.Figure()
    for i, (name, vals) in enumerate(series.items()):
        mc = colors.get(name, color(name, i)) if isinstance(colors, dict) else (colors if (colors is not None and len(series) == 1) else color(name, i))
        fig.add_bar(x=list(cats), y=list(vals), name=name, marker_color=mc, texttemplate=f"%{{y:{fmt}}}" if text else None,
                    textposition="outside" if text else None, cliponaxis=False)
    fig.update_layout(barmode=barmode)
    return _layout(fig, title, y, x, h, legend=len(series) > 1)


def hbar(labels, values, unit="", h=None, colors=None, fmt="{:,.1f}", xtitle="", ref=None):
    labels, values = list(labels), list(values)
    fig = go.Figure(go.Bar(y=labels, x=values, orientation="h", marker_color=colors or C["primary"],
                           text=[fmt.format(v) + unit for v in values], textposition="outside", cliponaxis=False,
                           hovertemplate="%{y}: %{x:,.2f}" + unit + "<extra></extra>"))
    if ref is not None:
        fig.add_vline(x=ref, line_dash="dot", line_color=C["muted"], annotation_text=f"เกณฑ์ {ref:g}", annotation_position="top")
    fig.update_yaxes(autorange="reversed")
    return _layout(fig, "", "", xtitle, h or max(240, 30 * len(labels) + 60), legend=False)


def dec_colors(decs):
    return [DEC_COLORS.get(d, C["grey"]) for d in decs]


def line(df, title="", y="", x="", h=360, ref=None, markers=False, dash=None, colors=None):
    fig = go.Figure()
    dash = dash or {}
    for i, c in enumerate(df.columns):
        fig.add_scatter(x=list(df.index), y=df[c], name=str(c), mode="lines+markers" if markers else "lines",
                        line=dict(color=(colors or {}).get(c, color(str(c), i)), width=2.6, dash=dash.get(c, "solid")))
    if ref is not None:
        fig.add_hline(y=ref, line_dash="dot", line_color=C["grey"])
    return _layout(fig, title, y, x, h)


def hist(values, nb=14, x="", col=None, h=320, marker=None, ytitle="จำนวนสาขา-เดือน"):
    fig = go.Figure(go.Histogram(x=values, nbinsx=nb, marker_color=col or C["primary"], marker_line_color="#fff", marker_line_width=1))
    if marker is not None:
        fig.add_vline(x=marker, line_dash="dash", line_color=C["warn"], annotation_text=f"ค่ากลาง {marker:,.1f}")
    return _layout(fig, "", ytitle, x, h, legend=False)


def box(groups: dict, y="", h=340):
    """groups = {ชื่อกลุ่ม: ค่าทั้งหมด}"""
    fig = go.Figure()
    for i, (k, v) in enumerate(groups.items()):
        fig.add_box(y=list(v), name=str(k), marker_color=PAL[i % len(PAL)], boxmean=True)
    return _layout(fig, "", y, "", h, legend=False)


def heat(z, x, y, h=430, zmin=None, zmax=None, scale=None, fmt=".2f", text=True):
    fig = go.Figure(go.Heatmap(z=z, x=list(x), y=list(y), zmin=zmin, zmax=zmax,
                               colorscale=scale or [[0, "#C8102E"], [.5, "#FFFFFF"], [1, "#1E4D9B"]],
                               text=z if text else None, texttemplate=f"%{{text:{fmt}}}" if text else None,
                               hovertemplate="%{y} · %{x}: %{z:" + fmt + "}<extra></extra>"))
    return _layout(fig, "", "", "", h, legend=False)


def dec_scatter(df, x, y, dec_col, name_col, xl="", yl="", h=400, size=None, vline=None, hline=None):
    """จุดสีตามการตัดสินใจ 4 กลุ่ม (สี + รูปทรง)"""
    fig = go.Figure()
    for d in DEC_COLORS:
        g = df[df[dec_col] == d]
        if g.empty:
            continue
        ms = (g[size] / df[size].max() * 34 + 8).tolist() if size else 12
        fig.add_scatter(x=g[x], y=g[y], mode="markers+text", name=f"{DEC_SHAPES[d]} {d}", text=g[name_col], textposition="top center",
                        textfont=dict(size=11), marker=dict(color=DEC_COLORS[d], size=ms, symbol=DEC_SYMBOL[d], opacity=.85, line=dict(color="#fff", width=1)),
                        hovertemplate="%{text}<br>" + xl + " %{x:,.1f}<br>" + yl + " %{y:,.1f}<extra></extra>")
    if vline is not None:
        fig.add_vline(x=vline, line_dash="dot", line_color=C["muted"])
    if hline is not None:
        fig.add_hline(y=hline, line_dash="dot", line_color=C["muted"])
    return _layout(fig, "", yl, xl, h)


def scatter(df, x, y, name_col, color_col=None, xl="", yl="", h=380, vline=None, hline=None, size=None, colors=None):
    fig = go.Figure()
    groups = df.groupby(color_col) if color_col else [("", df)]
    for i, (k, g) in enumerate(groups):
        ms = (g[size] / df[size].max() * 40 + 10).tolist() if size else 11
        fig.add_scatter(x=g[x], y=g[y], mode="markers+text", name=str(k), text=g[name_col], textposition="top center", textfont=dict(size=11),
                        marker=dict(color=(colors or {}).get(k, color(str(k), i)), size=ms, opacity=.8, line=dict(color="#fff", width=1)),
                        hovertemplate="%{text}<br>" + xl + " %{x:,.1f}<br>" + yl + " %{y:,.1f}<extra></extra>")
    if vline is not None:
        fig.add_vline(x=vline, line_dash="dot", line_color=C["muted"])
    if hline is not None:
        fig.add_hline(y=hline, line_dash="dot", line_color=C["muted"])
    return _layout(fig, "", yl, xl, h, legend=bool(color_col))


def waterfall(items, h=380, unit=" ล้าน"):
    """items = [(ชื่อ, ค่า), ...] รายการสุดท้ายเป็นยอดรวม"""
    labels = [a for a, _ in items]
    vals = [b for _, b in items]
    measure = ["relative"] * (len(items) - 1) + ["total"]
    fig = go.Figure(go.Waterfall(x=labels, y=vals, measure=measure, text=[f"{v:+,.0f}" if i < len(vals) - 1 else f"{v:,.0f}" for i, v in enumerate(vals)],
                                 textposition="outside", connector=dict(line=dict(color="#C9D1DB")),
                                 increasing=dict(marker=dict(color="#4C9A2A")), decreasing=dict(marker=dict(color="#C8102E")),
                                 totals=dict(marker=dict(color=C["primary"])), hovertemplate="%{x}: %{y:,.1f}" + unit + "<extra></extra>"))
    return _layout(fig, "", "ล้านบาท", "", h, legend=False)


def map_points(df, lat="lat", lon="lon", text="name", color_col="dec", size_col=None, h=520, extra=None):
    """แผนที่จุดสาขา สีตามการตัดสินใจ (ไม่ต้องใช้ token) extra = DataFrame ทำเลใหม่ (ดาวสีทอง)"""
    traces = []
    for d in DEC_COLORS:
        g = df[df[color_col] == d]
        if g.empty:
            continue
        sz = (g[size_col] / df[size_col].max() * 30 + 8).tolist() if size_col else 12
        traces.append(dict(lat=g[lat], lon=g[lon], mode="markers", name=f"{DEC_SHAPES[d]} {d}", marker=dict(size=sz, color=DEC_COLORS[d], opacity=.85),
                           text=g[text], hovertemplate="%{text}<extra></extra>"))
    if extra is not None and len(extra):
        traces.append(dict(lat=extra[lat], lon=extra[lon], mode="markers", name="◎ ทำเลที่น่าเปิด", marker=dict(size=16, color="#F59E0B", opacity=.95),
                           text=extra["name"], hovertemplate="%{text}<extra></extra>"))
    center = dict(lat=13.3, lon=101.0)
    if hasattr(go, "Scattermap"):          # plotly >= 5.24 (ไม่ต้องใช้ token)
        fig = go.Figure([go.Scattermap(**t) for t in traces])
        fig.update_layout(map=dict(style="carto-positron", center=center, zoom=4.7))
    else:
        fig = go.Figure([go.Scattermapbox(**t) for t in traces])
        fig.update_layout(mapbox=dict(style="carto-positron", center=center, zoom=4.7))
    fig.update_layout(height=h, margin=dict(l=0, r=0, t=0, b=0), font=dict(family=FONT), legend=dict(orientation="h", y=1.02, x=0))
    return fig


def rival_map(prov, ours, h=560, prov_name="JIB (สาขาต่อจังหวัด)", prov_color="#1E4D9B"):
    """แผนที่คู่แข่ง: วงกลมตามจำนวนสาขา JIB ต่อจังหวัด + จุดสาขาตัวอย่างจำลองแยกสีตามร้าน (prov: lat lon n label, ours: lat lon label)"""
    traces = []
    if len(prov):
        sz = (prov["n"] / max(prov["n"].max(), 1) * 34 + 7).tolist()
        traces.append(dict(lat=prov["lat"], lon=prov["lon"], mode="markers", name=prov_name,
                           marker=dict(size=sz, color=prov_color, opacity=.45), text=prov["label"], hovertemplate="%{text}<extra></extra>"))
    if len(ours):
        from .config import CHAIN_COLORS
        if "chain" in ours:
            for cn, g in ours.groupby("chain"):
                traces.append(dict(lat=g["lat"], lon=g["lon"], mode="markers", name=f"● {cn} (สาขาตัวอย่าง จำลอง)",
                                   marker=dict(size=10, color=CHAIN_COLORS.get(cn, "#E8710A"), opacity=.95), text=g["label"], hovertemplate="%{text}<extra></extra>"))
        else:
            traces.append(dict(lat=ours["lat"], lon=ours["lon"], mode="markers", name="● สาขาตัวอย่าง (จำลอง)",
                               marker=dict(size=9, color="#E8710A", opacity=.95), text=ours["label"], hovertemplate="%{text}<extra></extra>"))
    center = dict(lat=13.3, lon=101.0)
    if hasattr(go, "Scattermap"):
        fig = go.Figure([go.Scattermap(**t) for t in traces])
        fig.update_layout(map=dict(style="carto-positron", center=center, zoom=4.7))
    else:
        fig = go.Figure([go.Scattermapbox(**t) for t in traces])
        fig.update_layout(mapbox=dict(style="carto-positron", center=center, zoom=4.7))
    fig.update_layout(height=h, margin=dict(l=0, r=0, t=0, b=0), font=dict(family=FONT), legend=dict(orientation="h", y=1.02, x=0))
    return fig


def donut(labels, values, colors=None, center="", h=340, fmt=".1f"):
    """กราฟวงกลมแบบโดนัท (มีรูตรงกลาง) ตัวหนังสือกลางวง = center  สี/ลำดับเดียวกับกราฟอื่นของร้านนั้น"""
    fig = go.Figure(go.Pie(labels=list(labels), values=list(values), hole=.58, sort=False, direction="clockwise",
                           marker=dict(colors=colors, line=dict(color="#FFFFFF", width=2)),
                           texttemplate="%{percent:.0%}", textposition="outside",
                           hovertemplate="%{label}: %{value:,.1f} (%{percent:.1%})<extra></extra>"))
    if center:
        fig.add_annotation(text=center, showarrow=False, font=dict(size=16, color=C["navy"], family=FONT))
    return _layout(fig, "", "", "", h, legend=True)
