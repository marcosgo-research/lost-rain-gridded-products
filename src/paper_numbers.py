"""Every number quoted in the paper that is not already a row of a results table.
Run after the analyze_*.py scripts. Writes results/paper_numbers.json."""
import json
import os

import numpy as np
import pandas as pd

from analyze_grid import P, ROOT, boot, flag, matches, st

G = os.path.join(ROOT, 'results', 'grid')
S = {'station': str}
out = {}


def ci(v, block, level=95):
    m, lo, hi, n = boot(np.asarray(v, float), np.asarray(block), level)
    return [round(float(x), 5) for x in (m, lo, hi)] + [n]


# sample
for y in (2023, 2024):
    out[f'clean2019_affected{y}'] = len(list(matches(y)))
below = st.lat.abs().values < 60
T = {y: ((flag[2019] == 'no') & (flag[y] == 'yes')).values & below for y in (2023, 2024)}
out['treated_stations_below60'] = int((T[2023] | T[2024]).sum())
out['treated_station_years_below60'] = int(T[2023].sum() + T[2024].sum())
out['treated_both_years_below60'] = int((T[2023] & T[2024]).sum())
out['clean_stations_below60'] = {y: int((((flag[2019] == 'no') & (flag[y] == 'no')).values & below).sum()) for y in (2023, 2024)}

# average effect against CHIRP v3 (v2 for CHIRPS v2), 95 % and Bonferroni 98.75 % for four products
p = pd.read_csv(os.path.join(G, 'pairs.csv'), dtype=S, keep_default_na=False)
p = p[p.ring == 'cell']
for c in ('effect', 'placebo'):
    p[c] = pd.to_numeric(p[c], errors='coerce')
for n, g in p.groupby('product'):
    e = g.effect.dropna().sort_values()
    out['mean_' + n] = dict(ci95=ci(g.effect, g.block), ci9875=ci(g.effect, g.block, 98.75), placebo=(
        ci(g.placebo, g.block) if g.placebo.notna().any() else None), median=round(float(e.median()), 4),
        share_negative=round(float((e < 0).mean()), 3), without_10_lowest=round(float(e.iloc[10:].mean()), 4))

# the same station-years against ERA5 (the plan's domain, below 60 degrees)
q = pd.read_csv(os.path.join(G, 'era5_pairs.csv'), dtype=S, keep_default_na=False)
q['effect'] = pd.to_numeric(q.effect, errors='coerce')
for n, g in q.groupby('product'):
    g = g.assign(lat=g.station.map(dict(zip(st.station, st.lat))))
    out['era5_' + n] = dict(all_latitudes=ci(g.effect, g.block))
    if n.startswith('CHIRP v3'):
        continue
    k = p.loc[(p['product'] == n) & p.effect.notna(), ['station', 'year']]
    h = g.merge(k, on=['station', 'year'])
    out['era5_' + n].update(same_station_years=ci(h.effect, h.block), same_9875=ci(h.effect, h.block, 98.75))

# gauges: does the gauge agree that a severe CPC drop is false?
t = pd.read_csv(os.path.join(G, 'tail_pairs.csv'), dtype=S, keep_default_na=False)
sev = t[(t['product'] == 'CPC Unified') & (t.affected == 1) & (t['drop'] == 1)]
g = pd.read_csv(os.path.join(G, 'gauge_pairs_products.csv'), dtype=S, keep_default_na=False)
g = g[g['product'] == 'CPC Unified'].merge(sev[['station', 'year']], on=['station', 'year'])
g['verdict'] = np.where(g.change < np.log(.8), 'false drop', 'real or unconfirmed')
g[['name', 'cc', 'year', 'dist_km', 'gauge_2019', 'gauge_year', 'prod_2019', 'prod_year', 'change', 'verdict']].to_csv(
    os.path.join(G, 'severe_vs_gauge.csv'), index=False, float_format='%.4g')
out['severe_with_gauge'] = g.verdict.value_counts().to_dict()
out['severe_affected'] = dict(station_years=len(sev), stations=int(sev.station.nunique()), countries=sev.cc.value_counts().to_dict())

# CHIRPS blend: is the station still used, affected against clean (used = 6 or more months, within 3 km)
u = pd.read_csv(os.path.join(P, 'chirps_used.csv.gz'), dtype=S)
m = u[u.dist_km <= 3].groupby(['version', 'year', 'station']).size()
for v, lim in (('v2', 50), ('v3', 60)):
    f = lambda y: m.loc[v, y].reindex(st.station).fillna(0).values
    r = {}
    for lab in ('yes', 'no'):
        a = n = 0
        mo = []
        for y in (2023, 2024):
            k = ((flag[2019] == 'no') & (flag[y] == lab)).values & (st.lat.abs().values < lim) & (f(2019) >= 6)
            n, a = n + int(k.sum()), a + int((f(y)[k] >= 6).sum())
            mo += [np.c_[f(2019)[k], f(y)[k]]]
        mo = np.concatenate(mo).mean(0)
        r['affected' if lab == 'yes' else 'clean'] = dict(used_2019=n, still_used=a, share=round(a / n, 4),
                                                          months_2019=round(mo[0], 2), months_year=round(mo[1], 2))
    out['blend_' + v] = r
# distance to the nearest control, affected against clean stations
from analyze_tail import cases  # noqa: E402
D = {0: [], 1: []}
for y in (2023, 2024):
    for i, a, _, d in cases(y):
        if below[i] and len(d):
            D[a].append(d[0])
out['nearest_control_km'] = dict(affected=round(float(np.median(D[1]))), clean=round(float(np.median(D[0]))))
# the decisive difference: share of resamples at or below zero is in the interval; basic interval for comparison
t = pd.read_csv(os.path.join(ROOT, 'results', 'decisive', 'tests.csv'))
r = t[(t['product'] == 'CPC Unified') & (t['sample'] == 'all') & (t.measure == 'net_drop')].iloc[0]
out['net_drop_points'] = dict(estimate=round(100 * r.estimate, 2), percentile=[round(100 * r.lo, 2), round(100 * r.hi, 2)],
                              basic=[round(100 * (2 * r.estimate - r.hi), 2), round(100 * (2 * r.estimate - r.lo), 2)])
json.dump(out, open(os.path.join(ROOT, 'results', 'paper_numbers.json'), 'w'), indent=1)
print(json.dumps(out, indent=1))
