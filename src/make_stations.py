"""Copy the trust mask of the previous paper and list every station tested at least once.
Usage: make_stations.py <path to station_year_mask.csv>"""
import csv
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'data', 'processed')
MASK = os.path.join(P, 'station_year_mask.csv')
os.makedirs(P, exist_ok=True)
shutil.copy(sys.argv[1], MASK)
st = {}
for r in csv.DictReader(open(MASK, encoding='utf-8')):
    if r['tested'] == '1' and 'nan' not in (r['lat'] or 'nan', r['lon'] or 'nan') \
            and (float(r['lat']) or float(r['lon'])):
        st[r['station']] = (r['name'], r['cc'], r['lat'], r['lon'])
with open(os.path.join(P, 'stations.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['station', 'name', 'cc', 'lat', 'lon'])
    w.writerows([s, *v] for s, v in sorted(st.items()))
print(len(st), 'stations')
