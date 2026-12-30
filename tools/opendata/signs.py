#!/usr/bin/env python3
"""Billboards and highway sign gantries from the city's outlines of them, as rows that the page can hang up: site/data/y/signs.json, read by site/js/city-signs.js and highway-things.js.

usage: python3 tools/opendata/signs.py WORK site/data      (after check.py; needs numpy, shapely; half a minute)

Known: where each stands, how long it is, which way it runs, how many faces it has (an outline is a strip about a metre wide, two of them in a V or three in a triangle), and what roof it stands on.
By rule (looked up on 40 of them in the city's photo of 2024): one on a roof looks towards the nearest street, its struts are behind it; one on the ground shows both sides; a strip under half a metre wide at the edge of a roof hangs on the wall;
up to 6.5 m on the ground it is the sign of a shop, a filling station or a parking lot on posts; one across a highway that the city lists as a billboard is an arm with signs.
Made up: heights and how high they stand, from the usual sizes (11 by 5, 22 by 10, 48 by 14 feet), which of the large ones by a highway change their picture, and all that they show (screens.js: things that do not exist).

boards:   [x, y, x, y in dm (the first end on the left of someone looking at it), foot, height in dm, kind, how it stands, the roof under it in dm]
          kind 0 changes its picture, 2 is printed, 3 is the sign of a shop; it stands 0 on a wall, 1 on a roof with struts, 2 on one thick pole, 3 on two posts; 10 more: the back shows a picture too
gantries: [x, y, x, y, height of the road in dm, 0 posts at both ends or 1 at the first or 2 at the second, then for each road under it: how far along in dm, its width in dm, its lanes (less than 0: its traffic comes from the left of the line from the first end to the second)]
tiles:    the 500 m tiles where the city's list counts, so that no made-up gantry stands there: rows [y, x, how many ...]"""
import base64, json, math, os, pickle, sys, zlib

import numpy as np, shapely

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lawns')); from read import streets  # noqa: E402
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'bridges')); from dips import read  # noqa: E402

lot = lambda x, y, k: (math.sin(x * 12.9898 + y * 78.233 + k * 37.719) * 43758.5453) % 1


def faces(p):
    """The long sides of an outline that look outwards, longest first: ends so that the first is on the left of who looks at it."""
    q = shapely.geometry.polygon.orient(shapely.simplify(shapely.Polygon(p.exterior), .3)); c = shapely.get_coordinates(q); hull = q.convex_hull.exterior; out = []
    for a, b in sorted(zip(c[:-1], c[1:]), key=lambda e: -np.hypot(*(e[1] - e[0]))):
        l = np.hypot(*(b - a)); m = (a + b) / 2; d = (b - a) / l
        if l < 1.6 or out and l < .45 * out[0][2] or hull.distance(shapely.Point(m)) > .4: continue
        if any(abs(d @ e) > .96 and abs(e[0] * (m - (A + B) / 2)[1] - e[1] * (m - (A + B) / 2)[0]) < 2 for A, B, _, e in out): continue
        out.append((a, b, l, d))
    if len(out) > 3: out = out[:3]
    if len(out) == 3 and out[2][2] < .8 * out[0][2]:   # the open back of two that meet in a point
        pair = min(((0, 1), (0, 2), (1, 2)), key=lambda k: abs(out[k[0]][2] - out[k[1]][2])); out = [out[k] for k in pair]
    return [(a, b, l) for a, b, l, _ in out]


def axis(p):
    """The two ends of a strip."""
    a, b, c, d = shapely.get_coordinates(shapely.minimum_rotated_rectangle(p))[:4]; return ((a + d) / 2, (b + c) / 2) if np.hypot(*(b - a)) > np.hypot(*(c - b)) else ((a + b) / 2, (c + d) / 2)


