"""Third reference: independent gauges of the previous paper. Change 2019 -> affected year of
log(product / gauge), same gauge in both years (330+ days each; gauge total scaled to a full year),
affected stations against clean ones. Argument: gauge_pairs.csv of the previous paper (copied to data/processed)."""
import os
import shutil
import sys

import numpy as np
import pandas as pd

from analyze_grid import OFF, P, R, YEARS, annual, boot, flag, gauge_annual, st

F = os.path.join(P, 'gauge_pairs.csv')
if len(sys.argv) > 1:
    shutil.copy(sys.argv[1], F)
g = pd.read_csv(F, dtype={'station': str})
g = g[g.gauge_days >= 330].copy()
g['mm'] = g.gauge_mm * 365 / g.gauge_days
Y = {y: k for k, y in enumerate(YEARS)}
ix = {s: i for i, s in enumerate(st.station)}
prod = {'CPC Unified': gauge_annual('cpc'), 'GPCC Monitoring': gauge_annual('gpcc'), 'CHIRPS v3': annual('chirps3'),
        'CHIRPS v2': annual('chirps2'), 'CHIRP v3 (control)': annual('chirp3')}
out = []
for (s, gid), h in g.groupby(['station', 'gauge_id']):
    if s not in ix:
        continue
    i, mm = ix[s], h.drop_duplicates('year').set_index('year').mm
    for y in (2023, 2024):
        f = flag[y].iloc[i]
        if 2019 not in mm or y not in mm or flag[2019].iloc[i] != 'no' or f not in ('yes', 'no'):
            continue
        for n, a in prod.items():
            q = [np.log((a[i, Y[v], 0] + OFF) / (mm[v] + OFF)) for v in (2019, y)]
            out.append(dict(product=n, station=s, name=st['name'].iloc[i], cc=st.cc[i], year=y,
                            affected=f, gauge_id=gid, dist_km=h.dist_km.iloc[0], kind=h.gauge_kind.iloc[0],
                            gauge_2019=mm[2019], gauge_year=mm[y], prod_2019=a[i, Y[2019], 0], prod_year=a[i, Y[y], 0],
                            change=q[1] - q[0], block=int(np.floor(st.lat[i] / 5) * 1000 + np.floor(st.lon[i] / 5))))
t = pd.DataFrame(out).dropna(subset=['change']).sort_values('dist_km')
t = t.drop_duplicates(['product', 'station', 'year'])          # nearest gauge
t.to_csv(os.path.join(R, 'gauge_pairs_products.csv'), index=False, float_format='%.5g')
res = []
for (n, f), h in t.groupby(['product', 'affected']):
    m, lo, hi, k = boot(h.change.values, h.block.values)
    res.append(dict(product=n, affected=f, n=k, stations=h.station.nunique(), mean_log=m, lo=lo, hi=hi, median_log=h.change.median(),
                    share_below_20pct=(h.change < np.log(.8)).mean()))
res = pd.DataFrame(res)
res.to_csv(os.path.join(R, 'gauge_effects.csv'), index=False, float_format='%.5g')
print(res.round(3).to_string())
w = t[(t['product'] == 'CPC Unified') & (t.affected == 'yes')].sort_values('change')
print(w[['name', 'cc', 'year', 'dist_km', 'gauge_2019', 'gauge_year', 'prod_2019', 'prod_year', 'change']].round(2).to_string())
