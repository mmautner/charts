"""Headline numbers and robustness checks, from data/ only. usage: python -I model/findings.py"""
from pathlib import Path
import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data"
ly = pd.read_csv(DATA / "light_by_year.csv")
cc = pd.read_csv(DATA / "clock_change.csv")
rows = []
for g, s in ly.groupby("group"):
    t = s.pivot(index="year", columns="light", values="deaths").fillna(0)
    rise = t.loc[2024].sum() - t.loc[2010].sum()
    rows.append((g, "deaths 2010", t.loc[2010].sum())); rows.append((g, "deaths 2024", t.loc[2024].sum()))
    for l in ("dark", "daylight"):
        rows.append((g, f"{l} 2010", t.loc[2010, l])); rows.append((g, f"{l} 2024", t.loc[2024, l]))
        rows.append((g, f"{l} change 2010-24 %", 100 * (t.loc[2024, l] / t.loc[2010, l] - 1)))
    rows.append((g, "share of 2010-24 rise after dark %", 100 * (t.loc[2024, "dark"] - t.loc[2010, "dark"]) / rise))
    rows.append((g, "dark share 2010 %", 100 * t.loc[2010, "dark"] / t.loc[2010].sum()))
    rows.append((g, "dark share 2024 %", 100 * t.loc[2024, "dark"] / t.loc[2024].sum()))
for (g, ev), s in cc.groupby(["group", "event"]):
    per = s.groupby(["week", "band"]).deaths.sum().unstack() / s.days.iloc[0]
    for b in per.columns:
        rows.append((g, f"{ev}: {b} per day, week before", per.loc[-1, b]))
        rows.append((g, f"{ev}: {b} per day, week after", per.loc[0, b]))
        rows.append((g, f"{ev}: {b} per day, weeks 2-4 after", per.loc[1:3, b].mean()))
        rows.append((g, f"{ev}: {b} per day, weeks 2-4 before", per.loc[-4:-2, b].mean()))
    tot = s.groupby("week").deaths.sum() / s.days.iloc[0]
    rows.append((g, f"{ev}: all hours per day, 3 weeks before", tot.loc[-3:-1].mean()))
    rows.append((g, f"{ev}: all hours per day, 3 weeks after", tot.loc[0:2].mean()))
    # spring-morning check: in the first week after, are the extra morning deaths in the dark?
    m = s[s.band == "morning 5-8am"].groupby(["week", "light"]).deaths.sum().unstack().fillna(0)
    for w in (-1, 0, 1):
        for l in ("dark", "daylight", "dawn or dusk"):
            rows.append((g, f"{ev}: morning deaths (15 yrs total), week {w:+d}, {l}", m.loc[w].get(l, 0)))
asun = pd.read_csv(DATA / "after_sunset.csv")
for g, s in asun.groupby("group"):
    rows.append((g, "share of deaths in the 3 hours after sunset %", 100 * s[s.hours_after_sunset < 3].deaths.sum() / s.deaths.sum()))
pop = pd.read_csv(DATA / "population.csv")
m = ly.merge(pop, on=["year", "group"]); m["per_million"] = m.deaths / m.population * 1e6
for g, s in m.groupby("group"):
    r = s.pivot(index="year", columns="light", values="per_million")
    for l in ("dark", "daylight"):
        rows.append((g, f"{l} per million residents 2010", r.loc[2010, l]))
        rows.append((g, f"{l} per million residents 2024", r.loc[2024, l]))
        rows.append((g, f"{l} per million residents change 2010-24 %", 100 * (r.loc[2024, l] / r.loc[2010, l] - 1)))
ch = pd.read_csv(DATA / "clock_hourly.csv")
for (g, ev), s in ch.groupby(["group", "event"]):
    h = 17 if ev == "fall back" else 6
    v = s[s.hour == h].set_index("week").deaths_per_day
    rows.append((g, f"{ev}: deaths per day {h}:00-{h + 1}:00, week before", v[-1]))
    rows.append((g, f"{ev}: deaths per day {h}:00-{h + 1}:00, week after", v[0]))
    rows.append((g, f"{ev}: deaths per day {h}:00-{h + 1}:00, ratio", v[0] / v[-1]))
sl = pd.read_csv(DATA / "speed_limit.csv")
for (g, l), x in sl[sl.light.isin(["dark", "daylight"]) & (sl.speed_limit != "unknown")].groupby(["group", "light"]):
    x = x.set_index("speed_limit").deaths
    rows.append((g, f"{l}: share on roads posted 40 mph or more %",
                 100 * x[["40-45 mph", "50-55 mph", "60 mph or more"]].sum() / x.sum()))
    rows.append((g, f"{l}: share on roads posted 25 mph or less %", 100 * x["25 mph or less"] / x.sum()))
out = pd.DataFrame(rows, columns=["group", "measure", "value"])
out.to_csv(DATA / "findings.csv", index=False, float_format="%.2f")
pd.set_option("display.width", 200); pd.set_option("display.max_rows", 500)
print(out.pivot(index="measure", columns="group", values="value").round(2).to_string())
