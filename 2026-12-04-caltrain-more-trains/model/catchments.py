"""Work-from-home share and job exposure for the tracts around each station -> data/catchments.csv, data/catchment_tracts.csv
usage (from the post folder): python -I model/catchments.py

Catchment: every census tract whose Census internal point is within 1 mile (straight line) of the station. A tract can
belong to 2 stations. If no point is that close, the single nearest tract. WFH: ACS B08301_021 / B08301_001 (workers
16+ by home address). Each period uses its own tract boundaries (2010 tracts for 2015-19, 2020 tracts for 2020-24).
SEs: Census variance replicate tables, 80 replicates, variance = 4/80 x sum of squared deviations, on the summed catchment."""
import csv, gzip, io, math, zipfile
from pathlib import Path
import numpy as np, pandas as pd

POST = Path(__file__).resolve().parent.parent
RAW = POST / "inputs" / "raw"
CO = ("06075", "06081", "06085")
MONT = (37.789405, -122.401066)     # Montgomery St. BART (BART API)
RADII = (0.75, 1.0, 1.5)
st = pd.read_csv(POST / "data" / "ridership.csv")


def miles(a, b, c, d):
    a, b, c, d = map(np.radians, (a, b, c, d))
    h = np.sin((c - a) / 2) ** 2 + np.cos(a) * np.cos(c) * np.sin((d - b) / 2) ** 2
    return 3958.76 * 2 * np.arcsin(np.sqrt(h))


def points(y):
    z = zipfile.ZipFile(RAW / "geo" / f"gaz_tracts_{y}.zip")
    g = pd.read_csv(z.open(z.namelist()[0]), sep="\t", dtype={"GEOID": str})
    g.columns = [c.strip() for c in g.columns]
    return g[g.GEOID.str[:5].isin(CO)].set_index("GEOID")[["INTPTLAT", "INTPTLONG"]].astype(float)


def acs(y):
    """{geoid: array(2 lines x 81)}: workers and WFH, estimate then 80 replicates."""
    z = zipfile.ZipFile(RAW / "acs" / f"B08301_06_{y}.csv.zip")
    out = {}
    for r in csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]), "latin-1")):
        if r[1][-11:-6] in CO and r[3] in ("1", "21"):
            v = np.array([float(x) for x in [r[5]] + r[9:89]])
            out.setdefault(r[1][-11:], {})[r[3]] = v
    return {g: np.stack([d["1"], d["21"]]) for g, d in out.items()}


def wfh(tab, ids):
    s = sum(tab[i] for i in ids)
    p = s[1] / s[0]
    return p[0], math.sqrt(4 / 80 * ((p[1:] - p[0]) ** 2).sum()), s[0, 0]


def catch(pts, lat, lon, r):
    d = miles(lat, lon, pts.INTPTLAT.values, pts.INTPTLONG.values)
    ids = list(pts.index[d <= r])
    return (ids, False) if ids else ([pts.index[d.argmin()]], True)


def lodes_wac(y):
    w = pd.read_csv(RAW / "lodes" / f"ca_wac_S000_JT00_{y}.csv.gz", dtype={"w_geocode": str},
                    usecols=["w_geocode", "C000", "CNS09", "CNS10", "CNS12", "CNS13"])
    w["tract"] = w.w_geocode.str[:11]
    w["office"] = w[["CNS09", "CNS10", "CNS12", "CNS13"]].sum(axis=1)  # information, finance, professional, management
    return w.groupby("tract")[["C000", "office"]].sum()


pts = {2019: points(2019), 2024: points(2024)}
tab = {y: acs(y) for y in pts}
wac19, wac24 = lodes_wac(2019), lodes_wac(2024)

# LODES8 uses 2020 tracts for every year, so the jobs side uses the 2024 gazetteer points
home = {}
for s in st.itertuples():
    home[s.station] = set(catch(pts[2024], s.lat, s.lon, 1.0)[0])
need = set().union(*home.values())
od = []
for ch in pd.read_csv(RAW / "lodes" / "ca_od_main_JT00_2019.csv.gz", dtype={"w_geocode": str, "h_geocode": str},
                      usecols=["w_geocode", "h_geocode", "S000"], chunksize=2_000_000):
    ch["h"] = ch.h_geocode.str[:11]
    ch = ch[ch.h.isin(need)]
    od.append(ch.assign(w=ch.w_geocode.str[:11]).groupby(["h", "w"]).S000.sum())
od = pd.concat(od).groupby(level=[0, 1]).sum().reset_index()
p24 = pts[2024]
dt = miles(MONT[0], MONT[1], p24.INTPTLAT.values, p24.INTPTLONG.values)
downtown = set(p24.index[dt <= 1.0])
od["office"] = od.w.map(wac19.office / wac19.C000).fillna(0)

rows, tr = [], []
for s in st.itertuples():
    r = dict(station=s.station)
    for y, tag in ((2019, "1519"), (2024, "2024")):
        for rad in RADII:
            ids, fell = catch(pts[y], s.lat, s.lon, rad)
            p, se, n = wfh(tab[y], ids)
            suf = "" if rad == 1.0 else f"_r{str(rad).replace('.', '')}"
            r[f"wfh_{tag}{suf}"], r[f"wfh_{tag}_se{suf}"] = p, se
            if rad == 1.0:
                r[f"workers_{tag}"], r[f"tracts_{tag}"], r[f"nearest_only_{tag}"] = int(n), len(ids), fell
                tr += [dict(station=s.station, acs=f"{y-4}-{y}", tract=i) for i in ids]
    for suf in ("", "_r075", "_r15"):
        r["dwfh" + suf] = r["wfh_2024" + suf] - r["wfh_1519" + suf]
        r["dwfh_se" + suf] = math.hypot(r["wfh_2024_se" + suf], r["wfh_1519_se" + suf])  # no overlapping years
    h = od[od.h.isin(home[s.station])]
    r["residents_jobs_2019"] = int(h.S000.sum())
    r["downtown_share_2019"] = h[h.w.isin(downtown)].S000.sum() / h.S000.sum()
    r["office_dest_2019"] = (h.S000 * h.office).sum() / h.S000.sum()
    w19, w24 = (w.reindex(list(home[s.station])).fillna(0).sum() for w in (wac19, wac24))
    r["jobs_2019"], r["jobs_2024"] = int(w19.C000), int(w24.C000)
    r["office_jobs_share_2019"] = w19.office / w19.C000
    rows.append(r)
d = pd.DataFrame(rows)
d.round(5).to_csv(POST / "data" / "catchments.csv", index=False)
pd.DataFrame(tr).to_csv(POST / "data" / "catchment_tracts.csv", index=False)
print(len(downtown), "downtown SF tracts")
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 50)
print(d[["station", "tracts_1519", "tracts_2024", "nearest_only_1519", "nearest_only_2024", "workers_1519", "workers_2024", "wfh_1519",
         "wfh_2024", "dwfh", "dwfh_se", "dwfh_r075", "dwfh_r15", "downtown_share_2019", "office_dest_2019", "office_jobs_share_2019",
         "jobs_2019", "jobs_2024"]].round(3).to_string())
