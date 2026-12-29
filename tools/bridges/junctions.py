#!/usr/bin/env python3
"""Junctions on their posts: where two highways or ramps of highways.json cross each other on the flat ground, one of them goes over in reality. Finds which, and how high.

usage: python3 tools/bridges/junctions.py WORK site/data      (after tools/life/highways.mjs and tools/trains/cuts.py; needs shapely; asks the federal 3DEP ground once and keeps the answers in WORK; safe to run again)

Writes site/data/junctions.json: `ways`, for every raised piece [lanes, width in 10 cm, then x, y, height in 10 cm from corner to corner, the first whole, the others as steps], for site/js/junctions.js.

Measured: where the roads cross (highways.json) and which one is above. The federal ground model (3DEP, 1 m) leaves bridges out, so along the upper road it dips at the crossing down to the lower one,
and along the lower road it does not; the dip is the height. Made up: at least 5.2 m, because the map's ground is level there; ramps of 5 % down to the ground on both sides, on posts, where the real road
often lies on a bank of earth; the posts, the walls and the look. Only the junctions in BOXES are done; crossings where the ground shows no clear dip of one road are left flat.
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

WORK, SITE = sys.argv[1:3]; KX, KY = 84478, 111049; GROUND = 'https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/getSamples'
BOXES = {'the city': (-30000, -30000, 30000, 30000)}   # at first only three junctions were asked for; they hold a single such crossing, so all are looked at
LEAST = 5.2; MOST = 9; SLOPE = .05; STEP = 4


def ground(P):
    """Heights of the bare ground, kept in WORK."""
    file = f'{WORK}/ground-junctions.json'; have = json.load(open(file)) if os.path.exists(file) else {}; key = lambda p: f'{p[0]:.1f} {p[1]:.1f}'; want = list({key(p): p for p in P if key(p) not in have}.values())

    def part(p):
        g = {'points': [[x / KX - 73.95, y / KY + 40.73] for x, y in p], 'spatialReference': {'wkid': 4326}}
        d = urllib.parse.urlencode({'geometry': json.dumps(g), 'geometryType': 'esriGeometryMultipoint', 'returnFirstValueOnly': 'true', 'interpolation': 'RSP_BilinearInterpolation', 'f': 'json'}).encode()
        for turn in range(9):
            try: return [(key(p[s['locationId']]), float(s['value'])) for s in json.load(urllib.request.urlopen(GROUND, d, timeout=90))['samples'] if s['value'] not in ('NoData', '')]
            except Exception as e: err = e; time.sleep(2 + turn * 3)
        raise err
    with cf.ThreadPoolExecutor(6) as ex:
        for r in ex.map(part, [want[i:i + 400] for i in range(0, len(want), 400)]): have.update(r)
    json.dump(have, open(file, 'w')); return [have.get(key(p)) for p in P]


pieces = []
for k, roads in json.load(open(f'{SITE}/highways.json')).items():
    i, j = map(int, k.split('_'))
    for lanes, wide, *v in roads:
        x = y = 0; p = []
        for q in range(0, len(v), 2): x += v[q]; y += v[q + 1]; p.append((i * 2000 + x / 10, j * 2000 + y / 10))
        p = [q for n, q in enumerate(p) if not n or math.dist(q, p[n - 1]) > .3]
        if len(p) > 1 and any(a <= p[0][0] <= c and b <= p[0][1] <= d for a, b, c, d in ((a - 600, b - 600, c + 600, d + 600) for a, b, c, d in BOXES.values()) if True): pieces.append((lanes, wide / 10, p))
# highways.json breaks a road at every square of 2 km: put the pieces together again, so that a ramp can run on
turn = lambda a, b: abs(math.atan2(a[0] * b[1] - a[1] * b[0], a[0] * b[0] + a[1] * b[1])); way_of = lambda a, b: (b[0] - a[0], b[1] - a[1])
starts = shapely.STRtree([shapely.Point(p[0]) for _, _, p in pieces]); after = {}; taken = set()
for k, (_, _, p) in enumerate(pieces):
    best = None
    for j in starts.query(shapely.Point(p[-1]).buffer(3)):
        q = pieces[j][2]
        if j != k and j not in taken and turn(way_of(p[-2], p[-1]), way_of(q[0], q[1])) < .5 and (best is None or math.dist(p[-1], q[0]) < best[0]): best = (math.dist(p[-1], q[0]), j)
    if best: after[k] = best[1]; taken.add(best[1])
roads = []
for k in range(len(pieces)):
    if k in taken: continue
    pts = []; wide = 0; lanes = 9; seen = set()
    while k is not None and k not in seen: seen.add(k); pts += [q for q in pieces[k][2] if not pts or math.dist(q, pts[-1]) > .5]; wide = max(wide, pieces[k][1]); lanes = min(lanes, pieces[k][0]); k = after.get(k)
    if len(pts) > 1: roads.append((lanes, wide, shapely.LineString(pts)))
lines = [r[2] for r in roads]; tree = shapely.STRtree(lines)
sunk = [(v[i] / 10, v[i + 1] / 10) for r in json.load(open(f'{SITE}/cuts.json'))['runs'] if len(r) > 4 for v in [r[1]] for i in range(0, len(v), 9) if v[i + 2] > 10] if os.path.exists(f'{SITE}/cuts.json') else []
sunk = shapely.STRtree([shapely.Point(p) for p in sunk]) if sunk else None
tangent = lambda l, d: (lambda a, b: ((b.x - a.x) / (math.dist((a.x, a.y), (b.x, b.y)) or 1), (b.y - a.y) / (math.dist((a.x, a.y), (b.x, b.y)) or 1)))(l.interpolate(max(0, d - 2)), l.interpolate(min(l.length, d + 2)))
cross = []
for a, b in zip(*tree.query(lines, predicate='crosses')):
    if a >= b: continue
    x = lines[a].intersection(lines[b])
    for p in getattr(x, 'geoms', [x]):
        if p.geom_type != 'Point' or not any(q[0] <= p.x <= q[2] and q[1] <= p.y <= q[3] for q in BOXES.values()): continue
        da, db = lines[a].project(p), lines[b].project(p); ta, tb = tangent(lines[a], da), tangent(lines[b], db)
        if abs(ta[0] * tb[1] - ta[1] * tb[0]) < .34 or min(da, db, lines[a].length - da, lines[b].length - db) < 6: continue   # two roads that join are no crossing
        if sunk is not None and len(sunk.query(p.buffer(32), predicate='intersects')): continue   # one of them lies in a cut and the other on its bridge already
        cross.append((a, da, b, db, p))
S = list(range(-44, 45, STEP)); ask = [(q.x, q.y) for a, da, b, db, p in cross for l, d in ((lines[a], da), (lines[b], db)) for s in S for q in [l.interpolate(min(l.length, max(0, d + s)))]]
z = ground(ask); humps = {}; left = 0
for n, (a, da, b, db, p) in enumerate(cross):
    dips = []
    for half in range(2):
        v = z[(n * 2 + half) * len(S):(n * 2 + half + 1) * len(S)]; ends = [h for s, h in zip(S, v) if abs(s) >= 28 and h is not None]; mid = [h for s, h in zip(S, v) if abs(s) <= 6 and h is not None]
        dips.append(median(ends) - median(mid) if len(ends) > 3 and mid else 0)
    top = 0 if dips[0] > dips[1] else 1
    if dips[top] < 2.5 or dips[1 - top] > dips[top] * .6: left += 1; continue
    over, d, under = ((a, da, b), (b, db, a))[top]; humps.setdefault(over, []).append((d, roads[under][1] / 2 + 4, min(MOST, max(LEAST, dips[top])), dips[top]))
out = []; long = 0
for k, hs in humps.items():
    lanes, wide, l = roads[k]; n = int(l.length // STEP) + 1; H = [max(max(0, h - SLOPE * max(0, abs(i * STEP - d) - g)) for d, g, h, _ in hs) for i in range(n)]; run = []
    for i in range(n + 1):
        if i < n and H[i] > .15: q = l.interpolate(i * STEP); run.append((q.x, q.y, H[i]))
        else:
            if len(run) > 3:
                was = [0, 0, 0]; flat = [lanes, round(wide * 10)]
                for q in run: now = [round(c * 10) for c in q]; flat += [c - o for c, o in zip(now, was)]; was = now
                out.append(flat); long += (len(run) - 1) * STEP
            run = []
    for d, g, h, real in hs: q = l.interpolate(d); print(f'  over at {q.x:.0f},{q.y:.0f}: {lanes} lanes, measured {real:.1f} m, drawn {h:.1f}')
json.dump({'about': 'Highways that cross over other highways, see tools/bridges/junctions.py', 'ways': out}, open(f'{SITE}/junctions.json', 'w'), separators=(',', ':'))
print(f'junctions.json: {len(cross)} crossings on the ground in {len(BOXES)} junctions, {sum(len(h) for h in humps.values())} with a clear upper road, {left} left flat, {len(out)} raised pieces, {long / 1000:.1f} km, {os.path.getsize(f"{SITE}/junctions.json")} bytes')
