import os, time, uuid, json

class PaperBroker:
    """Broker simulado: comisiones y deslizamiento como en real."""
    def __init__(self, cash, fee, slip):
        self.cash, self.fee, self.slip, self.units, self.fees_paid = cash, fee, slip, {}, 0.0

    def equity(self, prices):
        return self.cash + sum(u * prices[a] for a, u in self.units.items())

    def market_order(self, asset, side, value, price):
        if side == "buy":
            px = price * (1 + self.slip)
            value = min(value, self.cash / (1 + self.fee))
            if value < 5: return None
            u, fee = value / px, value * self.fee
            self.cash -= value + fee; self.units[asset] = self.units.get(asset, 0) + u
        else:
            px = price * (1 - self.slip)
            u = min(value / px, self.units.get(asset, 0))
            if u * px < 5 and value < self.units.get(asset, 0) * px: return None
            value = u * px; fee = value * self.fee
            self.cash += value - fee; self.units[asset] = self.units.get(asset, 0) - u
        self.fees_paid += fee
        return dict(asset=asset, side=side, units=u, price=px, value=value, fee=fee)

class RevolutXBroker:
    """ESQUELETO para producción. NO verificado contra la documentación oficial:
    antes de usarlo, revisa la API de Revolut X (autenticación por clave Ed25519,
    cabeceras, símbolos y formato de órdenes) y pruébalo con importes mínimos.
    Está bloqueado salvo que LIVE_TRADING=YES esté definido."""
    BASE = "https://revx.revolut.com/api/1.0"   # comprobar

    def __init__(self):
        if os.environ.get("LIVE_TRADING") != "YES":
            raise RuntimeError("Modo real bloqueado. Define LIVE_TRADING=YES sólo tras validar todo.")
        self.api_key = os.environ["REVX_API_KEY"]
        self.private_key_pem = os.environ["REVX_PRIVATE_KEY_PEM"]

    def equity(self, prices):
        raise NotImplementedError("GET balances + precios")

    def market_order(self, asset, side, value, price):
        # POST /orders  {client_order_id: uuid, symbol: f"{asset}-USD", side, order_configuration: {...}}
        # firmar timestamp+método+ruta+cuerpo con Ed25519 -> cabeceras de la API
        raise NotImplementedError("Completar y verificar con la documentación oficial de Revolut X")
