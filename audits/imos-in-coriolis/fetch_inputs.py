"""Inputs for the IMOS-in-Coriolis audit.

    python3.11 -P fetch_inputs.py WORKDIR

1. Lists the IMOS ANFOG glider archive on S3 and writes imos_files_now.csv (one row per file: stream,
   platform type, deployment folder, unit, FV level, start and end from the file name).
2. Downloads the Copernicus Marine global in-situ NRT index (history) and every glider file
   (GL_PR_GL_*) whose institution is the Australian Ocean Data Network, into WORKDIR/cmems_hist/.
"""
import os
import re
import sys
import urllib.parse
import urllib.request

import pandas as pd

W = sys.argv[1]
IMOS = 'https://imos-data.s3-ap-southeast-2.amazonaws.com/'
CM = 'https://s3.waw3-1.cloudferro.com/mdl-native-01/native/'
CM_DS = 'INSITU_GLO_PHYBGCWAV_DISCRETE_MYNRT_013_030/cmems_obs-ins_glo_phybgcwav_mynrt_na_irr_202311/'
os.makedirs(os.path.join(W, 'cmems_hist'), exist_ok=True)

keys, tok = [], None
while True:
    q = {'list-type': '2', 'prefix': 'IMOS/ANFOG/', 'max-keys': '1000'}
    if tok:
        q['continuation-token'] = tok
    x = urllib.request.urlopen(IMOS + '?' + urllib.parse.urlencode(q), timeout=120).read().decode()
    keys += re.findall(r'<Key>([^<]*)</Key>', x)
    m = re.search(r'<NextContinuationToken>([^<]*)</NextContinuationToken>', x)
    if not m:
        break
    tok = m.group(1)
rows = []
for k in keys:
    if not k.endswith('.nc'):
        continue
    p = k.split('/')
    m = re.match(r'IMOS_ANFOG_\w+?_(\d{8}T\d{6}Z)_(\w+?)_(FV0\d)_timeseries_END-(\d{8}T\d{6}Z)', p[-1])
    rows.append(dict(key=k, stream='REALTIME' if p[2] == 'REALTIME' else 'archive', platform=p[-3], deployment=p[-2],
                     unit=m.group(2), fv=m.group(3), start=pd.to_datetime(m.group(1)), end=pd.to_datetime(m.group(4))))
pd.DataFrame(rows).to_csv(os.path.join(W, 'imos_files_now.csv'), index=False)
print(len(rows), 'IMOS files')

idx = os.path.join(W, 'glo_index_history.txt')
urllib.request.urlretrieve(CM + CM_DS + 'index_history.txt', idx)
files = [l.split(',')[1] for l in open(idx) if '/GL/GL_PR_GL_' in l and 'Australian Ocean Data Network' in l]
for f in files:
    out = os.path.join(W, 'cmems_hist', os.path.basename(f))
    if not os.path.exists(out):
        urllib.request.urlretrieve(CM + f, out)
print(len(files), 'Copernicus files')
