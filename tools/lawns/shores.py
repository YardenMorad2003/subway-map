#!/usr/bin/env python3
"""Ends lawns and parkland where ponds and rivers begin. The city's records count the water of a park as park, so from near by grass lay on the Central Park reservoir and on Harlem Meer, and asphalt on the pond in Alley Pond Park and 280 others.

usage: python3 tools/lawns/shores.py site/data      (needs numpy and shapely; run it after tools/lawns/pack.py, before island.py; running it again changes nothing)
Water is what base.json leaves out of its land and piers.json does not cover.
"""
import base64, glob, json, os, sys, zlib
import numpy as np, shapely

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pack import CELL, UNIT, Trail, number, squeeze

GREEN, LEAST = {0, 1, 2, 3, 4, 5, 6, 16, 17, 18, 20}, 60   # kinds of ground that a pond may cut (gather.py); square metres of water on land that are worth it


class Reader:
    """The other way round of pack.Trail."""
    def __init__(self, text): self.b, self.at, self.p = zlib.decompress(base64.b64decode(text), -15), 0, [0, 0]
    def next(self):
        v = k = 0
        while True:
            c = self.b[self.at]; self.at += 1; v |= (c & 127) << k; k += 7
            if c < 128: return -(v + 1) // 2 if v & 1 else v // 2
    def line(self, n, rough=False):
        by = 8 if rough else 1
        if rough: self.p = [(v + 4) // 8 * 8 for v in self.p]
        out = np.empty((n, 2))
        for q in range(n): self.p[0] += self.next() * by; self.p[1] += self.next() * by; out[q] = self.p
        return out / UNIT


def rings(q): r = [np.cumsum(np.array(c, float).reshape(-1, 2), 0) / 10 for c in q]; return shapely.make_valid(shapely.Polygon(r[0], r[1:]))
def flat(g): return [q for q in shapely.get_parts(shapely.get_parts(shapely.make_valid(np.atleast_1d(g)))) if q.geom_type == 'Polygon']


def main(site):
    land = [rings(p) for p in json.load(open(site + '/base.json'))['land']]; r = Reader(json.load(open(site + '/piers.json'))[0]); r.next, count = r.next, r.next()
    for _ in range(count): c = [r.line(r.next()) for _ in range(r.next())]; land.append(shapely.buffer(shapely.make_valid(shapely.Polygon(c[0], c[1:])), .5))
    land = [q for g in land for q in flat(g)]; tree = shapely.STRtree(land); all_ = 0
    for file in sorted(glob.glob(site + '/l/*.json')):
        d = json.load(open(file)); changed = False
        for name, text in d.items():
            i, j = map(int, name.split('_')); corner = np.array([i, j]) * CELL; r = Reader(text); shapes, cut = [], 0
            for _ in range(r.next()): k = r.next(); shapes.append((k, [r.line(r.next(), k < 3 or k == 18) + corner for _ in range(r.next())]))
            rest_at, rest_from = r.at, list(r.p); near = tree.query(shapely.box(*corner - 50, *corner + CELL + 50)); wet = shapely.difference(shapely.box(*corner - 50, *corner + CELL + 50), shapely.union_all([land[n] for n in near], grid_size=.05), grid_size=.05); out_ = []
            for k, c in shapes:
                if k in GREEN and len(c[0]) > 2:
                    g = shapely.union_all(flat(shapely.Polygon(c[0], [q for q in c[1:] if len(q) > 2]))); over = shapely.intersection(g, wet, grid_size=.05)
                    if over.area > LEAST:
                        big = shapely.union_all([q for q in flat(over) if q.area > LEAST and shapely.buffer(q, -2).area > 0] or [shapely.Point()])
                        if big.area > 0:
                            cut += big.area; g = shapely.set_precision(shapely.difference(g, big, grid_size=.05), 2 if k < 3 or k == 18 else 1 / UNIT)
                            out_ += [(k, [shapely.get_coordinates(q)[:-1] for q in shapely.get_rings(p)]) for p in flat(g) if p.area > 8]; continue
                out_.append((k, c))
            if not cut: continue
            out = bytearray(); t = Trail(out, i, j); number(out, len(out_))
            for k, c in out_:
                c = [q for n, q in enumerate(c) if not n or len(q) > 2]; number(out, k); number(out, len(c))
                for q in c: number(out, len(q)); (k < 3 or k == 18) and t.rough(); t.go(q, 8 if k < 3 or k == 18 else 1)
            # what follows goes on from the last place, so it is written anew from the new one: lines, things and marks
            r = Reader(text); r.at, r.p = rest_at, rest_from; number(out, m := r.next())
            for _ in range(m): number(out, k := r.next()); number(out, r.next()); n = r.next(); number(out, n); rough = k == 11; c = r.line(n, rough) + corner; rough and t.rough(); t.go(c, 8 if rough else 1)
            number(out, m := r.next()); [number(out, r.next()) for _ in range(m * 3)]; t.go(r.line(m) + corner); number(out, m := r.next())
            for _ in range(m): number(out, r.next()); t.go(r.line(1) + corner); [number(out, r.next()) for _ in range(3)]
            assert r.at == len(r.b), name; d[name] = squeeze(out); changed = True; all_ += cut; print(name, round(cut), 'square metres of water')
        if changed: json.dump(d, open(file, 'w'), separators=(',', ':'))
    print('in all', round(all_ / 1e4), 'hectares')


if __name__ == '__main__': main(sys.argv[1])
