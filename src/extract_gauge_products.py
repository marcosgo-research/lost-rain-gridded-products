"""Sample CPC Unified (0.5 deg daily -> monthly, 2016-2024) and GPCC Monitoring v2022 (1 deg monthly,
2016-2024, with its gauge count) at the cell of every tested mask station.
Writes data/processed/gauge_products.npz: cpc[station, month], cpc_days, gpcc, gpcc_n and month labels."""
import gzip
import os
import urllib.request

import netCDF4
import numpy as np

from extract_grids import ROOT, fetch, stations

RAW = os.path.join(ROOT, 'data', 'raw')
st = stations()
lat, lon = np.array([s[1] for s in st]), np.array([s[2] for s in st]) % 360
MON = [(y, m) for y in range(2016, 2025) for m in range(1, 13)]
cpc, days, gp, gn = (np.full((len(st), len(MON)), np.nan, 'f4') for _ in range(4))


def local(name, url):
    f = os.path.join(RAW, name)
    if not os.path.exists(f):
        open(f + '.tmp', 'wb').write(fetch(url))
        os.replace(f + '.tmp', f)
    return f


def idx(ax, v, periodic=False):
    ax = np.asarray(ax, 'f8')
    if periodic:
        d = np.abs((ax[None] - v[:, None] + 180) % 360 - 180)
    else:
        d = np.abs(ax[None] - v[:, None])
    return d.argmin(1)


os.makedirs(RAW, exist_ok=True)
for y in range(2016, 2025):
    f = local(f'cpc_{y}.nc', f'https://downloads.psl.noaa.gov/Datasets/cpc_global_precip/precip.{y}.nc')
    with netCDF4.Dataset(f) as n:
        i, j = idx(n['lat'][:], lat), idx(n['lon'][:], lon, True)
        t = netCDF4.num2date(n['time'][:], n['time'].units)
        mm = np.array([d.month for d in t])
        a = np.ma.filled(n['precip'][:].astype('f4'), np.nan)[:, i, j]
    a[a < 0] = np.nan
    for m in range(1, 13):
        k, b = MON.index((y, m)), a[mm == m]
        days[:, k] = np.isfinite(b).sum(0)
        cpc[:, k] = np.where(days[:, k] >= 25, np.nanmean(np.where(np.isfinite(b), b, np.nan), 0) * len(b), np.nan)
    print('cpc', y, np.isfinite(cpc[:, MON.index((y, 1))]).sum(), flush=True)

G = 'https://opendata.dwd.de/climate_environment/GPCC/monitoring_v2022/{y}/monitoring_v2022_10_{y}_{m:02d}.nc.gz'
shown = False
for y in range(2016, 2025):
    for m in range(1, 13):
        b = gzip.decompress(b) if (b := fetch(G.format(y=y, m=m)))[:2] == b'\x1f\x8b' else b
        with netCDF4.Dataset('mem', memory=b) as n:
            if not shown:
                print({k: (v.dimensions, getattr(v, 'long_name', '')) for k, v in n.variables.items()}, flush=True)
                shown = True
            p = next(k for k in n.variables if k in ('p', 'precip'))
            s = next(k for k in n.variables if k in ('s', 'numgauge', 'gauge'))
            i, j = idx(n['lat'][:], lat), idx(np.asarray(n['lon'][:]) % 360, lon, True)
            k = MON.index((y, m))
            v = np.ma.filled(np.ma.squeeze(n[p][:]).astype('f4'), np.nan)[i, j]
            gp[:, k] = np.where(v < 0, np.nan, v)
            gn[:, k] = np.ma.filled(np.ma.squeeze(n[s][:]).astype('f4'), np.nan)[i, j]
    print('gpcc', y, np.isfinite(gp[:, k]).sum(), flush=True)
np.savez_compressed(os.path.join(ROOT, 'data', 'processed', 'gauge_products.npz'),
                    station=[s[0] for s in st], months=MON, cpc=cpc, cpc_days=days, gpcc=gp, gpcc_n=gn)
