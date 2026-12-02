"""Shared loaders and math for openmarket-analyst scripts.

Reads OpenMarket `points` results saved to disk (the raw JSON the tool returns,
or a tool-result wrapper around it) and a plain CSV fallback.
Standard library only; numpy is optional and used by backtest.py.
"""
import csv
import json
import math
from datetime import datetime, timezone


# ---------------------------------------------------------------- loading
def _unwrap(obj):
    """Find the dict that holds `series` inside common tool-result wrappers."""
    if isinstance(obj, dict) and "series" in obj:
        return obj
    if isinstance(obj, list):
        for item in obj:
            if isinstance(item, dict) and isinstance(item.get("text"), str):
                try:
                    return _unwrap(json.loads(item["text"]))
                except json.JSONDecodeError:
                    continue
            found = _unwrap(item)
            if found:
                return found
    if isinstance(obj, dict):
        for key in ("result", "content", "output", "data"):
            if key in obj:
                found = _unwrap(obj[key])
                if found:
                    return found
    return None


def load_series(path):
    """Return (rows, meta) for the first series in a saved points result.

    rows: list of dicts keyed by the result's `columns` (t is an ISO string).
    meta: {"id": ..., "summary": ..., "unit": ...}
    A .csv file with a header row is also accepted (numbers parsed as float).
    """
    if str(path).endswith(".csv"):
        with open(path, newline="") as f:
            rows = []
            for r in csv.DictReader(f):
                rows.append({k: (v if k == "t" else float(v)) for k, v in r.items() if v != ""})
        return rows, {"id": {}, "summary": {}, "unit": None}
    with open(path) as f:
        raw = json.load(f)
    data = _unwrap(raw)
    if not data or not data.get("series"):
        raise ValueError(f"{path}: no `series` found; save the raw `points` result")
    s = data["series"][0]
    cols = s.get("columns") or ["t", "open", "high", "low", "close", "volume"]
    rows = [dict(zip(cols, r)) for r in s.get("rows", [])]
    return rows, {"id": s.get("id", {}), "summary": s.get("summary", {}), "unit": s.get("unit")}


def parse_t(t):
    return datetime.fromisoformat(str(t).replace("Z", "+00:00")).astimezone(timezone.utc)


def epoch_ms(t):
    return int(parse_t(t).timestamp() * 1000)


# ---------------------------------------------------------------- math
def atr(highs, lows, closes, n=14):
    out, trs = [], []
    for i, (h, l) in enumerate(zip(highs, lows)):
        if i == 0:
            tr = h - l
        else:
            pc = closes[i - 1]
            tr = max(h - l, abs(h - pc), abs(l - pc))
        trs.append(tr)
        w = trs[max(0, i - n + 1):]
        out.append(sum(w) / len(w))
    return out


def pct_rank(values, i, lookback=72):
    """Share of the prior `lookback` values strictly below values[i] (0..1)."""
    w = [v for v in values[max(0, i - lookback):i] if v is not None and not math.isnan(v)]
    if not w:
        return float("nan")
    return sum(1 for v in w if v < values[i]) / len(w)


def bar_read(price_chg, delta, oi_chg, eps=0.0):
    """Plain-language label for who acted on a bar (context, not a signal)."""
    if oi_chg is None or delta is None:
        return ""
    up = price_chg > eps
    down = price_chg < -eps
    if up and delta > 0:
        return "new longs" if oi_chg > 0 else "short covering"
    if down and delta < 0:
        return "new shorts" if oi_chg > 0 else "long flush"
    if up and delta < 0:
        return "up on selling (absorption?)"
    if down and delta > 0:
        return "down on buying (absorption?)"
    return ""


def daily_extremes(rows):
    """{utc_day: (high, low)} from candle rows."""
    out = {}
    for r in rows:
        d = str(r["t"])[:10]
        h, l = out.get(d, (-math.inf, math.inf))
        out[d] = (max(h, r["high"]), min(l, r["low"]))
    return out


def fmt_num(x, nd=None):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "-"
    if nd is None:
        ax = abs(x)
        nd = 0 if ax >= 1000 else 2 if ax >= 1 else 4
    return f"{x:,.{nd}f}"
