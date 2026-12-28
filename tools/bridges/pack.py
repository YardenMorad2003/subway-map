"""Packs the bridges and raised highways: measured outlines and heights of every raised deck, and the numbers of the great bridges.

usage: python3 tools/bridges/pack.py WORK site/data      (needs numpy, scipy and shapely; run scan.py and heights.py first; site/data/g/ must be there, so that columns stay off the streets)

site/data/bridges.json: `great` is great.py with the measured height of the deck every 20 m (`high`, from s0 to s1); `tiles` holds, for every square of 1000 m, the base64 of deflated whole numbers
(7 bits to a byte, sign last): number of decks, and for each its kind (0 road, 1 path or park), number of rings, and for each ring the number of corners and the corners: steps in x, y and height
in units of 10 cm, and 1 where a wall runs to the next corner; then the lanes: number, and for each lanes, width in 10 cm, direction, what is at its left and right edge (1: the edge of the road), the
number of its sign (0: none), number of corners and the corners as above; then the rows of columns: x, y, way they stand (256 = a full turn), height, half the length of the beam, number of columns and how
far each is from the middle.
On the map all ground is flat, so a height is measured from the streets around. Highways in a trench or on the ground are left alone. Where a deck ends in the air, because the road goes on along a dam or a hill
that the map does not have, a ramp of 5 % brings it down.
"""
import base64
import collections
import json
import os
import pickle
import re
import sys
import zlib

import numpy as np
import shapely
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'corners'))
from great import GREAT, frame

W, SITE = sys.argv[1:3]; TILE = 1000; SLOPE = .05
G, P = pickle.load(open(f'{W}/ts.pkl', 'rb')); D = np.load(f'{W}/deck.npz')['p'].astype(float); S = pickle.load(open(f'{W}/prof.pkl', 'rb')); key, v = pickle.load(open(f'{W}/street.pkl', 'rb')); GROUND = {tuple(k): x for k, x in zip(key.tolist(), v)}
unit = lambda v: v / (np.hypot(*v) or 1)

# --- the second Kosciuszko span was not there yet when the scan was made: it lies as high as the first
b = next(b for b in GREAT if b['name'] == 'Kosciuszko'); c, u, n = frame(b); s, o = (D[:, :2] - c) @ u, (D[:, :2] - c) @ n; near = (abs(s) < 800); first = near & (o > -21) & (o < 13); D = np.concatenate([D[~(near & (o > 14) & (o < 62) & (D[:, 2] > 24))], np.c_[D[first, :2] + n * 34, D[first, 2:]]])

