"""Puts what stands along New Jersey's curbs into site/data/o/, next to the city's: signals, hydrants, litter baskets, benches and bike-share docks.

usage: python3 tools/jersey/things.py WORK site/data      (after tools/jersey/pack.py; needs numpy and shapely; downloads the list of bike-share stations; may be run again, it replaces what it added before)

Known: where signals are (OpenStreetMap; which corner they stand on is worked out by tools/streets/lines.py), the bike-share stations and how many docks they have (Citi Bike's open feed), and the hydrants, baskets and benches that OpenStreetMap has.
Made up: hydrants along streets where nobody has mapped any, one to about 110 m and to every second short block, and baskets at every second corner with a signal. Lamps and parked cars are made in the page, as in the city.
The records are those of tools/things/pack.py; the last byte, which is 0 in the city's, is 1 in ours.
"""
import base64, collections, json, math, os, pickle, sys, urllib.request, zlib
import numpy as np, shapely
from streets import state, walk
CELL = 2000; SIGNAL, POST, HYDRANT, BASKET, BENCH, MAILBOX, DOCK = 1, 2, 3, 4, 7, 8, 18; work, site = sys.argv[1:3]; home = state(work); shapely.prepare(home)
ROADS = shapely.from_wkb(pickle.load(open(f'{work}/road.pkl', 'rb'))[0]); TREE = shapely.STRtree(ROADS); index = json.load(open(f'{site}/index.json')); have = set(index['g']); told = collections.Counter(); luck = np.random.default_rng(91); out = []
chance = lambda x, y: (math.sin(x * 12.9898 + y * 78.233) * 43758.5453) % 1


def stand(kind, p, back, most, variant=0, reach=14., room=0.):
    """Beside the nearest curb, at least `back` metres from it, facing the road; `room`: how far to both sides the sidewalk must go on."""
    p = np.array(p, float); near = TREE.query(shapely.Point(p).buffer(reach + 12))
    if not len(near): told[kind, 'no road near'] += 1; return
    road = shapely.union_all(ROADS[near]); shapely.prepare(road); edge = shapely.boundary(road); c = shapely.get_coordinates(edge.interpolate(edge.project(shapely.Point(p))) if edge.geom_type == 'LineString' else shapely.ops.nearest_points(edge, shapely.Point(p))[0])[0]
    if np.hypot(*(p - c)) > reach: told[kind, 'far from a road'] += 1; return
    best = None
    for a in np.arange(16) / 16 * 2 * math.pi:   # the way straight out of the road
        u = np.array([math.cos(a), math.sin(a)]); q = shapely.Point(c + u * 1.2); d = road.distance(q)
        if best is None or d > best[0]: best = d, u
    if best[0] < .7: told[kind, 'no room'] += 1; return
    n = best[1]; d = float(np.clip((p - c) @ n, back, most)); q = c + n * d; t = np.array([-n[1], n[0]])
    for s in (0, -room, room):
        if not road.contains(shapely.Point(q + t * s)): continue
        if kind != DOCK: told[kind, 'in the road'] += 1; return
        q = c - n * 1.05; variant += 128; told['docks on the road'] += 1; break   # as many really are
    out.append((kind, *q, math.atan2(-n[1], -n[0]), variant)); told[kind, 'placed'] += 1


import shapely.ops
osm = pickle.load(open(f'{work}/osm.pkl', 'rb')); inside = lambda x, y: f'{math.floor(x / CELL)}_{math.floor(y / CELL)}' in have and shapely.contains_xy(home, x, y); hydrants = []
for n, x, y, t in osm['nodes']:
    if not inside(x, y): continue
    if t.get('emergency') == 'fire_hydrant': hydrants.append((x, y)); stand(HYDRANT, (x, y), .55, 1.2)
    elif t.get('amenity') == 'waste_basket': stand(BASKET, (x, y), .6, 3.5, 0, 8.)
    elif t.get('amenity') == 'bench': stand(BENCH, (x, y), .75, 6., int(t.get('backrest') == 'no'), 9.)
lit = [v for v in json.load(open(f'{work}/extra.json')) if inside(v[1], v[2])]; out += [(k, x, y, a, 0) for k, x, y, a, _ in lit]; told['signals'] = len(lit)
for k, x, y, a, _ in lit:
    if chance(x, y) < .3: stand(BASKET, (x + 1.6 * math.cos(a + 1.6), y + 1.6 * math.sin(a + 1.6)), .7, .95)
