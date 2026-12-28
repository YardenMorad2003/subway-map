"""Reads what fetch.sh downloaded into map metres, for gather.py."""
import base64
import glob
import json
import pickle
import zlib

import numpy as np
import shapely
from shapely.geometry import shape

metres = lambda a: np.c_[(a[:, 0] + 73.95) * 84478, (a[:, 1] - 40.73) * 111049]


class Layer:
    """Shapes `g` with their facts `p`, and an index `tree` made when it is first asked for."""
    def __init__(self, g, p): self.g, self.p, self._tree = np.asarray(g, object), np.asarray(p, object), None
    @property
    def tree(self):
        if self._tree is None: self._tree = shapely.STRtree(self.g)
        return self._tree
    def where(self, test): k = np.array([bool(test(x)) for x in self.p], bool); return Layer(self.g[k], self.p[k])
    def near(self, g, d):
        """Which of the shapes g lie within d metres of this layer."""
        out = np.zeros(len(g), bool); len(self.g) and out.__setitem__(np.unique(self.tree.query(g, 'dwithin', distance=d)[0]), True); return out
    def closest(self, g): return self.tree.query_nearest(g, all_matches=False)[1]


def city(work, name):
    d = [x for x in json.load(open(f'{work}/raw/{name}.geojson'))['features'] if x['geometry']]
    return Layer(shapely.make_valid(shapely.transform(np.array([shape(x['geometry']) for x in d], object), metres)), [x['properties'] for x in d])


def overture(work, name):
    r = pickle.load(open(f'{work}/{name}.pkl', 'rb')); p = [{'class': x['class'], 'subclass': x.get('subclass'), 'surface': x.get('surface') or (x.get('road_surface') or [{}])[0].get('value'), **{'tag_' + k: v for k, v in dict(x.get('source_tags') or []).items()}} for x in r]
    return Layer(shapely.transform(shapely.from_wkb([x['geometry'] for x in r]), metres), p)


def base(site):
    """Land and parks as the map draws them."""
    b = json.load(open(site + '/base.json')); ring = lambda r: np.cumsum(np.array(r, float).reshape(-1, 2), 0) / 10
    return [shapely.make_valid(np.array([shapely.Polygon(ring(p[0]), [ring(h) for h in p[1:]]) for p in b[k]], object)) for k in ('land', 'parks')]


def streets(site):
    """The roads (0), sidewalks and park paths (1) and plazas (2) of site/data/g/, see tools/streets/pack.py."""
    kinds, shapes = [], []
    for f in glob.glob(site + '/g/*.json'):
        for k, v in json.load(open(f)).items():
            i, j = map(int, k.split('_')); b = zlib.decompress(base64.b64decode(v), -15); at = 8
            def number():
                nonlocal at; n = s = 0
                while True:
                    c = b[at]; at += 1; n |= (c & 127) << s; s += 7
                    if c < 128: return -(n + 1 >> 1) if n & 1 else n >> 1
            for t in range(16):
                ox, oy = i * 2000 + t % 4 * 500, j * 2000 + t // 4 * 500
                for _ in range(number()):
                    kind = number(); number(); rings = []
                    for _ in range(number()): rings.append(np.cumsum([[number(), number()] for _ in range(number())], 0) / 10 + [ox, oy])
                    if rings and len(rings[0]) > 2: kinds.append(kind); shapes.append(shapely.Polygon(rings[0], [r for r in rings[1:] if len(r) > 2]))
    return Layer(shapely.make_valid(np.array(shapes, object)), kinds)


def benches(site):
    """Benches that things.js draws already."""
    out = []
    for f in glob.glob(site + '/o/*.json'):
        for k, v in json.load(open(f)).items():
            if k[-1] in 'nz': continue   # names and zones, see things.js
            i, j = map(int, k.split('_')); b = np.frombuffer(zlib.decompress(base64.b64decode(v), -15), np.uint8).reshape(8, -1).astype(int); q = b[0] == 7
            out.append(np.c_[i * 2000 + (b[2] | b[3] << 8)[q] / 65536 * 2000, j * 2000 + (b[4] | b[5] << 8)[q] / 65536 * 2000])
    p = shapely.points(np.concatenate(out)); return Layer(p, [None] * len(p))
