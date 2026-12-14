"""Exploratory tests T1 and T2 of addendum 3: severe drops (below 80 % of controls against CHIRP v3 AND ERA5),
affected against clean stations run through the same estimator, and by what the GTS feed did.
Writes results/grid/tail_pairs.csv and tail_shares.csv."""
import os

import numpy as np
import pandas as pd

from analyze_era5 import era5
from analyze_grid import KCLEAN, OFF, P, R, YEARS, annual, did, dist, flag, gauge_annual, st

rng = np.random.default_rng(0)
Y = {y: k for k, y in enumerate(YEARS)}
DN, UP = np.log(.8), np.log(1.25)


def cases(y):
    """(index, affected?, clean controls by distance); a clean station never controls itself."""
    aff = np.flatnonzero((flag[y] == 'yes').values)
    allclean = np.flatnonzero(((flag[2019] == 'no') & (flag[y] == 'no')).values)
    clean = np.array([c for c in allclean if dist(c, aff).min() > KCLEAN])
    for i in np.flatnonzero(((flag[2019] == 'no') & (flag[y] == 'yes')).values):
        d = dist(i, clean)
        yield i, 1, clean[np.argsort(d)], np.sort(d)
    for i in clean:
        c = clean[clean != i]
        d = dist(i, c)
        yield i, 0, c[np.argsort(d)], np.sort(d)


def diff(t, col):
    """share among affected minus share among clean, resampling 5-degree blocks jointly."""
    b, u = pd.factorize(t.block)
    f = lambda k: np.bincount(b, k, minlength=len(u))
    a = t.affected.values
    n1, s1, n0, s0 = f(a), f(a * t[col]), f(1 - a), f((1 - a) * t[col])
    k = rng.integers(0, len(u), (4000, len(u)))
    d = s1[k].sum(1) / n1[k].sum(1) - s0[k].sum(1) / n0[k].sum(1)
    return s1.sum() / n1.sum(), s0.sum() / n0.sum(), *np.percentile(d, [2.5, 97.5])


if __name__ == '__main__':
    prod = {'CPC Unified': gauge_annual('cpc'), 'GPCC Monitoring': gauge_annual('gpcc'),
            'CHIRPS v3': annual('chirps3'), 'CHIRPS v2': annual('chirps2')}
    c3 = annual('chirp3')[:, :, 0]
    e = {y: era5(y) for y in (2019, 2023, 2024)}
    x = pd.read_csv(os.path.join(P, 'chirps_inputs.csv.gz'), dtype={'station': str}, low_memory=False)
    x = x[(x.version == 'v3') & (x.source == 'gts_daily') & (x.dist_km <= 3) & (x.value >= 0)]
    x = x.sort_values('dist_km').drop_duplicates(['station', 'year', 'month'])
    g = x.groupby(['station', 'year']).value.agg(['sum', 'size'])
    g = g[g['size'] >= 10]['sum'].unstack()
    out = []
    for y in (2023, 2024):
        C = list(cases(y))
        gr = (g[y] / g[2019]).reindex(st.station).values
        for n, a in prod.items():
            a = a[:, :, 0]
            dc = np.log((a[:, Y[y]] + OFF) / (c3[:, Y[y]] + OFF)) - np.log((a[:, Y[2019]] + OFF) / (c3[:, Y[2019]] + OFF))
            de = np.log((a[:, Y[y]] + OFF) / (e[y] + OFF)) - np.log((a[:, Y[2019]] + OFF) / (e[2019] + OFF))
            de = np.where(np.isfinite(dc), de, np.nan)
            for i, aff, cand, d in C:
                out.append(dict(product=n, station=st.station[i], name=st['name'].iloc[i], cc=st.cc[i], year=y, affected=aff,
                                vs_chirp=did(dc, i, cand, d)[0], vs_era5=did(de, i, cand, d)[0], gts_ratio=gr[i],
                                block=int(np.floor(st.lat[i] / 5) * 1000 + np.floor(st.lon[i] / 5))))
    t = pd.DataFrame(out).dropna(subset=['vs_chirp', 'vs_era5'])
    t['drop'] = ((t.vs_chirp < DN) & (t.vs_era5 < DN)).astype(int)
    t['rise'] = ((t.vs_chirp > UP) & (t.vs_era5 > UP)).astype(int)
    t.to_csv(os.path.join(R, 'tail_pairs.csv'), index=False, float_format='%.5g')
    res = []
    for n, h in t.groupby('product'):
        for s, q in {'all': h, '2023': h[h.year == 2023], '2024': h[h.year == 2024], 'outside US': h[h.cc != 'US']}.items():
            for col in ('drop', 'rise'):
                a, c, lo, hi = diff(q, col)
                res.append(dict(product=n, sample=s, what=col, n_affected=int(q.affected.sum()), n_clean=int((1 - q.affected).sum()),
                                share_affected=a, share_clean=c, diff=a - c, lo=lo, hi=hi))
    res = pd.DataFrame(res)
    res.to_csv(os.path.join(R, 'tail_shares.csv'), index=False, float_format='%.5g')
    print(res.round(3).to_string())
    h = t[(t['product'] == 'CPC Unified')].copy()
    h['gts'] = np.select([h.gts_ratio < .6, h.gts_ratio >= .6], ['GTS lost rain', 'GTS kept rain'], 'no GTS series')
    m = h.groupby(['affected', 'gts']).agg(n=('drop', 'size'), drops=('drop', 'sum'), share=('drop', 'mean'), rise=('rise', 'mean'),
                                           mean_vs_chirp=('vs_chirp', 'mean'), mean_vs_era5=('vs_era5', 'mean')).round(3)
    m.to_csv(os.path.join(R, 'tail_gts.csv'))
    print(m)
    z = h[(h.affected == 1) & (h['drop'] == 1)]
    print('severe CPC drops, affected:', len(z), 'station-years,', z.station.nunique(), 'stations;', z.cc.value_counts().to_dict())
