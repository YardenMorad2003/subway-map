"""Works out what is painted on the city's streets, and where cars park and lamps and signals stand, from the shape of the road itself.

usage: python3 tools/streets/lines.py WORK      (needs numpy, numba, opencv and shapely; WORK holds what read.py made)

Every street's centre line is walked metre by metre, and the distance to the curb is measured on both sides in a picture of the roadway (20 cm to a pixel).
Where the road opens up is a crossing. Records of the city say how many lanes there are, which way traffic runs and where bikes and buses have a lane;
OpenStreetMap says where people cross, how that is marked, and where signals and stop signs are. Exactly where a line runs between the curbs is our reckoning.
"""
import collections
import json
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np
import shapely
from numba import njit

CELL, EDGE, PX = 2000, 80, .2
SOLID, DASH, DOUBLE, ZEBRA, LINES, STOP, GREEN, BIKE, RED, HATCH, BUS, ARROW, LADDER = range(13)   # kinds of paint, as in site/js/streets.js
PARK, LAMPS, MAST, POST = 1, 2, 0, 1


@njit(cache=True)
def march(pic, x, y, dx, dy, far):
    """How far the road goes from (x, y) towards (dx, dy), in pixels; -1 where there is none to begin with."""
    h, w = pic.shape
    if not (0 <= int(x) < w and 0 <= int(y) < h) or pic[int(y), int(x)] == 0: return -1.
    d = 0.
    while d < far:
        d += .5; i, j = int(x + dx * d), int(y + dy * d)
        if not (0 <= i < w and 0 <= j < h): return d
        if pic[j, i] == 0: return d
    return far


@njit(cache=True)
def sides(pic, px, py, nx, ny, far):
    out = np.empty((len(px), 2))
    for i in range(len(px)): out[i, 0] = march(pic, px[i], py[i], nx[i], ny[i], far); out[i, 1] = march(pic, px[i], py[i], -nx[i], -ny[i], far)
    return out


