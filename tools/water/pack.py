"""Makes site/data/water.json: which boats go where and when, what lies at the docks, and where there is water at all.   usage: python3 tools/water/pack.py WORK site/data

Measured: NYC Ferry's lines, stops and timetable (its GTFS), the lines of the other ferries, marinas and piers (OpenStreetMap, the city).
Worked out: how long the other ferries take and how often they go (rounded from what they usually do), which way a landing faces, the channels of ships, found as the way through the middle of the water.
Made up: every ship, tug, barge, sailing boat and boat at a mooring.
"""
import base64
import collections
import csv
import json
import pickle
import random
import sys

import numpy as np
import shapely
import shapely.affinity, shapely.ops
from PIL import Image, ImageDraw
from scipy import ndimage, sparse
from scipy.sparse import csgraph

WORK, SITE = sys.argv[1:3]; rand = random.Random(4)
metres = lambda a: np.c_[(a[:, 0] + 73.95) * 84478, (a[:, 1] - 40.73) * 111049]
place = lambda lon, lat: ((lon + 73.95) * 84478, (lat - 40.73) * 111049)
ring = lambda r: np.cumsum(np.array(r, float).reshape(-1, 2), 0) / 10
polys = [shapely.make_valid(shapely.Polygon(ring(p[0]), [ring(h) for h in p[1:]])) for p in json.load(open(SITE + '/base.json'))['land']]
parts = shapely.STRtree(polys)
delta = lambda c, k=10: [int(v) for v in np.diff(np.round(np.asarray(c) * k).astype(int), axis=0, prepend=[[0, 0]]).ravel()]

