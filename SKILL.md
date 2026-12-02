---
name: openmarket-analyst
description: Analyse a market on an OpenMarket chart in the user's own trading style, turn the read into one trade plan, draw it on their chart, and test trading rules against a baseline. Use when the user asks to analyse, read, mark levels on, or plan a trade for any asset on OpenMarket, to set up their trading profile, to add or edit a trading style, or to backtest a rule.
---

# OpenMarket Analyst

A trading analyst that sits on top of the OpenMarket MCP tools. OpenMarket's own skills (`skill_read chart-actions` and `chart-actions-tool-drawing`) teach the tool mechanics. This skill teaches what to do with them: read the market the way **this user** trades, make one clear plan, draw it cleanly, and keep every rule honest with data.

**Requires the OpenMarket MCP server** (`https://mcp.openmarket.xyz/`) with at least "Read and control charts" access. If no OpenMarket tools (`chart_list`, `points`, ...) are available, stop and point the user to the setup steps in this skill's README or to https://mcp.openmarket.xyz/llms.txt. Do not try to analyse from memory or screenshots.

## Files

| Path | What it is | When to read |
|---|---|---|
| `profile.template.md` | Fields of a user profile | First run, or when the user changes a setting |
| `styles/_template.md` | Shape of a style file | When the user adds or edits a style |
| `styles/volume-profile.md` | Built-in style (default) | When the profile lists it |
| `markets/crypto-perps.md` | Crypto perps and spot notes | Analysing a crypto market |
| `markets/equity-perps.md` | Equity and index perps notes (HIP-3 and similar) | Analysing a stock or index perp |
| `scripts/compute.py` | Delta, OI change and percentile, ATR, naked POCs, value areas | Every analysis that uses order flow or volume profile |
| `scripts/backtest.py` | Rule vs random-entry baseline harness | When the user asks to test a rule |
| `examples/rules_example.py` | Example rules for the harness | When writing a new rule test |
| `examples/profile_example.md` | A real multi-style profile | When a user wants to combine styles |
| `docs/example-run.md` | One full run, request to reply | To match the expected output |

## Where user files live

The skill folder may be read-only. Keep the user's own files wherever this environment persists notes, and say where once:

- **Claude Code / local agents:** `~/.openmarket-analyst/` (`profile.md`, `styles/`, `logs/`).
- **claude.ai Project:** project docs under `openmarket-analyst/`.
- **Anywhere else:** the environment's memory, or give the file to the user to keep and paste back.

User styles override built-in styles with the same name.

## Step 0: Load the profile

Look for `profile.md` in the user's location. If there is none, run **onboarding** before anything else:

1. Ask these in **one** message, each with a default so the user can answer "defaults":
   - Trading style(s): `volume-profile` (built-in), or describe your own in a sentence
   - Holding period: scalp (minutes), intraday, swing (1 to 5 days), position (weeks)
   - Markets: crypto perps, equity perps, spot
   - Risk per trade and minimum reward : risk (default 1% and 2R)
   - Chart to draw on: an OpenMarket chart id or link (default: the chart open now, from `chart_list`)
   - Timezone and chart theme (dark or light)
2. If they described their own style, draft it now (see "Adding a style").
3. Fill `profile.template.md` with the answers, show it, save it once they approve.

Never guess a chart id, risk figure or style. Everything else has a default.

## The analysis loop

Run these in order for "analyse X", "read the volume on X", "mark levels", "should I buy X".

### 1. Chart setup (safety first)

1. `chart_workspace_select` with the profile's chart id. Pass `workspaceId` explicitly on **every** drawing call: the active workspace can drift between sessions, and a drawing call without it lands on whatever is active.
2. `chart_status` to read the pane's symbol, exchange and interval. Never assume the symbol from an earlier turn; users flip the pane while browsing.
3. Find the market: the user's watchlists first (`watchlist_list`, `watchlist_get`), then `symbol_resolve`. Use the exchange and rawSymbol pair everywhere after this.
4. **Drawings are bound to the symbol they were drawn on.** If the pane shows another symbol, switch with `chart_symbol`, re-check the interval (`chart_interval`), and tell the user so they can switch back.
5. Load the style file(s) from the profile and the matching `markets/` file.

