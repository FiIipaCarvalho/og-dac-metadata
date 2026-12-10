"""Match every Copernicus AU glider profile to IMOS deployments by time (3 h) and position (10 km), any unit."""
import glob, os, sys
import netCDF4 as n, numpy as np, pandas as pd
W = sys.argv[1]; TR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'store', 'tracks', 'source=IMOS')
REF = np.datetime64('1950-01-01T00:00:00')
rows = []
for f in sorted(glob.glob(os.path.join(W, 'cmems_hist', '*.nc'))):
    d = n.Dataset(f)
    t = REF + (np.asarray(d['TIME'][:]).astype('float64') * 86400e3).astype('timedelta64[ms]')
    rows.append(pd.DataFrame(dict(unit=d.getncattr('platform_code'), time=t, lat=np.asarray(d['LATITUDE'][:]), lon=np.asarray(d['LONGITUDE'][:]))))
    d.close()
cm = pd.concat(rows).sort_values('time').reset_index(drop=True)
cm['dep'] = ''
res = {}
for f in glob.glob(os.path.join(TR, '*.parquet')):
    key = os.path.basename(f)[:-8].replace('__', '/')
    t = pd.read_parquet(f); t['time'] = pd.to_datetime(t.time).dt.tz_localize(None); t = t.sort_values('time')
    if t.empty: continue
    sel = cm[(cm.time >= t.time.min() - pd.Timedelta('3h')) & (cm.time <= t.time.max() + pd.Timedelta('3h'))]
    if sel.empty:
        res[key] = (0, '', 0.0); continue
    idx = np.searchsorted(t.time.values, sel.time.values).clip(1, len(t) - 1)
    best = np.full(len(sel), np.inf)
    for off in (-1, 0):
        j = idx + off
        dt = np.abs((t.time.values[j] - sel.time.values) / np.timedelta64(1, 'h'))
        dist = np.hypot((t.lat.values[j] - sel.lat.values) * 111, (t.lon.values[j] - sel.lon.values) * 111 * np.cos(np.radians(sel.lat.values)))
        best = np.where(dt <= 3, np.minimum(best, dist), best)
    hit = sel[best <= 10]
    days = pd.date_range(t.time.min().normalize(), t.time.max().normalize(), freq='D')
    res[key] = (len(hit), ' '.join(sorted(set(hit.unit))), round(len(set(hit.time.dt.normalize()) & set(days)) / len(days), 2))
o = pd.read_csv(os.path.join(W, 'imos_in_coriolis_by_deployment.csv'))
k = o.imos_key.str.split('/').str[2:-1].str.join('/')
o['cmems_pos_profiles'] = [res.get(x, (0, '', 0))[0] for x in k]
o['cmems_pos_units'] = [res.get(x, (0, '', 0))[1] for x in k]
o['cmems_pos_day_cover'] = [res.get(x, (0, '', 0))[2] for x in k]
o.to_csv(os.path.join(W, 'imos_in_coriolis_by_deployment.csv'), index=False)
x = o[o.cmems_pos_day_cover < 0.9]
print((o.cmems_pos_day_cover >= 0.9).sum(), 'of', len(o), '>=90% by position')
print(x[['deployment', 'unit', 'start', 'days', 'cmems_day_cover', 'cmems_pos_day_cover', 'cmems_pos_units']].to_string())
