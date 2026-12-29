"""Puts right what the map's data has wrong about Ellis Island (and Liberty Island's shore, and what is new there). The houses themselves are drawn in tools/icons/ellis.py.

usage: python3 tools/places/ellis_data.py site/data      (needs numpy and shapely; run it after tools/lawns/pack.py, tools/photo/newer.py, tools/photo/sites.py and tools/places/build.py; running it again changes nothing)

p/new.json    the roofs show the city's photo of 2024 instead of 2016, in which they lean by up to 4 m, so that lawn lay on the tiles. The ground beside them keeps the greener photo of 2016, but for the strip over which its roofs leaned. Pavement (95) under the glass roof before the hall, which the map took for a lawn.
l/            the city's plan has the sea wall as five strips of rock, two metres off, with boulders on them: they go, as ellis.py draws the wall. Three brown flower beds on the shore opposite are lawns, and so are three places beside the first hospital.
t/            no trees where Liberty Island's museum of 2019 stands.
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
from gather import GARDEN, GRASS, ROCK
from pack import CELL, Trail, number, squeeze
from shores import Reader
from tight import felled, trees

SITE = sys.argv[1]; C = 500; read = lambda f: json.load(open(f'{SITE}/{f}')); write = lambda f, d: json.dump(d, open(f'{SITE}/{f}', 'w'), separators=(',', ':'))
UP = np.array([.6997, .7145])   # towards the north-east, which is where the roofs lean in the photo of 2016
WRONG, ISLANDS = [(-7686, -3266), (-7573, -3540), (-7526, -3547)], [(-7650, -3480, 130), (-7990, -4530, 130)]   # middles of the docks; of the islands, and how near the middle of their outline must be


# What Liberty Island has had since: the museum of 2019, the walk to the statue without the tent of 2016, the square at the landing; in pixels of 20 cm from (-8250, -4310), read off the photo of 2024. It shows that of 2022, in which the statue's shadow falls elsewhere, and the green roof of the pavilion that of 2024.
LIBERTY = [[(420, 110), (480, 80), (640, 60), (700, 85), (775, 110), (950, 205), (1000, 260), (1010, 385), (1240, 740), (1290, 790), (1200, 850), (1130, 880), (1090, 935), (1040, 870), (815, 515), (700, 540), (600, 370), (560, 380), (480, 440), (430, 350), (380, 290), (345, 220)],
           [(330, 565), (400, 585), (520, 440), (600, 400), (700, 540), (590, 590), (640, 760), (520, 850), (430, 700), (395, 690), (300, 590)], [(1345, 735), (1512, 767), (1500, 860), (1330, 828)]]


def liberty(): return [shapely.Polygon([(-8250 + .2 * x, -4310 - .2 * y) for x, y in p]) for p in LIBERTY]


def roofs(tiled):
    """What the roofs of ellis.py cover, and where they lie in the photo of 2016, without holes: those of tiles, or the others."""
    out = []
    for n, b in enumerate(ellis.buildings()):
        if 'Ellis' not in b.name: continue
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
    all_ = read('p/new.json'); n = 0; mine = lambda k, q: (q[0] < 90 or q[0] == 95) and any(all(abs(int(v) * C + np.mean(q[i::2]) - m) < r for v, i, m in zip(k.split('_'), (1, 2), at)) for at, r in (((-7650, 3480), 330), ((-8080, 4440), 160)))
    under = shapely.affinity.translate(shapely.affinity.rotate(shapely.box(-15.5, -49, -3.5, -13.8), ellis.TURN, origin=(0, 0)), *ellis.AT)
    for k in list(all_):
        all_[k] = [q for q in all_[k] if not mine(k, q)]
        if not all_[k]: del all_[k]
    for year, l in ((24, roofs(False)), (84, roofs(True)), (22, liberty()[:2]), (24, liberty()[2:]), (95, [under])):   # 95 is pavement: the photo has the green glass roof before the hall there, and the map took it for a lawn
        for g in l:
            g = shapely.affinity.scale(g, 1, -1, origin=(0, 0)); x0, y0, x1, y1 = g.bounds
            for i in range(int(x0 // C), int(x1 // C) + 1):
                for j in range(int(y0 // C), int(y1 // C) + 1):
                    for q in shapely.get_parts(g.intersection(shapely.box(i * C - 1, j * C - 1, (i + 1) * C + 1, (j + 1) * C + 1))):
                        if q.geom_type == 'Polygon' and q.area > 2: all_.setdefault(f'{i}_{j}', []).append([year, *[round(float(v), 1) for p in np.array(q.exterior.coords)[:-1] - (i * C, j * C) for v in p]]); n += 1
    write('p/new.json', all_); print(n, 'pieces of roofs and squares from later photos')


def wall():
    """The island's outline on the map, with as many corners as before, because other files count them."""
    d = read('base.json'); c, s = np.cos(np.radians(ellis.TURN)), np.sin(np.radians(ellis.TURN)); q = np.array([p for p in ellis.SHORE if p not in ((69.8, -252), (-176.6, -321), (-178.8, -321))]); q[9, 0] = -177.6; q = np.roll(q, -1, 0)
    q = np.c_[q[:, 0] * c - q[:, 1] * s, q[:, 0] * s + q[:, 1] * c] + ellis.AT
    for g in d['land']:
        for n, ring in enumerate(g):
            p = np.cumsum(np.array(ring, float).reshape(-1, 2), 0) / 10
            if len(p) == len(q) and np.hypot(*(p - q).T).max() < 5: g[n] = np.diff(np.round(q * 10).astype(int), axis=0, prepend=0).ravel().tolist(); print('the island follows its wall: corners moved by up to', round(float(np.hypot(*(p - q).T).max()), 1), 'm')
    write('base.json', d)


