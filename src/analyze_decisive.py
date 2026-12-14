"""Addendum 5: do severe CPC drops appear with the loss? Baseline 2016-2018, two references, within country-year.
Also the reverse test (affected in 2019, clean later) and the split by zeros / missing days.
Writes results/decisive/{pairs_*,tests,recovery}.csv."""
import os
import sys

import numpy as np
import pandas as pd

from analyze_era5 import era5
from analyze_grid import KCLEAN, OFF, P, ROOT, YEARS, annual, did, dist, draws, flag, gauge_annual, st

R = os.path.join(ROOT, 'results', 'decisive')
Y = {y: k for k, y in enumerate(YEARS)}
DN, UP = np.log(.8), np.log(1.25)
BLOCK = (np.floor(st.lat / 5) * 1000 + np.floor(st.lon / 5)).astype(int).values
mask = pd.read_csv(os.path.join(P, 'station_year_mask.csv'), dtype={'station': str}, low_memory=False)
MOSTLY = mask.set_index(['station', 'year']).lost_mostly.to_dict()
F = {y: flag[y].values for y in (2019, 2023, 2024)}


def strat(t, cols):
    """Mean over affected rows of (own value - clean mean of the same country and year), for each column;
    blocks of 5 degrees are resampled jointly for affected and clean stations. A country-year left without
    clean or without affected rows in a resample leaves that resample."""
    t = t.reset_index(drop=True)
    s = pd.factorize(t.cc + t.year.astype(str))[0]
    a = t.affected.values == 1
    keep = np.isin(s, np.intersect1d(s[a], s[~a]))
    t, a = t[keep], a[keep]
    s = np.unique(s[keep], return_inverse=True)[1]
    b, u = pd.factorize(t.block)
    S, U = s.max() + 1, len(u)

    def cross(x):
        return np.bincount(b * S + s, x, minlength=U * S).reshape(U, S).astype('f8')
    N0, N1 = cross(~a), cross(a)
    V = [(cross(~a * t[c].values.astype(float)), cross(a * t[c].values.astype(float))) for c in cols]

    def est(w):
        n0, n1 = w @ N0, w @ N1
        g = (n0 > 0) & (n1 > 0)
        f = np.where(g, n1 / np.where(g, n0, 1), 0)
        d = (n1 * g).sum(1)
        return np.stack([((w @ c1) * g - f * (w @ c0)).sum(1) / d for c0, c1 in V], 1)
    d = np.concatenate([est(w) for w in draws(U)])
    return int(a.sum()), est(np.ones((1, U)))[0].tolist(), np.percentile(d, [2.5, 97.5], axis=0)


def pairs(prod, ref, treat, clean_of):
    """One row per treated and clean station-year: log change of product/ref against 2016-2018, for the
    later year ('yr') and for 2019 ('pl'), minus its nearest clean controls; '_own' is without controls."""
    out = []
    for y in (2023, 2024):
        T, C = np.flatnonzero(treat(y)), np.flatnonzero(clean_of(y))
        aff = np.flatnonzero(F[y] == 'yes')
        C = np.array([c for c in C if dist(c, aff).min() > KCLEAN])
        q = {r: np.log((prod + OFF) / (v + OFF)) for r, v in ref.items()}
        base = {r: np.mean([v[:, Y[k]] for k in (2016, 2017, 2018)], 0) for r, v in q.items()}
        D = {(w, r): v[:, Y[k]] - base[r] for r, v in q.items() for w, k in (('yr', y), ('pl', 2019))}
        for aff_, group in ((1, T), (0, C)):
            for i in group:
                c = C[C != i]
                d = dist(i, c)
                o = np.argsort(d)
                row = dict(station=st.station[i], cc=st.cc[i], year=y, affected=aff_, block=BLOCK[i])
                for (w, r), v in D.items():
                    row[f'{w}_{r}'], row[f'{w}_{r}_own'] = did(v, i, c[o], d[o])[0], v[i]
                out.append(row)
    return pd.DataFrame(out)


def tails(t, refs):
    for w in ('yr', 'pl'):
        k = [f'{w}_{r}' for r in refs]
        own = t[[c + '_own' for c in k]]
        t[w + '_drop'] = ((t[k] < DN).all(axis=1) & (own < 0).all(axis=1)).astype(int)
        t[w + '_rise'] = ((t[k] > UP).all(axis=1) & (own > 0).all(axis=1)).astype(int)
    t['net_drop'], t['net_rise'] = t.yr_drop - t.pl_drop, t.yr_rise - t.pl_rise
    return t


