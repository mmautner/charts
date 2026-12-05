"""Share of operating costs paid by fares, the same 29 rail systems -> data/fares.csv
usage (from the post folder): python -I model/fares.py      (run model/peers.py first)
Source: NTD Time Series 2.1, fares and operating expenses by system and fiscal year, 2015-2025. Not adjusted for inflation."""
import json
from pathlib import Path
import pandas as pd

POST = Path(__file__).resolve().parent.parent
t = pd.DataFrame(json.load(open(POST / "inputs" / "raw" / "ntd_annual" / "costs_fares_2015_2025.json")))
t["key"], t["value"], t["year"] = t.ntd_id + t["mode"], pd.to_numeric(t.value), t.report_year.astype(int)
p = t[t.field.isin(["Fares", "Operating Expenses", "Unlinked Passenger Trips"])].pivot_table(index=["key", "year"], columns="field", values="value", aggfunc=lambda x: x.sum(min_count=1))
p.columns = ["fares", "costs", "trips"]
names = pd.read_csv(POST / "data" / "peers.csv").groupby("key").system.first()
p = p[p.index.get_level_values("key").isin(names.index)].reset_index()
p.insert(1, "system", p.key.map(names))
p = p.dropna(subset=["fares", "costs"])      # Denver's line opened in 2016; San Juan has not reported 2025 fares
p["fare_share"] = (100 * p.fares / p.costs).round(2)
gaps = p.groupby("system").size()
assert p.key.nunique() == 29 and gaps[gaps != 11].to_dict() == {"Denver commuter rail": 10, "Tren Urbano (San Juan)": 10}, gaps[gaps != 11]
p.to_csv(POST / "data" / "fares.csv", index=False)
w = p.pivot(index="system", columns="year", values="fare_share")
w["change"] = w[2025] - w[2019]
print(w.sort_values(2025, ascending=False).round(0).to_string())
print("Caltrain rank: 2019", int(w[2019].rank(ascending=False)["Caltrain"]), "| 2025", int(w[2025].rank(ascending=False)["Caltrain"]), "| biggest drop:", w.change.idxmin(), round(w.change.min(), 1))
