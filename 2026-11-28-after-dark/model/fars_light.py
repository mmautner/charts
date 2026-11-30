"""Deaths of people on foot by light, hour, week, and clock change, from the FARS national files.

usage (from the post folder): python -I model/fars_light.py RAW_FARS_DIR data
RAW_FARS_DIR holds FARS2010.zip ... FARS2024.zip (see inputs/fetch.sh).

Writes aggregate CSVs only (no person-level rows) to data/:
  light_by_year.csv       year x light x place group
  heatmap.csv             hour x week-of-year, 2015-2024, deaths and calendar days
  sunset.csv              day of year: average clock time of sunset at the places these deaths happened, 2015-2024
  clock_change.csv        weeks around each clock change x hour band x light x place group
  clock_hourly.csv        deaths by hour, the week before and the week after each clock change, x place group
  clock_sun.csv           average sunrise and sunset (clock time) in those weeks
  after_sunset.csv        deaths by hours after sunset at the crash's place and date, 2015-2024
  speed_limit.csv         deaths by posted speed limit where the striking vehicle was, by light, 2015-2024
"""
import sys
import zipfile
import datetime as dt
from pathlib import Path

import numpy as np
import pandas as pd

RAW, DATA = Path(sys.argv[1]), Path(sys.argv[2])
YEARS = range(2010, 2025)
HEAT_YEARS = range(2015, 2025)
BIG3 = {6: "California", 12: "Florida", 48: "Texas"}

# Standard-time UTC offset by state FIPS (majority of population for split states), and states without DST.
TZ = {**{s: -5 for s in (9, 10, 11, 12, 13, 18, 21, 23, 24, 25, 26, 33, 34, 36, 37, 39, 42, 44, 45, 50, 51, 54)},
      **{s: -6 for s in (1, 5, 17, 19, 20, 22, 27, 28, 29, 31, 38, 40, 46, 47, 48, 55)},
      **{s: -7 for s in (4, 8, 16, 30, 35, 49, 56)},
      **{s: -8 for s in (6, 32, 41, 53)}, 2: -9, 15: -10}
NO_DST = {4, 15}


def read(z, name, cols):
    member = next(f for f in z.namelist() if f.lower().endswith("/" + name) or f.lower() == name)
    with z.open(member) as f:
        df = pd.read_csv(f, encoding="latin1", low_memory=False, usecols=lambda c: clean(c) in cols)
    return df.rename(columns=clean)


def clean(c):
    """Column name without a byte-order mark (some years' files start with one), upper-cased."""
    return c.lstrip("﻿ï»¿").upper()


def clock_dates(y):
    mar1, nov1 = dt.date(y, 3, 1), dt.date(y, 11, 1)
    spring = mar1 + dt.timedelta(days=(6 - mar1.weekday()) % 7 + 7)   # second Sunday in March
    fall = nov1 + dt.timedelta(days=(6 - nov1.weekday()) % 7)         # first Sunday in November
    return spring, fall


def sun(lat, lon, state, date):
    """Clock-time sunrise and sunset (hours) for arrays of latitude, longitude, state FIPS and datetime64 dates.
    NOAA approximation, sun 0.833 degrees below the horizon; time zone by state; US daylight saving rules since 2007."""
    date = pd.DatetimeIndex(date)
    doy = date.dayofyear.values
    g = 2 * np.pi / 365 * (doy - 1)
    decl = (0.006918 - 0.399912 * np.cos(g) + 0.070257 * np.sin(g) - 0.006758 * np.cos(2 * g)
            + 0.000907 * np.sin(2 * g) - 0.002697 * np.cos(3 * g) + 0.00148 * np.sin(3 * g))
    eot = 229.18 * (0.000075 + 0.001868 * np.cos(g) - 0.032077 * np.sin(g)
                    - 0.014615 * np.cos(2 * g) - 0.040849 * np.sin(2 * g))
    phi = np.radians(lat)
    cosh = np.cos(np.radians(90.833)) / (np.cos(phi) * np.cos(decl)) - np.tan(phi) * np.tan(decl)
    ha = np.degrees(np.arccos(np.clip(cosh, -1, 1)))
    st = pd.Series(state)
    off = st.map(TZ).values
    starts = {y: clock_dates(y) for y in set(date.year)}
    s0 = np.array([starts[y][0].timetuple().tm_yday for y in date.year])
    f0 = np.array([starts[y][1].timetuple().tm_yday for y in date.year])
    dst = (doy >= s0) & (doy < f0) & ~st.isin(NO_DST).values
    noon = 12 - eot / 60 - (lon - 15 * off) / 15 + dst
    return noon - ha / 15, noon + ha / 15


