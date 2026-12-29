#!/usr/bin/env python3
"""Tells which sides of the map's land are a beach, where the sea runs out over sand in rows of surf, instead of a wall or a plain bank, and which shores around the city are banks.

usage: python3 tools/lawns/beaches.py WORK site/data      (needs numpy, scipy and shapely; run it after tools/lawns/pack.py; running it again changes nothing)

WORK/beaches.json: the beaches of the city's parks (NYC Open Data ijwa-mn2v), fetched here if it is not there. WORK/shoreland.pkl: OpenStreetMap's beaches of the whole region, from
`tools/streets/overture.py theme=base/type=land/ id,geometry,bbox,class,subtype` with F.CITY widened to the region; without it only the city's own are found.
Only shores with 4 km of open water before them count, sheltered ones keep their bank with its small waves.
Around the city nobody records sea walls; every pond had one. There a shore is a bank now, unless a house stands within 120 m of the coast, or within 20 m of a pond: a guess by rule.
Only within 30 km of the middle of the map, to save memory. WORK/boroughs.geojson: the outline of the city (gthc-hcne).
It writes a third text into site/data/piers.json, stretches of sides as in the second (see pack.py), takes these out of the second, and takes the sea walls along them out of site/data/l/.
It also puts parasols with towels (thing 28) on the beaches of the city's parks that lie on the open sea, thickest near the water and round every lifeguard's chair, a chair every 180 m, and lays planks (ground 19) where a pier begins on the sand (outlines: hydrography of the city's map, 6hbv-tek4).
Where the beaches are is on record. The surf is made up, see lawns.js (from close by) and shore.js (from the air), and so are all the parasols: a warm day in summer.
"""
import glob, json, os, pickle, sys, urllib.request
import numpy as np, shapely
from scipy.spatial import cKDTree
from shapely.geometry import shape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pack import CELL, Trail, number, squeeze
from shores import Reader, flat, rings

PARASOL, PLANKS = 28, 19
place = lambda g: shapely.transform(g, lambda c: (c - [-73.95, 40.73]) * [84478, 111049])


def sides(text):
    r = Reader(text); out = set(); at = 0
    for _ in range(r.next()): at += r.next(); n = r.next(); out.update(range(at, at + n)); at += n
    return out


def stretches(which, begins):
    """`begins`: the first side of every ring, where a stretch ends, too."""
    v = np.array(sorted(which)); out = bytearray(); cut = np.nonzero((np.diff(v) > 1) | np.isin(v[1:], begins))[0] + 1 if len(v) else []; runs = [(int(q[0]), len(q)) for q in np.split(v, cut)] if len(v) else []; last = 0; number(out, len(runs))
    for a, n in runs: number(out, a - last); number(out, n); last = a + n
    return squeeze(out)


def open_sea(a, b, land):
    """Which sides, from a to b, look out over 4 km of water: straight ahead, or half to the left and half to the right."""
    mid = (a + b) / 2; out = np.stack([b[:, 1] - a[:, 1], a[:, 0] - b[:, 0]], 1) / np.maximum(np.hypot(*(b - a).T), .01)[:, None]; dry = np.zeros(len(a), bool); dry[land.query(shapely.points(mid + out * 2), 'intersects')[0]] = True; out[dry] *= -1; free = np.zeros((3, len(a)), bool)
    for q, turn in zip(free, (-.7, 0, .7)):
        way = out @ np.array([[np.cos(turn), np.sin(turn)], [-np.sin(turn), np.cos(turn)]]); q[:] = True; q[land.query(shapely.linestrings(np.stack([mid + out * 12 + way * 10, mid + way * 4000], 1)), 'intersects')[0]] = False
    return free[1] & (free[0] | free[2]) | free[0] & free[2]


def whole(k, long, wide):
    """A beach has surf along all of it or not at all: sides that follow each other go with most of their length. Below 120 m of surf it isn't worth it."""
    out = np.zeros(len(k), bool)
    for q in np.split(np.arange(len(k)), np.nonzero(np.diff(k) > 2)[0] + 1): out[q] = long[q][wide[q]].sum() > max(.5 * long[q].sum(), 120)
    return out


