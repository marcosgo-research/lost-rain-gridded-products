"""ERA5 monthly precipitation (convective + large scale) at every tested mask station, 2019, 2023 and 2024,
from the public NSF NCAR copy on S3. Files are downloaded, sampled and deleted. One .npy per month (mm).
Forecast accumulations: dims (forecast_initial_time, forecast_hour, lat, lon), metres per hour."""
import os
import re
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import netCDF4
import numpy as np

from extract_grids import ROOT, stations

OUT = os.path.join(ROOT, 'data', 'processed', 'era5_samples')
RAW = os.path.join(ROOT, 'data', 'raw')
B = 'https://nsf-ncar-era5.s3.amazonaws.com/'
st = stations()
LAT, LON = np.array([s[1] for s in st]), np.array([s[2] for s in st]) % 360


def part(key):
    f = os.path.join(RAW, os.path.basename(key))
    for k in range(5):
        try:
            urllib.request.urlretrieve(B + key, f)
            break
        except Exception:
            if k == 4:
                raise
            time.sleep(20)
    with netCDF4.Dataset(f) as n:
        v = next(x for x in n.variables.values() if x.ndim == 4)
        la, lo = n['latitude'][:].data, n['longitude'][:].data
        i = np.rint((la[0] - LAT) / .25).astype(int)
        j = np.rint((LON - lo[0]) / .25).astype(int) % len(lo)
        tot = np.zeros(len(st))
        for t in range(v.shape[0]):
            tot += np.ma.filled(v[t], np.nan)[:, i, j].sum(0)
        hours = v.shape[0] * v.shape[1]
    os.remove(f)
    return tot * 1000, hours


def month(ym):
    y, m = ym
    f = os.path.join(OUT, f'era5_{y}{m:02d}.npy')
    if os.path.exists(f):
        return
    x = urllib.request.urlopen(f'{B}?list-type=2&prefix=e5.oper.fc.sfc.accumu/{y}{m:02d}/', timeout=60).read().decode()
    keys = [k for k in re.findall(r'<Key>([^<]+)', x) if re.search(r'_(cp|lsp)\.ll025sc\.', k)]
    assert len(keys) == 4, keys
    r = [part(k) for k in keys]
    days = (np.datetime64(f'{y}-{m:02d}') + 1).astype('M8[D]') - np.datetime64(f'{y}-{m:02d}').astype('M8[D]')
    assert sum(h for _, h in r) == 2 * 24 * days.astype(int)
    np.save(f, sum(t for t, _ in r))
    print(y, m, 'hours per variable', sum(h for _, h in r) / 2, 'median mm', round(float(np.median(sum(t for t, _ in r))), 1), flush=True)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    yrs = [int(v) for v in sys.argv[1].split(',')] if len(sys.argv) > 1 else (2019, 2023, 2024)
    with ThreadPoolExecutor(2) as ex:
        list(ex.map(month, [(y, m) for y in yrs for m in range(1, 13)]))