def main():
    os.makedirs(R, exist_ok=True)
    ref = {'chirp': annual('chirp3')[:, :, 0]}
    e = np.full_like(ref['chirp'], np.nan)
    try:
        for y in (2016, 2017, 2018, 2019, 2023, 2024):
            e[:, Y[y]] = era5(y)
    except FileNotFoundError:
        sys.exit('ERA5 2016-2018 is not complete yet')
    e[~np.isfinite(ref['chirp'][:, 0])] = np.nan               # the plan's domain, below 60 degrees
    ref['era5'] = e
    res, rec = [], []
    for name, a in {'CPC Unified': gauge_annual('cpc'), 'CHIRPS v3': annual('chirps3'),
                    'CHIRPS v2': annual('chirps2'), 'GPCC Monitoring': gauge_annual('gpcc')}.items():
        a = a[:, :, 0]
        clean = lambda y: (F[2019] == 'no') & (F[y] == 'no')
        t = tails(pairs(a, ref, lambda y: (F[2019] == 'no') & (F[y] == 'yes'), clean).dropna().copy(), ref)
        t['lost_mostly'] = [MOSTLY.get((s, y)) if f else '' for s, y, f in zip(t.station, t.year, t.affected)]
        for w in ('yr', 'pl'):
            t['mean_' + w] = t[[w + '_chirp', w + '_era5']].mean(axis=1)
        t['mean_net'] = t.mean_yr - t.mean_pl
        t.to_csv(os.path.join(R, 'pairs_' + name.lower().replace(' ', '_') + '.csv'), index=False, float_format='%.5g')
        cl = t.affected == 0
        subs = {'all': t, 'mostly zeros': t[cl | t.lost_mostly.astype(str).str.startswith('zero')],
                'mostly missing': t[cl | t.lost_mostly.astype(str).str.startswith('miss')],
                'without CA, IT': t[~t.cc.isin(['CA', 'IT'])], '2023': t[t.year == 2023], '2024': t[t.year == 2024]}
        cols = ['yr_drop', 'pl_drop', 'net_drop', 'yr_rise', 'pl_rise', 'net_rise', 'mean_yr', 'mean_pl', 'mean_net']
        for s, h in subs.items():
            if h.affected.sum() < 10:
                print('too few:', name, s, h.affected.sum())
                continue
            n, m, (lo, hi) = strat(h, cols)
            res += [dict(product=name, sample=s, measure=c, n_affected=n, estimate=x, lo=l, hi=u,
                         raw_affected=h[h.affected == 1][c].mean(), raw_clean=h[h.affected == 0][c].mean())
                    for c, x, l, u in zip(cols, m, lo, hi)]
        # reverse: affected in 2019, clean later; change from 2019 to the later year
        v = pairs(a, ref, lambda y: (F[2019] == 'yes') & (F[y] == 'no'), clean).dropna().copy()
        for r in ref:
            v['rec_' + r] = v['yr_' + r] - v['pl_' + r]
        k = v[['rec_chirp', 'rec_era5']]
        v['rec_rise'], v['rec_drop'] = (k > UP).all(axis=1).astype(int), (k < DN).all(axis=1).astype(int)
        v = tails(v, ref)                                      # pl_*: 2019, still affected; yr_*: later year, clean
        cols = ['rec_chirp', 'rec_era5', 'rec_rise', 'rec_drop', 'pl_drop', 'yr_drop']
        n, m, (lo, hi) = strat(v, cols)
        w = v[v.affected == 1]
        rec += [dict(product=name, measure=c, n=n, estimate=x, lo=l, hi=u, n_all=len(w), stations=w.station.nunique(),
                     median_affected=w[c].median()) for c, x, l, u in zip(cols, m, lo, hi)]
    res, rec = pd.DataFrame(res), pd.DataFrame(rec)
    res.to_csv(os.path.join(R, 'tests.csv'), index=False, float_format='%.5g')
    rec.to_csv(os.path.join(R, 'recovery.csv'), index=False, float_format='%.5g')
    print(res.round(3).to_string())
    print(rec.round(3).to_string())


if __name__ == '__main__':
    main()
