"""People killed in crashes involving a 16- or 17-year-old driver, by county population density, 2015-2019.
usage (from the post folder): python -I model/crashes.py raw data
FARS person and accident files. Everyone killed in the crash counts, not only the teen. Population 16-17 is half of the
Census Bureau's 14-17 estimate (vintage 2019). The same rate for drivers aged 25-64 is the comparison: it falls with
density too, for reasons (speeds, distances, emergency care) that have nothing to do with teens.
SEs treat crashes as Poisson counts: sqrt(sum of deaths squared)."""
import sys, zipfile
from pathlib import Path
import numpy as np
import pandas as pd
RAW, OUT = Path(sys.argv[1]), Path(sys.argv[2])
YEARS = range(2015, 2020)
BANDS = ["Under 100", "100-500", "500-2,000", "2,000-5,000", "5,000+"]
NYC = ["36005", "36047", "36061", "36081", "36085"]


def member(z, name): return z.open(next(m for m in z.namelist() if m.lower().split("/")[-1] == name))


np.seterr(invalid="ignore")                      # shares are blank where there were no deaths
C = []
for y in YEARS:
    with zipfile.ZipFile(RAW / f"fars/FARS{y}.zip") as z:
        a = pd.read_csv(member(z, "accident.csv"), encoding="latin-1", low_memory=False).rename(columns=str.upper)
        p = pd.read_csv(member(z, "person.csv"), encoding="latin-1", low_memory=False).rename(columns=str.upper)
    drv = p[p.PER_TYP == 1]; dead = p[p.INJ_SEV == 4]
    a["fips"] = a.STATE.astype(int).astype(str).str.zfill(2) + a.COUNTY.astype(int).astype(str).str.zfill(3)
    a["fips"] = a.fips.replace({"46113": "46102", "02270": "02158"})
    a["teen"] = a.ST_CASE.isin(drv[drv.AGE.isin([16, 17])].ST_CASE); a["adult"] = a.ST_CASE.isin(drv[drv.AGE.between(25, 64)].ST_CASE)
    td = drv[drv.AGE.isin([16, 17]) & (drv.INJ_SEV == 4)].groupby("ST_CASE").size()
    veh = drv[drv.AGE.isin([16, 17])][["ST_CASE", "VEH_NO"]].drop_duplicates()
    inveh = dead.merge(veh, on=["ST_CASE", "VEH_NO"]).query("PER_TYP in [1, 2, 9]").groupby("ST_CASE").size()
    a["teen_driver_deaths"] = a.ST_CASE.map(td).fillna(0); a["in_teen_vehicle"] = a.ST_CASE.map(inveh).fillna(0)
    C.append(a[["fips", "FATALS", "teen", "adult", "teen_driver_deaths", "in_teen_vehicle"]].assign(year=y))
C = pd.concat(C)

P = pd.concat(pd.read_csv(f, encoding="latin-1") for f in sorted((RAW / "county").glob("agesex-*.csv")))
P = P[P.YEAR.between(8, 12)]                      # July 2015 to July 2019
P["fips"] = P.STATE.astype(str).str.zfill(2) + P.COUNTY.astype(str).str.zfill(3)
P = P.assign(teens=P.AGE1417_TOT / 2, adults=P.AGE2544_TOT + P.AGE4564_TOT).groupby("fips")[["teens", "adults", "POPESTIMATE"]].sum()
g = pd.read_csv(RAW / "county/gazetteer.zip", sep="\t", dtype={"GEOID": str}); g.columns = g.columns.str.strip()
P["density"] = P.POPESTIMATE / 5 / g.set_index("GEOID").ALAND_SQMI
assert P.density.notna().all()
P["band"] = pd.cut(P.density, [0, 100, 500, 2000, 5000, 1e9], right=False, labels=BANDS).astype(str)
C["band"] = C.fips.map(P.band)
print("deaths in counties not matched:", C[C.band.isna()].FATALS.sum(), "of", C.FATALS.sum(), "| San Mateo County", P.loc["06081"].to_dict())

rows = []
def add(group, c, p):
    for who, pop in (("teen", "teens"), ("adult", "adults")):
        d = c[c[who]]; n = p[pop].sum()
        rows.append(dict(group=group, driver="16-17" if who == "teen" else "25-64", crashes=len(d), deaths=d.FATALS.sum(), person_years=n, rate=d.FATALS.sum() / n * 1e5,
                         se=np.sqrt((d.FATALS ** 2).sum()) / n * 1e5, share_teen_driver=d.teen_driver_deaths.sum() / d.FATALS.sum() if who == "teen" else np.nan,
                         share_others_outside=1 - d.in_teen_vehicle.sum() / d.FATALS.sum() if who == "teen" else np.nan))
add("US", C, P)
for b in BANDS: add(b, C[C.band == b], P[P.band == b])
add("5,000+ without New York City", C[(C.band == BANDS[4]) & ~C.fips.isin(NYC)], P[(P.band == BANDS[4]) & ~P.index.isin(NYC)])
add("San Mateo County", C[C.fips == "06081"], P.loc[["06081"]])
for b in BANDS: add(f"California, {b}", C[(C.band == b) & C.fips.str.startswith("06")], P[(P.band == b) & P.index.str.startswith("06")])
d = pd.DataFrame(rows); d["moe90"] = 1.645 * d.se; d.to_csv(OUT / "teen_driver_deaths.csv", index=False, float_format="%.4f")
print(d.round(3).to_string())
t = d.pivot(index="group", columns="driver", values="rate").loc[BANDS]
print((t / t.iloc[0]).round(3), "\nteen/adult", (t["16-17"] / t["25-64"]).round(3).to_dict())
print("teens in band", P.groupby("band").teens.sum() / P.teens.sum(), P.groupby("band").size())
