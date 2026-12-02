#!/usr/bin/env python3
"""Test a trading rule against a random-entry baseline.

A rule only has an edge if it beats what the SAME stop size gets when entered on
every bar. Counting wins is not enough: in a trending month almost anything works.

Usage
  python3 backtest.py rules.py --asset BTC=data/btc --asset ETH=data/eth [--target-r 2] [--max-hold 48]

Each --asset NAME=PREFIX loads, in order of preference:
  PREFIX.csv                       columns t,open,high,low,close,volume[,buy_volume,oi_open,oi_close]
  PREFIX_candles.json              saved `points` TRADE_SIDE_AGNOSTIC_AGG result (required if no csv)
  PREFIX_buy.json, PREFIX_oi.json  optional TRADE_AGG side BUY and OPEN_INTEREST_AGG results

rules.py defines functions named rule_<name>(d). Each returns a list of signals:
  (i, side, stop)                 market entry at the close of bar i
  (i, side, stop, entry)          limit entry filled inside bar i at `entry`
  dict(i=, side=, stop=, entry=None, tag=None)   `tag` splits results into groups
side is +1 (long) or -1 (short). See examples/rules_example.py.

The data dict `d` holds numpy arrays: t, O, H, L, C, V, BUY, delta, dr (delta / volume),
OI, doi (OI change fraction per bar), atr, day (UTC date string), plus helpers
d["pct_rank"](series, i, lookback) and d["prior_day"] -> (pdh, pdl) arrays.

Fills: stop is assumed hit first when stop and target fall in the same bar.
No fees or slippage. Time exit at --max-hold bars.
"""
import argparse
import importlib.util
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from omdata import load_series  # noqa: E402


# ---------------------------------------------------------------- data
def load_asset(prefix):
    if os.path.exists(prefix + ".csv"):
        rows, _ = load_series(prefix + ".csv")
        get = lambda k: np.array([r.get(k, np.nan) for r in rows], float)  # noqa: E731
        t = [r["t"] for r in rows]
        O, H, L, C, V = (get(k) for k in ("open", "high", "low", "close", "volume"))
        BUY, OIo, OIc = get("buy_volume"), get("oi_open"), get("oi_close")
    else:
        rows, _ = load_series(prefix + "_candles.json")
        t = [r["t"] for r in rows]
        O, H, L, C, V = (np.array([r[k] for r in rows], float) for k in ("open", "high", "low", "close", "volume"))
        BUY = OIo = OIc = np.full(len(t), np.nan)
        if os.path.exists(prefix + "_buy.json"):
            m = {r["t"]: r["volume"] for r in load_series(prefix + "_buy.json")[0]}
            BUY = np.array([m.get(x, np.nan) for x in t], float)
        if os.path.exists(prefix + "_oi.json"):
            m = {r["t"]: r for r in load_series(prefix + "_oi.json")[0]}
            OIo = np.array([m[x]["open"] if x in m else np.nan for x in t], float)
            OIc = np.array([m[x]["close"] if x in m else np.nan for x in t], float)
    return make_dict(t, O, H, L, C, V, BUY, OIo, OIc)


def make_dict(t, O, H, L, C, V, BUY, OIo, OIc):
    delta = 2 * BUY - V
    with np.errstate(divide="ignore", invalid="ignore"):
        dr = np.where(V > 0, delta / V, 0.0)
        doi = np.where(OIo > 0, (OIc - OIo) / OIo, np.nan)
    prev_c = np.roll(C, 1)
    tr = np.maximum(H - L, np.maximum(abs(H - prev_c), abs(L - prev_c)))
    tr[0] = H[0] - L[0]
    atr = np.array([tr[max(0, i - 13):i + 1].mean() for i in range(len(tr))])
    day = np.array([str(x)[:10] for x in t])
    d = dict(t=list(t), O=O, H=H, L=L, C=C, V=V, BUY=BUY, delta=delta, dr=dr, OI=OIc, doi=doi, atr=atr, day=day)
    d["pct_rank"] = pct_rank
    d["prior_day"] = lambda: prior_day(d)
    return d


def pct_rank(x, i, look=72):
    w = x[max(0, i - look):i]
    w = w[~np.isnan(w)]
    return float((w < x[i]).mean()) if len(w) else float("nan")


def prior_day(d):
    days = sorted(set(d["day"]))
    hi = {k: d["H"][d["day"] == k].max() for k in days}
    lo = {k: d["L"][d["day"] == k].min() for k in days}
    prev = {days[i]: days[i - 1] for i in range(1, len(days))}
    pdh = np.array([hi[prev[k]] if k in prev else np.nan for k in d["day"]])
    pdl = np.array([lo[prev[k]] if k in prev else np.nan for k in d["day"]])
    return pdh, pdl


# ---------------------------------------------------------------- trades
def simulate(d, i, side, stop, entry, target_r, max_hold):
    """R multiple of one trade, or None if it cannot be placed."""
    n = len(d["C"])
    limit = entry is not None
    e = entry if limit else d["C"][i]
    risk = (e - stop) if side == 1 else (stop - e)
    if not (risk > 0 and math.isfinite(risk)):
        return None
    if limit:  # filled inside bar i; a same-bar stop counts as a loss
        if (side == 1 and d["L"][i] <= stop) or (side == -1 and d["H"][i] >= stop):
            return -1.0
    tgt = e + side * target_r * risk
    for j in range(i + 1, min(n, i + 1 + max_hold)):
        hi, lo = d["H"][j], d["L"][j]
        if side == 1:
            if lo <= stop: return -1.0
            if hi >= tgt: return target_r
        else:
            if hi >= stop: return -1.0
            if lo <= tgt: return target_r
    j = min(n - 1, i + max_hold)
    if j <= i:
        return None
    return side * (d["C"][j] - e) / risk


