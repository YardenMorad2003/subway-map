#!/usr/bin/env python3
"""Railways in open cuts. The line data knows only "on the ground": the Sea Beach, Brighton and Franklin lines, the Staten Island Railway, Metro-North in the Bronx and the Long Island Rail Road lay on the streets and crossed them at
ground level, where they really run four to seven metres below them between two walls, with a bridge for every street.

usage: python3 tools/trains/cuts.py WORK site/data      (needs shapely; after banks.py, and again when tools/build_network.py or tools/build_rail.py has written a file anew; files with cuts stay as they are)

Where the tracks lie in a cut says the city's map of all railways ("Railroad Line", NYC Open Data anc7-97cy, code 2440, free to use). How deep and how wide a cut is says the federal model of the bare ground (3DEP, 1 m,
U.S. Geological Survey, public domain): 31 heights across the line every 20 m. From them: the level of the tracks, where the floor ends on both sides (`toe`), where the ground above begins (`top`) and how much higher it lies.
Made up: our streets do not rise over a railway, so a cut is at least 5.2 m deep wherever it is a cut at all (measured: 3.5 to 7 m); ramps of 4 % at its ends; how wide the bridge of a street is; and that the trains go on
below the ground behind a tunnel's mouth, for 130 m.

Writes into network.json and rail.json the heights of the corners in a cut (below zero, in tenths of a metre) and `cut`, the numbers of these corners; into cuts.json all that cuts.js needs to draw the cuts:
  runs: [half of the tracks' width, [x, y, depth, floor left, top left, floor right, top right, lid left, lid right, ...] every 20 m (tenths of a metre; left and right are metres from the line, 0: no wall on that side,
         because another cut lies there; lid: how far the ground beside the cut hides what lies below it), bridges [metres along, half of its width, how much it is skewed, ...], what the two ends are (0 ramp, 1 tunnel mouth)]
and into under.json the tunnel mouths at the ends of cuts.
"""
import concurrent.futures as cf
import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request
from statistics import median

import shapely
from shapely.geometry import shape

WORK, SITE = sys.argv[1:3]; KX, KY = 84478, 111049; LINES = 'https://data.cityofnewyork.us/resource/anc7-97cy.geojson?$limit=50000'; STREETS = 'https://data.cityofnewyork.us/resource/inkn-q76z.geojson'; GROUND = 'https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/getSamples'
CUT = '2440'; HALF = [11, 9.5, 8, 8]; REACH = 9; STEP = 20; ACROSS = list(range(-45, 46, 3))
DEEP = 5.2; LEAST = 2.5; MOST = 9; SLOPE = .04; LID = 250   # metres: a cut's least depth on the map, what counts as a cut in the measurements, the deepest, its ramps, how far the lid reaches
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
    near = T.query_nearest(shapely.points(P), max_distance=REACH, return_distance=False, all_matches=False); out = [None] * len(P)
    for i, j in near.T: out[i] = CODE[j]
    return out


def ground(P):
    """Heights of the bare ground, kept in WORK."""
    file = f'{WORK}/ground-cuts.json'; have = json.load(open(file)) if os.path.exists(file) else {}; key = lambda p: f'{p[0]:.1f} {p[1]:.1f}'; want = list({key(p): p for p in P if key(p) not in have}.values())

    def part(p):
        g = {'points': [[x / KX - 73.95, y / KY + 40.73] for x, y in p], 'spatialReference': {'wkid': 4326}}
        d = urllib.parse.urlencode({'geometry': json.dumps(g), 'geometryType': 'esriGeometryMultipoint', 'returnFirstValueOnly': 'true', 'interpolation': 'RSP_BilinearInterpolation', 'f': 'json'}).encode()
        for turn in range(9):
            try: return [(key(p[s['locationId']]), float(s['value'])) for s in json.load(urllib.request.urlopen(GROUND, d, timeout=90))['samples'] if s['value'] not in ('NoData', '')]
            except Exception as e: err = e; time.sleep(2 + turn * 3)
        raise err
    with cf.ThreadPoolExecutor(6) as ex:
        for n, r in enumerate(ex.map(part, [want[i:i + 400] for i in range(0, len(want), 400)])):
            have.update(r)
            if n % 10 == 9 or n * 400 + 400 >= len(want): json.dump(have, open(file, 'w'))
    return [have.get(key(p)) for p in P]


