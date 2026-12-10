"""Audit: are IMOS (ANFOG) glider deployments present in Coriolis-run products?

Routes checked per IMOS deployment (unit, start, end from the IMOS S3 file name):
  A. Copernicus Marine global in-situ NRT, history/GL per-platform files (GL_PR_GL_<unit>.nc)
  B. CORA (Coriolis delayed-mode re-analysis, release 202611) daily PR_GL files, IMOS profiles
     matched to deployments by time and position against the IMOS hourly tracks.
  (C. Coriolis EGO glider GDAC and its ERDDAP: checked separately, no IMOS data.)

python3.11 -P audit_imos_in_coriolis.py WORKDIR
"""
import glob
import json
import os
import sys

import netCDF4 as n
import numpy as np
import pandas as pd

W = sys.argv[1]
TR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'store', 'tracks', 'source=IMOS')
REF = np.datetime64('1950-01-01T00:00:00')

imos = pd.read_csv(os.path.join(W, 'imos_files_now.csv'), parse_dates=['start', 'end'])
imos['start'] = imos.start.dt.tz_localize(None)
imos['end'] = imos.end.dt.tz_localize(None)
imos['days'] = (imos.end - imos.start).dt.total_seconds() / 86400


def days_of(t):
    return pd.to_datetime(t).normalize().unique()


# ---------- A. Copernicus history per-platform files
cm = {}
meta = []
for f in sorted(glob.glob(os.path.join(W, 'cmems_hist', '*.nc'))):
    d = n.Dataset(f)
    u = d.getncattr('platform_code')
    t = REF + (d['TIME'][:].astype('float64') * 86400e3).astype('timedelta64[ms]')
    traj = None
    if 'TRAJECTORY' in d.variables:
        try:
            traj = np.array([s.strip() for s in n.chartostring(d['TRAJECTORY'][:])])
        except Exception:
            traj = None
    pm = d['PRES'][:] if 'PRES' in d.variables else None
    levels = int((~np.ma.getmaskarray(pm)).sum(1).mean()) if pm is not None else None
    cm[u] = (pd.to_datetime(t), traj)
    meta.append(dict(unit=u, coriolis_code=d.getncattr('coriolis_platform_code').strip(),
                     wmo=str(d.getncattr('wmo_platform_code')).strip(), data_mode=d.getncattr('data_mode'),
                     n_profiles=len(t), mean_levels_per_profile=levels, t0=str(t.min())[:10], t1=str(t.max())[:10],
                     date_modified=d.getncattr('date_modified'), vars=' '.join(v for v in d.variables if not v.endswith('_QC'))))
    d.close()
pd.DataFrame(meta).to_csv(os.path.join(W, 'cmems_platforms.csv'), index=False)
alias = {'RU29': 'SLU29'}

# ---------- B. CORA IMOS profiles
parts = sorted(glob.glob(os.path.join(W, 'cora_parts', '*.csv')))
status = {}
rows = []
for p in parts:
    tag = os.path.basename(p)[:8]
    first = open(p).readline()
    if not first.startswith('platform'):
        status[tag] = first.strip()
        continue
    x = pd.read_csv(p, dtype={'platform': str, 'dc_reference': str})
    status[tag] = 'ok'
    if len(x):
        x['day'] = tag
        rows.append(x)
pd.Series(status).rename('status').to_csv(os.path.join(W, 'cora_day_status.csv'))
cora = pd.concat(rows) if rows else pd.DataFrame(columns=['platform', 'dc_reference', 'data_mode', 'time', 'lat', 'lon', 'institution', 'n_levels', 'day'])
cora['time'] = pd.to_datetime(cora.time, format='mixed')
cora = cora.reset_index(drop=True)

# match CORA profiles to IMOS deployments by track proximity (within 3 h and 10 km)
tracks = {}
for f in glob.glob(os.path.join(TR, '*.parquet')):
    key = os.path.basename(f)[:-8].replace('__', '/')
    t = pd.read_parquet(f)
    t['time'] = pd.to_datetime(t.time).dt.tz_localize(None)
    tracks[key] = t.sort_values('time')
cora['deployment_key'] = None
for key, t in tracks.items():
    if t.empty:
        continue
    sel = cora[(cora.time >= t.time.min() - pd.Timedelta('3h')) & (cora.time <= t.time.max() + pd.Timedelta('3h'))]
    if sel.empty:
        continue
    idx = np.searchsorted(t.time.values, sel.time.values).clip(1, len(t) - 1)
    best = np.full(len(sel), np.inf)
    for off in (-1, 0):
        j = idx + off
        dt = np.abs((t.time.values[j] - sel.time.values) / np.timedelta64(1, 'h'))
        dist = np.hypot((t.lat.values[j] - sel.lat.values) * 111, (t.lon.values[j] - sel.lon.values) * 111 * np.cos(np.radians(sel.lat.values)))
        ok = dt <= 3
        best = np.where(ok, np.minimum(best, dist), best)
    hit = sel.index[best <= 10]
    cora.loc[hit, 'deployment_key'] = cora.loc[hit, 'deployment_key'].where(cora.loc[hit, 'deployment_key'].isna(), cora.loc[hit, 'deployment_key'] + ';' + key).fillna(key)
cora.to_parquet(os.path.join(W, 'cora_imos_profiles_matched.parquet'))

# ---------- per-deployment table
out = []
for r in imos.itertuples():
    key = '/'.join(r.key.split('/')[2:-1])
    u = alias.get(r.unit, r.unit)
    dd = set(pd.date_range(r.start.normalize(), r.end.normalize(), freq='D'))
    rec = dict(stream=r.stream, deployment=r.deployment, platform=r.platform, unit=r.unit, start=r.start, end=r.end,
               days=round(r.days, 1), imos_key=r.key)
    # A
    if u in cm:
        t, traj = cm[u]
        m = (t >= r.start - pd.Timedelta('1h')) & (t <= r.end + pd.Timedelta('1h'))
        rec['cmems_profiles'] = int(m.sum())
        rec['cmems_day_cover'] = round(len(set(t[m].normalize()) & dd) / max(len(dd), 1), 2)
        rec['cmems_trajectory'] = ' '.join(sorted(set(traj[np.asarray(m)]))) if traj is not None and m.any() else ''
    else:
        rec['cmems_profiles'] = 0
        rec['cmems_day_cover'] = 0.0
    # B
    c = cora[np.array([key in str(s).split(';') for s in cora.deployment_key], dtype=bool)]
    rec['cora_profiles'] = len(c)
    rec['cora_day_cover'] = round(len(set(c.time.dt.normalize()) & dd) / max(len(dd), 1), 2)
    rec['cora_platforms'] = ' '.join(sorted(set(c.platform)))
    rec['cora_data_modes'] = ''.join(sorted(set(c.data_mode)))
    out.append(rec)
o = pd.DataFrame(out)
o.to_csv(os.path.join(W, 'imos_in_coriolis_by_deployment.csv'), index=False)
print(len(o))
