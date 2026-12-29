"""Writes site/data/works.json and lots.json, the trailers.   usage: python3 tools/works/pack.py OSM.json CONTAINERS.json TRAINS.json BUSES.json TRAILERS.jsonl site/data

Before clear.py, not after it: about 75 oil tanks are known only from the boxes that clear.py takes away (git checkout site/data/m brings them back)."""
import json
import sys

import fields
import kinds

osm, boxes, trains, buses = (json.load(open(p)) for p in sys.argv[1:5]); trailers = [v for l in open(sys.argv[5]) for v in json.loads(l)[1]]; data = sys.argv[6]; planes = json.load(open(data + '/planes.json')); out = {'fields': {k: fields.field(k, osm, v) for k, v in planes['airports'].items()}}
out['kinds'], out['tram'] = kinds.kinds(osm, out['fields'], boxes, trains, buses, trailers, data); lots = {'trailer': out['kinds'].pop('trailer')}
for name, v in (('works', out), ('lots', lots)): s = json.dumps(v, separators=(',', ':')); open(f'{data}/{name}.json', 'w').write(s); print(name, len(s) // 1024, 'KB')
