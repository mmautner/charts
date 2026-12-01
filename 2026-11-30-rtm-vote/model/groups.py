"""Group RTM precincts by share of workers commuting by transit, within each county.

usage (from the post folder): python -I model/groups.py raw/precincts.csv data
Writes data/yes_by_transit_fifth.csv and data/gap_by_transit_third.csv.

Groups hold equal numbers of RTM votes, not equal numbers of precincts, and are cut separately in each county, so
every county's least and most transit-oriented groups are compared with each other, not with other counties.
Same method as rtm-results/analysis/check_transit_fifths.py and check_becerra_gap.py.
"""
import csv, sys
from pathlib import Path

src, out = Path(sys.argv[1]), Path(sys.argv[2])
num = lambda x: float(x) if x not in ("", None) else None
R = []
for r in csv.DictReader(open(src)):
    yes, no, inc, tr = num(r["yes"]), num(r["no"]), num(r["income"]), num(r["transit_share"])
    # same precincts as the analysis: at least 100 RTM votes, with Census income and commuting values
    if yes + no < 100 or not inc or inc <= 0 or tr is None:
        continue
    R.append(dict(county=r["county"], yes=yes, no=no, n=yes + no, tr=100 * tr,
                  gov_d=num(r["gov_d"]), gov_r=num(r["gov_r"])))


def cut(rs, nq):
    """Assign each precinct a group 0..nq-1 by transit share, groups of (nearly) equal RTM votes."""
    rs = sorted(rs, key=lambda r: r["tr"]); T = sum(r["n"] for r in rs); cum = 0
    for r in rs:
        cum += r["n"]
        r["q"] = min(int(nq * (cum - r["n"] / 2) / T), nq - 1)
    return [[r for r in rs if r["q"] == j] for j in range(nq)]


def summary(county, j, g):
    yes, no = sum(r["yes"] for r in g), sum(r["no"] for r in g)
    return dict(county=county, group=j + 1, transit_min=round(min(r["tr"] for r in g), 1),
                transit_max=round(max(r["tr"] for r in g), 1), precincts=len(g), yes=int(yes), no=int(no),
                yes_share=round(100 * yes / (yes + no), 1), net_yes=int(yes - no))


counties = sorted(set(r["county"] for r in R))
fifths, pooled = [], [[] for _ in range(5)]
for c in counties:
    for j, g in enumerate(cut([r for r in R if r["county"] == c], 5)):
        fifths.append(summary(c, j, g)); pooled[j] += g
for j, g in enumerate(pooled):
    s = summary("All five counties", j, g); s["transit_min"] = s["transit_max"] = ""; fifths.append(s)

thirds = []
for c in counties:
    rs = [r for r in R if r["county"] == c and r["gov_d"] is not None and r["gov_d"] + r["gov_r"] > 0]
    if not rs:
        continue   # Alameda's results file has no Governor race
    for j, g in enumerate(cut(rs, 3)):
        s = summary(c, j, g)
        d, h = sum(r["gov_d"] for r in g), sum(r["gov_r"] for r in g)
        s.update(becerra=int(d), hilton=int(h), becerra_share=round(100 * d / (d + h), 1))
        s["gap"] = round(100 * d / (d + h) - 100 * s["yes"] / (s["yes"] + s["no"]), 1)
        thirds.append(s)

out.mkdir(exist_ok=True)
for name, rows in (("yes_by_transit_fifth.csv", fifths), ("gap_by_transit_third.csv", thirds)):
    with open(out / name, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(f"wrote {out / name}")
    for row in rows:
        print("  ", {k: row[k] for k in ("county", "group", "yes_share", "net_yes") + (("gap", "becerra_share") if "gap" in row else ())})
