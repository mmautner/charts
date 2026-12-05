"""Midday against rush-hour trains on the 14 large commuter railroads, counted 2 ways -> data/midday.csv
usage (from the post folder): python -I model/midday.py      (run model/peers.py first)
1. Schedules: trains per hour from each railroad's published timetable (GTFS) on a typical Tuesday to Thursday
   (the most common number of trains, so not a holiday).
   A train counts in the period its midpoint falls in. Midday 10am-3pm; rush hour is the busier of 6-9am and 4-7pm.
2. NTD: trains in operation at midday over the larger of the AM and PM peaks, as each agency reports it, FY2022, 2024 and 2025."""
import csv, io, json, zipfile
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path
import numpy as np, pandas as pd

POST = Path(__file__).resolve().parent.parent
RAW = POST / "inputs" / "raw"
KEYS = ["00040CR", "10003CR", "20078CR", "20080CR", "20100CR", "30019CR", "30034CR", "30073CR", "40077CR", "50118CR", "80001CR", "80006CR", "90134CR", "90151CR"]


def rows(z, name):
    m = next((n for n in z.namelist() if n.split("/")[-1] == name), None)
    if m:                            # some feeds pad names and values with spaces
        for r in csv.DictReader(io.TextIOWrapper(z.open(m), "utf-8-sig")):
            yield {k.strip(): (v or "").strip() for k, v in r.items() if k}


def schedule(path, key):
    z = zipfile.ZipFile(path)
    rail = {r["route_id"] for r in rows(z, "routes.txt") if r["route_type"].strip() in ("2",) or r["route_type"].strip().startswith("10")}
    trips = {r["trip_id"]: r["service_id"] for r in rows(z, "trips.txt") if r["route_id"] in rail}
    d8 = lambda s: date(int(s[:4]), int(s[4:6]), int(s[6:8]))
    days = defaultdict(set)
    for r in rows(z, "calendar.txt"):
        a, b = d8(r["start_date"]), d8(r["end_date"])
        a, b = max(a, date(2026, 1, 1)), min(b, date(2027, 6, 30))
        while a <= b:
            if r[("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")[a.weekday()]] == "1": days[a].add(r["service_id"])
            a += timedelta(1)
    for r in rows(z, "calendar_dates.txt"):
        a = d8(r["date"])
        (days[a].add if r["exception_type"].strip() == "1" else days[a].discard)(r["service_id"])
    per = Counter(trips.values())
    n = {a: sum(per[s] for s in days[a]) for a in sorted(days) if a.weekday() in (1, 2, 3)}
    common = Counter(v for v in n.values() if v).most_common(1)[0][0]
    best = next(a for a in n if n[a] == common)
    on = {t for t, s in trips.items() if s in days[best]}
    lo, hi = {}, {}
    for r in rows(z, "stop_times.txt"):
        t = r["trip_id"]
        if t in on:
            v = (r["departure_time"] or r["arrival_time"]).strip()
            if v:
                h, m = map(int, v.split(":")[:2]); v = h + m / 60
                lo[t], hi[t] = min(lo.get(t, 99), v), max(hi.get(t, 0), v)
    mid = np.array([(lo[t] + hi[t]) / 2 for t in lo])
    ph = lambda a, b: ((mid >= a) & (mid < b)).sum() / (b - a)
    return dict(day=str(best), trains=len(mid), midday_per_hour=ph(10, 15), rush_per_hour=max(ph(6, 9), ph(16, 19)))


s = pd.read_json(io.StringIO(json.dumps(json.load(open(RAW / "ntd_annual" / "service_by_period_2022_2025.json")))), dtype=str)
s["key"], s["n"] = s._5_digit_ntd_id.str.zfill(5) + s["mode"], pd.to_numeric(s.trains_in_operation)
T = s.groupby(["key", "report_year", "time_period"]).n.sum().unstack()
peers = pd.read_csv(POST / "data" / "peers.csv")
now = peers[peers.date == peers.date.max()].set_index("key")
out = []
for k in KEYS:
    p = RAW / "gtfs" / "caltrain_gtfs_20261113.zip" if k == "90134CR" else RAW / "peer_gtfs" / f"{k}.zip"
    r = dict(key=k, system=now.system[k], kept=now.pct_of_2019[k], kept_june_2024=peers[(peers.key == k) & (peers.date == "2024-06-01")].pct_of_2019.iloc[0])
    r.update(schedule(p, k))
    r["midday_share"] = r["midday_per_hour"] / r["rush_per_hour"]
    for y in ("2022", "2024", "2025"):
        q = T.loc[(k, y)]
        r[f"ntd_{y}"] = q["Average Weekday - Midday"] / max(q["Average Weekday - AM Peak"], q["Average Weekday - PM Peak"])
    out.append(r)
d = pd.DataFrame(out).sort_values("midday_share")
d.round(3).to_csv(POST / "data" / "midday.csv", index=False)
pd.set_option("display.width", 220)
print(d.round(2).to_string(index=False))
rng = np.random.default_rng(0)
def fit(q, x, y="kept"):
    r = np.corrcoef(q[x], q[y])[0, 1]
    b = [np.corrcoef(*q.iloc[rng.integers(len(q), size=len(q))][[x, y]].values.T)[0, 1] for _ in range(3000)]
    return f"r {r:+.2f}  R2 {r*r:.2f}  90% range of r ({np.nanpercentile(b, 5):+.2f}, {np.nanpercentile(b, 95):+.2f})"
for name, drop in {"all 14": [], "without Caltrain": ["90134CR"], "without Sounder and VRE": ["00040CR", "30073CR"],
                   "without Caltrain, Sounder, VRE": ["90134CR", "00040CR", "30073CR"]}.items():
    q = d[~d.key.isin(drop)]
    print(f"{name:32s} n={len(q)} schedules: {fit(q, 'midday_share')} | NTD 2024: {fit(q, 'ntd_2024')}")
print("schedules against NTD 2025:", round(d.midday_share.corr(d.ntd_2025), 2), "| NTD 2024:", round(d.midday_share.corr(d.ntd_2024), 2))
