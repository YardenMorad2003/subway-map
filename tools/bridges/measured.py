#!/usr/bin/env python3
"""Puts New Jersey's raised highways and ramps at their measured heights, with the banks they run on. Before, beyond.mjs guessed every height, and a highway on a bank lay flat on the ground.

usage: python3 tools/bridges/measured.py TEAM/raised-277/jersey.npz site/data      (after beyond.mjs, highways.mjs, junctions.py and tools/hills/cliffs.py, before rails.py and posts.py; half a minute; safe to run again)

jersey.npz is what tools/bridges/survey.py read off the federal laser scans of 2014 and 2017 (USGS 3DEP, public domain) along the lanes of raised.json and highways.json: every 6 m the height of the road above the sea, how much of it the survey
calls ground (a bank) and not a bridge, how far a bridge's deck reaches to both sides; and the height of the ground in cells of 8 m around the lanes.
Measured: heights of decks, ramps and banks, the shape of the banks, the width of bridges, the decks of the Pulaski Skyway's and the Newark Bay Bridge's river spans. From OpenStreetMap as before: where the lanes run and how many there are.
Made up: how high the bridge is that opened after the scans (YOUNG below); the shoulders on banks, where pillars stand, walls, lamps; and a ramp whose far end hangs in the air, because the street it joins lies on the flat ground here, comes down to it over its last metres.

Rewritten: raised.json (squares with a measured lane; `banks`: the ground of the banks, a net of 8 m) and, in highways.json, the lanes that are raised now or were so by mistake; cliffs.bin is made level under highways."""
import base64
import glob
import json
import math
import os
import re
import sys
import zlib

import numpy as np
import shapely
from scipy.ndimage import label, maximum, median_filter
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dips import read, write  # noqa: E402

TILE, SQUARE, CELL = 1000, 2000, 8
UP, DOWN = 1.4, .15     # a road is raised from here on, until it is lower than that (after `soft`)
LONG, REST = 40, 60     # metres: a raised piece is at least that long, and one closer than REST to the next goes on
BANK = .12              # share of the survey's points on the road that are ground: more than that is a bank
EASE = .055             # how steeply the far end of a ramp comes down
source, site = sys.argv[1:3]; J = np.load(source); raised = json.load(open(f'{site}/raised.json')); highways = json.load(open(f'{site}/highways.json'))


class Ground:
    """The ground that raised roads stand on in the map, from hills.bin (site/js/hills.js): both of its layers."""
    def __init__(self):
        b = open(f'{site}/hills.bin', 'rb').read(); e = b.index(b'\n'); raw = np.frombuffer(zlib.decompress(b[e + 1:], -15), np.uint8); at = 0; self.grids = []
        for x, y, step, w, h, per in json.loads(b[:e]):
            both = 0
            for _ in range(2):
                n = w * h; t = np.empty(n * 2, np.uint8); t[0::2] = raw[at:at + n]; t[1::2] = raw[at + n:at + 2 * n]; at += 2 * n; d = t.view('<i2').astype(np.int32).reshape(h, w); d[:, 0] = np.cumsum(d[:, 0]); both = both + np.cumsum(d, 1) / per
            self.grids.append((x, y, step, both))

    def __call__(self, p):
        out = None
        for X, Y, step, v in self.grids[::-1]:
            h, w = v.shape; u, t = (p[:, 0] - X) / step, (p[:, 1] - Y) / step; i, j = np.clip(np.floor(u).astype(int), 0, w - 2), np.clip(np.floor(t).astype(int), 0, h - 2); a, b = np.clip(u - i, 0, 1), np.clip(t - j, 0, 1)
            z = (v[j, i] * (1 - a) + v[j, i + 1] * a) * (1 - b) + (v[j + 1, i] * (1 - a) + v[j + 1, i + 1] * a) * b; out = z if out is None else np.where((u > 1) & (t > 1) & (u < w - 2) & (t < h - 2), z, out)
        return out


