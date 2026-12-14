"""Sample monthly CHIRPS/CHIRP v2 and v3 grids at every tested mask station and in distance rings.

Each grid is downloaded to memory, sampled and discarded. Resumable: one .npy per product-month.
Usage: extract_grids.py [year,year,...] [workers]   (default 2016-2024, 2 workers; 1 worker pauses between files)
"""
import csv
import gzip
import os
import sys
import time
import urllib.request
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np
from rasterio.io import MemoryFile
from rasterio.transform import from_origin

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'processed', 'grid_samples')
U = 'https://data.chc.ucsb.edu/products/'
URL = {
    'chirps3': U + 'CHIRPS/v3.0/monthly/global/tifs/chirps-v3.0.{y}.{m:02d}.tif',
    'chirp3': U + 'CHIRP/v3.0/monthly/global/tifs/chirp-v3.0.{y}.{m:02d}.tif',
    'chirps2': U + 'CHIRPS/v2.0/global_monthly/tifs/chirps-v2.0.{y}.{m:02d}.tif.gz',
    'chirp2': U + 'CHIRP/v2.0/monthly/CHIRP.{y}.{m:02d}.tif',
}
# Top latitude of each product; all are 0.05 degree, 7200 columns from 180W.
TOP = {'chirps3': 60, 'chirp3': 60, 'chirps2': 50, 'chirp2': 50}
EDGES = [0, 10, 25, 50, 100, 150]  # km


def stations():
    with open(os.path.join(ROOT, 'data', 'processed', 'stations.csv'), encoding='utf-8') as f:
        return [(r['station'], float(r['lat']), float(r['lon'])) for r in csv.DictReader(f)]


def fetch(url):
    for k in range(5):
        try:
            with urllib.request.urlopen(url, timeout=300) as r:
                b, n = r.read(), r.headers.get('Content-Length')
            if n and len(b) != int(n):
                raise IOError('short read')
            return gzip.decompress(b) if url.endswith('.gz') else b
        except Exception:
            if k == 4:
                raise
            time.sleep(10 * (k + 1))


def sample(a, tr, st):
    """Columns: value of the station's cell, then the mean of each ring; NaN where no valid cell."""
    res = tr.a
    out = np.full((len(st), len(EDGES)), np.nan, 'f4')
    H, W = a.shape
    dr = int(150 / 111.2 / res) + 1
    for i, (_, lat, lon) in enumerate(st):
        r, c = int(np.floor((tr.f - lat) / res)), int(np.floor((lon - tr.c) / res)) % W
        if not 0 <= r < H:
            continue
        out[i, 0] = a[r, c]
        dc = int(dr / max(np.cos(np.radians(lat)), .3)) + 1
        rr = np.arange(max(0, r - dr), min(H, r + dr + 1))
        cc = np.arange(c - dc, c + dc + 1)
        w = a[rr[0]:rr[-1] + 1][:, cc % W]
        y = (tr.f - (rr + .5) * res - lat) * 111.2
        x = tr.c + (cc + .5) * res - lon
        x = ((x + 180) % 360 - 180) * 111.2 * np.cos(np.radians(lat))
        d = np.hypot(y[:, None], x[None, :])
        ok = np.isfinite(w)
        b = np.digitize(d[ok], EDGES) - 1
        n = np.bincount(b, minlength=6)[:5]
        s = np.bincount(b, w[ok], minlength=6)[:5]
        with np.errstate(invalid='ignore', divide='ignore'):
            out[i, 1:] = np.where(n > 0, s / n, np.nan)
    return out


def job(p, y, m):
    f = os.path.join(OUT, f'{p}_{y}{m:02d}.npy')
    if os.path.exists(f):
        return f, 'cached'
    with MemoryFile(fetch(URL[p].format(y=y, m=m))) as mf, mf.open() as ds:
        a, tr = ds.read(1).astype('f4'), ds.transform
    top = TOP[p]
    assert a.shape == (top * 40, 7200), (p, y, m, a.shape)
    step = 0.05000000074505806   # the step stored in every georeferenced file; decides cell-edge stations
    want = from_origin(-180, top, step, step)
    if tr.is_identity:          # CHIRP v3 2024-10 and 2024-11 are published without georeference
        print('no georeference, grid assumed:', p, y, m, flush=True)
    else:
        assert tr.almost_equals(want, 1e-12), (p, y, m, tr)
    tr = want
    a[a < -90] = np.nan
    o = sample(a, tr, stations())
    np.save(f + '.tmp.npy', o)
    os.replace(f + '.tmp.npy', f)
    return f, f'{np.isfinite(o[:, 0]).sum()} cells'


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    yrs = [int(v) for v in sys.argv[1].split(',')] if len(sys.argv) > 1 else range(2016, 2025)
    jobs = [(p, y, m) for y in yrs for m in range(1, 13) for p in URL]
    nw = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    bad = 0
    if nw == 1:
        for j in jobs:
            print(*job(*j), flush=True)
            time.sleep(5)
        sys.exit(0)
    with ProcessPoolExecutor(nw) as ex:
        fu = {ex.submit(job, *j): j for j in jobs}
        for k, q in enumerate(as_completed(fu), 1):
            try:
                print(k, len(jobs), *q.result(), flush=True)
            except Exception as e:
                bad += 1
                print('FAILED', fu[q], repr(e)[:150], flush=True)
    sys.exit(bool(bad))
