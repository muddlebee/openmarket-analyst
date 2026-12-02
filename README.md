# openmarket-analyst

An agent skill that turns any [OpenMarket](https://openmarket.xyz) chart into a trading analyst that follows **your** style. It pulls the data, finds the levels, makes one clear plan, draws it on your chart, and tests your rules against a baseline so you know which ones actually work.

![Example run on VVV](docs/images/demo-vvv-chart.png)
<sub>A real run: candles and the exact marks the agent drew. Walkthrough in [docs/example-run.md](docs/example-run.md).</sub>

## What is OpenMarket?

[OpenMarket](https://openmarket.xyz) is a browser-based charting and market-data platform: one live canvas for crypto, US stocks and ETFs, futures, options, forex and prediction markets. Beyond candles it offers:

- **Order flow:** order-book heatmaps, footprints, cumulative volume delta, liquidation maps, open interest and funding.
- **Indicators and scripting:** 80+ built-in indicators, plus [wrun](https://openmarket.xyz/wrun), a language for custom market logic that runs live in the browser or the cloud.
- **Alerts:** on price, odds or scripts, delivered to Telegram, Discord, email, a webhook or the app.
- **An MCP server for AI agents** at `https://mcp.openmarket.xyz/`. Claude, ChatGPT, Cursor, Codex and Claude Code can read markets, control your charts (symbols, timeframes, indicators, drawings), manage alerts and watchlists, and optionally trade through your own browser tab, within limits you set.

This skill is built on that MCP server. OpenMarket's own agent skills teach the tool mechanics; this one teaches what to do with them.

| Resource | Link |
|---|---|
| App | [openmarket.xyz](https://openmarket.xyz) |
| MCP setup guide for agents | [mcp.openmarket.xyz/llms.txt](https://mcp.openmarket.xyz/llms.txt) |
| User guide | [openmarket.xyz/learn](https://openmarket.xyz/learn/) |
| API docs | [openmarket.xyz/docs](https://openmarket.xyz/docs/) |
| wrun scripting docs | [openmarket.xyz/wrun](https://openmarket.xyz/wrun) |
| Agent tokens (scripts, CI) | [openmarket.xyz/chart/console/agents](https://openmarket.xyz/chart/console/agents) |
| Community | [X @openmarket_xyz](https://x.com/openmarket_xyz) · [Discord](https://discord.gg/openmarket) |

> Not to be confused with `openmarkets` on PyPI, an unrelated Yahoo Finance MCP server.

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

## Setup

### 1. Connect OpenMarket to your agent

You need a free [OpenMarket account](https://openmarket.xyz). The MCP server URL is `https://mcp.openmarket.xyz/` and sign-in is OAuth in the browser, so you never paste a token into chat. Official instructions: [mcp.openmarket.xyz/llms.txt](https://mcp.openmarket.xyz/llms.txt).

**Claude Code**
```bash
claude mcp add --scope user --transport http openmarket https://mcp.openmarket.xyz/
```
Then run `/mcp` in Claude Code and choose **Authenticate** for `openmarket`.

**Claude apps (claude.ai, Claude Desktop)**
1. Customize > Connectors > **+** > **Add custom connector**, paste `https://mcp.openmarket.xyz/`, click Add, sign in to OpenMarket.
2. In a chat, turn it on from **+** > Connectors.

Free plans allow one custom connector. On Team and Enterprise, an Owner adds it in Organization settings > Connectors first, then members click Connect.

**Codex**
```bash
codex mcp add openmarket --url https://mcp.openmarket.xyz/
# if sign-in doesn't finish: codex mcp login openmarket
```

**Cursor:** add to `~/.cursor/mcp.json` (all projects) or `.cursor/mcp.json` (one project):
```json
{ "mcpServers": { "openmarket": { "url": "https://mcp.openmarket.xyz/" } } }
```

**Access level.** At sign-in, OpenMarket asks what the agent may do. This skill needs:

| Access | Needed for |
|---|---|
| **Read and control charts** | Required: reading data, switching symbols, drawing levels |
| **Alerts and watchlists** (ticked by default) | Recommended: finding assets in your watchlists, setting alerts |
| **Read, control charts and trade** | Optional: only if you want the agent to place orders. Orders go through your open browser tab, within limits you set, after you arm agent trading there |

**Scripts and CI** use a token instead of OAuth: create one on the [Agents page](https://openmarket.xyz/chart/console/agents) and keep it local.

### 2. Install the skill

**Claude Code**
```bash
git clone https://github.com/muddlebee/openmarket-analyst ~/.claude/skills/openmarket-analyst
```

**Claude apps:** download this repo as a zip and add it as a skill in your Claude settings.

**Other agents:** point the agent at `SKILL.md`; every other file is referenced from it.

The scripts need Python 3 with numpy (`pip install numpy`).

### 3. First run

Open a chart on [openmarket.xyz](https://openmarket.xyz), then ask your agent: **"analyse BTC"**. On the first run it asks a few setup questions (style, timeframe, risk, which chart to draw on) and saves your profile.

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
