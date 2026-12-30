#!/usr/bin/env python3
"""Checks the city's lists of what lies on the ground against the map before any of it is drawn: doubles, what is gone, and what would lie in a house, on a road or in the water.

usage: python3 tools/opendata/check.py CITY WORK site/data      (needs numpy, shapely, opencv; five minutes on four cores; WORK keeps the houses, so a second run takes one)

CITY holds the lists as tools/opendata/README.md says (swimming-pools.geojson.gz and so on, NYC Open Data, cleaned once: broken outlines repaired, exact doubles gone). Writes WORK/checked.pkl, {name: [(outline in metres of the map, facts)]},
and WORK/report.json, which says how many went and why. The next steps read checked.pkl: ground.py, boards.py.

The rules, all worked out here and tried by eye on the photo:
  pools       what lies more than half in a house is on or in it (roof-life.js has pools on roofs); otherwise the part in the house goes, as its outline leans by a metre or two. On a road or in the river: gone.
              Those of parks are on the map already (site/data/l/); near.py puts these in their place.
  lots        houses, roads, water and lawns are cut out, with what is left narrower than 3 m; under 90 m2 is no lot.
  billboards  one of two that lie on each other; on the water, gone. What it stands on, a roof or the ground, is noted for boards.py.
  gantries    only where a road runs under them.
  plazas, gardens   houses are cut out; gardens also lose what lies on a road.
"""
import collections, gzip, json, os, pickle, sys, time
from multiprocessing import Pool

import numpy as np, shapely
from shapely.geometry import shape

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', 'roofs'), os.path.join(HERE, '..', 'lawns')]
from read import base, metres, streets  # noqa: E402
sys.path.insert(0, os.path.join(HERE, '..', 'lawns')); from boards import Text, coarse  # noqa: E402
from common import Roofs  # noqa: E402

NAMES = 'swimming-pools parking-lots billboards highway-sign-gantries pedestrian-plazas community-gardens'.split(); CELL = 2000
parts = lambda g: [p for p in shapely.get_parts(shapely.get_parts(g)) if p.geom_type == 'Polygon']


def load(folder, name):
    f = json.load(gzip.open(f'{folder}/{name}.geojson.gz'))['features']
    return [(p, x['properties']) for x in f for p in parts(shapely.make_valid(shapely.transform(shape(x['geometry']), metres))) if p.area > .5]


def start(site): global R; R = Roofs(site)
def houses(c): return [(np.asarray(r[0])[:, :2], float(r[1])) for r in R.all(*c) if len(r[0]) > 2]


class Under:
    """Outlines to ask what lies over a shape."""
    def __init__(self, g, facts=None): self.g = np.asarray(g, object); self.f = facts; self.t = shapely.STRtree(self.g)
    def over(self, q, d=0):
        k = self.t.query(q, 'dwithin', distance=d) if d else self.t.query(q, 'intersects'); return k
    def all(self, q, wide=0):
        k = self.t.query(q, 'intersects'); return shapely.union_all(shapely.buffer(self.g[k], wide)) if len(k) else None


def doubles(l, share=.3, d=0):
    """Of two that lie on each other the larger stays."""
    g = np.array([a for a, _ in l], object); size = shapely.area(g); t = shapely.STRtree(g); a, b = t.query(g, 'intersects'); keep = a < b; a, b = a[keep], b[keep]; both = shapely.area(shapely.intersection(g[a], g[b])); hit = both > share * np.minimum(size[a], size[b])
    out = {int(x if size[x] < size[y] else y) for x, y in zip(a[hit], b[hit])}; return [v for k, v in enumerate(l) if k not in out], len(out)