### 2. Data

Every number comes from the data tools (`points`, `metric_get`, `markets`), never from a screenshot. The chart is for drawing and a visual cross-check only.

- Pull what the style's **Data** section lists. Send independent calls in parallel, at most **4 market-data calls at once** per connection (a 5th returns `data_busy`; wait and retry).
- Large pulls (for example 30 days of hourly bars) may be saved to a file instead of returned inline. Pass the file to `scripts/compute.py`.
- Note any `history_note` (the plan trimmed the window) and say so in the caveats.
- If the chart and the data disagree by more than a few ticks, flag it instead of silently picking one.

Compute, don't eyeball:
```
python3 scripts/compute.py flow   --candles c.json --buy buy.json --oi oi.json
python3 scripts/compute.py levels --vp vp_day.json [--vp vp_week.json]
```
`compute.py --help` lists every option. It prints a compact table you can quote from.

### 3. Read the market with the style

Follow the style file: its levels, its signals, its context reads. With several styles in the profile, the **first is primary**: it decides location and direction; the others can only confirm or veto.

Then apply the market file (sessions, leader asset, quirks).

### 4. Gates

A gate is a rule that blocks a trade. Gates come from the profile and the style, and each carries a **status**:

- `tested`: beat the baseline in `scripts/backtest.py` on the user's data. Enforce it.
- `untested`: the user believes it. Enforce it, but say it is untested.
- `rejected`: tested and failed. Do not use it; mention it only if the user leans on it.

If any enforced gate fails, the answer is **no trade**, and the reply says which gate and what would change it.

### 5. Plan

One trade, or none.

- **Entry:** at a level (limit) or on a candle **close** beyond a level on the style's trigger timeframe. Never on a wick through.
- **Stop:** beyond the structure that proves the idea wrong, not inside a fast-move gap (low-volume node), not right next to an obvious pool of stops.
- **Target:** the next opposing level. Must meet the profile's minimum reward : risk; otherwise no trade.
- **Size:** from the profile's risk per trade and the stop distance. Show the arithmetic in Details.
- **Cancel if:** one plain-English condition that kills the idea before entry.

No chasing the middle of a range. A second, genuinely different setup gets one line, not a second card.

### 6. Draw

Follow the profile's drawing settings; defaults below.

**Refresh rule:** a new analysis replaces the previous one.
1. `chart_drawing_list` with the analysed symbol loaded.
2. Write the agent-drawn marks you are about to remove (price, what it was, status) as a dated entry at the top of the user's levels log (`logs/<SYMBOL>-levels.md`).
3. Remove **only marks the agent drew**. Never remove drawings whose author is the user (`authorKind` human).
4. Draw what is live now.

**Two layers, nothing on top of candles:**

| Layer | Mark | Tool | Default style |
|---|---|---|---|
| Levels (max 5 + plan) | Sell / supply zone | `Rectangle` + `Text` label | fill `#FF5A5F1A`, border `#FF5A5F99`, 1px |
| | Buy / demand zone | `Rectangle` + `Text` label | fill `#22C55E1F`, border `#22C55E99`, 1px |
| | Trigger line | bounded `TrendLine` with text | `#F59E0B`, 1px solid |
| | Stop / invalidation | bounded `TrendLine` with text | `#9CA3AF`, 1px dashed |
| | Plan | `LongPosition` / `ShortPosition` | in empty space right of price; target and stop at least 2 bars after entry |
| Events (3 to 5) | Why something happened | `Note` above the event candle | pin colour green / red / amber by meaning |