def load():
    out = []
    for y in YEARS:
        z = zipfile.ZipFile(RAW / f"FARS{y}.zip")
        p = read(z, "person.csv", {"ST_CASE", "PER_TYP", "INJ_SEV", "STR_VEH"})
        a = read(z, "accident.csv", {"ST_CASE", "STATE", "MONTH", "DAY", "HOUR", "MINUTE", "LGT_COND",
                                     "LATITUDE", "LONGITUD"})
        v = read(z, "vehicle.csv", {"ST_CASE", "VEH_NO", "VSPD_LIM"}).rename(columns={"VEH_NO": "STR_VEH"})
        d = p[(p.PER_TYP == 5) & (p.INJ_SEV == 4)].merge(a, on="ST_CASE", how="left")
        if "STR_VEH" not in d:   # 2010 doesn't record which vehicle struck the pedestrian
            d["STR_VEH"] = np.nan
        d = d.merge(v, on=["ST_CASE", "STR_VEH"], how="left")
        d["YEAR"] = y
        out.append(d[["YEAR", "STATE", "MONTH", "DAY", "HOUR", "MINUTE", "LGT_COND", "LATITUDE", "LONGITUD",
                      "VSPD_LIM"]])
    d = pd.concat(out, ignore_index=True)
    d["date"] = pd.to_datetime(dict(year=d.YEAR, month=d.MONTH, day=d.DAY), errors="coerce")
    d["light"] = d.LGT_COND.map({1: "daylight", 2: "dark", 3: "dark", 6: "dark", 4: "dawn or dusk", 5: "dawn or dusk"})
    d["light"] = d.light.fillna("unknown")
    d.loc[~d.HOUR.between(0, 23), "HOUR"] = np.nan
    d.loc[~d.MINUTE.between(0, 59), "MINUTE"] = np.nan
    d["geo"] = d.LATITUDE.between(18, 72) & d.LONGITUD.between(-180, -60) & d.STATE.isin(TZ) & d.date.notna()
    return d


def groups(d):
    """(name, frame) for every place group each estimate is reported for."""
    return [("US", d), ("US without California, Texas and Florida", d[~d.STATE.isin(BIG3)])]


def band(h):
    if 5 <= h <= 7: return "morning 5-8am"
    if 17 <= h <= 19: return "evening 5-8pm"
    if 9 <= h <= 15: return "midday 9am-4pm"
    return "other hours"


def light_by_year(d):
    rows = [g.groupby(["YEAR", "light"]).size().rename("deaths").reset_index().assign(group=name)
            for name, g in groups(d)]
    return pd.concat(rows).rename(columns={"YEAR": "year"})


