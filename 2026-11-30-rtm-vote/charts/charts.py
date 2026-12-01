"""Charts for the Measure RTM vote, rendered from data/ alone.
usage (from the post folder): python charts/charts.py [--social]
Writes output/<name>.png, and output/social-<name>-4x5.png with --social."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
POST = HERE.parent
sys.path.insert(0, str(POST.parent))  # repo root, for style.py

import pandas as pd
import matplotlib.pyplot as plt
from style import BG, INK, GREY, LIGHT, COPPER, DOT, BODY, Page, font, setup_font

WATERMARK = "maxmautner.com/rtm-results"
DATA, OUT = POST / "data", POST / "output"
LOW = "#5f5b55"      # least transit-oriented group (validated against COPPER: normal-vision ΔE 17.7, CVD 13.8)
NB = " "
SOURCES = ("Sources: county election results, semi-official counts as of Nov.{nb}23, 2026 (certification Dec.{nb}3); "
           "Census ACS 2019{en}23 5-year tract estimates of how workers commute, allocated to precincts by land area. ")
NOTE = "These are places, not individual voters, and people who ride transit may choose to live near it."


def sources(s):
    return SOURCES.format(nb=NB, en="–") + s


def dumbbell(pg, rows, xlim, xticks, xlabel, unit, right=None, right_head=None, low_head="Least transit",
             high_head="Most transit", left=0.27, width=0.62, middle=True):
    """One row per group: a line from the least to the most transit-oriented group, small dots for the groups
    between, the two ends labelled with their values. rows: [(label, [values least..most], bold)]."""
    k = pg.k
    top, bottom = 1 - pg.top / pg.H - 0.015, pg.bottom / pg.H + (0.075 if pg.k == 1 else 0.1)
    ax = pg.fig.add_axes([left, bottom, width, top - bottom])
    ax.set_facecolor(BG)
    for sp in ax.spines.values():
        sp.set_visible(False)
    n = len(rows)
    ax.set_ylim(n - 0.4, -0.75); ax.set_xlim(*xlim)
    ax.set_xticks(xticks); ax.set_xticklabels([f"{t}{unit}" for t in xticks])
    ax.grid(axis="x", color=LIGHT, lw=1); ax.set_axisbelow(True)
    ax.tick_params(axis="x", colors=GREY, labelsize=14 * k, length=0, pad=8)
    ax.set_yticks(range(n))
    ax.set_yticklabels([r[0] for r in rows])
    ax.tick_params(axis="y", length=0, pad=14)
    for t, r in zip(ax.get_yticklabels(), rows):
        t.set_fontproperties(font("sans", 16 * k)); t.set_color(INK)
        if r[2]: t.set_fontweight("bold")
    ax.set_xlabel(xlabel, color=GREY, fontproperties=font("sans", 14 * k), labelpad=10)
    span = xlim[1] - xlim[0]
    for i, (_, v, bold) in enumerate(rows):
        lo, hi = v[0], v[-1]
        ax.plot([lo, hi], [i, i], color=DOT, lw=6 * k, solid_capstyle="round", zorder=1)
        if middle:   # drawn over the end dots, so a middle group sitting under one still shows
            ax.scatter(v[1:-1], [i] * (len(v) - 2), s=40 * k, color=BG, edgecolor=GREY, linewidth=1.5, zorder=4)
        ax.scatter([lo], [i], s=190 * k, color=LOW, edgecolor=BG, linewidth=2, zorder=3)
        ax.scatter([hi], [i], s=230 * k, color=COPPER, edgecolor=BG, linewidth=2, zorder=3)
        f = font("sans", 15 * k)
        for val, c, w in ((lo, BODY, "normal"), (hi, INK, "bold")):
            outer_right = val == max(lo, hi)
            ax.text(val + (1 if outer_right else -1) * span * 0.03, i, f"{val:.1f}{unit}", color=c,
                    ha="left" if outer_right else "right", va="center", fontproperties=f, fontweight=w)
        if i == 0:   # name the two ends once, above the first row
            for val, txt, c in ((lo, low_head, LOW), (hi, high_head, COPPER)):
                ax.text(val, i - 0.42, txt, color=c, ha="center", va="bottom", fontproperties=font("sans", 13.5 * k),
                        fontweight="bold")
        if right:
            ax.text(1.04, i, right[i], transform=ax.get_yaxis_transform(), color=BODY, ha="left", va="center",
                    fontproperties=font("sans", 14 * k))
    if right_head:
        ax.text(1.04, -0.42, right_head, transform=ax.get_yaxis_transform(), color=GREY, ha="left", va="bottom",
                fontproperties=font("sans", 13 * k), linespacing=1.25)
    return ax


def yes_by_transit(fmt, name):
    d = pd.read_csv(DATA / "yes_by_transit_fifth.csv")
    g = {c: list(s.sort_values("group").yes_share) for c, s in d.groupby("county")}
    counties = sorted([c for c in g if c != "All five counties"], key=lambda c: -(g[c][-1] - g[c][0]))
    rows = [("All five counties", g["All five counties"], True)] + [(c, g[c], False) for c in counties]
    net = d[d.county == "All five counties"].set_index("group").net_yes
    c = d[d.county != "All five counties"]
    total = int((c.yes + c.no).sum())
    pg = Page(fmt, "Measure RTM yes vote in each Bay Area county, by how many workers commute by transit",
              "Share of RTM votes that were yes, in each county’s least and most transit-oriented fifth of "
              "precincts. Each fifth holds a fifth of the county’s votes.",
              NOTE,
              sources(f"2,242 precincts with 100 or more RTM votes, {total:,} votes. "
                      "Fifths are cut separately in each county by the share of workers who commute by transit; "
                      "“All five counties” combines them. Small dots: the second, third and fourth fifths. "
                      f"Net yes votes, all five counties: {net[1]:+,} in the least transit-oriented fifths, "
                      f"{net[5]:+,} in the most."),
              WATERMARK)
    dumbbell(pg, rows, (40, 95), [40, 50, 60, 70, 80, 90], "Share of votes that were yes", "%")
    pg.save(OUT / name)


def gap_vs_becerra(fmt, name):
    d = pd.read_csv(DATA / "gap_by_transit_third.csv")
    g = {c: s.sort_values("group") for c, s in d.groupby("county")}
    counties = sorted(g, key=lambda c: -(g[c].gap.iloc[0] - g[c].gap.iloc[-1]))
    rows = [(c, list(g[c].gap), False) for c in counties]
    right = [f"{g[c].becerra_share.iloc[0]:.0f}% → {g[c].becerra_share.iloc[-1]:.0f}%" for c in counties]
    pg = Page(fmt, "How far Measure RTM ran behind Becerra for governor, by how many workers commute by transit",
              "Becerra’s share of the governor vote minus RTM’s yes share, in percentage points, in each "
              "county’s least and most transit-oriented third of precincts",
              NOTE,
              sources(f"{int(d.precincts.sum()):,} precincts with 100 or more RTM votes. Alameda County’s governor "
                      "results are from its certified Statement of Vote. Becerra’s share is of the votes for "
                      "Becerra and Hilton. Thirds are cut separately in each county by the share of workers who "
                      "commute by transit, each holding a third of the county’s votes."),
              WATERMARK)
    dumbbell(pg, rows, (0, 21), [0, 5, 10, 15, 20], "Points RTM ran behind Becerra", "", right=right,
             right_head="Becerra’s share,\nleast → most", left=0.25, width=0.52, middle=False)
    pg.save(OUT / name)


CHARTS = [("yes-by-transit", yes_by_transit), ("gap-vs-becerra", gap_vs_becerra)]

if __name__ == "__main__":
    setup_font()
    plt.rcParams["text.parse_math"] = False
    OUT.mkdir(exist_ok=True)
    for name, fn in CHARTS:
        fn("blog", f"{name}.png")
        if "--social" in sys.argv:
            fn("social", f"social-{name}-4x5.png")
    print("wrote", sorted(q.name for q in OUT.glob("*.png")))
