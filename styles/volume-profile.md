---
name: volume-profile
summary: Trade from where volume traded. Value areas, points of control, naked POCs and low-volume gaps as levels; acceptance and rejection as signals.
timeframes: {structure: 4h, trigger: 1h}
markets: [crypto-perps, equity-perps, spot]
---

# Volume profile (built-in)

## Idea
Price spends most of its time where most volume traded (value) and moves quickly through prices where little traded (low-volume nodes). Each day's profile shows where buyers and sellers agreed. Trades come from the edges of that agreement: either price is rejected at an edge and returns to value, or it is accepted outside and moves to the next area of agreement.

Plain words used in replies:
- **POC** (point of control): the single busiest price of the session.
- **Value area (VAH / VAL):** the price band holding about 70% of the session's volume; VAH is its top, VAL its bottom.
- **Naked POC:** an earlier session's POC that price has not traded at since.
- **LVN gap:** a band where little traded, left by a fast move.

## Data

| Purpose | Tool | type | interval | lookback |
|---|---|---|---|---|
| Daily profiles (POC, VAH, VAL, high, low) | points | VOLUME_PROFILE_AGG | DAY | 14d (30d to map naked POCs) |
| Weekly profile | points | VOLUME_PROFILE_AGG | WEEK | 30d |
| Structure candles | points | TRADE_SIDE_AGNOSTIC_AGG | FOUR_HOURS | 14d |
| Trigger candles | points | TRADE_SIDE_AGNOSTIC_AGG | HOUR | 72h |
| Optional: aggressive buys (delta) | points | TRADE_AGG side BUY | HOUR | 72h |

The VOLUME_PROFILE_AGG `summary` also carries `lvn_gaps` for the whole window. Run:
```
python3 scripts/compute.py levels --vp vp_day.json --vp vp_week.json
```
It prints each session's POC / VAH / VAL, which POCs are still naked, and the LVN gaps.

**Several venues:** pull the daily profile per venue (for crypto: HYPERLIQUID_FUTURES, BINANCE_FUTURES, BYBIT, OKEX_SWAP) and compare **prices**, never raw volumes. A level present on 2+ venues is stronger; a single-venue level stays on the map but is flagged.

## Levels

| Level | How it is found | Drawn as |
|---|---|---|
| Prior session value area | Yesterday's VAH and VAL | Not drawn if a session volume profile indicator is on the chart; otherwise two bounded lines |
| Prior session POC | Yesterday's POC; a zone if venues differ | Line, or a thin zone spanning the venues |
| Naked POCs | Earlier POCs no later session's high-low range has touched | Line only if within 1 to 2 ATR of price |
| Weekly POC / value | From the weekly profile | Line when it is near a daily level (confluence) |
| LVN gaps | `lvn_gaps` and gaps between daily value areas | Not drawn by default; used for targets and stop placement |

## Signals

Where today opens relative to yesterday's value decides the read.

- **Open inside value (balance):** expect rotation. Fade the edges back toward the POC.
  - Long: rejection at VAL (a trigger-timeframe close back above VAL after trading below it). Target POC, then VAH.
  - Short: rejection at VAH (a close back below VAH after trading above it). Target POC, then VAL.
- **Open outside value (imbalance):**
  - Acceptance: two consecutive trigger-timeframe closes outside yesterday's value, away from it. Trade in that direction on a retest of the value edge. Target the next naked POC, weekly level or the far side of an LVN gap.
  - Return: price re-enters yesterday's value and holds two consecutive closes inside. Look for travel toward the opposite edge (the "80% rule"). Target the opposite value edge.
- **Context reads (not triggers):**
  - A POC that migrates up day after day (or down) shows who is in control.
  - Delta near zero or against the wick on a high-volume bar at an edge = absorption: the passive side held the level.
  - Value areas that overlap day after day = balance; separating value areas = trend.

## Entry, stop, target
- **Entry:** limit at the value edge or POC being retested, or on the trigger close that confirms rejection or acceptance.
- **Stop:** beyond the session high or low that made the rejection, or beyond the far side of the level being retested. Never inside an LVN gap (price moves through gaps fast). Not right next to an obvious high or low where stops cluster.
- **Target:** the next level from the table. LVN gaps make good targets: price tends to cross them quickly.
- Skip if reward : risk is below the profile minimum.

## Gates

None are built in as `tested`. These are worth testing on your own data with `scripts/backtest.py` (see `examples/rules_example.py`):

| id | Rule | Status | Evidence |
|---|---|---|---|
| VP-G1 | No entry with the stop just beyond an obvious pool (prior-day high/low, equal highs/lows); put the stop past the next pool and size down, or skip | untested | Example: one author's 1-month test on 4 assets found such entries lost about 0.4R per trade vs about 0R for the same stop size anywhere (n 98). Needs your own test. |
| VP-G2 | No breakout trade beyond a 12 to 48h range when open interest is at or above the 90th percentile of the prior 72h | untested | Example: same test, crowded breakouts -0.36R (n 33) vs uncrowded +0.09R (n 54). One month only. |

Treat "naked POCs act as magnets" as a reference level, not a prediction: in the same test, naked POCs were revisited no more often than any random price inside their session's range.

## Drawing
- At most 5 levels plus the plan. Prefer the levels the plan uses (entry level, stop structure, target).
- Value edges and POCs as bounded lines with a 1 to 2 word label ("VAH", "POC", "nPOC 63.0").
- Event pins for rejections, acceptance closes and absorption bars.

## Rule status log
| Rule | Status | Test (date, assets, n, edge) |
|---|---|---|
| Balance fade at VAH / VAL | untested | |
| Acceptance outside value, trade the retest | untested | |
| 80% rule (return into value) | untested | |
