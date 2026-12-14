"""Sensitivity of the within-country excess of severe CPC drops to the minimum number of clean stations per
country-year. The committed analyses use no minimum (1). Writes results/decisive/stratum_rule.csv."""
import os

import pandas as pd

from analyze_decisive import ROOT, strat

a = pd.read_csv(os.path.join(ROOT, 'results', 'grid', 'tail_pairs.csv'), dtype={'station': str}, keep_default_na=False)
a = a[a['product'] == 'CPC Unified']
b = pd.read_csv(os.path.join(ROOT, 'results', 'decisive', 'pairs_cpc_unified.csv'), dtype={'station': str}, keep_default_na=False)
out = []
for lab, t, cols in (('2019 baseline', a, ['drop', 'rise']), ('2016-2018 baseline', b, ['yr_drop', 'pl_drop', 'net_drop', 'net_rise'])):
    n0 = t[t.affected == 0].groupby(['cc', 'year']).size().rename('n0')
    t = t.join(n0, on=['cc', 'year'])
    for m in (1, 3, 5, 10, 20):
        n, e, (lo, hi) = strat(t[t.n0 >= m].copy(), cols)
        out += [dict(baseline=lab, min_clean=m, measure=c, n_affected=n, estimate=x, lo=l, hi=u) for c, x, l, u in zip(cols, e, lo, hi)]
out = pd.DataFrame(out)
out.to_csv(os.path.join(ROOT, 'results', 'decisive', 'stratum_rule.csv'), index=False, float_format='%.5g')
print(out.round(3).to_string())
