"""Addendum 4: how often the CPC drop puts an affected station's cell in a drought category.
Writes results/drought/{pairs,categories,switches}.csv."""
import os

import numpy as np
import pandas as pd

from analyze_grid import OFF, P, ROOT, st
from analyze_tail import diff

R = os.path.join(ROOT, 'results', 'drought')
LEV = {'D1+': 20, 'D2+': 10, 'D3+': 5}

if __name__ == '__main__':
    os.makedirs(R, exist_ok=True)
    z = np.load(os.path.join(P, 'cpc_1991_2024.npz'))
    assert list(z['station']) == list(st.station)
    yr, a = list(z['years']), z['cpc'].sum(2)                 # NaN unless 12 valid months
    base = a[:, :yr.index(2020) + 1]
    ok = np.isfinite(base).sum(1) >= 25

    def pct(i, v):
        b = base[i][np.isfinite(base[i])]
        return 100 * ((b < v).sum() + .5 * (b == v).sum() + .5) / (len(b) + 1)

    t = pd.read_csv(os.path.join(ROOT, 'results', 'grid', 'tail_pairs.csv'), dtype={'station': str}, keep_default_na=False)
    t = t[t['product'] == 'CPC Unified'].copy()
    for c in ('vs_chirp', 'vs_era5'):
        t[c] = t[c].astype(float)
    ix = {s: i for i, s in enumerate(st.station)}
    t['i'] = t.station.map(ix)
    t = t[ok[t.i]]
    t['mm'] = [a[i, yr.index(y)] for i, y in zip(t.i, t.year)]
    t['median_1991_2020'] = np.nanmedian(base[t.i], 1)
    t['pct'] = [pct(i, v) for i, v in zip(t.i, t.mm)]
    for c in ('vs_chirp', 'vs_era5'):
        t['pct_fixed_' + c] = [pct(i, (v + OFF) / np.exp(e) - OFF) for i, v, e in zip(t.i, t.mm, t[c])]
    for k, v in LEV.items():
        t[k] = (t.pct <= v).astype(int)
    t.drop(columns='i').to_csv(os.path.join(R, 'pairs.csv'), index=False, float_format='%.5g')
    cat, sw = [], []
    for s, q in {'all': t, '2023': t[t.year == 2023], '2024': t[t.year == 2024]}.items():
        for k in LEV:
            x, c, lo, hi = diff(q, k)
            cat.append(dict(sample=s, category=k, n_affected=int(q.affected.sum()), n_clean=int((1 - q.affected).sum()),
                            share_affected=x, share_clean=c, diff=x - c, lo=lo, hi=hi))
    for c in ('vs_chirp', 'vs_era5'):
        for k, v in LEV.items():
            t['false'] = ((t.pct <= v) & (t['pct_fixed_' + c] > v)).astype(int)
            t['hidden'] = ((t.pct > v) & (t['pct_fixed_' + c] <= v)).astype(int)
            for w in ('false', 'hidden'):
                x, n, lo, hi = diff(t, w)
                sw.append(dict(reference=c, category=k, switch=w, count_affected=int(t[t.affected == 1][w].sum()),
                               share_affected=x, share_clean=n, diff=x - n, lo=lo, hi=hi))
    cat, sw = pd.DataFrame(cat), pd.DataFrame(sw)
    cat.to_csv(os.path.join(R, 'categories.csv'), index=False, float_format='%.5g')
    sw.to_csv(os.path.join(R, 'switches.csv'), index=False, float_format='%.5g')
    print(cat.round(3).to_string()); print(sw.round(3).to_string())
