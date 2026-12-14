import json, sys, collections
d = json.load(open(sys.argv[1]))
for ver, lim in (('v2', 50), ('v3', 60)):
    for flag in ('yes', 'no'):
        ss = [v for v in d.values() if v['affected'] == flag and abs(float(v['lat'])) < lim]
        n = len(ss)
        u1 = sum(1 for v in ss if v[ver]['used_months'] >= 1)
        u6 = sum(1 for v in ss if v[ver]['used_months'] >= 6)
        u10 = sum(1 for v in ss if v[ver]['used_months'] >= 10)
        indb = sum(1 for v in ss if v[ver]['src'])
        print(ver, 'affected=' + flag, 'in-domain n', n, 'in_db', indb, 'used>=1', u1, 'used>=6', u6, 'used>=10', u10)
r = []
for s, v in d.items():
    src = v['v3']['src']
    if v['affected'] == 'yes' and 'GSOD' in src and 'gts_daily' in src and src['GSOD'][0] >= 10 and src['gts_daily'][0] >= 10:
        r.append((src['GSOD'][1], src['gts_daily'][1]))
print('flagged with 10+ months in both GSOD and GTS feeds:', len(r))
print('  GTS sum <= 1.25 x GSOD sum:', sum(1 for g, t in r if t <= 1.25 * g), ' GTS sum > 2 x GSOD sum:', sum(1 for g, t in r if t > 2 * g))
