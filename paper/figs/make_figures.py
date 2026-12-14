"""Figures of the paper. Run from the repository root: uv run --locked python paper/figs/make_figures.py"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(ROOT, 'src')]
import orx_figstyle as fs  # noqa: E402
from analyze_grid import P, YEARS, annual, flag, gauge_annual, st  # noqa: E402

fs.use_style()
C = fs.PALETTE
WIDTH = 6.5
YR = list(YEARS)

# Figure 1: four stations
cpc, chirps = gauge_annual('cpc')[:, :, 0], annual('chirps3')[:, :, 0]
g = pd.read_csv(os.path.join(P, 'gauge_pairs.csv'), dtype={'station': str})
g = g[g.gauge_days >= 330].sort_values('dist_km')
g['mm'] = g.gauge_mm * 365 / g.gauge_days
show = [('SIOUX LOOKOUT AIRPORT, CA', 'Sioux Lookout, Canada'), ('CARRIEL SUR INTERNATIONAL, CI', 'Carriel Sur, Chile'),
        ('ERNESTO CORTISSOZ, CO', 'Barranquilla, Colombia'), ('BARCELONA, SP', 'Barcelona, Spain')]
fig, axes = fs.figure_grid(2, 2, width=WIDTH, ratio=0.62, sharex=True)
for ax, (key, label) in zip(np.ravel(axes), show):
    i = int(np.flatnonzero(st['name'].values == key)[0])
    s = st.station[i]
    for y in YR:
        if y in flag and flag[y].iloc[i] == 'yes':
            ax.axvspan(y - .5, y + .5, color='0.9', lw=0, zorder=0)
    ax.plot(YR, cpc[i], '-o', color=C['red'], ms=3.2, label='CPC Unified')
    ax.plot(YR, chirps[i], '-s', color=C['blue'], ms=3, label='CHIRPS v3')
    h = g[g.station == s]
    if len(h) and not key.startswith('ERNESTO'):   # the raw IDEAM amounts there are not credible (previous paper)
        h = h[h.gauge_id == h.gauge_id.iloc[0]].drop_duplicates('year').set_index('year').mm.reindex(YR)
        ax.plot(YR, h.values, '--^', color='black', ms=3.2, lw=1, label='Independent gauge')
    ax.set_ylim(0, None)
    ax.set_xticks(YR[::2])
    ax.text(.02, .97, label, transform=ax.transAxes, va='top', fontsize=7)
    ax.margins(y=.25)
    ax.set_ylim(0, ax.get_ylim()[1] * 1.12)
for ax in np.ravel(axes)[::2]:
    ax.set_ylabel('Annual precipitation (mm)')
for ax in np.ravel(axes)[2:]:
    ax.set_xlabel('Year')
fs.panel_labels(np.ravel(axes))
hd, lb = np.ravel(axes)[0].get_legend_handles_labels()
fig.legend(hd, lb, loc='outside upper center', ncol=3)
print(fs.save(fig, os.path.join(HERE, 'examples')))

# Figure 2: averages and severe drops
n = json.load(open(os.path.join(ROOT, 'results', 'paper_numbers.json')))
t = pd.read_csv(os.path.join(ROOT, 'results', 'decisive', 'tests.csv'))
fig, (a, b) = fs.figure_grid(1, 2, width=WIDTH, ratio=0.42)
prod = ['CPC Unified', 'CHIRPS v3', 'CHIRPS v2', 'GPCC Monitoring']
for k, p in enumerate(prod):
    for off, key, sub, col, mk, lab in ((-.16, 'mean_', 'ci95', C['blue'], 'o', 'against CHIRP'),
                                        (.16, 'era5_', 'same_station_years', C['orange'], 's', 'against ERA5')):
        m, lo, hi, _ = n[key + p][sub]
        m, lo, hi = (100 * np.expm1(v) for v in (m, lo, hi))
        a.errorbar(m, k + off, xerr=[[m - lo], [hi - m]], fmt=mk, color=col, ms=4, capsize=2, label=lab if k == 0 else None)
a.axvline(0, color='0.4', lw=.8)
a.set_yticks(range(4), ['CPC Unified', 'CHIRPS v3', 'CHIRPS v2', 'GPCC'])
a.invert_yaxis()
a.set_xlabel('Average change at affected stations (%)')
a.legend(loc='lower left')
t = t[t['sample'] == 'all'].set_index(['product', 'measure'])
for k, p in enumerate(prod[:3]):
    for off, me, col, mk, lab in ((-.22, 'pl_drop', '0.55', 'D', '2019, before the loss'),
                                  (0, 'yr_drop', C['red'], 'o', 'affected year'),
                                  (.22, 'net_drop', 'black', '^', 'difference')):
        r = 100 * t.loc[(p, me), ['estimate', 'lo', 'hi']].astype(float)
        b.errorbar(r.estimate, k + off, xerr=[[r.estimate - r.lo], [r.hi - r.estimate]], fmt=mk, color=col, ms=4, capsize=2,
                   label=lab if k == 0 else None)
b.axvline(0, color='0.4', lw=.8)
b.set_yticks(range(3), ['CPC Unified', 'CHIRPS v3', 'CHIRPS v2'])
b.invert_yaxis()
b.set_xlabel('Excess of severe drops over clean stations (points)')
b.legend(loc='lower right')
fs.panel_labels([a, b])
print(fs.save(fig, os.path.join(HERE, 'effects')))
