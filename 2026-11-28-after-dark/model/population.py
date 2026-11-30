"""US resident population, 2010-2024, for all states and without California, Texas and Florida.

usage (from the post folder): python -I model/population.py RAW_CENSUS_DIR data
2010-2019: Census 2010-2020 intercensal state estimates (sc-est2020int-alldata6.csv), summed over age and race.
2020-2024: Census Vintage 2025 state estimates (NST-EST2025-ALLDATA.csv). The two series meet at 2020.
Writes data/population.csv.
"""
import sys
from pathlib import Path
import pandas as pd

RAW, DATA = Path(sys.argv[1]), Path(sys.argv[2])
BIG3 = {6, 12, 48}
URL = "https://www2.census.gov/programs-surveys/popest/datasets/"

a = pd.read_csv(RAW / "sc-est2020int-alldata6.csv", encoding="latin1")
a = a[(a.SUMLEV == 40) & (a.SEX == 0) & (a.ORIGIN == 0)]
a = a.groupby("STATE")[[f"POPESTIMATE{y}" for y in range(2010, 2020)]].sum()
b = pd.read_csv(RAW / "NST-EST2025-ALLDATA.csv", encoding="latin1")
b = b[b.SUMLEV == 40].set_index("STATE")[[f"POPESTIMATE{y}" for y in range(2020, 2025)]]
b = b[b.index.isin(a.index)]   # the 50 states and DC, as in FARS
rows = []
for frame, src in ((a, URL + "2010-2020/intercensal/state/asrh/sc-est2020int-alldata6.csv"),
                   (b, URL + "2020-2025/state/totals/NST-EST2025-ALLDATA.csv")):
    for col in frame.columns:
        y = int(col[-4:])
        rows.append(dict(year=y, group="US", population=int(frame[col].sum()), source=src))
        rows.append(dict(year=y, group="US without California, Texas and Florida",
                         population=int(frame.loc[~frame.index.isin(BIG3), col].sum()), source=src))
out = pd.DataFrame(rows).sort_values(["group", "year"])
out.to_csv(DATA / "population.csv", index=False)
print(out[out.group == "US"][["year", "population"]].to_string(index=False))