def raised(site):
    """The lanes of raised roads: [places x, y, height], width, which way (0: both), how many."""
    out = []
    for f in ('bridges', 'raised'):
        for k, v in json.load(open(f'{site}/{f}.json'))['tiles'].items():
            o = np.array([int(q) for q in k.split('_')] + [0]) * 1000
            for h, l in read(zlib.decompress(base64.b64decode(v), -15))[1]:
                if len(l) > 1: out.append((np.array(l, float)[:, :3] / 10 + o, h[1] / 10, (h[2] + 1) // 2 * 2 - 1 if h[2] else 0, h[0]))
    for n, wide, *v in json.load(open(f'{site}/junctions.json'))['ways']: out.append((np.cumsum(np.array(v).reshape(-1, 3), 0) / 10, wide / 10, 1, max(n, 1)))
    return out


def main(work, site):
    D = pickle.load(open(f'{work}/checked.pkl', 'rb')); rows = []; gantries = []; why = {}
    def skip(k): why[k] = why.get(k, 0) + 1
    raw = pickle.load(open(f'{work}/houses.pkl', 'rb')); n = np.array([len(p) for p, _ in raw]); g = shapely.polygons(shapely.linearrings(np.concatenate([p for p, _ in raw]), indices=np.repeat(np.arange(len(n)), n))); high = np.array([z for _, z in raw]); ok = (high > 2.2) & shapely.is_valid(g); g = g[ok]; high = high[ok]; houses = shapely.STRtree(g)
    s = streets(site); kinds = np.array(s.p.tolist()); roads = s.g[kinds == 0]; road = shapely.STRtree(roads)
    lanes = []; size_of = []
    for k, v in json.load(open(f'{site}/highways.json')).items():
        o = np.array([int(q) for q in k.split('_')]) * 2000
        for r in v:
            p = np.cumsum(np.array(r[2:], float).reshape(-1, 2), 0) / 10 + o
            if len(p) > 1: lanes.append(shapely.LineString(p)); size_of.append((r[0], r[1] / 10))
    way = shapely.STRtree(lanes); fast = lambda p, d: len(way.query(p, 'dwithin', distance=d)) > 0
    places = json.load(open(f'{site}/squares.json')); had = [((r[0] + r[2]) / 2, (r[1] + r[3]) / 2) for r in places['boards'] + places['screens']]; had = shapely.STRtree(shapely.points(np.array(had)))
    to_road = lambda p: road.query_nearest(p, return_distance=True, all_matches=False)[1][0]
    for p, f in D['billboards']:
        c = p.centroid; x, y = c.x, c.y; F = faces(p)
        if not F: skip('too small'); continue
        w = F[0][2]
        if f['road'] > .5 or f['roof'] is None and fast(c, 14) and w < 14 and f['road'] > .15:
            if w > 3: gantries.append(axis(p)); skip('gantry')
            else: skip('small sign on a highway')
            continue
        if f['roof'] is None and w < 3 and fast(c, 25): skip('small sign on a highway'); continue
        if math.hypot(x + 2990, y - 3100) < 330: skip('Times Square'); continue
        if len(had.query(c, 'dwithin', distance=14)): skip('there already'); continue
        L = lambda k: lot(round(x), round(y), k); thin = p.area / w < .5; roof = f['roof']; near = [z for z in f['near'] if z < 40]; stand = back = 0
        size = lambda w: (min(5.5, .30 * w) if w > 15 else 4.3 if w > 8.5 else 3.05 if w > 5.2 else max(1.2, w * (.45 + .25 * L(1))))
        if roof is not None and (thin or (h := houses.query(c, 'intersects')).size and (d := shapely.boundary(g[h[high[h].argmax()]]).distance(c)) < .6 and w < 9):   # on the wall
            H = min(size(w), max(1., roof - 3.4)); foot = max(3, roof - .8 - H); F = F[:1]; kind = 3 if w < 4.5 else 2; stand = 0; out = 'wall'
        elif roof is not None: H = size(w); foot = roof + (.6 if w < 5 else 1.4 + 1.6 * L(2)); stand = 1; kind = 3 if w < 4.5 else 2; out = 'roof'
        elif w > 6.5:
            big = max([z for z in near if z < 14], default=0); H = size(w); foot = max(big + .8, 9 + 4 * L(2) if fast(c, 70) and w > 8.5 else 4.2 + 2 * L(2)); stand = 2 if w > 8.5 else 3; kind = 2; back = 10; out = 'pole'
        else: H = min(w * (.55 + .75 * L(1)), 4.2); top = max(4.4 + 2.8 * L(2), H + 1.2); foot = top - H; stand = 3 if w > 2.6 and L(3) < .7 else 2; kind = 3; back = 10; out = 'post'
        if kind == 2 and w > 10 and roof is None and L(4) < .3 or kind == 2 and w > 12 and L(4) < .08: kind = 0
        if len(F) == 1 and stand != 0 and (roof is not None or stand == 0):   # towards the street
            a, b, l = F[0]; m = (a + b) / 2; nrm = np.array([b[1] - a[1], a[0] - b[0]]) / l; one, two = to_road(shapely.Point(m + nrm * 4)), to_road(shapely.Point(m - nrm * 5))
            if two < one: d = -nrm * min(1.2, p.area / w); F = [(b + d, a + d, l)]
        elif stand == 0:   # away from the wall it hangs on
            a, b, l = F[0]; m = (a + b) / 2; nrm = np.array([b[1] - a[1], a[0] - b[0]]) / l; over = lambda q: any(high[k] > foot for k in houses.query(shapely.Point(q), 'intersects'))
            if over(m + nrm * 1.2):
                if over(m - nrm * 1.8): skip('no open side'); continue
                nrm = -nrm; a, b = b, a
            step = next((t for t in np.arange(0, 2.2, .1) if not over(m + nrm * t)), 0); a = a + nrm * (step + .22); b = b + nrm * (step + .22); F = [(a, b, l)]
        if len(F) > 1: back = 0
        for a, b, l in F:
            if stand and any(high[k] > foot + .5 for k in houses.query(shapely.LineString([a, b]), 'intersects')): skip('a face inside a house'); continue
            # c.c.w. outline: seen from outside, its corners run from left to right
            rows.append([*(round(v * 10) for v in (*a, *b)), round(foot * 10), round((H if l > .6 * w else min(H, size(l))) * 10), kind, stand + back, round((roof or 0) * 10)]); skip(out)
    for p, f in D['highway-sign-gantries']: gantries.append(axis(p))
    ways = [(np.c_[shapely.get_coordinates(l), np.zeros(len(shapely.get_coordinates(l)))], w, 1, n) for l, (n, w) in zip(lanes, size_of)] + raised(site); lines = shapely.linestrings(np.concatenate([p[:, :2] for p, *_ in ways]), indices=np.repeat(np.arange(len(ways)), [len(p) for p, *_ in ways])); tree = shapely.STRtree(lines)
    over = []; tell = dict(raised=0, ground=0, street=0, none=0)
    for a, b in gantries:
        L = np.hypot(*(b - a)); d = (b - a) / L; nrm = np.array([-d[1], d[0]]); seg = shapely.LineString([a, b]); hit = []
        for k in tree.query(seg, 'dwithin', distance=9):
            p, w, way, n = ways[k]; q = shapely.shortest_line(seg, lines[k]); q = shapely.get_coordinates(q); near = np.hypot(*(q[1] - q[0]))
            if near > w / 2 + .8: continue
            s = np.r_[0, np.cumsum(np.hypot(*np.diff(p[:, :2], axis=0).T))]; at = lines[k].project(shapely.Point(q[1])); one, two = (np.array(lines[k].interpolate(min(max(at + e, 0), s[-1])).coords[0]) for e in (-4, 4)); t = (two - one) / (np.hypot(*(two - one)) or 1)
            if abs(t @ nrm) < .7: continue
            hit.append((float(np.interp(at, s, p[:, 2])), float((q[1] - a) @ d), w, n, (1 if t @ nrm > 0 else -1) * (way or 1)))
        if hit:
            top = max(h[0] for h in hit); near = sorted((h[1:] for h in hit if h[0] > top - 2.5), key=lambda h: -h[1]); hit = []; z = top
            for h in near:
                if all(abs(h[0] - q[0]) > .35 * (h[1] + q[1]) for q in hit): hit.append(h)
            hit.sort(); tell['raised' if z > 1.5 else 'ground'] += 1
        else:
            on = [len(road.query(shapely.Point(e), 'intersects')) > 0 for e in (a, (a + b) / 2, b)]; z = 0.
            if on == [False] * 3 or L < 3.5: tell['none'] += 1; continue
            post = 1 if on[0] and not on[2] else 0; hit = [(L / 2, L, max(1, round(L / 3.6)), 1 if post == 0 else -1)]; tell['street'] += 1   # the post stands to the right of those who read it
        mid = np.mean([h[0] for h in hit]); how = 0 if L > 14 else 1 if mid > L / 2 else 2 if mid < L / 2 else 1
        over.append([*(round(float(v) * 10) for v in (*a, *b)), round(z * 10), how, *(round(v) for s, w, n, g in hit for v in (s * 10, w * 10, n * g))])
    print(tell)
    seen = set()
    for l in (D['swimming-pools'], D['parking-lots'], D['billboards'], D['highway-sign-gantries']):
        for p, _ in l:
            c = p.centroid
            for i in range(-1, 2):
                for j in range(-1, 2): seen.add((int((c.y + j * 450) // 500), int((c.x + i * 450) // 500)))
    tiles = []
    for j in sorted({j for j, _ in seen}):
        row = [j]; run = None
        for i in sorted(i for a, i in seen if a == j):
            if run is not None and i == run + row[-1]: row[-1] += 1
            else: row += [i, 1]; run = i
        tiles.append(row)
    v = dict(boards=rows, gantries=over, tiles=tiles); open(f'{site}/y/signs.json', 'w').write(json.dumps(v, separators=(',', ':'))); print(why, len(rows), 'boards', len(over), 'gantries', len(json.dumps(v)) // 1000, 'KB')


if __name__ == '__main__': main(*sys.argv[1:3])
