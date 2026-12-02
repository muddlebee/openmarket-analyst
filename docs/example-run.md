# Example run: VVV, Dec 2 2026

A real run on a Hyperliquid perp, using a profile that combines liquidity / structure levels with order flow and volume profile (see `examples/profile_example.md`). The chart image below is rendered from the real candles and the exact drawings the agent placed (`docs/demo/`). The reply is rebuilt from that run's levels log, in the format the skill produces.

![VVV run](images/demo-vvv-chart.png)

## What the user typed

> analyse VVV

## What the agent did

1. Selected the user's drawing chart, confirmed the pane symbol with `chart_status`, switched it to `HYPERLIQUID_FUTURES|VVV` and set 1h.
2. Pulled in parallel (4 at a time): 1h candles, 1h aggressive buys (`TRADE_AGG` BUY), 1h open interest, 4h funding, daily and weekly volume profiles on Hyperliquid and Binance.
3. Ran `scripts/compute.py flow` and `levels`: found the 164k flush bar, the trapped-buyer rally into 26.91, OI at the 12th percentile, the Nov 30 naked POC at 23.65 (Binance 23.50), the 23.90-24.10 low-volume gap and the equal lows at 24.25-24.41.
4. Checked the gates: G1 (stop not hugging the 22.98 pool, it sits 0.28 beyond) ✓, G2 (not a breakout, OI not crowded) ✓.
5. Archived the previous marks to the levels log, removed only agent-drawn marks (the user's own line at 23.44 stayed), drew 2 zones, 2 lines, the plan box and 5 event pins, then re-listed drawings to confirm every mark landed on VVV.

## The reply

**VVV · 24.74 · Pullback after a trapped-buyer top → WAIT, buy 23.65 limit**

| | |
|---|---|
| Buy at | 23.65 (limit) |
| Stop | 22.70 |
| Target | 26.00 |
| Reward : risk | 2.5 : 1 |
| Gates | G1 ✓ stop beyond the 22.98 low · G2 ✓ not a breakout, OI not crowded |
| Cancel if | 1h close above 25.20 (the pullback is over without us) |

```
26.10-26.91 ━━ 🔴 Sellers' zone: buyers trapped at the Dec 1 high
26.00       ━━ 🎯 Target: Dec 1 busiest price, not traded since (naked POC)
25.20       ━━ ⚠️  Cancel line
24.74       ◀━━ NOW
24.25-24.41 ━━ Equal lows: stops sit here, expect a sweep
23.50-23.70 ━━ 🟢 BUY ZONE: Nov 30 naked POC + half of the November rally
22.70       ━━ 🛑 Stop, below the 22.98 swing low
```

**What the volume says**
- The Nov 30 drop was longs giving up (open interest fell), not new shorts piling in: 164k on the flush bar, 7.6x normal.
- Buyers who chased the Dec 1 high are stuck above 26.10: open interest rose 43k into the top, then flushed 66k.
- Positioning is light now (open interest at the 12th percentile of 3 days), so nothing is crowded either way.

**What changes my mind:** an hourly close below 22.70 means the November rally has failed and the buy zone is not support.

**Details**
- Context: Nov 14 low 16.66 to Nov 26 high 30.63 (+84%); pullback to 22.98 (Nov 30 21:00 UTC); bounce to 26.91 (Dec 1 04:00 UTC); drifting lower since on falling open interest.
- Buy zone sources: Nov 30 naked POC (Hyperliquid 23.65, Binance 23.50), 50% of 16.66-30.63 = 23.65, Nov 30 23:00 UTC new-long base.
- Low-volume gap 23.90-24.10 on both venues: price should move through it fast; not a place for a stop.
- Funding neutral (Hyperliquid 0.01%, Binance 0.005% per 8h). BTC 59,600 inside 57,838-61,495: not against the plan.
- Size: risk per trade / 0.95 stop distance.

Chart: drew Supply and Buy zone boxes, Cancel and Stop lines, the long plan box and 5 event pins. Left the user's own line at 23.44.

## Example: testing a rule

```
$ python3 scripts/backtest.py examples/rules_example.py --asset BTC=data/btc --asset HYPE=data/hype

breakout_by_crowding/crowded
  pooled  n=  33  exp=-0.36R  baseline=+0.14R  edge=-0.50R  t=-2.3
  -> AVOID: worse than baseline, candidate GATE
```
Numbers above are from the author's own one-month test (Nov 2026, 4 assets). One month is one market regime: rerun on your own data before trusting it.
