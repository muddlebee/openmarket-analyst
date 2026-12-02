# Example profile: liquidity + order flow, swing trader

A real setup that used to live in long custom instructions, expressed as one profile. It combines a user-written style (`ict-liquidity`, kept in the user's own `styles/` folder) with the built-in `volume-profile` style and order-flow context.

```yaml
name: Sensei

styles: [ict-liquidity, volume-profile]   # liquidity levels decide location; volume profile and order flow confirm
holding_period: swing                     # 1 to 2 days
timeframes: {structure: 4h, trigger: 1h, refine: 15m}

markets: [crypto-perps, equity-perps]
default_venue: HYPERLIQUID_FUTURES
leader: BTC                               # NQ for equity perps
watchlists: ["Core", "AI 07 - Builders & Labs"]

risk_per_trade: fixed dollar amount, same on every trade
min_reward_risk: 2                        # 3+ when trending and risk-on
max_open_trades: 3

chart_id: <drawing chart id>              # all drawings go here
context_chart_id: <read-only chart id>    # liquidation heatmap, SMC, RSI; never draw on it
theme: dark
keep_indicators: [SESSION_VOLUME_PROFILE, AGGREGATED_VISIBLE_RANGE_VOLUME_PROFILE]

timezone: Asia/Kolkata
detail_level: normal

gates:
  - id: G1
    rule: No entry hugging an obvious pool (prior-day high/low, equal highs/lows, absorption extreme). Stop beyond the NEXT pool and size down, or skip.
    status: tested
    evidence: "Nov 2026, BTC/HYPE/XYZ100/NVDA 1h: naive pool entries -0.39R/trade (n 98), edge -0.31R vs baseline, t -2.5"
  - id: G2
    rule: No breakout / breakdown entry when OI >= 90th percentile of the prior 72h.
    status: tested
    evidence: "Same test: crowded -0.36R (n 33) vs uncrowded +0.09R (n 54), edge -0.50R, t -2.3; held in 9/9 parameter variants"
```

## Notes
- Each new analysis replaces the previous one on the chart; archive old levels to the levels log first.
- Naked POCs are reference levels, not magnets (tested: no more revisits than random prices).
- Covering vs new positions showed no follow-through difference (tested): describe who is acting, don't call one "weak".
- Rerun the gate tests monthly; change a rule only when the data does.