def houses(site):
    """The middles of the houses around the city."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'metro')); from measured import square; out = []
    for f in glob.glob(site + '/[mf]/*.json'):
        for k, v in json.load(open(f)).items():
            if isinstance(v, str) and len(mid := square(v)[1]): out.append(mid + np.array(k.split('_'), int) * CELL)
    return cKDTree(np.concatenate(out))


def main(work, site):
    file = work + '/beaches.json'
    if not os.path.exists(file): urllib.request.urlretrieve('https://data.cityofnewyork.us/resource/ijwa-mn2v.json?$limit=1000', file)
    parks = [place(shape(r['multipolygon'])) for r in json.load(open(file)) if r.get('multipolygon')]; more = []
    if os.path.exists(work + '/shoreland.pkl'): more = [place(g) for r in pickle.load(open(work + '/shoreland.pkl', 'rb')) if r['class'] == 'beach' and (g := shapely.from_wkb(r['geometry'])).geom_type.endswith('Polygon')]
    file = work + '/piers.geojson'
    if not os.path.exists(file): urllib.request.urlretrieve("https://data.cityofnewyork.us/resource/6hbv-tek4.geojson?$limit=9000&$where=feat_code='2800'", file)
    sand = shapely.buffer(shapely.buffer(shapely.union_all(parks), 14), -14); decks = [q for f in json.load(open(file))['features'] if f['geometry'] and (g := shapely.make_valid(place(shape(f['geometry'])))).intersects(sand) for q in shapely.get_parts(shapely.intersection(g, shapely.buffer(sand, 40)).simplify(.3)) if q.geom_type == 'Polygon' and q.intersection(sand).area > 150]; walks = shapely.STRtree(decks)
    file = work + '/boroughs.geojson'
    if not os.path.exists(file): urllib.request.urlretrieve('https://data.cityofnewyork.us/resource/gthc-hcne.geojson', file)
    city = shapely.buffer(shapely.union_all([shapely.simplify(shapely.make_valid(place(shape(f['geometry']))), 5) for f in json.load(open(file))['features']]), 60); shapely.prepare(city); homes = houses(site); soft = []
    beach = set(); calm = set(); at = 0; ground = json.load(open(site + '/base.json'))['land']; begins = np.cumsum([0] + [len(r) // 2 for p in ground for r in p]); land = shapely.STRtree([q for p in ground for q in flat(rings(p))]); lines = []; trees = [(shapely.STRtree(parks), 45), (shapely.STRtree(more), 15)] if more else [(shapely.STRtree(parks), 45)]
    for pond, ring in ((n > 0, r) for p in ground for n, r in enumerate(p)):
        c = np.cumsum(np.array(ring, float).reshape(-1, 2), 0) / 10; d = np.roll(c, -1, 0); mid = shapely.points((c + d) / 2); on = np.zeros(len(c), bool)
        for t, far in trees: on[t.query(mid, 'dwithin', distance=far)[0]] = True
        if on.any():
            k = np.nonzero(on)[0]; wide = whole(k, np.hypot(*(d[k] - c[k]).T), open_sea(c[k], d[k], land)); calm.update(at + int(i) for i in k[~wide])
            for i in k[wide]: beach.add(at + int(i)); lines.append((c[i], d[i]))
        m = (c + d) / 2; k = np.nonzero(~on & ~shapely.contains_xy(city, m) & (homes.query(m)[0] > (20 if pond else 120)) & (np.abs(m) < 30000).all(1))[0]; calm.update(at + int(i) for i in k); soft += [(c[i], d[i]) for i in k]; at += len(c)
    pier = json.load(open(site + '/piers.json')); bank = sides(pier[1]) | (sides(pier[2]) if len(pier) > 2 else set()); json.dump([pier[0], stretches((bank | calm) - beach, begins), stretches(beach, begins)], open(site + '/piers.json', 'w'), separators=(',', ':'))
    lines = shapely.linestrings(np.array(lines)); print(len(beach), 'sides,', round(shapely.length(lines).sum() / 1000), 'km of beach'); tree = shapely.STRtree(lines); gone = 0; soft = shapely.linestrings(np.array(soft)); print(round(shapely.length(soft).sum() / 1000), 'km of banks around the city'); away = shapely.STRtree(np.concatenate([lines, soft])); spots = parasols(shapely.difference(sand, shapely.buffer(shapely.union_all(decks), 3)), tree, land); put = 0
    for f in sorted(glob.glob(site + '/l/*.json')):
        d = json.load(open(f)); changed = False
        for name, text in d.items():
            i, j = map(int, name.split('_')); corner = np.array([i, j]) * CELL; mine = spots[((spots[:, :2] // CELL) == [i, j]).all(1)]; box = shapely.box(*corner, *corner + CELL)
            if not len(mine) and not len(away.query(shapely.box(*corner - 50, *corner + CELL + 50))): continue
            r = Reader(text); shapes = []; rest = []; cut = 0
            for _ in range(r.next()): k = r.next(); shapes.append((k, [r.line(r.next(), k < 3 or k == 18) for _ in range(r.next())]))
            laid = [shapely.Polygon(c[0]).centroid for k, c in shapes if k == PLANKS]; more_ = [shapely.set_precision(shapely.transform(p, lambda c: c - corner), .25) for q in walks.query(box) for p in shapely.get_parts(shapely.intersection(decks[q], box)) if p.geom_type == 'Polygon' and p.area > 40]
            more_ = [p for p in more_ if not any(p.centroid.distance(l) < 2 for l in laid)]; shapes += [(PLANKS, [shapely.get_coordinates(q)[:-1] for q in shapely.get_rings(p)]) for p in more_]
            for _ in range(r.next()):
                k, wide, n = r.next(), r.next(), r.next(); c = r.line(n, k == 11)
                if k not in (10, 11) or n < 2: rest.append((k, wide, c)); continue
                hit = np.zeros(n - 1, bool); hit[away.query(shapely.points((c[1:] + c[:-1]) / 2 + corner), 'dwithin', distance=6)[0]] = True; cut += np.hypot(*(c[1:] - c[:-1])[hit].T).sum(); a = 0
                for q in range(n):
                    if q == n - 1 or hit[q]:
                        if q > a: rest.append((k, wide, c[a:q + 1]))
                        a = q + 1
            m = r.next(); kind, own, turn = (np.cumsum([r.next() for _ in range(m)]).astype(int) for _ in range(3)); at = r.line(m); keep = kind != PARASOL
            if not cut and not len(mine) and keep.all() and not more_: continue
            order = np.lexsort((mine[:, 1], mine[:, 0] // 250)); mine = mine[order]; put += len(mine)
            kind = np.concatenate([kind[keep], np.full(len(mine), PARASOL)]); own = np.concatenate([own[keep], mine[:, 2]]); turn = np.concatenate([turn[keep], mine[:, 3]]); at = np.concatenate([at[keep], mine[:, :2] - corner])
            out = bytearray(); t = Trail(out, i, j); number(out, len(shapes)); gone += cut; changed = True
            for k, c in shapes:
                number(out, k); number(out, len(c))
                for q in c: number(out, len(q)); (k < 3 or k == 18) and t.rough(); t.go(q + corner, 8 if k < 3 or k == 18 else 1)
            number(out, len(rest))
            for k, wide, c in rest: number(out, k); number(out, wide); number(out, len(c)); k == 11 and t.rough(); t.go(c + corner, 8 if k == 11 else 1)
            number(out, len(kind))
            for v in (kind, own, turn): [number(out, q) for q in np.diff(v.astype(int), prepend=0)]
            t.go(at + corner); number(out, m := r.next())
            for _ in range(m): number(out, r.next()); t.go(r.line(1) + corner); [number(out, r.next()) for _ in range(3)]
            assert r.at == len(r.b), name; d[name] = squeeze(out)
        if changed: json.dump(d, open(f, 'w'), separators=(',', ':'))
    print(round(gone / 1000, 1), 'km of sea wall taken away,', put, 'parasols,', len(decks), 'piers')


def parasols(sand, sea, land):
    """x, y, a number of its own and an angle (128 = a full turn) for each."""
    rand = np.random.default_rng(7); W, S, E, N = sand.bounds; n = int((E - W) * (N - S) / 45); p = rand.uniform((W, S), (E, N), (n, 2)); shapely.prepare(sand); p = p[shapely.contains_xy(shapely.buffer(sand, -4), p)]; g = shapely.points(p)
    dry = np.zeros(len(p), bool); dry[land.query(g, 'intersects')[0]] = True; a, b = sea.query(g, 'dwithin', distance=95); far = np.full(len(p), 1e9); np.minimum.at(far, a, shapely.distance(g[a], sea.geometries[b]))
    way = sand.length and (p[:, 0] * .97 + p[:, 1] * .24) / 180; chair = np.abs(way - np.floor(way) - .5) * 180   # metres along the shore from the nearest chair
    town = np.exp(-np.hypot(p[:, 0] + 2700, p[:, 1] + 17500) / 900) + .55 * np.exp(-np.hypot(p[:, 0] - 11200, p[:, 1] + 16700) / 1500) + .30   # busiest by the amusement parks, then at Rockaway's 90s and 100s
    much = np.clip(town, 0, 1) * (.35 + .65 * np.exp(-(chair / 38) ** 2)) * np.exp(-((far - 30) / 26) ** 2) * dry; p = p[(far > 11) & (rand.random(len(p)) < much * .62)]
    keep = np.ones(len(p), bool); pairs = shapely.STRtree(shapely.points(p)).query(shapely.points(p), 'dwithin', distance=3.6); keep[pairs[1][pairs[0] < pairs[1]]] = False; p = p[keep]
    return np.column_stack([p, rand.integers(0, 256, len(p)), rand.integers(0, 128, len(p))])


if __name__ == '__main__': main(*sys.argv[1:3])
