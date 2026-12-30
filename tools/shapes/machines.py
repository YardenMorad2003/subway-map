"""Real cooling machines and water tanks on the roofs, from the city's own lists, in place of the made-up ones.

usage: python3 tools/shapes/machines.py site/data                 after on_roofs.py and in place of tanks.py; may run again at any time
       python3 tools/shapes/machines.py --clean WORK [site/data]  makes machines.npz from the city's files in WORK (see fetch() for what they are)

machines.npz, cleaned:
  machines: x, y, half width, half depth, angle. Every cooling tower and rooftop air conditioner over 1.2 m across, drawn by the city from its aerial photos of March 2022 (NYC Open Data x748-37q7).
  tanks: buildings that reported a drinking water tank in 2023 or later (gjm4-k24g): outline, how many tanks, height, year built.
Left out: machines on the ground, on houses built or torn down in 2022 or later, slivers and outlines as large as a whole roof.

Measured: where a machine stands, its width, depth and angle; its height where the laser scan of 2017 has a box in the same place. Known: which houses have a tank, and how many.
A guess: the height of the other machines, by their size (the middle height of those that the scan saw). Made up: how a machine looks. Where on its roof a tank stands is measured if the scan has a tank or a box of that size and height there, else made up.

In d/ and tops.json a box whose angle is an odd number is such a machine; all others get an even angle, and the map draws no fans on them.
"""
import base64
import glob
import json
import multiprocessing
import os
import sys
import zlib
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'icons')]
from on_roofs import SHIFT, STACKED, one, packed, signed, two, unpack, unzip
CELL = 2000; WOOD = (112, 88, 66); GREY = (150, 150, 146); FILE = f'{HERE}/machines.npz'
TALL = [(2.5, 1.0), (5, 1.3), (9, 1.8), (20, 2.4), (45, 3.2), (100, 4.2), (1e9, 5.)]   # up to so many m2: height of a machine nobody measured


def metres(g): return shapely.transform(g, lambda c: np.c_[(c[:, 0] + 73.95) * 84478, (c[:, 1] - 40.73) * 111049])
def guess(a): return next(h for most, h in TALL if a <= most)
def box(x, y, w, d, a):
    c, s = np.cos(a), np.sin(a); return shapely.polygons(np.stack([np.stack([x + u * w * c - v * d * s, y + u * w * s + v * d * c], -1) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))], -2))


def clean(work):
    """WORK/machines-*.geojson: x748-37q7. WORK/tanks.csv: bin, tanks. WORK/foot.json: {bin: [rows of 5zhs-2jue]} of the houses with tanks. WORK/new.json, gone.json: outlines (GeoJSON) of houses built and torn down, with their years."""
    F = [f for n in sorted(glob.glob(f'{work}/machines-*.geojson')) for f in json.load(open(n))['features']]; say = {'on the list': len(F)}
    F = [f for f in F if f['properties'].get('sub_featur') != '212010']; say['on the ground'] = say['on the list'] - len(F); G = shapely.make_valid(np.array([metres(shapely.geometry.shape(f['geometry'])) for f in F]))
    _, k = np.unique(shapely.to_wkb(shapely.normalize(shapely.set_precision(G, .1))), return_index=True); say['twice'] = len(G) - len(k); G = G[np.sort(k)]
    late = []
    for f, key in (('new', 'construction_year'), ('gone', 'demolition_year')): late += [metres(shapely.geometry.shape(q['geometry'])) for q in json.load(open(f'{work}/{f}.json'))['features'] if q['geometry'] and int(float(q['properties'].get(key) or 0)) >= 2022]
    hit = shapely.STRtree(shapely.make_valid(np.array(late))).query(shapely.centroid(G), 'within')[0]; keep = np.ones(len(G), bool); keep[hit] = False; say['on houses built or gone since 2022'] = int((~keep).sum()); G = G[keep]
    O = shapely.get_coordinates(shapely.oriented_envelope(G)).reshape(-1, 5, 2); e, f = O[:, 1] - O[:, 0], O[:, 2] - O[:, 1]; w, d = np.hypot(*e.T) / 2, np.hypot(*f.T) / 2; a = shapely.area(G); fill = a / np.maximum(w * d * 4, .01); bad = (np.minimum(w, d) < .45) | (a > 400) | (fill < .6); say['slivers, crooked or far too large'] = int(bad.sum())
    q = np.sqrt(np.clip(fill, .5, 1)); M = np.c_[O[:, :4].mean(1) + SHIFT, w * q, d * q, np.arctan2(e[:, 1], e[:, 0]) % np.pi][~bad]
    T = box(*M.T); i, j = shapely.STRtree(T).query(T, 'intersects'); m = i < j; i, j = i[m], j[m]; s = shapely.area(shapely.intersection(T[i], T[j])) / np.minimum(shapely.area(T[i]), shapely.area(T[j])); less = np.where(shapely.area(T[i]) < shapely.area(T[j]), i, j)[s > .6]; M = np.delete(M, np.unique(less), 0); say['inside another'] = len(np.unique(less)); say['left'] = len(M)
    import csv; foot = json.load(open(f'{work}/foot.json')); rows = list(csv.DictReader(open(f'{work}/tanks.csv'))); shapes, facts = [], []; told = {'houses with tanks on the list': len(rows)}
    for r in rows:
        at = [q for q in foot.get(r['bin'], []) if q.get('the_geom')]
        if not at or r['bin'][1:] == '000000': continue
        g = shapely.make_valid(shapely.union_all([metres(shapely.geometry.shape(q['the_geom'])) for q in at])); g = shapely.transform(g, lambda c: c + SHIFT); shapes.append(shapely.simplify(g, .2)); facts.append([int(r['tanks']), max(float(q.get('height_roof') or 0) for q in at) * .3048, max(int(float(q.get('construction_year') or 0)) for q in at)])
    told['still standing, with an outline'] = len(shapes); print(say, told); size = shapely.get_num_coordinates(shapes); C = [shapely.to_wkb(shapely.set_precision(g, .1)) for g in shapes]
    np.savez_compressed(FILE, at=np.round(M[:, :2] * 10).astype(np.int32), size=np.round(M[:, 2:4] * 100).astype(np.uint16), turn=np.round(M[:, 4] * 1000).astype(np.uint16), wkb=np.frombuffer(b''.join(C), np.uint8), length=np.array([len(c) for c in C]), facts=np.array(facts, np.float32))


