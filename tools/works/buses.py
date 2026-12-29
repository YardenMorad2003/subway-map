"""Buses parked in the open at the depots: found on the photo like the containers, as bright bars of 12.2 x 2.6 m.   usage: python3 buses.py OSM.json OUT.json"""
import json
import math
import sys

import shapely

from boxes import find
from kinds import chance, ring, shape
from trains import source

osm = json.load(open(sys.argv[1])); out = []
for o in osm:
    t = o[2]; s = ' '.join(str(t.get(k, '')) for k in ('name', 'industrial', 'landuse', 'amenity', 'operator', 'building'))
    if o[0] == 'n' or not ('Bus Depot' in s or 'Bus Garage' in s or 'bus_depot' in s or 'Garage & Maintenance Yard' in s or 'College Point Depot' in s or 'Park Depot' in s) or t.get('building') in ('transportation', 'yes', 'garages'): continue
    g = shape(o); src = source(g.centroid.x, g.centroid.y)
    if not src or g.area < 1500: continue
    l = find([tuple(p) for p in ring(o)[:-1]], src, None, 1, t.get('name', '?')); n = 0
    for x, y, d, _, c, long in l:
        if long < 12 or min(c) < 105 or max(c) - min(c) > 60: continue
        n += 1; k = chance(x, y); out.append((x, y, math.radians(d) + (math.pi if k < .5 else 0), 1, 1, 1, 0, '#e6e8e8' if src == 'nj' else '#1c3f8c', .9 if src == 'nj' else .2))
    print('  buses', n)
json.dump(out, open(sys.argv[2], 'w')); print(len(out))
