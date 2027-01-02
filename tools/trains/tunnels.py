#!/usr/bin/env python3
"""Puts the underground parts of every line below the street. The line data knows only "raised" or "on the ground"; a tunnel lay flat on the road.

usage: python3 tools/trains/tunnels.py WORK site/data      (needs numpy; after banks.py, cuts.py and under.py, and again when one of them has written its file anew; safe to run again. Then tools/trees/tracks.py, which takes the trees off the new ramps)

Where a line runs in a tunnel says OpenStreetMap (tunnel=yes on the tracks; WORK/osm_rail.json, fetched once from an Overpass server). Where it has no track near ours, under.json decides, as before.
How deep is an estimate: 7 to 24 m by the layer OpenStreetMap gives a track, the real figure at the stations known for their depth (KNOWN), 28 m under the wide rivers, and nowhere steeper than GRADE, counted above the sea (hills.bin), so a tunnel runs on level under a hill.
Writes into network.json and rail.json new corners (at the mouths, and in long straight tunnels), their heights below zero (tenths of a metre) and `deep`, the numbers of all corners in a tunnel, its mouths too: between two of them the line lies in the tunnel;
and into cuts.json an open ramp before each mouth where the line lies on the ground for long enough to go down (`ramps`: how many, at the end of the list). The ramps' corners join `cut`, and `ramp` lists them.
"""
import collections
import heapq
import json
import math
import os
import sys
import urllib.parse
import urllib.request
import zlib

import numpy as np

WORK, SITE = sys.argv[1:3]; KX, KY = 84478, 111049; MOUTH = 5.2; GRADE = .045; STEP = 10; RIVER = 28; PIECE = 70   # metres: rails below the street at a mouth, and so on
LAYER = {-1: 7, -2: 8.5, -3: 13, -4: 18, -5: 24}
# Metres from the street to the rails, by station: 191st Street 55, 190th 43, 34th Street-Hudson Yards 38, 181st (1) 37, Lexington Avenue/63rd 45, 168th (1) 30 and the PATH tubes are published figures (Wikipedia), the others from memory, to about 5 m.
KNOWN = {'110': 55, 'A05': 43, '726': 38, '111': 37, 'B08': 45, '112': 30, 'B06': 30, 'Q03': 29, 'Q04': 28, 'Q05': 15, '231': 24, 'A40': 26, 'F16': 20, 'F18': 24, 'F11': 21, 'F12': 18, '723': 24, '724': 18, 'A06': 24, 'R28': 21}
SAID = {'110': '191 St', 'A05': '190 St', '726': '34 St-Hudson Yards', '111': '181 St', 'B08': 'Lexington Av/63 St', '112': '168 St', 'B06': 'Roosevelt Island', 'Q03': '72 St', 'Q04': '86 St', 'Q05': '96 St', '231': 'Clark St', 'A40': 'High St', 'F16': 'East Broadway', 'F18': 'York St', 'F11': 'Lexington Av/53 St', 'F12': '5 Av/53 St', '723': 'Grand Central-42 St', '724': '5 Av', 'A06': '181 St', 'R28': 'Court St'}
DEEP_RAIL = {'LI349': 43, 'MN1': 8, 'LI237': 12, 'NJ105': 12, 'AMNYP': 12}   # Grand Central Madison, Grand Central, Penn Station
# The rivers, as rough outlines along their middle: a tunnel within `half` metres of one runs at RIVER. [lon, lat] and half the width.
RIVERS = [([(-74.012, 40.697), (-73.9985, 40.7035), (-73.985, 40.7075), (-73.9735, 40.711), (-73.969, 40.72), (-73.967, 40.735), (-73.9665, 40.745), (-73.958, 40.7545), (-73.9475, 40.767), (-73.938, 40.777)], 230),
          ([(-74.024, 40.70), (-74.0235, 40.72), (-74.0195, 40.74), (-74.012, 40.757), (-73.998, 40.776)], 560), ([(-73.9285, 40.803), (-73.934, 40.814), (-73.934, 40.83)], 60)]

