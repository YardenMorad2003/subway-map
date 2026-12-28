"""Reads pieces of OpenStreetMap (https://api.openstreetmap.org/api/0.6/map?bbox=west,south,east,north) as outlines in map metres."""
import glob
import pickle
import os
import xml.etree.ElementTree as ET

import numpy as np
import shapely


def read(file):
    """[(id, tags, shape)]: a Point, a LineString, or a Polygon where a way comes back to its start."""
    kept = file + '.pkl'
    if os.path.exists(kept): return pickle.load(open(kept, 'rb'))
    at, ways, out = {}, {}, []
    for e in ET.parse(file).getroot():
        tags = {t.get('k'): t.get('v') for t in e.findall('tag')}; i = e.get('id')
        if e.tag == 'node':
            at[i] = ((float(e.get('lon')) + 73.95) * 84478, (float(e.get('lat')) - 40.73) * 111049)
            if tags: out.append(('n' + i, tags, shapely.Point(at[i])))
        elif e.tag == 'way':
            c = [at[n.get('ref')] for n in e.findall('nd') if n.get('ref') in at]; ways[i] = c
            if tags and len(c) > 1: out.append(('w' + i, tags, shapely.Polygon(c) if c[0] == c[-1] and len(c) > 3 else shapely.LineString(c)))
        elif e.tag == 'relation' and tags.get('type') == 'multipolygon':
            side = {}
            for r in ('outer', 'inner'): side[r] = shapely.union_all([p for p in shapely.get_parts(shapely.polygonize([shapely.LineString(ways[m.get('ref')]) for m in e.findall('member') if m.get('role') == r and len(ways.get(m.get('ref'), [])) > 1]))])
            g = shapely.difference(side['outer'], side['inner']) if not shapely.is_empty(side['inner']) else side['outer']
            if not g.is_empty: out.append(('r' + i, tags, g))
    pickle.dump(out, open(kept, 'wb')); return out


def everything(folder): return {i: (t, g) for f in sorted(glob.glob(folder + '/*.osm')) for i, t, g in read(f)}
