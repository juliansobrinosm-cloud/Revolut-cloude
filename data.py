"""Mercado sintético 'realista': cambios de régimen, colas gruesas (t-Student),
volatilidad que se agrupa y correlación entre activos. Sustituible por datos reales (ver load_csv)."""
import numpy as np

#            precio inicial, vol anual, carga en el factor común
START = {"BTC": (60000., 0.55, 0.90), "ETH": (3000., 0.70, 0.80), "SOL": (150., 0.95, 0.70)}
REG = [("alcista", 1.2, 0.8), ("lateral", 0.0, 0.7), ("bajista", -1.2, 1.3)]  # nombre, deriva anual, mult. vol
P = np.array([[0.9985, 0.0010, 0.0005],
              [0.0012, 0.9980, 0.0008],
              [0.0008, 0.0012, 0.9980]])

class MarketSim:
    def __init__(self, assets, seed):
        self.rng = np.random.default_rng(seed)
        self.assets = list(assets)
        self.price = {a: START[a][0] for a in self.assets}
        self.reg, self.lv = 1, 0.0

    def _t(self):  # t-Student df=4 con varianza 1
        return self.rng.standard_t(4) / np.sqrt(2)

    def step(self):
        self.reg = int(self.rng.choice(3, p=P[self.reg]))
        _, mu, vm = REG[self.reg]
        self.lv = 0.985 * self.lv + 0.06 * self.rng.standard_normal()
        mult = vm * np.exp(self.lv)
        common, dt = self._t(), 1 / 8760
        for a in self.assets:
            _, vol, b = START[a]
            z = b * common + np.sqrt(1 - b * b) * self._t()
            s = vol * mult
            r = max((mu - 0.5 * s * s) * dt + s * np.sqrt(dt) * z, -0.5)
            self.price[a] *= np.exp(r)
        return dict(self.price)

def generate_history(cfg):
    m = MarketSim(cfg.assets, cfg.seed)
    closes = {a: [] for a in cfg.assets}
    for _ in range(cfg.history_bars):
        p = m.step()
        for a in cfg.assets:
            closes[a].append(p[a])
    return m, {a: np.array(v) for a, v in closes.items()}

def load_csv(path):
    """Para datos reales (p.ej. velas 1h de Binance public data): devuelve array de cierres."""
    import pandas as pd
    return pd.read_csv(path, header=None).iloc[:, 4].astype(float).values


def load_real(folder, assets, quote="EUR"):
    """Lee los CSV de download_revolut.py y alinea los activos por marca de tiempo."""
    import pandas as pd, os
    dfs = {a: pd.read_csv(os.path.join(folder, f"{a}-{quote}_60.csv")).set_index("start")["close"].astype(float) for a in assets}
    df = pd.concat(dfs, axis=1).dropna().sort_index()
    return {a: df[a].values.copy() for a in assets}
