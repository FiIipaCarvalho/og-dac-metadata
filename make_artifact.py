"""Build the claude.ai Dashboard-artifact copy of the page: work/artifact/*.json, ready for ArtifactData writes.

    python3.11 make_artifact.py [LEAFLET_DIR]

dashboard/index.html is also served as a static page (make_standalone.py), where it loads Leaflet from
cdnjs and fetches data/tracks.json and data/file_audit.csv. In the Dashboard artifact the page can load
only its own stored files and reads data through datasets, so this copy:
  - loads Leaflet from page files leaflet.min.js / leaflet.min.css (stored in the artifact's `files`);
  - reads the tracks and the file audit from the datasets `tracks` (JSON file) and `file_audit` (CSV file);
  - draws land from the `coastline` dataset (data/land_50m.json, Natural Earth 1:50m v5.1.2, cut at 180 degrees;
    world-atlas land is not cut and draws bands across the map) instead of Esri tiles,
    which the artifact can't load;
  - links the audit CSV to the GitHub Pages copy;
  - records the open tab with dash.setLink.
Writes work/artifact/index.html.json, leaflet.min.js.json, leaflet.min.css.json ({"text": ...}).
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).parent
OUT = ROOT / 'work' / 'artifact'
OUT.mkdir(parents=True, exist_ok=True)
page = (ROOT / 'dashboard' / 'index.html').read_text()


def sub(old, new, count=1):
    global page
    n = page.count(old)
    if n != count:
        raise SystemExit(f'expected {count} match(es), found {n}: {old[:80]!r}')
    page = page.replace(old, new)


# Leaflet from the artifact's own files, loaded before any script runs
sub('</style>\n', '</style>\n<link rel="stylesheet" href="leaflet.min.css">\n<script src="leaflet.min.js"></script>\n')

# tracks: from the `tracks` dataset instead of CDN + fetch
sub("""      Promise.all([
        load('link', { rel: 'stylesheet', href: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css' }),
        load('script', { src: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js' }),
        fetch('data/tracks.json').then(r => r.json())
      ]).then(([, , data]) => {""",
    """      const tracksData = () => new Promise(ok => {
        const asObj = v => typeof v === 'string' ? JSON.parse(v) : (Array.isArray(v) && v.length === 1 && v[0] && v[0].deps ? v[0] : v);
        const look = () => { const t = dash.data('tracks'); if (t.status === 'ok' && t.data) { ok(asObj(t.data)); return true; } return false; };
        if (!look()) dash.onData(look);
      });
      Promise.all([null, null, tracksData()]).then(([, , data]) => {""")

# basemap: outside tiles are blocked in the artifact, so draw Natural Earth land from the `coastline` dataset
sub("""        L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}', {
          attribution: 'Tiles &copy; <a href="https://www.esri.com">Esri</a>, Esri, DeLorme, NAVTEQ', maxZoom: 13 }).addTo(map);""",
    """        {
          const box = document.getElementById('tracks-map');
          const res = (v, f) => { const e = document.createElement('span'); e.style.color = `var(${v}, ${f})`; box.appendChild(e); const c = getComputedStyle(e).color; e.remove(); return c || f; };
          box.style.background = 'var(--color-panel)';
          const land = res('--color-border-line', '#d6d6d6'), edge = res('--color-fg-muted', '#999999');
          map.createPane('land').style.zIndex = 350;
          map.attributionControl.addAttribution('Land: Natural Earth');
          new Promise(ok => {
            const look = () => { const c = dash.data('coastline'); if (c.status === 'ok' && c.data) { ok(typeof c.data === 'string' ? JSON.parse(c.data) : c.data); return true; } return false; };
            if (!look()) dash.onData(look);
          }).then(g => L.geoJSON(g, { pane: 'land', interactive: false, style: { color: edge, weight: 0.6, fillColor: land, fillOpacity: 1 } }).addTo(map));
        }""")

# file audit: from the `file_audit` dataset, all cells as text, columns in file order
cols = (ROOT / 'data' / 'file_audit.csv').open().readline().strip().split(',')
sub("""        fetch('data/file_audit.csv').then(r => r.text()).then(t => {
          rows = d3.csvParse(t);""",
    """        const COLS = %s;
        const auditData = () => new Promise(ok => {
          const look = () => { const a = dash.data('file_audit'); if (a.status === 'ok' && a.data) { ok(a.data); return true; } return false; };
          if (!look()) dash.onData(look);
        });
        auditData().then(data => {
          rows = data.map(r => Object.fromEntries(COLS.map(c => [c, r[c] == null ? '' : String(r[c])])));
          rows.columns = COLS;""" % json.dumps(cols))
sub('<a href="data/file_audit.csv">CSV</a>', '<a href="https://fiiipacarvalho.github.io/og-dac-metadata/data/file_audit.csv">CSV</a>')

# NOC example: also_in can be empty
sub("b.filter(d => d.also_in.includes('Coriolis'))", "b.filter(d => (d.also_in || '').includes('Coriolis'))")

# tabs: keep the open tab in the copied link
sub("    pages.forEach(p => { p.hidden = p.dataset.page !== name; });",
    "    pages.forEach(p => { p.hidden = p.dataset.page !== name; });\n    try { if (window.dash && dash.setLink) dash.setLink(h || name); } catch (e) {}")

for bad in ('cdnjs.cloudflare.com', "fetch('data/", 'arcgisonline'):
    if bad in page:
        raise SystemExit('left in page: ' + bad)
json.dump({'text': page}, (OUT / 'index.html.json').open('w'))
lf = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else None
if lf:
    for f in ('leaflet.min.js', 'leaflet.min.css'):
        json.dump({'text': (lf / f).read_text()}, (OUT / (f + '.json')).open('w'))
print('page', len(page.encode()), 'bytes ->', OUT)
