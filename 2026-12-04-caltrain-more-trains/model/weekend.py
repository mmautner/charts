"""Weekend riders by station, 2018 count and FY2025-FY2026 -> data/weekend.csv
usage (from the post folder): python -I model/weekend.py      Source: FY2026 report, Table 4 (PDF p. 17)."""
import re
from pathlib import Path
import pandas as pd, pypdf

POST = Path(__file__).resolve().parent.parent
num = lambda s: int(s.replace(",", ""))
rows = []
for line in pypdf.PdfReader(POST / "inputs" / "raw" / "caltrain_planning_sep2026.pdf").pages[16].extract_text().splitlines():
    m = re.match(r"^(.+?)\*? (\d+|-) ([\d,]+|-) (\d+) ([\d,]+) (\d+) ([\d,]+) ([+-]\d+)%\s*$", line)
    if m:
        rows.append(dict(station=m[1].replace("California Ave", "California Avenue"), riders_2018=None if m[3] == "-" else num(m[3]),
                         riders_fy2025=num(m[5]), riders_fy2026=num(m[7])))
d = pd.DataFrame(rows)
d["growth"] = (d.riders_fy2026 / d.riders_2018 - 1).round(4)
print(d.to_string())
print("totals", d.riders_2018.sum(), "(printed 11,738)", d.riders_fy2025.sum(), "(15,084)", d.riders_fy2026.sum(), "(21,210)")
assert abs(d.riders_2018.sum() - 11738) <= 12 and abs(d.riders_fy2026.sum() - 21210) <= 12   # rounded rows
d.to_csv(POST / "data" / "weekend.csv", index=False)
