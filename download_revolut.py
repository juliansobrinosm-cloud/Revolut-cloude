"""Descarga velas OHLCV públicas de Revolut X (sin clave de API) a CSV.
Endpoint: GET https://revx.revolut.com/api/1.0/public/candles/{symbol}?interval=60&since=..&until=..&region=EEA
Máx. 1000 velas por petición y 1 petición/segundo. Ejecútalo en TU equipo (mi entorno no llega a ese dominio).
Uso: python download_revolut.py --assets BTC ETH SOL --quote EUR --years 2
"""
import argparse, csv, json, os, time, urllib.request, urllib.error, urllib.parse

BASE = "https://revx.revolut.com/api/1.0/public/candles/"
H = 3600 * 1000

def fetch(symbol, since, until, region, interval=60):
    q = urllib.parse.urlencode(dict(interval=interval, since=since, until=until, region=region))
    req = urllib.request.Request(f"{BASE}{symbol}?{q}", headers={"Accept": "application/json", "User-Agent": "paper-bot/1.0"})
    for _ in range(6):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)["data"]
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(int(e.headers.get("Retry-After", "1500")) / 1000 + 0.5); continue
            raise
    raise RuntimeError("Demasiados 429")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--assets", nargs="+", default=["BTC", "ETH", "SOL"])
    ap.add_argument("--quote", default="EUR"); ap.add_argument("--region", default="EEA")
    ap.add_argument("--years", type=float, default=2.0); ap.add_argument("--out", default="datos")
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    end = int(time.time() * 1000); start = end - int(a.years * 365 * 24 * H)
    for asset in a.assets:
        sym, rows, t, empty = f"{asset}-{a.quote}", {}, start, 0
        while t < end:
            data = fetch(sym, t, min(t + 1000 * H, end), a.region)
            for c in data: rows[int(c["start"])] = (c["start"], c["open"], c["high"], c["low"], c["close"], c["volume"])
            empty = empty + 1 if not data else 0
            t += 1000 * H; time.sleep(1.1)
            print(f"\r{sym}: {len(rows)} velas", end="", flush=True)
        path = os.path.join(a.out, f"{sym}_60.csv")
        with open(path, "w", newline="") as f:
            w = csv.writer(f); w.writerow(["start", "open", "high", "low", "close", "volume"])
            w.writerows(rows[k] for k in sorted(rows))
        print(f"\n -> {path}")
if __name__ == "__main__":
    main()
