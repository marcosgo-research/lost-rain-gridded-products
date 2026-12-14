import urllib.request, json, re, sys
pts = {'Barranquilla':(10.89,-74.78),'Samos':(37.69,26.91),'Orland':(63.70,9.60)}
for nm,(lat,lon) in pts.items():
    i = round((89.75-lat)/0.5); j = round(((lon%360)-0.25)/0.5)
    cpc = {}
    for y in range(2016,2025):
        u = f'https://psl.noaa.gov/thredds/dodsC/Datasets/cpc_global_precip/precip.{y}.nc.ascii?precip%5B0:1:365%5D%5B{i}%5D%5B{j}%5D' if y%4==0 else f'https://psl.noaa.gov/thredds/dodsC/Datasets/cpc_global_precip/precip.{y}.nc.ascii?precip%5B0:1:364%5D%5B{i}%5D%5B{j}%5D'
        try:
            t = urllib.request.urlopen(u, timeout=120).read().decode()
            vals = [float(x) for x in re.findall(r'\[\d+\]\[0\], ([-\d.eE+]+)', t)]
            good = [v for v in vals if v > -100]
            cpc[y] = (round(sum(good)), len(good), sum(1 for v in good if v>=1))
        except Exception as e:
            cpc[y] = ('err', str(e)[:40])
    u = f'https://archive-api.open-meteo.com/v1/archive?latitude={lat}&longitude={lon}&start_date=2016-01-01&end_date=2024-12-31&daily=precipitation_sum&models=era5'
    d = json.loads(urllib.request.urlopen(u, timeout=120).read())['daily']
    era = {}
    for t,v in zip(d['time'], d['precipitation_sum']):
        if v is not None: era[int(t[:4])] = era.get(int(t[:4]),0)+v
    print(nm, 'cell', 89.75-0.5*i, 0.25+0.5*j)
    for y in range(2016,2025): print('  ', y, 'CPC mm/days/wetdays', cpc[y], 'ERA5 mm', round(era.get(y,0)))
