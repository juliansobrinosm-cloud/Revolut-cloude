import numpy as np, pandas as pd

def apply_band(desired, held, band):
    """Misma regla en backtest y en vivo: solo opera si el cambio supera la banda."""
    if desired == 0 and held > 0:
        return 0.0
    return desired if abs(desired - held) > band else held

def trend(c, fast, slow):
    s = pd.Series(c)
    pos = (s.ewm(span=fast, adjust=False).mean() > s.ewm(span=slow, adjust=False).mean()).astype(float).values.copy()
    pos[:slow] = 0
    return pos

def breakout(c, n):
    s = pd.Series(c).shift(1)
    hi, lo = s.rolling(n).max().values, s.rolling(max(2, n // 2)).min().values
    pos, cur = np.zeros(len(c)), 0.0
    for i in range(len(c)):
        if np.isnan(hi[i]):
            continue
        if cur == 0 and c[i] > hi[i]: cur = 1.0
        elif cur == 1 and c[i] < lo[i]: cur = 0.0
        pos[i] = cur
    return pos

def meanrev(c, period, lo):
    d = pd.Series(c).diff()
    up = d.clip(lower=0).ewm(alpha=1 / period, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / period, adjust=False).mean()
    rsi = (100 - 100 / (1 + up / dn.replace(0, np.nan))).fillna(50).values
    pos, cur = np.zeros(len(c)), 0.0
    for i in range(period, len(c)):
        if cur == 0 and rsi[i] < lo: cur = 1.0
        elif cur == 1 and rsi[i] > 55: cur = 0.0
        pos[i] = cur
    return pos

FUNCS = {"trend": trend, "breakout": breakout, "meanrev": meanrev}

def positions(kind, close, **kw):
    return FUNCS[kind](np.asarray(close, dtype=float), **kw)

def build_grid():
    g = {}
    for f, s in [(12, 48), (24, 96), (48, 192), (24, 168), (72, 336)]:
        g[f"tendencia_{f}_{s}"] = ("trend", dict(fast=f, slow=s))
    for n in (24, 48, 96, 168):
        g[f"ruptura_{n}"] = ("breakout", dict(n=n))
    for lo in (25, 30, 35):
        g[f"reversion_rsi{lo}"] = ("meanrev", dict(period=14, lo=lo))
    return g