def main(city, work, site):
    t0 = time.time(); os.makedirs(work, exist_ok=True); L = {n: load(city, n) for n in NAMES}; count = {n: collections.Counter(there=len(v)) for n, v in L.items()}; cells = sorted({(int(x // CELL), int(y // CELL)) for v in L.values() for g, _ in v for x, y in [g.representative_point().coords[0]]})
    keep = f'{work}/houses.pkl'
    if not os.path.exists(keep):
        with Pool(4, start, (site,)) as pool: pickle.dump([r for v in pool.imap(houses, cells, 4) for r in v], open(keep, 'wb'))
    rings = pickle.load(open(keep, 'rb')); high = np.array([z for _, z in rings]); n = np.array([len(p) for p, _ in rings]); g = shapely.polygons(shapely.linearrings(np.concatenate([p for p, _ in rings]), indices=np.repeat(np.arange(len(n)), n))); ok = high > 2.2; g = g[ok]; high = high[ok]; bad = ~shapely.is_valid(g); g[bad] = shapely.make_valid(g[bad])
    house = Under(g, high); print(len(g), 'roofs,', round(time.time() - t0), 's', flush=True)
    s = streets(site); kinds = np.array(s.p.tolist()); road = Under(s.g[kinds == 0]); shore = base(site)[0]; tiles = [shapely.clip_by_rect(shore, x * 500, y * 500, x * 500 + 500, y * 500 + 500) for x, y in {(int(q.x // 500), int(q.y // 500)) for v in L.values() for q in shapely.centroid(np.array([g for g, _ in v], object))}]; tiles = np.concatenate(tiles); land = Under(shapely.make_valid(tiles[~shapely.is_empty(tiles)])); there = collections.defaultdict(list)
    for f in os.listdir(f'{site}/l'):
        for k, v in json.load(open(f'{site}/l/{f}')).items():
            t = Text(v); o = np.array([int(q) for q in k.split('_')]) * CELL
            for _ in range(t.n()):
                kind = t.n(); r = [t.line(t.n(), coarse(kind)) for _ in range(t.n())]
                if len(r[0]) > 2: there[kind].append(shapely.make_valid(shapely.Polygon(r[0] + o)))
    green = Under(sum((there[k] for k in (1, 2, 3, 4, 5, 9, 11, 12)), [])); dry = lambda q: (lambda u: 0 if u is None else u.intersection(q).area / q.area)(land.all(q)); out = {}
    share = lambda u, q: 0 if u is None else shapely.intersection(u, q).area / q.area
    print('streets and lawns,', round(time.time() - t0), 's', flush=True)

    l, c = doubles(L['swimming-pools']); C = count['swimming-pools']; C['double'] = c; out['swimming-pools'] = o = []
    for q, f in l:
        h = house.all(q)
        if share(h, q) > .5: C['in or on a house'] += 1; continue
        if share(road.all(q), q) > .15: C['on a road'] += 1; continue
        if dry(q) < .5: C['in the water'] += 1; continue
        if h is not None:
            p = parts(q.difference(h.buffer(.3))); q = max(p, key=lambda a: a.area, default=None)
            if q is None or q.area < 9 or q.buffer(-.8).is_empty: C['in or on a house'] += 1; continue
            C['cut at a house'] += 1
        o.append((q, f))
    print(C, round(time.time() - t0), flush=True)

    l, c = doubles(L['parking-lots']); C = count['parking-lots']; C['double'] = c; out['parking-lots'] = o = []
    for q, f in l:
        a = q.area
        for u in (house.all(q, .4), road.all(q), green.all(q)):
            if u is not None: q = q.difference(u)
        q = q.buffer(-1.5, join_style='mitre').buffer(1.5, join_style='mitre'); p = [v for v in parts(q) if v.area > 90 and dry(v) > .5]
        if not p: C['nothing left beside houses, roads, lawns and water'] += 1; continue
        if sum(v.area for v in p) < .97 * a: C['cut'] += 1
        o += [(v, f) for v in p]
    C['pieces'] = len(o); print(C, round(time.time() - t0), flush=True)

    l, c = doubles(L['billboards']); C = count['billboards']; C['double'] = c; out['billboards'] = o = []
    for q, f in l:
        if dry(q) < .3: C['in the water'] += 1; continue
        k = house.over(q); on = [(shapely.intersection(house.g[i], q).area, house.f[i]) for i in k]; top = max((z for a, z in on if a > .3 * q.area), default=None); o.append((q, dict(f, roof=top, near=[float(house.f[i]) for i in house.over(q, 4)], road=share(road.all(q), q))))
        C['on a roof' if top else 'beside a house' if o[-1][1]['near'] else 'on the ground'] += 1
    print(C, round(time.time() - t0), flush=True)

    l, c = doubles(L['highway-sign-gantries']); C = count['highway-sign-gantries']; C['double'] = c; out['highway-sign-gantries'] = o = []
    for q, f in l:
        r = share(road.all(q), q); o.append((q, dict(f, road=r, house=share(house.all(q), q)))); C['over a road' if r > .3 else 'beside the city\'s streets'] += 1
    print(C, round(time.time() - t0), flush=True)

    for name in ('pedestrian-plazas', 'community-gardens'):
        l, c = doubles(L[name]); C = count[name]; C['double'] = c; out[name] = o = []
        for q, f in l:
            a = q.area; h = house.all(q)
            if h is not None: q = q.difference(h)
            if name == 'community-gardens' and (r := road.all(q)) is not None: q = q.difference(r)
            p = [v for v in parts(q.buffer(-.5).buffer(.5)) if v.area > 30]
            if not p or sum(v.area for v in p) < .25 * a: C['under a house or a road'] += 1; continue
            if sum(v.area for v in p) < .97 * a: C['cut'] += 1
            o += [(v, f) for v in p]
        C['pieces'] = len(o); print(name, C, round(time.time() - t0), flush=True)
    pickle.dump(out, open(f'{work}/checked.pkl', 'wb')); json.dump(count, open(f'{work}/report.json', 'w'), indent=1)


if __name__ == '__main__': main(*sys.argv[1:4])
