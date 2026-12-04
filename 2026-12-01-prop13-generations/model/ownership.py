"""Homeownership rate by householder age (ACS 1-year B25007), CA vs comparison states and US.
MOE for the ratio uses the ACS proportion formula; 90% MOEs as published."""
import json, glob, re
from pathlib import Path
import numpy as np, pandas as pd
rows = []
for f in sorted(glob.glob("raw/b25007/*.json")):
    y = int(re.search(r"(\d{4})", Path(f).name).group(1))
    d = json.load(open(f)); df = pd.DataFrame(d[1:], columns=d[0]); df = df.loc[:, ~df.columns.duplicated()]
    for _, r in df.iterrows():
        for lab, o, rn in [("25-34", "004", "014"), ("35-44", "005", "015")]:
            O, Rn = float(r[f"B25007_{o}E"]), float(r[f"B25007_{rn}E"])
            mO, mR = float(r[f"B25007_{o}M"]), float(r[f"B25007_{rn}M"])
            T = O + Rn; p = O / T; mT = np.hypot(mO, mR)
            v = mO**2 - p**2 * mT**2          # ACS proportion formula; use ratio formula if negative
            moe = np.sqrt(v if v > 0 else mO**2 + p**2 * mT**2) / T
            rows.append(dict(year=y, place=r["NAME"], age=lab, own=p, moe90=moe, households=T))
t = pd.DataFrame(rows)
t.to_csv("data/ownership_by_age.csv", index=False)
for a in ["25-34", "35-44"]:
    p = t[t.age == a].pivot(index="year", columns="place", values="own").mul(100).round(1)
    print(f"\n== Homeownership rate, householders {a} =="); print(p.to_string())
print("\nmax MOE (pts):", (t.moe90.max()*100).round(2))