# --- where there is water: squares of 500 m, and a finer picture to find channels in ------------------------
flat = sorted((q for g in polys for q in shapely.get_parts(g) if q.geom_type == 'Polygon'), key=lambda q: -shapely.Polygon(q.exterior).area)
class Grid:
    """Where land lies, in squares of `step` metres, and how far each of them is from it."""
    def __init__(self, x, y, wide, high, step):
        self.x, self.y, self.w, self.h, self.step = x, y, wide, high, step; picture = Image.new('1', (wide, high)); draw = ImageDraw.Draw(picture); cell = lambda r: [tuple(v) for v in (np.asarray(r.coords) - (x, y)) / step - .5]; here = shapely.box(x, y, x + wide * step, y + high * step)
        for p in flat:
            if p.intersects(here): draw.polygon(cell(p.exterior), fill=1); [draw.polygon(cell(h), fill=0) for h in p.interiors]
        self.dry = np.array(picture); self.gap = ndimage.distance_transform_edt(~self.dry) * step
    def at(self, x, y): return int((y - self.y) // self.step), int((x - self.x) // self.step)
X0, Y0, STEP = -27500, -27500, 50; n = 1000; whole = Grid(X0, Y0, n, n, STEP); narrow = Grid(1000, 5000, 400, 1200, 10); dry, gap, at = whole.dry, whole.gap, whole.at
big, count = ndimage.label(~dry); sizes = np.bincount(big.ravel()); open_ = (sizes[big] * STEP * STEP > 40000) & ~dry   # not the ponds
wet = open_.reshape(n // 10, 10, n // 10, 10).any((1, 3)); bits = np.packbits(wet.ravel(), bitorder='little')

def channel(*stops, keep=250, w=9, on=whole):
    """A way through the water by these places, in the middle where it is narrow and at least `keep` metres from land where there is room."""
    W, H = on.w, on.h; idx = -np.ones(W * H, int); free = np.flatnonzero(~on.dry.ravel()); idx[free] = np.arange(len(free)); cost = 1 + 14 * np.clip(1 - on.gap.ravel() / keep, 0, 1) ** 2; I, J, V = [], [], []
    for dj, di in ((0, 1), (1, 0), (1, 1), (1, -1)):
        a = np.arange(W * H).reshape(H, W); p = a[:H - dj, max(0, -di):W - max(0, di)].ravel(); q = p + dj * W + di; ok = (idx[p] >= 0) & (idx[q] >= 0); I.append(idx[p[ok]]); J.append(idx[q[ok]]); V.append((cost[p[ok]] + cost[q[ok]]) / 2 * np.hypot(dj, di))
    g = sparse.csr_matrix((np.concatenate(V), (np.concatenate(I), np.concatenate(J))), (len(free),) * 2); out = []
    near = lambda s: idx[free[np.argmin((free % W - on.at(*s)[1]) ** 2 + (free // W - on.at(*s)[0]) ** 2)]]
    for a, b in zip(stops, stops[1:]):
        _, back = csgraph.dijkstra(g, False, near(a), return_predecessors=True); k = near(b); leg = []
        while k >= 0: leg.append(free[k]); k = back[k]
        out += leg[::-1]
    c = np.array([[on.x + (k % W + .5) * on.step, on.y + (k // W + .5) * on.step] for k in out]); c = np.c_[[ndimage.uniform_filter1d(c[:, k], w, mode='nearest') for k in (0, 1)]].T; return clean(shapely.LineString(c), 6 if on is whole else 2)

def clean(l, how=2): return shapely.get_coordinates(shapely.simplify(shapely.remove_repeated_points(l, 1), how))
def dryness(c): l = shapely.LineString(c); q = l.segmentize(20); return float(np.mean([len(parts.query(v, 'intersects')) > 0 for v in shapely.points(shapely.get_coordinates(q))]))

# --- NYC Ferry ------------------------------------------------------------------------------------------------
read = lambda f: list(csv.DictReader(open(f'{WORK}/gtfs/{f}.txt', encoding='utf-8-sig')))
routes = {r['route_id']: r for r in read('routes') if r['route_type'] == '4'}; days = {s['service_id']: s for s in read('calendar') if s['end_date'][4:] == '1231' and int(s['end_date'][:4]) > int(s['start_date'][:4]) - 1 and s['start_date'][4:6] == '01'}
stops = {s['stop_id']: (s['stop_name'], *place(float(s['stop_lon']), float(s['stop_lat']))) for s in read('stops')}; shapes, calls = collections.defaultdict(list), collections.defaultdict(list)
for p in read('shapes'): shapes[p['shape_id']].append((int(p['shape_pt_sequence']), float(p['shape_pt_lon']), float(p['shape_pt_lat'])))
clock = lambda s: sum(int(v) * k for v, k in zip(s.split(':'), (60, 1, 0)))
for c in read('stop_times'): calls[c['trip_id']].append((int(c['stop_sequence']), c['stop_id'], clock(c['arrival_time']), clock(c['departure_time'])))
calls_of = {}; lines, line_of, patterns, pattern_of, boats, used = [], {}, [], {}, collections.defaultdict(list), set(); seen = set()
def line(c): lines.append(delta(c)); return len(lines) - 1
for t in read('trips'):
    if t['route_id'] not in routes or t['service_id'] not in days: continue
    day = 0 if days[t['service_id']]['monday'] == '1' else 1; run = sorted(calls[t['trip_id']]); key = (day, t['route_id'], tuple((c[1], c[2]) for c in run))
    if key in seen: continue   # listed in two calendars
    seen.add(key); s = t['shape_id']
    if s not in line_of: line_of[s] = line(clean(shapely.LineString(metres(np.array([p[1:] for p in sorted(shapes[s])]))), 1.5))
    path = shapely.LineString(ring(lines[line_of[s]])); begin, along, last = run[0][3], [], 0
    for _, stop, a, d in run:   # where along the line each stop lies: the nearest place after the one before
        rest = shapely.ops.substring(path, last, path.length) if last < path.length else shapely.Point(path.coords[-1]); go = last + (rest.project(shapely.Point(stops[stop][1:])) if rest.geom_type == 'LineString' else 0); far = last + min((q for q in np.linspace(0, max(path.length - last, 0), 400) if rest.geom_type != 'LineString' or rest.interpolate(q).distance(shapely.Point(stops[stop][1:])) < 60), default=go - last); last = min(go, far + 60) if stop != run[-1][1] else go; along += [round(last), a - begin, d - begin]; used.add(stop)
    p = (line_of[s], tuple(along)); pattern_of.setdefault(p, len(pattern_of)); calls_of[pattern_of[p]] = [c[1] for c in run]; boats[day, t['block_id'], t['route_id']].append((begin, pattern_of[p]))
patterns = [[k, *a] for k, a in pattern_of]; ferry = [[], []]
for (day, _, route), trips in sorted(boats.items()): ferry[day].append([routes[route]['route_color'], *[v for t in sorted(trips) for v in t]])
print(len(lines), 'ferry lines', len(patterns), 'patterns', [len(f) for f in ferry], 'boats; share over land', [round(dryness(ring(l)), 3) for l in lines])

# --- the other ferries: line from OpenStreetMap by its two ends, kind, minutes under way, minutes between boats, first and last hour --------------------
lanes = [shapely.transform(shapely.from_wkb(x['geometry']), metres) for x in pickle.load(open(WORK + '/seg.pkl', 'rb')) if x['subtype'] == 'water']
def osm(a, b):
    l = min(lanes, key=lambda l: min(np.hypot(*(l.coords[0] - np.array(a))) + np.hypot(*(l.coords[-1] - np.array(b))), np.hypot(*(l.coords[0] - np.array(b))) + np.hypot(*(l.coords[-1] - np.array(a))))); c = clean(l, 2); return line(c if np.hypot(*(c[0] - a)) < np.hypot(*(c[-1] - a)) else c[::-1])
G, W39, HOB, PH, BPC, IMP, LIN, P11 = (-10292, -9539), (-4554, 3397), (-6468, 559), (-6938, -1796), (-5750, -1648), (-5105, 5171), (-6126, 2547), (-4689, -3059)
shuttles = [[osm(G, (-5324, -3270)), 'big', 22, 15, 0, 24], [osm(IMP, W39), 'way', 8, 15, 6, 24], [osm(LIN, W39), 'way', 8, 20, 6, 23], [osm(HOB, W39), 'way', 13, 25, 6, 22], [osm(PH, BPC), 'way', 7, 10, 6, 23], [osm(HOB, BPC), 'way', 11, 20, 6, 23], [osm(LIN, BPC), 'way', 16, 40, 6, 21], [osm(PH, W39), 'way', 20, 40, 6, 21], [osm(PH, P11), 'way', 12, 30, 6, 21],
            [osm((-5682, -3014), (-8251, -4459)), 'tour', 15, 25, 9, 17], [osm((-7131, -2495), (-7642, -3448)), 'tour', 8, 30, 9, 17], [osm((-5516, -4079), (-5205, -3242)), 'car', 7, 30, 7, 19]]
print('other ferries over land', [round(dryness(ring(lines[s[0]])), 3) for s in shuttles])

# --- ships and small boats ------------------------------------------------------------------------------------
P = lambda *a: [place(*q) for q in a]
hudson = channel(*P((-74.045, 40.605), (-74.043, 40.655), (-74.024, 40.715), (-74.004, 40.768), (-73.955, 40.845), (-73.925, 40.895)), keep=400)
east = channel(*P((-74.043, 40.655), (-74.012, 40.697), (-73.985, 40.7045), (-73.968, 40.72), (-73.964, 40.745), (-73.943, 40.772), (-73.924, 40.784), (-73.87, 40.803), (-73.79, 40.803), (-73.74, 40.84)), keep=260)
kill = channel(*P((-74.043, 40.655), (-74.08, 40.649), (-74.14, 40.644), (-74.145, 40.675), (-74.125, 40.70)), keep=260); sea = channel(*P((-74.043, 40.655), (-74.045, 40.605), (-74.03, 40.56), (-73.98, 40.49)), keep=700)
harlem = channel(*P((-73.928, 40.7845), (-73.934, 40.80), (-73.931, 40.825), (-73.921, 40.86), (-73.911, 40.873), (-73.927, 40.878)), keep=60, on=narrow)
cut = lambda c, a, b: shapely.get_coordinates(shapely.ops.substring(shapely.LineString(c), shapely.LineString(c).project(shapely.Point(place(*a))), shapely.LineString(c).project(shapely.Point(place(*b)))))
round_ = np.concatenate([cut(hudson, (-74.004, 40.765), (-74.024, 40.703)), cut(east, (-74.018, 40.695), (-73.930, 40.780)), harlem, cut(hudson, (-73.93, 40.880), (-74.004, 40.765))])   # once round Manhattan
def after(a, b): l = shapely.LineString(a); return np.concatenate([shapely.get_coordinates(shapely.ops.substring(l, 0, l.project(shapely.Point(b[0])))), b])   # along a, then b from where it begins
inward = sea[::-1]; trade = [line(clean(shapely.LineString(c), 2)) for c in (after(inward, hudson), after(inward, east), after(inward, kill), round_)]
print('channels km', [round(shapely.LineString(ring(lines[k])).length / 1000, 1) for k in trade], 'over land', [round(dryness(ring(lines[k])), 3) for k in trade])
def spots(count, box, keep, apart):
    out = []; tries = 0
    while len(out) < count and tries < 90000:
        tries += 1; x, y = rand.uniform(box[0], box[2]), rand.uniform(box[1], box[3]); j, i = at(x, y)
        if 0 <= j < n and 0 <= i < n and gap[j, i] > keep and all(np.hypot(x - a, y - b) > apart for a, b in out): out.append((x, y))
    return out
BAY, RIVER, SOUND, JAMAICA = (*place(-74.07, 40.61), *place(-74.02, 40.70)), (*place(-74.03, 40.70), *place(-73.94, 40.86)), (*place(-73.86, 40.79), *place(-73.74, 40.90)), (*place(-74.05, 40.52), *place(-73.90, 40.60))
sails = [s for box, k, keep in ((BAY, 9, 420), (RIVER, 9, 330), (SOUND, 9, 330), (JAMAICA, 6, 420)) for s in spots(k, box, keep, 500)]
anchored = [place(*q) for q in ((-74.0585, 40.6275), (-74.0530, 40.6345), (-74.0400, 40.6480), (-74.0375, 40.6570), (-74.0345, 40.6640), (-74.0490, 40.5850), (-74.0420, 40.5770))]; assert all(gap[at(*q)] > 250 for q in anchored), [gap[at(*q)] for q in anchored]

# --- landings: which way the shore lies ------------------------------------------------------------------------
hydro = [x for x in json.load(open(WORK + '/raw/hydro.geojson'))['features'] if x['geometry'] and x['properties']['feat_code'] == '2800']; piers = [g for x in hydro for g in shapely.get_parts(shapely.make_valid(shapely.transform(shapely.geometry.shape(x['geometry']), metres)))]
infra = [shapely.transform(shapely.from_wkb(x['geometry']), metres) for x in pickle.load(open(WORK + '/infra.pkl', 'rb')) if x['class'] == 'pier']
# --- where boats lie at each stop: beside the nearest piers and quays that leave room for one ------------------
block = shapely.STRtree(np.array(polys + piers + [g if g.geom_type == 'Polygon' else g.buffer(1) for g in infra if g.geom_type in ('Polygon', 'LineString')], object)); berths, landings, places = [], [], {}
def hull(x, y, a, l, w): c, s = np.cos(a), np.sin(a); u, v = np.array([c, s]) * l / 2, np.array([-s, c]) * w / 2; o = np.array([x, y]); return shapely.Polygon([o + u + v, o + u - v, o - u - v, o - u + v])
def berth(x, y, l, w, most):
    """Up to `most` places for a boat of that size near (x, y): along the edges of what lies around, nearest first; where nothing does, a landing of our own."""
    for (a, b, k, m), i in places.items():
        if np.hypot(a - x, b - y) < 30 and k == l and m >= most: return i
    p = shapely.Point(x, y); round_about = [block.geometries[i] for i in block.query(p, 'dwithin', distance=110)]; firm = shapely.union_all(round_about) if round_about else None; out = []; gap = p.distance(firm) if firm is not None else 1e3
    if gap >= 14:   # open water: a floating landing between here and the shore
        q = shapely.ops.nearest_points(firm, p)[0] if firm is not None else shapely.Point(x + 1, y); d = p.distance(q); wx, wy = (q.x - x) / d, (q.y - y) / d; off = 4.7 + w / 2; landings.append((x + wx * min(off, d - 5), y + wy * min(off, d - 5), wx, wy, d - min(off, d - 5) - 4.5)); out = [(x - wx * max(0, off - d + 5), y - wy * max(0, off - d + 5), np.arctan2(-wx, wy) + np.pi)]
        out += [(out[0][0] - wx * (w + 1) * i, out[0][1] - wy * (w + 1) * i, out[0][2]) for i in range(1, most)]
    else:
        near = shapely.intersection(shapely.boundary(firm), p.buffer(105)); found = []
        for g in shapely.get_parts(shapely.line_merge(near) if near.geom_type == 'MultiLineString' else near):
            c = shapely.get_coordinates(shapely.simplify(g, .6))
            for a, b in zip(c, c[1:]):
                e = np.hypot(*(b - a))
                if e < 9: continue
                t = (b - a) / e; m = np.array([-t[1], t[0]]); turn = np.arctan2(t[1], t[0])
                for s in np.arange(min(e / 2, l * .35), max(e - l * .35, e / 2) + .1, 5):
                    for side in (1, -1): q = a + t * s + m * side * (w / 2 + .5); found.append((np.hypot(q[0] - x, q[1] - y) + max(0, l * .7 - e) * 7, q[0], q[1], turn + (np.pi if side < 0 else 0)))   # the pier on the right-hand side
        firm_ = firm; shapely.prepare(firm_); taken = []
        for _, u, v, turn in sorted(found):
            h = hull(u, v, turn, l, w)
            if len(out) < most and not firm_.intersects(h) and all(h.distance(o) > 1 for o in taken): taken.append(h); out.append((u, v, turn))
        if not out: out = [(x, y, 0)]; print('no room at', round(x), round(y), l)
    places[x, y, l, most] = len(berths); berths.append([round(float(v), 2) for o in out for v in o]); return places[x, y, l, most]
LONG = {'way': (24, 7.6), 'tour': (42, 11)}
for s in shuttles: ends = ring(lines[s[0]])[[0, -1]]; s += [berth(*q, *LONG[s[1]], 2) for q in ends] if s[1] in LONG else [-1, -1]
at_stop = {s: berth(*stops[s][1:], 26.5, 8.6, 4) for s in sorted(used)}; patterns = [[*p, *[at_stop[q] for q in calls_of[i]]] for i, p in enumerate(patterns)]
print('landings of our own', len(landings), 'berths', len(berths), [len(b) // 3 for b in berths])

# --- boats at their moorings: along the narrow piers of marinas ---------------------------------------------------
marinas = shapely.union_all([shapely.make_valid(shapely.transform(shapely.from_wkb(x['geometry']), metres)).buffer(60) for x in pickle.load(open(WORK + '/use.pkl', 'rb')) if x['class'] == 'marina']); shapely.prepare(marinas)
fingers = []
for g in infra:
    if g.geom_type == 'LineString' and marinas.intersects(g): fingers += [(np.array(a), np.array(b), 1.2) for a, b in zip(g.coords, g.coords[1:])]
for g in piers + [g for g in infra if g.geom_type == 'Polygon']:
    comb = len(shapely.get_coordinates(g)) > 15 and 2 * g.area / g.length < 4.5   # floating docks with fingers are a marina, even if nobody mapped it as one
    if not (marinas.intersects(g) or comb) or g.area > 5000: continue
    c = np.array(shapely.get_coordinates(g.exterior if g.geom_type == 'Polygon' else g))
    fingers += [(a, b, -1) for a, b in zip(c, c[1:]) if not comb or marinas.intersects(g) or np.hypot(*(b - a)) < 26]   # an edge: boats lie on its outer side
moored = []; taken = []; floor = shapely.STRtree(np.array([g for g in polys + piers + [g for g in infra if g.geom_type != 'LineString']], object)); wires = shapely.STRtree(np.array([g for g in infra if g.geom_type == 'LineString'], object)); cells = collections.defaultdict(list)
for a, b, wide in fingers:
    l = np.hypot(*(b - a)); t = (b - a) / max(l, .01); m = np.array([-t[1], t[0]])
    if l < 7: continue
    for side in (1, -1):
        s = 1.
        while True:
            size = rand.choice((7, 8, 9, 10, 12, 14, 17)) if l > 12 else rand.choice((6, 7, 8)); 
            if s + size > l + 1: break
            if rand.random() < .74:
                w = .30 * size + .3; c = a + t * (s + size / 2) + m * side * ((wide if wide > 0 else .3) + w / 2 + .2); u, v = t * size / 2, m * w / 2; hull = shapely.Polygon([c + u + v, c + u - v, c - u - v, c - u + v]); key = (int(c[0] // 40), int(c[1] // 40))
                if not len(floor.query(hull, 'intersects')) and not len(wires.query(hull, 'intersects')) and not any(hull.distance(o) < .4 for i in (-1, 0, 1) for j in (-1, 0, 1) for o in cells[key[0] + i, key[1] + j]):
                    cells[key].append(hull); turn = np.arctan2(t[1], t[0]) + (np.pi if rand.random() < .5 else 0); moored.append((c[0], c[1], turn, size, rand.random() < (.42 if size > 8 else .1)))
            s += size + 1.4
# the floating docks they lie at, where the city's own records have none: pieces of 6 metres, written among the boats with size 0
docks = 0; dry = shapely.STRtree(np.array(polys + [p.buffer(1) for p in piers], object))
for g in infra:
    if not marinas.intersects(g) or g.geom_type not in ('LineString', 'Polygon'): continue
    if g.geom_type == 'Polygon':
        c = np.array(g.minimum_rotated_rectangle.exterior.coords) if g.area > 1 else None
        if c is None or min(np.hypot(*(c[1] - c[0])), np.hypot(*(c[2] - c[1]))) > 6: continue
        g = shapely.LineString([(c[0] + c[1]) / 2, (c[2] + c[3]) / 2]) if np.hypot(*(c[1] - c[0])) < np.hypot(*(c[2] - c[1])) else shapely.LineString([(c[1] + c[2]) / 2, (c[3] + c[0]) / 2])
    on = dry.geometries[dry.query(g, 'intersects')]; g = shapely.difference(g, shapely.union_all(on)) if len(on) else g
    for part in shapely.get_parts(g):
        if part.geom_type != 'LineString': continue
        for a, b in zip(np.array(part.coords), np.array(part.coords)[1:]):
            l = np.hypot(*(b - a)); k = int(np.ceil(l / 6))
            if l < 2.5: continue
            for i in range(k): c = a + (b - a) / l * (3 + (l - 6) * (i / (k - 1) if k > 1 else .5) if k > 1 else l / 2); moored.append((c[0], c[1], np.arctan2(b[1] - a[1], b[0] - a[0]), 0, False)); docks += 1
print('pieces of dock', docks)
print('moored', len(moored), 'marinas', len(shapely.get_parts(marinas)))
# --- what lies along working shores: barges, tugs, ships at the port, excursion boats. The quays are real, which boat lies there is made up -------------
KINDS = ['heap', 'crates', 'tug', 'tour', 'way', 'ship', 'tanker', 'car']; LONG_ = {'heap': (77, 18), 'crates': (77, 18), 'tug': (28, 9.5), 'tour': (42, 11), 'way': (24, 7.6), 'ship': (290, 40), 'tanker': (180, 32), 'car': (46, 15)}
ZONES = [((-74.175, 40.660, -74.132, 40.702), 9, 'ship'), ((-74.016, 40.662, -73.994, 40.690), 30, 'heap heap crates tug tug tug car'), ((-74.034, 40.636, -74.004, 40.662), 14, 'heap crates tug tug'), ((-73.982, 40.696, -73.966, 40.708), 7, 'heap tug tug crates'), ((-73.965, 40.713, -73.915, 40.746), 16, 'heap heap crates tug'),
         ((-74.180, 40.634, -74.070, 40.652), 34, 'tug tug tug heap crates tanker'), ((-73.905, 40.786, -73.855, 40.822), 14, 'heap heap tug crates'), ((-74.130, 40.655, -74.045, 40.705), 10, 'ship ship crates tug heap'), ((-74.026, 40.700, -73.990, 40.776), 20, 'tour tour way tug way car'),
         ((-74.010, 40.698, -73.968, 40.716), 5, 'tour way tug'), ((-74.045, 40.700, -74.020, 40.770), 8, 'way tour heap tug'), ((-73.945, 40.790, -73.915, 40.880), 8, 'heap tug crates'), ((-74.270, 40.480, -74.190, 40.620), 16, 'heap tug tanker crates')]
walls = [(np.array(a), np.array(b)) for g in list(polys) + piers for r in (shapely.get_parts(shapely.get_rings(g))) for a, b in zip(shapely.get_coordinates(shapely.simplify(r, 1)), shapely.get_coordinates(shapely.simplify(r, 1))[1:])]; mids = np.array([(a + b) / 2 for a, b in walls]); longs = np.array([np.hypot(*(b - a)) for a, b in walls])
def outline(x, y, a, l, w): return shapely.affinity.translate(shapely.affinity.rotate(shapely.box(-l / 2, -w / 2, l / 2, w / 2), a, (0, 0), use_radians=True), x, y)
sailed = shapely.STRtree(np.array([shapely.LineString(ring(l)) for l in lines], object)); small_ = shapely.STRtree(np.array([shapely.Point(b[0], b[1]) for b in moored], object)); tied, hulls = [], [outline(b[i], b[i + 1], b[i + 2], 30, 12) for b in berths for i in range(0, len(b), 3)]
for (w0, s0, e0, n0), many, sorts in ZONES:
    x0, y0 = place(w0, s0); x1, y1 = place(e0, n0); inside = np.flatnonzero((mids[:, 0] > x0) & (mids[:, 0] < x1) & (mids[:, 1] > y0) & (mids[:, 1] < y1) & (longs > 18)); done = 0
    for _ in range(many * 60):
        if done >= many or not len(inside): break
        i = inside[rand.randrange(len(inside))]
        if np.hypot(mids[i][0] + 4083, mids[i][1] + 2524) < 130: continue   # the fenders of the Brooklyn Bridge
        kind = rand.choice(sorts.split()); l, w = LONG_[kind]; a, b = walls[i]; e = longs[i]
        if e < l * .62: continue
        t = (b - a) / e; m = np.array([-t[1], t[0]]) * (1 if rand.random() < .5 else -1); c = a + t * (rand.uniform(l / 2, e - l / 2) if e > l else e / 2) + m * (w / 2 + 1.2); h = outline(c[0], c[1], np.arctan2(t[1], t[0]), l, w)
        if len(block.query(h, 'intersects')) or len(sailed.query(h.buffer(9), 'intersects')) or len(small_.query(h.buffer(6), 'intersects')) or any(h.distance(o) < 5 for o in hulls) or shapely.Point(c + m * (w / 2 + 14)).distance(shapely.union_all(block.geometries[block.query(h.buffer(60))])) < 6: continue
        hulls.append(h); turn = np.arctan2(t[1], t[0]) + (np.pi if rand.random() < .5 else 0); tied += [round(float(c[0]), 1), round(float(c[1]), 1), round(float(turn % (2 * np.pi)), 3), KINDS.index(kind)]; done += 1
    print('tied up', sorts.split()[0], done, 'of', many)
moored.sort(key=lambda b: (b[0] // 2000, b[1] // 2000)); M = np.array(moored); small = lambda a, kind: base64.b64encode(np.asarray(a, kind).tobytes()).decode()
out = {'wet': {'x': X0 // 500, 'y': Y0 // 500, 'w': n // 10, 'h': n // 10, 'size': 500, 'bits': small(bits, 'u1')}, 'lines': lines, 'patterns': patterns, 'ferry': ferry, 'shuttles': shuttles, 'trade': trade, 'sails': delta(sails, 1), 'anchored': delta(anchored, 1), 'tied': tied,
       'landings': [[round(float(v), 2) for v in l] for l in landings], 'berths': berths, 'moored': {'x': small(np.round(M[:, 0]), '<i2'), 'y': small(np.round(M[:, 1]), '<i2'), 'fine': small(np.round((M[:, :2] - np.round(M[:, :2]) + .5) * 255), 'u1'), 'turn': small(np.round(M[:, 2] % (2 * np.pi) / (2 * np.pi) * 255), 'u1'), 'kind': small(M[:, 3] + 128 * M[:, 4], 'u1')}}
s = json.dumps(out, separators=(',', ':')); open(SITE + '/water.json', 'w').write(s); print(len(s) // 1024, 'KB', {k: len(json.dumps(v)) for k, v in out.items()})