# --- the great bridges: their middle lines and heights from the scan
great, boxes = [], []
for b in GREAT:
    b = dict(b); c, u, n = frame(b); s0, s1 = b['s']; half = b['half']; side = b.pop('side', 0.); lo, hi = b.pop('level', (-half, half)); b['name'] = b['name']
    s, o = (D[:, :2] - c) @ u, (D[:, :2] - c) @ n
    if not side:   # turn the line so that it runs along the middle of the deck
        a = []
        for q in np.arange(s0 + 10, s1 - 5, 20):
            m = (abs(s - q) < 10) & (abs(o) < half * (2.4 if b['name'] == 'Bayonne' else 1.35)) & (D[:, 2] > 24)
            if m.sum() > 150: a.append((q, (np.percentile(o[m], 1.5) + np.percentile(o[m], 98.5)) / 2))
        a = np.array(a); k = np.polyfit(a[:, 0], a[:, 1], 1) if len(a) > 6 and b['name'] not in ('High Bridge',) else (0, np.median(a[:, 1])); off = abs(np.polyval(k, a[:, 0]) - a[:, 1]); a = a[off < 2]; k = np.polyfit(a[:, 0], a[:, 1], 1) if np.ptp(a[:, 0]) > 250 else (0, np.median(a[:, 1]))
        c = c + n * k[1]; u = unit(u + n * k[0]); n = np.array([-u[1], u[0]])
    else: c = c + n * side
    s, o = (D[:, :2] - c) @ u, (D[:, :2] - c) @ n; m = (o > lo) & (o < hi) & (s > s0 - 60) & (s < s1 + 60) & (D[:, 2] > 20); s, z = s[m], D[m, 2 if b.pop('sea', 0) else 3]
    at = np.arange(s0, s1 + 19.9, 20); at[-1] = s1; h = np.array([np.median(z[abs(s - q) < 12]) if (abs(s - q) < 12).sum() > 20 else np.nan for q in at])
    if b['name'] == 'Manhattan': h = np.array([np.percentile(z[abs(s - q) < 12], 20) if (abs(s - q) < 12).sum() > 20 else np.nan for q in at])
    if 'mirror' in b: m0 = b.pop('mirror'); h2 = np.interp(2 * m0 - at, at[np.isfinite(h)], h[np.isfinite(h)], np.nan, np.nan); h = np.where(np.isfinite(h), h, h2)
    if b['name'] == 'Goethals': h = np.where(np.isfinite(h), h, 47 - (at / 250) ** 2 * 1.5)
    ok = np.isfinite(h); d = np.gradient(h[ok], at[ok]) if ok.sum() > 2 else np.zeros(ok.sum())
    for i in np.flatnonzero(~ok):   # over the river, where the scan has holes: a smooth curve from one end to the other
        l, r = np.flatnonzero(ok[:i]), np.flatnonzero(ok[i:]) + i
        if not len(l) or not len(r): h[i] = h[ok][0 if not len(l) else -1]; continue
        l, r = l[-1], r[0]; L = at[r] - at[l]; t = (at[i] - at[l]) / L; g = lambda k, w: np.polyfit(at[w][np.isfinite(h[w])], h[w][np.isfinite(h[w])], 1)[0]; dl = g(l, slice(max(0, l - 4), l + 1)); dr = g(r, slice(r, r + 5)); h[i] = (2 * t ** 3 - 3 * t * t + 1) * h[l] + (t ** 3 - 2 * t * t + t) * L * dl + (3 * t * t - 2 * t ** 3) * h[r] + (t ** 3 - t * t) * L * dr
    top = b.get('steady', .055); k = int(np.argmax(h))   # hills beside the river are not on the map: no steeper than a road can be
    for i in range(k + 1, len(h)): h[i] = max(h[i], h[i - 1] - top * (at[i] - at[i - 1]))
    for i in range(k - 1, -1, -1): h[i] = max(h[i], h[i + 1] - top * (at[i + 1] - at[i]))
    h[1:-1] = (h[:-2] + 2 * h[1:-1] + h[2:]) / 4; b.update(at=[round(float(q), 2) for q in c], way=[round(float(q), 5) for q in u], high=[round(float(q), 2) for q in h]); great.append(b); print(b['name'], b['at'], b['way'], 'deck', round(h[0], 1), round(h.max(), 1), round(h[-1], 1))
    wide = half + 9; r = lambda s, o: c + u * s + n * o; own = max(half + 5 if side else wide, 0); boxes.append((shapely.Polygon([r(s0, -own), r(s1, -own), r(s1, own), r(s0, own)]), [(r(s0, 0), h[0]), (r(s1, 0), h[-1])]))
    if 'out' in b: e, f = (s0 - b['out'][1], s0) if b['out'][0] < 0 else (s1, s1 + b['out'][1]); boxes.append((shapely.Polygon([r(e, -wide), r(f, -wide), r(f, wide), r(e, wide)]), []))
box = shapely.union_all([a for a, _ in boxes])

# --- which decks are raised
T = shapely.STRtree(G); i, j = T.query(shapely.points(D[:, :2]), predicate='intersects'); order = np.argsort(j, kind='stable'); i, j = i[order], j[order]; own = {int(j[p[0]]): i[p] for p in np.split(np.arange(len(j)), np.flatnonzero(np.diff(j)) + 1)}
use = [q for q in range(len(G)) if q in own and P[q]['feat_code'] in ('2300', '2330') and G[q].area > 90 and len(own[q]) > 40]; top = {q: np.percentile(D[own[q], 3], 92) for q in use}
use = [q for q in use if top[q] > 3.4]; near = shapely.STRtree([G[q] for q in use]); a, c = near.query([G[q].buffer(12) for q in use], predicate='intersects'); parent = list(range(len(use)))
def root(k):
    while parent[k] != k: k = parent[k]
    return k
