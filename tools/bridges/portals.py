#!/usr/bin/env python3
"""Where the subway goes underground. The line data has only stations and bends, so a raised line came down over the whole way to the next station below ground, or even past it: the N, R and W crossed the East River on a viaduct a few metres above the water,
and the trains of the Manhattan Bridge ran above Canal Street and for 1.5 km through Downtown Brooklyn, up to 40 m high.

usage: python3 tools/bridges/portals.py site/data      (run it after tracks.py, and again after tools/build_network.py; running it twice changes nothing)

From the first place on, the line falls evenly until its portal, and from there to the last place it lies under the street. The portals are read off the city's aerial photo of 2024, to about 10 m;
that of the N, R and W is hidden beside the ramp of the Queensboro Bridge: to about 50 m. The tracks of the Manhattan and Williamsburg bridges lie under or between their roads, which hide them in the photo: they stay 4 to 5 m below the upper road, to about 50 m. In the F and G at 4th Avenue the hill comes to meet the track; our map is flat, so there the line has to fall.
"""
import json
import math
import sys

BRIDGE = 0
WAYS = [   # route, a corner that keeps its height, the portal, the first station underground, and how far the line stays level (else a station 90 m, or nothing if the portal is near, or all the way until a slope of 4 % is enough), BRIDGE for the end of a bridge with two tracks to a line
    ('N', (494, 2504), (258, 2640), (-1458, 3627)),       # Queensboro Plaza to the tunnel under 60th Street
    ('1', (-707, 9504), (-934, 9095), (-1192, 8631)),     # 125th Street, north side of 122nd Street
    ('1', (-707, 9504), (-436, 9990), (-311, 10218)),     # 125th Street, north side of 133rd Street
    ('1', (2066, 14495), (2023, 14430), (1739, 13906)),   # Dyckman Street, into the hill
    ('2', (2314, -7250), (2094, -6897), (1441, -6785)),   # Sutter Avenue, the park at Buffalo Avenue
    ('2', (3564, 9605), (2856, 9518), (2724, 9562)),      # Jackson Avenue, west side of Bergen Avenue
    ('4', (2042, 10882), (1943, 10478), (1913, 9814)),    # Yankee Stadium, south of 153rd Street
    ('6', (5383, 10719), (5326, 10370), (5022, 10100)),   # Whitlock Avenue, beside the Bruckner Expressway
    ('A', (7688, -5622), (7296, -5777), (7176, -5881)),   # 80th Street, north of Pitkin Avenue
    ('L', (3950, -5680), (3877, -5417), (3781, -5238)),   # Broadway Junction, east side of Bushwick Avenue
    ('F', (-3883, -6265), (-3901, -5678), (-3806, -5519)),   # Smith-9th Streets, north of 2nd Place
    ('F', (-3361, -6633), (-3175, -6738), (-2560, -7077), 80),   # 4th Avenue, half way to 5th Avenue
    ('F', (-2380, -10425), (-2459, -9968), (-2507, -9546)),   # Ditmas Avenue, south side of Cortelyou Road
    ('N', (-3258, -2963), (-3042, -3417), (-2434, -5145), BRIDGE), ('Q', (-3258, -2963), (-3042, -3417), (-2272, -5057), BRIDGE),   # Manhattan Bridge, Brooklyn: between the Brooklyn-Queens Expressway and Nassau Street
    ('D', (-3238, -2954), (-3042, -3417), (-2434, -5145), BRIDGE), ('B', (-3238, -2954), (-3042, -3417), (-2272, -5057), BRIDGE),
    ('B', (-3580, -2143), (-3780, -1668), (-3696, -1303), BRIDGE), ('N', (-3602, -2152), (-3806, -1670), (-4263, -1290), BRIDGE),   # Manhattan Bridge, Manhattan: under the square with the arch
    ('J', (-2263, -1667), (-2915, -1408), (-3163, -1298), BRIDGE)]   # Williamsburg Bridge, Manhattan: at Attorney Street

RISES = [   # route, then [x, y, height] of the rails: over a bridge that lies higher than the stations on both sides
    ('7', (8818, 2734, 9), (8940, 2782, 9), (9150, 2866, 10.4), (9222, 2902, 12.1), (9300, 2943, 15.2), (9455, 3022, 15.4), (9512, 3052, 13.5), (9742, 3122, 0), (9840, 3155, 0))]   # Flushing River, measured in the laser scan (see double.py); the portal is at Prince Street

file = f'{sys.argv[1]}/network.json'; net = json.load(open(file)); N = net['nodes']; spot = lambda i: (N[i * 3] / 10, N[i * 3 + 1] / 10); changed = 0
lines = [t[2] for t in net['tracks']] + [s[1] for s in net['shapes']]


