#!/usr/bin/env python3
"""Parks on the water, campuses and housing estates: lawns, fields, beds and trees on the park piers, along the rivers and between the houses of CAMPUS, where the city's own drawings have nothing.

Hudson River Park, Brooklyn Bridge Park, Hunters Point South, Gantry Plaza and Domino Park are not run by the city's parks department, so its drawings of lawns and
fields (tools/lawns/gather.py) leave them out, and the map showed the bare decks of the photo of 2016, when some of them were not built yet.

usage: python3 tools/lawns/waterside.py gather FOLDER site/data     reads pieces of OpenStreetMap (https://api.openstreetmap.org/api/0.6/map?bbox=west,south,east,north,
                                                                    kept as FOLDER/*.osm; the boxes are in BOXES) and writes tools/lawns/waterside.json
       python3 tools/lawns/waterside.py site/data                   adds them to site/data/l and site/data/t, and writes site/data/new-parks.json: the surfaces of the parks in NEW,
                                                                    which site/js/new-parks.js lays over the photo from afar (needs numpy and shapely)
Run the second after tools/lawns/pack.py, shores.py, paved.py and island.py and after a new set of trees (tools/tight.py, tools/trees/canopy.py). Running it again changes nothing.

Real, from OpenStreetMap: outlines of lawns, beds, fields, courts, playgrounds, sand, squares for walking, and where each mapped tree stands. Only what lies on a pier, within NEAR metres
of the water or in one of the boxes of CAMPUS is taken, and only where the map has no lawn, field or bed yet. A tree is planted only where none stands within 3 m, and only on the map's land or piers.
Guessed: what is left of the parks in NEW, which opened after the photo was taken, is drawn as stone paving, and at Hunters Point South as tall grass.
Made up: the kind and size of each tree (by its place), and the trees in the few mapped woods (one in about 45 square metres).
"""
import json, os, sys, zlib, base64
import numpy as np, shapely

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), 'grounds')]
from tight import felled, trees, unpack
from pack import CELL, Trail, number, squeeze

GRAVES, WOODS, ROUGH, GRASS, FIELD, GARDEN, EARTH, GRAVEL, SAND, TURF, CLAY, TRACK, COURT, RUBBER, ROCK, POOL, PAVED, LOT, PARKLAND = range(19)   # as in gather.py
NEW = {'Domino Park': 16, 'Pier 97': 16, 'Pier 26': 16, 'Gansevoort Peninsula': 16, 'Pier 76': 16, 'Hunter’s Point South Waterfront Park': 2}   # opened after the photo was taken: what is left of them is stone (16), or tall grass (2)
NEAR = 170; SOURCE = os.path.join(HERE, 'waterside.json'); coarse = lambda k: 8 if k < 3 or k == 18 else 1
BOXES = [(round(-74.0135 + (lat + .0025 - 40.72) * .37 - .0085, 5), round(lat, 3), round(-74.0135 + (lat + .0025 - 40.72) * .37 + .0015, 5), round(lat + .005, 3)) for lat in np.arange(40.700, 40.775, .005)] + [(-74.003, 40.690, -73.990, 40.6975), (-74.003, 40.6975, -73.990, 40.705), (-73.964, 40.737, -73.955, 40.743), (-73.964, 40.743, -73.955, 40.749), (-73.970, 40.712, -73.964, 40.717)]


# campuses and housing estates, which the city's parks department doesn't draw either: Columbia, City College, Stuyvesant Town and Peter Cooper Village, Queensbridge, Co-op City, Starrett City (west, south, east, north)
CAMPUS = [(-73.9655, 40.8055, -73.9585, 40.8105), (-73.9535, 40.8170, -73.9465, 40.8235), (-73.9830, 40.7285, -73.9775, 40.7365), (-73.9775, 40.7285, -73.9725, 40.7365), (-73.9490, 40.7525, -73.9410, 40.7580), (-73.8340, 40.8680, -73.8280, 40.8740), (-73.8280, 40.8680, -73.8220, 40.8740),
          (-73.8340, 40.8740, -73.8280, 40.8800), (-73.8280, 40.8740, -73.8220, 40.8800), (-73.8880, 40.6440, -73.8820, 40.6540), (-73.8820, 40.6440, -73.8760, 40.6540)]
BOXES += CAMPUS; INLAND = shapely.union_all([shapely.box((w + 73.95) * 84478, (s - 40.73) * 111049, (e + 73.95) * 84478, (n - 40.73) * 111049) for w, s, e, n in CAMPUS])


def outlines(list_):
    for p in list_:
        rings = [np.cumsum(np.array(r, float).reshape(-1, 2), 0) / 10 for r in p]; rings = [r for r in rings if len(r) > 2]
        if rings: yield shapely.make_valid(shapely.Polygon(rings[0], rings[1:]))