soft = lambda h: np.where(h < 2.4, np.maximum(0, h - .4) * 1.2, h)   # a rise of half a metre is left flat: there the ground and the road would come through each other
ground = Ground(); norm = lambda d: d / np.maximum(np.hypot(*d.T), 1e-9)[:, None]
# ---- the lanes, one long line where one runs on into the next
XY, Z, B, E = np.cumsum(J['steps'], 0) / 10., np.cumsum(J['z']) / 50., J['bank'] / 100., J['edge'].astype(float); Z[Z < -600] = np.nan; E[E == 255] = np.nan
class Line: pass
lines, at = {}, 0
for chain, kind, lanes, wide, n in J['pieces'].tolist(): lines.setdefault(chain, []).append((kind, lanes, wide / 10, at, at + n)); at += n
def settle(v, s, wide):
    """Rounds the kinks of a drawn line: a soft mean over the metres around each place, the ends where they were."""
    out = v.copy()
    if len(s) < 4: return out
    room = np.minimum(s - s[0], s[-1] - s)
    for i in range(1, len(s) - 1):
        r = min(wide, room[i] / 2); a, b = np.searchsorted(s, (s[i] - 2.5 * r, s[i] + 2.5 * r)); w = np.exp(-.5 * ((s[a:b] - s[i]) / max(r, 1e-6)) ** 2); w /= w.sum(); d = w @ (s[a:b] - s[i]); out[i] = w @ v[a:b] - (d * (v[min(i + 1, len(s) - 1)] - v[i - 1]) / max(s[min(i + 1, len(s) - 1)] - s[i - 1], 1e-6))
    return out
def streets():
    """The streets that the map draws outside the city, as lines with half their width: w/ (tools/suburbs/streets.py says how it is packed) and, for Hudson County and Newark, streets.json."""
    out = []
    for f in glob.glob(f'{site}/w/*_*.json'):
        if not re.fullmatch(r'-?\d+_-?\d+\.json', os.path.basename(f)): continue
        for k, t in json.load(open(f)).items():
            i, j = map(int, k.split('_'))
            if not (-15 < i < 0 and -12 < j < 13): continue
            b = zlib.decompress(base64.b64decode(t), -15); at = 0
            def n():
                nonlocal at; v = s = 0
                while True:
                    c = b[at]; at += 1; v |= (c & 127) << s; s += 7
                    if c < 128: return -(v + 1 >> 1) if v & 1 else v >> 1
            for _ in range(n()):
                a, w, c, _ = b[at:at + 4]; at += 4; p = np.cumsum([(n(), n()) for _ in range(n())], 0) / 4 + (i * 2000, j * 2000)
                if (a & 7) < 6 and not c & 16 and len(p) > 1: out.append((p, w / 8))
    for v in json.load(open(f'{site}/streets.json')).values():
        for kind, _, *p in v:
            p = np.cumsum(np.array(p, float).reshape(-1, 2), 0) / 10
            if len(p) > 1 and p[0, 0] < -4500: out.append((p, 7. if kind == 0 else 5.2))
    return out
ROADS = []
for pieces in lines.values():
    k = np.concatenate([np.arange(a, b) for *_, a, b in pieces]); xy = XY[k]; keep = np.r_[True, np.hypot(*np.diff(xy, axis=0).T) > .3]; R = Line(); R.kind, R.lanes, R.wide = (np.concatenate([np.full(p[4] - p[3], p[q], float) for p in pieces])[keep] for q in (0, 1, 2)); k = k[keep]; xy = xy[keep]
    if len(xy) < 3: continue
    R.s = np.r_[0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]; R.xy = settle(xy, R.s, 7.); R.d = norm(np.gradient(R.xy, axis=0)); R.g = ground(R.xy); R.z = Z[k]; R.bank = B[k]; R.edge = E[k]; R.h = R.z - R.g; ROADS.append(R)
# ---- roads that opened after the scan, which saw empty water there: how high they are is made up from what is published
YOUNG = [   # Route 7's new Wittpenn Bridge over the Hackensack, open since 2021: 70 feet of room for ships when it is down (New Jersey's transportation department), so its road lies about 24.5 m up; the slope beside it, the towers and trusses are by eye
    dict(name='Wittpenn', kind='lift', at=[-11088, 1221.5], way=[-.7972, .6038], s=[-60, 60], half=15.2, towers=[[-50, 74], [50, 74]], panels=[-15.4, 15.4], step=10, decks=[[-14, -.5, 0, 0, 3, -1], [.5, 14, 0, 0, 3, 1]], paint='#8e979b', high=[24.5] * 7, wet=[-60, 60], tone=140)]
raised['great'] = [b for b in raised['great'] if b['name'] not in {y['name'] for y in YOUNG}] + YOUNG
for b in YOUNG:
    for R in ROADS:
        p = R.xy - b['at']; along, over = np.abs(p @ b['way']), np.abs(p @ [-b['way'][1], b['way'][0]]); m = (R.kind == 1) & (along < 600) & (over < 150)
        if not m.any(): continue
        h = np.where(m, b['high'][0] - .045 * np.maximum(0, along - 62), -99); h = (h[None] - .06 * np.abs(R.s[:, None] - R.s[None])).max(1); m = h > np.maximum(np.nan_to_num(R.h, nan=0.), .3); R.h[m] = h[m]; R.z[m] = (R.h + R.g)[m]; R.bank[m] = 0; R.edge[m] = np.nan
