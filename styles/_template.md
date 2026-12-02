---
name: my-style            # kebab-case; the profile's `styles:` list refers to this
summary: One line on what this style trades and how.
timeframes: {structure: 4h, trigger: 1h}
markets: [crypto-perps, equity-perps]
---

# <Style name>

## Idea
Two or three sentences: what edge you believe exists and why price should behave this way.

## Data
What to pull before reading the chart. One row per call; the analyst sends them in parallel (max 4 at once).

| Purpose | Tool | type / metric | interval | lookback |
|---|---|---|---|---|
| Context candles | points | TRADE_SIDE_AGNOSTIC_AGG | FOUR_HOURS | 14d |
| Trigger candles | points | TRADE_SIDE_AGNOSTIC_AGG | HOUR | 72h |
| e.g. an indicator | metric_get | rsi / ema / atr ... | HOUR | |

## Levels
What counts as a level and exactly how it is marked (which price, zone or line, from which data).

| Level | How it is found | Drawn as |
|---|---|---|
| | | zone / line / not drawn |

## Signals
What makes a trade. Write each as a condition a computer could check.

- **Long:**
- **Short:**
- **Context reads (not triggers):** things that change confidence but never start a trade alone.

## Entry, stop, target
- **Entry:** limit at a level, or a trigger-timeframe close beyond it.
- **Stop:** beyond the structure that proves the idea wrong.
- **Target:** next opposing level; minimum reward : risk comes from the profile.

## Gates
Rules that block a trade. Each needs a status.

| id | Rule | Status | Evidence |
|---|---|---|---|
| | | untested | |

## Drawing
Which levels and events to draw (max 5 levels plus the plan) and any style colours that differ from the SKILL.md defaults.

## Rule status log
| Rule | Status | Test (date, assets, n, edge) |
|---|---|---|
