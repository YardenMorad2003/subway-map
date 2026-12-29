#!/usr/bin/env python3
"""Where the railways of the five boroughs lie, tracks of freight lines and yards too: writes site/data/rails.json, the edge of their land, so that no garden behind a row house reaches onto the tracks (see yards.js).

usage: python3 tools/streets/rails.py site/data      needs shapely; no other data have to be there

Source: the railroad lines of New York City's planimetric map (NYC Open Data, anc7-97cy). The edge is taken 4 m beside the middle of the outer track, which is made up; it is kept to about a metre. Same form as streets.json, class 9.
"""
import json
import sys
import urllib.request

import shapely
from shapely.geometry import shape
from shapely.affinity import affine_transform

KX, KY, CELL, BESIDE = 84478, 111049, 2000, 4
url = 'https://data.cityofnewyork.us/resource/anc7-97cy.geojson?$limit=100000'
lines = [affine_transform(shape(f['geometry']), [KX, 0, 0, KY, 73.95 * KX, -40.73 * KY]) for f in json.load(urllib.request.urlopen(url, timeout=120))['features'] if f['geometry']]
land = shapely.union_all([l.buffer(BESIDE + 3, quad_segs=2) for l in lines]).buffer(-3, quad_segs=2); out = {}; n = 0
for ring in [r for p in shapely.get_parts(land) for r in (p.exterior, *p.interiors) if r.length > 30]:
    p = [(round(x * 10), round(y * 10)) for x, y in ring.simplify(1).segmentize(400).coords]; k = 0
    while k < len(p) - 1:   # a piece ends where it leaves the square it began in
        key = tuple(int(v // (CELL * 10)) for v in p[k]); m = k + 1
        while m < len(p) - 1 and tuple(int(v // (CELL * 10)) for v in p[m]) == key: m += 1
        out.setdefault(f'{key[0]}_{key[1]}', []).append([9, 0, *p[k], *(b[q] - a[q] for a, b in zip(p[k:m], p[k + 1:m + 1]) for q in (0, 1))]); n += m - k; k = m
json.dump(out, open(f'{sys.argv[1]}/rails.json', 'w'), separators=(',', ':')); print(len(lines), 'tracks,', n, 'edges in', len(out), 'squares')
