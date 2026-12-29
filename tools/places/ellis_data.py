"""Puts right what the map's data has wrong about Ellis Island (and the shore of Liberty Island). The houses themselves are drawn in tools/icons/ellis.py.

usage: python3 tools/places/ellis_data.py site/data      (needs numpy and shapely; run it after tools/lawns/pack.py, tools/photo/newer.py and tools/places/build.py; running it again changes nothing)

p/new.json    the roofs show the city's photo of 2024 instead of 2016, in which they lean by up to 4 m, so that lawn lay on the tiles. The ground beside them keeps the greener photo of 2016, but for the strip over which its roofs leaned.
l/            the city's plan has the sea wall as five strips of rock, two metres off, with boulders on them: they go, as ellis.py draws the wall.
base.json     the island's 15 corners move by up to 2 m, to the wall in the photo.
piers.json    three floating docks that neither photo shows are taken out; and both islands end in a wall of granite all around, as the photo shows, not in a bank with rocks.
squares.json  the four towers and the glass roof that rides.py once drew here go: ellis.py has its own.
"""
import json
import os
import sys

import numpy as np
import shapely
import shapely.affinity
import shapely.ops

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', p) for p in ('', 'icons', 'lawns')]
import ellis
from gather import ROCK
from pack import CELL, Trail, number, squeeze
from shores import Reader

SITE = sys.argv[1]; YEARS, C = (24, 84), 500; read = lambda f: json.load(open(f'{SITE}/{f}')); write = lambda f, d: json.dump(d, open(f'{SITE}/{f}', 'w'), separators=(',', ':'))
UP = np.array([.6997, .7145])   # towards the north-east, which is where the roofs lean in the photo of 2016
WRONG, ISLANDS = [(-7686, -3266), (-7573, -3540), (-7526, -3547)], [(-7650, -3480, 130), (-7990, -4530, 130)]   # middles of the docks; of the islands, and how near the middle of their outline must be


def roofs(tiled):
    """What the roofs of ellis.py cover, and where they lie in the photo of 2016, without holes: those of tiles, or the others."""
    out = []
    for n, b in enumerate(ellis.buildings()):
        if 'Terminal' in b.name: continue   # it stands in New Jersey
        for look, p in b.faces:
            if look or (np.ptp(p[:, 2]) > .5 and (n > 0 or p[:, 2].max() > 23)) != tiled: continue   # the hall's lower roofs that slope are skylights
            q = shapely.make_valid(shapely.Polygon(p[:, :2] + (b.x, b.y)))
            if q.area > .5: out.append(shapely.union(q, shapely.affinity.translate(q, *UP * .29 * p[:, 2].max())).convex_hull if len(p) < 5 else shapely.union(q, shapely.affinity.translate(q, *UP * .29 * p[:, 2].max())))
    g = shapely.union_all([q.buffer(.5, join_style='mitre') for q in out]).buffer(.6, join_style='mitre').buffer(-.6, join_style='mitre').simplify(.35); done = []
    for q in shapely.get_parts(g):
        holes = [h for h in q.interiors if shapely.Polygon(h).area > 60]; q = shapely.Polygon(q.exterior, holes)
        for h in holes:   # the format knows no holes: cut through them
            x, y = shapely.Polygon(h).centroid.coords[0]; q = q.difference(shapely.LineString([(x - 400 * UP[0], y - 400 * UP[1]), (x + 400 * UP[0], y + 400 * UP[1])]).buffer(.02, cap_style='flat'))
        done += [p for p in shapely.get_parts(q) if p.area > 4]
    assert not any(p.interiors for p in done); return done


