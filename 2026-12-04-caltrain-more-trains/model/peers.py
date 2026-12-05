"""US commuter rail and subway trips, trailing 12 months as a share of 2019 -> data/peers.csv, data/peers_summary.csv
usage (from the post folder): python -I model/peers.py
Source: FTA National Transit Database monthly data. Every system with 4 million or more trips in 2019."""
import json
from pathlib import Path
import pandas as pd

POST = Path(__file__).resolve().parent.parent
# NTD lists agencies; these are the names riders use
NAMES = {"00040CR": "Sounder (Seattle)", "10003CR": "Boston commuter rail", "10003HR": "Boston subway", "20008HR": "New York City subway",
         "20075HR": "PATCO (Philadelphia and New Jersey)", "20078CR": "Metro-North (New York)", "20080CR": "NJ Transit trains",
         "20098HR": "PATH (New York and New Jersey)", "20099HR": "Staten Island Railway", "20100CR": "Long Island Rail Road",
         "30019CR": "SEPTA Regional Rail (Philadelphia)", "30019HR": "SEPTA subway (Philadelphia)", "30030HR": "Washington Metro",
         "30034CR": "MARC (Maryland)", "30034HR": "Baltimore subway", "30073CR": "Virginia Railway Express", "40022HR": "MARTA (Atlanta)",
         "40034HR": "Metrorail (Miami)", "40077CR": "Tri-Rail (South Florida)", "40094HR": "Tren Urbano (San Juan)",
         "50015HR": "Cleveland Red Line", "50066HR": "Chicago \u2018L\u2019", "50118CR": "Metra (Chicago)", "80001CR": "FrontRunner (Utah)",
         "80006CR": "Denver commuter rail", "90003HR": "BART", "90134CR": "Caltrain", "90151CR": "Metrolink (Los Angeles)",
         "90154HR": "Los Angeles subway"}
d = pd.DataFrame(json.load(open(POST / "inputs" / "raw" / "ntd_us_rail.json")))
d["date"], d["upt"], d["key"] = pd.to_datetime(d.date), pd.to_numeric(d.upt), d.ntd_id + d["mode"]
U = d.pivot_table(index="date", columns="key", values="upt", aggfunc="sum", min_count=1)
base = U["2019-01":"2019-12"].sum()
keep = [k for k in U if base[k] >= 4e6]
gaps = {k: int(U.loc["2019-01":, k].isna().sum() + (U.loc["2019-01":, k] == 0).sum()) for k in keep}
print("systems", len(keep), "| months missing or zero:", {k: v for k, v in gaps.items() if v}, "| through", U.index.max().date())
R = (100 * U[keep].rolling(12).sum() / base[keep])["2019-12":]
agency = d.groupby("key").agency.first()
long = R.reset_index().melt("date", var_name="key", value_name="pct_of_2019").dropna()
long["system"] = long.key.map(NAMES)
assert long.system.notna().all() and set(NAMES) == set(keep)
long["pct_of_2019"] = long.pct_of_2019.round(2)
long.to_csv(POST / "data" / "peers.csv", index=False)
dates = ["2024-06-01", "2024-08-01", R.index.max()]
s = pd.DataFrame({str(pd.Timestamp(t).date())[:7]: R.loc[t] for t in dates})
for c in list(s):
    s["rank_" + c] = s[c].rank(ascending=False).astype(int)
s.insert(0, "system", [NAMES[k] for k in s.index])
s["ntd_agency"] = agency[keep]
s["trips_2019"] = base[keep]
s.sort_values(s.columns[3], ascending=False).round(2).to_csv(POST / "data" / "peers_summary.csv")
pd.set_option("display.width", 200)
print(s.sort_values(s.columns[3], ascending=False).round(1).to_string())
