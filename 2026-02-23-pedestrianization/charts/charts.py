"""Chart for the pedestrianization post, rendered from data/ alone. Writes output/open-streets-with-borough.png.
usage (from the post folder): python charts/charts.py"""
import sys
from pathlib import Path
POST = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(POST.parent))  # repo root, for style.py

import matplotlib.patheffects as pe, matplotlib.pyplot as plt, pandas as pd
from style import BG, INK, GREY, LIGHT, COPPER, BODY, MARGIN, Page, font, setup_font

WATERMARK = "maxmautner.com"
OUT = POST / "output"
D = pd.read_csv(POST / "data" / "open_streets_sales.csv")
MUTED = "#aaa496"     # nearby streets
# The study's published averages, so a typo in the CSV stops the render.
assert round(D.open_street_change_pct.mean()) == 19 and round(D.comparison_change_pct.mean()) == -29


def signed(v):
    return f"+{v}%" if v > 0 else f"\u2212{abs(v)}%"


def with_borough(fmt, name):
    """The city's own 3-way comparison: closed street, nearby street, whole borough."""
    pg = Page(fmt, "Change in restaurant and bar sales on New York City streets closed to cars, on nearby streets, and across each borough",
              "Average quarterly taxable sales, March 2020 to August 2021, compared with the 3 years before the pandemic.",
              "The study didn\u2019t measure whether customers moved from the nearby streets to the closed ones.",
              "Closed streets are Open Streets, a city program that began in May 2020. The city chose the nearby streets for having little outdoor dining. "
              "Against nearby streets where many restaurants had it, sales grew significantly faster on 3 of the 5 closed streets and about the same on 2. "
              "Source: New York City Department of Transportation, Streets for Recovery, 2022, from sales tax records.", WATERMARK)
    k = pg.k; lm = 1.72 * k; BORO = "#5f6f78"
    ax = pg.fig.add_axes([lm / pg.W, (pg.bottom + 0.5 * k) / pg.H, 1 - (lm + MARGIN) / pg.W, 1 - (pg.top + pg.bottom + 0.95 * k) / pg.H])
    ax.set_facecolor(BG); h, step = 0.24, 0.265
    series = (("open_street_change_pct", COPPER), ("comparison_change_pct", MUTED), ("borough_change_pct", BORO))
    for i, r in D.iterrows():
        for j, (col, c) in enumerate(series):
            v, y = r[col], i + (j - 1) * step
            ax.barh(y, v, height=h, color=c, lw=0, zorder=3)
            ax.text(v + (1.3 if v > 0 else -1.3), y, signed(v), ha="left" if v > 0 else "right", va="center",
                    fontproperties=font("sans", 14 * k), color=INK, zorder=4, path_effects=[pe.withStroke(linewidth=4, foreground=BG)])
        two = " " in r.neighborhood
        ax.text(-0.02, i - (0.12 if not two else 0.16), r.neighborhood.replace(" ", "\n"), transform=ax.get_yaxis_transform(), ha="right", va="center",
                fontproperties=font("sans", 16 * k), color=INK, linespacing=1.0)
        ax.text(-0.02, i + (0.13 if not two else 0.2), r.borough, transform=ax.get_yaxis_transform(), ha="right", va="center",
                fontproperties=font("sans", 12 * k), color=GREY)
    trans = pg.fig.transFigure; y0 = 1 - (pg.top + 0.18 * k) / pg.H
    for x, c, t in ((MARGIN, COPPER, "Closed to cars"), (MARGIN + 2.05 * k, MUTED, "Nearby, open to cars"), (MARGIN + 4.75 * k, BORO, "Whole borough")):
        pg.fig.patches.append(plt.Rectangle((x / pg.W, y0 - 0.075 * k / pg.H), 0.2 * k / pg.W, 0.15 * k / pg.H, color=c, transform=trans, lw=0))
        pg.fig.text((x + 0.28 * k) / pg.W, y0, t, va="center", fontproperties=font("sans", 14 * k), color=BODY)
    ax.axvline(0, color=INK, lw=1.2 * k, zorder=5)
    ax.set_xlim(-61, 56); ax.set_ylim(len(D) - 0.5, -0.5)
    ax.set_xticks([-40, -20, 0, 20, 40]); ax.set_xticklabels(["\u221240%", "\u221220%", "0", "+20%", "+40%"])
    ax.set_yticks([]); ax.grid(axis="x", color=LIGHT, lw=1); ax.set_axisbelow(True)
    ax.tick_params(colors=GREY, labelsize=13 * k, length=0, pad=8)
    for sp in ax.spines.values(): sp.set_visible(False)
    pg.save(OUT / name)


if __name__ == "__main__":
    setup_font(); OUT.mkdir(exist_ok=True)
    with_borough("blog", "open-streets-with-borough.png")