def baseline(d, side, stop_atr, target_r, max_hold, start):
    out = []
    for i in range(start, len(d["C"]) - 6):
        stop = d["C"][i] - side * stop_atr * d["atr"][i]
        r = simulate(d, i, side, stop, None, target_r, max_hold)
        if r is not None:
            out.append(r)
    return np.array(out)


def norm_signal(s):
    if isinstance(s, dict):
        return int(s["i"]), int(s["side"]), float(s["stop"]), s.get("entry"), s.get("tag")
    s = tuple(s)
    entry = s[3] if len(s) > 3 else None
    tag = s[4] if len(s) > 4 else None
    return int(s[0]), int(s[1]), float(s[2]), entry, tag


# ---------------------------------------------------------------- stats
def stats(rs):
    rs = np.array([r for r in rs if r is not None], float)
    if len(rs) == 0:
        return dict(n=0)
    se = rs.std(ddof=1) / math.sqrt(len(rs)) if len(rs) > 1 else float("nan")
    return dict(n=int(len(rs)), win=float((rs > 0).mean()), exp=float(rs.mean()), se=float(se), total=float(rs.sum()))


def verdict(n, edge, t, min_n):
    if n < min_n:
        return f"too few trades (n<{min_n}): no conclusion"
    if math.isfinite(t) and t <= -2:
        return "AVOID: worse than baseline, candidate GATE"
    if math.isfinite(t) and t >= 2:
        return "EDGE: better than baseline, candidate SIGNAL"
    return "no edge vs baseline: context only"


def run(rules_path, assets, target_r, max_hold, start, min_n):
    spec = importlib.util.spec_from_file_location("rules", rules_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    rules = {k[5:]: getattr(mod, k) for k in dir(mod) if k.startswith("rule_") and callable(getattr(mod, k))}
    if not rules:
        sys.exit(f"{rules_path}: define at least one function named rule_<name>(d)")

    report = {}
    for rname, fn in rules.items():
        groups = {}  # tag -> list of (asset, r, side, stop_atr)
        for aname, d in assets.items():
            for s in fn(d) or []:
                i, side, stop, entry, tag = norm_signal(s)
                if i < 0 or i >= len(d["C"]) - 1:
                    continue
                r = simulate(d, i, side, stop, entry, target_r, max_hold)
                if r is None:
                    continue
                e = entry if entry is not None else d["C"][i]
                groups.setdefault(tag or "all", []).append((aname, r, side, abs(e - stop) / d["atr"][i]))
        for tag, rows in groups.items():
            # baseline per asset: same side mix and median stop size, from every bar
            bsum, bcnt, per_asset = 0.0, 0, {}
            for aname in assets:
                ar = [x for x in rows if x[0] == aname]
                if not ar:
                    continue
                d = assets[aname]
                stop_atr = float(np.median([x[3] for x in ar]))
                longs = sum(1 for x in ar if x[2] == 1)
                bl = baseline(d, 1, stop_atr, target_r, max_hold, start).mean() if longs else 0.0
                bs = baseline(d, -1, stop_atr, target_r, max_hold, start).mean() if len(ar) - longs else 0.0
                b = (longs * bl + (len(ar) - longs) * bs) / len(ar)
                per_asset[aname] = dict(stats([x[1] for x in ar]), baseline=float(b), stop_atr=stop_atr)
                bsum += b * len(ar); bcnt += len(ar)
            s = stats([x[1] for x in rows])
            b = bsum / bcnt if bcnt else float("nan")
            edge = s["exp"] - b if s["n"] else float("nan")
            t = edge / s["se"] if s["n"] > 1 and s["se"] > 0 else float("nan")
            report[f"{rname}/{tag}"] = dict(s, baseline=b, edge=edge, t=t, verdict=verdict(s["n"], edge, t, min_n),
                                            per_asset=per_asset)
    return report


def print_report(report, target_r, max_hold):
    print(f"Target {target_r}R, time exit {max_hold} bars, stop-first fills, no fees.\n")
    for key, r in report.items():
        if r["n"] == 0:
            print(f"{key}: no trades\n"); continue
        print(f"{key}")
        print(f"  pooled  n={r['n']:4d}  win={r['win']:.0%}  exp={r['exp']:+.2f}R (±{r['se']:.2f})  "
              f"baseline={r['baseline']:+.2f}R  edge={r['edge']:+.2f}R  t={r['t']:+.1f}")
        for a, s in r["per_asset"].items():
            print(f"    {a:8s} n={s['n']:4d}  exp={s['exp']:+.2f}R  baseline={s['baseline']:+.2f}R  stop≈{s['stop_atr']:.1f} ATR")
        print(f"  -> {r['verdict']}\n")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("rules")
    p.add_argument("--asset", action="append", required=True, help="NAME=PREFIX (repeatable)")
    p.add_argument("--target-r", type=float, default=2.0)
    p.add_argument("--max-hold", type=int, default=48)
    p.add_argument("--start", type=int, default=72, help="first bar used for the baseline (warm-up)")
    p.add_argument("--min-n", type=int, default=30, help="trades needed before a verdict")
    p.add_argument("--json", help="also write the report to this file")
    a = p.parse_args()
    assets = {}
    for spec in a.asset:
        name, _, prefix = spec.partition("=")
        assets[name] = load_asset(prefix)
    rep = run(a.rules, assets, a.target_r, a.max_hold, a.start, a.min_n)
    print_report(rep, a.target_r, a.max_hold)
    if a.json:
        with open(a.json, "w") as f:
            json.dump(rep, f, indent=1)


if __name__ == "__main__":
    main()