def fetch():
    file = f'{WORK}/osm_rail.json'
    if not os.path.exists(file):
        q = '[out:json][timeout:170];way[railway~"^(subway|rail|light_rail)$"](40.48,-74.35,40.95,-73.65);out geom tags;'
        for host in ('overpass-api.de', 'overpass.kumi.systems'):
            try: body = urllib.request.urlopen(urllib.request.Request(f'https://{host}/api/interpreter', urllib.parse.urlencode({'data': q}).encode(), {'User-Agent': 'map-tool'}), timeout=200).read(); break
            except OSError as e: print(host, e); body = None
        if not body: sys.exit('no answer from Overpass')
        open(file, 'wb').write(body)
    return json.load(open(file))['elements']

class Ways:
    """The tracks of OpenStreetMap on a grid of 50 m."""
    def __init__(self, ways):
        self.grid = collections.defaultdict(list)
        for w in ways:
            t = w['tags']; layer = int(t['layer']) if t.get('layer', '').lstrip('-').isdigit() else 0; tunnel = t.get('tunnel') == 'yes' or t.get('tunnel') == 'building_passage' and layer < 0
            kind = 'up' if t.get('bridge', 'no') != 'no' and not tunnel else layer if tunnel and layer < 0 else -1 if tunnel else 'open'; p = [((g['lon'] + 73.95) * KX, (g['lat'] - 40.73) * KY) for g in w['geometry']]
            for (ax, ay), (bx, by) in zip(p, p[1:]):
                l = math.hypot(bx - ax, by - ay)
                if l < .01: continue
                seg = (ax, ay, (bx - ax) / l, (by - ay) / l, l, kind, t['railway'])
                for c in {(int((ax + (bx - ax) * k / n) // 50), int((ay + (by - ay) * k / n) // 50)) for n in [int(l // 20) + 1] for k in range(n + 1)}: self.grid[c].append(seg)
    def ask(self, x, y, tx, ty, kinds):
        """What lies nearest that runs the same way: a tunnel (its layer, below zero), 'open', or None."""
        best = (25, None); i, j = int(x // 50), int(y // 50)
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                for ax, ay, ux, uy, l, kind, sort in self.grid.get((i + a, j + b), ()):
                    if sort not in kinds or kind == 'up' or abs(ux * tx + uy * ty) < .85: continue
                    s = max(0, min(l, (x - ax) * ux + (y - ay) * uy)); d = math.hypot(ax + ux * s - x, ay + uy * s - y)
                    if d < best[0]: best = (d, kind)
        return best[1]

def river(x, y):
    for line, half in RIVERS:
        p = [((a + 73.95) * KX, (b - 40.73) * KY) for a, b in line]
        for (ax, ay), (bx, by) in zip(p, p[1:]):
            l2 = (bx - ax) ** 2 + (by - ay) ** 2; t = max(0, min(1, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / l2))
            if math.hypot(ax + (bx - ax) * t - x, ay + (by - ay) * t - y) < half: return True
    return False

class Ground:
    """The height of the street above the sea, from hills.bin (tools/hills/heights.py), read as hills.js does."""
    def __init__(self, file):
        raw = open(file, 'rb').read(); end = raw.index(b'\n'); d = np.frombuffer(zlib.decompress(raw[end + 1:], -15), np.uint8); self.grids = []; at = 0
        for x, y, step, w, h, per, *plain in json.loads(raw[:end]):
            n = w * h; v = d[at:at + n].astype(np.int32) | d[at + n:at + 2 * n].astype(np.int32) << 8; at += 4 * n   # the second plane is for bridges
            if plain and plain[0]: z = np.cumsum(np.cumsum(np.where(v & 1, -(v + 1 >> 1), v >> 1).reshape(h, w), 1), 0)
            else: z = v.reshape(h, w).copy(); z[:, 0] = np.cumsum(z[:, 0]); z = np.cumsum(z, 1); z = (z + 32768) % 65536 - 32768
            self.grids.append((x, y, step, z / per))
    def __call__(self, x, y):
        for x0, y0, step, z in self.grids:
            u, v = (x - x0) / step, (y - y0) / step; h, w = z.shape
            if 1 <= u < w - 2 and 1 <= v < h - 2: i, j = int(u), int(v); s, t = u - i, v - j; return (z[j, i] * (1 - s) + z[j, i + 1] * s) * (1 - t) + (z[j + 1, i] * (1 - s) + z[j + 1, i + 1] * s) * t
        return 0.

ground = Ground(f'{SITE}/hills.bin'); print('ground: Times Square', round(ground(-3030, 3100), 1), 'm, 191st Street', round(ground(1745, 13890), 1), 'm, Battery', round(ground(-5390, -3000), 1), 'm')
ways = Ways(fetch()); under = json.load(open(f'{SITE}/under.json')); below = set(under['stations']); runs = []
def clean(net):
    """Takes back an earlier run: heights only, its corners lie on straight lines and may stay."""
    gone = net.pop('ramp', []); stay = set(net.get('cut', [])) - set(gone)
    for i in net.pop('deep', []) + gone:
        if i not in stay and net['nodes'][i * 3 + 2] < 0: net['nodes'][i * 3 + 2] = 0
    net['cut'] = sorted(set(net.get('cut', [])) - set(gone))

def work(name):
    net = json.load(open(f'{SITE}/{name}.json')); clean(net); N = net['nodes']; at = lambda i: (N[i * 3] / 10, N[i * 3 + 1] / 10); far = lambda a, b: math.dist(at(a), at(b)); cut = set(net['cut'])
    low = lambda i: N[i * 3 + 2] <= 4; key = lambda a, b: (min(a, b), max(a, b)); edges = {}   # the trains' ways leave out corners on straight lines that the tracks have: they get them back
    for _, routes, ids in net['tracks']:
        for a, b in zip(ids, ids[1:]):
            if a != b: edges.setdefault(key(a, b), set()).update(routes.split(','))
    near = collections.defaultdict(set)
    for a, b in edges: near[a].add(b); near[b].add(a)
    def through(a, c):
        """The tracks' corners between a and c, all within a metre of the straight line."""
        (ax, ay), (cx, cy) = at(a), at(c); l = math.hypot(cx - ax, cy - ay) or 1; ux, uy = (cx - ax) / l, (cy - ay) / l; stack = [[a]]
        while stack:
            way = stack.pop(); p = at(way[-1]); s0 = (p[0] - ax) * ux + (p[1] - ay) * uy
            for b in near[way[-1]]:
                if b == c: return way + [c]
                q = at(b); s = (q[0] - ax) * ux + (q[1] - ay) * uy
                if s0 < s < l and abs(-(q[0] - ax) * uy + (q[1] - ay) * ux) < 1.2: stack.append(way + [b])
        return None
    lost = 0
    route = {}
    for p in net['patterns']: route.setdefault(p[1], set()).add(p[0])
    for k, s in enumerate(net['shapes']):
        out = s[1][:1]
        for a, b in zip(s[1], s[1][1:]):
            if a == b: continue
            way = [a, b] if key(a, b) in edges else through(a, b)
            if not way: way = [a, b]; lost += far(a, b); edges[key(a, b)] = set(route.get(k, ())); near[a].add(b); near[b].add(a)
            out += way[1:]
        s[1] = out
    # Stations below the ground by under.json, for places OpenStreetMap does not answer for
    stands = [(s[2] / 10, s[3] / 10, s[0] in below) for s in net['stations'] if s[1] != '~edge']; grid = collections.defaultdict(list)
    for x, y, b in stands: grid[int(x // 1500), int(y // 1500)].append((x, y, b))
    def guess(x, y):
        best = (1500, False)
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                for u, v, w in grid.get((int(x // 1500) + a, int(y // 1500) + b), ()):
                    best = min(best, (math.hypot(u - x, v - y), w))
        return best[1]
    # Every 10 m along every stretch on the ground: tunnel (its depth by layer) or not
    said = {}; asked = unknown = 0
    for (a, b), routes in edges.items():
        if not (low(a) and low(b)) or a in cut and b in cut: said[a, b] = None; continue
        (ax, ay), (bx, by) = at(a), at(b); l = math.hypot(bx - ax, by - ay)
        if l < .05: said[a, b] = []; continue
        path = all(r[:2] == 'PA' or name == 'network' for r in routes); kinds = ('subway', 'light_rail') if path else ('rail', 'light_rail'); n = max(1, round(l / STEP)); got = []
        for k in range(n):
            t = (k + .5) / n; x, y = ax + (bx - ax) * t, ay + (by - ay) * t; v = ways.ask(x, y, (bx - ax) / l, (by - ay) / l, kinds); asked += 1
            if v is None and river(x, y): v = -3
            if v is None: unknown += 1; v = -2 if guess(x, y) else 'open'
            got.append(0 if v == 'open' else LAYER.get(v, 24))
        said[a, b] = got
    # Gaps and crumbs along a line are closed: under 60 m, of railroads under 210 m (a railroad's short tunnel is a road or a house over its tracks, a short gap an opening in a deck)
    least = 60 if name == 'network' else 210
    def along(ids):
        for a, b in zip(ids, ids[1:]):
            if a == b: continue
            k = key(a, b); v = said[k]
            if v is None: yield None, 0, 0; continue
            l = far(a, b) / max(1, len(v))
            for i in (range(len(v)) if k[0] == a else range(len(v) - 1, -1, -1)): yield k, i, l
    for ids in [t[2] for t in net['tracks']] + [s[1] for s in net['shapes']]:
        for _ in range(2):
            part = []
            def close(after):
                if part and before is not None and after is not None and sum(p[2] for p in part) < least:
                    for k, i, _ in part: said[k][i] = before or after
            before = now = None
            for k, i, l in along(ids):
                v = said[k][i] if k else None
                if v is None: part = []; before = now = None; continue
                if now is None or bool(v) != bool(now):
                    if now is not None: close(v); before = part and said[part[-1][0]][part[-1][1]]
                    part = []; now = v
                part.append((k, i, l)); now = said[k][i]
    # New corners where a tunnel begins and in long tunnels
    new = {}; tunnel = {}; layer = {}
    def corner(a, b, t):
        (ax, ay), (bx, by) = at(a), at(b); N.extend([round((ax + (bx - ax) * t) * 10), round((ay + (by - ay) * t) * 10), 0]); return len(N) // 3 - 1
    for (a, b), v in said.items():
        if not v: new[a, b] = [a, b]; continue
        n, l = len(v), far(a, b); stops = [0]
        for i in range(1, n):
            if bool(v[i]) != bool(v[i - 1]): stops.append(i)
        stops.append(n); ids = [a]
        for i, j in zip(stops, stops[1:]):
            m = max(1, math.ceil(l * (j - i) / n / PIECE)) if v[i] else 1
            for q in range(1, m + 1):
                e = b if j == n and q == m else corner(a, b, (i + (j - i) * q / m) / n)
                if v[i]: w = v[min(n - 1, int(i + (j - i) * (q - .5) / m))]; tunnel[key(ids[-1], e)] = w
                ids.append(e)
        new[a, b] = ids
    def grown(ids):
        out = ids[:1]
        for a, b in zip(ids, ids[1:]):
            if a == b: continue
            v = new[key(a, b)]; out += (v if v[0] == a else v[::-1])[1:]
        return out
    for t in net['tracks']: t[2] = grown(t[2])
    for s in net['shapes']: s[1] = grown(s[1])
    inside = {i for e in tunnel for i in e}; split = {}   # a stretch in the open from mouth to mouth gets a corner in its middle: the map takes what lies between two corners of `deep` for a tunnel
    for l in [t[2] for t in net['tracks']] + [s[1] for s in net['shapes']]:
        for a, b in zip(l, l[1:]):
            if a != b and a in inside and b in inside and (k := key(a, b)) not in tunnel and k not in split: split[k] = corner(a, b, .5); N[-1] = round((N[a * 3 + 2] + N[b * 3 + 2]) / 2); cut |= {split[k]} if a in cut and b in cut else set()
    for l in [t[2] for t in net['tracks']] + [s[1] for s in net['shapes']]: l[:] = [v for a, b in zip(l, l[1:] + [None]) for v in ([a, split[key(a, b)]] if b is not None and a != b and key(a, b) in split else [a])]
    near = collections.defaultdict(set)
    for ids in [t[2] for t in net['tracks']] + [s[1] for s in net['shapes']]:
        for a, b in zip(ids, ids[1:]):
            if a != b: near[a].add(b); near[b].add(a)
    mouths = {i for i in inside if any(key(i, j) not in tunnel for j in near[i])}
    # Before a mouth: how far the line lies on the ground, so how long the ramp may be
    ramp = {}; depth = {}; made = []; tall = []
    for m in mouths:
        if m in cut: depth[m] = -N[m * 3 + 2] / 10; continue
        if not low(m): depth[m] = 0; tall.append(N[m * 3 + 2] / 10); continue
        way = [m]; s = [0]; level = False
        while s[-1] < 160:
            nexts = [j for j in near[way[-1]] if j not in way and key(way[-1], j) not in tunnel]
            if len(nexts) != 1 or not low(nexts[0]) or nexts[0] in cut: break   # no ramp through a junction
            way.append(nexts[0]); s.append(s[-1] + far(way[-2], way[-1]))
            if way[-1] in inside: level = s[-1] <= 240; break   # the next tunnel begins before the line would be up: it stays down
        long = s[-1] if level else min(s[-1], 116); grade = 0 if level else MOUTH / long if long > 58 else None
        if level and s[-1] < 12: depth[m] = MOUTH; continue
        if grade is None: depth[m] = min(MOUTH, max(.0, .09 * s[-1])); made.append((m, s[-1], False)); continue
        depth[m] = MOUTH; made.append((m, long, True))
        for i, d in zip(way, s):
            if 0 < d < long and i not in inside: ramp[i] = max(ramp.get(i, 0), MOUTH - d * grade)
        ramp_line = [(at(i), d) for i, d in zip(way, s)]; lanes = 8.6 if any(t[0] == 4 and m in t[2] for t in net['tracks']) else 4.4; pts = []
        for k in range(math.ceil(long / 20) + 1):   # as cuts.py writes them: every 20 m, from the mouth outward
            d = min(k * 20, long); q = max(i for i in range(len(s)) if s[i] <= d + 1e-6); q = min(q, len(s) - 2); t = (d - s[q]) / (s[q + 1] - s[q] or 1); (ax, ay), (bx, by) = ramp_line[q][0], ramp_line[q + 1][0]
            pts.append((ax + (bx - ax) * t, ay + (by - ay) * t, max(0, MOUTH - d * grade)))
        runs.append([lanes, pts, [1, int(level)]])
    # Depth: by layer, at least the known figure at a known station or under a river, and never steeper than GRADE from there or from a mouth
    want = {}
    served = collections.defaultdict(set)
    for _, routes, ids in net['tracks']:
        for i in ids: served[i].update(routes.split(','))
    for (a, b), w in tunnel.items():
        if served[a] & served[b] == {'GS'}: w = 7   # the 42nd Street shuttle lies above all that crosses it, whatever its layer says
        for i in (a, b): want[i] = max(want.get(i, 0), RIVER if river(*at(i)) else w)
    for s in net['stations']:
        d = KNOWN.get(s[0]) if name == 'network' else DEEP_RAIL.get(s[0])
        if not d: continue
        if name == 'network': assert SAID[s[0]].split()[0].lower()[:3] == s[1].split()[0].lower()[:3], f'{s[0]} is {s[1]}, not {SAID[s[0]]}'
        for i in want:
            if math.dist(at(i), (s[2] / 10, s[3] / 10)) < 110 and served[i] & set(s[6]): want[i] = max(want[i], d)
    # All this in heights above the sea, because streets climb hills and trains do not: that is what makes 191st Street so deep.
    top = {i: ground(*at(i)) for i in inside}
    def spread(start, sign):   # 1: from here on no lower than the grade allows; -1: no higher
        best = dict(start); heap = [(-sign * v, i) for i, v in best.items()]; heapq.heapify(heap)
        while heap:
            v, i = heapq.heappop(heap); v *= -sign
            if v != best[i]: continue
            for j in near[i]:
                if key(i, j) not in tunnel: continue
                u = v - sign * GRADE * far(i, j)
                if j not in best or sign * u > sign * best[j]: best[j] = u; heapq.heappush(heap, (-sign * u, j))
        return best
    most = spread({i: top[i] - d for i, d in want.items()}, -1); least_ = spread({i: top[i] - d for i, d in depth.items()}, 1)
    for i in inside:
        if i not in cut and low(i): N[i * 3 + 2] = -max(1, round(10 * (top[i] - max(most[i], least_.get(i, -1e9)))))
    deep = [i for i in inside if i not in cut and low(i)]
    for i, d in ramp.items(): N[i * 3 + 2] = -max(1, round(d * 10))
    net['deep'] = sorted(inside); net['ramp'] = sorted(ramp); net['cut'] = sorted(cut | set(ramp))
    json.dump(net, open(f'{SITE}/{name}.json', 'w'), separators=(',', ':'), ensure_ascii=False); h = [-N[i * 3 + 2] / 10 for i in deep]; km = sum(far(a, b) for a, b in tunnel) / 1000
    print(f'{name}: {km:.1f} km of tunnel, {len(deep)} corners, depth {min(h):.1f} to {max(h):.1f} m, middle {sorted(h)[len(h) // 2]:.1f}; {len(mouths)} mouths, {sum(w for *_, w in made)} with a ramp; asked {asked}, unanswered {unknown}; {lost:.0f} m of the ways have no track; raised mouths {sorted(tall)}')
    if os.environ.get('SHOW'):
        for m, l, w in sorted(made, key=lambda v: v[1]): print('  ', m, *at(m), round(l), w, [s[1] for s in sorted(net['stations'], key=lambda s: math.dist((s[2] / 10, s[3] / 10), at(m)))[:2]], sorted(served[m])[:4])

for name in ('network', 'rail'): work(name)
# The open ramps for cuts.js; of lines side by side only the first gets one
cuts = json.load(open(f'{SITE}/cuts.json')); old = cuts['runs'][:len(cuts['runs']) - cuts.get('ramps', 0)]; kept = []; T = lambda v: round(v * 10); busy = [(r[1][i] / 10, r[1][i + 1] / 10, r[0]) for r in old if len(r) < 5 or r[4] == 0 for i in range(0, len(r[1]), 9)]
for half, pts, ends in runs:
    if len(pts) < 4: pts = [tuple(a + (b - a) * k / 3 for a, b in zip(pts[0], pts[-1])) for k in range(4)]
    a, b = pts[0], pts[-1]
    if any(min(math.dist(a[:2], q[0][:2]) + math.dist(b[:2], q[-1][:2]), math.dist(a[:2], q[-1][:2]) + math.dist(b[:2], q[0][:2])) < 12 for q in kept): continue
    if (n := sum(any(math.dist(p[:2], v[:2]) < v[2] for v in busy) for p in pts)) > 1: print('  in a cut already', a, b); continue
    kept.append(pts); v = []
    for x, y, d in pts: v += [T(x), T(y), T(d), T(half + 1), T(half + 1.4), T(half + 1), T(half + 1.4), 60, 60]
    old.append([half, v, [], ends])
cuts['ramps'] = len(kept); cuts['runs'] = old; json.dump(cuts, open(f'{SITE}/cuts.json', 'w'), separators=(',', ':')); print(len(kept), 'open ramps in cuts.json')