for x, y in zip(a, c): parent[root(x)] = root(y)
size = collections.Counter()
for k, q in enumerate(use): size[root(k)] += G[q].area
paths = [q for k, q in enumerate(use) if P[q]['feat_code'] == '2330' and G[q].area > 3000 and top[q] > 5.5 and 'High Bridge' not in str(P[q]['name']) and -6000 < G[q].centroid.x < -4000]; keep = [q for k, q in enumerate(use) if P[q]['feat_code'] == '2300' and size[root(k)] > 3800] + paths
print('raised decks', len(keep), 'of', len(use), round(sum(G[q].area for q in keep) / 1e6, 2), 'km2')

# --- outlines with a height at every corner
def thick(line, most=16.):
    out = []
    for a, b in zip(line[:-1], line[1:]): k = max(1, int(np.ceil(np.hypot(*(b - a)) / most))); out += [a + (b - a) * q / k for q in range(k)]
    return np.array(out)
class Deck:
    def __init__(self, q):
        p = D[own[q]]; self.kind = int(P[q]['feat_code'] == '2330'); self.tree = cKDTree(p[:, :2]); self.h = p[:, 3]; self.end = []; full = shapely.make_valid(G[q].simplify(.22)); cut = full.difference(box) if self.h.max() > 20 and full.intersects(box) else full
        for a, e in boxes:
            if full.intersects(a) and cut is not full: self.end += e
        self.shape = shapely.union_all([g for g in shapely.get_parts(cut) if g.geom_type == 'Polygon' and g.area > 12])
    def high(self, xy):
        d, k = self.tree.query(xy, k=min(28, len(self.h))); w = np.exp(-(d / 7) ** 2) + 1e-6; z = self.h[k]; o = np.argsort(z, 1); cum = np.cumsum(np.take_along_axis(w, o, 1), 1); m = (cum > cum[:, -1:] * .5).argmax(1); z = np.take_along_axis(np.take_along_axis(z, o, 1), m[:, None], 1)[:, 0]
        for e, h in self.end: z = np.maximum(z, h - .055 * np.hypot(*(xy - e).T))   # see `steady`
        return np.maximum(z, 0)
decks = [Deck(q) for q in keep]; decks = [d for d in decks if not d.shape.is_empty]; tree = shapely.STRtree([d.shape for d in decks])
def level(x, y, h, least=1.6):
    """Another deck at this place, as high as h?"""
    for k in tree.query(shapely.Point(x, y), predicate='intersects'):
        z = decks[k].high(np.array([[x, y]]))[0]
        if abs(z - h) < least: return True
    return False

# --- the roads on them: highways and ramps, and the ordinary streets that are raised, such as the ways up to the Brooklyn Bridge
for f in json.load(open(f'{W}/raw/st1.geojson'))['features']:
    p = f['properties']
    if not f['geometry'] or max(int(p.get('from_level_code') or 13), int(p.get('to_level_code') or 13)) < 14: continue
    for l in f['geometry']['coordinates']:
        l = shapely.LineString([((x + 73.95) * 84478, (y - 40.73) * 111049) for x, y, *_ in l])
        if l.length >= 2: S.append(dict(q=shapely.get_coordinates(shapely.line_interpolate_point(l, np.linspace(0, l.length, max(2, int(l.length / 5) + 1)))), **{k: p.get(k) for k in ('full_street_name', 'rw_type', 'from_level_code', 'to_level_code', 'number_travel_lanes', 'streetwidth', 'trafdir')}))
