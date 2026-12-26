"""The main-driver share for 16- and 17-year-olds in 2001, 2009, 2017 and 2022.
usage (from the post folder): python -I model/years.py raw data
Same definition each year: ages 16-17, child of the respondent, listed as the main driver (WHOMAIN) of a household vehicle.
Codes differ by year: "child" is R_RELAT 3 in 2001, 2009 and 2017 and 2 in 2022. HHFAMINC has 18 $5k-$20k classes in
2001 and 2009 (top class $100k+) and 11 classes in 2017 and 2022. Density (HBPPOPDN) has the same classes in 2001,
2009 and 2017; the 2022 public file has no density.
SEs: 2001 99 replicates (98/99), 2009 100 replicates (99/100), 2017 98 replicates (6/7), 2022 Taylor linearization."""
import sys, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
import pandas as pd
RAW, OUT = Path(sys.argv[1]), Path(sys.argv[2])
DEN = ["Under 1,000", "1,000-4,000", "4,000-10,000", "10,000+"]
# household income cuts closest to $50k and $100k in 2017 dollars (CPI-U: 2001 177.1, 2009 214.5, 2017 245.1, 2022 292.7)
SPEC = {
    2001: dict(z="2001.zip", per="PERPUB.csv", veh="VEHPUB.csv", child=3, cuts=(7, 14), rz="2001rep.zip", rf="pr50wt.csv", rid="ID9", mult=98 / 99,
               cutlab="$35k, $70k"),
    2009: dict(z="2009.zip", per="Ascii/PERV2PUB.CSV", veh="Ascii/VEHV2PUB.CSV", child=3, cuts=(9, 16), rz="2009rep.zip", rf="per50wt.csv", rid="HOUSEID", mult=99 / 100,
               cutlab="$45k, $80k"),
    2017: dict(z="2017.zip", per="perpub.csv", veh="vehpub.csv", child=3, cuts=(5, 7), rz="2017rep.zip", rf="perwgt.csv", rid="HOUSEID", mult=6 / 7,
               cutlab="$50k, $100k"),
    2022: dict(z="2022.zip", per="perv2pub.csv", veh="vehv2pub.csv", child=2, cuts=(5, 8), cutlab="$50k, $125k")}


def run(y):
    s = SPEC[y]; z = zipfile.ZipFile(RAW / s["z"]); rows = []
    c = ["HOUSEID", "PERSONID", "R_AGE", "R_RELAT", "DRIVER", "HHFAMINC", "WTPERFIN"] + (["STRATUMID"] if y == 2022 else ["HBPPOPDN"])
    p = pd.read_csv(z.open(s["per"]), usecols=c, dtype={"HOUSEID": str})
    v = pd.read_csv(z.open(s["veh"]), usecols=["HOUSEID", "WHOMAIN"], dtype={"HOUSEID": str})
    unnamed = (~v.WHOMAIN.between(1, 90)).groupby(v.HOUSEID).any()
    m = v[v.WHOMAIN.between(1, 90)].drop_duplicates().rename(columns={"WHOMAIN": "PERSONID"}).assign(car=1.0)
    p = p.merge(m, how="left", on=["HOUSEID", "PERSONID"]); p["car"] = p.car.fillna(0)
    t = p[p.R_AGE.isin([16, 17]) & (p.R_RELAT == s["child"])].copy()
    t["licensed"] = (t.DRIVER == 1).astype(float)
    t["unnamed"] = t.HOUSEID.map(unnamed).fillna(False).astype(float)
    lo, hi = s["cuts"]
    t["income"] = np.select([t.HHFAMINC.between(1, lo), t.HHFAMINC.between(lo + 1, hi), t.HHFAMINC > hi], ["low", "middle", "high"], None)
    if y != 2022:
        t["density"] = pd.cut(t.HBPPOPDN.where(t.HBPPOPDN > 0), [0, 750, 3000, 7000, 1e6], labels=DEN).astype(object)
        with zipfile.ZipFile(RAW / s["rz"]) as zr:
            with zr.open(s["rf"]) as f: head = f.readline().decode().strip().replace('"', "").split(",")
            reps = [h for h in head if h.startswith("WTP") and h != "WTPERFIN"]
            with zr.open(s["rf"]) as f:
                need = set(t.HOUSEID)
                R = pd.concat(k[k[s["rid"]].isin(need)] for k in pd.read_csv(f, usecols=[s["rid"], "PERSONID"] + reps, dtype={s["rid"]: str}, chunksize=40000))
        t = t.merge(R.rename(columns={s["rid"]: "HOUSEID"}), on=["HOUSEID", "PERSONID"], how="left", validate="1:1")
        assert t[reps].notna().all().all()

    def est(mask, col):
        d = t[mask]
        a = np.average(d[col], weights=d.WTPERFIN)
        if y != 2022:
            w = d[reps].to_numpy(); e = (w * d[[col]].to_numpy()).sum(0) / w.sum(0)
            return a, np.sqrt(s["mult"] * ((e - a) ** 2).sum())
        q = pd.Series(0.0, index=p.index); q[d.index] = d.WTPERFIN * (d[col] - a) / d.WTPERFIN.sum()
        h = p.assign(q=q).groupby(["STRATUMID", "HOUSEID"]).q.sum().reset_index()
        return a, np.sqrt(h.groupby("STRATUMID").q.agg(lambda x: len(x) / (len(x) - 1) * ((x - x.mean()) ** 2).sum() if len(x) > 1 else 0).sum())

    def add(cut, group, mask):
        d = t[mask]; a, se = est(mask, "car"); l, lse = est(mask, "licensed")
        rows.append(dict(year=y, cut=cut, group=group, n=len(d), n_eff=d.WTPERFIN.sum() ** 2 / (d.WTPERFIN ** 2).sum(), share=a, se=se, moe90=1.645 * se,
                         share_licensed=l, se_licensed=lse, share_with_unnamed_vehicle=np.average(d.unnamed, weights=d.WTPERFIN), income_cuts=s["cutlab"] if "income" in cut else ""))
    add("all", "all", pd.Series(True, t.index))
    for g in ("low", "middle", "high"): add("income", g, t.income == g)
    if y != 2022:
        for g in DEN: add("density", g, t.density == g)
        for i in ("low", "middle", "high"):
            for g in DEN[2:]: add("income x density", f"{i} | {g}", (t.income == i) & (t.density == g))
    return rows, (len(reps) if y != 2022 else 0)


with ThreadPoolExecutor(4) as ex: R = list(ex.map(run, SPEC))
print("replicates", [r[1] for r in R])
d = pd.DataFrame([x for r in R for x in r[0]]); d.to_csv(OUT / "by_year.csv", index=False, float_format="%.4f"); print(d.round(3).to_string())
