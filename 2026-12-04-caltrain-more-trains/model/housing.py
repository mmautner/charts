"""Homes completed near each station since the 2019 count -> data/housing.csv, data/housing_projects.csv
usage (from the post folder): python -I model/housing.py

Source: HCD Annual Progress Reports, Table A2 (cities report every certificate of occupancy, with coordinates).
Counted: homes whose certificate (or final) is dated after the 2019 count ended (Feb. 19, 2019), within 1 mile and
half a mile of the station. Cities sometimes report a building again in a later year, so a row with the same city, parcel,
date and number of homes as a row from an earlier report year is dropped. Stock: ACS B25001, same tracts as the WFH catchment."""
import json, math, re
from pathlib import Path
import numpy as np, pandas as pd

POST = Path(__file__).resolve().parent.parent
RAW = POST / "inputs" / "raw"
d = pd.read_csv(RAW / "hcd" / "tablea2.csv", dtype=str, low_memory=False)
d = d[d.CNTY_NAME.str.upper().isin(["SAN MATEO", "SANTA CLARA", "SAN FRANCISCO"])].copy()
co = [c for c in d if c.startswith("CO_") and c != "CO_ISSUE_DT1"]
for c in co + ["LATITUDE", "LONGITUDE", "YEAR"]:
    d[c] = pd.to_numeric(d[c], errors="coerce")
d["homes"] = d[co].sum(axis=1)
d["date"] = pd.to_datetime(d.CO_ISSUE_DT1, errors="coerce")
d = d[(d.homes > 0) & (d.date > "2019-02-19")].sort_values("YEAR")
d["apn"] = d.APN.fillna("").map(lambda s: re.sub(r"\D", "", s).lstrip("0"))
before = d.homes.sum()
first = d.groupby(["JURIS_NAME", "apn", "date", "homes"]).YEAR.transform("min")
d = d[(d.YEAR == first) | (d.apn == "")]
print(f"dropped {before - d.homes.sum():.0f} of {before:.0f} homes as repeat reports; dates run to {d.date.max().date()}")


def miles(a, b, c, e):
    a, b, c, e = map(np.radians, (a, b, c, e))
    h = np.sin((c - a) / 2) ** 2 + np.cos(a) * np.cos(c) * np.sin((e - b) / 2) ** 2
    return 3958.76 * 2 * np.arcsin(np.sqrt(h))


stock = {}
for y in (2019, 2024):
    r = json.load(open(RAW / "acs" / f"B25001_{y}.json"))
    stock[y] = {"".join(x[2:]): (float(x[0]), float(x[1])) for x in r[1:]}
tr = pd.read_csv(POST / "data" / "catchment_tracts.csv", dtype=str)
rows, proj = [], []
for s in pd.read_csv(POST / "data" / "ridership.csv").itertuples():
    m = miles(s.lat, s.lon, d.LATITUDE, d.LONGITUDE)
    r = dict(station=s.station, homes_1mi=int(d.homes[m <= 1].sum()), homes_halfmi=int(d.homes[m <= 0.5].sum()))
    for y in (2019, 2024):
        ids = tr[(tr.station == s.station) & (tr.acs == f"{y-4}-{y}")].tract
        v = [stock[y][i] for i in ids]
        r[f"acs_homes_{y}"] = int(sum(a for a, _ in v))
        r[f"acs_homes_se_{y}"] = round(math.sqrt(sum(b * b for _, b in v)) / 1.645)
    r["homes_growth"] = round(r["homes_1mi"] / r["acs_homes_2019"], 4)
    rows.append(r)
    q = d[(m <= 1) & (d.homes >= 25)].assign(station=s.station, miles=m.round(2))
    proj.append(q[["station", "miles", "JURIS_NAME", "STREET_ADDRESS", "PROJECT_NAME", "date", "homes"]])
pd.DataFrame(rows).to_csv(POST / "data" / "housing.csv", index=False)
p = pd.concat(proj).sort_values(["station", "date"])
p.columns = ["station", "miles", "city", "address", "project", "completed", "homes"]
p.to_csv(POST / "data" / "housing_projects.csv", index=False)
print(pd.DataFrame(rows).to_string())
