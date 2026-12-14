"""Match every tested mask station to (a) the station values CHIRPS holds per month and source and
(b) the list of stations used in the blend. v2 and v3, 2016-2024.

Writes data/processed/chirps_inputs.csv.gz (station, version, year, month, source, dist_km, name, value) and
data/processed/chirps_used.csv.gz (station, version, year, month, dist_km, name; one row per nearest used
station within the tolerance; months without a list are in chirps_used_missing.txt).
"""
import csv
import gzip
import io
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy.spatial import cKDTree

from extract_grids import ROOT, fetch, stations

D = 'https://data.chc.ucsb.edu/products/CHIRPS/'
P = os.path.join(ROOT, 'data', 'processed')
RAW = os.path.join(ROOT, 'data', 'raw', 'chirps_stations')
TOL = 5.0  # km; analysis can tighten it with dist_km
VAL = {'v2': 'v2.0/diagnostics/monthly_station_data/{y}.{m:02d}.csv',
       'v3': 'v3.0/diagnostics/monthly_station_data/{y}.{m:02d}.csv'}
USED = {'v2': 'v2.0/diagnostics/list_of_stations_used/monthly/global.stationsUsed.{y}.{m:02d}.csv',
        'v3': 'v3.0/diagnostics/list_of_stations_used/monthly/global.stationsUsed.v3.{y}.{m:02d}.csv'}


def get(kind, v, y, m):
    f = os.path.join(RAW, f'{kind}_{v}_{y}{m:02d}.csv')
    if not os.path.exists(f):
        try:
            b = fetch(D + (VAL if kind == 'val' else USED)[v].format(y=y, m=m))
        except Exception as e:
            return None, repr(e)[:100]
        with open(f + '.tmp', 'wb') as h:
            h.write(b)
        os.replace(f + '.tmp', f)
    return f, None


def xyz(lat, lon):
    a, b = np.radians(lat), np.radians(lon)
    return 6371 * np.c_[np.cos(a) * np.cos(b), np.cos(a) * np.sin(b), np.sin(a)]


def rows(f, ilat, ilon):
    with open(f, encoding='utf-8', errors='replace', newline='') as h:
        out, la, lo = [], [], []
        for r in csv.reader(h):
            try:
                a, b = float(r[ilat]), float(r[ilon])
            except (ValueError, IndexError):
                continue
            if abs(a) <= 90 and abs(b) <= 360:
                out.append(r), la.append(a), lo.append(b)
    return out, np.array(la), np.array(lo)


if __name__ == '__main__':
    os.makedirs(RAW, exist_ok=True)
    ym = [(v, y, m) for v in VAL for y in range(2016, 2025) for m in range(1, 13)]
    with ThreadPoolExecutor(6) as ex:
        val = list(ex.map(lambda a: get('val', *a), ym))
        use = list(ex.map(lambda a: get('used', *a), ym))
    st = stations()
    S = xyz(np.array([s[1] for s in st]), np.array([s[2] for s in st]))
    gaps = []
    with gzip.open(os.path.join(P, 'chirps_inputs.csv.gz'), 'wt', newline='', encoding='utf-8') as a, \
            gzip.open(os.path.join(P, 'chirps_used.csv.gz'), 'wt', newline='', encoding='utf-8') as b:
        wa, wb = csv.writer(a), csv.writer(b)
        wa.writerow(['station', 'version', 'year', 'month', 'source', 'dist_km', 'name', 'value'])
        wb.writerow(['station', 'version', 'year', 'month', 'dist_km', 'name'])
        for (v, y, m), (fv, ev), (fu, eu) in zip(ym, val, use):
            if fv is None:
                gaps.append(f'values {v} {y}-{m:02d} {ev}')
            else:
                R, la, lo = rows(fv, 2, 3)
                T = xyz(la, lo)
                for i, js in enumerate(cKDTree(T).query_ball_point(S, TOL)):
                    for j in js:
                        wa.writerow([st[i][0], v, y, m, R[j][1], f'{np.linalg.norm(S[i] - T[j]):.2f}', R[j][5], R[j][-1]])
            if fu is None:
                gaps.append(f'used {v} {y}-{m:02d} {eu}')
            else:
                R, la, lo = rows(fu, 0, 1)
                d, j = cKDTree(xyz(la, lo)).query(S, distance_upper_bound=TOL)
                for i in np.flatnonzero(np.isfinite(d)):
                    wb.writerow([st[i][0], v, y, m, f'{d[i]:.2f}', R[j[i]][4]])
            print(v, y, m, flush=True)
    with open(os.path.join(P, 'chirps_used_missing.txt'), 'w') as f:
        f.write('\n'.join(gaps) + '\n')
    print('gaps:', gaps)
