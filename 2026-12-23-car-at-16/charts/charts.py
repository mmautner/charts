"""Chart of 16- and 17-year-olds with a car by income and neighborhood density, rendered from data/ alone.
usage (from the post folder): python charts/charts.py [--social]
Writes output/<name>.png, output/social-<name>-4x5.png with --social, and output/og-image.png."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
POST = HERE.parent
sys.path.insert(0, str(POST.parent))  # repo root, for style.py

import pandas as pd
import matplotlib.pyplot as plt
from style import BG, INK, GREY, COPPER, DPI, MARGIN, Page, font, setup_font, style_axes, text_block

WATERMARK = "maxmautner.com/car-at-16"
ALL_C = "#5F5F5A"     # darker than the grid and axis text: the overall share is a main reading
DATA, OUT = POST / "data", POST / "output"
AXIS = "← more spread out     People per square mile     closer together →"
BANDS = ["Under 1,000", "1,000-4,000", "4,000-10,000", "10,000+"]
TICKS = ["Under\n1,000", "1,000 to\n4,000", "4,000 to\n10,000", "10,000\nor more"]
LINES = [("$100k+", "Families earning\n$100,000 or more", COPPER), ("Under $100k", "Families earning\nunder $100,000", INK)]


def load():
    d = pd.read_csv(DATA / "teen_main_driver.csv")
    global ALL
    ALL = 100 * d[d.cut == "all"].share.iloc[0]
    size = d[d.cut == "2 incomes"].set_index("group").share_of_teens
    assert abs(size["$100k+"] / size.sum() - 1 / 3) < 0.05       # "2 in 3" in the footer
    d = d[d.cut == "2 incomes x density"].copy()
    d[["income", "band"]] = d.group.str.split(" | ", regex=False, expand=True)
    return d.set_index(["income", "band"])


def draw(ax, k, d, labels=True):
    style_axes(ax, k)
    x = range(len(BANDS))
    ax.axhline(ALL, color=ALL_C, lw=2.4 * k, ls=(0, (4, 3)), zorder=3)
    for key, _, c in LINES:
        r = d.loc[key].loc[BANDS]
        y, m = 100 * r.share, 100 * r.moe90
        ax.fill_between(x, (y - m).clip(lower=0), y + m, color=c, alpha=0.13, lw=0, zorder=2)
        ax.plot(x, y, color=c, lw=3.5 * k, marker="o", ms=9 * k, mec=BG, mew=1.5, zorder=4, solid_capstyle="round", clip_on=False)
        if labels:
            for xi, yi in zip(x, y):
                last = xi == len(BANDS) - 1        # beside the last point, above the others
                ax.annotate(f"{yi:.0f}%", (xi, yi), xytext=(12 * k, 0) if last else (9 * k, 9 * k), textcoords="offset points",
                            ha="left", va="center" if last else "bottom",
                            color=c, fontproperties=font("sans", 18 * k), zorder=5, annotation_clip=False)
    ax.set_xlim(-0.12, 3.42); ax.set_ylim(0, 80)
    ax.set_xticks(list(x))


def density_chart(fmt, name):
    d = load()
    ns = lambda key: ", ".join(f"{v:,.0f}" for v in d.loc[key].loc[BANDS].n)
    pg = Page(fmt, "US teens with a car that's mainly theirs to drive, by family income and neighborhood, 2017",
              "Share of 16- and 17-year-olds who drive one of their household's cars more than anyone else does. Shading shows the 90% margin of error.", "",
              f"Source: 2017 National Household Travel Survey, Federal Highway Administration. {d.n.sum():,.0f} teens living with a parent. "
              f"About 2 in 3 are in families earning under $100,000. Counted if listed as the main driver of a household vehicle, including trucks and SUVs. "
              f"Teens per point, least to most dense: {ns('$100k+')} at $100,000 or more; {ns('Under $100k')} under $100,000. "
              f"The survey does not say who owns or paid for the vehicle. Neighborhoods are census block groups. Denser places also differ in race "
              f"and region, so density may not be the cause.", WATERMARK)
    k = pg.k
    low, high = pg.bottom + 1.42 * k, pg.top + 0.1
    ax = pg.fig.add_axes([1.2 * k / pg.W, low / pg.H, (pg.W - MARGIN - 1.2 * k) / pg.W, 1 - (low + high) / pg.H])
    draw(ax, k, d)
    ax.set_yticks(range(0, 81, 20)); ax.set_yticklabels([f"{v}%" for v in range(0, 81, 20)])
    ax.set_xticklabels(TICKS, color=INK, fontproperties=font("sans", 15 * k), linespacing=1.2)
    ax.text(1.42, 62, LINES[0][1], color=COPPER, fontproperties=font("sans", 17 * k), va="bottom", ha="left", linespacing=1.2)
    ax.text(0.0, 8, LINES[1][1], color=INK, fontproperties=font("sans", 17 * k), va="center", ha="left", linespacing=1.2)
    ax.text(3.42, ALL + 1.2, f"All teens: {ALL:.0f}%", color=ALL_C, fontproperties=font("sans", 17 * k), va="bottom", ha="right")
    ax.set_xlabel(AXIS, color=GREY, fontproperties=font("sans", 14 * k), labelpad=8)
    ax.set_ylabel("Share of teens with a car", color=GREY, fontproperties=font("sans", 14 * k), labelpad=6)
    pg.save(OUT / name)


def og_image(name):
    d = load()
    fig = plt.figure(figsize=(8, 4.2), dpi=DPI, facecolor=BG)
    text_block(fig, 0.05, 0.92, "Share of US 16- and\n17-year-olds with\na car that's mainly\ntheirs to drive, 2017", font("serif", 23), INK, linespacing=1.12)
    fig.text(0.05, 0.06, WATERMARK, fontsize=11, color=GREY, va="bottom")
    ax = fig.add_axes([0.47, 0.25, 0.5, 0.69])
    draw(ax, 0.75, d)
    ax.set_yticks(range(0, 81, 20)); ax.set_yticklabels([f"{v}%" for v in range(0, 81, 20)])
    ax.set_xticklabels(TICKS, color=INK, fontproperties=font("sans", 11), linespacing=1.15)
    ax.set_xlabel(AXIS.replace("     ", "   "), color=GREY, fontproperties=font("sans", 10), labelpad=4)
    ax.text(1.5, 62, LINES[0][1], color=COPPER, fontproperties=font("sans", 12), va="bottom", linespacing=1.15)
    ax.text(3.42, ALL + 1.2, f"All teens: {ALL:.0f}%", color=ALL_C, fontproperties=font("sans", 12), va="bottom", ha="right")
    ax.text(0, 8, LINES[1][1], color=INK, fontproperties=font("sans", 12), va="center", linespacing=1.15)
    fig.savefig(OUT / name, facecolor=BG); plt.close(fig)


if __name__ == "__main__":
    setup_font()
    plt.rcParams["text.parse_math"] = False
    OUT.mkdir(exist_ok=True)
    density_chart("blog", "car-by-income-and-density.png")
    if "--social" in sys.argv: density_chart("social", "social-car-by-income-and-density-4x5.png")
    og_image("og-image.png")
    print("wrote", sorted(q.name for q in OUT.glob("*.png")))
