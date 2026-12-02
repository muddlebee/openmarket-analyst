# Equity and index perps (for example Hyperliquid HIP-3 markets)

Apply this on top of the style file when the market is a perp on a stock or an index.

## Why it differs
An equity perp is a derivative of a cash market it does not lead. Price discovery happens in the exchange's regular session and in listed options; the perp's own delta, OI and funding describe the crypto-native crowd trading on top. Use them as context and for crowding gates, not as the main read.

## 1. Sessions first
- US regular session (RTH): 13:30-20:00 UTC during US daylight time, 14:30-21:00 UTC otherwise.
- Mark: prior RTH high / low / close, premarket high / low, the opening range (first 15 to 30 minutes of RTH), and any overnight or weekend gap.
- A perp move outside RTH is provisional. Do not count an off-hours wick as a sweep unless the cash session confirms it.
- Confirmation for an entry = a trigger-timeframe close beyond the level **inside RTH**.

## 2. Leader
NQ / QQQ for tech and the index, plus the stock's sector. CME, OPRA and Cboe data are chart-display only on OpenMarket (`license_display_only`): read leaders from a chart pane or the web, and never quote a price for them from the data tools.

## 3. Volume profile
Perp profiles are a proxy for the cash market. Keep a perp POC / VAH / VAL only where 2+ perp venues agree. Anchored VWAP from a listing day, an earnings day or a gap day is often a better reference than the perp's own profile.

## 4. Options and events
- Options positioning is the main non-price driver: largest call / put open-interest strikes, dealer gamma (long gamma pins price, short gamma lets it trend), monthly expiry on the third Friday. OpenMarket does not serve this: ask the user or search the web.
- Check the calendar: earnings, lockups, index rebalances, FOMC, CPI. No new position in the 24h before a scheduled binary event unless it is sized for a gap.

## 5. Index perps priced from futures
Some index perps take their oracle from futures and strip the carry, so their levels are **cash-index** levels. To trade the futures contract instead, add the live futures minus perp spread. When the futures market is closed (weekends, daily maintenance break) the perp trades only against itself: treat those wicks as noise and prefer mark-price stops.

## 6. Sizing
Stops from RTH ranges. Cut size for gap risk, especially into weekends.

## 7. Mapping common level types
| Concept | Equity perp version |
|---|---|
| Prior-day high / low | Prior **RTH** high / low |
| Gap / imbalance | The overnight or weekend gap between RTH sessions |
| Opening manipulation window | First 30 minutes of RTH |
