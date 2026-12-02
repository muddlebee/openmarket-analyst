# Crypto perps and spot

## Sessions
- Trades 24/7. Daily levels (prior-day high / low, daily profiles) use **UTC days** unless the profile says otherwise.
- Liquidity thins on weekends and in the hours after the US close; treat a weekend wick through a level as weaker evidence than a weekday close.
- Useful session marks: Asia (00:00-08:00 UTC), London open (07:00-08:00 UTC), US cash open (13:30 or 14:30 UTC by US daylight time).

## Leader
- BTC leads most of the market; ETH and large alts share flows with it. For any alt, pull BTC 1h candles over the same window and say whether BTC is with, against or neutral to the plan.
- High-beta alts often move a multiple of BTC's percentage move; note the ratio over the last 24 to 48h when it matters for stop size.

## Order flow fields (from `points`)
| Field | type | Notes |
|---|---|---|
| Candles | TRADE_SIDE_AGNOSTIC_AGG | open, high, low, close, volume |
| Aggressive buys | TRADE_AGG with side BUY | sell volume = total minus buys; delta = 2 x buys minus total |
| Open interest | OPEN_INTEREST_AGG | coin units by default; `transform.normalize.quote: USD` for notional across venues |
| Funding | FUNDING_RATE_AGG | percent per 8h; about 0.01 is neutral, well above = longs paying (crowded long), negative = shorts crowded |
| Liquidations | LIQUIDATION_AGG, HYPERLIQUID_LIQUIDATION_AGG | heatmap types support `flatten` |

`scripts/compute.py flow` turns these into per-bar delta, delta ratio, OI change and the OI percentile.

### Reading a bar (context, not a trigger)
| Price | Delta | OI | Usually means |
|---|---|---|---|
| Up | Positive | Falling | Short covering |
| Up | Positive | Rising | New longs |
| Down | Negative | Rising | New shorts |
| Down | Negative | Falling | Long liquidation / flush |
| Long wick | Near zero or against the wick, on high volume | Either | Absorption: the passive side held |

These describe who is acting. Whether any of them predicts follow-through is a question for `scripts/backtest.py`, not an assumption.

## Venues
- Delta and OI are single-venue (the pane's exchange) unless you pull several and compare.
- Compare volume profiles across venues by **price** (POC, VAH, VAL), not by summed volume.
- Look venue ids up with `enum` (`domain: exchange_id`): `HYPERLIQUID` is Hyperliquid spot, `HYPERLIQUID_FUTURES` its perps, `HYPERLIQUID_HIP3` the builder-deployed perps (stocks, indices).

## Sizing notes
- Size from stop distance and the profile's risk per trade.
- Thin alts: cut size and widen nothing; if the right stop is too far for the risk budget, skip.
