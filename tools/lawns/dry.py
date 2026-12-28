"""Takes lawns, woods and the ground of parks off the water: the outline of a park runs across its lakes, and close by they were drawn as a meadow (the Reservoir and the Lake in Central Park).

usage: python3 tools/lawns/dry.py site/data      (needs numpy and shapely; run it after pack.py; running it again changes nothing)
Water is whatever lies outside the land of base.json, the piers of piers.json and Little Island. Beaches, courts, paths and things stay as they are.
"""
import glob
import json
import os
import sys

import numpy as np
import shapely

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')]
from pack import CELL, UNIT, Trail, number, squeeze
from read import base
from tight import unpack

SOFT = {0, 1, 2, 18}   # graves, woods, rough ground and parkland, which go in coarse steps
DRY = SOFT | {3, 4, 5}   # and grass, playing fields, flower beds


class Reader:
    def __init__(self, b, i, j): self.b, self.k, self.corner, self.at = b, 0, np.array([i, j]) * CELL, np.zeros(2, int)
    def number(self):
        v = s = 0
        while True:
            c = self.b[self.k]; self.k += 1; v |= (c & 127) << s; s += 7
            if c < 128: return -(v + 1 >> 1) if v & 1 else v >> 1
    def go(self, n, by=1):
        out = []
        for _ in range(n): self.at = self.at + (self.number() * by, self.number() * by); out.append(self.at / UNIT + self.corner)
        return np.array(out).reshape(-1, 2)
    def rough(self): self.at = (self.at + 4) // 8 * 8


def piers(site):
    r = Reader(unpack(json.load(open(site + '/piers.json'))[0]), 0, 0)
    for _ in range(r.number()): rings = [r.go(r.number()) for _ in range(r.number())]; yield shapely.make_valid(shapely.Polygon(rings[0], rings[1:]))
    if os.path.exists(site + '/island.json'): d = json.load(open(site + '/island.json')); yield shapely.Polygon(np.array(d['edge']).reshape(-1, 2) / 10 + d['at'])


def dried(text, i, j, land):
    """The square again and how many square metres of water had a lawn on them."""
    r = Reader(unpack(text), i, j); out = bytearray(); t = Trail(out, i, j); shapes, wet = [], 0
    for _ in range(r.number()):
        k = r.number(); rings = []
        for _ in range(r.number()):
            n = r.number(); k in SOFT and r.rough(); rings.append(r.go(n, 8 if k in SOFT else 1))
        if k in DRY and len(rings[0]) > 2:
            g = shapely.make_valid(shapely.Polygon(rings[0], [q for q in rings[1:] if len(q) > 2])); off = shapely.difference(g, land)
            if shapely.area(shapely.buffer(off, -2)) > 30:   # not for a strip along the bank
                wet += off.area; left = shapely.set_precision(shapely.simplify(shapely.intersection(g, land), .7), 1 / UNIT)
                shapes += [(k, [shapely.get_coordinates(q)[:-1] for q in shapely.get_rings(p)]) for p in shapely.get_parts(left) if p.geom_type == 'Polygon' and p.area > 12]; continue
        shapes.append((k, rings))
    if not wet: return text, 0
    number(out, len(shapes))
    for k, rings in shapes:
        rings = [q for n, q in enumerate(rings) if not n or len(q) > 2 and shapely.Polygon(q).area > 6]; number(out, k); number(out, len(rings))
        for q in rings: number(out, len(q)); k in SOFT and t.rough(); t.go(q, 8 if k in SOFT else 1)
    n = r.number(); number(out, n)
    for _ in range(n): number(out, r.number()); number(out, r.number()); m = r.number(); number(out, m); t.go(r.go(m))
    n = r.number(); number(out, n); [number(out, r.number()) for _ in range(3 * n)]; t.go(r.go(n)); n = r.number(); number(out, n)
    for _ in range(n): number(out, r.number()); t.go(r.go(1)); [number(out, r.number()) for _ in range(3)]
    assert r.k == len(r.b), (i, j); return squeeze(out), wet


if __name__ == '__main__':
    site = sys.argv[1]; land = np.concatenate([base(site)[0], list(piers(site))]); tree = shapely.STRtree(land); total = 0
    for f in sorted(glob.glob(site + '/l/*.json')):
        d = json.load(open(f)); was = dict(d)
        for k, v in d.items():
            i, j = map(int, k.split('_')); box = shapely.box(i * CELL - 9, j * CELL - 9, (i + 1) * CELL + 9, (j + 1) * CELL + 9); here = shapely.union_all(shapely.intersection(land[tree.query(box)], box)).buffer(.6)
            d[k], wet = dried(v, i, j, here); total += wet; wet and print(k, round(wet), 'square metres')
        if d != was: json.dump(d, open(f, 'w'), separators=(',', ':'))
    print(round(total), 'square metres of water had a lawn on them')
