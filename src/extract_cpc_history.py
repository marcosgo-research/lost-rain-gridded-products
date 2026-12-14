"""CPC Unified monthly totals at every tested mask station, 1991-2024 (for drought percentiles).
One yearly file at a time, deleted after sampling unless it was already cached. Writes data/processed/cpc_1991_2024.npz."""
import os
import time

import netCDF4
import numpy as np

from extract_grids import ROOT, fetch, stations

RAW = os.path.join(ROOT, 'data', 'raw')
OUT = os.path.join(ROOT, 'data', 'processed', 'cpc_years')
st = stations()
LAT, LON = np.array([s[1] for s in st]), np.array([s[2] for s in st]) % 360
os.makedirs(OUT, exist_ok=True)
YR = range(1991, 2025)
for y in YR:
    o = os.path.join(OUT, f'{y}.npy')
    if os.path.exists(o):
        continue
    f = os.path.join(RAW, f'cpc_{y}.nc')
    cached = os.path.exists(f)
    if not cached:
        b = fetch(f'https://downloads.psl.noaa.gov/Datasets/cpc_global_precip/precip.{y}.nc')
        with open(f, 'wb') as h:
            h.write(b)
        time.sleep(3)
    with netCDF4.Dataset(f) as n:
        i = np.abs(np.asarray(n['lat'][:], 'f8')[None] - LAT[:, None]).argmin(1)
        j = np.abs((np.asarray(n['lon'][:], 'f8')[None] - LON[:, None] + 180) % 360 - 180).argmin(1)
        mm = np.array([d.month for d in netCDF4.num2date(n['time'][:], n['time'].units)])
        a = np.ma.filled(n['precip'][:].astype('f4'), np.nan)[:, i, j]
    a[a < 0] = np.nan
    r = np.full((len(st), 12), np.nan, 'f4')
    for m in range(1, 13):
        b = a[mm == m]
        ok = np.isfinite(b).sum(0)
        with np.errstate(invalid='ignore', divide='ignore'):
            r[:, m - 1] = np.where(ok >= 25, np.nansum(b, 0) / ok * len(b), np.nan)
    np.save(o, r)
    if not cached:
        os.remove(f)
    print(y, np.isfinite(r).all(1).sum(), flush=True)
a = np.stack([np.load(os.path.join(OUT, f'{y}.npy')) for y in YR], 1)
z = np.load(os.path.join(ROOT, 'data', 'processed', 'gauge_products.npz'))['cpc'].reshape(len(st), 9, 12)
print('agrees with the 2016-2024 extraction:', np.allclose(a[:, -9:], z, rtol=1e-3, atol=.01, equal_nan=True))
np.savez_compressed(os.path.join(ROOT, 'data', 'processed', 'cpc_1991_2024.npz'), station=[s[0] for s in st],
                    years=list(YR), cpc=a)
