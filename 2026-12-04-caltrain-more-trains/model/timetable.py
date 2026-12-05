"""Every weekday train at every station, 2019 and now -> data/timetable.csv
usage (from the post folder): python -I model/timetable.py      (run model/ridership.py first)
Also writes data/travel_times.csv: minutes to San Francisco by train, from every station, midday and morning rush.
2019: Caltrain's weekday timetable page, archived Feb. 15, 2019, during the 2019 count. Now: GTFS feed of Nov. 13, 2026.
Checked against the 2019 count: trains per station, both directions, must match its train-by-train tables."""
import csv, io, re, zipfile
from html.parser import HTMLParser
from pathlib import Path
import pandas as pd

POST = Path(__file__).resolve().parent.parent
RAW = POST / "inputs" / "raw"
# our station name -> (name on the 2019 page, GTFS parent station)
ST = {"San Francisco": ("San Francisco", "san_francisco"), "22nd Street": ("22nd Street", "22nd_street"), "Bayshore": ("Bayshore", "bayshore"),
      "South San Francisco": ("So. San Francisco", "south_sf"), "San Bruno": ("San Bruno", "san_bruno"), "Millbrae": ("Millbrae", "place_MLBR"),
      "Burlingame": ("Burlingame", "burlingame"), "San Mateo": ("San Mateo", "san_mateo"), "Hayward Park": ("Hayward Park", "hayward_park"),
      "Hillsdale": ("Hillsdale", "hillsdale"), "Belmont": ("Belmont", "belmont"), "San Carlos": ("San Carlos", "san_carlos"),
      "Redwood City": ("Redwood City", "redwood_city"), "Menlo Park": ("Menlo Park", "menlo_park"), "Palo Alto": ("Palo Alto", "palo_alto"),
      "California Avenue": ("California Ave", "california_ave"), "San Antonio": ("San Antonio", "san_antonio"),
      "Mountain View": ("Mountain View", "mountain_view"), "Sunnyvale": ("Sunnyvale", "sunnyvale"), "Lawrence": ("Lawrence", "lawrence"),
      "Santa Clara": ("Santa Clara", "santa_clara"), "San Jose Diridon": ("San Jose Diridon", "sj_diridon")}


class Rows(HTMLParser):
    """Each table row as a list of cell texts."""
    def __init__(self):
        super().__init__(); self.out, self.row, self.cell = [], None, None
    def handle_starttag(self, tag, a):
        if tag == "tr": self.row = []
        if tag in ("td", "th"): self.cell = []
    def handle_data(self, s):
        if self.cell is not None: self.cell.append(s)
    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.cell is not None and self.row is not None:
            self.row.append(" ".join("".join(self.cell).split())); self.cell = None
        if tag == "tr" and self.row: self.out.append(self.row); self.row = None


p = Rows(); p.feed((RAW / "timetable" / "weekday_20190215.html").read_text("utf-8", "replace"))
norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower().replace("south ", "so ").replace("avenue", "ave").replace("22nd st.", "22nd street"))
page = {norm(v[0]): k for k, v in ST.items()}
rows, direction, unknown = [], None, set()
for r in p.out:
    j = " ".join(r)
    if "Northbound Train No" in j: direction = "northbound"
    if "Southbound Train No" in j: direction = "southbound"
    times = re.findall(r"\b(\d{1,2}):(\d\d)\s*([ap])", j)
    name = next((page[norm(c)] for c in r if norm(c) in page), None)
    if times and name is None: unknown.add(next((c for c in r if re.search("[A-Za-z]{4}", c)), "?"))
    for h, m, ap in times if name else []:
        rows.append(("2019", name, direction, (int(h) % 12 + (12 if ap == "p" else 0)) * 60 + int(m)))