def known():
    z = np.load(FILE); at = np.r_[0, np.cumsum(z['length'])]; raw = z['wkb'].tobytes(); return np.c_[z['at'] / 10, z['size'] / 100, z['turn'] / 1000], shapely.make_valid(np.array([shapely.from_wkb(raw[a:b]) for a, b in zip(at, at[1:])])), z['facts']


class Roofs:
    """The level and sloping faces of a square seen from above: which one is on top at a place."""
    def __init__(self, rings, top, flat, of): self.g = shapely.make_valid(np.array(rings, object)); self.top, self.flat, self.of = map(np.asarray, (top, flat, of)); self.tree = shapely.STRtree(self.g)
    def at(self, p):
        k = self.tree.query(p, 'intersects'); return int(k[np.argmax(self.top[k])]) if len(k) else -1
    def near(self, p, far): k = self.tree.query(p, 'dwithin', distance=far); return int(k[np.argmin(shapely.distance(self.g[k], p) - self.top[k] * 1e-4)]) if len(k) else -1


class Thing:
    __slots__ = 'x', 'y', 'z', 'w', 'd', 'a', 'h', 'roof', 'kids', 'cool', 'rgb', 'g', 'new'
    def __init__(self, x, y, z, w, d, a, h, roof, cool=False, rgb=None, new=False): self.x, self.y, self.z, self.w, self.d, self.a, self.h, self.roof, self.cool, self.rgb, self.new = x, y, z, w, d, a, h, roof, cool, rgb, new; self.kids = []; self.g = shapely.Point(x, y).buffer(w) if d == 0 else box(x, y, w, d, a)