def walk(line, step=1.):
    """Points every metre along a line, with the way it runs there."""
    c = shapely.get_coordinates(line); s = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; keep = np.r_[True, np.diff(s) > 1e-6]; c, s = c[keep], s[keep]
    if len(c) < 2 or s[-1] < 6: return None
    at = np.arange(0, s[-1], step); p = np.c_[np.interp(at, s, c[:, 0]), np.interp(at, s, c[:, 1])]; i = np.clip(np.searchsorted(s, at, 'right') - 1, 0, len(c) - 2); d = (c[i + 1] - c[i]) / (s[i + 1] - s[i])[:, None]
    k = min(7, len(d) | 1); d = np.c_[[np.convolve(np.pad(d[:, a], k // 2, 'edge'), np.ones(k) / k, 'valid')[:len(at)] for a in (0, 1)]].T; return at, p, d / np.linalg.norm(d, axis=1)[:, None], s[-1]


def pieces(p, a, b, bend=.12):
    """Cut the stations a..b into straight pieces: pairs of station numbers."""
    out = []; i = a
    while i < b:
        j = i + 1; last = j
        while j <= b:
            u = p[j] - p[i]; n = np.hypot(*u)
            if n > 90 or (j > i + 1 and np.max(np.abs((p[i + 1:j] - p[i]) @ (-u[1], u[0]))) / n > bend): break
            last = j; j += 1 if j - i < 8 else max(1, min(8, b - j)) if j < b else 1
        out.append((i, last)); i = last
    return out


def cell(job):
    ci, cj, work = job; X, Y = ci * CELL - EDGE, cj * CELL - EDGE; n = int((CELL + 2 * EDGE) / PX); box = shapely.box(X, Y, X + n * PX, Y + n * PX)
    pic = np.zeros((n, n), np.uint8)
    for g, v in ((road, 1), (median, 0), (plaza, 0)):
        for k in g[1].query(box):
            for q in shapely.get_parts(g[0][k]):
                if q.geom_type != 'Polygon': continue
                rings = [np.round((shapely.get_coordinates(r) - (X, Y)) / PX * 16 - 8).astype(np.int32) for r in [q.exterior, *q.interiors]]; cv2.fillPoly(pic, rings, int(v), shift=4)
    marks, runs, things = [], [], []; inside = shapely.box(ci * CELL, cj * CELL, (ci + 1) * CELL, (cj + 1) * CELL)
    for k in seg[1].query(box):
        g, r = seg[0][k], info[k]; m = shapely.line_interpolate_point(g, .5, normalized=True)
        if not (ci * CELL <= m.x < (ci + 1) * CELL and cj * CELL <= m.y < (cj + 1) * CELL): continue
        w = walk(g)
        if w is None: continue
        at, p, d, long = w; nx, ny = -d[:, 1], d[:, 0]; q = (p - (X, Y)) / PX; lr = sides(pic, q[:, 0], q[:, 1], nx, ny, 26 / PX) * PX; ok = (lr[:, 0] > 0) & (lr[:, 1] > 0)
        if ok.mean() < .5: continue
        a, b = len(at) // 4, max(len(at) * 3 // 4, len(at) // 4 + 1); mid = lr[a:b][ok[a:b]]
        if not len(mid): continue
        L, R = np.percentile(mid, 40, axis=0); wide = L + R
        if wide < 4 or wide > 34: continue
        good = ok & (abs(lr[:, 0] - L) < 1.) & (abs(lr[:, 1] - R) < 1.); c = len(at) // 2
        if not good.any(): continue
        near = np.flatnonzero(good); c = near[np.argmin(abs(near - c))]; lo = hi = c
        while lo > 0 and good[max(0, lo - 4):lo].any(): lo -= 1
        while hi < len(at) - 1 and good[hi + 1:hi + 5].any(): hi += 1
        s0, s1 = lo, hi; one = r['dir'] != 'TW'; flow = -1 if r['dir'] == 'TF' else 1; shift = (L - R) / 2   # the middle of the road, to the left of the centre line
        P = lambda i, off: p[i] + off * np.array([nx[i], ny[i]]); ang = lambda i, j: float(np.arctan2(*(p[j] - p[i])[::-1]))
        # where people cross, seen from each end
        zone = {}; hits = cross[1].query(shapely.buffer(g, 2.5), predicate='intersects') if long > 12 else []
        ends = {0: [], 1: []}
        for h in hits:
            s = shapely.line_locate_point(g, cross[0][h]); e = 0 if s < long / 2 else 1; gap = s if e == 0 else long - s; edge = s0 if e == 0 else long - s1
            ends[e].append((abs(gap - edge), s, crossing[h]))
        busy = [False, False]
        for e in (0, 1):
            node = (round(shapely.get_coordinates(g)[0 if e == 0 else -1][0]), round(shapely.get_coordinates(g)[0 if e == 0 else -1][1])); legs = degree.get(node, 0); lit = signal.get(node, False); spot = shapely.Point(*shapely.get_coordinates(g)[0 if e == 0 else -1])
            edge = s0 if e == 0 else s1; toward = -1 if e == 0 else 1; arrives = not one or flow == toward; kind = 'none'; s = edge + toward * .5; found = sorted(v for v in ends[e] if v[0] < 14)
            if found: s, kind = found[0][1], found[0][2]
            elif legs >= 3 and lit and edge not in (0, len(at) - 1): kind = 'zebra'
            i = int(np.clip(round(s), 0, len(at) - 1)); zone[e] = edge
            if legs >= 3 and kind in ('zebra', 'ladder', 'lines') and lr[i].min() > 0:
                deep = 3.6 if wide > 14 or r['boro'] == '1' else 3.; l, rr = min(lr[i, 0], L + 3.), min(lr[i, 1], R + 3.); m = P(i, (l - rr) / 2); t = np.arctan2(ny[i], nx[i])
                marks.append(({'zebra': ZEBRA, 'ladder': LADDER, 'lines': LINES}[kind], *m, float(t), l + rr - .5, deep, 0)); stop = i - toward * (deep / 2 + 1.3); busy[e] = True
            else: stop = edge - toward * .8 if legs >= 3 else None
            halt = legs >= 3 and (lit or len(stops[1].query(shapely.Point(*p[int(np.clip(edge - toward * 3, 0, len(at) - 1))]).buffer(9), predicate='intersects')) > 0)
            if stop is not None and halt and arrives:
                i = int(np.clip(round(stop), 0, len(at) - 1)); half = (wide if one else wide / 2) - .5; off = shift if one else shift - toward * wide / 4
                marks.append((STOP, *P(i, off), float(np.arctan2(ny[i], nx[i])), half, .45, 0)); zone[e] = stop
            elif stop is not None: zone[e] = stop
            if lit and arrives and legs >= 3:   # a mast arm on the far right corner, facing those who arrive, and a short post on the near left one
                u = d[0 if e == 0 else -1] * toward; right = np.array([u[1], -u[0]]); z = p[0 if e == 0 else -1]; far = None
                for go in np.arange(4, 34, .4):
                    t = z + u * go + right * (R if toward > 0 else L) + right * .8; a1, b1 = ((t - (X, Y)) / PX).astype(int)
                    if 0 <= a1 < n and 0 <= b1 < n and pic[b1, a1] == 0: far = t + u * .5; break
                if far is not None and legs >= 3: things.append((1 if wide > 8 else 2, *far, float(np.arctan2(-u[1], -u[0]))))
        a, b = zone.get(0, s0), zone.get(1, s1); a, b = int(max(0, np.ceil(min(a, b) + .5))), int(min(len(at) - 1, np.floor(max(a, b) - .5)))
        if b - a < 6 or r['type'] not in '1239': continue
        # lanes between the curbs
        lanes, parked = r['lanes'], r['park']; lanes = lanes or max(1, round((wide - 2.3 * parked) / 3.3)); left = 2.4 if parked >= 2 or parked == 1 and one and r['bike'] is None else 0.; rightp = 2.4 if parked >= 1 and not (parked == 1 and left) else 0.
        if wide - left - rightp < 2.8 * lanes: lanes = max(1, int((wide - left - rightp) / 2.8))
        if flow < 0: left, rightp = rightp, left   # as seen along the line, not along the traffic
        bike = r['bike']; green = 0.; cut = pieces(p, a, b)
        def draw(kind, off, width):
            for i, j in cut:
                u, v = P(i, off), P(j, off); marks.append((kind, *(u + v) / 2, float(np.arctan2(*(v - u)[::-1])), float(np.hypot(*(v - u))), width, float(at[i] % 12)))
        lo_, hi_ = -wide / 2 + rightp, wide / 2 - left   # from the right curb to the left one, measured from the middle of the road
        inner, outer = lo_, hi_
        if bike and r['type'] == '1':
            for side in ((1 if flow > 0 else -1,) if one else (1, -1)) if bike[1] != 'two' else ((1 if flow > 0 else -1),):
                w = 2.6 if bike[1] == 'two' else 1.6; room = wide - left - rightp - 2.75 * lanes
                if room < w * (.6 if one else 1.2) and lanes > 1: lanes -= 1 if one else (2 if lanes > 3 else 0); room = wide - left - rightp - 2.75 * lanes
                if room < w * .6: continue
                curb = side * wide / 2 - side * (0. if bike[0] == 'protected' else left if side > 0 else rightp); buffer = .9 if bike[0] in ('protected', 'buffered') and room > w + 1 else 0.; m = shift + curb - side * (w / 2 + .15)
                if bike[0] == 'protected': draw(GREEN, m, w)
                draw(SOLID, m - side * w / 2, .15)
                if bike[0] != 'protected': draw(SOLID, m + side * w / 2, .15)
                if buffer: draw(HATCH, m - side * (w / 2 + buffer / 2), buffer); draw(SOLID, m - side * (w / 2 + buffer), .12)
                for i in range(a + 9, b - 4, 55): marks.append((BIKE, *P(i, m), float(np.arctan2(d[i, 1], d[i, 0]) + (0 if (flow > 0 if one else side < 0) else np.pi)), 2.6, 1.1, 0))
                if side > 0: outer = min(outer, hi_ + (left if bike[0] == 'protected' else 0) - (w + buffer) - (left if bike[0] == 'protected' else 0))
                else: inner = max(inner, lo_ - (rightp if bike[0] == 'protected' else 0) + (w + buffer) + (rightp if bike[0] == 'protected' else 0))
        if bike and bike[0] == 'shared':
            for i in range(a + 12, b - 6, 70): marks.append((BIKE, *P(i, shift), float(np.arctan2(d[i, 1], d[i, 0]) + (0 if flow > 0 else np.pi)), 2.6, 1.1, 0))
        if r['bus'] and outer - inner > 5:
            side = -1 if flow > 0 else 1
            for q in ((side,) if one or r['bus'] == 1 else (1, -1)): m = shift + (inner + 1.65 if q < 0 else outer - 1.65); draw(RED, m, 3.1); [marks.append((BUS, *P(i, m), float(np.arctan2(d[i, 1], d[i, 0]) + (0 if q < 0 else np.pi)), 5., 2.4, 0)) for i in range(a + 14, b - 8, 60)]
        if r['type'] == '1' or r['type'] in '23':
            if not one:
                yellow = (lanes >= 2 and wide >= 8.6) or r['type'] in '23'
                if yellow: draw(DOUBLE, shift + (inner + outer) / 2 * (lanes % 2 == 0), .5)
                each = lanes // 2
                for s_, e_ in ((shift + (inner + outer) / 2, shift + outer), (shift + (inner + outer) / 2, shift + inner)):
                    for t in range(1, each): draw(DASH, s_ + (e_ - s_) * t / each, .12)
            else:
                for t in range(1, lanes): draw(DASH, shift + inner + (outer - inner) * t / lanes, .12)
            if (one and lanes <= 1 and wide > 8.4 or wide > 15) and r['type'] == '1':   # the edge of the parking lane
                if left and outer == hi_: draw(SOLID, shift + hi_, .1)
                if rightp and inner == lo_: draw(SOLID, shift + lo_, .1)
        # along each curb: parked cars and lamps
        if r['type'] == '1':
            for side, room in ((1, left), (-1, rightp)):
                off = shift + side * wide / 2; float_ = bike and bike[0] == 'protected' and (one and side == (1 if flow > 0 else -1)); step = 2.7 if float_ else 0.
                for i, j in pieces(p, a, b, .35):
                    u, v = P(i, off), P(j, off); toward = flow if one else -side; runs.append((*u, float(np.arctan2(*(v - u)[::-1])), float(np.hypot(*(v - u))), (PARK if room and not r['bus'] else 0) | LAMPS | (4 if side > 0 else 0) | (8 if toward > 0 else 0) | (16 if step else 0), int(i == a) | int(j == b) << 1))
    return ci, cj, marks, runs, things


def setup(work):
    global road, median, plaza, seg, info, cross, crossing, stops, degree, signal
    tree = lambda g: (g, shapely.STRtree(g)); get = lambda n: pickle.load(open(f'{work}/{n}.pkl', 'rb'))
    road, median, plaza = (tree(shapely.from_wkb(get(n)[0])) for n in ('road', 'median', 'plaza')); g, q = get('line'); g = shapely.line_merge(shapely.from_wkb(g)); q = np.array(q, object)
    keep = np.array([r.get('rw_type') in ('1', '2', '3', '9') and r.get('trafdir') in ('TW', 'FT', 'TF') and r.get('status') == '2' and str(r.get('from_level_code')) == '13' == str(r.get('to_level_code')) for r in q]) & (shapely.get_type_id(g) == 1); g, q = g[keep], q[keep]; seg = tree(g)
    number = lambda v: int(v) if v not in (None, '') else 0; info = [dict(type=r['rw_type'], dir=r['trafdir'], lanes=number(r.get('number_travel_lanes')), park=number(r.get('number_park_lanes')), boro=r['boroughcode'], bike=None, bus=0) for r in q]
    mid = shapely.line_interpolate_point(g, .5, normalized=True); way = lambda l: (lambda c: np.arctan2(*(c[-1] - c[0])[::-1]))(shapely.get_coordinates(l))
    def along(lines, put):   # each record belongs to the streets whose middle it runs over
        near = shapely.STRtree(mid)
        for l, v in lines:
            for k in near.query(l.buffer(5), predicate='intersects'):
                if abs(np.sin(way(g[k]) - way(l))) < .3: put(info[k], v, np.cos(way(g[k]) - way(l)) > 0)
    b, r = get('bikes'); lines = []
    for l, v in zip(shapely.from_wkb(b), r):
        if v['status'] != 'Current' or v['onoffst'] != 'ON': continue
        f = {v.get('ft_facilit'), v.get('tf_facilit')}; kind = 'protected' if 'Protected' in f else 'buffered' if any('Buffered' in (x or '') for x in f) else 'plain' if 'Conventional' in f or 'Curbside' in f else 'shared' if 'Shared' in f else None
        if kind: lines.append((l, (kind, 'two' if kind == 'protected' and v['bikedir'] == '2' else 'one')))
    def bike(i, v, same):
        if i['dir'] == 'TW' and v[1] == 'two' and v[0] != 'protected': v = (v[0], 'one')
        i['bike'] = v
    along(lines, bike); f = json.load(open(f'{work}/raw/bus.geojson'))['features']; M = lambda a: np.c_[(a[:, 0] + 73.95) * 84478, (a[:, 1] - 40.73) * 111049]
    along([(shapely.transform(shapely.from_geojson(json.dumps(x['geometry'])), M), 1) for x in f if x['geometry'] and 'Curbside' in (x['properties'].get('lane_type') or '') + 'Curbside'], lambda i, v, s: i.update(bus=1))
    rows = get('infra2'); points = lambda c: [(shapely.transform(shapely.from_wkb(x['geometry']), M), dict(x['source_tags'] or [])) for x in rows if x['class'] == c]; found = []
    for q_, t in points('crossing'):
        m = t.get('crossing:markings', ''); kind = 'none' if m == 'no' or t.get('crossing') in ('unmarked', 'informal') and not m else 'ladder' if 'ladder' in m else 'lines' if m in ('lines', 'dashes') else 'zebra' if m or t.get('crossing') in ('traffic_signals', 'marked', 'zebra', 'uncontrolled') else 'none'; found.append((q_, kind))
    cross = tree(np.array([v[0] for v in found], object)); crossing = [v[1] for v in found]; stops = tree(np.array([v[0] for v in points('stop')], object)); lit = shapely.STRtree(np.array([v[0] for v in points('traffic_signals')], object))
    degree = collections.Counter(); ends = np.array([shapely.get_coordinates(l)[[0, -1]] for l in g]).round().astype(int)
    for e in ends: degree[tuple(e[0])] += 1; degree[tuple(e[1])] += 1
    nodes = list(degree); near = lit.query_nearest(shapely.points(np.array(nodes, float)), max_distance=22, all_matches=False); signal = {nodes[i]: True for i in near[0]}


if __name__ == '__main__':
    work = sys.argv[1]; only = [tuple(map(int, a.split('_'))) for a in sys.argv[2:]]; g = shapely.from_wkb(pickle.load(open(f'{work}/road.pkl', 'rb'))[0]); b = shapely.bounds(g); cells = sorted({(int(x // CELL), int(y // CELL)) for x, y in zip((b[:, 0] + b[:, 2]) / 2, (b[:, 1] + b[:, 3]) / 2)}); cells = only or cells
    with ProcessPoolExecutor(3, initializer=setup, initargs=(work,)) as pool: out = {(i, j): (m, r, t) for i, j, m, r, t in pool.map(cell, [(i, j, work) for i, j in cells])}
    pickle.dump(out, open(f'{work}/lines{"_some" if only else ""}.pkl', 'wb')); print(len(out), 'squares,', *(f'{sum(len(v[k]) for v in out.values())} {n}' for k, n in enumerate(('marks', 'curb runs', 'signals')))); print(collections.Counter(m[0] for v in out.values() for m in v[0]))
