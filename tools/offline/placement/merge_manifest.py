"""Add mirror files (all views + __depth) of every pipeline/vegetation asset the map uses to asset-manifest.json."""
import json, re, hashlib
from common import *
city = json.loads(CITY.read_text())['record']['document']
stems = {o['asset'].split(':', 1)[1] for o in city['objects'] if str(o.get('asset', '')).startswith(('pipeline:', 'vegetation:'))}
import subprocess
MP = REPO/'tools/offline/asset-manifest.json'
m = json.loads(subprocess.run(['git', '-C', str(REPO), 'show', '63954e5:tools/offline/asset-manifest.json'], capture_output=True, text=True, check=True).stdout); have = {f['path'] for f in m['files']}
add = []
for root in ('vlap-raw/assets/street_buildings', 'vlap-raw/assets/vegetation_kebonsirih'):
    for p in sorted((MIRROR/root).rglob('*.png')):
        stem = re.sub(r'(_(sw|se|ne|nw))?(__depth)?\.png$', '', p.name)
        rel = str(p.relative_to(MIRROR))
        if stem in stems and rel not in have:
            b = p.read_bytes(); add.append({'path': rel, 'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()})
m['files'] += add; MP.write_text(json.dumps(m, indent=1)+'\n'); print('manifest: base +', len(add), 'files for map assets')