def square(job):
    key, raw, icon = job; i, j = map(int, key.split('_')); home = np.array([i, j]) * CELL; D = unpack(raw); at = np.r_[D['first'], len(D['p'])]; P = D['p'] / 10 + home; count = dict.fromkeys(('machines', 'measured height', 'on a box', 'no roof', 'already there', 'boxes gone', 'tanks known', 'tanks seen', 'tanks from a box', 'tanks placed', 'made-up tanks gone', 'full'), 0)
    rings = [shapely.Polygon(P[at[r]:at[r + 1]]) for r in range(D['R'])]; top = list(D['top']); flat = list((D['kind'] & 7) == 0); of = list(D['of']); mine = len(rings)
    for p, z, level, b in ICONS:
        if p[:, 0].max() > home[0] and p[:, 0].min() < home[0] + CELL and p[:, 1].max() > home[1] and p[:, 1].min() < home[1] + CELL: rings.append(shapely.Polygon(p[:, :2])); top.append(z); flat.append(level); of.append(D['B'] + b)
    R = Roofs(rings, top, flat, of); owner = {}; T = D['T']; k = 0; all_ = []   # owner: things of a house of d/ by its number, of drawn houses under -1
    for b in range(D['B']):
        for _ in range(D['many'][b]):
            on, x, y, w, d, a, h = (int(t[k]) for t in T); k += 1; q = Thing((D['start'][b, 0] + x) / 10 + home[0], (D['start'][b, 1] + y) / 10 + home[1], 0, w / 5, d / 5, a * np.pi / 256, h / 10, D['lead'][b] + on, bool(a & 1) and d > 0)
            if on == STACKED and owner.get(b): u = owner[b][-1]; q.roof = u.roof; q.z = u.z + u.h; u.kids.append(q)
            else:
                if on == STACKED: q.roof = D['lead'][b]
                q.z = D['top'][min(q.roof, D['R'] - 1)]; owner.setdefault(b, []).append(q)
    n = int(np.frombuffer(icon[:4], '<u4')[0]) if icon else 0
    if n:
        t = np.frombuffer(icon[4:], np.uint8).reshape(13, n).astype(int)
        for z, x, y, w, d, a, h, *c in np.stack([t[0] | t[1] << 8, t[2] | t[3] << 8, t[4] | t[5] << 8, *t[6:]], 1).tolist(): owner.setdefault(-1, []).append(Thing(x / 10 + home[0], y / 10 + home[1], z / 10, w / 5, d / 5, a * np.pi / 256, h / 10, -1, bool(a & 1) and d > 0, tuple(c)))
    def flatten(): return [(b, q, u) for b, l in owner.items() for u in l for q in (u, *u.kids)]
    inside = lambda x, y: home[0] <= x < home[0] + CELL and home[1] <= y < home[1] + CELL
    every = flatten(); tree = shapely.STRtree([q.g for _, q, _ in every]); M = MACHINES[(MACHINES[:, 0] >= home[0] - 3) & (MACHINES[:, 0] < home[0] + CELL + 3) & (MACHINES[:, 1] >= home[1] - 3) & (MACHINES[:, 1] < home[1] + CELL + 3)]
    put = []; standing = set()
    for x, y, w, d, a in M:
        p = shapely.Point(x, y); r = R.at(p)
        if r < 0:   # beside a roof: up to 1.5 m it goes to that roof's edge, further off it has no house on the map
            r = R.near(p, 1.5)
            if r < 0: count['no roof'] += inside(x, y); continue
        if not R.flat[r]: count['no roof'] += inside(x, y); continue
        room = R.g[r].buffer(-min(w, d) - .1)
        if not room.is_empty and 0 < (far := room.distance(p)) < 2: q = shapely.get_coordinates(shapely.shortest_line(p, room))[1]; x, y = q; p = shapely.Point(x, y)
        elif not R.g[r].dwithin(p, .05): count['no roof'] += inside(x, y); continue
        if not inside(x, y): continue
        put.append((x, y, w, d, a, r, box(x, y, w, d, a)))
    if put:   # how much of each box the machines cover
        g = np.array([v[6] for v in put]); m, e = tree.query(g, 'intersects') if every else (np.zeros(0, int), np.zeros(0, int)); share = shapely.area(shapely.intersection(g[m], np.array([q.g for _, q, _ in every], object)[e])) if len(e) else np.zeros(0); size = np.array([max(q.g.area, .1) for _, q, _ in every]); cover = np.bincount(e, share, len(every)) / size if every else []
        touch = {}; [touch.setdefault(a, []).append((s, b)) for a, b, s in zip(m, e, share)]
        gone = set(); same = {}   # machines of an earlier run, the only odd angles that count
        for n_, (x, y, w, d, *_) in enumerate(put):
            for s, e in touch.get(n_, []):
                q = every[e][1]
                if q.cool and np.hypot(q.x - x, q.y - y) < .16 and min(abs(q.w - max(w, .4)), abs(q.w - max(d, .4))) < .11 and min(abs(q.d - max(d, .4)), abs(q.d - max(w, .4))) < .11: same[n_] = e
        standing = set(same.values())
        for n_, (b, q, u) in enumerate(every): q.cool = q.cool and n_ in standing
        for n_, (b, q, u) in enumerate(every):
            if q.cool or q.h > 9: continue
            if (cover[n_] > .55 or cover[n_] > .3 and q.h < 3.2) and size[n_] > .8 and not (q.kids and q.g.area > 30): gone.add(n_)
        for n_, (x, y, w, d, a, r, g_) in enumerate(put):
            over = sorted(touch.get(n_, []), key=lambda v: -v[0]); area = w * d * 4
            if n_ in same: count['already there'] += 1; continue
            seen = next((every[e][1] for s, e in over if e in gone and s > .25 * area), None); h = seen.h if seen else guess(area); h = float(np.clip(h, .7, max(1.6, 1.5 * np.sqrt(area)))); base = z = R.top[r]; house = int(R.of[r]); b = house if house < D['B'] else -1; under = None
            for s, e in over:
                if e in gone: continue
                o, q, u = every[e]
                if o == b and q is u and q.d and q.g.contains(shapely.Point(x, y)) and q.g.area > 1.3 * area and (b >= 0) == (q.roof >= 0): under = q; break
            if under: z = under.z + under.h; count['on a box'] += 1
            t = Thing(x, y, z, max(w, .4), max(d, .4), a, h, r if b >= 0 else -1, True, TINT[house - D['B']] if b < 0 else None, True); count['machines'] += 1; count['measured height'] += seen is not None
            (under.kids if under and b >= 0 else owner.setdefault(b, [])).append(t)
        dead = {id(every[n_][1]) for n_ in gone}; count['boxes gone'] += len(dead)
        for b in owner:
            for u in owner[b]: u.kids = [q for q in u.kids if id(q) not in dead]
            owner[b] = [v for u in owner[b] for v in ([u] if id(u) not in dead else [q for q in u.kids if q.new or not setattr(q, 'z', u.z)])]   # what stood on a box that went stands on the roof
    keep = {id(every[e][1]) for e in standing}
    for b, q, u in flatten(): q.cool = q.cool and (q.new or id(q) in keep)
    water(home, D, R, owner, flatten, count, inside)
    # back into the two forms
    many = np.zeros(D['B'], int); rows = [[] for _ in range(7)]
    angle = lambda q: (int(round((q.a % np.pi) / np.pi * 128)) % 128 * 2 + q.cool) if not q.cool else int(round(((q.a % np.pi) / np.pi * 256 - 1) / 2)) % 128 * 2 + 1
    for b in range(D['B']):
        for u in sorted(owner.get(b, []), key=lambda u: not u.cool):
            if u.roof - D['lead'][b] > 254: count['full'] += 1; continue
            for q in (u, *u.kids):
                if many[b] >= 250: count['full'] += 1; break
                many[b] += 1
                for c, v in zip(rows, (u.roof - D['lead'][b] if q is u else STACKED, (q.x - home[0]) * 10 - D['start'][b, 0], (q.y - home[1]) * 10 - D['start'][b, 1], max(q.w * 5, 1), q.d and max(q.d * 5, 1), angle(q), q.h * 10)): c.append(v)
    head = D['head'].copy(); head[5] = len(rows[0]); c = np.array(rows, float); m = 28 + 3 * D['B']
    out = head.astype('<u4').tobytes() + raw[28:m] + many.astype(np.uint8).tobytes() + raw[m + D['B']:D['before']] + one(c[0]) + signed(c[1]) + signed(c[2]) + b''.join(one(v) for v in c[3:]) + raw[D['after']:]
    drawn = [q for q in owner.get(-1, [])]; a = np.array([[q.z * 10, (q.x - home[0]) * 10, (q.y - home[1]) * 10, max(q.w * 5, 1), q.d and max(q.d * 5, 1), angle(q), q.h * 10, *(q.rgb or GREY)] for q in drawn], float).reshape(-1, 10)
    top_ = np.uint32(len(a)).tobytes() + b''.join(two(a[:, n]) for n in range(3)) + b''.join(one(a[:, n]) for n in range(3, 10)); return key, packed(out), packed(top_) if drawn or icon else None, count


