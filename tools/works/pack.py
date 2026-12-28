"""Writes site/data/works.json.   usage: python3 tools/works/pack.py OSM.json site/data"""
import json
import sys

import fields

osm = json.load(open(sys.argv[1])); data = sys.argv[2]; planes = json.load(open(data + '/planes.json')); out = {'fields': {k: fields.field(k, osm, v) for k, v in planes['airports'].items()}}
s = json.dumps(out, separators=(',', ':')); open(data + '/works.json', 'w').write(s); print(len(s) // 1024, 'KB')
