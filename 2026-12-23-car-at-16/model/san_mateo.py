"""Share of San Mateo residents by the population density of their census block group (2020 census).
usage (from the post folder): python -I model/san_mateo.py raw/geo data
A block group counts as in the city if its internal point is inside the city boundary."""
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd
RAW, OUT = Path(sys.argv[1]), Path(sys.argv[2])
geo = json.load(open(RAW / "place.json"))["features"][0]["geometry"]
polys = [geo["coordinates"]] if geo["type"] == "Polygon" else geo["coordinates"]


def in_ring(x, y, r):
    c = False
    for (x1, y1), (x2, y2) in zip(r, r[1:] + r[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
    return c


def in_city(x, y): return any(in_ring(x, y, p[0]) and not any(in_ring(x, y, h) for h in p[1:]) for p in polys)


b = pd.DataFrame(f["attributes"] for f in json.load(open(RAW / "blockgroups.json"))["features"])
b = b[(b.AREALAND > 0) & np.array([in_city(float(x), float(y)) for x, y in zip(b.INTPTLON, b.INTPTLAT)])]
b["density"] = b.POP100 / (b.AREALAND / 2589988.11)
b["band"] = pd.cut(b.density, [0, 1000, 4000, 10000, 25000, 1e9], right=False, labels=["Under 1,000", "1,000-4,000", "4,000-10,000", "10,000-25,000", "25,000+"])
t = b.groupby("band", observed=False).agg(block_groups=("POP100", "size"), residents=("POP100", "sum")).reset_index()
t["share"] = t.residents / t.residents.sum()
t.to_csv(OUT / "san_mateo_density.csv", index=False, float_format="%.4f")
s = b.sort_values("density"); print(t, "\nmedian resident's block group:", round(s.density[(s.POP100.cumsum() >= s.POP100.sum() / 2)].iloc[0]),
    "| whole city:", round(b.POP100.sum() / b.AREALAND.sum() * 2589988.11))