- Labels are 1 to 2 words. Zones start at their origin candle; zones and lines end in one column right of the last candle so labels sit in empty space.
- Prefer bounded `TrendLine`s to `HorizontalRay`s (rays run under labels and the plan box).
- `Note` text shows on hover: event, local time, the numbers, under about 120 characters. On a **dark** theme set `fontColor` to `#FFFFFF`; on light, `#111827`. Never the pin's own colour.
- Avoid `Callout` and `Signpost`: they cover candles.
- Do not redraw what an indicator already shows (for example value-area lines from a session volume profile).
- Anchors are epoch **milliseconds**, prices are values you computed. Never invent a price.

After drawing: `chart_drawing_list` and check every mark's symbol (`transformation`); remove and redraw any that landed on the wrong symbol. One `chart_screenshot` for layout only. Screenshots render on a white background and hide hover text, so they cannot verify colours or pin text.

### 7. Reply (decision first)

Markdown only, no HTML tags (many chat surfaces show them as raw text). Times in the user's timezone. Prices at useful precision.

1. **Verdict line** in bold: `ASSET · price · situation → ACTION` (WAIT, BUY at X, SELL at Y, HOLD, EXIT, NO TRADE).
2. **Trade card:** two-column table: Entry, Stop, Target, Reward : risk, Size, Gates (each ✓ or ✗ with a few words), Cancel if.
3. **Price map:** a code block ladder, highest price on top, at most 7 levels and a `◀━━ NOW` marker. Tags: 🔴 sellers, 🟢 buy zone, 🎯 target, ⚠️ trigger, 🛑 invalidation.
4. **What the data says:** exactly 3 plain-language bullets, at most one number each.
5. **What changes my mind:** one sentence.
6. **Details:** a bold `**Details**` line, then bullets: event timeline with numbers, every level with its source, venue differences, gate evidence, size arithmetic, caveats.
7. **Chart line:** what was drawn or wiped, and any pane problems.

Explain each piece of jargon in plain words the first time it appears.

## Adding a style

When the user describes how they trade, or asks to add a style:

1. Read `styles/_template.md`.
2. Ask only what the description leaves open (usually: trigger timeframe, what counts as a level, where the stop goes).
3. Map their ideas to data OpenMarket serves (`points` types, `metric_get` indicators). If something cannot be served (options flow, cash equities tape), say so and mark it as "ask the user" or "web".
4. Every rule starts as `untested`. Offer to test the ones that can be expressed mechanically.
5. Show the file, save it to the user's `styles/` once approved, and add it to their profile.

## Testing a rule

Rules earn their status against a baseline, not by being counted.

1. Write the rule as a Python function (see `examples/rules_example.py`): it returns signals `(bar_index, side, stop[, entry][, tag])`.
2. Pull 1h candles (plus BUY-side trades and OI if the rule uses them) for at least 2 assets, as much history as the plan serves.
3. Run `python3 scripts/backtest.py rules.py --asset BTC=data/btc --asset ETH=data/eth`.
4. The harness compares each tag with the **same stop size entered on every bar** and prints the edge in R with a t-stat and a verdict.
5. Report n, expectancy, baseline, edge, t, and the verdict. Under 30 trades or one market regime, say the result is weak. Update the rule's status in the style or profile only with the user's agreement.

## Guardrails

- **No orders without a clear yes in the same turn.** Show the exact order (`order_place` arguments) first. Use an `idempotency_key`, report the tab's status verbatim, and check `account_orders` before retrying anything uncertain.
- Never describe an alert as set unless the tool says it is armed, or a chart as showing data unless it loaded.
- Never present a rule as proven unless it is `tested`, and then give the sample size.
- This is analysis, not financial advice. Say so once when a user first asks for a trade, not in every reply.

## OpenMarket quirks worth knowing

- Equities, FX and index venues are not served by the data tools (`venue_not_served`); CME, OPRA and Cboe are chart-display only (`license_display_only`). Read those from a chart pane or the web; never quote a price from them.
- Funding from `points` is in percent per 8 hours.
- OI from `points` is in coin units unless you pass `transform.normalize.quote`.
- `chart_drawing_list` on a workspace that is not active returns the stored document, which can lag a fresh edit by minutes.
- `points` candle history is limited by the user's plan; `history_note` says when a window was trimmed.