runs = lambda m: [(a, b) for a, b in zip(*(np.flatnonzero(np.diff(np.r_[0, m.astype(int), 0]) == q) for q in (1, -1)))]
for R in ROADS:   # which part is raised
    h = soft(np.nan_to_num(R.h, nan=0.)); deep = np.nan_to_num(R.h, nan=0.); low = h > DOWN; up = np.zeros(len(h), bool)
    for a, b in runs(low):
        if h[a:b].max() > UP: up[a:b] = True
    for a, b in runs(~up):
        if a and b < len(h) and R.s[b] - R.s[a - 1] < REST and deep[a:b].min() > -1: up[a:b] = True
    for a, b in runs(up):
        if R.s[b - 1] - R.s[a] < LONG: up[a:b] = False
    R.up = up; R.h = np.maximum(h, .12)
# ---- ends in the air: another raised road goes on there, or the street below does
ends = [(i, a, b, side) for i, R in enumerate(ROADS) for a, b in runs(R.up) for side in (0, 1) if (R.h[a] if side == 0 else R.h[b - 1]) > .8]
P = np.concatenate([R.xy[R.up] for R in ROADS]); PZ = np.concatenate([(R.h + R.g)[R.up] for R in ROADS]); PI = np.concatenate([np.full(R.up.sum(), i) for i, R in enumerate(ROADS)]); near = cKDTree(P); city = []
for k, v in json.load(open(f'{site}/bridges.json'))['tiles'].items():
    i, j = map(int, k.split('_'))
    if i < 0:
        for head, p in read(zlib.decompress(base64.b64decode(v), -15))[1]:
            p = np.array(p, float) / 10 + (i * TILE, j * TILE, 0); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p[:, :2], axis=0).T))]; t = np.linspace(0, s[-1], max(2, int(s[-1] / 10) + 1)); city += np.c_[[np.interp(t, s, p[:, c]) for c in range(3)]].T.tolist()
for n, b in enumerate(raised['great']):   # and the river spans, whose decks were measured on their own
    if f'span{n}' in J: l = math.hypot(*b['way']); city += [(b['at'][0] + b['way'][0] / l * v, b['at'][1] + b['way'][1] / l * v, float(J[f'span{n}'][q])) for v, q in ((b['s'][0], 0), (b['s'][1], -1))]
city = np.array(city); other = cKDTree(city[:, :2]); eased = met = 0
for i, a, b, side in ends:
    R = ROADS[i]; e = a if side == 0 else b - 1; q = R.xy[e]; s = np.abs(R.s[a:b] - R.s[e]); d, k = other.query(q)
    if d < 30 and city[k, 2] > .5 and abs(city[k, 2] - R.h[e]) < 9: R.h[a:b] = np.maximum(.12, R.h[a:b] + (city[k, 2] - R.h[e]) * np.clip(1 - s / 160, 0, 1) ** 2); met += 1; continue
    if any(PI[k] != i and abs(PZ[k] - R.h[e] - R.g[e]) < 1.6 for k in near.query_ball_point(q, 15)): continue
    R.h[a:b] = np.minimum(R.h[a:b], .12 + s * EASE); eased += 1
total = lambda f: sum(float((np.gradient(R.s) * f(R)).sum()) for R in ROADS) / 1000
print(f'{total(lambda R: R.up):.0f} km of lanes raised, {total(lambda R: R.up & (R.bank < BANK)):.0f} km of it on bridges (before: {total(lambda R: R.kind == 1):.0f} km); {eased} ends come down to a street, {met} meet a bridge of bridges.json')
# ---- the edges of the road: half of its lanes and a shoulder, on a bridge as far as the deck was measured, and no further than the middle between two roads side by side
A = np.concatenate([np.c_[R.xy, R.d] for R in ROADS]); T = cKDTree(A[:, :2]); STREETS = []
for p, w in streets():   # those that are the highway itself are left out, piece by piece
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; t = np.linspace(0, s[-1], max(2, int(s[-1] / 12) + 1)); q = np.c_[np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])]; d, k = T.query(q, distance_upper_bound=16.); k = np.minimum(k, len(A) - 1); along = (d < 16) & (np.abs((norm(np.gradient(q, axis=0)) * A[k, 2:]).sum(1)) > .93)
    for a, b in runs(~along):
        if b - a > 1: STREETS.append((q[a:b], w))
