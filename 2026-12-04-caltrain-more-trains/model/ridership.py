"""Station ridership, morning direction and trains per weekday, 2019 and now -> data/ridership.csv
usage (from the post folder): python -I model/ridership.py
Reads the tables straight out of the PDFs, then checks them against each other and the printed totals."""
import csv, io, re, zipfile
from collections import Counter
from pathlib import Path
import pandas as pd, pypdf

POST = Path(__file__).resolve().parent.parent
RAW = POST / "inputs" / "raw"
num = lambda s: int(s.replace(",", ""))

# Station names in our order (north to south) -> name in each source, GTFS parent_station
ST = [("San Francisco", "San Francisco", "san_francisco"), ("22nd Street", "22nd Street", "22nd_street"),
      ("Bayshore", "Bayshore", "bayshore"), ("South San Francisco", "South SF", "south_sf"),
      ("San Bruno", "San Bruno", "san_bruno"), ("Millbrae", "Millbrae", "place_MLBR"),
      ("Burlingame", "Burlingame", "burlingame"), ("San Mateo", "San Mateo", "san_mateo"),
      ("Hayward Park", "Hayward Park", "hayward_park"), ("Hillsdale", "Hillsdale", "hillsdale"),
      ("Belmont", "Belmont", "belmont"), ("San Carlos", "San Carlos", "san_carlos"),
      ("Redwood City", "Redwood City", "redwood_city"), ("Menlo Park", "Menlo Park", "menlo_park"),
      ("Palo Alto", "Palo Alto", "palo_alto"), ("California Avenue", "California Ave.", "california_ave"),
      ("San Antonio", "San Antonio", "san_antonio"), ("Mountain View", "Mountain View", "mountain_view"),
      ("Sunnyvale", "Sunnyvale", "sunnyvale"), ("Lawrence", "Lawrence", "lawrence"),
      ("Santa Clara", "Santa Clara", "santa_clara"), ("College Park", "College Park", "college_park"),
      ("San Jose Diridon", "San Jose Diridon", "sj_diridon"), ("Tamien", "Tamien", "tamien"),
      ("Capitol", "Capitol", "capitol"), ("Blossom Hill", "Blossom Hill", "blossom_hill"),
      ("Morgan Hill", "Morgan Hill", "morgan_hill"), ("San Martin", "San Martin", "san_martin"),
      ("Gilroy", "Gilroy", "gilroy")]

c19 = pypdf.PdfReader(RAW / "caltrain_2019_count.pdf")
fy26 = pypdf.PdfReader(RAW / "caltrain_planning_sep2026.pdf")

def activity(page):      # tables II and IV: last 3 columns are total on, off, on board
    out = {}
    for line in c19.pages[page - 1].extract_text().splitlines():
        w = line.split()
        if len(w) > 9 and all(re.fullmatch(r"[\d,]+", x) for x in w[-9:]):
            out[" ".join(w[:-9])] = (num(w[-3]), num(w[-2]))
    return out

day, am = activity(54), activity(56)

# FY2026 report, Table 2: name, rank, 2019, rank, FY25, rank, FY26, growth, % of 2019
t2 = {}
for line in fy26.pages[14].extract_text().splitlines():
    m = re.match(r"^(.+?) (\d+) ([\d,]+) (\d+) ([\d,]+) (\d+) ([\d,]+) ([+-]\d+)% (\d+)%\s*$", line)
    if m:
        t2[m[1].replace("California Ave", "California Avenue")] = (num(m[3]), num(m[5]), num(m[7]), int(m[9]))

# FY2024 (Nov. 2023-June 2024, all before electric service): FY2025 report, Table 3
fy24 = {}
for line in pypdf.PdfReader(RAW / "caltrain_fy2025_ridership.pdf").pages[12].extract_text().splitlines():
    m = re.match(r"^(.+?) (\d+) ([\d,]+) (\d+) ([\d,]+) (\d+) ([\d,]+) [+-]\d+%\s*$", line)
    if m:
        fy24[m[1].replace("California Ave", "California Avenue")] = num(m[5])