class Text:
    """Reads what pack.py writes."""
    def __init__(self, text): self.b, self.i, self.at = unpack(text), 0, np.zeros(2, int)
    def n(self):
        v, k = 0, 1
        while True:
            c = int(self.b[self.i]); self.i += 1; v += (c & 127) * k; k *= 128
            if c < 128: return -(v + 1) // 2 if v & 1 else v // 2
    def line(self, n, by=1):
        if by > 1: self.at = (self.at + 4) // 8 * 8
        out = []
        for _ in range(n): self.at = self.at + (self.n() * by, self.n() * by); out.append(self.at / 4)
        return np.array(out).reshape(-1, 2)


def piers(site):
    t = Text(json.load(open(f'{site}/piers.json'))[0])
    for _ in range(t.n()):
        rings = [t.line(t.n()) for _ in range(t.n())]
        if len(rings[0]) > 2: yield shapely.make_valid(shapely.Polygon(rings[0], [r for r in rings[1:] if len(r) > 2]))


def ground(site):
    """The map's land without the piers, and with them."""
    base = json.load(open(f'{site}/base.json')); land = shapely.union_all(list(outlines(base['land'])) + list(outlines(base['parks'])), grid_size=.1); return land, shapely.union_all([land, *piers(site)], grid_size=.1)


def kind_of(t):
    l, n, u, s, sport = t.get('leisure'), t.get('natural'), t.get('landuse'), t.get('surface'), t.get('sport', '')
    if t.get('building') or t.get('indoor') or t.get('layer', '0').startswith('-') or t.get('location') in ('roof', 'rooftop', 'underground'): return None
    if l == 'pitch': return SAND if 'beachvolleyball' in sport or s == 'sand' else COURT if any(w in sport for w in ('basketball', 'tennis', 'handball', 'pickleball', 'skate', 'hockey')) and s not in ('grass', 'artificial_turf') else GRASS if s == 'grass' else TURF
    if l == 'playground': return RUBBER
    if l == 'dog_park': return GRAVEL
    if n in ('sand', 'beach') or (s == 'sand' and not t.get('highway')): return SAND
    if u in ('grass', 'meadow', 'village_green') or n == 'grassland' or (l == 'garden' and s == 'grass'): return GRASS
    if l == 'garden' or u == 'flowerbed' or n in ('scrub', 'shrubbery'): return GARDEN
    if n == 'wood' or u == 'forest': return WOODS
    return None


