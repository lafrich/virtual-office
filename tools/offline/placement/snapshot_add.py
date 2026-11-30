"""Add catalog-snapshot entries (tools/njh-catalog-snapshot.json) for every city asset that is
missing, from the published packs / vegetation catalog. Same field set as make_snapshot.py."""
import json
from common import *
snap = json.loads(SNAP.read_text()); have = {a['file'] for a in snap['assets']}
used = sorted({o['asset'] for o in load_city()['record']['document']['objects'] if o.get('asset')})
add = []
for f in used:
    if f in have: continue
    s = veg_catalog().get(f) or pack_catalog().get(f)
    if not s: print('NOT FOUND', f); continue
    s = dict(s); s.setdefault('file', f)
    e = {k: s.get(k) for k in ('file','id','source','group','objectCategory','footprint','rotateFootprint','width','height','pivot','size','published','collision','aliasOf') if s.get(k) is not None}
    e['variants'] = {k: {'size': v.get('size'), 'pivot': v.get('pivot')} for k, v in (s.get('variants') or {}).items()}
    add.append(e)
snap['assets'] = sorted(snap['assets']+add, key=lambda a: a['file'])
SNAP.write_text(json.dumps(snap, indent=1, ensure_ascii=False)+'\n')
print('added', len(add), [a['file'] for a in add])