for e in S: e['on'] = np.zeros(len(e['q'])) - 1; e['h'] = np.zeros(len(e['q'])); e['name'] = e['full_street_name'] or ''
Q = np.concatenate([e['q'] for e in S]); lev = np.concatenate([np.linspace(float(e['from_level_code'] or 13), float(e['to_level_code'] or 13), len(e['q'])) for e in S]); a, b = tree.query(shapely.points(Q), predicate='intersects'); best = np.full(len(Q), -1.); at = np.full(len(Q), -1)
for k in np.unique(b): m = a[b == k]; z = decks[k].high(Q[m]); better = (z > best[m]) & (lev[m] > 12); best[m[better]] = z[better]; at[m[better]] = k
k = 0
for e in S: n = len(e['q']); e['h'], e['on'] = best[k:k + n], at[k:k + n]; k += n
node = lambda p: (round(p[0], 0), round(p[1], 0)); ends = collections.defaultdict(list)
for k, e in enumerate(S): ends[node(e['q'][0])].append((k, 0)); ends[node(e['q'][-1])].append((k, 1))
number = lambda v, d: int(v) if v not in (None, '') and int(v) else d
def walk(k, end, h, wide, name):
    """Where a road leaves its deck in the air: on along the street plan, down to the ground."""
    out = []; seen = {k}; e = S[k]; pts = [(tuple(p), g) for p, g in zip(e['q'], e['on'])]; pts = pts if end else pts[::-1]; last = max([i for i, (_, g) in enumerate(pts) if g >= 0], default=0); line = [p for p, _ in pts[last:]]; done = False
    while not done and len(line) < 60:
        c = [(j, q) for j, q in ends[node(line[-1])] if j not in seen]; way = unit(np.subtract(line[-1], line[max(0, len(line) - 3)])) if len(line) > 1 else None; found = None
        for j, q in c:
            f = S[j]['q'] if q == 0 else S[j]['q'][::-1]; t = unit(f[min(2, len(f) - 1)] - f[0]); turn = 1. if way is None else float(t @ way)
            if turn > .8 and (found is None or turn > found[0]): found = (turn, j, q)
        if not found: break
        _, j, q = found; seen.add(j); f = list(zip(S[j]['q'], S[j]['on'], S[j]['h'])); f = f if q == 0 else f[::-1]
        for p, g, z in f[1:]:
            line.append(tuple(p))
            if g >= 0: done = z; break
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(np.array(line), axis=0).T))] if len(line) > 1 else np.zeros(1); need = h / SLOPE
    if done is not False and done is not None and d[-1] < need + done / SLOPE + 60: return line, np.linspace(h, done, len(line)) if d[-1] < 400 else np.maximum(h - SLOPE * d, done - SLOPE * (d[-1] - d))
    if d[-1] < need:
        if d[-1] > 40: return line + [tuple(np.array(line[-1]) + unit(np.subtract(line[-1], line[-2])) * 12)], np.r_[h * np.maximum(0, 1 - d / d[-1]), 0]
        c = np.array([p for p, _ in pts]); g = unit(c[-1] - c[max(0, len(c) - 4)]); far = np.arange(0, h / .08 + 8, 8)
        if h < 3 or any(level(*(c[last] + g * v), h, 2.5) for v in (9, 18)): return None, None
        return [tuple(c[last] + g * v) for v in far], np.maximum(0, h - .08 * far)   # the plan shows no road going on: straight ahead
    k = int(np.searchsorted(d, need)); f = (need - d[k - 1]) / (d[k] - d[k - 1]); p = np.array(line[k - 1]) + (np.array(line[k]) - line[k - 1]) * f; return line[:k] + [tuple(p)], np.r_[h - SLOPE * d[:k], 0]
ramps, ways = [], []; motor = lambda e: not re.search(r'PATH|PED|BIKE|GREENWAY|FOOT|HIGH BRG|WALKWAY', e['name'])
def wide(e): n = number(e['number_travel_lanes'], 1 if e['rw_type'] == '9' else 2); w = number(e['streetwidth'], 0) * .3048; return n, float(np.clip(w, n * 3.3 + .6, n * 3.75 + 3.4)) if w else n * 3.5 + 1.6
for k, e in enumerate(S):
    if not motor(e): continue
    n, w = wide(e)
    for end in (0, 1):
        i = -end; q = e['on']
        if q[i] < 0 and (q >= 0).any(): h = e['h'][q >= 0][i]
        elif q[i] >= 0 and all(S[j]['on'][-f] < 0 for j, f in ends[node(e['q'][i])] if j != k): h = e['h'][i]
        else: continue
        if h < .7: continue
        p = e['q'][i]
        if box.distance(shapely.Point(p)) < 30: continue
        line, z = walk(k, end, h, w, e['name'])
        if line is not None and len(line) > 1: ramps.append((np.array(line), np.maximum(z, 0), n, w, e['trafdir'], end, e['name']))
