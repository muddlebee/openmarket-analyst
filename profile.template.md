# Trading profile

Filled in on first run and saved in the user's location (see SKILL.md, "Where user files live"). Edit any line; the analyst reads this file at the start of every analysis.

```yaml
name:                 # how to address the user (optional)

# Style
styles: [volume-profile]   # first = primary (location + direction); others confirm or veto
holding_period: swing      # scalp | intraday | swing | position
timeframes:
  structure: 4h            # where the trend and levels come from
  trigger: 1h              # a candle CLOSE on this timeframe confirms an entry
  refine: 15m              # optional, for entry placement

# Markets
markets: [crypto-perps]    # crypto-perps | equity-perps | spot
default_venue: HYPERLIQUID_FUTURES
leader: BTC                # crypto default; NQ / QQQ for equity perps
watchlists: []             # OpenMarket watchlist names to search first

# Risk
risk_per_trade: 1%         # of account, or a fixed amount like $100
min_reward_risk: 2         # no trade below this
max_open_trades: 3

# Chart
chart_id:                  # OpenMarket workspace id to DRAW on, e.g. from openmarket.xyz/chart/<id>
context_chart_id:          # optional: a chart to READ only (heatmaps, extra indicators)
theme: dark                # dark | light (sets Note text colour)
keep_indicators: []        # e.g. [SESSION_VOLUME_PROFILE]; re-added if missing

# Reply
timezone: UTC              # IANA name, e.g. Asia/Kolkata
detail_level: normal       # brief | normal | full

# Gates (rules that block a trade). status: tested | untested | rejected
gates: []
#  - id: G1
#    rule: No breakout entry when OI is at or above the 90th percentile of the last 72 hours
#    status: untested
#    evidence:               # filled in by scripts/backtest.py results
```

## Notes

Free text the analyst should know: instruments you avoid, times you do not trade, habits to watch for.
