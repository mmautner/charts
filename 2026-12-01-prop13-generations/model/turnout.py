"""Share of California citizens 18+ who reported voting, by age, November 2022 and 2024.
Rates and 90% margins of error: Census CPS Voting and Registration Supplement, Table 4c (raw/cps/586_*, 587_*).
Unweighted sample counts, and a check that the rates reproduce, from the public microdata:
  https://www2.census.gov/programs-surveys/cps/datasets/<year>/supp/nov<yy>pub.csv  -> raw/cps/"""
import warnings; warnings.simplefilter("ignore")
import pandas as pd
AGES = ["18-24", "25-34", "35-44", "45-64", "65+"]
rows = []
for y, f in [(2022, "586_vote04c_2022.xlsx"), (2024, "587_vote04c_2024.xlsx")]:
    d = pd.read_excel("raw/cps/" + f, header=None)
    d = d[(d[0].astype(str).str.strip().str.upper() == "CALIFORNIA") & (d[1].astype(str).str.strip() != "Total")]
    m = pd.read_csv(f"raw/cps/nov{y % 100}pub.csv"); m.columns = m.columns.str.upper()
    m = m[(m.GESTFIPS == 6) & (m.PRTAGE >= 18) & (m.PRPERTYP == 2) & m.PRCITSHP.between(1, 4)]
    m["age"] = pd.cut(m.PRTAGE, [17, 24, 34, 44, 64, 99], labels=AGES)
    for a, (_, r) in zip(AGES, d.iterrows()):
        s = m[m.age == a]
        check = s.PWSSWGT[s.PES1 == 1].sum() / s.PWSSWGT.sum() * 100
        assert abs(check - float(r[12])) < 0.1, (y, a, check, r[12])
        rows.append(dict(year=y, age=a, turnout_pct=float(r[12]), moe90=float(r[13]), se=float(r[13]) / 1.645, n=len(s)))
t = pd.DataFrame(rows); t.to_csv("data/turnout_by_age.csv", index=False); print(t)
