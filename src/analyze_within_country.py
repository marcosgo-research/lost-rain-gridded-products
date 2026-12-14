"""Within-country-year versions of the 2019-baseline severe drops and of the drought categories.
Writes results/decisive/within_country_2019base.csv and results/drought/within_country.csv."""
import os

import pandas as pd

from analyze_decisive import ROOT, strat


def table(t, cols, **k):
    n, m, (lo, hi) = strat(t, cols)
    return [dict(measure=c, n_affected=n, estimate=x, lo=l, hi=u, raw_affected=t[t.affected == 1][c].mean(),
                 raw_clean=t[t.affected == 0][c].mean(), **k) for c, x, l, u in zip(cols, m, lo, hi)]


res = []
p = pd.read_csv(os.path.join(ROOT, 'results', 'grid', 'tail_pairs.csv'), dtype={'station': str}, keep_default_na=False)
for n, t in p.groupby('product'):
    res += table(t, ['drop', 'rise'], product=n)
res = pd.DataFrame(res)
res.to_csv(os.path.join(ROOT, 'results', 'decisive', 'within_country_2019base.csv'), index=False, float_format='%.5g')
print(res.round(3).to_string())
d = pd.read_csv(os.path.join(ROOT, 'results', 'drought', 'pairs.csv'), dtype={'station': str}, keep_default_na=False)
for k, v in (('D1+', 20), ('D2+', 10), ('D3+', 5)):
    d['false_' + k] = ((d.pct <= v) & (d.pct_fixed_vs_chirp > v) & (d.pct_fixed_vs_era5 > v)).astype(int)
    d['hidden_' + k] = ((d.pct > v) & (d.pct_fixed_vs_chirp <= v) & (d.pct_fixed_vs_era5 <= v)).astype(int)
r = pd.DataFrame(table(d, [c for c in d if c.startswith(('D1', 'D2', 'D3', 'false_', 'hidden_'))]))
r['count_affected'] = [int(d[d.affected == 1][c].sum()) for c in r.measure]
r.to_csv(os.path.join(ROOT, 'results', 'drought', 'within_country.csv'), index=False, float_format='%.5g')
print(r.round(3).to_string())
