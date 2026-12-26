"""16- and 17-year-olds killed in traffic, by how they were traveling, 2015-2019, with their miles traveled in 2017.
usage (from the post folder): python -I model/deaths_by_mode.py raw data
FARS person files for deaths; 2017 NHTS trips for miles. SEs: deaths as Poisson counts; miles from the 98 jackknife replicates."""
import sys, zipfile
from pathlib import Path
import numpy as np
import pandas as pd
RAW, OUT = Path(sys.argv[1]), Path(sys.argv[2])

D = []
for y in range(2015, 2020):
    with zipfile.ZipFile(RAW / f"fars/FARS{y}.zip") as z:
        f = next(m for m in z.namelist() if m.lower().split("/")[-1] == "person.csv")
        p = pd.read_csv(z.open(f), encoding="latin-1", low_memory=False).rename(columns=str.upper)
    D.append(p[(p.INJ_SEV == 4) & p.AGE.isin([16, 17])][["PER_TYP", "BODY_TYP"]])
D = pd.concat(D, ignore_index=True)
inside = D.PER_TYP.isin([1, 2, 9])
D["mode"] = np.select([inside & D.BODY_TYP.between(1, 49), D.PER_TYP == 5, D.PER_TYP.isin([6, 7])], ["car", "walk", "bike"], "other")

z = zipfile.ZipFile(RAW / "2017.zip")
t = pd.read_csv(z.open("trippub.csv"), usecols=["HOUSEID", "PERSONID", "R_AGE", "TRPTRANS", "TRPMILES", "DRVR_FLG"])
t = t[t.R_AGE.isin([16, 17])].copy()
t["mode"] = t.TRPTRANS.map({1: "walk", 2: "bike", 3: "car", 4: "car", 5: "car", 6: "car"}).fillna("other")
t["miles"] = t.TRPMILES.clip(lower=0)
REP = ["WTPERFIN"] + [f"WTPERFIN{i}" for i in range(1, 99)]
w0 = pd.read_csv(z.open("perpub.csv"), usecols=["HOUSEID", "PERSONID", "WTPERFIN"])
need = set(t.HOUSEID)
with zipfile.ZipFile(RAW / "2017rep.zip") as zr, zr.open("perwgt.csv") as f:
    R = pd.concat(c[c.HOUSEID.isin(need)] for c in pd.read_csv(f, usecols=["HOUSEID", "PERSONID"] + REP[1:], chunksize=40000))
t = t.merge(w0, on=["HOUSEID", "PERSONID"]).merge(R, on=["HOUSEID", "PERSONID"], validate="m:1")

D["driver"] = (D["mode"] == "car") & (D.PER_TYP == 1); t["driver"] = (t["mode"] == "car") & (t.DRVR_FLG == 1)
rows = []
for name, ms in (("car, truck or SUV", ["car"]), ("driving a car, truck or SUV", "driver"), ("walking", ["walk"]), ("biking", ["bike"]), ("walking or biking", ["walk", "bike"]), ("other", ["other"])):
    pick = lambda x: x.driver if ms == "driver" else x["mode"].isin(ms)
    n = pick(D).sum(); q = t[pick(t)]
    v = (q[REP].to_numpy() * q.miles.to_numpy()[:, None]).sum(0) * 365 / 1e9
    se = np.sqrt(6 / 7 * ((v[1:] - v[0]) ** 2).sum()); r = n / 5 / v[0] / 10
    rows.append(dict(mode=name, deaths=n, n_trips=len(q), bn_miles_per_year=v[0], miles_se=se,
                     deaths_per_100m_miles=r, rate_se=r * np.sqrt(1 / n + (se / v[0]) ** 2)))
d = pd.DataFrame(rows); d["moe90"] = 1.645 * d.rate_se
d.to_csv(OUT / "teen_deaths_by_mode.csv", index=False, float_format="%.3f"); print(d.round(2).to_string(), "\nall deaths", len(D))
