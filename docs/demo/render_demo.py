#!/usr/bin/env python3
"""Render a static picture of an analyst run: real candles + the exact drawings the
agent placed on the OpenMarket chart. Used for the README demo images.

  python3 docs/demo/render_demo.py docs/demo/vvv_1h.csv docs/demo/vvv_drawings.json docs/images/demo-vvv-chart.png

On the live chart, event pins show their text on hover; here they are numbered and
listed under the chart instead.
"""
import csv
import json
import sys
import textwrap
from datetime import datetime, timezone

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

BG, PANEL, GRID, TXT, MUTED = "#0B0E14", "#0F131B", "#1C2230", "#E5E7EB", "#9CA3AF"
UP, DOWN = "#26A69A", "#EF5350"


def hexa(c):
    """'#RRGGBBAA' -> (r, g, b, a) floats; '#RRGGBB' -> alpha 1."""
    c = c.lstrip("#")
    a = int(c[6:8], 16) / 255 if len(c) == 8 else 1.0
    return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (a,)


def ms(t):
    return mdates.date2num(datetime.fromtimestamp(t / 1000, tz=timezone.utc))


def main(csv_path, drawings_path, out_path, start="2026-11-29T18:00:00Z"):
    rows = [r for r in csv.DictReader(open(csv_path)) if r["t"] >= start]
    t = [mdates.date2num(datetime.fromisoformat(r["t"].replace("Z", "+00:00"))) for r in rows]
    f = lambda k: [float(r[k]) for r in rows]  # noqa: E731
    O, H, L, C, V, B = f("open"), f("high"), f("low"), f("close"), f("volume"), f("buy_volume")
    OI = f("oi_close")
    delta = [2 * b - v for b, v in zip(B, V)]
    w = (t[1] - t[0]) * 0.62
    marks = json.load(open(drawings_path))["marks"]

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})
    fig = plt.figure(figsize=(13, 9.2), facecolor=BG)
    gs = fig.add_gridspec(5, 1, height_ratios=[5.2, 1.1, 1.0, 0.35, 1.9], hspace=0.06,
                          left=0.05, right=0.9, top=0.93, bottom=0.02)
    ax, axv, axo, axn = (fig.add_subplot(gs[i]) for i in (0, 1, 2, 4))
    for a in (ax, axv, axo):
        a.set_facecolor(PANEL)
        a.grid(color=GRID, lw=0.6)
        a.tick_params(colors=MUTED, labelsize=8)
        for s in a.spines.values():
            s.set_color(GRID)
        a.yaxis.tick_right()

    # candles
    for x, o, h, l, c in zip(t, O, H, L, C):
        col = UP if c >= o else DOWN
        ax.vlines(x, l, h, color=col, lw=0.9, zorder=3)
        ax.add_patch(Rectangle((x - w / 2, min(o, c)), w, max(abs(c - o), 0.004), color=col, zorder=4))

    # drawings
    xmax = t[-1]
    note_n = 0
    notes = []
    for m in marks:
        tool, st = m["tool"], m.get("style", {})
        if tool == "Rectangle":
            (a0, a1) = m["anchors"]
            x0, x1 = ms(a0["time"]), ms(a1["time"])
            y0, y1 = sorted([a0["price"], a1["price"]])
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, facecolor=hexa(st["color"]),
                                   edgecolor=hexa(st["borderColor"]), lw=1, zorder=2))
            xmax = max(xmax, x1)
        elif tool == "TrendLine":
            (a0, a1) = m["anchors"]
            ls = "--" if st.get("lineStyle") == "dashed" else "-"
            ax.plot([ms(a0["time"]), ms(a1["time"])], [a0["price"], a1["price"]], color=st["color"], lw=1.1, ls=ls, zorder=5)
            ax.text(ms(a1["time"]), a1["price"], "  " + m["text"], color=st["color"], va="bottom", ha="right", fontsize=9, zorder=6)
            xmax = max(xmax, ms(a1["time"]))
        elif tool == "Text":
            a0 = m["anchors"][0]
            ax.text(ms(a0["time"]), a0["price"], m["text"], color=st["fontColor"], fontsize=10, fontweight="bold",
                    va="center", zorder=6)
        elif tool == "LongPosition":
            a = m["anchors"]
            x0, x1 = ms(a["entry"]["time"]), ms(a["target"]["time"])
            e, tp, sl = a["entry"]["price"], a["target"]["price"], a["stop"]["price"]
            ax.add_patch(Rectangle((x0, e), x1 - x0, tp - e, facecolor=(0, 0.76, 0.66, 0.22), edgecolor=(0, 0.76, 0.66, 0.8), lw=0.8, zorder=3))
            ax.add_patch(Rectangle((x0, sl), x1 - x0, e - sl, facecolor=(1, 0.2, 0.2, 0.22), edgecolor=(1, 0.2, 0.2, 0.8), lw=0.8, zorder=3))
            rr = (tp - e) / (e - sl)
            ax.text((x0 + x1) / 2, tp - 0.12, f"Target {tp:.2f}", color=TXT, ha="center", va="top", fontsize=8, zorder=6)
            ax.text((x0 + x1) / 2, e + 0.08, f"Long {e:.2f}  ·  {rr:.1f}R", color=TXT, ha="center", va="bottom", fontsize=8, fontweight="bold", zorder=6)
            ax.text((x0 + x1) / 2, sl + 0.08, f"Stop {sl:.2f}", color=TXT, ha="center", va="bottom", fontsize=8, zorder=6)
        elif tool == "Note":
            note_n += 1
            a0 = m["anchors"][0]
            x, y = ms(a0["time"]), a0["price"]
            ax.scatter([x], [y], s=210, color=st["color"], zorder=7, edgecolors=BG, linewidths=1.2)
            ax.text(x, y, str(note_n), color="#FFFFFF", ha="center", va="center", fontsize=8, fontweight="bold", zorder=8)
            notes.append((note_n, st["color"], m["text"]))

    ax.axhline(C[-1], color=MUTED, lw=0.6, ls=":", zorder=1)
    ax.text(1.002, C[-1], f" {C[-1]:.2f}", transform=ax.get_yaxis_transform(), color=BG, fontsize=8, va="center",
            bbox=dict(boxstyle="square,pad=0.25", fc=TXT, ec="none"))
    ax.set_xlim(t[0] - w, xmax + w)
    ax.set_ylim(22.4, 27.5)
    ax.set_xticklabels([])

    # volume coloured by delta, and OI
    axv.bar(t, V, width=w, color=[UP if d >= 0 else DOWN for d in delta], alpha=0.85)
    axv.set_xlim(ax.get_xlim()); axv.set_xticklabels([])
    axv.text(0.005, 0.86, "Volume (colour = buyers vs sellers, from aggressive-buy data)", transform=axv.transAxes, color=MUTED, fontsize=8,
             bbox=dict(boxstyle="square,pad=0.2", fc=PANEL, ec="none"), zorder=10)
    axv.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v/1e3:.0f}k"))
    axo.plot(t, [x / 1e6 for x in OI], color="#60A5FA", lw=1.2)
    axo.set_xlim(ax.get_xlim())
    axo.text(0.005, 0.82, "Open interest (M VVV)", transform=axo.transAxes, color=MUTED, fontsize=8,
             bbox=dict(boxstyle="square,pad=0.2", fc=PANEL, ec="none"), zorder=10)
    axo.xaxis.set_major_formatter(mdates.DateFormatter("%b %d %H:%M", tz=timezone.utc))
    axo.xaxis.set_major_locator(mdates.HourLocator(byhour=[0, 12]))

    # pin legend (hover text on the live chart)
    axn.set_facecolor(BG); axn.axis("off")
    axn.text(0, 1.0, "Event pins (on the live chart this text shows on hover)", color=MUTED, fontsize=8.5, va="top",
             transform=axn.transAxes)
    for k, (n, col, txt) in enumerate(notes):
        y = 0.80 - k * 0.17
        axn.scatter([0.008], [y], s=120, color=col, transform=axn.transAxes, clip_on=False)
        axn.text(0.008, y, str(n), color="#FFFFFF", fontsize=7, ha="center", va="center", fontweight="bold", transform=axn.transAxes)
        axn.text(0.022, y, textwrap.shorten(txt, 150), color=TXT, fontsize=8.5, va="center", transform=axn.transAxes)

    fig.text(0.05, 0.955, "VVV-USD perp · Hyperliquid · 1h", color=TXT, fontsize=13, fontweight="bold")
    fig.text(0.05, 0.937, "openmarket-analyst run, Dec 2 2026: real candles and the exact marks the agent drew. "
             "Verdict: WAIT, buy 23.65 limit, stop 22.70, target 26.00 (2.5R)", color=MUTED, fontsize=9)
    fig.savefig(out_path, dpi=150, facecolor=BG)
    print("wrote", out_path)


if __name__ == "__main__":
    main(*sys.argv[1:4])
