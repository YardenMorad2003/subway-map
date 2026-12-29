#!/usr/bin/env python3
"""Writes site/data/crossings.json: strips of land where streets around the city cross water. The map's water covered their bridges, which the photo shows, so that streets stopped at every creek. Computers only.

usage: python3 tools/bridges/crossings.py WORK/bridges-osm.json site/data [WORK/railbridges.json]      (after beyond.mjs, whose raised highways need no strip. The file is what crossings.txt asks of an Overpass server: OpenStreetMap's bridges with streets on them, ODbL.)

Real: where they run, and their lanes where OpenStreetMap has them. Ours: the width where it has none. They lie flat, as all the ground does. The same form as base.json: rings in tenths of a metre, each place as a step from the last.
The second file asks the same for railways (["railway"~"^(rail|disused|abandoned|light_rail)$"]["bridge"], and "subway" west of the Hudson): mostly freight lines whose trains this map does not show, such as the bridge across Newark Bay and the Oak Point Link in the Harlem River.
"""
import json, re, sys

import numpy as np, shapely
from shapely.geometry import LineString, Polygon, Point
from shapely.ops import substring

WIDE = {'motorway': 13, 'trunk': 12, 'primary': 13, 'secondary': 12, 'tertiary': 11, 'residential': 9.5, 'unclassified': 9.5, 'living_street': 8}   # metres, where the lanes are not known
ON = 40    # metres a street is followed beyond its bridge to find the bank
LONG = 600   # metres of water; what is longer has its own bridge, or none
source, site = sys.argv[1:3]
rings = lambda p: [np.cumsum(np.asarray(r, float).reshape(-1, 2), axis=0) / 10 for r in (p if isinstance(p[0], list) else [p])]
land = shapely.make_valid(np.array([Polygon(r[0], [h for h in r[1:] if len(h) > 2]) for r in map(rings, json.load(open(f'{site}/base.json'))['land']) if len(r[0]) > 2], object)); tree = shapely.STRtree(land); reach = shapely.box(*shapely.total_bounds(land)).buffer(-50)
city = Polygon(np.array(re.search(r'const CITY = \[([^\]]+)\]', open(f'{site}/../js/suburb-trees.js').read()).group(1).split(','), float).reshape(-1, 2)).buffer(0)
raised = json.load(open(f'{site}/raised.json')); above = shapely.union_all([LineString(np.reshape(l, (-1, 2))) for l in raised['above'] if len(l) > 3]).buffer(22)
great = shapely.union_all([LineString([np.array(b['at']) + np.array(b['way']) * (s + e) for s, e in ((b['s'][0], -60), (b['s'][1], 60))]).buffer(b['half'] + 45, cap_style='flat') for b in json.load(open(f'{site}/bridges.json'))['great'] + raised['great']])
strips = []; miles = 0
own_rails = []   # our own raised lines have their viaducts
for f in ('network', 'rail'):
    net = json.load(open(f'{site}/{f}.json')); N = np.array(net['nodes']).reshape(-1, 3) / 10
    for t in net['tracks']: i = np.array(t[2]); up = (np.maximum(N[i[:-1], 2], N[i[1:], 2]) > .4) & (i[:-1] != i[1:]); own_rails += list(shapely.linestrings(np.stack([N[i[:-1][up], :2], N[i[1:][up], :2]], 1)))
own_rails = shapely.STRtree(own_rails)
for w in json.load(open(source)) + (json.load(open(sys.argv[3])) if len(sys.argv) > 3 else []):
    g, t = w.get('geometry'), w['tags']
    if not g or t.get('tunnel', 'no') != 'no': continue
    line = LineString([((q['lon'] + 73.95) * 84478, (q['lat'] - 40.73) * 111049) for q in g])
    if line.length < 3 or not reach.contains(line) or 'highway' in t and city.intersects(line) or great.intersects(line): continue
    if 'highway' not in t and (t.get('railway') == 'abandoned' and t.get('bridge') == 'no' or len(own_rails.query(line.interpolate(.5, normalized=True), 'dwithin', distance=14))): continue
    if above.contains(line) or not len(set(tree.query(line, 'intersects')) - set(tree.query(line, 'within'))) and len(tree.query(line, 'within')): continue
    own, c = line, np.array(line.coords); ends = [(p - q) / max(np.hypot(*(p - q)), .01) * ON for p, q in ((c[0], c[1]), (c[-1], c[-2]))]; line = LineString([c[0] + ends[0], *c, c[-1] + ends[1]])   # our banks are not quite where the bridge ends
    near = tree.query(line); wet = line.difference(shapely.union_all(land[near])) if len(near) else line
    wet = shapely.union_all([q for q in shapely.get_parts(wet) if q.distance(own) < .5])
    if wet.is_empty or wet.length < 1.5 or wet.length > LONG * (1 if 'highway' in t else 4) or wet.difference(above).length < wet.length * .5: continue
    kind = t.get('highway', 'rail').replace('_link', ''); n = re.match(r'\d+', t.get('lanes', '')); wide = 5.4 if kind == 'rail' else int(n.group()) * 3.5 + 2.5 if n else 7.5 if t.get('highway', '').endswith('_link') else WIDE.get(kind, 9.5)
    for s in shapely.get_parts(wet):
        for k, e in ((0, ends[0]), (-1, ends[1])):   # no bank found on this side: another piece of the same bridge follows, or its end is far from our bank
            if s.distance(Point(line.coords[k])) < .01: q = s.difference(LineString([line.coords[k], own.coords[k]]).buffer(.05)); s = max(shapely.get_parts(q), key=lambda x: x.length) if not q.is_empty else s
        if s.length < .5: continue
        a, b = sorted(line.project(Point(s.coords[k])) for k in (0, -1)); part = substring(line, max(0, a - 7), min(line.length, b + 7)); strips.append(part.buffer(wide / 2, cap_style='flat', join_style='mitre', mitre_limit=2)); miles += s.length
parts = [p for p in shapely.get_parts(shapely.union_all(strips).simplify(.25)) if p.geom_type == 'Polygon' and p.area > 15]; out = []
for p in parts: out.append([np.diff(np.round(np.asarray(r.coords)[:-1] * 10).astype(int), axis=0, prepend=0).ravel().tolist() for r in (p.exterior, *p.interiors)])
open(f'{site}/crossings.json', 'w').write(json.dumps({'about': 'Streets over water around the city, see tools/bridges/crossings.py; places from OpenStreetMap (ODbL)', 'land': out, 'parks': []}, separators=(',', ':')))
print(len(strips), 'crossings in', len(parts), 'pieces,', round(miles), 'm of water,', round(sum(p.area for p in parts)), 'm2')