print('ramps', len(ramps), sum(r[1][0] > 3 and np.allclose(np.diff(np.diff(r[0], axis=0), axis=0), 0) for r in ramps), 'of them straight ahead', round(sum(shapely.LineString(r[0]).length for r in ramps)), 'm')

# --- lanes: stretches of the street plan that lie on a deck
def smooth(line, h):
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(line, axis=0).T))]; h = np.array(h, float)
    for _ in range(3): h[1:-1] = (h[:-2] + 2 * h[1:-1] + h[2:]) / 4
    keep = [0]; k = 0
    while k < len(line) - 1:   # as few corners as keep the line within 15 cm
        j = len(line) - 1
        while j > k + 1:
            t = ((d[k + 1:j] - d[k]) / (d[j] - d[k]))[:, None]; f = np.c_[line, h]; off = np.abs(f[k + 1:j] - (f[k] + (f[j] - f[k]) * t))
            if off.max() < .15 and d[j] - d[k] < 90: break
            j -= 1
        keep.append(j); k = j
    return np.array(line)[keep], h[keep]
exits = {}; signs = ['']
SHIELD = [('GOWANUS', '278'), ('BROOKLYN QUEENS|BQE', '278'), ('LONG ISLAND', '495'), ('BRUCKNER', '278'), ('VAN WYCK|VWE', '678'), ('CROSS BRONX|CBE|I 95', '95'), ('DEEGAN|MDE', '87'), ('WHITESTONE', '678'), ('STATEN ISLAND EX', '278'), ('CLEARVIEW', '295'), ('NEW ENGLAND', '95'), ('SHERIDAN', '895'), ('FDR|HARLEM RIVER', 'FDR'), ('HENRY HUDSON', '9A'), ('BELT|CROSS ISLAND|GRAND CENTRAL|BRONX RIVER|HUTCH', '')]
def sign(name):
    m = re.search(r'\b(?:EXIT|ET)\s+(\d+)\s*([A-Z])?\b(?!\s*(?:ST|AVE?)\b)', name)
    if not m: return 0
    text = f"{m[1]}{m[2] or ''}|" + next((s for r, s in SHIELD if re.search(r, name)), '')
    if text not in signs: signs.append(text)
    return signs.index(text)
for e in S:
    if not motor(e): continue
    n, w = wide(e); on = e['on'] >= 0
    for a in np.flatnonzero(on & ~np.r_[False, on[:-1]]):
        b = a
        while b + 1 < len(on) and on[b + 1]: b += 1
        if b > a and e['h'][a:b + 1].max() > .5: ways.append([e['q'][a:b + 1], e['h'][a:b + 1], n, w, {'FT': 1, 'TF': -1}.get(e['trafdir'], 0), sign(e['name']) if e['rw_type'] == '9' else 0])
for line, z, n, w, way, end, _ in ramps: ways.append([line, z, n, w, {'FT': 1, 'TF': -1}.get(way, 0) * (1 if end else -1), 0])
lines = [shapely.LineString(w[0]) for w in ways]; road = shapely.STRtree(lines)

# --- where the streets are that columns must not stand in
streets_ = [f for f in json.load(open(f'{W}/raw/st1.geojson'))['features'] if f['geometry'] and f['properties'].get('from_level_code') == '13' == f['properties'].get('to_level_code')]   # from the street plan: the outlines of roads show the deck where there is one
R = [shapely.MultiLineString([np.c_[(np.array(l)[:, 0] + 73.95) * 84478, (np.array(l)[:, 1] - 40.73) * 111049] for l in f['geometry']['coordinates']]).buffer(max(3.2, number(f['properties'].get('streetwidth'), 30) * .3048 * .42), cap_style='flat') for f in streets_]; RT = shapely.STRtree(R); print('streets', len(R), flush=True)
shapely.prepare(R); street = lambda x, y, r=.9: len(RT.query(shapely.Point(x, y), predicate='dwithin', distance=r)) > 0

