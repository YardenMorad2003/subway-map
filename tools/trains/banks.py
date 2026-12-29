#!/usr/bin/env python3
"""Railways on banks. The line data knows only viaducts: the Q lay flat in the streets of Brooklyn where it really runs four metres above them between two walls, and the Long Island Rail Road's banks stood on columns.

usage: python3 tools/trains/banks.py WORK site/data      (needs shapely; after portals.py, and again when tools/build_network.py or tools/build_rail.py has written a file anew; files with banks stay as they are)

Where the tracks lie on a bank says the city's map of all railways ("Railroad Line", NYC Open Data anc7-97cy, code 2420, free to use). How high a bank is that lay flat on our map says the federal model of the bare ground (3DEP, U.S. Geological Survey,
public domain): the height of the track less that of the ground 30 and 45 m to both sides. Lines that were raised already keep their height. Outside the city that model alone says where a raised line stands on a bank: where its ground lies 2 m or more above that beside it, because bridges and viaducts are taken out of it. Made up: our streets do not dip under a railway, so the line lies at least 5 m above one that passes below;
ramps of 3 % at the ends of a bank; how wide the gap for a street is.

Writes `bank` into network.json and rail.json: corners of the lines. Between two of them that follow each other the line stands on a bank with walls, elsewhere on a bridge.
"""
import concurrent.futures as cf
import heapq
import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request
from collections import defaultdict
from statistics import median

import shapely
from shapely.geometry import shape

WORK, SITE = sys.argv[1:3]; KX, KY = 84478, 111049; LINES = 'https://data.cityofnewyork.us/resource/anc7-97cy.geojson?$limit=50000'; GROUND = 'https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/getSamples'
BANK = '2420'; CUT = '2440'; YARDS = [(800, 1600, 2200, 2200)]   # the tracks to both sides lie flat there, so that one of them can't be raised
HALF = [11, 9.5, 8, 8]; CLEAR = 5; REACH = 9   # metres: half a street with its sidewalks by kind, rails above a street, how far the city's line may be from ours
os.makedirs(WORK, exist_ok=True); file = f'{WORK}/lines.geojson'
if not os.path.exists(file): urllib.request.urlretrieve(LINES, file)
F = json.load(open(file))['features']; G = [shapely.transform(shape(f['geometry']), lambda c: (c - (-73.95, 40.73)) * (KX, KY)) for f in F]; CODE = [f['properties']['feat_code'] for f in F]; T = shapely.STRtree(G)
S = []; W = []
for k, ways in json.load(open(f'{SITE}/streets.json')).items():
    i, j = map(int, k.split('_'))
    for kind, _, *v in ways:
        x, y = i * 2000, j * 2000; p = []
        for q in range(0, len(v), 2): x += v[q] / 10; y += v[q + 1] / 10; p.append((x, y))
        if len(p) > 1: S.append(shapely.LineString(p)); W.append(HALF[min(kind, 3)])
ST = shapely.STRtree(S)


def codes(P):
    near, away = T.query_nearest(shapely.points(P), max_distance=REACH, return_distance=False, all_matches=False), None; out = [None] * len(P)
    for i, j in near.T: out[i] = CODE[j]
    return out


def ground(P):
    """Heights of the bare ground, kept in WORK."""
    file = f'{WORK}/ground.json'; have = json.load(open(file)) if os.path.exists(file) else {}; key = lambda p: f'{p[0]:.0f} {p[1]:.0f}'; want = list({key(p): p for p in P if key(p) not in have}.values())

    def part(p):
        g = {'points': [[x / KX - 73.95, y / KY + 40.73] for x, y in p], 'spatialReference': {'wkid': 4326}}
        d = urllib.parse.urlencode({'geometry': json.dumps(g), 'geometryType': 'esriGeometryMultipoint', 'returnFirstValueOnly': 'true', 'interpolation': 'RSP_BilinearInterpolation', 'f': 'json'}).encode()
        for turn in range(9):
            try: return [(key(p[s['locationId']]), float(s['value'])) for s in json.load(urllib.request.urlopen(GROUND, d, timeout=60))['samples'] if s['value'] not in ('NoData', '')]
            except Exception as e: err = e; time.sleep(2 + turn * 3)
        raise err
    with cf.ThreadPoolExecutor(6) as ex:
        for n, r in enumerate(ex.map(part, [want[i:i + 400] for i in range(0, len(want), 400)])):
            have.update(r)
            if n % 10 == 9 or n * 400 + 400 >= len(want): json.dump(have, open(file, 'w'))
    return [have.get(key(p)) for p in P]


