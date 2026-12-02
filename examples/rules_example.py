"""Example rules for scripts/backtest.py.

Each rule_<name>(d) returns signals: (i, side, stop[, entry[, tag]]) or dicts.
`d` is described in backtest.py's docstring. Keep rules mechanical: if a computer
cannot check it bar by bar, it cannot be tested.

Run:
  python3 scripts/backtest.py examples/rules_example.py --asset BTC=data/btc --asset SOL=data/sol
"""
import math


def rule_breakout_by_crowding(d, look=24, crowd_pct=0.90):
    """Breakouts / breakdowns, split by open-interest crowding.

    Event: a 1h close beyond the prior `look`-bar high (long) or low (short).
    Stop: 0.5 ATR back inside the broken level. Tag: 'crowded' when OI is at or
    above the `crowd_pct` percentile of the prior 72 bars, else 'normal'.
    Needs OI data. If 'crowded' tests as AVOID, it is a candidate gate.
    """
    out, last = [], {1: -99, -1: -99}
    C, H, L, atr, OI = d["C"], d["H"], d["L"], d["atr"], d["OI"]
    for t in range(72, len(C) - 1):
        if math.isnan(OI[t]):
            continue
        hi, lo = H[t - look:t].max(), L[t - look:t].min()
        for side, broke, lvl in ((1, C[t] > hi, hi), (-1, C[t] < lo, lo)):
            if not broke or t - last[side] < 6:
                continue
            stop = lvl - side * 0.5 * atr[t]
            if (side == 1 and stop >= C[t]) or (side == -1 and stop <= C[t]):
                stop = C[t] - side * 0.5 * atr[t]
            tag = "crowded" if d["pct_rank"](OI, t, 72) >= crowd_pct else "normal"
            out.append((t, side, stop, None, tag))
            last[side] = t
    return out


def rule_prior_day_low_hug(d, entry_atr=0.1, stop_atr=0.3):
    """Limit buy just above the prior-day low with the stop just under it
    (and the mirror at the prior-day high). Tests whether entries hugging an
    obvious pool of stops get swept. AVOID here = candidate gate."""
    pdh, pdl = d["prior_day"]()
    out, used = [], set()
    for t in range(72, len(d["C"]) - 1):
        a = d["atr"][t]
        for side, lvl in ((1, pdl[t]), (-1, pdh[t])):
            if math.isnan(lvl) or (d["day"][t], side) in used:
                continue
            entry = lvl + side * entry_atr * a
            touched = d["L"][t] <= entry if side == 1 else d["H"][t] >= entry
            if touched:
                used.add((d["day"][t], side))
                out.append(dict(i=t, side=side, stop=lvl - side * stop_atr * a, entry=entry))
    return out


def rule_value_edge_rejection(d, look=24):
    """A volume-profile-flavoured rule without profile data: rejection of the
    prior 24h range edge. Long when a bar trades below the prior 24h low and
    closes back above it; stop 0.1 ATR under the bar's low. Mirror for shorts."""
    out, last = [], -99
    for t in range(72, len(d["C"]) - 1):
        if t - last < 6:
            continue
        lo, hi, a = d["L"][t - look:t].min(), d["H"][t - look:t].max(), d["atr"][t]
        if d["L"][t] < lo and d["C"][t] > lo:
            out.append((t, 1, d["L"][t] - 0.1 * a)); last = t
        elif d["H"][t] > hi and d["C"][t] < hi:
            out.append((t, -1, d["H"][t] + 0.1 * a)); last = t
    return out
