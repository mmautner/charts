"""Regressions behind the scatter charts -> data/stations.csv (chart input), data/regressions.csv
usage (from the post folder): python -I model/fit.py
Ordinary least squares, every station counts once. Each fit is repeated without the places that could drive it."""
from pathlib import Path
import numpy as np, pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data"
d = pd.read_csv(DATA / "ridership.csv").merge(pd.read_csv(DATA / "catchments.csv"), on="station").merge(pd.read_csv(DATA / "housing.csv"), on="station")
d["trains_growth"] = d.trains_2026 / d.trains_2019 - 1
d["kept_fy2024"] = d.riders_fy2024 / d.riders_2019             # before electric service
d["growth_24_26"] = d.riders_fy2026 / d.riders_fy2024 - 1       # across electric service
d["trains_19_24"] = d.trains_2024 / d.trains_2019 - 1
d["trains_24_26"] = d.trains_electric_plan / d.trains_2024 - 1
d["homes_halfmi_k"] = d.homes_halfmi / 1000
d["log_trains"], d["log_retained"] = np.log(1 + d.trains_growth), np.log(d.retained)


d.round(5).to_csv(DATA / "stations.csv", index=False)

SOUTH = ["Capitol", "Blossom Hill", "Morgan Hill", "San Martin", "Gilroy"]   # diesel, 8 peak trains a day
DROP = {"all stations": [], "without San Francisco": ["San Francisco"],
        "without South San Francisco": ["South San Francisco"], "without Tamien": ["Tamien"],
        "without Tamien and South San Francisco": ["Tamien", "South San Francisco"],
        "electric main line only (no Tamien, College Park, or south of it)": ["Tamien", "College Park"] + SOUTH,
        "electric main line without San Francisco and South San Francisco":
            ["Tamien", "College Park", "San Francisco", "South San Francisco"] + SOUTH}
XS = {"change in WFH share, 1 mile": ["dwfh"], "change in WFH share, 0.75 mile": ["dwfh_r075"],
      "change in WFH share, 1.5 miles": ["dwfh_r15"], "growth in weekday trains": ["trains_growth"],
      "residents' 2019 jobs in downtown San Francisco": ["downtown_share_2019"],
      "residents' 2019 jobs in office-industry tracts": ["office_dest_2019"],
      "office-industry share of 2019 jobs near station": ["office_jobs_share_2019"],
      "share of 2019 morning activity that is boarding": ["am_on_share"],
      "homes completed within 1 mile, share of 2015-19 homes": ["homes_growth"],
      "homes completed within half a mile (thousands)": ["homes_halfmi_k"],
      "growth in trains + homes completed within 1 mile": ["trains_growth", "homes_growth"],
      "growth in trains + homes within half a mile (thousands)": ["trains_growth", "homes_halfmi_k"],
      "WFH change + growth in trains": ["dwfh", "trains_growth"]}
rows = []
for sample, drop in DROP.items():
    q = d[~d.station.isin(drop)]
    for x, cols in XS.items():
        for yn in ("retained", "log_retained"):
            y, X = q[yn].values, np.column_stack([np.ones(len(q)), q[cols].values])
            b = np.linalg.lstsq(X, y, rcond=None)[0]
            e = y - X @ b
            se = np.sqrt(np.diag((e @ e) / (len(y) - X.shape[1]) * np.linalg.inv(X.T @ X)))
            rows.append(dict(sample=sample, n=len(q), y=yn, x=x, r2=1 - (e @ e) / ((y - y.mean()) ** 2).sum(),
                             intercept=b[0], slope=b[1], slope_se=se[1],
                             slope2=b[2] if len(b) > 2 else np.nan, slope2_se=se[2] if len(b) > 2 else np.nan))
r = pd.DataFrame(rows).round(4)
r.to_csv(DATA / "regressions.csv", index=False)

# The same question in 2 steps, electric main line only: 2019 to FY2024 (diesel), and FY2024 to FY2026 (electric service began Sept. 21, 2024)
m = d[~d.station.isin(DROP["electric main line only (no Tamien, College Park, or south of it)"])]
steps = []
for sample, drop in {"electric main line": [], "without San Francisco": ["San Francisco"], "without South San Francisco": ["South San Francisco"]}.items():
    q = m[~m.station.isin(drop)]
    for yn, xs in {"kept_fy2024": ["trains_19_24", "dwfh", "homes_growth"], "growth_24_26": ["trains_24_26", "dwfh", "homes_growth", "homes_halfmi_k"]}.items():
        for x in xs:
            X, y = np.column_stack([np.ones(len(q)), q[x]]), q[yn].values
            b = np.linalg.lstsq(X, y, rcond=None)[0]; e = y - X @ b
            se = np.sqrt(np.diag((e @ e) / (len(y) - 2) * np.linalg.inv(X.T @ X)))
            steps.append(dict(sample=sample, n=len(q), y=yn, x=x, r2=1 - (e @ e) / ((y - y.mean()) ** 2).sum(), intercept=b[0], slope=b[1], slope_se=se[1]))
steps = pd.DataFrame(steps).round(4)
steps.to_csv(DATA / "regressions_steps.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 70)
print(r[r.y == "retained"].pivot(index="x", columns="sample", values="r2").round(2).T.reset_index(drop=True).T.to_string())
print(r[(r.y == "retained") & r.x.str.contains("homes") & r["sample"].isin(["all stations", "without South San Francisco", "without San Francisco"])].drop(columns="y").to_string())
print(steps.to_string())
print(m.sort_values("kept_fy2024")[["station", "kept_fy2024", "trains_19_24", "growth_24_26", "trains_24_26", "homes_1mi", "homes_halfmi", "homes_growth"]].round(2).to_string())
print("all stations, FY2024 share of 2019:", round(d.riders_fy2024.sum() / d.riders_2019.sum(), 3))
