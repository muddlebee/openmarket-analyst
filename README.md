# openmarket-analyst

An agent skill that turns any [OpenMarket](https://openmarket.xyz) chart into a trading analyst that follows **your** style. It pulls the data, finds the levels, makes one clear plan, draws it on your chart, and tests your rules against a baseline so you know which ones actually work.

![Example run on VVV](docs/images/demo-vvv-chart.png)
<sub>A real run: candles and the exact marks the agent drew. Walkthrough in [docs/example-run.md](docs/example-run.md).</sub>

## How it works

```mermaid
flowchart LR
    A["analyse X"] --> P{"profile?"}
    P -- no --> O["6 quick questions<br/>save profile"] --> S
    P -- yes --> S["chart setup<br/>pane, symbol, interval"]
    S --> D["pull data<br/>points, metric_get"]
    D --> C["compute<br/>scripts/compute.py"]
    C --> R["read with your style(s)<br/>+ market notes"]
    R --> G{"gates pass?"}
    G -- no --> N["NO TRADE<br/>+ what would change it"]
    G -- yes --> T["one plan<br/>entry, stop, target, size"]
    T --> W["draw<br/>levels + event pins"]
    W --> Y["decision-first reply"]
```

1. **First run:** it asks your style, holding period, markets, risk, which chart to draw on, and your timezone, then saves a profile.
2. **Every run:** "analyse BTC" gives a verdict line, a trade card, a price ladder, three plain-language reasons, and the details, with the same levels drawn on your chart.
3. **Rules earn their place:** "test this rule" runs it against the same stop size entered on every bar. A rule is only an edge if it beats that.

## Styles are yours

The skill ships one style, **volume profile**, as a working default and a reference. Everything else is open:

- Describe how you trade in a sentence ("4h EMA pullbacks with RSI divergence") and the agent drafts a style file from [`styles/_template.md`](styles/_template.md), shows it, and saves it to your own folder.
- List several in your profile (`styles: [ict-liquidity, volume-profile]`): the first decides location and direction, the rest confirm or veto.
- Every rule starts `untested`. [`scripts/backtest.py`](scripts/backtest.py) moves it to `tested` or `rejected`.

See [`examples/profile_example.md`](examples/profile_example.md) for a real combined setup.

## Install

**Requirements:** the OpenMarket MCP connector, signed in with chart access (`mcp:chart`; add `mcp:alerts` for alerts and watchlists). Python 3 with numpy for the scripts.

**Claude Code**
```bash
git clone https://github.com/muddlebee/openmarket-analyst ~/.claude/skills/openmarket-analyst
```

**Claude apps:** download this repo as a zip and add it as a skill in your Claude settings.

**Other agents:** point the agent at `SKILL.md`; the rest of the files are referenced from it.

Your own files (profile, styles, level logs) live outside the skill folder: `~/.openmarket-analyst/` locally, or project docs in a Claude Project.

## What's inside

```
SKILL.md                  core loop: setup, data, read, gates, plan, draw, reply
profile.template.md       your settings, filled on first run
styles/
  _template.md            shape of a style file
  volume-profile.md       built-in style
markets/
  crypto-perps.md         sessions, leader, order-flow fields, venues
  equity-perps.md         RTH sessions, options, events, index perps
scripts/
  compute.py              delta, OI change and percentile, ATR, value areas, naked POCs, pools
  backtest.py             rule vs random-entry baseline, with a verdict
  omdata.py               shared loaders for saved `points` results
examples/
  rules_example.py        three testable rules
  profile_example.md      a real multi-style profile
docs/
  example-run.md          a full run, start to finish
  demo/                   data and script behind the demo image
```

## Scripts

```bash
# order flow from saved points results
python3 scripts/compute.py flow --candles c.json --buy buy.json --oi oi.json --top 5

# value areas, naked POCs, LVN gaps, prior-day and equal highs/lows
python3 scripts/compute.py levels --vp vp_day.json --vp vp_week.json --candles c.json

# test rules against the baseline
python3 scripts/backtest.py examples/rules_example.py --asset BTC=data/btc --asset ETH=data/eth
```

Try `compute.py` on the bundled demo data: `python3 scripts/compute.py flow --csv docs/demo/vvv_1h.csv --top 5`.

## Guardrails

- No orders without a clear yes in the same turn; exact order shown first.
- Every number comes from the data tools, never from a screenshot; no invented prices.
- The agent only removes marks it drew, never yours.
- A rule is never called proven unless it was tested, and then with its sample size.

This is an analysis tool, not financial advice. Markets are risky; test everything on your own data.
