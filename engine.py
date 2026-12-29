import json, os, csv, time, threading, collections
import numpy as np
from data import generate_history
from strategies import positions, apply_band
from broker import PaperBroker

class Engine:
    def __init__(self, cfg, selected, market, closes, out_dir="."):
        self.cfg, self.selected, self.m, self.closes = cfg, selected, market, {a: list(v) for a, v in closes.items()}
        self.b = PaperBroker(cfg.start_capital, cfg.fee, cfg.slippage)
        self.out = out_dir; self.bar = 0
        p0 = {a: self.closes[a][-1] for a in cfg.assets}
        self.p0 = p0
        self.peak = self.day_start = cfg.start_capital
        self.halt_until = -1; self.no_entry_until = -1; self.status = "ACTIVO"
        self.series = collections.deque(maxlen=2000); self.trades = collections.deque(maxlen=40)
        self.n_trades = 0; self.eq_hist = [cfg.start_capital]; self.maxdd = 0.0; self.halts = 0
        self.state = {}; self.lock = threading.Lock()
        self.journal = os.path.join(out_dir, "journal.csv")
        self.last_key = None
        if not os.path.exists(self.journal):
            with open(self.journal, "w", newline="") as f:
                csv.writer(f).writerow(["dia", "activo", "lado", "unidades", "precio", "valor", "comision"])

    def desired(self, a):
        c = np.array(self.closes[a][-1500:])
        if not self.selected: return 0.0
        pos = np.mean([positions(k, c, **kw)[-1] for _, (k, kw) in self.selected])
        rv = np.std(np.diff(c)[-168:] / c[-169:-1]) * np.sqrt(self.cfg.bars_per_year)
        return float(pos * (min(self.cfg.max_weight, self.cfg.target_vol / rv) if rv > 0 else 0))

    def _trade(self, a, side, value, price):
        t = self.b.market_order(a, side, value, price)
        if t:
            self.n_trades += 1; t["dia"] = round(self.bar / 24, 1); self.trades.appendleft(t)
            with open(self.journal, "a", newline="") as f:
                csv.writer(f).writerow([t["dia"], a, side, f'{t["units"]:.6f}', f'{t["price"]:.2f}', f'{t["value"]:.2f}', f'{t["fee"]:.2f}'])

    def tick(self, prices=None, trade=True):
        cfg = self.cfg
        if prices is None: prices = self.m.step()
        if not trade:
            return self._snapshot(prices, self.b.equity(prices), False)
        self.bar += 1
        for a in cfg.assets: self.closes[a].append(prices[a])
        eq = self.b.equity(prices)
        if self.bar % 24 == 0: self.day_start = eq
        self.peak = max(self.peak, eq); dd = eq / self.peak - 1
        flat = self.bar < self.halt_until
        if not flat and dd < -cfg.max_drawdown:
            self.halt_until = self.bar + cfg.cooldown_bars; flat = True; self.halts += 1
        no_entry = self.bar < self.no_entry_until or (self.day_start - eq) / self.day_start > cfg.daily_loss_limit
        if (self.day_start - eq) / self.day_start > cfg.daily_loss_limit: self.no_entry_until = self.bar + 24
        self.status = "PAUSA (circuit breaker)" if flat else ("SIN NUEVAS COMPRAS (límite diario)" if no_entry else ("ACTIVO" if self.selected else "SIN VENTAJA: EN EFECTIVO"))
        sleeve = eq / len(cfg.assets)
        for a in cfg.assets:
            px = prices[a]; val = self.b.units.get(a, 0) * px; cur = val / sleeve
            want = 0.0 if flat else self.desired(a)
            if no_entry and want > cur: want = cur
            new = apply_band(want, cur, cfg.rebalance_band)
            if new == cur: continue
            delta = new * sleeve - val
            if new == 0: self._trade(a, "sell", val + 1, px)
            elif delta > 0: self._trade(a, "buy", delta, px)
            else: self._trade(a, "sell", -delta, px)
        if self.bar == self.halt_until: self.peak = self.b.equity(prices)
        eq = self.b.equity(prices); self.eq_hist.append(eq)
        return self._snapshot(prices, eq, True)

    def _snapshot(self, prices, eq, trade):
        cfg = self.cfg
        if not trade: self.peak = max(self.peak, eq)
        bench = sum(cfg.start_capital / len(cfg.assets) * prices[a] / self.p0[a] for a in cfg.assets)
        self.maxdd = min(self.maxdd, eq / self.peak - 1 if self.peak else 0)
        if trade: self.series.append([round(eq, 2), round(bench, 2)])
        r = np.diff(self.eq_hist[-24 * 60:]) / np.array(self.eq_hist[-24 * 60:-1]) if len(self.eq_hist) > 49 else np.array([0.0])
        shp = float(r.mean() / r.std() * np.sqrt(cfg.bars_per_year)) if r.std() > 0 else 0.0
        pos = [dict(asset=a, units=self.b.units.get(a, 0), price=prices[a], value=self.b.units.get(a, 0) * prices[a],
                    weight=self.b.units.get(a, 0) * prices[a] / eq) for a in cfg.assets]
        with self.lock:
            self.state = dict(modo="SIMULACIÓN", actualizado=time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()), dia=round(self.bar / 24, 1), status=self.status, equity=eq, bench=bench,
                ret=eq / cfg.start_capital - 1, bench_ret=bench / cfg.start_capital - 1, dd=eq / self.peak - 1,
                maxdd=self.maxdd, sharpe=shp, fees=self.b.fees_paid, cash=self.b.cash, n_trades=self.n_trades,
                halts=self.halts, positions=pos, trades=list(self.trades), series=list(self.series) + ([] if trade else [[round(eq, 2), round(bench, 2)]]),
                strategies=[n for n, _ in self.selected])
        return self.state

    def dump(self):
        with self.lock:
            tmp = os.path.join(self.out, "state.json.tmp")
            json.dump(self.state, open(tmp, "w")); os.replace(tmp, os.path.join(self.out, "state.json"))

    KEYS = ["last_key", "bar", "peak", "day_start", "halt_until", "no_entry_until", "n_trades", "maxdd", "halts", "p0"]
    def save(self, path):
        d = {k: getattr(self, k) for k in self.KEYS}
        d.update(cash=self.b.cash, units=self.b.units, fees=self.b.fees_paid, eq_hist=self.eq_hist[-1500:],
                 series=list(self.series), trades=list(self.trades))
        json.dump(d, open(path + ".tmp", "w")); os.replace(path + ".tmp", path)
    def load(self, path):
        d = json.load(open(path))
        for k in self.KEYS: setattr(self, k, d.get(k))
        self.b.cash, self.b.units, self.b.fees_paid = d["cash"], d["units"], d["fees"]
        self.eq_hist = d["eq_hist"]; self.series.extend(d["series"]); self.trades.extend(d["trades"])