def photo():
    all_ = read('p/new.json'); n = 0; mine = lambda k, q: q[0] in YEARS and all(abs(int(v) * C + np.mean(q[i::2]) - m) < 330 for v, i, m in zip(k.split('_'), (1, 2), (-7650, 3480)))
    for k in list(all_):
        all_[k] = [q for q in all_[k] if not mine(k, q)]
        if not all_[k]: del all_[k]
    for year, tiled in zip(YEARS, (False, True)):
        for g in roofs(tiled):
            g = shapely.affinity.scale(g, 1, -1, origin=(0, 0)); x0, y0, x1, y1 = g.bounds
            for i in range(int(x0 // C), int(x1 // C) + 1):
                for j in range(int(y0 // C), int(y1 // C) + 1):
                    for q in shapely.get_parts(g.intersection(shapely.box(i * C - 1, j * C - 1, (i + 1) * C + 1, (j + 1) * C + 1))):
                        if q.geom_type == 'Polygon' and q.area > 2: all_.setdefault(f'{i}_{j}', []).append([year, *[round(float(v), 1) for p in np.array(q.exterior.coords)[:-1] - (i * C, j * C) for v in p]]); n += 1
    write('p/new.json', all_); print(n, 'pieces of roof from the photo of 2024')


def wall():
    """The island's outline on the map, with as many corners as before, because other files count them."""
    d = read('base.json'); c, s = np.cos(np.radians(ellis.TURN)), np.sin(np.radians(ellis.TURN)); q = np.array([p for p in ellis.SHORE if p not in ((69.8, -252), (-176.6, -321), (-178.8, -321))]); q[9, 0] = -177.6; q = np.roll(q, -1, 0)
    q = np.c_[q[:, 0] * c - q[:, 1] * s, q[:, 0] * s + q[:, 1] * c] + ellis.AT
    for g in d['land']:
        for n, ring in enumerate(g):
            p = np.cumsum(np.array(ring, float).reshape(-1, 2), 0) / 10
            if len(p) == len(q) and np.hypot(*(p - q).T).max() < 5: g[n] = np.diff(np.round(q * 10).astype(int), axis=0, prepend=0).ravel().tolist(); print('the island follows its wall: corners moved by up to', round(float(np.hypot(*(p - q).T).max()), 1), 'm')
    write('base.json', d)


def rocks():
    for name in sorted(os.listdir(f'{SITE}/l')):
        d = read('l/' + name); new = False
        for k in {f'{i}_{j}' for i in (-4, -5) for j in (-2, -3)} & d.keys():
            corner = np.array(list(map(int, k.split('_')))) * CELL; r = Reader(d[k]); l = []; rough = lambda kind: kind < 3 or kind == 18
            for _ in range(r.next()): kind = r.next(); l.append((kind, [r.line(r.next(), rough(kind)) + corner for _ in range(r.next())]))
            stay = [(kind, g) for kind, g in l if kind != ROCK or np.hypot(*(g[0].mean(0) - (-7650, -3480))) > 330]
            if len(stay) == len(l): continue
            out = bytearray(); t = Trail(out, *map(int, k.split('_'))); number(out, len(stay))
            for kind, g in stay:
                number(out, kind); number(out, len(g))
                for q in g: number(out, len(q)); rough(kind) and t.rough(); t.go(q, 8 if rough(kind) else 1)
            number(out, m := r.next())   # lines, things and marks go on from the last place, as in shores.py
            for _ in range(m): number(out, kind := r.next()); number(out, r.next()); n = r.next(); number(out, n); q = r.line(n, kind == 11) + corner; kind == 11 and t.rough(); t.go(q, 8 if kind == 11 else 1)
            number(out, m := r.next()); [number(out, r.next()) for _ in range(m * 3)]; t.go(r.line(m) + corner); number(out, m := r.next())
            for _ in range(m): number(out, r.next()); t.go(r.line(1) + corner); [number(out, r.next()) for _ in range(3)]
            assert r.at == len(r.b), k; d[k] = squeeze(out); new = True; print(len(l) - len(stay), 'strips of rock taken out')
        if new: write('l/' + name, d)


def shores():
    both = read('piers.json'); r = Reader(both[0]); all_ = [[r.line(r.next()) for _ in range(r.next())] for _ in range(r.next())]; near = lambda p, l, d: any(np.hypot(*(p.mean(0) - q[:2])) < (q[2] if len(q) > 2 else d) for q in l)
    stay = [s for s in all_ if not near(s[0], WRONG, 8)]; print(len(all_) - len(stay), 'docks taken out'); out = bytearray(); t = Trail(out, 0, 0); number(out, len(stay))
    for s in stay:
        number(out, len(s))
        for p in s: number(out, len(p)); t.go(p)
    r = Reader(both[1]); bank, k = set(), 0
    for _ in range(r.next()): k += r.next(); m = r.next(); bank |= set(range(k, k + m)); k += m
    at = many = 0
    for g in read('base.json')['land']:
        for ring in g if isinstance(g[0], list) else [g]:
            p = np.cumsum(np.array(ring, float).reshape(-1, 2), 0) / 10
            if near(p, ISLANDS, 0): many += len(bank & set(range(at, at + len(p)))); bank -= set(range(at, at + len(p)))
            at += len(p)
    l = np.array(sorted(bank)); runs = np.split(l, np.flatnonzero(np.diff(l) > 1) + 1); two = bytearray(); number(two, len(runs)); k = 0
    for q in runs: number(two, q[0] - k); number(two, len(q)); k = q[-1] + 1
    write('piers.json', [squeeze(out), squeeze(two)]); print(many, 'sides of the shore are a wall now')


def squares():
    d = read('squares.json'); gone = {i for i, p in enumerate(d['parts']) if p[0] in ('ellis tower', 'ellis canopy')}; n = len(d['put']); d['put'] = [p for p in d['put'] if p[0] not in gone]; write('squares.json', d); print(n - len(d['put']), 'old shapes taken out')   # the shapes keep their numbers


if __name__ == '__main__': photo(); wall(); rocks(); shores(); squares()
