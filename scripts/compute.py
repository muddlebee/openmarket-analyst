#!/usr/bin/env python3
"""Compute order-flow and volume-profile numbers from saved OpenMarket `points` results.

  flow    per-bar delta, delta ratio, OI change, OI percentile, ATR, volume multiple
  levels  per-session POC / VAH / VAL, naked POCs, LVN gaps, prior-day and equal highs/lows

Examples
  python3 compute.py flow --candles c.json --buy buy.json --oi oi.json --last 24
  python3 compute.py flow --csv bars.csv --top 5
  python3 compute.py levels --vp vp_day.json --vp vp_week.json --candles c.json

Inputs are the raw JSON the `points` tool returns (saved to a file), or for `flow`
a CSV with columns t,open,high,low,close,volume[,buy_volume,oi_open,oi_close].
Every printed number comes from the inputs; nothing is estimated.
"""
import argparse
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from omdata import atr, bar_read, daily_extremes, fmt_num, load_series, pct_rank  # noqa: E402


# ---------------------------------------------------------------- flow
def build_bars(args):
    if args.csv:
        rows, _ = load_series(args.csv)
        bars = []
        for r in rows:
            b = {k: r.get(k) for k in ("t", "open", "high", "low", "close", "volume")}
            b["buy"] = r.get("buy_volume")
            b["oi_open"], b["oi_close"] = r.get("oi_open"), r.get("oi_close")
            bars.append(b)
        return bars
    if not args.candles:
        sys.exit("flow needs --candles (or --csv)")
    candles, _ = load_series(args.candles)
    buy = {r["t"]: r.get("volume") for r in load_series(args.buy)[0]} if args.buy else {}
    oi = {r["t"]: r for r in load_series(args.oi)[0]} if args.oi else {}
    bars = []
    for r in candles:
        o = oi.get(r["t"], {})
        bars.append(dict(t=r["t"], open=r["open"], high=r["high"], low=r["low"], close=r["close"],
                         volume=r["volume"], buy=buy.get(r["t"]),
                         oi_open=o.get("open"), oi_close=o.get("close")))
    return bars


def flow(args):
    bars = build_bars(args)
    if not bars:
        sys.exit("no bars")
    a = atr([b["high"] for b in bars], [b["low"] for b in bars], [b["close"] for b in bars])
    oi_series = [b["oi_close"] if b["oi_close"] is not None else float("nan") for b in bars]
    for i, b in enumerate(bars):
        v = b["volume"]
        prior = [x["volume"] for x in bars[max(0, i - args.avg):i]]
        b["vol_x"] = v / (sum(prior) / len(prior)) if prior and sum(prior) > 0 else float("nan")
        b["atr"] = a[i]
        if b["buy"] is not None:
            b["sell"] = v - b["buy"]
            b["delta"] = 2 * b["buy"] - v
            b["delta_ratio"] = b["delta"] / v if v else 0.0
        else:
            b["sell"] = b["delta"] = b["delta_ratio"] = None
        if b["oi_close"] is not None and b["oi_open"] is not None:
            b["oi_chg"] = b["oi_close"] - b["oi_open"]
            b["oi_pct"] = pct_rank(oi_series, i, args.oi_lookback)
        else:
            b["oi_chg"] = b["oi_pct"] = None
        b["read"] = bar_read(b["close"] - b["open"], b["delta"], b["oi_chg"])

    if args.json:
        print(json.dumps(bars, default=lambda x: None if isinstance(x, float) and math.isnan(x) else x, indent=1))
        return

    last = bars[-1]
    print(f"bars={len(bars)}  from {bars[0]['t']} to {last['t']}  ATR(14)={fmt_num(last['atr'])}")
    if last["oi_pct"] is not None:
        crowd = "CROWDED (>=90th pct)" if last["oi_pct"] >= 0.90 else "not crowded"
        print(f"OI now {fmt_num(last['oi_close'])}  percentile vs prior {args.oi_lookback} bars: "
              f"{last['oi_pct']:.0%}  -> {crowd}")
    hdr = f"{'t (UTC)':20} {'close':>10} {'vol':>11} {'x avg':>6} {'delta':>11} {'d%':>5} {'OI chg':>11}  read"
    show = bars[-args.last:] if args.last else bars
    if args.top:
        print(f"\nTop {args.top} bars by volume")
        print(hdr)
        for b in sorted(bars, key=lambda x: -x["volume"])[:args.top]:
            print(row_line(b))
    print(f"\nLast {len(show)} bars")
    print(hdr)
    for b in show:
        print(row_line(b))


def row_line(b):
    d = "-" if b["delta"] is None else fmt_num(b["delta"], 0)
    dr = "-" if b["delta_ratio"] is None else f"{b['delta_ratio']:+.0%}"
    oc = "-" if b["oi_chg"] is None else f"{b['oi_chg']:+,.0f}"
    vx = "-" if math.isnan(b["vol_x"]) else f"{b['vol_x']:.1f}"
    return (f"{str(b['t'])[:16]:20} {fmt_num(b['close']):>10} {fmt_num(b['volume'], 0):>11} {vx:>6} "
            f"{d:>11} {dr:>5} {oc:>11}  {b['read']}")