LAWNS = [(-8229, -3196), (-7396, -2609), (-7809, -2549)]   # listed as flower beds, brown from above: three meadows of Liberty State Park, green in New Jersey's photo


MEADOWS = [[(-121, -186), (-73, -189), (-74, -199), (-75, -240), (-76, -254), (-121, -254)], [(31, -144), (53, -144), (59, -147), (61, -167), (57, -179), (46, -184), (31, -185)], [(-147, -130), (67, -131), (65, -138), (11, -137), (-106, -134), (-147, -139)]]   # lawns beside the first hospital, brown in the photo of 2016, with blue sheets on one of them; in the axes of ellis.py


def ground():
    c, s = np.cos(np.radians(ellis.TURN)), np.sin(np.radians(ellis.TURN)); mine = [np.array(p, float) @ [[c, s], [-s, c]] + ellis.AT for p in MEADOWS]
    for name in sorted(os.listdir(f'{SITE}/l')):
        d = read('l/' + name); new = False
        for k in {f'{i}_{j}' for i in (-4, -5) for j in (-2, -3)} & d.keys():
            corner = np.array(list(map(int, k.split('_')))) * CELL; r = Reader(d[k]); l = []; rough = lambda kind: kind < 3 or kind == 18
            for _ in range(r.next()): kind = r.next(); l.append((kind, [r.line(r.next(), rough(kind)) + corner for _ in range(r.next())]))
            stay = [(kind, g) for kind, g in l if kind != ROCK or np.hypot(*(g[0].mean(0) - (-7650, -3480))) > 330]
            stay = [(GRASS if kind == GARDEN and any(np.hypot(*(g[0].mean(0) - p)) < 5 for p in LAWNS) else kind, g) for kind, g in stay]
            if k == '-4_-2': stay = sorted([(kind, g) for kind, g in stay if not any(kind == GRASS and np.hypot(*(g[0].mean(0) - p.mean(0))) < 1 for p in mine)] + [(GRASS, [p]) for p in mine], key=lambda q: q[0])
            if k != '-4_-2' and [kind for kind, _ in stay] == [kind for kind, _ in l]: continue
            out = bytearray(); t = Trail(out, *map(int, k.split('_'))); number(out, len(stay))
            for kind, g in stay:
                number(out, kind); number(out, len(g))
                for q in g: number(out, len(q)); rough(kind) and t.rough(); t.go(q, 8 if rough(kind) else 1)
            number(out, m := r.next())   # lines, things and marks go on from the last place, as in shores.py
            for _ in range(m): number(out, kind := r.next()); number(out, r.next()); n = r.next(); number(out, n); q = r.line(n, kind == 11) + corner; kind == 11 and t.rough(); t.go(q, 8 if kind == 11 else 1)
            number(out, m := r.next()); [number(out, r.next()) for _ in range(m * 3)]; t.go(r.line(m) + corner); number(out, m := r.next())
            for _ in range(m): number(out, r.next()); t.go(r.line(1) + corner); [number(out, r.next()) for _ in range(3)]
            assert r.at == len(r.b), k
            if d[k] != (now := squeeze(out)): d[k] = now; new = True; print('lawns and rocks of', k, 'put right')
        if new: write('l/' + name, d)


def trees_():
    """No tree grows through the museum of 2019 or the pavilion: the city's list of canopies is from 2017."""
    b = [b for b in ellis.buildings() if 'Museum' in b.name and 'Liberty' in b.name][0]; g = shapely.union_all([shapely.make_valid(shapely.Polygon(p[:, :2] + (b.x, b.y))) for _, p in b.faces if np.ptp(p[:, 0]) > 1 and np.ptp(p[:, 1]) > 1]).buffer(1.5); shapely.prepare(g)
    for name in sorted(os.listdir(f'{SITE}/t')):
        d = read('t/' + name); new = False
        for k in {f'{i}_{j}' for i in (-4, -5) for j in (-2, -3)} & d.keys():
            i, j = map(int, k.split('_')); x, y, kind = felled(d[k]); gone = shapely.contains_xy(g, i * CELL + x * CELL / 4096, j * CELL + y * CELL / 4096)
            if gone.any(): d[k] = trees(x[~gone], y[~gone], kind[~gone]); new = True; print(gone.sum(), 'trees taken out')
        if new: write('t/' + name, d)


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
    write('piers.json', [squeeze(out), squeeze(two), *both[2:]]); print(many, 'sides of the shore are a wall now')


def squares():
    d = read('squares.json'); gone = {i for i, p in enumerate(d['parts']) if p[0] in ('ellis tower', 'ellis canopy')}; n = len(d['put']); d['put'] = [p for p in d['put'] if p[0] not in gone]; write('squares.json', d); print(n - len(d['put']), 'old shapes taken out')   # the shapes keep their numbers


if __name__ == '__main__': photo(); wall(); ground(); trees_(); shores(); squares()
