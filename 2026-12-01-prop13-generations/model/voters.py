"""California voters by age, CPS November Voting and Registration Supplement, Table 4c
(by age, for states), 2012-2024. Numbers in thousands; MOEs (90%) published for rates only."""
import glob, re, warnings
import pandas as pd
warnings.simplefilter("ignore")
YEAR = {"568": 2012, "577": 2014, "580": 2016, "583": 2018, "585": 2020, "586": 2022, "587": 2024}
STATES = ["CALIFORNIA", "COLORADO", "MASSACHUSETTS", "NEW JERSEY", "NEW YORK", "OREGON", "WASHINGTON", "UNITED STATES"]
AGE = {"18 to 24 years": "18 to 24", "25 to 34 years": "25 to 34", "35 to 44 years": "35 to 44",
       "45 to 64 years": "45 to 64", "65 years and over": "65+"}
rows = []
for f in sorted(glob.glob("raw/cps/*")):
    rel = f.split("/")[-1][:3]
    if rel not in YEAR:
        continue
    d = pd.read_excel(f, header=None)
    d[0] = d[0].ffill().astype(str).str.strip().str.upper().replace({"US": "UNITED STATES"})
    for _, r in d.iterrows():
        if r[0] in STATES and isinstance(r[1], str) and r[1].strip() != "Age":
            try:
                rows.append(dict(year=YEAR[rel], state=r[0].title(), age=AGE.get(r[1].strip(), r[1].strip()), pop=float(r[2]),
                                 citizens=float(r[3]), voted=float(r[9]), turnout_pct=float(r[10]),
                                 turnout_moe90=float(r[11])))
            except (ValueError, TypeError):
                pass
t = pd.DataFrame(rows)
t.to_csv("data/cps_voting_by_age.csv", index=False)
tot = t[t.age == "Total"].set_index(["year", "state"])
a = t[t.age != "Total"].join(tot[["pop", "voted"]], on=["year", "state"], rsuffix="_all")
a["share_adults"] = a["pop"] / a["pop_all"] * 100
a["share_voters"] = a["voted"] / a["voted_all"] * 100
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 20)
ca = a[a.state == "California"]
print(ca.pivot(index="year", columns="age", values="share_voters").round(1), "\n(share of CA voters)")
print(ca.pivot(index="year", columns="age", values="share_adults").round(1), "\n(share of CA adults 18+)")
print(ca.pivot(index="year", columns="age", values="turnout_pct").round(1), "\n(turnout, % of all adults)")
print(ca.pivot(index="year", columns="age", values="turnout_moe90").max().round(1).to_dict(), "max MOE")
o = a[a.age == "65+"].pivot(index="year", columns="state", values="share_voters").round(1)
print(o, "\n(65+ share of voters, by state)")
a.to_csv("data/cps_voter_shares.csv", index=False)