def water(home, D, R, owner, flatten, count, inside):
    """The tanks of houses that reported one, and those made up by tanks.py on houses that did not go."""
    from tanks import places
    every = flatten(); tree = shapely.STRtree([shapely.Point(q.x, q.y) for _, q, _ in every]); near = FAKE[(np.abs(FAKE - home - CELL / 2) < CELL / 2 + 5).all(1)]; listed = shapely.STRtree(HOUSES)
    dead = set()
    for x, y in near:
        for e in tree.query(shapely.Point(x, y), 'dwithin', distance=.3):
            if every[e][1].d == 0 and not len(listed.query(shapely.Point(x, y), 'dwithin', distance=1.5)): dead.add(id(every[e][1])); count['made-up tanks gone'] += 1
    for b in owner:
        for u in owner[b]: u.kids = [q for q in u.kids if id(q) not in dead]
        owner[b] = [u for u in owner[b] if id(u) not in dead]
    every = flatten(); tree = shapely.STRtree([shapely.Point(q.x, q.y) for _, q, _ in every])
    for h in listed.query(shapely.box(*home, *(home + CELL)), 'intersects'):
        g = HOUSES[h]; want, high, year = FACTS[h]; c = shapely.point_on_surface(g)
        if not inside(c.x, c.y): continue
        count['tanks known'] += int(want); things = [every[e] for e in tree.query(g.buffer(.8), 'contains')]; has = sum(q.d == 0 for _, q, _ in things); count['tanks seen'] += min(has, int(want)); left = min(int(want), 4)
        if has or high < 15 or year >= 1970: continue   # where the scan saw one, that will do; lower houses and younger towers have theirs inside, behind walls
        tall = max([q.z + q.h for _, q, _ in things], default=0)
        fit = [(b, q, u) for b, q, u in things if q.d and not q.cool and not q.kids and 1.3 < min(q.w, q.d) and max(q.w, q.d) < 3.4 and max(q.w, q.d) / min(q.w, q.d) < 1.35 and 3.6 < q.h < 9.5 and q.z > tall - 14]; fit.sort(key=lambda v: (v[1] is v[2], -v[1].z - v[1].h))
        for b, q, u in fit[:left]: q.w = float(np.clip((q.w + q.d) / 2, 1.5, 3)); q.d = 0; q.h = float(np.clip(q.h, 4.5, 8)); q.cool = False; left -= 1; count['tanks from a box'] += 1
        if left <= 0: continue
        k = [e for e in R.tree.query(g, 'intersects') if R.flat[e] and shapely.area(shapely.intersection(R.g[e], g)) > .6 * R.g[e].area]
        if not k or max(R.top[e] for e in k) < 15: continue
        flat = {}; [flat.setdefault(round(R.top[e] * 2) / 2, []).append(R.g[e]) for e in k]; boxes = np.array([[q.x, q.y, q.z, q.w, q.d or q.w, q.h, q.a] for _, q, _ in things], float).reshape(-1, 7); n = zlib.crc32(g.wkb); r = 1.75 + n % 7 * .1; tall = 5.4 + n // 7 % 9 * .25
        for x, y, z in places([(z, shapely.union_all(s)) for z, s in flat.items()], boxes, r, left):
            e = R.at(shapely.Point(x, y))
            if e < 0 or not inside(x, y): continue
            b = int(R.of[e]) if R.of[e] < D['B'] else -1; under = next((u for o, q, u in things if o == b and q is u and q.d and abs(q.z + q.h - z) < .3 and q.g.dwithin(shapely.Point(x, y), .1)), None); t = Thing(x, y, z, r, 0, 0, tall, e if b >= 0 else -1, False, WOOD); count['tanks placed'] += 1
            (under.kids if under and b >= 0 else owner.setdefault(b, [])).append(t)


