"""Anti-suerte: walk-forward (entrena en el pasado, juzga en datos no vistos) + PBO (CSCV)."""
import numpy as np, pandas as pd
from itertools import combinations
from strategies import build_grid, positions, apply_band

def sleeve_returns(close, pos, cfg):
    ret = np.zeros(len(close)); ret[1:] = close[1:] / close[:-1] - 1
    rv = pd.Series(ret).rolling(168).std().values * np.sqrt(cfg.bars_per_year)
    size = np.nan_to_num(np.where(rv > 0, np.minimum(cfg.max_weight, cfg.target_vol / np.where(rv > 0, rv, 1)), 0.0))
    desired, held, h = pos * size, np.zeros(len(close)), 0.0
    for i in range(len(close)):
        h = apply_band(desired[i], h, cfg.rebalance_band); held[i] = h
    prev = np.concatenate([[0], held[:-1]])
    return prev * ret - np.abs(np.diff(prev, prepend=0)) * (cfg.fee + cfg.slippage)

def portfolio_returns(closes, spec, cfg):
    kind, kw = spec
    return np.mean([sleeve_returns(c, positions(kind, c, **kw), cfg) for c in closes.values()], axis=0)

def sharpe(r, bpy=8760):
    r = np.asarray(r); sd = r.std()
    return 0.0 if sd == 0 else r.mean() / sd * np.sqrt(bpy)

def sharpe_cols(M, bpy=8760):
    sd = M.std(axis=0); sd[sd == 0] = np.inf
    return M.mean(axis=0) / sd * np.sqrt(bpy)

def max_dd(r):
    e = np.cumprod(1 + np.asarray(r)); return float((e / np.maximum.accumulate(e) - 1).min())

def pbo(M, S=8):
    T, N = M.shape; blocks = np.array_split(np.arange(T), S); lg = []
    for comb in combinations(range(S), S // 2):
        i_is = np.concatenate([blocks[i] for i in comb])
        i_oo = np.concatenate([blocks[i] for i in range(S) if i not in comb])
        b = np.argmax(sharpe_cols(M[i_is])); so = sharpe_cols(M[i_oo])
        w = ((so < so[b]).sum() + 1) / (N + 1); lg.append(np.log(w / (1 - w)))
    return float((np.array(lg) <= 0).mean())

def evaluate_and_select(closes, cfg, split=0.6, verbose=True):
    grid = build_grid(); names = list(grid)
    M = np.column_stack([portfolio_returns(closes, grid[n], cfg) for n in names])
    k = int(len(M) * split)
    tr, te = M[:k], M[k:]
    s_tr, s_te = sharpe_cols(tr), sharpe_cols(te)
    p = pbo(M)
    bh = np.mean([np.r_[0, np.diff(c) / c[:-1]] for c in closes.values()], axis=0)
    order = np.argsort(-s_tr)
    chosen = [names[i] for i in order[:3] if s_tr[i] > 0 and s_te[i] > 0]
    if verbose:
        print(f"{'estrategia':22s} {'Sharpe train':>12s} {'Sharpe test':>12s} {'Ret test':>9s} {'MaxDD test':>10s}")
        for i in order:
            print(f"{names[i]:22s} {s_tr[i]:12.2f} {s_te[i]:12.2f} {np.prod(1+te[:,i])-1:9.1%} {max_dd(te[:,i]):10.1%}")
        print(f"{'comprar y mantener':22s} {sharpe(bh[:k]):12.2f} {sharpe(bh[k:]):12.2f} {np.prod(1+bh[k:])-1:9.1%} {max_dd(bh[k:]):10.1%}")
        print(f"\nPBO (prob. de que el mejor in-sample sea suerte): {p:.0%}")
    deploy = bool(chosen) and p <= 0.5
    return dict(selected=[(n, grid[n]) for n in chosen] if deploy else [], pbo=p, deploy=deploy)