# Weekday stops in spring 2024 and planned for electric service, from Caltrain's city handouts
hand = {}
for f in sorted((RAW / "handouts").glob("*.pdf")):
    text = " ".join(" ".join(p.extract_text() for p in pypdf.PdfReader(f).pages).split()).upper()
    for name, _, _ in ST:
        key = {"San Jose Diridon": "DIRIDON"}.get(name, name.upper())
        m = re.search(rf"(?<!SOUTH ){key}\s+STOPS PER WEEKDAY (\d+) (\d+)", text)
        if m:
            hand[name] = (int(m[1]), int(m[2]))

# 2019 trains that stop, from the train-by-train sheets (northbound pp. 110-117, southbound pp. 120-127).
# Some pages print station names beside the numbers, others in a separate list; rows are always in line order.
# Each page's first block is passengers; the bike block after it repeats the stops. Northbound sheets leave out the
# San Francisco row, where every northbound train ends.
stops19, ons19, trains19 = Counter(), Counter(), 0
cell = re.compile(r"(?:Stop )?([\d,]+) [\d,]+ [\d,]+ [\d.]+%")
names_sb = [n for n, _, _ in ST]
names_nb = names_sb[:0:-1]                       # Gilroy ... 22nd Street
for pg in list(range(110, 118)) + list(range(120, 128)):
    north = pg < 119
    names = names_nb if north else names_sb
    block = []
    for line in c19.pages[pg - 1].extract_text().splitlines():
        if cell.search(line):
            block.append(line)
        elif len(block) >= len(names):
            break
    block = block[:len(names)]
    assert len(block) == len(names), (pg, len(block))
    width = {len(cell.findall(l)) for l in block}
    assert len(width) == 1, (pg, width)
    n = width.pop()
    trains19 += n
    if north:
        stops19["San Francisco"] += n
    for name, line in zip(names, block):
        stops19[name] += line.count("Stop ")
        ons19[name] += sum(num(x) for x in re.findall(r"Stop ([\d,]+) ", line))
assert trains19 == 92, trains19                  # weekday trains per the report

# Trains that stop now: weekday service in the GTFS feed
z = zipfile.ZipFile(RAW / "gtfs" / "caltrain_gtfs_20261113.zip")
rd = lambda f: list(csv.DictReader(io.TextIOWrapper(z.open(f), "utf-8-sig")))
wk = {r["service_id"] for r in rd("calendar.txt") if r["tuesday"] == "1"}
assert len(wk) == 1, wk
trips = {r["trip_id"] for r in rd("trips.txt") if r["service_id"] in wk}
stops = {r["stop_id"]: r for r in rd("stops.txt")}
seen = {(r["trip_id"], stops[r["stop_id"]]["parent_station"] or r["stop_id"]) for r in rd("stop_times.txt") if r["trip_id"] in trips}
stops26 = Counter(p for _, p in seen)

rows = []
for name, short, pid in ST:
    (on19, off19), (amon, amoff) = day[name], am[name]
    t = t2[name]
    assert abs(on19 - t[0]) <= 1, (name, on19, t)                      # the 2 reports agree on 2019
    assert abs(100 * t[2] / t[0] - t[3]) <= 1.0, (name, t)             # printed % matches the counts
    # summing boardings train by train reproduces the station total, so the stop counts read the right rows
    assert abs(ons19[name] - on19) <= max(25, 0.02 * on19), (name, ons19[name], on19)
    rows.append(dict(station=name, lat=stops[pid]["stop_lat"], lon=stops[pid]["stop_lon"], riders_2019=t[0],
                     riders_fy2024=fy24[name], riders_fy2025=t[1], riders_fy2026=t[2], retained=round(t[2] / t[0], 4),
                     am_on_2019=amon, am_off_2019=amoff, am_on_share=round(amon / (amon + amoff), 4),
                     trains_2019=stops19[name], trains_2026=stops26[pid],
                     trains_2024=hand.get(name, (None, None))[0], trains_electric_plan=hand.get(name, (None, None))[1]))
d = pd.DataFrame(rows)
print(d.to_string())
print("stations", len(d), "| 2019 total", d.riders_2019.sum(), "(printed 63,606) | FY2025", d.riders_fy2025.sum(),
      "(32,448) | FY2026", d.riders_fy2026.sum(), "(44,262) | weekday trains now", len(trips))
d.to_csv(POST / "data" / "ridership.csv", index=False)
