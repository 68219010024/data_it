"""สถิติสำรองเมื่อเครื่องไม่มี scipy (ให้หน้าเว็บเปิดได้เสมอ)

ใช้เฉพาะตอน import scipy ไม่ได้ ค่าสถิติคำนวณเหมือน scipy ส่วนค่า p ใช้สูตรประมาณ (ต่างจาก scipy ไม่เกินราว 0.01)
ติดตั้ง scipy ด้วย  pip install -r requirements.txt  แล้วเว็บจะกลับไปใช้ scipy เอง
"""
from __future__ import annotations

import math
from collections import namedtuple

import numpy as np
import pandas as pd

Res = namedtuple("Res", "statistic pvalue")
AVAILABLE = True


def _norm_sf(z: float) -> float:
    return 0.5 * math.erfc(z / math.sqrt(2))


def _t_two_sided(t: float, df: float) -> float:
    if df <= 0 or not np.isfinite(t):
        return 0.0 if np.isfinite(df) else 1.0
    z = abs(t) * (1 - 1 / (4 * df)) / math.sqrt(1 + t * t / (2 * df))
    return min(1.0, 2 * _norm_sf(z))


def _chi2_sf(x: float, df: int) -> float:
    if x <= 0:
        return 1.0
    z = ((x / df) ** (1 / 3) - (1 - 2 / (9 * df))) / math.sqrt(2 / (9 * df))   # Wilson-Hilferty
    return _norm_sf(z)


def skew(a) -> float:
    a = np.asarray(pd.Series(a).dropna(), dtype=float)
    m = a.mean()
    s2 = ((a - m) ** 2).mean()
    return float(((a - m) ** 3).mean() / s2 ** 1.5) if s2 > 0 else 0.0


def spearmanr(a, b, nan_policy="propagate"):
    df = pd.DataFrame({"a": list(a), "b": list(b)}).dropna()
    r = float(df["a"].rank().corr(df["b"].rank()))
    n = len(df)
    t = r * math.sqrt((n - 2) / max(1e-12, 1 - r * r))
    return Res(r, _t_two_sided(t, n - 2))


def kruskal(*groups):
    g = [np.asarray(pd.Series(x).dropna(), dtype=float) for x in groups]
    allv = np.concatenate(g)
    rk = pd.Series(allv).rank().to_numpy()
    n = len(allv)
    h, i = 0.0, 0
    for x in g:
        h += rk[i:i + len(x)].sum() ** 2 / len(x)
        i += len(x)
    h = 12 / (n * (n + 1)) * h - 3 * (n + 1)
    _, cnt = np.unique(allv, return_counts=True)
    h /= 1 - (cnt ** 3 - cnt).sum() / (n ** 3 - n)
    return Res(float(h), _chi2_sf(h, len(g) - 1))


def wilcoxon(a, b):
    d = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    d = d[d != 0]
    n = len(d)
    rk = pd.Series(np.abs(d)).rank().to_numpy()
    w = min(rk[d > 0].sum(), rk[d < 0].sum())
    mu, sd = n * (n + 1) / 4, math.sqrt(n * (n + 1) * (2 * n + 1) / 24)
    return Res(float(w), min(1.0, 2 * _norm_sf(abs(w - mu) / sd)) if sd else 1.0)
