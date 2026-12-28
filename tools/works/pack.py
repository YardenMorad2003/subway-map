"""Writes site/data/works.json.   usage: python3 tools/works/pack.py OSM.json CONTAINERS.json TRAINS.json BUSES.json site/data"""
import json
import sys

import fields
import kinds

osm, boxes, trains, buses = (json.load(open(p)) for p in sys.argv[1:5]); data = sys.argv[5]; planes = json.load(open(data + '/planes.json')); out = {'fields': {k: fields.field(k, osm, v) for k, v in planes['airports'].items()}}
out['kinds'], out['tram'] = kinds.kinds(osm, out['fields'], boxes, trains, buses, data); s = json.dumps(out, separators=(',', ':')); open(data + '/works.json', 'w').write(s); print(len(s) // 1024, 'KB')
