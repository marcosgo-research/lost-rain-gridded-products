"""Checks added after the second review, quoted in the text. Run after paper_numbers.py (about 5 minutes).
Writes results/paper_checks.json."""
import json
import os

import numpy as np
import pandas as pd
from scipy.stats import fisher_exact

import analyze_decisive as ad
import analyze_grid as ag
from analyze_era5 import era5

ROOT, S = ag.ROOT, {'station': str}
out = {}

# CHIRPS blend: every affected station-year, used or not
s = pd.read_csv(os.path.join(ROOT, 'results', 'inputs', 'status.csv'), dtype=S, keep_default_na=False)
for v, g in s.groupby('version'):
    n = g.status.value_counts()
    out['blend_' + v] = dict(n.to_dict(), total=len(g), in_blend_affected_year=int(n.get('stays', 0) + n.get('enters', 0)))

# GTS feed and severe CPC drops
t = pd.read_csv(os.path.join(ROOT, 'results', 'grid', 'tail_pairs.csv'), dtype=S, keep_default_na=False)
t = t[t['product'] == 'CPC Unified'].copy()
t['gts_ratio'] = pd.to_numeric(t.gts_ratio, errors='coerce')
for a, lab in ((1, 'affected'), (0, 'clean')):
    g = t[(t.affected == a) & t.gts_ratio.notna()]
    lost, kept = g[g.gts_ratio < .6], g[g.gts_ratio >= .6]
    tab = [[int(x['drop'].sum()), int((1 - x['drop']).sum())] for x in (lost, kept)]
    out['gts_' + lab] = dict(lost=[tab[0][0], len(lost)], kept=[tab[1][0], len(kept)], fisher_p=round(float(fisher_exact(tab)[1]), 4))
    if not a:
        c = ag.annual('chirp3')[:, :, 0]
        ix = {k: i for i, k in enumerate(ag.st.station)}
        e = {y: era5(y) for y in (2019, 2023, 2024)}
        i = lost.station.map(ix).values
        y = lost.year.values
        rc = [c[j, k - 2016] / c[j, 3] for j, k in zip(i, y)]
        re = [e[k][j] / e[2019][j] for j, k in zip(i, y)]
        out['gts_clean_lost_reference_change_pct'] = dict(chirp=round(100 * (float(np.median(rc)) - 1), 1), era5=round(100 * (float(np.median(re)) - 1), 1))

# CPC against gauges alone
g = pd.read_csv(os.path.join(ROOT, 'results', 'grid', 'gauge_pairs_products.csv'), dtype=S, keep_default_na=False)
g = g[g['product'] == 'CPC Unified']
out['cpc_vs_gauge_below_20pct'] = {k: [int((h.change.astype(float) < np.log(.8)).sum()), len(h)] for k, h in g.groupby('affected')}

# Monte Carlo error of the decisive interval: 40 other seeds
d = pd.read_csv(os.path.join(ROOT, 'results', 'decisive', 'pairs_cpc_unified.csv'), dtype=S, keep_default_na=False)
orig, lows = ad.draws, []
for k in range(1, 41):
    ad.draws = lambda u, seed=k: ag.draws(u, seed=seed)
    _, _, (lo, hi) = ad.strat(d, ['net_drop'])
    lows.append(100 * lo[0])
ad.draws = orig
out['net_drop_lower_limit_40_seeds'] = dict(mean=round(float(np.mean(lows)), 3), sd=round(float(np.std(lows, ddof=1)), 3),
                                            min=round(min(lows), 3), max=round(max(lows), 3), below_zero=int(sum(x < 0 for x in lows)))

# recovery: medians over the station-years that enter the within-country test
clean = lambda y: (ad.F[2019] == 'no') & (ad.F[y] == 'no')
ref = {'chirp': ag.annual('chirp3')[:, :, 0]}
e = np.full_like(ref['chirp'], np.nan)
for y in (2016, 2017, 2018, 2019, 2023, 2024):
    e[:, ad.Y[y]] = era5(y)
e[~np.isfinite(ref['chirp'][:, 0])] = np.nan
ref['era5'] = e
v = ad.pairs(ag.gauge_annual('cpc')[:, :, 0], ref, lambda y: (ad.F[2019] == 'yes') & (ad.F[y] == 'no'), clean).dropna()
k = v[v.affected == 0].groupby(['cc', 'year']).size().rename('n0')
w = v[v.affected == 1].join(k, on=['cc', 'year'], how='inner')
out['recovery_median_pct'] = dict(n=len(w), **{r: round(100 * float(np.expm1((w['yr_' + r] - w['pl_' + r]).median())), 1) for r in ref})

m = pd.read_csv(os.path.join(ag.P, 'station_year_mask.csv'), dtype=S, keep_default_na=False)
out['mask_country_codes_2020_2022'] = sorted(m[m.year.astype(int).between(2020, 2022)].cc.unique())
json.dump(out, open(os.path.join(ROOT, 'results', 'paper_checks.json'), 'w'), indent=1)
print(json.dumps(out, indent=1))
