import csv, sys, glob, os, collections, statistics as st
data_dir, mask_path, onset_path = sys.argv[1], sys.argv[2], sys.argv[3]
def key(lat, lon): return (round(float(lat)*20), round(float(lon)*20))  # 0.05 deg bins
mask = {}
for r in csv.DictReader(open(mask_path, encoding='utf-8')):
    if r['year'] in ('2019','2023') and r['tested']=='1':
        mask[(r['station'], r['year'])] = r
print('mask tested rows', len(mask))
def near(idx, lat, lon, tol=0.03):
    k = key(lat, lon); out=[]
    for dk in (-1,0,1):
        for dl in (-1,0,1):
            for row in idx.get((k[0]+dk,k[1]+dl),()):
                if abs(row[0]-lat)<=tol and abs(row[1]-lon)<=tol: out.append(row)
    return out
res = collections.defaultdict(dict)
for ver in ('v2','v3'):
    for year in ('2019','2023'):
        # per month index of data rows and used rows
        tot = collections.defaultdict(lambda: collections.defaultdict(list))  # station -> source -> monthly values
        used = collections.defaultdict(int)
        for m in range(1,13):
            f = os.path.join(data_dir, f'{ver}data_{year}.{m:02d}.csv')
            idx = collections.defaultdict(list)
            for r in csv.reader(open(f, encoding='utf-8', errors='replace')):
                try:
                    lat, lon, val = float(r[2]), float(r[3]), float(r[-1])
                    if lat!=lat or lon!=lon: continue
                except Exception: continue
                idx[key(lat,lon)].append((lat,lon,r[1],val))
            uidx = collections.defaultdict(list)
            f2 = os.path.join(data_dir, f"{ver}used_{year}.{m:02d}.csv")
            if not os.path.exists(f2): print("missing", f2); continue
            for r in csv.reader(open(f2, encoding='utf-8', errors='replace')):
                try:
                    lat, lon = float(r[0]), float(r[1])
                    if lat!=lat or lon!=lon: continue
                except Exception: continue
                uidx[key(lat,lon)].append((lat,lon))
            for (stn, y), r in mask.items():
                if y != year: continue
                lat, lon = float(r["lat"]), float(r["lon"])
                if lat!=lat or lon!=lon: continue
                for row in near(idx, lat, lon):
                    tot[stn][row[2]].append((m,row[3]))
                if near(uidx, lat, lon): used[stn]+=1
        res[(ver,year)] = (tot, used)
gs = {}
for r in csv.DictReader(open(onset_path, encoding='utf-8')):
    gs[r['station']] = r
for ver in ('v2','v3'):
    for year in ('2019','2023'):
        tot, used = res[(ver,year)]
        for flag in ('yes','no'):
            stns = [s for (s,y),r in mask.items() if y==year and r['affected']==flag]
            n = len(stns)
            anysrc = sum(1 for s in stns if s in tot)
            gsod = sum(1 for s in stns if 'GSOD' in tot.get(s,{}))
            gts = sum(1 for s in stns if any(k.lower().startswith('gts') for k in tot.get(s,{})))
            um = [used.get(s,0) for s in stns]
            print(f'{ver} {year} affected={flag}: n={n} in_db={anysrc} gsod_src={gsod} gts_src={gts} '
                  f'used>=1mo={sum(1 for u in um if u>=1)} used>=10mo={sum(1 for u in um if u>=10)} mean_used_months={sum(um)/max(n,1):.2f}')
# detail for named stations
names = {'80028099999':'Barranquilla','16723099999':'Samos','01241099999':'Orland'}
for s,nm in names.items():
    for ver in ('v2','v3'):
        for year in ('2019','2023'):
            tot, used = res[(ver,year)]
            d = tot.get(s,{})
            print(nm, ver, year, 'used_months', used.get(s,0), {k:(len(v), round(sum(x[1] for x in v),1)) for k,v in d.items()},
                  'gsod_mm', gs.get(s,{}).get('gsod_mm_'+year), 'mask', mask.get((s,year),{}).get('affected'), mask.get((s,year),{}).get('share_lost'))
# write per-station table for 2023 for later use
import json
out = {}
for ver in ('v2','v3'):
    tot, used = res[(ver,'2023')]
    for (s,y),r in mask.items():
        if y!='2023': continue
        out.setdefault(s, {'affected':r['affected'],'share_lost':r['share_lost'],'cc':r['cc'],'lat':r['lat'],'lon':r['lon'],'cause':r['cause_class']})
        out[s][ver] = {'used_months': used.get(s,0), 'src': {k:[len(v), round(sum(x[1] for x in v),1)] for k,v in tot.get(s,{}).items()}}
json.dump(out, open(os.path.join(os.path.dirname(data_dir),'pilot_2023.json'),'w'))
