"""Pre-specified grid analysis (docs/plan_investigacion.md): change in log(product / satellite-only CHIRP)
at stations that lose rain days, minus the change at nearby clean stations.
Writes results/grid/effects.csv (every estimate) and results/grid/pairs.csv (one row per treated station-year)."""
import os

import numpy as np
import pandas as pd

from extract_grids import ROOT

P = os.path.join(ROOT, 'data', 'processed')
R = os.path.join(ROOT, 'results', 'grid')
OFF = 10.0      # mm added to annual totals before the log
KMAX, NCTRL, KCLEAN = 1000, 5, 100
RINGS = ['cell', '0-10', '10-25', '25-50', '50-100', '100-150']
YEARS = range(2016, 2025)

st = pd.read_csv(os.path.join(P, 'stations.csv'), dtype={'station': str}, keep_default_na=False)
st[['lat', 'lon']] = st[['lat', 'lon']].astype(float)
mask = pd.read_csv(os.path.join(P, 'station_year_mask.csv'), dtype={'station': str}, low_memory=False)
mask = mask[(mask.tested == 1) & mask.station.isin(st.station)]
flag = mask.pivot(index='station', columns='year', values='affected').reindex(st.station)
share = mask.pivot(index='station', columns='year', values='share_lost').reindex(st.station)


def annual(prod):
    """station x year x ring annual totals; NaN unless all 12 months are valid."""
    out = []
    for y in YEARS:
        fs = [os.path.join(P, 'grid_samples', f'{prod}_{y}{m:02d}.npy') for m in range(1, 13)]
        if all(map(os.path.exists, fs)):
            out.append(np.sum([np.load(f) for f in fs], axis=0))
        else:
            print('INCOMPLETE, year left out:', prod, y)
            out.append(np.full((len(st), len(RINGS)), np.nan))
    return np.stack(out, 1)


def gauge_annual(key):
    z = np.load(os.path.join(P, 'gauge_products.npz'))
    assert list(z['station']) == list(st.station)
    a = z[key].reshape(len(st), len(YEARS), 12).sum(2)
    return np.repeat(a[:, :, None], len(RINGS), 2)


def dist(i, js):
    la, lo = np.radians(st.lat.values), np.radians(st.lon.values)
    h = np.sin((la[js] - la[i]) / 2) ** 2 + np.cos(la[i]) * np.cos(la[js]) * np.sin((lo[js] - lo[i]) / 2) ** 2
    return 2 * 6371 * np.arcsin(np.sqrt(h))


def matches(y):
    """treated index -> up to NCTRL nearest clean controls, per the plan."""
    aff = np.flatnonzero((flag[y] == 'yes').values)
    clean = np.flatnonzero(((flag[2019] == 'no') & (flag[y] == 'no')).values)
    clean = np.array([c for c in clean if dist(c, aff).min() > KCLEAN])
    for i in np.flatnonzero(((flag[2019] == 'no') & (flag[y] == 'yes')).values):
        d = dist(i, clean)
        yield i, clean[np.argsort(d)], np.sort(d)


def did(delta, i, cand, d):
    """treated change minus the mean change of the nearest usable controls."""
    if not np.isfinite(delta[i]):
        return np.nan, 0
    c = cand[(d <= KMAX) & np.isfinite(delta[cand])][:NCTRL]
    return (delta[i] - delta[c].mean(), len(c)) if len(c) else (np.nan, 0)


def draws(u, n=100_000, chunk=5_000, seed=0):
    """Counts of each of u blocks in n bootstrap resamples, in chunks; the same seed for every estimate."""
    r = np.random.default_rng(seed)
    for _ in range(n // chunk):
        k = r.integers(0, u, (chunk, u)) + u * np.arange(chunk)[:, None]
        yield np.bincount(k.ravel(), minlength=u * chunk).reshape(chunk, u).astype('f8')


def boot(v, block, level=95):
    """mean with its interval from resampling 5-degree blocks."""
    ok = np.isfinite(v)
    v, block = v[ok], block[ok]
    if len(v) < 5:
        return np.nan, np.nan, np.nan, len(v)
    _, b = np.unique(block, return_inverse=True)
    s, c = np.bincount(b, v), np.bincount(b)
    m = np.concatenate([(w @ s) / (w @ c) for w in draws(len(s))])
    q = (100 - level) / 2
    return v.mean(), *np.percentile(m, [q, 100 - q]), len(v)


def main():
    os.makedirs(R, exist_ok=True)
    ref = {'3': annual('chirp3'), '2': annual('chirp2')}
    prod = {'CHIRPS v3': (annual('chirps3'), ref['3']), 'CHIRPS v2': (annual('chirps2'), ref['2']),
            'CPC Unified': (gauge_annual('cpc'), ref['3']), 'GPCC Monitoring': (gauge_annual('gpcc'), ref['3'])}
    Y = {y: k for k, y in enumerate(YEARS)}
    M = {y: list(matches(y)) for y in (2023, 2024)}
    out = []
    for name, (a, c) in prod.items():
        lr = np.log((a + OFF) / (c + OFF))
        for r, ring in enumerate(RINGS):
            if ring != 'cell' and not name.startswith('CHIRPS'):
                continue
            pre = lr[:, [Y[2016], Y[2017], Y[2018]], r].mean(1)
            for y in M:
                for i, cand, d in M[y]:
                    e, n = did(lr[:, Y[y], r] - lr[:, Y[2019], r], i, cand, d)
                    pl, _ = did(lr[:, Y[2019], r] - pre, i, cand, d)
                    out.append(dict(product=name, ring=ring, station=st.station[i], cc=st.cc[i], lat=st.lat[i],
                                    lon=st.lon[i], year=y, share_lost=share[y].iloc[i], effect=e, placebo=pl,
                                    controls=n, mm_2019=a[i, Y[2019], r], mm_year=a[i, Y[y], r],
                                    ref_2019=c[i, Y[2019], r], ref_year=c[i, Y[y], r]))
    t = pd.DataFrame(out)
    t['block'] = (np.floor(t.lat / 5) * 1000 + np.floor(t.lon / 5)).astype(int)
    t.to_csv(os.path.join(R, 'pairs.csv'), index=False, float_format='%.5g')
    res = []
    for (p, ring), g in t.groupby(['product', 'ring'], sort=False):
        subs = {'all': g, 'outside US': g[g.cc != 'US'], 'US': g[g.cc == 'US'],
                'loss 30-50%': g[g.share_lost < .5], 'loss >=50%': g[g.share_lost >= .5],
                '2023': g[g.year == 2023], '2024': g[g.year == 2024]}
        for s, h in subs.items():
            for what in ('effect', 'placebo'):
                m, lo, hi, n = boot(h[what].values, h.block.values)
                res.append(dict(product=p, ring=ring, sample=s, what=what, n=n, mean_log=m, lo=lo, hi=hi,
                                pct=100 * np.expm1(m), pct_lo=100 * np.expm1(lo), pct_hi=100 * np.expm1(hi),
                                median_log=h[what].median()))
    res = pd.DataFrame(res)
    res.to_csv(os.path.join(R, 'effects.csv'), index=False, float_format='%.5g')
    print(res[(res.ring == 'cell')].round(3).to_string())
    print(res[(res['sample'] == 'all')].round(3).to_string())


if __name__ == '__main__':
    main()