def gather(folder, site):
    import osm
    land, whole = ground(site); shore = shapely.boundary(land); shapely.prepare(shore); shapely.prepare(land); shapely.prepare(INLAND); shapes, spots, n = [], [], 0; far = lambda g: land.contains(g) and shore.distance(g) > NEAR and not INLAND.intersects(g)   # neither at the water nor on a campus or estate
    for i, (t, g) in sorted(osm.everything(folder).items()):
        if g.geom_type == 'Point':
            if t.get('natural') == 'tree' and not far(g): spots.append([round(v * 10) for v in g.coords[0]])
            continue
        k = kind_of(t)
        if k is None or g.geom_type == 'LineString' or g.area < 4 or g.area > 40000: continue
        if far(g): continue
        for q in shapely.get_parts(shapely.make_valid(g.simplify(.15))):
            if q.geom_type == 'Polygon' and q.area > 4: shapes.append([k, [[int(v) for v in np.round(np.array(r.coords)[:-1] * 10).ravel()] for r in (q.exterior, *q.interiors)]]); n += 1
    # squares for walking, and the ground of parks built after the photo of 2016, as far as nothing else is mapped there
    every = osm.everything(folder); taken = shapely.union_all([shapely.Polygon(*(lambda r: (r[0], r[1:]))([np.array(c, float).reshape(-1, 2) / 10 for c in rings])).buffer(0) for _, rings in shapes] + [g for t, g in every.values() if t.get('building') and g.geom_type != 'Point' and g.geom_type != 'LineString'], grid_size=.1)
    for i, (t, g) in sorted(every.items()):
        if g.geom_type in ('Point', 'LineString') or g.area < 30: continue
        new = t.get('name') in NEW and (t.get('leisure') == 'park' or t.get('man_made') == 'pier'); walk = t.get('highway') in ('pedestrian', 'footway') and not t.get('layer', '0').startswith('-') and t.get('location') not in ('roof', 'rooftop', 'underground') and g.area < 40000
        if not (new or walk) or far(g): continue
        k = NEW.get(t.get('name'), PAVED) if new else PAVED
        for q in shapely.get_parts(shapely.make_valid(g.difference(taken).buffer(-.6).buffer(.6).simplify(.2))):
            if q.geom_type == 'Polygon' and q.area > 25: shapes.append([k, [[int(v) for v in np.round(np.array(r.coords)[:-1] * 10).ravel()] for r in (q.exterior, *q.interiors)]])
        taken = shapely.union_all([taken, g], grid_size=.1)
    fresh = shapely.union_all([g for t, g in every.values() if t.get('name') in NEW and g.geom_type not in ('Point', 'LineString') and (t.get('leisure') == 'park' or t.get('man_made') == 'pier')]).buffer(4); shapely.prepare(fresh)
    for s in shapes: s.append(int(fresh.contains(shapely.Polygon(np.array(s[1][0], float).reshape(-1, 2) / 10).representative_point())))   # 1: the photo is older than this park
    spots = sorted({tuple(p) for p in spots}); shapes.sort(key=lambda s: (s[0], s[1][0][0] // 2500, s[1][0][1]))
    json.dump({'source': 'OpenStreetMap contributors, ODbL; places in 10 cm of the map', 'shapes': shapes, 'trees': [v for p in spots for v in p]}, open(SOURCE, 'w'), separators=(',', ':')); print(len(shapes), 'surfaces,', len(spots), 'trees;', os.path.getsize(SOURCE) // 1024, 'KB')


def cut(text, i, j, new):
    """A square of l/ with the new surfaces that fit: [(kind, polygon)] in map metres."""
    t = Text(text); corner = np.array([i, j]) * CELL
    shapes = [(k, [t.line(t.n(), coarse(k)) for _ in range(t.n())]) for k in (t.n() for _ in range(t.n()))]; rest = t.i
    there = [shapely.make_valid(shapely.Polygon(r[0], [h for h in r[1:] if len(h) > 2])) for k, r in shapes if (GRASS <= k < PAVED or k == WOODS) and len(r[0]) > 2]; there = shapely.union_all(there) if there else shapely.Polygon(); shapely.prepare(there); added = []; was = [(k, s.area, s.centroid.x, s.centroid.y) for k, s in ((k, shapely.Polygon(r[0])) for k, r in shapes if k in (PAVED, ROUGH) and len(r[0]) > 2)]
    for k, g in new:
        g = shapely.affinity.translate(g, *-corner)
        if k == PAVED or k == ROUGH: g = g.difference(there)
        elif g.intersection(there).area > .3 * g.area: continue
        for q in shapely.get_parts(shapely.set_precision(g, .25)):
            if q.geom_type != 'Polygon' or q.area <= 3: continue
            o = shapely.Polygon(q.exterior)
            if any(e == k and abs(n - o.area) < .25 * n + 20 and abs(x - o.centroid.x) + abs(y - o.centroid.y) < 6 for e, n, x, y in was): continue   # it is there from an earlier run
            added.append((k, [np.array(r.coords)[:-1] for r in (q.exterior, *[h for h in q.interiors if shapely.Polygon(h).area > 6])]))
    if not added: return text, 0
    shapes = sorted(shapes + added, key=lambda s: s[0]); out = bytearray(); w = Trail(out, 0, 0); number(out, len(shapes))
    for k, rings in shapes:
        number(out, k); number(out, len(rings))
        for r in rings: number(out, len(r)); coarse(k) > 1 and w.rough(); w.go(r, coarse(k))
    # what follows (lines, things, marks) goes on from the last place of the surfaces: one step brings the count back to where it was
    end = Text(text); [(lambda k: [end.line(end.n(), coarse(k)) for _ in range(end.n())])(end.n()) for _ in range(end.n())]; assert end.i == rest
    tail = Text(text); tail.i, tail.at = rest, end.at.copy(); lines = [(k, tail.n(), tail.line(tail.n())) for k in (tail.n() for _ in range(tail.n()))]; n = tail.n(); columns = [[tail.n() for _ in range(n)] for _ in range(3)]; spots = tail.line(n); marks = [(k, tail.line(1), tail.n(), tail.n(), tail.n()) for k in (tail.n() for _ in range(tail.n()))]; assert tail.i == len(tail.b)
    number(out, len(lines))
    for k, wide, c in lines: number(out, k); number(out, wide); number(out, len(c)); w.go(c)
    number(out, n)
    for c in columns: [number(out, v) for v in c]
    w.go(spots); number(out, len(marks))
    for k, p, *more in marks: number(out, k); w.go(p); [number(out, v) for v in more]
    return squeeze(out), len(added)


def main(site):
    import shapely.affinity
    d = json.load(open(SOURCE)); land, whole = ground(site); shapely.prepare(whole); G = np.random.default_rng(177)
    far = [(k, shapely.make_valid(shapely.Polygon(*(lambda r: (r[0], r[1:]))([np.array(c, float).reshape(-1, 2) / 10 for c in rings]))).intersection(whole)) for k, rings, late in d['shapes'] if late]; far = sorted([(k, q) for k, g in far for q in shapely.get_parts(g) if q.geom_type == 'Polygon' and q.area > 6], key=lambda s: (s[0] != PAVED, s[0] != ROUGH, s[0]))
    json.dump({'source': d['source'], 'shapes': [[k, *[[int(v) for v in np.round(np.array(r.coords)[:-1] * 10).ravel()] for r in (q.exterior, *q.interiors)]] for k, q in far]}, open(f'{site}/new-parks.json', 'w'), separators=(',', ':')); print(len(far), 'surfaces for the view from afar (new-parks.json)')
    new = [(k, shapely.make_valid(shapely.Polygon(*(lambda r: (r[0], r[1:]))([np.array(c, float).reshape(-1, 2) / 10 for c in rings])))) for k, rings, _ in d['shapes']]; new = [(k, g.intersection(whole)) for k, g in new]; new = [(k, g) for k, g in new if g.area > 4]
    spots = [np.array(d['trees'], float).reshape(-1, 2) / 10]
    for k, g in new:   # the trees of a mapped wood, which nobody mapped one by one
        if k == WOODS: x0, y0, x1, y1 = g.bounds; p = G.uniform((x0, y0), (x1, y1), (int(g.area / 45) * 3 + 3, 2)); spots.append(p[shapely.contains_xy(g.buffer(-2), *p.T)][:int(g.area / 45)])
    spots = np.concatenate(spots); spots = spots[shapely.contains_xy(whole.buffer(-1.5), *spots.T)]; tree = shapely.STRtree([g for _, g in new]); done = [0, 0]
    for name in sorted(os.listdir(f'{site}/l')):
        all_ = json.load(open(f'{site}/l/{name}')); changed = False
        for key in all_:
            i, j = map(int, key.split('_')); box = shapely.box(i * CELL, j * CELL, (i + 1) * CELL, (j + 1) * CELL); mine = [(new[n][0], new[n][1].intersection(box)) for n in sorted(tree.query(box, 'intersects'))]; mine = [(k, q) for k, g in mine for q in shapely.get_parts(g) if q.geom_type == 'Polygon' and q.area > 3]
            if mine: all_[key], n = cut(all_[key], i, j, mine); done[0] += n; changed |= n > 0
        if changed: json.dump(all_, open(f'{site}/l/{name}', 'w'), separators=(',', ':'))
    for name in sorted(os.listdir(f'{site}/t')):
        all_ = json.load(open(f'{site}/t/{name}')); changed = False
        for key in all_:
            i, j = map(int, key.split('_')); mine = spots[(spots[:, 0] >= i * CELL) & (spots[:, 0] < (i + 1) * CELL) & (spots[:, 1] >= j * CELL) & (spots[:, 1] < (j + 1) * CELL)]
            if not len(mine): continue
            a, b, kind = felled(all_[key]); X, Y = i * CELL + a * CELL / 4096, j * CELL + b * CELL / 4096; keep = np.ones(len(mine), bool)
            if len(X): keep = shapely.STRtree(shapely.points(np.c_[X, Y])).query_nearest(shapely.points(mine), return_distance=True, all_matches=False)[1] > 3.
            for n in np.flatnonzero(keep):   # nor two new ones on one spot
                if keep[n]: keep[n + 1:] &= np.hypot(*(mine[n + 1:] - mine[n]).T) > 2.
            mine = mine[keep]
            if not len(mine): continue
            h = np.abs(np.sin(mine[:, 0] * 12.9898 + mine[:, 1] * 78.233) * 43758.5453) % 1; sort = np.array([0, 0, 1, 2, 2, 4, 5, 5, 7])[(h * 9).astype(int)]; size = 5 + ((h * 977) % 1 * 6).astype(int)   # honeylocust, plane, linden, elm, oak or maple, cherry: young trees, as these parks are
            all_[key] = trees(np.r_[a, np.clip(np.round((mine[:, 0] - i * CELL) * 4096 / CELL), 0, 4095).astype(np.int64)], np.r_[b, np.clip(np.round((mine[:, 1] - j * CELL) * 4096 / CELL), 0, 4095).astype(np.int64)], np.r_[kind, (sort << 4 | size).astype(np.int64)]); changed = True; done[1] += len(mine)
        if changed: json.dump(all_, open(f'{site}/t/{name}', 'w'), separators=(',', ':'))
    print(done[0], 'surfaces and', done[1], 'trees added')


if __name__ == '__main__': gather(*sys.argv[2:4]) if sys.argv[1] == 'gather' else main(sys.argv[1])
