#!/usr/bin/env python3
"""Where five subway lines go underground. The line data has only stations and bends, so a raised line came down over the whole way to the next station below ground: the N, R and W crossed the East River on a viaduct a few metres above the water.

usage: python3 tools/bridges/portals.py site/data      (run it again after tools/build_network.py; running it twice changes nothing)

From the first place on, the line keeps falling evenly until its portal, and from there to the last place it lies under the street. The portals are read off the city's aerial photo of 2024, to about 10 m;
that of the N, R and W is hidden beside the ramp of the Queensboro Bridge: to about 50 m.
"""
import json
import math
import sys

WAYS = [   # route, a corner that keeps its height, the portal, the first station underground
    ('N', (494, 2504), (258, 2640), (-1458, 3627)),       # Queensboro Plaza to the tunnel under 60th Street
    ('1', (-707, 9504), (-934, 9095), (-1192, 8631)),     # 125th Street, north side of 122nd Street
    ('1', (-707, 9504), (-436, 9990), (-311, 10218)),     # 125th Street, north side of 133rd Street
    ('1', (2066, 14495), (2023, 14430), (1739, 13906)),   # Dyckman Street, into the hill
    ('2', (2314, -7250), (2094, -6897), (1441, -6785))]   # Sutter Avenue, the park at Buffalo Avenue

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


for route, top, portal, end in WAYS:
    for ids in [t[2] for t in net['tracks'] if route in t[1].split(',')] + [s[1] for s in net['shapes']]:
        (a, i), (b, j) = (min((math.dist(spot(n), p), k) for k, n in enumerate(ids)) for p in (top, end))
        if a > 30 or b > 30: continue
        way = ids[i:j + 1] if i < j else ids[j:i + 1][::-1]; s = [0]; best = (1e9, 0)
        for p, q in zip(way, way[1:]):   # how far along the line the place is that is nearest to the portal
            (x, y), (u, v) = spot(p), spot(q); l = math.dist((x, y), (u, v)); t = min(1, max(0, ((portal[0] - x) * (u - x) + (portal[1] - y) * (v - y)) / max(l, .1) ** 2)); best = min(best, (math.dist((x + (u - x) * t, y + (v - y) * t), portal), s[-1] + t * l)); s.append(s[-1] + l)
        off, S = best; assert off < 30, (route, off); level = 90 if S > 300 else 0   # a station stays level
        changed += (corner(way, s, level) if level else 0) + corner(way, s, S); high = N[way[0] * 3 + 2]
        for p, d in zip(way, s): h = round(high * min(1, max(0, (S - d) / (S - level)))); h = 0 if h < 4 else h; changed += N[p * 3 + 2] != h; N[p * 3 + 2] = h
        print(f'{route}: from {high / 10} m down to the street in {S:.0f} m'); break
    else: print('no line', route, top)
if changed: json.dump(net, open(file, 'w'), separators=(',', ':'), ensure_ascii=False)
print(changed, 'corners changed')
