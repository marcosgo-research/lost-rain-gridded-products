"""What CHIRPS ingests at stations that lose rain days, and whether they stay in its blend.

Entry: months in the list of used stations (a used station within 3 km), treated against the same
matched clean controls as the grid analysis. Values: annual sum each source holds, same station, 2019 vs the
affected year. Status per treated station-year: stays (used >= 6 months in both years), leaves
(>= 6 in 2019 only), enters, never. Run after analyze_grid.py to also split its effects by status.
v3's months without a published list are excluded from both years.
Writes results/inputs/{entry,values,status,effects_by_status}.csv."""
import os

import numpy as np
import pandas as pd

from analyze_grid import P, ROOT, boot, matches, st

R = os.path.join(ROOT, 'results', 'inputs')
TOL = 3.0
LIM = {'v2': 50, 'v3': 60}


def main():
    os.makedirs(R, exist_ok=True)
    u = pd.read_csv(os.path.join(P, 'chirps_used.csv.gz'), dtype={'station': str})
    gaps = [g.split()[:3] for g in open(os.path.join(P, 'chirps_used_missing.txt')) if g.startswith('used')]
    print('months without a used list:', gaps)
    u = u[u.dist_km <= TOL]
    bad = {(v, int(g.split('-')[1])) for _, v, g in gaps}          # drop that calendar month in every year
    u = u[[(v, m) not in bad for v, m in zip(u.version, u.month)]]
    nm = {v: 12 - sum(b[0] == v for b in bad) for v in LIM}
    cnt = u.groupby(['version', 'year', 'station']).size()

    def used(v, y):
        return cnt.loc[v, y].reindex(st.station).fillna(0).values / nm[v]

    entry, status = [], []
    for v, lim in LIM.items():
        u19 = used(v, 2019)
        for y in (2023, 2024):
            uy, pre = used(v, y), np.mean([used(v, k) for k in (2016, 2017, 2018)], 0)
            for i, cand, d in matches(y):
                if abs(st.lat[i]) >= lim:
                    continue
                c = cand[(d <= 1000) & (np.abs(st.lat.values[cand]) < lim)][:5]
                s = {(1, 1): 'stays', (1, 0): 'leaves', (0, 1): 'enters', (0, 0): 'never'}[
                    (int(u19[i] >= .5), int(uy[i] >= .5))]
                status.append(dict(version=v, station=st.station[i], cc=st.cc[i], year=y, used_2019=u19[i],
                                   used_year=uy[i], status=s))
                if len(c):
                    entry.append(dict(version=v, station=st.station[i], year=y, t_2019=u19[i], t_year=uy[i],
                                      c_2019=u19[c].mean(), c_year=uy[c].mean(),
                                      did=uy[i] - u19[i] - (uy[c] - u19[c]).mean(),
                                      placebo=u19[i] - pre[i] - (u19[c] - pre[c]).mean(),
                                      block=int(np.floor(st.lat[i] / 5) * 1000 + np.floor(st.lon[i] / 5))))
    entry, status = pd.DataFrame(entry), pd.DataFrame(status)
    entry.to_csv(os.path.join(R, 'entry.csv'), index=False, float_format='%.4g')
    status.to_csv(os.path.join(R, 'status.csv'), index=False, float_format='%.4g')
    for v, g in entry.groupby('version'):
        print(v, 'share of months used, treated/control 2019 -> year',
              g[['t_2019', 't_year', 'c_2019', 'c_year']].mean().round(3).to_dict(),
              'DiD', np.round(boot(g.did.values, g.block.values), 3),
              'placebo', np.round(boot(g.placebo.values, g.block.values), 3))
    print(status.groupby(['version', 'year', 'status']).size().unstack(fill_value=0))

    x = pd.read_csv(os.path.join(P, 'chirps_inputs.csv.gz'), dtype={'station': str}, low_memory=False)
    x = x[(x.dist_km <= TOL) & x.year.isin([2019, 2023, 2024]) & (x.value >= 0)]
    x = x.sort_values('dist_km').drop_duplicates(['station', 'version', 'year', 'month', 'source'])
    g = x.groupby(['version', 'source', 'station', 'year']).value.agg(['sum', 'size']).reset_index()
    g = g[g['size'] >= 10].pivot(index=['version', 'source', 'station'], columns='year', values='sum')
    val = []
    for y in (2023, 2024):
        M = list(matches(y))
        T = {st.station[i] for i, *_ in M}
        C = {st.station[j] for _, c, d in M for j in c[d <= 1000][:5]}
        for (v, s), h in g.groupby(level=[0, 1]):
            h = h.droplevel([0, 1])
            q = np.log((h[y] + 10) / (h[2019] + 10)).dropna()
            a, b = q[q.index.isin(T)], q[q.index.isin(C)]
            if len(a) >= 5:
                val.append(dict(version=v, source=s, year=y, n_treated=len(a), ratio_treated=np.exp(a.median()),
                                n_control=len(b), ratio_control=np.exp(b.median()) if len(b) else np.nan,
                                treated_below_half=(a < np.log(.5)).mean()))
    val = pd.DataFrame(val)
    val.to_csv(os.path.join(R, 'values.csv'), index=False, float_format='%.4g')
    print(val.round(3).to_string())

    f = os.path.join(ROOT, 'results', 'grid', 'pairs.csv')
    if os.path.exists(f):
        p = pd.read_csv(f, dtype={'station': str})
        p['version'] = p['product'].map({'CHIRPS v2': 'v2', 'CHIRPS v3': 'v3'})
        p = p.merge(status[['version', 'station', 'year', 'status']], on=['version', 'station', 'year'])
        out = []
        both = pd.concat([p.assign(sample='both'), p.assign(sample=p.year.astype(str))])
        for (v, r, s, yy), h in both.groupby(['version', 'ring', 'status', 'sample']):
            for w in ('effect', 'placebo'):
                m, lo, hi, n = boot(h[w].values, h.block.values)
                out.append(dict(version=v, ring=r, status=s, year=yy, what=w, n=n, mean_log=m, lo=lo, hi=hi))
        out = pd.DataFrame(out)
        out.to_csv(os.path.join(R, 'effects_by_status.csv'), index=False, float_format='%.4g')
        print(out[(out.ring == 'cell') & (out.n >= 5)].round(3).to_string())


if __name__ == '__main__':
    main()