def corner(way, s, at):
    """Puts a corner into all lines `at` metres along this way, unless there is one within 12 m."""
    k = next(k for k in range(1, len(s)) if s[k] >= at); a, b = way[k - 1:k + 1]
    if min(at - s[k - 1], s[k] - at) <= 12: return 0
    t = (at - s[k - 1]) / (s[k] - s[k - 1]); p, q = spot(a), spot(b); new = len(N) // 3; N.extend((round((p[0] + (q[0] - p[0]) * t) * 10), round((p[1] + (q[1] - p[1]) * t) * 10), 0)); way.insert(k, new); s.insert(k, at)
    for ids in lines:
        for m in range(len(ids) - 1, 0, -1):
            if (ids[m - 1], ids[m]) in ((a, b), (b, a)): ids.insert(m, new)
    return 1


pair = set(net.get('pair', []))
for route, top, portal, end, *how in WAYS:
    for ids in [t[2] for t in net['tracks'] if route in t[1].split(',')] + [s[1] for s in net['shapes'] if s[0].startswith(route + '..')]:
        (a, i), (b, j) = (min((math.dist(spot(n), p), k) for k, n in enumerate(ids)) for p in (top, end))
        if a > 30 or b > 30: continue
        way = ids[i:j + 1] if i < j else ids[j:i + 1][::-1]; s = [0]; best = (1e9, 0)
        for p, q in zip(way, way[1:]):   # how far along the line the place is that is nearest to the portal
            (x, y), (u, v) = spot(p), spot(q); l = math.dist((x, y), (u, v)); t = min(1, max(0, ((portal[0] - x) * (u - x) + (portal[1] - y) * (v - y)) / max(l, .1) ** 2)); best = min(best, (math.dist((x + (u - x) * t, y + (v - y) * t), portal), s[-1] + t * l)); s.append(s[-1] + l)
        off, S = best; assert off < 30, (route, off); high = N[way[0] * 3 + 2]; level = how[0] if how else max(90 if S > 300 else 0, S - high * 2.5)
        changed += (corner(way, s, level) if level else 0) + corner(way, s, S)
        for p, d in zip(way, s): h = round(high * min(1, max(0, (S - d) / (S - level)))); h = 0 if h < 4 else h; changed += N[p * 3 + 2] != h; N[p * 3 + 2] = h
        if how == [BRIDGE]: pair |= {p for p, d in zip(way, s) if d <= S + 1}
        print(f'{route}: from {high / 10} m down to the street in {S:.0f} m'); break
    else: print('no line', route, top)
for route, *spots in RISES:
    for ids in [s[1] for s in net['shapes'] if s[0].startswith(route + '..')]:
        near = [min((math.dist(spot(n), p[:2]), k) for k, n in enumerate(ids)) for p in spots]
        if max(near[0][0], near[-1][0]) > 40: continue
        for x, y, h in spots:   # a corner at each of them
            i, j = sorted((near[0][1], near[-1][1])); best = (1e9,)
            for k in range(i, j):
                (a, b), (c, d) = spot(ids[k]), spot(ids[k + 1]); l = math.dist((a, b), (c, d)) or .1; t = min(1, max(0, ((x - a) * (c - a) + (y - b) * (d - b)) / l / l)); best = min(best, (math.dist((a + (c - a) * t, b + (d - b) * t), (x, y)), k, t * l, l))
            off, k, at, l = best; assert off < 25, (route, x, y, off)
            if min(at, l - at) > 12: changed += corner([ids[k], ids[k + 1]], [0, l], at)
            near = [min((math.dist(spot(n), p[:2]), k) for k, n in enumerate(ids)) for p in spots]
        i, j = near[0][1], near[-1][1]; way = ids[i:j + 1] if i < j else ids[j:i + 1][::-1]; s = [0]
        for p, q in zip(way, way[1:]): s.append(s[-1] + math.dist(spot(p), spot(q)))
        knots = [(s[min(range(len(way)), key=lambda k: math.dist(spot(way[k]), p[:2]))], p[2] * 10) for p in spots]
        for p, d in zip(way, s):
            for (a, g), (b, h) in zip(knots, knots[1:]):
                if a <= d <= b: h = round(g + (h - g) * (d - a) / max(b - a, .1)); h = 0 if h < 4 else h; changed += N[p * 3 + 2] != h; N[p * 3 + 2] = h; break
        print(f'{route}: over the bridge, up to {max(p[2] for p in spots)} m'); break
    else: print('no line', route)
if pair != set(net.get('pair', [])):   # the ramps have two tracks, too: cut the tracks where that changes
    cut = []
    for lanes, routes, ids in net['tracks']:
        run = [ids[0]]; narrow = None
        for a, b in zip(ids, ids[1:]):
            now = a in pair and b in pair
            if narrow is not None and now != narrow: cut.append([2 if narrow else lanes, routes, run]); run = [a]
            run.append(b); narrow = now
        cut.append([2 if narrow else lanes, routes, run])
    net['tracks'] = cut; net['pair'] = sorted(pair); changed += 1
if changed: json.dump(net, open(file, 'w'), separators=(',', ':'), ensure_ascii=False)
print(changed, 'corners changed')