def setup(site):
    global ICONS, TINT, MACHINES, HOUSES, FACTS, FAKE
    from on_roofs import drawn
    ICONS, TINT = drawn(f'{site}/icons.json'); MACHINES, HOUSES, FACTS = known(); FAKE = np.array([t[:2] for l in json.load(open(f'{HERE}/tanks.json')).values() for t in l])


def run(site, only=()):
    files = {f: json.load(open(f)) for f in sorted(glob.glob(f'{site}/d/*.json'))}; tops = json.load(open(f'{site}/tops.json')); jobs = [(k, unzip(v), unzip(tops[k]) if k in tops else None) for d in files.values() for k, v in d.items() if not only or k in only]; total = {}; where = {k: d for d in files.values() for k in d}
    setup(site)   # once, for all helpers
    with ProcessPoolExecutor(int(os.environ.get('JOBS', 4)), mp_context=multiprocessing.get_context('fork')) as pool:
        for key, new, icon, count in pool.map(square, jobs, chunksize=1):
            where[key][key] = new
            if icon: tops[key] = icon
            for k, v in count.items(): total[k] = total.get(k, 0) + v
    for f, d in files.items(): json.dump(d, open(f, 'w'), separators=(',', ':'))
    json.dump(dict(sorted(tops.items())), open(f'{site}/tops.json', 'w'), separators=(',', ':')); print({k: int(v) for k, v in total.items()}, 'd/', sum(map(os.path.getsize, files)) >> 10, 'KB, tops.json', os.path.getsize(f'{site}/tops.json') >> 10, 'KB')
    from crowns import clear; clear(site)


if __name__ == '__main__':
    if sys.argv[1] == '--clean': clean(sys.argv[2])
    else: run(sys.argv[1], sys.argv[2:])