def corners(ids, s, places):
    """Puts corners into all lines at these places along this one, unless there is one within 15 m."""
    for d in places:
        k = next((k for k in range(1, len(s)) if s[k] >= d), None)
        if k is None or min(d - s[k - 1], s[k] - d) <= 15: continue
        a, b = ids[k - 1:k + 1]; t = (d - s[k - 1]) / (s[k] - s[k - 1]); new = len(N) // 3; N.extend(round(N[a * 3 + c] + (N[b * 3 + c] - N[a * 3 + c]) * t) for c in range(3))
        for w in lines:
            for m in range(len(w) - 1, 0, -1):
                if (w[m - 1], w[m]) in ((a, b), (b, a)): w.insert(m, new)
        s.insert(k, d)


def crossings(a, b):
    """Streets under the way from a to b: [metres from a, half of the gap]."""
    way = shapely.LineString([a, b]); L = way.length; out = []
    for j in ST.query(way, predicate='intersects'):
        x = way.intersection(S[j]); c = list(S[j].coords)
        for p in getattr(x, 'geoms', [x]):
            if p.geom_type != 'Point': continue
            u = S[j].project(p); q, r = S[j].interpolate(max(0, u - 3)), S[j].interpolate(u + 3); sin = abs((b[0] - a[0]) * (r.y - q.y) - (b[1] - a[1]) * (r.x - q.x)) / L / (math.hypot(r.x - q.x, r.y - q.y) or 1)
            out.append((math.dist(a, (p.x, p.y)), min(26, W[j] / max(.3, sin))))
    return out