# ---------------------------------------------------------------- levels
def levels(args):
    out = {"profiles": [], "pools": {}}
    for path in args.vp or []:
        rows, meta = load_series(path)
        interval = meta["id"].get("interval", "?")
        venue = meta["id"].get("exchange", "?")
        sess = [dict(t=r["t"], poc=r.get("poc_price"), val=r.get("val_price"), vah=r.get("vah_price"),
                     low=r.get("low"), high=r.get("high"), volume=r.get("volume"), delta=r.get("delta"))
                for r in rows]
        for i, s in enumerate(sess):
            later = sess[i + 1:]
            touched = [x["t"] for x in later if x["low"] is not None and x["low"] <= s["poc"] <= x["high"]]
            s["naked"] = not touched and bool(later)
            s["first_touch"] = touched[0] if touched else None
        prof = dict(venue=venue, interval=interval, sessions=sess,
                    lvn_gaps=meta["summary"].get("lvn_gaps", []))
        out["profiles"].append(prof)

    if args.candles:
        rows, _ = load_series(args.candles)
        days = daily_extremes(rows)
        keys = sorted(days)
        if len(keys) >= 2:
            pdh, pdl = days[keys[-2]]
            out["pools"]["prior_day"] = dict(day=keys[-2], high=pdh, low=pdl)
        a = atr([r["high"] for r in rows], [r["low"] for r in rows], [r["close"] for r in rows])[-1]
        tol = args.equal_tol * a
        out["pools"]["equal_highs"] = equal_extremes([r["high"] for r in rows], [r["t"] for r in rows], tol, "high")
        out["pools"]["equal_lows"] = equal_extremes([r["low"] for r in rows], [r["t"] for r in rows], tol, "low")
        out["pools"]["atr"] = a

    if args.json:
        print(json.dumps(out, indent=1))
        return
    for p in out["profiles"]:
        print(f"\n{p['venue']}  {p['interval']} profiles")
        print(f"{'session':12} {'POC':>10} {'VAL':>10} {'VAH':>10} {'low':>10} {'high':>10}  POC status")
        for s in p["sessions"]:
            st = "NAKED" if s["naked"] else (f"touched {str(s['first_touch'])[:10]}" if s["first_touch"] else "current")
            print(f"{str(s['t'])[:10]:12} {fmt_num(s['poc']):>10} {fmt_num(s['val']):>10} {fmt_num(s['vah']):>10} "
                  f"{fmt_num(s['low']):>10} {fmt_num(s['high']):>10}  {st}")
        if p["lvn_gaps"]:
            gaps = ", ".join(f"{fmt_num(a)}-{fmt_num(b)}" for a, b in p["lvn_gaps"])
            print(f"LVN gaps (whole window): {gaps}")
    pools = out["pools"]
    if pools:
        print("\nPools (where stops usually sit)")
        if "prior_day" in pools:
            pd = pools["prior_day"]
            print(f"  prior day {pd['day']}: high {fmt_num(pd['high'])}  low {fmt_num(pd['low'])}")
        for k in ("equal_highs", "equal_lows"):
            for g in pools.get(k, []):
                print(f"  {k.replace('_', ' ')} ~{fmt_num(g['price'])}: {g['touches']} touches "
                      f"({', '.join(t[5:16] for t in g['times'])})")


def equal_extremes(values, times, tol, kind, lookback=72, order=2):
    """Group swing highs (or lows) within `tol` of each other: obvious liquidity pools."""
    vals, ts = values[-lookback:], times[-lookback:]
    piv = []
    for i in range(order, len(vals) - order):
        w = vals[i - order:i + order + 1]
        if (kind == "high" and vals[i] == max(w)) or (kind == "low" and vals[i] == min(w)):
            piv.append((vals[i], ts[i]))
    groups = []
    for v, t in piv:
        for g in groups:
            if abs(g["price"] - v) <= tol:
                g["members"].append((v, t))
                g["price"] = sum(x for x, _ in g["members"]) / len(g["members"])
                break
        else:
            groups.append({"price": v, "members": [(v, t)]})
    return [dict(price=g["price"], touches=len(g["members"]), times=[str(t) for _, t in g["members"]])
            for g in groups if len(g["members"]) >= 2]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("flow", help="per-bar delta / OI / volume numbers")
    f.add_argument("--candles"); f.add_argument("--buy"); f.add_argument("--oi"); f.add_argument("--csv")
    f.add_argument("--last", type=int, default=24, help="bars to print (0 = all)")
    f.add_argument("--top", type=int, default=0, help="also list the N biggest-volume bars")
    f.add_argument("--avg", type=int, default=24, help="bars for the volume average")
    f.add_argument("--oi-lookback", type=int, default=72)
    f.add_argument("--json", action="store_true")
    lv = sub.add_parser("levels", help="value areas, naked POCs, LVN gaps, pools")
    lv.add_argument("--vp", action="append", help="VOLUME_PROFILE_AGG result (repeatable)")
    lv.add_argument("--candles", help="candles for prior-day and equal highs/lows")
    lv.add_argument("--equal-tol", type=float, default=0.25, help="equal highs/lows tolerance in ATR")
    lv.add_argument("--json", action="store_true")
    args = p.parse_args()
    {"flow": flow, "levels": levels}[args.cmd](args)


if __name__ == "__main__":
    main()
