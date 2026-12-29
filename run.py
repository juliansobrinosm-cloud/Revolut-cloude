import sys, time, argparse, threading, http.server, json, os
from config import Config
from data import generate_history
from validation import evaluate_and_select
from engine import Engine

HERE = os.path.dirname(os.path.abspath(__file__))

def serve(engine, port):
    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            if self.path.startswith("/state.json"):
                with engine.lock: body = json.dumps(engine.state).encode(); ct = "application/json"
            else:
                body = open(os.path.join(HERE, "dashboard.html"), "rb").read(); ct = "text/html; charset=utf-8"
            self.send_response(200); self.send_header("Content-Type", ct); self.end_headers(); self.wfile.write(body)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["validate", "sim", "live"])
    ap.add_argument("--speed", type=float, default=2.0, help="velas simuladas (1 vela = 1 hora) por segundo")
    ap.add_argument("--days", type=int, default=0, help="parar tras N días simulados (0 = infinito)")
    ap.add_argument("--fast", action="store_true", help="sin esperas")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--data", default="", help="carpeta con CSV reales de download_revolut.py (solo validate)")
    ap.add_argument("--quote", default="EUR")
    ap.add_argument("--region", default="EEA"); ap.add_argument("--poll", type=int, default=60)
    ap.add_argument("--max-polls", type=int, default=0); ap.add_argument("--once", action="store_true")
    a = ap.parse_args()
    cfg = Config(seed=a.seed)
    if a.mode == "live":
        from live import main_live
        return main_live(a, HERE, serve)
    if a.data:
        from data import load_real
        closes = load_real(a.data, cfg.assets, a.quote); market = None
        print(f"Datos REALES de Revolut X: {len(next(iter(closes.values())))} velas por activo")
        if a.mode == "sim": sys.exit("La simulación en vivo con datos reales es el siguiente paso; por ahora usa 'validate'.")
    else:
        print("Generando 2 años de histórico sintético y validando estrategias...")
        market, closes = generate_history(cfg)
    res = evaluate_and_select(closes, cfg)
    if a.data and a.mode == "validate":
        json.dump(dict(selected=[n for n, _ in res["selected"]], pbo=res["pbo"]), open(os.path.join(HERE, "seleccion.json"), "w"))
        print("Selección guardada en seleccion.json:", [n for n, _ in res["selected"]] or "NINGUNA")
    if a.mode == "validate": return
    print("\nDESPLIEGUE:", [n for n, _ in res["selected"]] or "NINGUNO (sin ventaja demostrable -> efectivo)")
    eng = Engine(cfg, res["selected"], market, closes, HERE)
    if not a.fast: serve(eng, a.port); print(f"Panel en vivo: http://127.0.0.1:{a.port}")
    print(f"{'día':>5s} {'equity':>10s} {'bench':>10s} {'ret':>7s} {'dd':>7s} {'ops':>5s}  estado")
    try:
        while a.days == 0 or eng.bar < a.days * 24:
            s = eng.tick(); eng.dump()
            if eng.bar % (24 * (7 if a.fast else 1)) == 0:
                print(f"{s['dia']:5.0f} {s['equity']:10.2f} {s['bench']:10.2f} {s['ret']:7.1%} {s['dd']:7.1%} {s['n_trades']:5d}  {s['status']}", flush=True)
            if not a.fast: time.sleep(1 / a.speed)
    except KeyboardInterrupt:
        pass
    s = eng.state
    print(f"\nFINAL día {s['dia']:.0f}: equity {s['equity']:.2f} ({s['ret']:+.1%}) | buy&hold {s['bench_ret']:+.1%} | "
          f"maxDD {s['maxdd']:.1%} | comisiones {s['fees']:.2f} | operaciones {s['n_trades']} | pausas {s['halts']}")

if __name__ == "__main__":
    main()
