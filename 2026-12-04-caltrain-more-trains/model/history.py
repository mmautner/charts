"""Caltrain trips by month since 2002 -> data/history.csv
usage (from the post folder): python -I model/history.py      Source: NTD monthly data, commuter rail."""
import json
from pathlib import Path
import pandas as pd

POST = Path(__file__).resolve().parent.parent
d = pd.DataFrame(json.load(open(POST / "inputs" / "raw" / "ntd_caltrain_since_2002.json")))
d["date"], d["trips"] = pd.to_datetime(d.date), pd.to_numeric(d.upt)
d = d.sort_values("date")[["date", "trips"]].reset_index(drop=True)
assert (d.date.diff().dropna().dt.days <= 31).all()      # no missing months
d["avg_12"] = d.trips.rolling(12).mean().round(0)
d.to_csv(POST / "data" / "history.csv", index=False)
print(d.sort_values("trips", ascending=False).head(5).to_string()); print(d.groupby(d.date.dt.year).trips.sum().astype(int).to_dict())
i = d.avg_12.idxmax(); print("highest 12-month average", d.date[i].date(), d.avg_12[i], "| now", d.avg_12.iloc[-1])
b = d[(d.avg_12 <= d.avg_12.iloc[-1]) & (d.date < "2020-03-01")]; print("last time the average was this low before the pandemic:", b.date.max().date())
