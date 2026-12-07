"""Fatal crashes and deaths by vehicle make, from the FARS national files, 2020-2024.

usage (from the post folder): python -I model/fars_makes.py RAW_FARS_DIR data
RAW_FARS_DIR holds FARS2020.zip ... FARS2024.zip (see inputs/fetch.sh).

Make is the VIN-decoded make (VPICMAKENAME). FARS's own coded make (MAKENAME) files Tesla under
"Other Domestic Manufacturers" and Ram under Dodge, so it can't separate them.

Only cars, SUVs, pickups and vans count (BODY_TYP 1-49): FARS's motorcycles (80-89), buses (50-59) and
medium/heavy trucks (60-79) are left out, so Honda, BMW and Suzuki motorcycles and Ram/Ford heavy trucks don't count
toward those makes, and motorcycle and semi makers (Harley-Davidson, Yamaha, Freightliner) drop out.

A crash counts once for a make if at least one vehicle in it is that make (crash-level, not vehicle-level).
Deaths are all deaths in those crashes (accident FATALS), including people outside that make's vehicle.

Writes:
  fars_makes.csv    year (2020..2024 and "all") x make: crashes, deaths, vehicles
  fars_tesla.csv    year x Tesla model (VIN-decoded): crashes, deaths, vehicles
  fars_totals.csv   year: all fatal crashes and deaths, and those with a car/SUV/pickup/van of known make
"""
import sys
import zipfile
from pathlib import Path

import pandas as pd

RAW, DATA = Path(sys.argv[1]), Path(sys.argv[2])
YEARS = range(2020, 2025)
NOT_A_MAKE = {"Unknown", "Not Reported", "Other", "Unknown Make", "Other Make"}


def clean(c):
    return c.lstrip("﻿ï»¿").upper()


def read(z, name, cols):
    member = next(f for f in z.namelist() if f.lower().endswith("/" + name) or f.lower() == name)
    with z.open(member) as f:
        df = pd.read_csv(f, encoding="latin1", low_memory=False, usecols=lambda c: clean(c) in cols)
    return df.rename(columns=clean)


def counts(veh, acc, key):
    """Crashes with at least one vehicle of each `key`, deaths in those crashes, and vehicles."""
    crash = veh.drop_duplicates(["YEAR", "ST_CASE", key]).merge(acc, on=["YEAR", "ST_CASE"])
    a = crash.groupby(["YEAR", key]).agg(crashes=("ST_CASE", "size"), deaths=("FATALS", "sum"))
    a["vehicles"] = veh.groupby(["YEAR", key]).size()
    a = a.reset_index()
    tot = a.groupby(key, as_index=False)[["crashes", "deaths", "vehicles"]].sum().assign(YEAR="all")
    return pd.concat([a, tot]).rename(columns={"YEAR": "year"})


veh, acc = [], []
for y in YEARS:
    with zipfile.ZipFile(RAW / f"FARS{y}.zip") as z:
        acc.append(read(z, "accident.csv", {"ST_CASE", "FATALS"}).assign(YEAR=y))
        veh.append(read(z, "vehicle.csv", {"ST_CASE", "VPICMAKENAME", "VPICMODELNAME", "BODY_TYP"}).assign(YEAR=y))
acc, veh = pd.concat(acc, ignore_index=True), pd.concat(veh, ignore_index=True)
veh["make"] = veh.VPICMAKENAME.fillna("Unknown").str.strip()
veh["model"] = veh.VPICMODELNAME.fillna("Unknown").str.strip()
veh = veh[veh.BODY_TYP.between(1, 49)]
known = veh[~veh.make.isin(NOT_A_MAKE)]

tot = acc.groupby("YEAR").agg(crashes=("ST_CASE", "size"), deaths=("FATALS", "sum"))
lk = known.drop_duplicates(["YEAR", "ST_CASE"]).merge(acc, on=["YEAR", "ST_CASE"]).groupby("YEAR")
tot["crashes_car_known_make"] = lk.size()
tot["deaths_car_known_make"] = lk.FATALS.sum()
tot["cars"] = veh.groupby("YEAR").size()
tot["cars_known_make"] = known.groupby("YEAR").size()
tot = tot.reset_index()
tot = pd.concat([tot, tot.drop(columns="YEAR").sum().to_frame().T.assign(YEAR="all")])
tot.rename(columns={"YEAR": "year"}).to_csv(DATA / "fars_totals.csv", index=False)

m = counts(known, acc, "make")
keep = m[(m.year == "all") & (m.crashes >= 5)].make
m[m.make.isin(keep)].sort_values(["year", "crashes"], ascending=[True, False]).to_csv(DATA / "fars_makes.csv", index=False)

t = counts(veh[veh.make == "Tesla"], acc, "model")
t.sort_values(["year", "model"]).to_csv(DATA / "fars_tesla.csv", index=False)

print(tot.to_string(index=False))
print(m[m.year == "all"].sort_values("vehicles", ascending=False).head(25).to_string(index=False))
print(m[(m.year == "all") & m.make.isin(["Tesla", "Porsche", "Ferrari", "Lamborghini", "Genesis", "MINI", "Smart", "Mercury", "Lincoln"])].to_string(index=False))
print(t.to_string(index=False))
