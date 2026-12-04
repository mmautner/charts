"""Californians under 18 vs 65+, July 1 of each year, 1970-2070, from the California Department of Finance.

Estimates by single year of age (raw/dof/, from dof.ca.gov/forecasting/demographics/estimates/,
"Race / Ethnic Population with Age and Sex Detail" and "Annual Intercensal Population Estimates"):
  age_1970_1989.txt    1970-1989   California.txt
  age_1990_1999.xlsx   1990-1999   California.xlsx (revised May 2009)
  age_2000_2010.xlsx   2000-2009   Intercensal_2000-2010_Total_Age-Race.xlsx
  age_2010_2020.xlsx   2010-2019   Intercensal_Excel_California.xlsx (January 2025)
2020-2070: P2B_County_Age.xlsx, P-2B, 2024 baseline, summed over the 58 counties; 2025 on are projections.
Check: 2000 and 2010 census counts (SF1 table P12, raw/census/). No sampling error."""
import json, warnings; warnings.simplefilter("ignore")
import openpyxl
import pandas as pd

R = "raw/dof/"
rows = []


def add(year, age, n, source):
    rows.append(dict(year=int(year), under18=n[age < 18].sum(), age65plus=n[age >= 65].sum(), total=n.sum(),
                     source=source))


def sheet(path, name):
    ws = openpyxl.load_workbook(R + path, read_only=True)[name]
    it = ws.iter_rows(values_only=True, max_col=18)
    head = next(it)
    return pd.DataFrame([r for r in it if r[0] is not None], columns=[str(h) for h in head])


# 1970-1989: area, (blank), year, sex, age, total, then race groups
a = pd.read_csv(R + "age_1970_1989.txt", sep="\t", header=None)
for y, d in a.groupby(2):
    add(y, d[4], d[5], "DOF estimate")

# 1990-1999: two header rows; eight race/ethnic columns that add to the total
b = pd.read_excel(R + "age_1990_1999.xlsx", header=None, skiprows=2)
b = b[b[0] == "California"]
assert set(b[2]) == {"Female", "Male"}
for y, d in b.groupby(1):
    add(y, d[3].astype(int), d.loc[:, 4:11].astype(float).sum(axis=1), "DOF estimate")

# 2000-2009: counties by race by age
c = sheet("age_2000_2010.xlsx", "Total")
c = c[c.CountyName != "California"]
assert c.CountyName.nunique() == 58 and not c.duplicated(["CountyName", "RaceCode", "Age"]).any()
assert not c.RaceName.str.contains("Total|All").any()
for y in range(2000, 2010):
    add(y, c.Age.astype(int), c[f"{y}-07-01 00:00:00"].astype(float), "DOF estimate")

# 2010-2019: state by sex by race by age
e = sheet("age_2010_2020.xlsx", "California-State")
e = e[e.FIPS == 6000]
assert set(e.Sex) == {"FEMALE", "MALE"} and not e.duplicated(["Sex", "Race/ethnicity recode", "Age (0-100+)"]).any()
for y in range(2010, 2020):
    add(y, e["Age (0-100+)"].astype(int), e[f"July 1, {y}"].astype(float), "DOF estimate")

# 2020-2070
d = pd.read_excel(R + "P2B_County_Age.xlsx", "Data", header=1)
d = d[d["Sex"] == "ALL SEXES"].copy()
d["age"] = pd.to_numeric(d["Age"], errors="coerce")
d = d[d.age.notna()]
for y in [c for c in d.columns if str(c).isdigit()]:
    add(y, d.age, d[y], "DOF projection" if int(y) >= 2025 else "DOF estimate")

# prose numbers for the post's close: school-age children, working-age adults, 85 and older (P-2B only)
ages = pd.DataFrame([dict(year=int(y), age5_17=d.loc[d.age.between(5, 17), y].sum(),
                          age18_64=d.loc[d.age.between(18, 64), y].sum(), age65plus=d.loc[d.age >= 65, y].sum(),
                          age85plus=d.loc[d.age >= 85, y].sum()) for y in d.columns if str(y).isdigit()])
ages.round(0).to_csv("data/dof_ages_2020_2070.csv", index=False)
print(ages[ages.year.isin([2024, 2040])].to_string(index=False))

out = pd.DataFrame(rows).sort_values("year")
assert list(out.year) == list(range(1970, 2071))
out.round(0).to_csv("data/dof_under18_65plus.csv", index=False)


def census(path):
    d = json.load(open(path)); v = dict(zip(d[0], d[1]))
    c = lambda i: int(v[f"P012{i:03d}"])
    return (sum(c(i) for i in [3, 4, 5, 6, 27, 28, 29, 30]),
            sum(c(i) for i in list(range(20, 26)) + list(range(44, 50))), c(1))


t = out.set_index("year")
print((t[["under18", "age65plus", "total"]] / 1e6).round(2).to_string())
for y, p in [(2000, "sf1_2000_p012"), (2010, "sf1_2010_p12")]:
    print(y, "July estimate / April census:", [round(g / h, 4) for g, h in zip(
        t.loc[y, ["under18", "age65plus", "total"]], census(f"raw/census/{p}.json"))])
print("largest year-to-year change, %:", (t[["under18", "age65plus"]].pct_change() * 100).round(1).abs().max().to_dict())
print("adults 18-64 per person 65+:", ((t.total - t.under18 - t.age65plus) / t.age65plus).loc[[1978, 2024, 2040]]
      .round(2).to_dict())
print("under-18 peak:", t.under18.idxmax(), "| first year 65+ > under 18:", t.index[t.age65plus > t.under18].min())