def city(way, a, b, key):
    """The city's streets that cross this part of a way (street centrelines, NYC Open Data inkn-q76z), kept in WORK: [line, half of its width with sidewalks]."""
    file = f'{WORK}/streets-{key}.json'
    if not os.path.exists(file):
        pts = [way.interpolate(d) for d in range(a, b + 1, 40)]; line = ', '.join(f'{p.x / KX - 73.95:.5f} {p.y / KY + 40.73:.5f}' for p in pts)
        url = STREETS + '?' + urllib.parse.urlencode({'$limit': 2000, '$select': 'the_geom,rw_type,streetwidth', '$where': f"intersects(the_geom, 'LINESTRING({line})')"})
        for turn in range(6):
            try: urllib.request.urlretrieve(url, file); break
            except Exception as e: err = e; time.sleep(3 + turn * 4)
        else: raise err
    out = []
    for f in json.load(open(file))['features']:
        if f['properties'].get('rw_type') not in ('1', '2', '3', '9', '13') or not f['geometry']: continue
        out.append((shapely.transform(shape(f['geometry']), lambda c: (c - (-73.95, 40.73)) * (KX, KY)), float(f['properties'].get('streetwidth') or 30) * .3048 / 2 + 3.6))
    return out


def crossings(way, more=()):
    """Streets over a way: [metres from its start, half of the bridge's width along the way, skew]."""
    out = []; lines = [(S[j], W[j]) for j in ST.query(way, predicate='intersects')] + list(more)
    for street, wide in lines:
        x = way.intersection(street)
        for p in getattr(x, 'geoms', [x]):
            if p.geom_type != 'Point': continue
            part = min(getattr(street, 'geoms', [street]), key=lambda g: g.distance(p))
            d = way.project(p); a, b = way.interpolate(max(0, d - 3)), way.interpolate(d + 3); u = part.project(p); q, r = part.interpolate(max(0, u - 3)), part.interpolate(u + 3)
            tx, ty = b.x - a.x, b.y - a.y; l = math.hypot(tx, ty) or 1; tx /= l; ty /= l; sx, sy = r.x - q.x, r.y - q.y; l = math.hypot(sx, sy) or 1; sx /= l; sy /= l
            sin = tx * sy - ty * sx; cos = tx * sx + ty * sy
            if abs(sin) < .35: continue   # a street that runs along the line is no bridge
            out.append((d, min(26, wide / abs(sin)), max(-2.4, min(2.4, cos / sin))))
    out.sort(); kept = []
    for v in out:   # two halves of one avenue make one bridge
        if kept and v[0] - v[1] <= kept[-1][0] + kept[-1][1] + 6: a = min(kept[-1][0] - kept[-1][1], v[0] - v[1]); b = max(kept[-1][0] + kept[-1][1], v[0] + v[1]); kept[-1] = ((a + b) / 2, (b - a) / 2, (kept[-1][2] + v[2]) / 2)
        else: kept.append(v)
    for i in range(len(kept) - 1):   # two bridges close together that cross at different angles would run into each other over the cut, and leave a wedge: both take the angle between
        (d, g, k), (e, h, m) = kept[i], kept[i + 1]
        if (e - h) - (d + g) - abs(m - k) * 28 < 2: kept[i] = (d, g, (k + m) / 2); kept[i + 1] = (e, h, (k + m) / 2)
    return kept