def heatmap(d):
    rows = []
    for name, g in groups(d):
        e = g[g.YEAR.isin(HEAT_YEARS) & g.HOUR.notna() & g.date.notna()]
        wk = ((e.date.dt.dayofyear - 1) // 7).clip(upper=51)
        c = e.groupby([wk.rename("week"), e.HOUR.astype(int).rename("hour")]).size().rename("deaths")
        c = c.reindex(pd.MultiIndex.from_product([range(52), range(24)], names=["week", "hour"]), fill_value=0)
        rows.append(c.reset_index().assign(group=name))
    days = pd.Series(0, index=range(52))
    for y in HEAT_YEARS:   # calendar days that fall in each week bin, summed over years
        n = 366 if y % 4 == 0 else 365
        days = days.add(pd.Series(((np.arange(n)) // 7).clip(max=51)).value_counts(), fill_value=0)
    out = pd.concat(rows)
    out["days"] = out.week.map(days).astype(int)
    out["deaths_per_day"] = out.deaths / out.days
    return out


def places(d, years):
    """Crash places (rounded to 0.5 degree) weighted by deaths: the population the sun times are averaged over."""
    e = d[d.YEAR.isin(years) & d.geo]
    return (e.assign(lat=(e.LATITUDE * 2).round() / 2, lon=(e.LONGITUD * 2).round() / 2)
             .groupby(["lat", "lon", "STATE"]).size().rename("w").reset_index())


def sun_on(loc, days):
    """Death-weighted average sunrise and sunset clock times for each date in `days`."""
    rise, sett = [], []
    for day in days:
        r, s = sun(loc.lat.values, loc.lon.values, loc.STATE.values, np.repeat(np.datetime64(day), len(loc)))
        rise.append(np.average(r, weights=loc.w)); sett.append(np.average(s, weights=loc.w))
    return np.array(rise), np.array(sett)


def sunset(d):
    loc = places(d, HEAT_YEARS)
    days = pd.date_range("2015-01-01", "2024-12-31")
    days = days[~((days.month == 2) & (days.day == 29))]
    rise, sett = sun_on(loc, days)
    s = pd.DataFrame({"doy": [(t.dayofyear - (1 if t.is_leap_year and t.month > 2 else 0)) for t in days],
                      "sunrise_hour": rise, "sunset_hour": sett})
    return s.groupby("doy").mean().reset_index().rename(columns={"doy": "day_of_year"})


def clock_change(d):
    rows = []
    for name, g in groups(d):
        for y in YEARS:
            spring, fall = clock_dates(y)
            gy = g[(g.YEAR == y) & g.HOUR.notna() & g.date.notna()]
            for ev, d0 in (("spring forward", spring), ("fall back", fall)):
                wk = np.floor((gy.date - pd.Timestamp(d0)).dt.days / 7)
                m = wk.between(-4, 3)
                c = (gy[m].assign(week=wk[m].astype(int), band=gy[m].HOUR.map(band))
                     .groupby(["week", "band", "light"]).size().rename("deaths").reset_index())
                rows.append(c.assign(group=name, event=ev, year=y))
    out = pd.concat(rows).groupby(["group", "event", "week", "band", "light"]).deaths.sum().reset_index()
    out["days"] = 7 * len(YEARS)
    return out


def clock_hourly(d):
    """Deaths by clock hour in the week before (week -1) and the week after (week 0) each clock change."""
    rows = []
    for name, g in groups(d):
        for y in YEARS:
            gy = g[(g.YEAR == y) & g.HOUR.notna() & g.date.notna()]
            for ev, d0 in zip(("spring forward", "fall back"), clock_dates(y)):
                wk = np.floor((gy.date - pd.Timestamp(d0)).dt.days / 7)
                e = gy[wk.isin([-1, 0])]
                c = e.groupby([wk[wk.isin([-1, 0])].astype(int).rename("week"), e.HOUR.astype(int).rename("hour")]).size()
                rows.append(c.rename("deaths").reset_index().assign(group=name, event=ev))
    out = pd.concat(rows).groupby(["group", "event", "week", "hour"]).deaths.sum()
    idx = pd.MultiIndex.from_product([out.index.levels[0], out.index.levels[1], [-1, 0], range(24)],
                                     names=["group", "event", "week", "hour"])
    out = out.reindex(idx, fill_value=0).reset_index()
    out["days"] = 7 * len(YEARS)
    out["deaths_per_day"] = out.deaths / out.days
    return out


def clock_sun(d):
    loc = places(d, YEARS)
    rows = []
    for y in YEARS:
        for ev, d0 in zip(("spring forward", "fall back"), clock_dates(y)):
            for w in (-1, 0):
                days = [d0 + dt.timedelta(days=7 * w + i) for i in range(7)]
                r, s = sun_on(loc, days)
                rows.append(dict(event=ev, week=w, year=y, sunrise_hour=r.mean(), sunset_hour=s.mean()))
    return pd.DataFrame(rows).groupby(["event", "week"])[["sunrise_hour", "sunset_hour"]].mean().reset_index()


def after_sunset(d):
    """Deaths by whole hours since sunset at the crash's own place and date (0 = the first hour after sunset)."""
    rows = []
    for name, g in groups(d):
        e = g[g.YEAR.isin(HEAT_YEARS) & g.geo & g.HOUR.notna() & g.MINUTE.notna()]
        _, s = sun(e.LATITUDE.values, e.LONGITUD.values, e.STATE.values, e.date.values)
        since = np.floor(((e.HOUR.values + e.MINUTE.values / 60) - s) % 24).astype(int)
        c = pd.Series(since).value_counts().reindex(range(24), fill_value=0)
        rows.append(pd.DataFrame({"group": name, "hours_after_sunset": range(24), "deaths": c.values}))
    return pd.concat(rows)


SPEED_BINS = [(0, 25, "25 mph or less"), (30, 35, "30-35 mph"), (40, 45, "40-45 mph"), (50, 55, "50-55 mph"),
              (60, 97, "60 mph or more")]


def speed_limit(d):
    """Deaths by the posted speed limit where the striking vehicle was (VSPD_LIM), 2015-2024.
    VSPD_LIM 0 (no statutory limit), 98 (not reported) and 99 (unknown) count as unknown."""
    rows = []
    for name, g in groups(d):
        e = g[g.YEAR.isin(HEAT_YEARS)]
        lim = e.VSPD_LIM
        cat = pd.Series("unknown", index=e.index)
        for lo, hi, lab in SPEED_BINS:
            cat[(lim >= max(lo, 1)) & (lim <= hi)] = lab
        c = e.groupby([e.light.rename("light"), cat.rename("speed_limit")]).size().rename("deaths").reset_index()
        rows.append(c.assign(group=name))
    return pd.concat(rows)


if __name__ == "__main__":
    DATA.mkdir(exist_ok=True)
    d = load()
    print("deaths per year:", d.groupby("YEAR").size().to_dict())
    light_by_year(d).to_csv(DATA / "light_by_year.csv", index=False)
    heatmap(d).to_csv(DATA / "heatmap.csv", index=False, float_format="%.4f")
    sunset(d).to_csv(DATA / "sunset.csv", index=False, float_format="%.3f")
    clock_change(d).to_csv(DATA / "clock_change.csv", index=False)
    clock_hourly(d).to_csv(DATA / "clock_hourly.csv", index=False, float_format="%.4f")
    clock_sun(d).to_csv(DATA / "clock_sun.csv", index=False, float_format="%.3f")
    after_sunset(d).to_csv(DATA / "after_sunset.csv", index=False)
    speed_limit(d).to_csv(DATA / "speed_limit.csv", index=False)
    print("wrote", sorted(p.name for p in DATA.glob("*.csv")))