BELOW = shapely.STRtree([shapely.LineString(p) for p, _ in STREETS]); HALF = np.array([w for _, w in STREETS]); opened = 0
for R in ROADS:
    R.on = R.up & (median_filter(R.bank, 3) >= BANK)
    for a, b in runs(R.up):   # where a street passes below there is a bridge, however short, also when the scan has no word of it
        if not (R.on[a:b] & (R.h[a:b] > 3.4)).any(): continue
        l = shapely.LineString(R.xy[a:b])
        for q in BELOW.query(l, 'crosses'):
            for x in shapely.get_parts(l.intersection(BELOW.geometries[q])):
                if x.geom_type != 'Point': continue
                s = R.s[a] + l.project(x); e = min(b - 1, int(np.searchsorted(R.s, s))); c = BELOW.geometries[q].project(x); g0, g1 = (np.array(BELOW.geometries[q].interpolate(max(0, c + v)).coords[0]) for v in (-3, 3)); g = (g1 - g0) / max(np.hypot(*(g1 - g0)), 1e-6); lean = abs(g[0] * R.d[e, 1] - g[1] * R.d[e, 0])
                if R.h[e] < 3.4 or lean < .3: continue
                m = np.abs(R.s[a:b] - s) < min(30, (HALF[q] + 3) / lean + 1 + R.wide[e] / 2 * math.sqrt(1 - min(1, lean) ** 2) / lean); opened += R.on[a:b][m].any(); R.on[a:b][m] = False
    n = len(R.s); R.half = np.c_[R.wide / 2 + 1.3, R.wide / 2 + 2.2]; bridge = R.up & ~R.on
    for q in (0, 1): m = bridge & ~np.isnan(R.edge[:, q]); R.half[m, q] = np.clip(R.edge[m, q], R.wide[m] / 2 + .6, R.wide[m] / 2 + 4.5)
    if n > 9: R.half = np.c_[[np.array([np.median(R.half[max(0, i - 6):i + 7, q]) for i in range(n)]) for q in (0, 1)]].T; R.half = np.c_[[settle(R.half[:, q], R.s, 10.) for q in (0, 1)]].T
A = np.concatenate([np.c_[R.xy, R.d, R.h + R.g, np.maximum(R.half[:, 0], R.half[:, 1]), np.full(len(R.s), i), R.up, R.h, R.on] for i, R in enumerate(ROADS)]); of = np.flatnonzero(A[:, 7] > 0); tree = cKDTree(A[of, :2]); start = np.r_[0, np.cumsum([len(R.s) for R in ROADS])]
for i, R in enumerate(ROADS):
    R.shared = np.zeros((len(R.s), 2), bool)
    for a in np.flatnonzero(R.up):
        x, y = R.xy[a]; u, v = R.d[a]; k = of[tree.query_ball_point((x, y), 30)]; k = k[A[k, 6] != i]
        if not len(k): continue
        q = A[k]; s = (q[:, 0] - x) * u + (q[:, 1] - y) * v; o = (q[:, 1] - y) * u - (q[:, 0] - x) * v; c = q[:, 2] * u + q[:, 3] * v; m = (np.abs(c) > .97) & (np.abs(q[:, 4] - R.h[a] - R.g[a]) < 2) & (np.abs(s) < 7)
        for side, sign in ((0, 1), (1, -1)):
            t = m & (o * sign > 1) & (o * sign < R.half[a, side] + q[:, 5])
            if t.any(): j = np.flatnonzero(t)[np.argmin(o[t] * sign)]; R.half[a, side] = max(1., min(R.half[a, side], o[j] * sign / 2 + .02)); R.shared[a, side] = c[j] > 0 or (o[t] * sign).min() < 1.2
# ---- squares: those with a measured lane are written anew
new = {}; home = lambda x, y: (math.floor(x / TILE), math.floor(y / TILE)); tile = lambda x, y: new.setdefault(home(x, y), ([], [], []))
def few(p, slack):
    """The places of a line that matter: the rest lie within `slack` (one number for each column) of the straight line between them. No step over 48 m."""
    keep = {0, len(p) - 1}; todo = [(0, len(p) - 1)]; s = np.r_[0, np.cumsum(np.hypot(*np.diff(p[:, :2], axis=0).T))]
    while todo:
        a, b = todo.pop()
        if b - a < 2: continue
        t = ((s[a + 1:b] - s[a]) / max(s[b] - s[a], 1e-9))[:, None]; far = (np.abs(p[a + 1:b] - p[a] - (p[b] - p[a]) * t) / slack).max(1); k = int(far.argmax())
        if far[k] <= 1: 
            if s[b] - s[a] < 48: continue
            k = int(np.abs(s[a + 1:b] - (s[a] + s[b]) / 2).argmin())
        keep.add(a + 1 + k); todo += [(a, a + 1 + k), (a + 1 + k, b)]
    return sorted(keep)
