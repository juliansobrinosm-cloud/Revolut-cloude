"""Paper trading en vivo con precios REALES de Revolut X. Opera en simulación (sin dinero)."""
import json, os, sys, time, traceback
from config import Config
from feed import RevolutFeed, H
from data import load_real
from validation import evaluate_and_select
from strategies import build_grid
from engine import Engine

def aligned(hist, assets):
    keys = set.intersection(*[{s // H for s, _ in hist[a]} for a in assets])
    ks = sorted(keys)
    return ks, {a: [c for s, c in hist[a] if s // H in keys] for a in assets}

def main_live(a, HERE, serve, feed=None):
    cfg = Config(); feed = feed or RevolutFeed(cfg.assets, a.quote, a.region)
    sel_path, st_path = os.path.join(HERE, "seleccion.json"), os.path.join(HERE, "estado_bot.json")
    grid = build_grid()
    if os.path.exists(sel_path):
        names = json.load(open(sel_path))["selected"]
    else:
        if not a.data: sys.exit("Falta --data (CSV de download_revolut.py) para validar las estrategias la primera vez.")
        res = evaluate_and_select(load_real(a.data, cfg.assets, a.quote), cfg)
        names = [n for n, _ in res["selected"]]; json.dump(dict(selected=names, pbo=res["pbo"]), open(sel_path, "w"))
    print("Estrategias en uso:", names or "NINGUNA (sin ventaja demostrable -> efectivo)")
    hist = {x: feed.history(x, 1000) for x in cfg.assets}
    keys, allc = aligned(hist, cfg.assets)
    saved = json.load(open(st_path)) if os.path.exists(st_path) else None
    sk = saved.get("last_key") if saved else None
    cut = len([k for k in keys if k <= sk]) if sk else len(keys)
    closes = {x: allc[x][:cut] for x in cfg.assets}
    eng = Engine(cfg, [(n, grid[n]) for n in names], None, closes, HERE)
    if saved:
        eng.load(st_path); print(f"Estado recuperado: día {eng.bar/24:.1f}")
    else:
        eng.p0 = {x: closes[x][-1] for x in cfg.assets}
    last_key = sk or keys[-1]
    pending = [i for i, k in enumerate(keys) if k > last_key]
    for i in pending:   # velas cerradas mientras el bot estaba parado
        eng.tick({x: allc[x][i] for x in cfg.assets}, trade=True); last_key = keys[i]; eng.last_key = last_key
        print(f"[vela recuperada] día {eng.state['dia']:.1f} equity {eng.state['equity']:.2f}", flush=True)
    eng.last_key = last_key; eng.save(st_path)
    if a.once:
        eng.tick(feed.ticker(), trade=False); eng.dump(); print("Ciclo completado.", eng.state["status"], f"equity {eng.state['equity']:.2f}"); return
    if serve: serve(eng, a.port); print(f"Panel en vivo: http://127.0.0.1:{a.port}")
    n = 0
    while True:
        n += 1
        try:
            new = {x: feed.history(x, 3) for x in cfg.assets}
            k2, c2 = aligned(new, cfg.assets)
            fresh = [(k, i) for i, k in enumerate(k2) if k > last_key]
            for k, i in fresh:
                eng.tick({x: c2[x][i] for x in cfg.assets}, trade=True); last_key = k; eng.last_key = k; eng.save(st_path)
                s = eng.state; print(f"[vela cerrada] día {s['dia']:.1f} equity {s['equity']:.2f} ({s['ret']:+.1%}) {s['status']}", flush=True)
            if not fresh: eng.tick(feed.ticker(), trade=False)
            eng.dump()
        except Exception:
            print("Error temporal (se reintenta):", traceback.format_exc().splitlines()[-1], flush=True)
        if a.max_polls and n >= a.max_polls: break
        time.sleep(a.poll)