def shape_of(z, across, reach=33):
    """One cut across: the floor's height, and for each side where the floor ends, where the top begins and how high the top lies above the floor. None where there is no slope up within `reach` metres."""
    mid = [v for o, v in zip(across, z) if abs(o) <= 3 and v is not None]
    if len(mid) < 2: return None
    z0 = median(mid); out = [z0]
    for sign in (-1, 1):
        side = [(o * sign, v) for o, v in zip(across, z) if o * sign >= 0 and v is not None]; side.sort(); toe = None
        for (a, u), (b, v) in zip(side, side[1:]):
            if v > z0 + .7 and b <= reach: toe = a + (b - a) * max(0, min(1, (z0 + .7 - u) / (v - u or 1))); break
        if toe is None: out += [None, None, 0]; continue
        up = [(o, v) for o, v in side if o >= toe - 3]; top, rim = up[-1]
        for (a, u), (b, v) in zip(up, up[1:]):   # the top: where it stops rising
            if u >= z0 + 1.5 and v - u < .15 * (b - a): top, rim = a, u; break
            if b > toe + 16: top, rim = a, u; break
        out += [toe, max(top, toe + .3), rim - z0]
    return out


def sweep(D, slope, step):
    for order in (range(1, len(D)), range(len(D) - 2, -1, -1)):
        for i in order: j = i - 1 if order.start == 1 else i + 1; D[i] = max(D[i], D[j] - slope * step)


def profiles(way, P, on, across):
    """The places across the way to ask heights for, from the left to the right of every place that is on."""
    ask = []
    for q, p in enumerate(P):
        if not on[q]: continue
        a, b = way.interpolate(max(0, q * STEP - 2)), way.interpolate(min(way.length, q * STEP + 2)); l = math.hypot(b.x - a.x, b.y - a.y) or 1; nx, ny = -(b.y - a.y) / l, (b.x - a.x) / l   # left of the way
        ask += [(p[0] + nx * -o, p[1] + ny * -o) for o in across]
    return ask


