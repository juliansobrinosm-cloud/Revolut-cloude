"""Precios reales de Revolut X (endpoints públicos, sin clave). Doc: developer.revolut.com/docs/x-api"""
import json, time, urllib.request, urllib.parse, urllib.error
BASE = "https://revx.revolut.com/api/1.0/public/"
H = 3_600_000

def _get(path, params, tries=6):
    req = urllib.request.Request(BASE + path + "?" + urllib.parse.urlencode(params),
                                 headers={"Accept": "application/json", "User-Agent": "paper-bot/1.0"})
    for _ in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(int(e.headers.get("Retry-After", "1500")) / 1000 + 0.5); continue
            raise
    raise RuntimeError("429 repetidos")

def parse_candles(p): return [(int(c["start"]), float(c["close"])) for c in p["data"]]
def parse_tickers(p): return {t["symbol"].replace("/", "-"): float(t["mid"]) for t in p["data"]}

class RevolutFeed:
    def __init__(self, assets, quote="EUR", region="EEA"):
        self.assets, self.quote, self.region = list(assets), quote, region
    def sym(self, a): return f"{a}-{self.quote}"
    def history(self, a, n=1000):
        """Últimas n velas de 1h YA CERRADAS."""
        now = int(time.time() * 1000)
        c = parse_candles(_get(f"candles/{self.sym(a)}", dict(interval=60, until=now, region=self.region)))
        time.sleep(1.1)
        return [x for x in c if x[0] + H <= now][-n:]
    def ticker(self):
        syms = ",".join(self.sym(a) for a in self.assets)
        t = parse_tickers(_get("tickers", dict(symbols=syms, region=self.region)))
        return {a: t[self.sym(a)] for a in self.assets}