out = collections.defaultdict(lambda: [[], [], []]); tile = lambda x, y: (int(np.floor(x / TILE)), int(np.floor(y / TILE))); walls = 0
def put(shape, high, kind, wall):
    global walls
    x0, y0, x1, y1 = shape.bounds
    for i in range(int(x0 // TILE), int(x1 // TILE) + 1):
        for j in range(int(y0 // TILE), int(y1 // TILE) + 1):
            part = shape.intersection(shapely.box(i * TILE, j * TILE, (i + 1) * TILE, (j + 1) * TILE))
            for g in shapely.get_parts(part):
                if g.geom_type != 'Polygon' or g.area < 3: continue
                rings = []
                for r in shapely.get_rings(g):
                    c = shapely.get_coordinates(r); p = thick(c); h = high(p); q = np.roll(p, -1, 0); hq = np.roll(h, -1); t = q - p; l = np.hypot(*t.T); f = []
                    ccw = shapely.is_ccw(r); 
                    for a in range(len(p)):
                        m = (p[a] + q[a]) / 2; o = np.array([t[a][1], -t[a][0]]) / (l[a] or 1) * (1 if ccw else -1) * (1 if r is shapely.get_rings(g)[0] or True else 1); seam = min(abs(m[0] - i * TILE), abs(m[0] - (i + 1) * TILE)) < .02 or min(abs(m[1] - j * TILE), abs(m[1] - (j + 1) * TILE)) < .02
                        f.append(0 if seam or l[a] < .02 else int(wall(p[a], q[a], m, o, (h[a] + hq[a]) / 2)))
                    walls += sum(f); rings.append((p, h, f))
                out[i, j][0].append((kind, rings))
slabs = []
for line, z, n, w, way, end, _ in ramps:
    slabs.append((shapely.LineString(line).buffer(w / 2 + .5, cap_style='flat', join_style='mitre'), line, z))
RS = shapely.STRtree([s[0] for s in slabs])
def ramp_high(line, z): d = np.r_[0, np.cumsum(np.hypot(*np.diff(line, axis=0).T))]; l = shapely.LineString(line); return lambda p: np.interp(shapely.line_locate_point(l, shapely.points(p)), d, z)
def beside(m, o, h, skip=None):
    x, y = m + o * .8
    if level(x, y, h): return True
    for k in RS.query(shapely.Point(x, y), predicate='intersects'):
        if k != skip and abs(ramp_high(*slabs[k][1:])(np.array([[x, y]]))[0] - h) < 1.6: return True
    return False
def ends_here(a, b, o):
    """Does a road run out over this edge? Then it is where the deck goes on, not its side."""
    s = shapely.LineString([a, b])
    for k in road.query(s.buffer(1.2), predicate='intersects'):
        c = lines[k]; d = shapely.line_locate_point(c, s.centroid); p = np.array(c.interpolate(max(0, d - 2)).coords[0]); q = np.array(c.interpolate(d + 2).coords[0]) ; t = unit(q - p)
        if abs(t @ o) > .55: return True
    return False
exitpoints = [p for a, e in boxes for p, _ in e]
# The scan is ragged along the edges of a deck, and the lanes would float over it or sink into it: a corner takes the height of the lanes beside it.
lane = []
for line, h, *_ in ways:
    line = np.asarray(line); l = np.r_[0, np.cumsum(np.hypot(*np.diff(line, axis=0).T))]; at_ = np.linspace(0, l[-1], int(l[-1] / 3) + 2); lane.append(np.c_[np.interp(at_, l, line[:, 0]), np.interp(at_, l, line[:, 1]), np.interp(at_, l, h)])
lane = np.concatenate(lane); lanes = cKDTree(lane[:, :2])
def edge(high):
    def f(p):
        z = high(p); d, k = lanes.query(p, k=12); off = lane[k, 2] - z[:, None]; good = abs(off) < 2.2; w = good * np.exp(-(d - d.min(1, keepdims=True)) / 1.5) + 1e-9
        return np.maximum(0, z + (w * np.where(good, off, 0)).sum(1) / w.sum(1) * np.clip((18 - np.where(good, d, 99).min(1)) / 6, 0, 1))
    return f
for d in decks:
    put(d.shape, edge(d.high) if d.kind == 0 else d.high, d.kind, lambda a, b, m, o, h: not (box.distance(shapely.Point(m)) < .3) and not beside(m, o, h) and not (d.kind == 0 and ends_here(a, b, o)))
for k, (s, line, z) in enumerate(slabs):
    if z.max() > .4 and s.is_valid: t0, t1 = unit(line[1] - line[0]), unit(line[-1] - line[-2]); put(s, ramp_high(line, z), 0, lambda a, b, m, o, h: h > .1 and not (min(np.hypot(*(m - line[0])), np.hypot(*(m - line[-1]))) < 14 and max(abs(o @ t0) if np.hypot(*(m - line[0])) < 14 else 0, abs(o @ t1) if np.hypot(*(m - line[-1])) < 14 else 0) > .8) and not beside(m, o, h, k))

many = 0
for k, (line, h, n, w, way, sg) in enumerate(ways):
    p, z = smooth(line, h)
    if z.max() < .3: continue
    m = shapely.LineString(line).interpolate(.5, normalized=True); t = unit(np.array(line[min(len(line) - 1, len(line) // 2 + 1)]) - line[max(0, len(line) // 2 - 1)]); r = np.array([t[1], -t[0]]); f = 0; hm = float(np.interp(.5, np.linspace(0, 1, len(h)), h)); c = np.array([m.x, m.y])
    for bit, o in ((1, -r), (2, r)):   # is the edge of the lanes also the edge of the deck?
        if not beside(c + o * (w / 2 + 1.6), o, hm): f |= bit
    out[tile(*c)][1].append((n, w, way, f, sg, p, z)); many += 1

# --- columns
rows = []; grid = collections.defaultdict(list); lost = 0
near_box = shapely.prepare(box)
land = pickle.load(open(f'{W}/land.pkl', 'rb')); shapely.prepare(land)
for d in decks:
    if d.kind == 1: line_sets = []
    run = [lines[k] for k in road.query(d.shape, predicate='intersects')] if d.kind == 0 else []
    if d.kind == 1:   # a path: along its middle
        for g in shapely.get_parts(d.shape):
            c = shapely.get_coordinates(g.exterior); n = len(c); l = g.exterior.length / 2; run.append(shapely.LineString([(np.array(g.exterior.interpolate(s).coords[0]) + np.array(g.exterior.interpolate(max(0, 2 * l - s)).coords[0])) / 2 for s in np.arange(1, l, 12)])) if l > 40 else None
    parts = shapely.get_parts(d.shape); PT = shapely.STRtree(parts)
    for l in run:
        for s in np.arange(6, l.length, 6.):
            c = np.array(l.interpolate(s).coords[0]); water = not shapely.contains_xy(land, *c); gap = 42 if water else 23 if d.kind == 0 else 15; cell = tuple((c // 50).astype(int)); hc = d.high(c[None])[0]
            if hc < 3.6 or any(np.hypot(*(c - q)) < gap and abs(hc - hq) < 3 for a in (-1, 0, 1) for b in (-1, 0, 1) for q, hq in grid[cell[0] + a, cell[1] + b]): continue
            t = unit(np.array(l.interpolate(min(l.length, s + 3)).coords[0]) - np.array(l.interpolate(s - 3).coords[0])); o = np.array([-t[1], t[0]]); placed = None
            for shift in (0, 4, -4, 8):
                e = c + t * shift; cut = shapely.LineString([e - o * 60, e + o * 60]).intersection(d.shape); cut = [q for q in shapely.get_parts(cut) if q.geom_type == 'LineString' and q.distance(shapely.Point(e)) < 1]
                if not cut: continue
                a = (shapely.get_coordinates(cut[0]) - e) @ o; lo, hi = a.min(), a.max(); w = hi - lo
                if w < 3: continue
                k = 1 if w < 6.5 else 2 if w < 16 else 3 if w < 27 else int(np.ceil(w / 9)); spots = [(lo + hi) / 2] if k == 1 else list(np.linspace(lo + 1.7 + (w > 11) * 1, hi - 1.7 - (w > 11) * 1, k)); good = []
                for x in spots:
                    for dx in (0, 1.5, -1.5, 3, -3, 4.5, -4.5):
                        if lo + 1 < x + dx < hi - 1 and all(abs(x + dx - g) > 2.6 for g in good) and not street(*(e + o * (x + dx))): good.append(x + dx); break
                if len(good) >= min(k, 2) or (shift == 8 and good): placed = (e, (lo + hi) / 2, w / 2, [g - (lo + hi) / 2 for g in good]); break
                if good and placed is None: placed = (e, (lo + hi) / 2, w / 2, [g - (lo + hi) / 2 for g in good])
            if not placed:   # the whole deck is over a street: then the columns stand in the middle of it, as under many of these roads
                cut = [q for q in shapely.get_parts(shapely.LineString([c - o * 60, c + o * 60]).intersection(d.shape)) if q.geom_type == 'LineString' and q.distance(shapely.Point(c)) < 1]
                if not cut or l.length < 60: lost += 1; continue
                a = (shapely.get_coordinates(cut[0]) - c) @ o; lo, hi = a.min(), a.max(); placed = (c, (lo + hi) / 2, (hi - lo) / 2, [0.] if hi - lo < 13 else [-(hi - lo) / 2 + 2, (hi - lo) / 2 - 2])
            e, mid, half, good = placed; grid[cell].append((c, hc)); q = e + o * mid; z = d.high(q[None])[0]; zz = d.high(np.array([e + o * (mid - half * .9), e + o * (mid + half * .9)]))
            if box.distance(shapely.Point(q)) < 6: continue
            out[tile(*q)][2].append((q, np.arctan2(o[1], o[0]), min(z, zz.min() + .4), half - .5, good, water))
print('walls', walls, 'lanes', many, 'rows of columns', sum(len(v[2]) for v in out.values()), 'no room for', lost)

def number_(b, v):
    v = int(round(v)); v = v * 2 if v >= 0 else -v * 2 - 1
    while v > 127: b.append(v & 127 | 128); v >>= 7
    b.append(v)
tiles = {}
for (i, j), (dk, wy, cl) in sorted(out.items()):
    b = bytearray(); w = lambda *v: [number_(b, q) for q in v]; ox, oy = i * TILE, j * TILE
    def corners(p, h, f=None):
        x = y = z = 0
        for k in range(len(p)):
            a, c, e = round((p[k][0] - ox) * 10), round((p[k][1] - oy) * 10), round(h[k] * 10); w(a - x, c - y, e - z); x, y, z = a, c, e
            if f is not None: w(f[k])
    w(len(dk))
    for kind, rings in dk:
        w(kind, len(rings))
        for p, h, f in rings: w(len(p)); corners(p, h, f)
    w(len(wy))
    for n, wd, way, f, sg, p, h in wy: w(n, wd * 10, way, f, sg, len(p)); corners(p, h)
    w(len(cl))
    for q, a, h, half, good, water in cl: w((q[0] - ox) * 10, (q[1] - oy) * 10, a / 2 / np.pi * 256 % 256, h * 10, half * 10, int(water), len(good), *[g * 10 for g in good])
    tiles[f'{i}_{j}'] = base64.b64encode(zlib.compress(bytes(b), 9)[2:-4]).decode()
for b in great:   # between which metres of its length water lies below it: whoever comes down there stands on the deck
    s = np.arange(b['s'][0], b['s'][1] + 1, 5.); u = np.array(b['way']) / np.hypot(*b['way']); w = s[~shapely.contains_xy(land, *(np.array(b['at'])[:, None] + u[:, None] * s))]; b['wet'] = [float(w.min()), float(w.max())]
json.dump({'about': 'Bridges and raised highways, see tools/bridges/pack.py', 'great': great, 'signs': signs, 'tiles': tiles}, open(f'{SITE}/bridges.json', 'w'), separators=(',', ':')); json.dump({'great': great}, open(f'{SITE}/bridges-far.json', 'w'), separators=(',', ':'))   # all that a phone needs at the start
print(os.path.getsize(f'{SITE}/bridges.json') // 1000, 'KB', len(tiles), 'tiles', len(signs), 'signs')