def dig(way, P, on, prof, cross, cover=2):
    """How deep the way lies at each of its places, where the measurements call it a cut (ins), and which ends are tunnel mouths. `cover`: holes up to so many places long are closed; longer ones that are closed (roads under a deck) come back as bridges."""
    n = len(P); m = [min(p[3], p[6]) if p else 0 for p in prof]; soft = [median(m[max(0, q - 2):q + 3]) for q in range(n)]; D = [0.] * n; ins = [False] * n; a = None; decks = []
    for q in range(n + 1):
        deep = q < n and soft[q] >= LEAST
        if deep and a is None: a = q
        if not deep and a is not None:
            if (q - a) * STEP >= 120: ins[a:q] = [True] * (q - a)
            a = None
    last = None
    for q in range(n):
        if not ins[q]: continue
        if last is not None and 1 < q - last <= cover + 1 and all(on[last:q]):
            # A long hole is a deck (a park, a plaza or houses over the road) only where the ground in it lies well above the line between the floors before and after it. Elsewhere the sides are merely low there, or the road comes up: the cut ends and begins anew.
            z = [prof[e][0] - (prof[last][0] + (prof[q][0] - prof[last][0]) * (e - last) / (q - last)) for e in range(last + 1, q) if prof[e]] if prof[last] and prof[q] else []
            if q - last > 3 and (not z or median(z) < 3): last = q; continue
            ins[last:q] = [True] * (q - last)
            if q - last > 3: decks.append(((last + q) / 2 * STEP, (q - last) / 2 * STEP + 4, 0)); print(f'  a deck of {(q - last) * STEP} m near {P[(last + q) // 2][0]:.0f},{P[(last + q) // 2][1]:.0f}, ground {median(z):.1f} m above the floor')
        last = q
    if not any(ins): return None
    deep = [soft[q] if soft[q] >= LEAST else None for q in range(n)]
    for q in range(n):   # under a deck the measurements see the deck: as deep as before it
        if ins[q] and deep[q] is None: deep[q] = next((deep[e] for e in range(q - 1, -1, -1) if ins[e] and deep[e]), None) or next((soft[e] for e in range(q, n) if soft[e] >= LEAST), LEAST)
    for q in range(n):
        if ins[q]: D[q] = min(MOST, max(deep[q], min(DEEP, max(deep[q], LEAST) * 1.6)))
    ends = {}
    for q in range(n):
        if ins[q] and (q == 0 or not ins[q - 1]): ends[q] = -1
        if ins[q] and (q == n - 1 or not ins[q + 1]): ends[q] = ends.get(q, 0) or 1
    mouth = {}
    for q, way_ in ends.items():
        if soft[q] >= 3.3 and all(on[e] and m[e] < 1.2 for e in range(q + way_, q + way_ * 5, way_) if 0 <= e < n): mouth[q] = way_   # it does not grow shallow: it ends
    cross = sorted(list(cross) + decks)
    for turn in range(4):
        sweep(D, SLOPE, STEP); changed = False
        for d, gap, skew in cross:
            a, b = max(0, int((d - gap - 5) // STEP)), min(n - 1, int((d + gap + 5) // STEP) + 1); top = max(D[a:b + 1])
            if top < .3 or min(D[a:b + 1]) >= DEEP - .01: continue
            near = min((abs(q - (a + b) / 2) * STEP for q in range(n) if ins[q]), default=1e9)
            if top >= 4.4 or near < 70 + gap:
                for q in range(a, b + 1): D[q] = max(D[q], DEEP)
            else:
                for q in range(n): D[q] = min(D[q], max(0, .09 * (abs(q - (a + b) / 2) * STEP - gap - 8)))
            changed = True
        if not changed: break
    for q in range(n):
        if D[q] < .3: D[q] = 0
    return D, ins, mouth, cross, soft


def draw(name, routes, half, P, D, ins, mouth, prof, cross, soft, kind=0, more=None):
    """The parts with a floor below the ground become cuts to draw. A tunnel's mouth ends one; what runs there goes on below."""
    n = len(P); a = None; least = half + (1.4 if kind == 0 else 1.0)
    for q in range(n + 1):
        open_ = q < n and D[q] > 0 and not (ins[q] is False and any(0 < (q - e) * w <= 7 for e, w in mouth.items()))
        if open_ and a is None: a = q
        if not open_ and a is not None:
            if q - a >= 4:
                pts = []; lastp = None; good = lambda v: v and v[1] is not None and v[4] is not None
                for e in range(a, q):
                    p = prof[e] if good(prof[e]) and ins[e] else lastp
                    if p is None: p = next((prof[f] for f in range(e, q) if good(prof[f]) and ins[f]), None) or next((prof[f] for f in range(e, q) if good(prof[f])), [0, half + 2, half + 2.4, 5, half + 2, half + 2.4, 5])
                    lastp = p; steep = [p[k_ + 1] - p[k_] <= 6.5 for k_ in (1, 4)]; toe = [(p[k_] + p[k_ + 1]) / 2 - .2 if st else p[k_] for k_, st in zip((1, 4), steep)]   # steep enough to be a wall: the measurements can't tell 3 m from upright
                    pts.append([P[e][0], P[e][1], D[e], max(toe[0], least), 0, max(toe[1], least), 0, .4 if steep[0] else p[2] - p[1], .4 if steep[1] else p[5] - p[4]])
                for k_ in (3, 5, 7, 8):   # floors that do not jump; and a wall here and a slope there, by turns, would look torn
                    v = [p[k_] for p in pts]; v = [median(v[max(0, i - 2):i + 3]) for i in range(len(v))]
                    for p, x in zip(pts, v): p[k_] = x
                for p in pts: p[4] = p[3] + max(.35, min(p[7], 14) * min(1, p[2] / DEEP)); p[6] = p[5] + max(.35, min(p[8], 14) * min(1, p[2] / DEEP)); del p[7:]
                runs.append({'name': name, 'routes': routes, 'half': half, 'kind': kind, 'more': more, 'from': a, 'pts': pts, 'bridges': [(d - a * STEP, g_, k_) for d, g_, k_ in cross if a * STEP + 12 < d < (q - 1) * STEP - 12 and D[min(n - 1, round(d / STEP))] >= 4.3], 'ends': [1 if a in mouth and mouth[a] < 0 else 0, 1 if q - 1 in mouth and mouth[q - 1] > 0 else 0]})
                for e, w in ((a, -1), (q - 1, 1)):
                    if mouth.get(e) == w and kind == 0: mouths.append([round(P[e][0]), round(P[e][1])])
                print(f'{name} {routes[:22]:22} {(q - a) * STEP:5} m near {P[(a + q) // 2][0]:.0f},{P[(a + q) // 2][1]:.0f}  measured {median(soft[a:q]):.1f} m, drawn {max(D[a:q]):.1f}, {len(runs[-1]["bridges"])} bridges, ends {runs[-1]["ends"]}')
                if kind and median(soft[a:q]) < 3: runs.pop()   # a road that lies a little low is no cut: we would dig a trench where there is none
            a = None


inside = lambda p: -26000 < p[0] < 22000 and -26000 < p[1] < 21000
runs = []; mouths = []
for name in ('network', 'rail'):
    net = json.load(open(f'{SITE}/{name}.json')); N = net['nodes']
    for i in net.get('cut', []): N[i * 3 + 2] = 0   # run again: all cuts are measured anew
    for st in net['stations']:
        if st[4] < 0: st[4] = 0
    spot = lambda i: (N[i * 3] / 10, N[i * 3 + 1] / 10); lines = [t[2] for t in net['tracks']] + [s[1] for s in net['shapes']]; count = len(N) // 3
    plan = []
    for lanes, routes, ids in net['tracks']:
        if len({i for i in ids}) < 2: continue
        way = shapely.LineString([spot(i) for k, i in enumerate(ids) if not k or i != ids[k - 1]]); L = way.length; n = int(L // STEP) + 1
        if n < 8: continue
        P = [way.interpolate(k * STEP) for k in range(n)]; P = [(p.x, p.y) for p in P]; s = [0]
        for a, b in zip(ids, ids[1:]): s.append(s[-1] + math.dist(spot(a), spot(b)))
        flat = []; k = 0
        for q in range(n):
            while k < len(ids) - 2 and s[k + 1] <= q * STEP: k += 1
            flat.append(max(N[ids[k] * 3 + 2], N[ids[k + 1] * 3 + 2]) < 4 and inside(P[q]))
        c = codes(P); seed = [flat[q] and c[q] == CUT for q in range(n)]
        if sum(seed) < 5: continue
        on = [False] * n; last = None
        for q in range(n):   # bridges and stations between two parts of a cut have other codes
            if not seed[q]: continue
            if last is not None and q - last <= 7 and all(flat[last:q]): on[last:q] = [True] * (q - last)
            on[q] = True; last = q
        for q in [q for q in range(n) if on[q]]:
            for e in range(max(0, q - 5), min(n, q + 6)): on[e] = on[e] or flat[e]
        plan.append((lanes, routes, ids, way, P, on, s))
    ask = [p for lanes, routes, ids, way, P, on, s in plan for p in profiles(way, P, on, ACROSS)]
    print(f'{name}: {len(ask) // len(ACROSS)} places to measure'); g = ground(ask); at = 0; cut = set()
    for lanes, routes, ids, way, P, on, s in plan:
        n = len(P); half = 8.6 if lanes == 4 else 4.4; prof = [None] * n
        for q in range(n):
            if on[q]: prof[q] = shape_of(g[at:at + len(ACROSS)], ACROSS); at += len(ACROSS)
        span = [q * STEP for q in range(n) if on[q]]; got = dig(way, P, on, prof, crossings(way, city(way, span[0], span[-1], f'{name}-{ids[0]}-{ids[-1]}')))
        if not got: continue
        D, ins, mouth, cross, soft = got
        # the map's corners: one every 40 m, and their heights
        places = [q * STEP for q in range(n) if D[q] > 0 and q % 2 == 0]
        for d in places:
            k = next((k for k in range(1, len(s)) if s[k] >= d), None)
            if k is None or min(d - s[k - 1], s[k] - d) <= 12: continue
            a, b = ids[k - 1], ids[k]; t = (d - s[k - 1]) / (s[k] - s[k - 1]); new = len(N) // 3; N.extend(round(N[a * 3 + c_] + (N[b * 3 + c_] - N[a * 3 + c_]) * t) for c_ in range(3))
            for w in lines:
                for i in range(len(w) - 1, 0, -1):
                    if (w[i - 1], w[i]) in ((a, b), (b, a)): w.insert(i, new)
            ids.insert(k, new); s.insert(k, d)
        for i, d in zip(ids, s):
            q = d / STEP; a = min(n - 1, int(q)); b = min(n - 1, a + 1); z = D[a] + (D[b] - D[a]) * (q - a)
            if z >= .05 and N[i * 3 + 2] < 4: N[i * 3 + 2] = min(N[i * 3 + 2], -round(z * 10)); cut.add(i)
        draw(name, routes, half, P, D, ins, mouth, prof, cross, soft)
    for st in net['stations']:
        q = [i for i in cut if math.dist((st[2] / 10, st[3] / 10), spot(i)) < 45]
        if q and st[4] < 5: st[4] = N[min(q, key=lambda i: math.dist((st[2] / 10, st[3] / 10), spot(i))) * 3 + 2]
    net['cut'] = sorted(cut); json.dump(net, open(f'{SITE}/{name}.json', 'w'), separators=(',', ':'), ensure_ascii=False); print(f'{name}: {len(cut)} corners in cuts, {len(N) // 3 - count} new')

# Sunken highways: the carriageways of highways.json (tools/life/highways.mjs) that lie in a cut. No map says where: the ground does, first at three places across every 40 m, then as for the railways, 60 m to both sides.
ROAD = list(range(-60, 61, 3)); paths = []
for k, roads in json.load(open(f'{SITE}/highways.json')).items():
    i, j = map(int, k.split('_'))
    for lanes, wide, *v in roads:
        x = y = 0; p = []
        for q in range(0, len(v), 2): x += v[q]; y += v[q + 1]; p.append((i * 2000 + x / 10, j * 2000 + y / 10))
        if len(p) > 1 and inside(p[0]) and math.dist(p[0], p[-1]) > 1: paths.append((lanes, wide / 10, p))
lanes_of = [(shapely.LineString(p), wide, lanes) for lanes, wide, p in paths]; near_lanes = shapely.STRtree([l for l, *_ in lanes_of])
# highways.json breaks a carriageway at every square of 2 km and where a road crosses above: put the pieces together again
wide_ones = [v for v in paths if v[0] >= 2]; turn = lambda a, b: abs(math.atan2(a[0] * b[1] - a[1] * b[0], a[0] * b[0] + a[1] * b[1])); way_of = lambda a, b: (b[0] - a[0], b[1] - a[1])
starts = shapely.STRtree([shapely.Point(p[0]) for _, _, p in wide_ones]); after = {}; taken = set()
for k, (_, _, p) in enumerate(wide_ones):
    end = way_of(p[-2], p[-1]); best = None
    for j in starts.query(shapely.Point(p[-1]).buffer(260)):
        q = wide_ones[j][2]; gap = way_of(p[-1], q[0]); far = math.hypot(*gap)
        if j == k or j in taken or turn(end, way_of(q[0], q[1])) > .45 or (far > 2 and (turn(end, gap) > .2 or far * math.sin(turn(end, gap)) > 5)): continue
        if best is None or far < best[0]: best = (far, j)
    if best: after[k] = best[1]; taken.add(best[1])
chains = []
for k in range(len(wide_ones)):
    if k in taken: continue
    pts = []; wide = 0; seen = set()
    while k is not None and k not in seen: seen.add(k); pts += [q for q in wide_ones[k][2] if not pts or math.dist(q, pts[-1]) > .5]; wide = max(wide, wide_ones[k][1]); k = after.get(k)
    if len(pts) > 1: chains.append((wide, shapely.LineString(pts)))
plan = []; first = []
for wide, way in chains:
    n = int(way.length // STEP) + 1
    if n < 10: continue
    P = [way.interpolate(k * STEP) for k in range(n)]; P = [(p.x, p.y) for p in P]; plan.append((wide, way, P)); first += profiles(way, P, [q % 2 == 0 for q in range(n)], (-48, 0, 48))
print(f'highways: {len(plan)} carriageways, {sum(w.length for _, w, _ in plan) / 1000:.0f} km, {len(first) // 3} places to look at'); g = ground(first); at = 0; ask = []
for k, (wide, way, P) in enumerate(plan):
    n = len(P); low = [False] * n
    for q in range(0, n, 2): l, c, r = g[at:at + 3]; at += 3; low[q] = None not in (l, c, r) and min(l, r) - c >= 2.2
    for q in range(1, n - 1, 2): low[q] = low[q - 1] and low[q + 1]
    on = [False] * n; last = None
    for q in range(n):
        if not low[q]: continue
        if last is not None and q - last <= 14: on[last:q] = [True] * (q - last)
        on[q] = True; last = q
    for q in [q for q in range(n) if on[q]]:
        for e in range(max(0, q - 6), min(n, q + 7)): on[e] = True
    plan[k] = (wide, way, P, on); ask += profiles(way, P, on, ROAD)
print(f'highways: {len(ask) // len(ROAD)} places to measure'); g = ground(ask); at = 0
for k, (wide, way, P, on) in enumerate(plan):
    n = len(P); prof = [None] * n
    if not any(on): continue
    for q in range(n):
        if on[q]: prof[q] = shape_of(g[at:at + len(ROAD)], ROAD, 57); at += len(ROAD)
    span = [q * STEP for q in range(n) if on[q]]; got = dig(way, P, on, prof, crossings(way, city(way, span[0], span[-1], f'road-{round(P[0][0])}-{round(P[0][1])}-{n}')), 13)
    if got: draw('road', f'{wide:.0f} m wide', wide / 2, P, *got[:3], prof, *got[3:], kind=2)

# Cuts that lie in one another (two of our lines in one real cut): the later one keeps only what the earlier does not cover; side by side, each loses the wall between them, and no lid reaches over the other's opening.
def outline(pts, grow=0):
    left = []; right = []
    for i, p in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]; l = math.dist(a[:2], b[:2]) or 1; nx, ny = -(b[1] - a[1]) / l, (b[0] - a[0]) / l
        left.append((p[0] + nx * (p[4] + grow), p[1] + ny * (p[4] + grow))); right.append((p[0] - nx * (p[6] + grow), p[1] - ny * (p[6] + grow)))
    return shapely.Polygon(left + right[::-1]).buffer(0)

runs.sort(key=lambda r: -r['half'] * 1e6 - len(r['pts'])); done = []; out = []
for r in runs:
    have = shapely.union_all([o for i, o in done if out[i]['kind'] == r['kind']] or [shapely.Polygon()]); parts = [[]]
    for p in r['pts']:
        if have.contains(shapely.Point(p[:2])): parts.append([])
        else: parts[-1].append(p)
    first = r['pts'][0]; last = r['pts'][-1]
    for pts in parts:
        if len(pts) < 4 or max(p[2] for p in pts) < 4: continue   # too short, or only the ramp of a cut that another line has
        at0 = r['pts'].index(pts[0]) * STEP; o = outline(pts); done.append((len(out), o))
        out.append({**r, 'pts': pts, 'bridges': [(d - at0, g_, k_) for d, g_, k_ in r['bridges'] if 12 < d - at0 < (len(pts) - 1) * STEP - 12], 'ends': [r['ends'][0] if pts[0] is first else 2, r['ends'][1] if pts[-1] is last else 2]})   # 2: it runs into another cut
for k, r in enumerate(out):
    others = shapely.union_all([o for i, o in done if i != k]) if len(done) > 1 else shapely.Polygon(); pts = r['pts']; shapely.prepare(others)
    for i, p in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]; l = math.dist(a[:2], b[:2]) or 1; nx, ny = -(b[1] - a[1]) / l, (b[0] - a[0]) / l
        for side, (top, sign) in enumerate(((4, 1), (6, -1))):
            x, y = p[0] + nx * sign * p[top], p[1] + ny * sign * p[top]; lid = LID
            if others.contains(shapely.Point(x, y)): p[top] = 0; lid = 0
            else:
                hit = shapely.LineString([(x, y), (x + nx * sign * LID, y + ny * sign * LID)]).intersection(others)
                if not hit.is_empty: lid = max(0, hit.distance(shapely.Point(x, y)) - .4)
            p.append(lid)
packed = []
for r in out:
    v = []; pts = r['pts']; lanes = []
    for i, p in enumerate(pts):
        v += [round(p[0] * 10), round(p[1] * 10), round(p[2] * 10)] + [round(x * 10) for x in p[3:7]] + [round(x) for x in p[7:9]]
        if r['kind'] != 2: continue
        a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]; l = math.dist(a[:2], b[:2]) or 1; nx, ny = -(b[1] - a[1]) / l, (b[0] - a[0]) / l; across = shapely.LineString([(p[0] + nx * p[3], p[1] + ny * p[3]), (p[0] - nx * p[5], p[1] - ny * p[5])]); found = []
        for j in near_lanes.query(across, predicate='intersects'):   # the carriageways on this floor: metres to the left of the line, width, lanes
            x = across.intersection(lanes_of[j][0]); x = x if x.geom_type == 'Point' else x.centroid if not x.is_empty else None
            if x is not None: found.append(((x.x - p[0]) * nx + (x.y - p[1]) * ny, lanes_of[j][1], lanes_of[j][2]))
        found.sort(key=lambda f: abs(f[0])); two = found[:1] + [f for f in found[1:] if abs(f[0] - found[0][0]) > 4][:1]; two += [(0, 0, 0)] * (2 - len(two)); lanes += [round(two[0][0] * 10), round(two[0][1] * 10), two[0][2], round(two[1][0] * 10), round(two[1][1] * 10), two[1][2]]
    packed.append([r['half'], v, [round(x * 10) / 10 for b in r['bridges'] for x in b], r['ends']] + ([r['kind'], lanes] if r['kind'] else []))
json.dump({'runs': packed}, open(f'{SITE}/cuts.json', 'w'), separators=(',', ':')); km = sum(len(r['pts']) - 1 for r in out) * STEP / 1000
u = json.load(open(f'{SITE}/under.json')); u['mouths'] += [m for m in mouths if all(math.dist(m, o) > 60 for o in u['mouths'])]; json.dump(u, open(f'{SITE}/under.json', 'w'), separators=(',', ':'))
print(f'cuts.json: {len(out)} cuts, {km:.1f} km, of them {sum(len(r["pts"]) - 1 for r in out if r["kind"] == 2) * STEP / 1000:.1f} km of highways, {sum(len(r["bridges"]) for r in out)} bridges, {len(mouths)} tunnel mouths, {os.path.getsize(SITE + "/cuts.json")} bytes')
