from dataclasses import dataclass

@dataclass
class Config:
    assets: tuple = ("BTC", "ETH", "SOL")
    start_capital: float = 10_000.0     # EUR simulados
    fee: float = 0.0009                 # comisión taker (VERIFICAR tarifa real en Revolut X)
    slippage: float = 0.0005            # deslizamiento por orden a mercado
    target_vol: float = 0.35            # volatilidad anual objetivo por posición
    max_weight: float = 1.0             # sin apalancamiento: máx. 100% del "sleeve"
    rebalance_band: float = 0.10        # no operar por cambios pequeños (ahorra comisiones)
    max_drawdown: float = 0.15          # circuit breaker: liquida y se para
    cooldown_bars: int = 72             # horas de pausa tras el circuit breaker
    daily_loss_limit: float = 0.03      # pérdida diaria máx. antes de dejar de comprar
    history_bars: int = 17_520          # 2 años de velas horarias
    bars_per_year: int = 8_760
    seed: int = 7