for name in ('network', 'rail'):
    net = json.load(open(f'{SITE}/{name}.json')); N = net['nodes']
    if 'bank' in net: print(f'{name}.json has its banks'); continue
    spot = lambda i: (N[i * 3] / 10, N[i * 3 + 1] / 10); lines = [t[2] for t in net['tracks']] + [s[1] for s in net['shapes']]; count = len(N) // 3
    inside = lambda p: -26000 < p[0] < 22000 and -26000 < p[1] < 21000
    # 1. raise what lies flat on a bank
    want = {}; plan = []
    for _, routes, ids in net['tracks']:
        s = [0]
        for a, b in zip(ids, ids[1:]): s.append(s[-1] + math.dist(spot(a), spot(b)))
        P = []; at = []; k = 0
        for d in range(0, int(s[-1]) + 1, 20):
            while k < len(ids) - 2 and s[k + 1] <= d: k += 1
            a, b = spot(ids[k]), spot(ids[k + 1]); L = s[k + 1] - s[k] or 1; t = (d - s[k]) / L; p = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            if inside(p) and N[ids[k] * 3 + 2] * (1 - t) + N[ids[k + 1] * 3 + 2] * t < 25: P.append(p); at.append((d, -(b[1] - a[1]) / L, (b[0] - a[0]) / L))
        if len(P) < 8: continue
        c = codes(P); on = [i for i, v in enumerate(c) if v]
        if sum(c[i] == BANK for i in on) >= 6: plan.append((routes, ids, P, at, c, on, [(P[i][0] + at[i][1] * d, P[i][1] + at[i][2] * d) for i in on for d in (-45, -30, 0, 30, 45)]))
    ground([p for v in plan for p in v[-1]])   # all at once, because every question takes ten seconds
    for routes, ids, P, at, c, on, spots in plan:
        g = ground(spots); m = {}; s = [0]
        for a, b in zip(ids, ids[1:]): s.append(s[-1] + math.dist(spot(a), spot(b)))
        for n, i in enumerate(on):
            v = g[n * 5:n * 5 + 5]
            if None not in v and c[i] != CUT: m[at[i][0]] = v[2] - median(v[:2] + v[3:])
        soft = {d: median([m[e] for e in range(d - 60, d + 61, 20) if e in m]) for d in m}; runs = []
        for d in sorted(soft):
            if soft[d] < 1.5: continue
            if runs and d - runs[-1][-1] <= 60: runs[-1].append(d)
            else: runs.append([d])
        for run in runs:
            x, y = P[[a[0] for a in at].index(run[len(run) // 2])]
            if run[-1] - run[0] < 200 or median(soft[d] for d in run) < 3 or any(a < x < c and b < y < d for a, b, c, d in YARDS): continue
            cross = [s[k] + d for k, (a, b) in enumerate(zip(ids, ids[1:])) if a != b and run[0] - 60 < s[k + 1] and s[k] < run[-1] + 60 for d, _ in crossings(spot(a), spot(b))]; top = 0
            corners(ids, s, range(run[0], run[-1] + 50, 50))
            for i, d in zip(ids, s):
                if not run[0] - 30 <= d <= run[-1] + 30: continue
                near = [soft[e] for e in run if abs(e - d) <= 50]
                if near: want[i] = max(want.get(i, 0), sum(near) / len(near), *(CLEAR - .012 * abs(d - e) for e in cross)); top = max(top, want[i])
            print(f'{name} {routes[:20]}: {run[-1] - run[0]} m near {x:.0f},{y:.0f}, measured {median(soft[d] for d in run):.1f} m, now up to {top:.1f} m, {len(cross)} streets')
    near = defaultdict(dict)
    for ids in [t[2] for t in net['tracks']]:
        for a, b in zip(ids, ids[1:]):
            if a != b: near[a][b] = near[b][a] = math.dist(spot(a), spot(b))
    was = {i: N[i * 3 + 2] / 10 for i in near}; best = dict(want); heap = [(-z, i) for i, z in want.items()]; heapq.heapify(heap)
    while heap:   # ramps down to the street; where the line goes on up to a viaduct, the old ramp begins at the bank
        z, i = heapq.heappop(heap); z = -z
        if z < best[i]: continue
        for j, l in near[i].items():
            if was[j] > .4:
                if was[i] > .4: continue
                path = [(i, j)]; seen = {i}
                while path:
                    a, b = path.pop(); seen.add(b)
                    for q in near[b]:
                        if q not in seen and was[q] > was[b]: path.append((b, q))
                    top = 9; best[b] = max(best.get(b, 0), was[b] + z * max(0, 1 - was[b] / top))
                continue
            if z - .03 * l > best.get(j, 0) + .01 and j not in want: best[j] = z - .03 * l; heapq.heappush(heap, (-best[j], j))
    for i, z in best.items(): z = round(max(z, was[i]) * 10); N[i * 3 + 2] = z if z >= 4 else 0
    for s in net['stations']:
        q = [i for i in best if math.dist((s[2] / 10, s[3] / 10), spot(i)) < 40]
        if q and s[4] < 5: h = N[min(q, key=lambda i: math.dist((s[2] / 10, s[3] / 10), spot(i))) * 3 + 2]; s[4] = h if h >= 4 else 0
    # 2. where raised lines stand on a bank
    segs = {}
    for ids in [t[2] for t in net['tracks']]:
        for a, b in zip(ids, ids[1:]):
            if a != b and max(N[a * 3 + 2], N[b * 3 + 2]) >= 4: segs.setdefault((min(a, b), max(a, b)), (a, b))
    P = []; own = []
    for k, (a, b) in segs.items():
        p, q = spot(a), spot(b); L = math.dist(p, q) or 1; n = max(1, round(L / 6)); u, v = (p[1] - q[1]) / L, (q[0] - p[0]) / L
        for t in range(n): P.append((p[0] + (q[0] - p[0]) * (t + .5) / n, p[1] + (q[1] - p[1]) * (t + .5) / n)); own.append((k, t // 6, u, v))
    solid = defaultdict(list); C = codes(P); ask = {}
    for (k, part, u, v), c, (x, y) in zip(own, C, P):   # outside the city only the ground tells: bridges are taken out of that model, banks are not
        if c is None and (k, part) not in ask: ask[k, part] = [(x + u * d, y + v * d) for d in (-45, -30, 0, 30, 45)]
    g = ground([p for v in ask.values() for p in v]); high = {}
    for i, w in enumerate(ask):
        v = g[i * 5:i * 5 + 5]; high[w] = None not in v and v[2] - median(v[:2] + v[3:]) >= 2
    for (k, part, *_), c in zip(own, C): solid[k].append(high[k, part] if c is None else c == BANK or c not in ('2410', '2430') and k[0] in best and k[1] in best)
    rough = defaultdict(list)
    for (k, *_), c in zip(own, C): rough[k].append(c is None)
    for ids in [t[2] for t in net['tracks']]:   # outside the city: what most of the 200 m around a place are, so that not every ditch and every rough spot makes a bridge
        run = [(k, i) for k in ((min(a, b), max(a, b)) for a, b in zip(ids, ids[1:])) if k in solid for i in (range(len(solid[k])) if ids.index(k[0]) < ids.index(k[1]) else reversed(range(len(solid[k]))))]
        v = [solid[k][i] for k, i in run]; sums = [0]
        for x in v: sums.append(sums[-1] + x)
        for n, (k, i) in enumerate(run):
            if rough[k][i]: a, b = max(0, n - 17), min(len(v), n + 18); solid[k][i] = 2 * (sums[b] - sums[a]) > b - a
    bank = set(); bare = set(); cuts = {}
    for k, on in solid.items():
        a, b = k; p, q = spot(a), spot(b); L = math.dist(p, q); n = len(on); gaps = crossings(p, q) if any(on) else []
        ways = [(i, on[i] and not any(abs((i + .5) / n * L - d) < g for d, g in gaps)) for i in range(n)]; cuts[k] = [w for _, w in ways]
    # a street close to a corner reaches into the next piece, too
    for ids in [t[2] for t in net['tracks']]:
        s = 0; mark = []; hole = []
        for a, b in zip(ids, ids[1:]):
            k = (min(a, b), max(a, b)); L = math.dist(spot(a), spot(b))
            if k in cuts:
                n = len(cuts[k]); mark += [(s + ((i if a == k[0] else n - 1 - i) + .5) / n * L, k, i) for i in range(n)]
                hole += [(s + (d if a == k[0] else L - d), g) for d, g in (crossings(spot(k[0]), spot(k[1])) if any(solid[k]) else [])]
            s += L
        hole.sort(); mark.sort(); h = 0
        for d, k, i in mark:
            if any(abs(d - e) < g for e, g in hole if abs(e - d) < 30): cuts[k][i] = False
    moved = {}
    for (a, b), on in cuts.items():   # corners where a bank begins and ends, and one in the middle of a bridge between two of them
        n = len(on); p, q, za, zb = spot(a), spot(b), N[a * 3 + 2], N[b * 3 + 2]; L = math.dist(p, q); new = []
        if all(on): bank |= {a, b}; continue
        if not any(on): bare |= {(a, b)}; continue
        put = lambda t, good: (N.extend((round((p[0] + (q[0] - p[0]) * t) * 10), round((p[1] + (q[1] - p[1]) * t) * 10), round(za + (zb - za) * t))), new.append(len(N) // 3 - 1), good and bank.add(new[-1]))
        edges = [0] + [i for i in range(1, n) if on[i] != on[i - 1]] + [n]
        for i, j in zip(edges, edges[1:]):
            if i: put(i / n, True)
            if not on[i]: put((i + j) / 2 / n, False)
            else: bank |= ({a} if i == 0 else set()) | ({b} if j == n else set())
        moved[a, b] = new
    for a, b in bare:   # a bridge from corner to corner
        if a in bank and b in bank: p, q = spot(a), spot(b); N.extend((round((p[0] + q[0]) * 5), round((p[1] + q[1]) * 5), round((N[a * 3 + 2] + N[b * 3 + 2]) / 2))); moved[a, b] = [len(N) // 3 - 1]
    for ids in [t[2] for t in net['tracks']]:   # the trains' ways don't need them, because these corners lie on straight lines
        out = [ids[0]]
        for a, b in zip(ids, ids[1:]): out += (moved.get((a, b)) or moved.get((b, a), [])[::-1]) + [b]
        ids[:] = out
    net['bank'] = sorted(bank)
    long = lambda good: sum(math.dist(spot(a), spot(b)) for a, b in {(min(a, b), max(a, b)) for t in net['tracks'] for a, b in zip(t[2], t[2][1:])} if (a in bank and b in bank) == good and max(N[a * 3 + 2], N[b * 3 + 2]) >= 4) / 1000
    json.dump(net, open(f'{SITE}/{name}.json', 'w'), separators=(',', ':'), ensure_ascii=False); print(f'{name}: {long(True):.1f} km of raised line on banks, {long(False):.1f} km on viaducts and bridges, {len(N) // 3 - count} new corners')
