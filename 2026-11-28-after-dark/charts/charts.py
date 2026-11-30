"""Charts for the after-dark post, rendered from data/ alone.
usage (from the post folder): python charts/charts.py [--social]
Writes output/<name>.png, output/social-<name>-4x5.png with --social, and output/og-image.png."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
POST = HERE.parent
sys.path.insert(0, str(POST.parent))  # repo root, for style.py

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from style import BG, INK, GREY, LIGHT, COPPER, BODY, DPI, Page, font, setup_font, style_axes, text_block

WATERMARK = "maxmautner.com/after-dark"
DATA, OUT = POST / "data", POST / "output"
NEUTRAL = "#cfc8b8"
US = "US"
FARS = "Source: NHTSA Fatality Analysis Reporting System (FARS) final files, {y}: every pedestrian killed in a US traffic crash"
CMAP = LinearSegmentedColormap.from_list("heat", [BG, "#e9c9a8", COPPER, "#5a2d12"])
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONTH_START = [1, 32, 60, 91, 121, 152, 182, 213, 244, 274, 305, 335]   # day of year, non-leap


def axes(pg, left, width, top_pad=0.105):
    return pg.fig.add_axes([left, pg.bottom / pg.H + 0.075, width, 1 - (pg.top + pg.bottom) / pg.H - top_pad])


def label(ax, k, x, y, s, **kw):
    ax.text(x, y, s, fontproperties=font("sans", 14 * k), **kw)


def axis_titles(ax, k, x, y):
    if x: ax.set_xlabel(x, color=GREY, fontproperties=font("sans", 14 * k), labelpad=8)
    if y: ax.set_ylabel(y, color=GREY, fontproperties=font("sans", 14 * k), labelpad=8)


# ---------------------------------------------------------------- 1. heatmap
TEXT = "#55524d"   # darker than style.GREY, for text that sits beside the heatmap's pale cells


def draw_heatmap(ax, k, cax=None, color=GREY):
    h = pd.read_csv(DATA / "heatmap.csv")
    h = h[h.group == US].pivot(index="hour", columns="week", values="deaths_per_day")
    ax.set_facecolor(BG)
    im = ax.imshow(h.values, aspect="auto", origin="upper", cmap=CMAP, extent=[0, 52, 24, 0],
                   interpolation="nearest", vmin=0)
    s = pd.read_csv(DATA / "sunset.csv")
    x = (s.day_of_year - 1) / 7
    ax.plot(x, s.sunset_hour, color=INK, lw=2 * max(k, 0.8))
    ax.set_ylim(24, 0); ax.set_xlim(0, 52)
    ax.set_yticks([0, 6, 12, 18, 24]); ax.set_yticklabels(["Midnight", "6am", "Noon", "6pm", "Midnight"])
    ax.set_xticks([(d - 1) / 7 for d in MONTH_START]); ax.set_xticklabels(MONTHS)
    ax.tick_params(colors=color, labelsize=14 * k, length=0, pad=6)
    for sp in ax.spines.values():
        sp.set_visible(False)
    if cax is not None:
        c = ax.figure.colorbar(im, cax=cax)
        c.outline.set_visible(False)
        cax.tick_params(colors=color, labelsize=13 * k, length=0)
        cax.set_title("Deaths\nper day", color=color, fontproperties=font("sans", 13 * k), loc="left", pad=8)
    return s


def after_sunset_share(hours=3, group=US):
    a = pd.read_csv(DATA / "after_sunset.csv")
    a = a[a.group == group]
    return a[a.hours_after_sunset < hours].deaths.sum() / a.deaths.sum(), int(a.deaths.sum())


def heatmap(fmt, name):
    h = pd.read_csv(DATA / "heatmap.csv")
    n = int(h[h.group == US].deaths.sum())
    ly = pd.read_csv(DATA / "light_by_year.csv")
    total = int(ly[(ly.group == US) & ly.year.between(2015, 2024)].deaths.sum())
    share, n_sun = after_sunset_share()
    pg = Page(fmt, "US average daily deaths of pedestrians by hour of day and week of year, 2015\u20132024",
              "",
              "",
              FARS.format(y="2015\u20132024") + f". Shown: {n:,} deaths; {total - n:,} with unknown hour or date "
              f"are left out. Hour is local clock time. The line is the average sunset at the places these deaths "
              f"happened. {share:.0%} of the {n_sun:,} deaths with a known place and minute came in the 3 hours after "
              "sunset at that place and date.", WATERMARK)
    for t in pg.fig.texts:   # footer and watermark: darker than the house grey on this chart
        if t.get_color() == GREY:
            t.set_color(TEXT)
    k = pg.k
    ax = axes(pg, 0.17, 0.68, top_pad=0.085)
    pos = ax.get_position()
    cax = pg.fig.add_axes([pos.x1 + 0.025, pos.y0 + pos.height * 0.35, 0.02, pos.height * 0.3])
    s = draw_heatmap(ax, k, cax, color=TEXT)
    jul = s.set_index("day_of_year").sunset_hour[196]
    label(ax, k, (196 - 1) / 7, jul - 0.45, "Sunset", color=INK, ha="center", va="bottom")
    ax.set_xlabel("Week of year", color=TEXT, fontproperties=font("sans", 14 * k), labelpad=8)
    ax.set_ylabel("Hour of day", color=TEXT, fontproperties=font("sans", 14 * k), labelpad=8)
    pg.save(OUT / name)


# ---------------------------------------------------------------- 2. clock changes
SUN = "#d9a21b"
BAND = "#cdd0da"          # the hour that is light the week before and dark the week after
BEFORE_C = "#9b958b"


def clock_label(h):
    hh, mm = int(h), int(round((h % 1) * 60))
    if mm == 60: hh, mm = hh + 1, 0
    return f"{(hh - 1) % 12 + 1}:{mm:02d}{'am' if hh < 12 else 'pm'}"


def hour_label(h):
    return f"{(h - 1) % 12 + 1}{'am' if h % 24 < 12 else 'pm'}"


def clock(fmt, name):
    ch = pd.read_csv(DATA / "clock_hourly.csv")
    ch = ch[ch.group == US].pivot_table(index="hour", columns=["event", "week"], values="deaths_per_day")
    sun_t = pd.read_csv(DATA / "clock_sun.csv").set_index(["event", "week"])
    pg = Page(fmt, "US pedestrian deaths by hour of day, the week before and the week after the clocks change, "
                   "2010–2024",
              "Average deaths per day in each hour. The shaded band is the hour that is light the week before and "
              "dark the week after.",
              "",
              FARS.format(y="2010–2024") + ". Each line averages 105 days (7 in each of 15 years). Hours are "
              "local clock time. Sunrise and sunset are averages for the crash locations.",
              WATERMARK)
    for t_ in pg.fig.texts:
        if t_.get_color() == GREY:
            t_.set_color(TEXT)
    k = pg.k
    panels = [("spring forward", "March: clocks go forward an hour, so mornings turn dark", range(3, 12), 6,
               "sunrise_hour"),
              ("fall back", "November: clocks go back an hour, so evenings turn dark", range(14, 24), 17,
               "sunset_hour")]
    top, bot = 1 - pg.top / pg.H - 0.01, pg.bottom / pg.H + 0.07
    head_gap = 0.045 if fmt == "blog" else 0.055
    gap = 0.1 if fmt == "blog" else 0.095
    h_ax = (top - bot - 2 * head_gap - gap) / 2
    ymax = 4.5 if fmt == "blog" else 4.0
    u = ymax / 4.5                                   # label offsets scale with the axis
    y = top
    for ev, head, hours, hi, edge in panels:
        pg.fig.text(0.4 / pg.W, y, head, color=INK, fontproperties=font("sans", 16 * k), va="top")
        y -= head_gap
        ax = pg.fig.add_axes([0.12, y - h_ax, 0.84, h_ax])
        y -= h_ax + gap
        style_axes(ax, k)
        ax.tick_params(colors=TEXT)
        x0, x1 = hours.start, hours.stop - 1
        t_b, t_a = sun_t.loc[(ev, -1), edge], sun_t.loc[(ev, 0), edge]
        lo_, hi_ = min(t_b, t_a), max(t_b, t_a)
        ax.axvspan(lo_, hi_, color=BAND, lw=0, zorder=1)
        word = "Sunrise" if edge == "sunrise_hour" else "Sunset"
        # sunrise/sunset markers at the band edges, labelled outside the band
        for t_, w, c in ((t_b, "week before", BEFORE_C), (t_a, "week after", COPPER)):
            outside_right = t_ == hi_
            txt = f"{word} {clock_label(t_)}\n({w})" if fmt == "blog" else f"{word} {clock_label(t_)} ({w})"
            ax.text(t_ + (0.08 if outside_right else -0.08), ymax * 0.98, txt,
                    color=c if c == COPPER else BODY, ha="left" if outside_right else "right", va="top",
                    fontproperties=font("sans", 12.5 * k), linespacing=1.2)
        xs = np.array([h + 0.5 for h in hours if h < hours.stop - 1])
        b = np.array([ch.loc[h, (ev, -1)] for h in hours if h < hours.stop - 1])
        a = np.array([ch.loc[h, (ev, 0)] for h in hours if h < hours.stop - 1])
        ax.plot(xs, b, color=BEFORE_C, lw=3 * k, marker="o", ms=6 * k, zorder=3, solid_capstyle="round")
        ax.plot(xs, a, color=COPPER, lw=3.5 * k, marker="o", ms=7 * k, zorder=4, solid_capstyle="round")
        # the hour the title of the panel is about
        i = list(xs).index(hi + 0.5)
        ax.annotate("", xy=(xs[i], a[i] - 0.1), xytext=(xs[i], b[i] + 0.1),
                    arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.8, mutation_scale=16 * k), zorder=5)
        # the lines are labelled at that hour, where they are furthest apart
        # placed by hand in the open space around that hour: (x offset, y offset) for each label
        spots = {"spring forward": ((-0.2, -0.36 * u), (-0.2, 0.38 * u)), "fall back": ((0.2, 0.0), (-0.2, 0.0))}
        (bx, by), (axx, ayy) = spots[ev]
        ax.text(xs[i] + bx, b[i] + by, f"Week before: {b[i]:.1f}", color=BODY, ha="left" if bx > 0 else "right",
                va="center", fontproperties=font("sans", 13.5 * k), zorder=6)
        ax.text(xs[i] + axx, a[i] + ayy, f"Week after: {a[i]:.1f}", color=COPPER, ha="left" if axx > 0 else "right",
                va="center", fontproperties=font("sans", 14 * k), fontweight="bold", zorder=6)
        ax.set_xlim(x0, x1 + 0.3); ax.set_ylim(0, ymax)
        ax.set_xticks(list(range(x0, x1 + 1)))
        ax.set_xticklabels([hour_label(h) if (h - x0) % 2 == 0 else "" for h in range(x0, x1 + 1)])
        ax.set_yticks([0, 1, 2, 3])
        ax.grid(axis="y", color=LIGHT, lw=1)
        ax.set_ylabel("Deaths per day", color=TEXT, fontproperties=font("sans", 13 * k), labelpad=8)
        ax.set_xlabel("Hour of day", color=TEXT, fontproperties=font("sans", 13 * k), labelpad=6)
    pg.save(OUT / name)


# ---------------------------------------------------------------- 2b. the 5pm hour when daylight saving time ends
SKY_DAY, SKY_NIGHT, MOON_C = "#f3e7c9", "#2f3441", "#ece7da"


def sky_icon(fig, cx, cy, size, kind, bg):
    """Sun or moon drawn in a small square axes centred at figure fraction (cx, cy); size in inches."""
    w, h = size / fig.get_figwidth(), size / fig.get_figheight()
    ia = fig.add_axes([cx - w / 2, cy - h / 2, w, h], zorder=5)
    ia.set_xlim(-1, 1); ia.set_ylim(-1, 1); ia.set_aspect("equal"); ia.axis("off")
    if kind == "sun":
        ia.add_patch(plt.Circle((0, 0), 0.45, color=SUN))
        for a in np.arange(8) * np.pi / 4:
            ia.plot([0.62 * np.cos(a), 0.95 * np.cos(a)], [0.62 * np.sin(a), 0.95 * np.sin(a)], color=SUN, lw=2.5,
                    solid_capstyle="round")
    else:
        ia.add_patch(plt.Circle((0, 0), 0.75, color=MOON_C))
        ia.add_patch(plt.Circle((0.38, 0.22), 0.68, color=bg))


def dst(fmt, name):
    ch = pd.read_csv(DATA / "clock_hourly.csv")
    ch = ch[(ch.group == US) & (ch.event == "fall back") & (ch.hour == 17)].set_index("week").deaths_per_day
    sun_t = pd.read_csv(DATA / "clock_sun.csv").set_index(["event", "week"]).sunset_hour
    pg = Page(fmt, "US pedestrian deaths between 5 and 6pm, the week before and the week after daylight saving "
                   "time ends",
              "Average deaths per day in that hour, 2010–2024",
              "",
              FARS.format(y="2010–2024") + ". Each bar averages 105 days (7 days in each of 15 years) next to the "
              "Sunday daylight saving time ends. Sunset averaged over crash locations.",
              WATERMARK)
    for t_ in pg.fig.texts:
        if t_.get_color() == GREY:
            t_.set_color(TEXT)
    k = pg.k
    fig = pg.fig
    bottom = pg.bottom / pg.H + (0.1 if fmt == "blog" else 0.12)
    top = 1 - pg.top / pg.H - 0.02
    gap = 0.04
    left, right = 0.4 / pg.W, 1 - 0.4 / pg.W
    wpan = (right - left - gap) / 2
    ymax = ch.max() * (1.45 if fmt == "blog" else 1.75)
    panels = [(-1, "Week before", "5pm is still light", SKY_DAY, "sun", INK),
              (0, "Week after", "5pm is dark", SKY_NIGHT, "moon", MOON_C)]
    for i, (w, head, sub, bg, kind, fg) in enumerate(panels):
        x0 = left + i * (wpan + gap)
        ax = fig.add_axes([x0, bottom, wpan, top - bottom])
        ax.set_facecolor(bg)
        for sp_ in ax.spines.values():
            sp_.set_visible(False)
        ax.set_xticks([]); ax.set_yticks([])
        ax.set_xlim(0, 1); ax.set_ylim(0, ymax)
        v = ch[w]
        ax.bar(0.5, v, width=0.46, color=COPPER, zorder=3)
        ax.text(0.5, v + ymax * 0.02, "deaths a day", color=fg, ha="center", va="bottom",
                fontproperties=font("sans", 14 * k), zorder=4)
        ax.text(0.5, v + ymax * 0.065, f"{v:.1f}", color=fg, ha="center", va="bottom",
                fontproperties=font("serif", 48 * k), zorder=4)
        ax.text(0.06, ymax * 0.965, f"Sunset {clock_label(sun_t[('fall back', w)])}", color=fg, ha="left", va="top",
                fontproperties=font("sans", 15 * k))
        pos = ax.get_position()
        sky_icon(fig, pos.x1 - 0.06, pos.y1 - 0.035 * (pg.W / pg.H) * 1.5, 0.5 * k, kind, bg)
        fig.text(x0 + wpan / 2, bottom - 0.015, head, color=INK, ha="center", va="top",
                 fontproperties=font("sans", 17 * k), fontweight="bold")
        fig.text(x0 + wpan / 2, bottom - 0.015 - (0.03 if fmt == "blog" else 0.038), sub, color=BODY, ha="center",
                 va="top", fontproperties=font("sans", 15 * k))
    pg.save(OUT / name)


# ---------------------------------------------------------------- 3. after dark vs daylight, per resident
def rates(group=US):
    ly = pd.read_csv(DATA / "light_by_year.csv")
    pop = pd.read_csv(DATA / "population.csv")
    m = ly.merge(pop, on=["year", "group"])
    m = m[m.group == group]
    m["per_million"] = m.deaths / m.population * 1e6
    return m.pivot(index="year", columns="light", values="per_million"), m.pivot(index="year", columns="light",
                                                                                  values="deaths")


def dark(fmt, name):
    r, t = rates()
    up = lambda c: round(100 * (r.loc[2024, c] / r.loc[2010, c] - 1))
    other = int(round(t[["dawn or dusk", "unknown"]].sum(axis=1).mean(), -1))
    pg = Page(fmt, f"Per US resident, deaths of people on foot after dark rose {up('dark')}% since 2010. "
                   f"In daylight, {up('daylight')}%.",
              "Deaths of people on foot per million US residents per year, by the light at the time of the crash",
              "",
              FARS.format(y="2010–2024") + f". Population: Census Bureau intercensal estimates (2010–2019) and "
              f"Vintage 2025 estimates (2020–2024). Not shown: dawn, dusk, and unknown light (about {other} deaths a "
              "year). After dark includes lit and unlit streets.", WATERMARK)
    k = pg.k
    ax = axes(pg, 0.13, 0.62)
    style_axes(ax, k)
    ax.plot(r.index, r.daylight, color=NEUTRAL, lw=3 * k)
    ax.plot(r.index, r.dark, color=COPPER, lw=4 * k)
    for col, lab, c in [("dark", "After dark", COPPER), ("daylight", "Daylight", GREY)]:
        label(ax, k, 2024.4, r.loc[2024, col], f"{lab}\n{r.loc[2010, col]:.1f} → {r.loc[2024, col]:.1f}",
              color=c, va="center")
    ax.set_ylim(0, 20); ax.set_xlim(2010, 2024)
    ax.set_yticks(range(0, 21, 5))
    ax.set_xticks([2010, 2014, 2018, 2022, 2024])
    axis_titles(ax, k, "Year", "Deaths per million residents")
    pg.save(OUT / name)


# ---------------------------------------------------------------- 4. speed limit
SPEED_ORDER = ["25 mph or less", "30-35 mph", "40-45 mph", "50-55 mph", "60 mph or more"]
SPEED_COLOR = {"25 mph or less": "#e6e0d4", "30-35 mph": "#cfc8b8", "40-45 mph": "#d9a77a",
               "50-55 mph": COPPER, "60 mph or more": "#7a4a22"}
FAST = ["40-45 mph", "50-55 mph", "60 mph or more"]
EN, NB = "–", " "


def speed(fmt, name):
    s = pd.read_csv(DATA / "speed_limit.csv")
    s = s[(s.group == US) & s.light.isin(["dark", "daylight"])].pivot(index="speed_limit", columns="light",
                                                                       values="deaths")
    unknown = s.loc["unknown"]
    known = s.drop("unknown").loc[SPEED_ORDER]
    share = 100 * known / known.sum()
    fast = share.loc[FAST].sum()
    in10 = round(fast["dark"] / 10)
    pg = Page(fmt, "US pedestrian deaths by posted speed limit, in daylight and after dark",
              f"Speed limit where each pedestrian was hit, 2015{EN}2024. Each column adds to 100%.",
              "",
              FARS.format(y=f"2015{EN}2024") + f". Shown: {int(known['daylight'].sum()):,} deaths in daylight, "
              f"{int(known['dark'].sum()):,} after dark. Not shown: unknown limit "
              f"({unknown['daylight'] / s['daylight'].sum():.0%} in daylight, {unknown['dark'] / s['dark'].sum():.0%} "
              "after dark), dawn, dusk. Shares of deaths, not risk per walk: no count exists of how much people walk "
              "along each kind of road.",
              WATERMARK)
    for t_ in pg.fig.texts:
        if t_.get_color() == GREY:
            t_.set_color(TEXT)
    k = pg.k
    ax = axes(pg, 0.06, 0.88, top_pad=0.11)
    ax.set_facecolor(BG)
    for sp_ in ax.spines.values():
        sp_.set_visible(False)
    cols = [("daylight", 0.0, "Daylight"), ("dark", 1.3, "After dark")]
    width = 0.85 if fmt == "blog" else 0.97
    for col, x, lab in cols:
        bottom = 0
        for b in SPEED_ORDER:
            v = share.loc[b, col]
            ax.bar(x, v, bottom=bottom, width=width, color=SPEED_COLOR[b], edgecolor=BG, linewidth=2, zorder=2)
            c = "white" if b in ("50-55 mph", "60 mph or more") else INK
            lab_b = b.replace("-", EN)
            y = bottom + v / 2
            if col == "daylight":   # speed ranges are named once, in the left column
                two = v >= (11 if fmt == "blog" else 16)   # thin segments get one line
                ax.text(x, y, f"{lab_b}\n{v:.0f}%" if two else f"{lab_b}  {v:.0f}%", color=c, ha="center",
                        va="center", fontproperties=font("sans", (15 if two else 13) * k), linespacing=1.3)
            else:
                ax.text(x, y, f"{v:.0f}%", color=c, ha="center", va="center", fontproperties=font("sans", 15 * k))
            bottom += v
    lo = share.loc[["25 mph or less", "30-35 mph"]].sum()
    for col, x, side in (("daylight", 0.0, -1), ("dark", 1.3, 1)):
        xb = x + side * (width / 2 + 0.06)
        ax.plot([xb, xb], [lo[col] + 0.4, 99.6], color=INK, lw=1.5, solid_capstyle="butt")
        for yy in (lo[col] + 0.4, 99.6):
            ax.plot([xb, xb - side * 0.04], [yy, yy], color=INK, lw=1.5)
        c = BODY
        mid = (lo[col] + 100) / 2
        ha = "right" if side < 0 else "left"
        ax.text(xb + side * 0.07, mid + 1, f"{fast[col]:.0f}%", color=c, ha=ha, va="bottom",
                fontproperties=font("serif", 36 * k))
        ax.text(xb + side * 0.07, mid - 1, f"on roads\nposted\n40{NB}mph\nor more", color=c, ha=ha, va="top",
                fontproperties=font("sans", 14 * k), linespacing=1.25)
    ax.set_xlim(-1.05, 2.35); ax.set_ylim(0, 100)
    ax.set_yticks([])
    ax.set_xticks([x for _, x, _ in cols])
    ax.set_xticklabels([lab for _, _, lab in cols])
    ax.tick_params(colors=INK, labelsize=16 * k, length=0, pad=10)
    pg.save(OUT / name)


# ---------------------------------------------------------------- og image
def og_image(name):
    fig = plt.figure(figsize=(8, 4.2), dpi=DPI, facecolor=BG)
    text_block(fig, 0.05, 0.86, "When daylight\nsaving time ends,\n~7x as many\npedestrians are\nkilled between\n5 and 6pm.",
               font("serif", 25), INK, linespacing=1.15)
    fig.text(0.05, 0.06, WATERMARK, fontsize=11, color=GREY, va="bottom")
    ax = fig.add_axes([0.56, 0.14, 0.40, 0.76])
    draw_heatmap(ax, 0.7)
    ax.set_yticks([0, 12, 24]); ax.set_yticklabels(["Midnight", "Noon", "Midnight"])
    ax.set_xticks([0, (182 - 1) / 7]); ax.set_xticklabels(["Jan", "Jul"])
    fig.savefig(OUT / name, facecolor=BG)
    plt.close(fig)


CHARTS = [("sunset-heatmap", heatmap), ("clock-changes", clock), ("dst-5pm", dst), ("after-dark-vs-daylight", dark), ("speed-limits", speed)]

if __name__ == "__main__":
    setup_font()
    plt.rcParams["text.parse_math"] = False
    OUT.mkdir(exist_ok=True)
    for name, fn in CHARTS:
        fn("blog", f"{name}.png")
        if "--social" in sys.argv:
            fn("social", f"social-{name}-4x5.png")
    og_image("og-image.png")
    print("wrote", sorted(q.name for q in OUT.glob("*.png")))