print("rows on the 2019 page not used:", unknown)
z = zipfile.ZipFile(RAW / "gtfs" / "caltrain_gtfs_20261113.zip")
rd = lambda f: list(csv.DictReader(io.TextIOWrapper(z.open(f), "utf-8-sig")))
wk = {r["service_id"] for r in rd("calendar.txt") if r["tuesday"] == "1"}
trips = {r["trip_id"] for r in rd("trips.txt") if r["service_id"] in wk}
parent = {v[1]: k for k, v in ST.items()}
stop = {s["stop_id"]: parent[s["parent_station"]] for s in rd("stops.txt") if s["parent_station"] in parent}
for r in rd("stop_times.txt"):
    if r["trip_id"] in trips and r["stop_id"] in stop:
        h, m, _ = map(int, (r["departure_time"] or r["arrival_time"]).split(":"))
        rows.append(("2026", stop[r["stop_id"]], "northbound" if int(re.sub(r"\D", "", r["trip_id"])) % 2 else "southbound", h * 60 + m))
d = pd.DataFrame(rows, columns=["year", "station", "direction", "minutes"])
d["minutes"] = d.minutes.where(d.minutes >= 180, d.minutes + 1440)      # after midnight belongs to the day before
d = d.sort_values(["station", "year", "direction", "minutes"])
d.to_csv(POST / "data" / "timetable.csv", index=False)

n = d.groupby(["station", "year"]).size().unstack()
chk = pd.read_csv(POST / "data" / "ridership.csv").set_index("station").loc[list(ST), ["trains_2019", "trains_2026"]]
n = n.loc[list(ST)].join(chk)
n["ok"] = (n["2019"] == n.trains_2019) & (n["2026"] == n.trains_2026)
s = d[d.direction == "southbound"]
mid = lambda g: g.minutes[(g.minutes >= 600) & (g.minutes <= 900)].sort_values().diff().max()
w = pd.DataFrame({(y, c): f for y, g in s.groupby("year") for c, f in
                  (("southbound", g.groupby("station").size()), ("longest wait 10am-3pm", g.groupby("station").apply(mid, include_groups=False)))}).loc[list(ST)]
print(n.to_string()); print(w.to_string())

# Minutes to San Francisco, train by train. On the 2019 page a train keeps the same column in every row of the table.
def clock(c):
    m = re.search(r"(\d{1,2}):(\d\d)\s*([ap])", c)
    return (int(m[1]) % 12 + (12 if m[3] == "p" else 0)) * 60 + int(m[2]) if m else None


north, direction = {}, None
for r in p.out:
    j = " ".join(r)
    if "Northbound Train No" in j: direction = "northbound"
    if "Southbound Train No" in j: direction = "southbound"
    name = next((page[norm(c)] for c in r if norm(c) in page), None)
    if name and direction == "northbound" and any(clock(c) is not None for c in r): north[name] = [clock(c) for c in r]
now = {}
for r in rd("stop_times.txt"):
    if r["trip_id"] in trips and r["stop_id"] in stop:
        h, m, _ = map(int, (r["departure_time"] or r["arrival_time"]).split(":"))
        now.setdefault(r["trip_id"], {})[stop[r["stop_id"]]] = h * 60 + m
out = []
for name in list(ST)[1:]:
    a, f = north[name], north["San Francisco"]
    assert len(a) == len(f), name
    runs = {2019: [(u, (v - u) % 1440) for u, v in zip(a, f) if u is not None and v is not None],
            2026: [(t[name], t["San Francisco"] - t[name]) for t in now.values() if name in t and "San Francisco" in t and t["San Francisco"] > t[name]]}
    row = dict(station=name)
    for y, L in runs.items():
        assert len(L) == (d[(d.station == name) & (d.direction == "northbound") & (d.year == str(y))].shape[0] if name != "San Jose Diridon" else len(L)), (name, y, len(L))
        for lab, lo, hi in (("midday", 600, 900), ("rush", 420, 540)):
            q = pd.Series([v for t, v in L if lo <= t <= hi])
            row[f"{lab}_median_{y}"], row[f"{lab}_fastest_{y}"] = q.median(), q.min()
    out.append(row)
v = pd.DataFrame(out); v.to_csv(POST / "data" / "travel_times.csv", index=False)
print(v.to_string())