SPANS = [b for b in raised['great']]
def spanned(p):
    out = np.zeros(len(p), bool)
    for b in SPANS: l = math.hypot(*b['way']); u, v = b['way'][0] / l, b['way'][1] / l; s = (p[:, 0] - b['at'][0]) * u + (p[:, 1] - b['at'][1]) * v; o = (p[:, 1] - b['at'][1]) * u - (p[:, 0] - b['at'][0]) * v; out |= (np.abs(o) < b['half']) & (s > b['s'][0]) & (s < b['s'][1])
    return out
W = lambda v: round(float(v) * 10); lamps = {}; above = []; flat = {}
for R in ROADS:
    free = R.up & ~spanned(R.xy); xy = R.xy; L, Rr = (xy + np.c_[-R.d[:, 1], R.d[:, 0]] * R.half[:, :1]), (xy - np.c_[-R.d[:, 1], R.d[:, 0]] * R.half[:, 1:])
    for a, b in runs(free):
        cut = a
        while cut < b - 1:   # pieces of one kind, up to 150 m long; the lines above them go on
            e = cut + 1
            while e < b - 1 and R.on[e] == R.on[cut] and R.s[e] - R.s[cut] < 150: e += 1
            k = np.arange(cut, e + 1); k = k[few(np.c_[xy[k], R.h[k], (R.h + R.g)[k], R.half[k]], np.array([.15, .15, .15, .15, .3, .3]))]; m = xy[(cut + e) // 2]; i, j = home(*m); O = np.array([i, j]) * TILE; bank = bool(R.on[cut:e].mean() > .5); ring = []
            for q in k: ring.append([W(Rr[q, 0] - O[0]), W(Rr[q, 1] - O[1]), W(R.h[q]), int(q != k[-1] and not bank and not R.shared[q, 1])])
            for q in k[::-1]: ring.append([W(L[q, 0] - O[0]), W(L[q, 1] - O[1]), W(R.h[q]), int(q != k[0] and not bank and not R.shared[q, 0])])
            tile(*m)[0].append([2 if bank else 0, [ring]]); cut = e
        c = a
        while c < b - 1:   # lanes: of one number and width, on a bank or not
            e = c + 1
            while e < b - 1 and R.lanes[e] == R.lanes[c] and R.wide[e] == R.wide[c] and R.on[e] == R.on[c] and R.s[e] - R.s[c] < 700: e += 1
            k = np.arange(c, e + 1); k = k[few(np.c_[xy[k], R.h[k], (R.h + R.g)[k]], np.array([.15, .15, .12, .12]))]; m = xy[(c + e) // 2]; i, j = home(*m); O = np.array([i, j]) * TILE
            tile(*m)[1].append([[int(R.lanes[c]), W(R.wide[c]), 1, 4 if R.on[c:e].mean() > .5 else 1 if R.lanes[c] > 1 else 0, 0], [[W(xy[q, 0] - O[0]), W(xy[q, 1] - O[1]), W(R.h[q])] for q in k]]); c = e
    for a, b in runs(R.up & (R.h > 1.6)):
        if b - a > 2: above.append([round(float(v)) for q in [*range(a, b - 1, 4), b - 1] for v in xy[q]])
    # what lies on the ground now: only where the road was cut, or came down
    if R.up.any() or (R.kind == 1).any():
        for a, b in runs(~R.up & (R.kind != 2)):
            if R.s[b - 1] - R.s[a] < 60: continue
            c = a
            while c < b - 1:
                e = c + 1
                while e < b - 1 and R.lanes[e] == R.lanes[c] and R.wide[e] == R.wide[c] and R.s[e] - R.s[c] < 1000: e += 1
                k = np.arange(c, e + 1); k = k[few(xy[k], np.array([.5, .5]))]; m = xy[(c + e) // 2]; i, j = (math.floor(v / SQUARE) for v in m); p = np.round((xy[k] - (i * SQUARE, j * SQUARE)) * 10).astype(int); flat.setdefault(f'{i}_{j}', []).append([int(R.lanes[c]), W(R.wide[c]), *np.diff(p, axis=0, prepend=0).ravel().tolist()]); c = e
# ---- the ground of the banks
X0, Y0, _, NX, NY = J['grid'].tolist(); dem = np.full(NX * NY, np.nan); dem[np.cumsum(J['cell'])] = np.cumsum(J['ground']) / 10.; dem = dem.reshape(NX, NY)
bank = A[(A[:, 9] > 0)]; all_ = A; T = cKDTree(all_[:, :2]); cells = set()
for x, y, *_ , h, _on in bank[::2][:, [0, 1, 8, 9]].tolist():
    r = int((10 + 2.6 * h + 14) // CELL + 1); i, j = int((x - X0) // CELL), int((y - Y0) // CELL); cells.update((i + a, j + b) for a in range(-r, r + 1) for b in range(-r, r + 1))
cells = np.array(sorted(cells)); cells = cells[(cells[:, 0] > 0) & (cells[:, 1] > 0) & (cells[:, 0] < NX - 1) & (cells[:, 1] < NY - 1)]; p = cells * CELL + (X0 + CELL / 2, Y0 + CELL / 2); g = ground(p); z = dem[cells[:, 0], cells[:, 1]] - g
known = np.flatnonzero(~np.isnan(z)); hole = np.flatnonzero(np.isnan(z)); d, k = cKDTree(p[known]).query(p[hole], k=4, distance_upper_bound=20); d = np.where(np.isfinite(d), d, 1e9); w = 1 / (d + .1); v = np.r_[z[known], 0][np.minimum(k, len(known))]; z[hole] = np.where(d[:, 0] < 1e8, np.where(d < 1e8, v, 1e9).min(1), 0)
D, K = T.query(p, k=24, distance_upper_bound=46); ok = np.isfinite(D); K = np.where(ok, K, 0); q = all_[K]; s = (p[:, None, 0] - q[..., 0]) * q[..., 2] + (p[:, None, 1] - q[..., 1]) * q[..., 3]; o = np.abs((p[:, None, 1] - q[..., 1]) * q[..., 2] - (p[:, None, 0] - q[..., 0]) * q[..., 3]); ok &= np.abs(s) < 6; e = o - q[..., 5]
isup, on, h = q[..., 7] > 0, q[..., 9] > 0, q[..., 8]
fade = np.where(ok & on, np.clip((9 + 2.6 * h - e) / 10, 0, 1), 0).max(1); reach = fade > 0                                   # near enough to a bank to be part of it
top = np.where(ok & on, h - .3 + np.maximum(0, e - CELL * 1.5), 1e9).min(1)              # below the road on it, and beside that no higher at first
low = np.where(ok & ~isup, np.maximum(0, e - 4) * .5, 1e9).min(1)                      # a road on the ground stays free
under = np.where(ok & isup & ~on & (e < 1.5), h - 2.2, 1e9).min(1)                      # and so does the room below a bridge
inside = np.where(ok & on & (e < 0), h - .3, -1e9).max(1); z = np.where(inside > -1e8, inside, soft(z)); z = np.where(reach, np.minimum(np.minimum(z * fade, top), np.minimum(low, under)), 0)
some = np.flatnonzero(z > .15); a, b = BELOW.query(shapely.points(p[some]), 'dwithin', 14.); np.minimum.at(z, some[a], np.maximum(0, shapely.distance(shapely.points(p[some[a]]), BELOW.geometries[b]) - HALF[b] - 1.5) * .7)   # a street stays free too
rail = json.load(open(f'{site}/rail.json')); N = np.array(rail['nodes']).reshape(-1, 3) / 10; tracks = [N[t[2]] for t in rail['tracks']]; tracks = [t for t in tracks if len(t) > 1 and t[:, 0].min() < -3000]; R_ = shapely.STRtree([shapely.LineString(t[:, :2]) for t in tracks]); hit = R_.query(shapely.points(p), 'dwithin', 9.)[0]; z[np.unique(hit)] = 0   # trains run on the flat ground
i, j = cells.T; net = np.zeros((NX, NY)); net[i, j] = z; tag, n = label(net > .15, np.ones((3, 3))); high = maximum(net, tag, np.arange(n + 1)); z[high[tag[i, j]] < 1.2] = 0   # specks that barely stand out of the ground
nets = {}
for (x, y), v in zip(p, z):
    if v > .15: i, j = home(x, y); nets.setdefault((i, j), {})[int((x - i * TILE) // CELL), int((y - j * TILE) // CELL)] = min(255, round(v * 10))
banks = {}
for (i, j), v in nets.items():
    a = np.zeros((TILE // CELL + 1,) * 2, np.uint8)
    for di in (0, 1):
        for dj in (0, 1):
            for (x, y), h in nets.get((i + di, j + dj), {}).items():
                x, y = x + di * (TILE // CELL), y + dj * (TILE // CELL)
                if x <= TILE // CELL and y <= TILE // CELL: a[x, y] = h
    c = zlib.compressobj(9, zlib.DEFLATED, -15); banks[f'{i}_{j}'] = base64.b64encode(c.compress(np.diff(a.astype(np.int16), axis=1, prepend=0).astype(np.uint8).tobytes()) + c.flush()).decode()
# ---- cliffs.bin (tools/hills/cliffs.py) adds steep ground to the smooth one, and took the sides of banks for cliffs: everything on them would be lifted twice. It stays level under highways and banks, and beside them grows no faster than it goes sideways
def level(name):
    if not os.path.exists(name): return 0, 0
    b = open(name, 'rb').read(); e = b.index(b'\n'); head = json.loads(b[:e]); side, step, tiles = head['side'], head['step'], np.array(head['tiles']); n, m = len(tiles), side // step + 1; raw = np.frombuffer(zlib.decompress(b[e + 1:], -15), np.uint8); low = raw[:2 * n * m * m].reshape(n, 2, m, m).astype(np.uint16); kind = raw[2 * n * m * m:].reshape(n, m, m)
    v = (low[:, 0] | low[:, 1] << 8).view(np.int16).astype(np.int64); v[:, :, 0] = np.cumsum(v[:, :, 0], 1); every = np.cumsum(v, 2); by = np.flatnonzero(cKDTree(all_[:, :2]).query((tiles + .5) * side + head['from'], distance_upper_bound=side)[0] < side); v = every[by]; tiles_ = tiles; tiles = tiles[by]; a, c = np.meshgrid(np.arange(m) * step, np.arange(m) * step); at = np.stack([tiles[:, None, None, 0] * side + head['from'][0] + a, tiles[:, None, None, 1] * side + head['from'][1] + c], -1).reshape(-1, 2).astype(float)
    d, k = cKDTree(all_[:, :2]).query(at, k=16, distance_upper_bound=60); ok = np.isfinite(d); q = all_[np.where(ok, k, 0)]; s = (at[:, None, 0] - q[..., 0]) * q[..., 2] + (at[:, None, 1] - q[..., 1]) * q[..., 3]; o = np.abs((at[:, None, 1] - q[..., 1]) * q[..., 2] - (at[:, None, 0] - q[..., 0]) * q[..., 3]); free = np.where(ok, np.hypot(np.maximum(0, np.abs(s) - 6), o) - q[..., 5] - 3, 1e4).min(1)
    free = np.minimum(free, cKDTree(p[z > .15]).query(at, distance_upper_bound=60)[0] - 6); most = np.where(np.isfinite(free), np.maximum(0, free) * 4, 1e5).reshape(v.shape); changed = int((np.abs(v) > most).sum()); new = every; new[by] = np.clip(v, -most, most).astype(np.int64); tiles = tiles_; keep = np.abs(new).reshape(n, -1).max(1) > 1; new, kind, head['tiles'] = new[keep], kind[keep], tiles[keep].tolist()
    w = new.copy(); w[:, :, 1:] -= new[:, :, :-1]; w[:, 1:, 0] -= new[:, :-1, 0]; w = w.astype(np.int16).view(np.uint16); c = zlib.compressobj(9, zlib.DEFLATED, -15); open(name, 'wb').write(json.dumps(head, separators=(',', ':')).encode() + b'\n' + c.compress(np.stack([w & 255, w >> 8], 1).astype(np.uint8).tobytes() + kind.tobytes()) + c.flush()); return changed, n - int(keep.sum())
flatter = level(f'{site}/cliffs.bin')
# ---- pillars: under a bridge every 34 m, every 48 m where it is high; none on a road, a track or in the way of a street's lanes
low_ = [(shapely.LineString(np.c_[R.xy][a:b]), float(R.wide[a:b].max()) / 2 + 1.6, R, a) for R in ROADS for a, b in runs(R.kind != 9) if b - a > 1]; S = shapely.STRtree([v[0] for v in low_]); rows = 0
land = [np.cumsum(np.array(r, float).reshape(-1, 2), 0) / 10 for v in json.load(open(f'{site}/base.json'))['land'] for r in (v if isinstance(v[0], list) else [v])[:1]]; land = shapely.STRtree(shapely.make_valid(np.array([shapely.Polygon(r) for r in land if len(r) > 3], object)))
for R in ROADS:
    free = R.up & ~R.on & ~spanned(R.xy) & (R.h > 4)
    for a, b in runs(free):
        want = R.s[a] + 14
        for e in range(a, b):
            if R.s[e] < want: continue
            x, y = R.xy[e]; h = R.h[e]; w0, w1 = R.half[e, 1], R.half[e, 0]; mid = (w1 - w0) / 2; half = (w0 + w1) / 2; n = np.array([-R.d[e, 1], R.d[e, 0]]); cx, cy = np.array([x, y]) + n * mid; spots = [0.] if half < 4.6 else [-half * .62, half * .62]; bad = False
            for o in spots:
                pt = shapely.Point(cx + n[0] * o, cy + n[1] * o)
                for k in S.query(pt, 'dwithin', 14.):
                    l, wide, Q, a0 = low_[k]
                    if l.distance(pt) < wide and Q.h[min(len(Q.h) - 1, a0 + int(np.searchsorted(Q.s[a0:] - Q.s[a0], l.project(pt))))] < h - 3: bad = True
                bad = bad or len(R_.query(pt, 'dwithin', 4.5)) > 0 or any(BELOW.geometries[k].distance(pt) < HALF[k] + .8 for k in BELOW.query(pt, 'dwithin', 9.))
            if bad: continue
            want = R.s[e] + (48 if h > 20 else 34); wet = not len(land.query(shapely.Point(x, y), 'intersects')); i, j = home(cx, cy); turn = math.atan2(n[1], n[0]); tile(cx, cy)[2].append([[W(cx - i * TILE), W(cy - j * TILE), round(turn / math.pi * 128), W(h), W(half), int(wet)], [W(o) for o in spots]]); rows += 1
# ---- the files
def pack(t): c = zlib.compressobj(9, zlib.DEFLATED, -15); return base64.b64encode(c.compress(bytes(write(*t))) + c.flush()).decode()
known = np.unique(np.floor(np.concatenate([R.xy for R in ROADS if (~np.isnan(R.z)).any()]) / TILE).astype(int), axis=0); seen = {tuple(v) for v in known.tolist()}; steel = set(raised['steel']); left = 0
for k in list(raised['tiles']):
    i, j = map(int, k.split('_'))
    if (i, j) in seen: del raised['tiles'][k]; raised['tones'].pop(k, None)
    else: left += 1
for (i, j), t in sorted(new.items()): raised['tiles'][f'{i}_{j}'] = pack(t); raised['tones'][f'{i}_{j}'] = '8c' * len(t[0])
far = lambda p: (math.floor(p[len(p) // 4 * 2] / TILE), math.floor(p[len(p) // 4 * 2 + 1] / TILE)) not in seen
raised['above'] = [p for p in raised['above'] if far(p)] + above; raised['banks'] = banks
for n, b in enumerate(raised['great']):
    if f'span{n}' in J: b['high'] = [round(float(v), 2) for v in J[f'span{n}']]
text = json.dumps(raised, separators=(',', ':')); open(f'{site}/raised.json', 'w').write(text)
# highways.json: a lane that is raised now, in part or as a whole, goes; its rest comes back
P = np.concatenate([np.c_[R.xy, R.d][~np.isnan(R.xy[:, 0]) & (R.up.any() or (R.kind == 1).any())] for R in ROADS]); T = cKDTree(P[:, :2]); gone = 0
for k, v in highways.items():
    if '_' not in k: continue
    i, j = map(int, k.split('_')); keep = []
    for l in v:
        q = np.cumsum(np.array(l[2:], float).reshape(-1, 2), 0) / 10 + (i * SQUARE, j * SQUARE); t = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; s = np.linspace(0, t[-1], max(3, int(t[-1] / 25))); m = np.c_[np.interp(s, t, q[:, 0]), np.interp(s, t, q[:, 1])]; d, n = T.query(m); c = np.abs((norm(np.gradient(m, axis=0)) * P[n, 2:]).sum(1)); hit = ((d < 4) & (c > .9)).mean()
        if hit > .8: gone += 1
        else: keep.append(l)
    highways[k] = keep + flat.pop(k, [])
highways.update(flat); open(f'{site}/highways.json', 'w').write(json.dumps(highways, separators=(',', ':')))
print(f'{opened} times a bank was opened for a street; {len(new)} squares written, {left} left as they were, {rows} rows of pillars, {len(banks)} squares with banks ({sum(map(len, banks.values())) // 1024} KB), raised.json {len(text) // 1024} KB; {gone} ground lanes taken out; cliffs.bin: {flatter[0]} places level now, {flatter[1]} squares gone')
