"""Second reference: the same matched estimator with ERA5 in place of CHIRP, 2019 vs 2023/2024.
'CHIRP v3 / ERA5' is the planned negative control (neither uses these stations month by month).
Writes results/grid/era5_effects.csv and era5_pairs.csv."""
import os

import numpy as np
import pandas as pd

from analyze_grid import OFF, P, R, YEARS, annual, boot, did, gauge_annual, matches, st

Y = {y: k for k, y in enumerate(YEARS)}


def era5(y):
    return np.sum([np.load(os.path.join(P, 'era5_samples', f'era5_{y}{m:02d}.npy')) for m in range(1, 13)], axis=0)


if __name__ == '__main__':
    e = {y: era5(y) for y in (2019, 2023, 2024)}
    i = list(st.station).index('80028099999')
    print('Barranquilla ERA5', {y: round(float(v[i])) for y, v in e.items()}, '(pilot, Open-Meteo: 1456, 1602, 2410)')
    prod = {'CHIRP v3 (control)': annual('chirp3'), 'CPC Unified': gauge_annual('cpc'),
            'GPCC Monitoring': gauge_annual('gpcc'), 'CHIRPS v3': annual('chirps3'), 'CHIRPS v2': annual('chirps2')}
    for n, a in prod.items():
        k = np.isfinite(a[:, Y[2019], 0])
        print(n, 'corr of log annual 2019 with ERA5', round(np.corrcoef(np.log(a[k, Y[2019], 0] + OFF), np.log(e[2019][k] + OFF))[0, 1], 3))
    out = []
    for y in (2023, 2024):
        for i, cand, d in matches(y):
            for n, a in prod.items():
                q = {v: np.log((a[:, Y[v], 0] + OFF) / (e[v] + OFF)) for v in (2019, y)}
                out.append(dict(product=n, station=st.station[i], cc=st.cc[i], year=y,
                                block=int(np.floor(st.lat[i] / 5) * 1000 + np.floor(st.lon[i] / 5)),
                                effect=did(q[y] - q[2019], i, cand, d)[0]))
    t = pd.DataFrame(out)
    t.to_csv(os.path.join(R, 'era5_pairs.csv'), index=False, float_format='%.5g')
    res = []
    for n, g in t.groupby('product', sort=False):
        for s, h in {'all': g, 'outside US': g[g.cc != 'US'], '2023': g[g.year == 2023], '2024': g[g.year == 2024]}.items():
            m, lo, hi, k = boot(h.effect.values, h.block.values)
            res.append(dict(product=n, sample=s, n=k, mean_log=m, lo=lo, hi=hi, pct=100 * np.expm1(m),
                            pct_lo=100 * np.expm1(lo), pct_hi=100 * np.expm1(hi), median_log=h.effect.median()))
    res = pd.DataFrame(res)
    res.to_csv(os.path.join(R, 'era5_effects.csv'), index=False, float_format='%.5g')
    print(res.round(3).to_string())