near = shapely.STRtree(shapely.points(hydrants)) if hydrants else None
for s in pickle.load(open(f'{work}/segs.pkl', 'rb')):   # a hydrant near one end of every block
    if s['up'] or 'm' not in s or s['l'] + s['r'] < 2 or s['kind'] in ('service',): continue
    w = walk(shapely.LineString(s['m']))
    if w is None or w[3] < 45: continue
    at, p, d, long = w
    if long < 100 and chance(*p[len(p) // 2]) < .5: continue
    side = 1 if chance(*p[0]) < .5 else -1
    if (s['l'] if side > 0 else s['r']) <= 0: side = -side
    for a in np.arange(14 + 6 * chance(*p[-1]), long - 12, 110):
        i = int(a); q = p[i] + side * (s['w'] / 2 + .6) * np.array([-d[i, 1], d[i, 0]])
        if inside(*q) and not (near and len(near.query(shapely.Point(q), 'dwithin', 70))): stand(HYDRANT, q, .55, .8, 0, 3.)
for s in json.load(urllib.request.urlopen('https://gbfs.citibikenyc.com/gbfs/en/station_information.json', timeout=60))['data']['stations']:
    x, y = (s['lon'] + 73.95) * 84478, (s['lat'] - 40.73) * 111049
    if s.get('capacity', 0) > 3 and inside(x, y): stand(DOCK, (x, y), 1.25, 2., min(127, s['capacity']), 25., .36 * s['capacity'])

rows = np.array(out, float); kind = rows[:, 0].astype(int); x, y, angle = rows[:, 1:4].T; variant = rows[:, 4].astype(int)
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
s = np.flatnonzero(kind < 3); pts = shapely.points(x[s], y[s]); a, b = shapely.STRtree(pts).query(pts, 'dwithin', 34.); _, group = connected_components(coo_matrix((np.ones(len(a)), (a, b)), (len(s), len(s))))
for g in np.split(np.argsort(group, kind='stable'), np.cumsum(np.bincount(group))[:-1]):   # as in tools/things/pack.py: which of a crossing's two streets, and when its turn begins
    i = s[g]; way = np.abs(np.sin(angle[i] - angle[i[0]])) > .7071; variant[i] = way * 128 + int(chance(x[i[0]], y[i[0]]) * 128)
i, j = np.floor(x / CELL).astype(int), np.floor(y / CELL).astype(int); two = lambda v, w: ((v / CELL - w) * 65536 // 4 * 4 + 2).astype(int); X, Y = two(x, i), two(y, j); turn = np.round(angle / (2 * math.pi) * 256).astype(int) % 256; files = {}; new = collections.defaultdict(list)
for q in np.lexsort((Y, X >> 11, kind)): new[f'{i[q]}_{j[q]}'].append((kind[q], variant[q], X[q] & 255, X[q] >> 8, Y[q] & 255, Y[q] >> 8, turn[q], 1))
for k in sorted(have | set(new)):
    a, b = map(int, k.split('_')); f = f'{a // 3}_{b // 3}'
    if f not in files: files[f] = json.load(open(f'{site}/o/{f}.json')) if os.path.exists(f'{site}/o/{f}.json') else {}
    old = np.frombuffer(zlib.decompress(base64.b64decode(files[f][k]), -15), np.uint8).reshape(8, -1).T if k in files[f] else np.zeros((0, 8), np.uint8); keep = old[old[:, 7] == 0]
    if len(keep) == len(old) and k not in new: continue
    both = np.concatenate([keep, np.array(new.get(k, []), np.uint8).reshape(-1, 8)]); c = zlib.compressobj(9, zlib.DEFLATED, -15, 9); files[f][k] = base64.b64encode(c.compress(both.T.tobytes()) + c.flush()).decode()
for f, v in files.items():
    if v: json.dump(v, open(f'{site}/o/{f}.json', 'w'), separators=(',', ':'))
index['o'] = sorted(set(index['o']) | set(new)); json.dump(index, open(f'{site}/index.json', 'w'), separators=(',', ':')); print(len(out), 'things;', {str(k): v for k, v in told.items()})
