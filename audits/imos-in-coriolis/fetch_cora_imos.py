"""Fetch CORA (release 202611) daily glider files for days with an IMOS deployment in the water,
keep only the Australian/IMOS profiles (summary rows), delete each file. Resumable.

python3.11 -P fetch_cora_imos.py WORKDIR
"""
import concurrent.futures as cf
import os
import sys
import urllib.error
import urllib.request

import netCDF4 as n
import numpy as np
import pandas as pd

W = sys.argv[1]
H = ('https://s3.waw3-1.cloudferro.com/mdl-native-03/native/INSITU_GLO_PHY_TS_DISCRETE_MY_013_001/'
     'cmems_obs-ins_glo_phy-temp-sal_my_cora_irr_202611/global/')
REF = np.datetime64('1950-01-01T00:00:00')
OUT = os.path.join(W, 'cora_parts')
TMP = os.path.join(W, 'cora')
os.makedirs(OUT, exist_ok=True)
os.makedirs(TMP, exist_ok=True)

imos = pd.read_csv(os.path.join(W, 'imos_files_now.csv'))
days = set()
for r in imos.itertuples():
    s = pd.to_datetime(r.start).tz_localize(None).normalize()
    e = pd.to_datetime(r.end).tz_localize(None).normalize()
    days |= set(pd.date_range(s - pd.Timedelta('1D'), e + pd.Timedelta('1D'), freq='D'))
days = sorted(d for d in days if d.year <= 2025)


def one(day):
    tag = day.strftime('%Y%m%d')
    part = os.path.join(OUT, tag + '.csv')
    if os.path.exists(part):
        return tag, 'cached'
    f = os.path.join(TMP, f'CO_DMQCGL01_{tag}_PR_GL.nc')
    url = f'{H}{day.year}/CO_DMQCGL01_{tag}_PR_GL.nc'
    try:
        urllib.request.urlretrieve(url, f)
    except urllib.error.HTTPError as e:
        open(part, 'w').write('missing_file\n' if e.code == 404 else f'error {e.code}\n')
        return tag, e.code
    except Exception as e:
        return tag, 'error ' + str(e)[:60]
    try:
        d = n.Dataset(f)
        ins = np.array([s.strip() for s in n.chartostring(d['INSTITUTION'][:])]).astype(str)
        m = (np.char.find(ins, 'Integrated Marine Observing') >= 0) | (np.char.find(ins, 'Australia') >= 0) | (np.char.find(ins, 'CSIRO') >= 0)
        df = pd.DataFrame(dict(platform=[], dc_reference=[], data_mode=[], time=[], lat=[], lon=[], institution=[], n_levels=[]))
        if m.any():
            pv = 'PRES' if 'PRES' in d.variables else 'DEPH'
            pres = d[pv][:][m]
            df = pd.DataFrame(dict(
                platform=np.array([s.strip() for s in n.chartostring(d['PLATFORM_NUMBER'][:])])[m],
                dc_reference=np.array([s.strip() for s in n.chartostring(d['DC_REFERENCE'][:])])[m],
                data_mode=np.array([x.decode() if isinstance(x, bytes) else str(x) for x in d['DATA_MODE'][:]])[m],
                time=REF + (np.asarray(d['TIME'][:][m]).astype('float64') * 86400e3).astype('timedelta64[ms]'),
                lat=np.asarray(d['LATITUDE'][:][m]), lon=np.asarray(d['LONGITUDE'][:][m]), institution=ins[m],
                n_levels=(~np.ma.getmaskarray(pres)).sum(1)))
        d.close()
        df.to_csv(part, index=False)
        return tag, int(m.sum())
    finally:
        os.remove(f)


if __name__ == '__main__':
  with cf.ProcessPoolExecutor(4) as ex:  # netCDF4 is not thread-safe
    res = list(ex.map(one, days, chunksize=4))
  print(len(days), 'days;', sum(1 for _, r in res if isinstance(r, str) and r.startswith('error')), 'errors')
