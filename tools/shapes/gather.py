"""Puts every building of today's city together: its roof pieces, their height, and how far down the wall under each edge goes.

usage: python3 tools/shapes/gather.py OLD <data/metro>/tracks.json      after model.py; writes $PHOTO_WORK/shapes/city.npz
OLD is a copy of site/data from before pack.py first ran (see there); its b/ and m/ hold the towers that are newer than the city's own files.

A building comes from the 2014 model where that still fits today's footprint and height. Otherwise it is the footprint at its recorded height, or, for newer
towers, the blocks volunteers drew. Buildings on railroad tracks are left out, and so are those that landmarks.json draws.
  city.npz: per building foot (row in foot.pkl or below 0), src (0 model, 1 footprint, 2 volunteers only, 3 the same but on top of another), base, year, garage, np (number of pieces);
            per piece top, n (corners; negative: clockwise); per corner xy, low (foot of the wall under the edge that starts here; nan: no wall)
"""
import base64
import glob
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
import shapely

from model import AREAS, RAW, W, load, newell

WRONG = [(40.7549, -73.97303)]   # Lexington Hotel: 107 m in the model and 99 m in the scan, but 160 m on OpenStreetMap
MIX = np.array([1000003, 998244353, 1000000007, 67867967, 179424673, 49979687], np.uint64)


def keys(*columns):
    """One number for each row of whole numbers, to match edges by."""
    h = np.zeros(len(columns[0]), np.uint64)
    for m, v in zip(MIX, columns): h = (h ^ (v.astype(np.int64).astype(np.uint64) * m)) * np.uint64(0x9E3779B97F4A7C15); h ^= h >> np.uint64(29)
    return h


def pieces(area):
    """Roof faces of one delivery area. A wall belongs to the roof edge it hangs from: same two corners, same height, same building."""
    d = load(area); N = newell(d); A = np.linalg.norm(N, axis=1); up = N[:, 2] / np.maximum(A, 1e-9); r, X, bl = d['ring'], d['xyz'], d['bld']; F = len(r) - 1; b = np.repeat(np.arange(len(bl) - 1), np.diff(bl))
    lo, hi = np.minimum.reduceat(X[:, 2], r[:-1]), np.maximum.reduceat(X[:, 2], r[:-1]); base = np.minimum.reduceat(lo, bl[:-1]); wall = abs(up) < .05; roof = ~wall & (hi - base[b] >= .05) & (A > .3)
    face = np.repeat(np.arange(F), np.diff(r)); last = np.zeros(len(X), bool); last[r[1:] - 1] = True; s = np.flatnonzero(~last); q = np.round(X * 20).astype(np.int64); f = face[s]
    swap = (q[s, 0] > q[s + 1, 0]) | ((q[s, 0] == q[s + 1, 0]) & (q[s, 1] > q[s + 1, 1])); a, c = np.where(swap, s + 1, s), np.where(swap, s, s + 1); edge = keys(q[a, 0], q[a, 1], q[c, 0], q[c, 1], q[a, 2], b[f])
    top = wall[f] & (abs(X[s, 2] - X[s + 1, 2]) < .03) & (X[s, 2] > hi[f] - .03) & (hi[f] - lo[f] > .05); k, foot = edge[top], lo[f[top]]; o = np.lexsort((foot, k)); k, foot = k[o], foot[o]
    e = roof[f]; at = np.minimum(np.searchsorted(k, edge[e]), len(k) - 1); low = np.where(k[at] == edge[e], foot[at], np.nan); start, f = s[e], f[e]; n = np.bincount(f, minlength=F); R = np.flatnonzero(n); o = np.argsort(f, kind='stable')
    return dict(b=b[R], top=(lo[R] + hi[R]) / 2, n=n[R], xy=X[start[o], :2], low=low[o], base=base, ccw=N[R, 2] > 0)


def tracks(old, rails):
    """Strips that buildings must stay off, and the height of the rails there."""
    net = json.load(open(f'{old}/network.json')); N = net['nodes']; strip, high = [], []
    for lanes, _, ids in net['tracks']:
        half = 8.6 if lanes == 4 else 4.4
        for a, b in zip(ids, ids[1:]): h = min(N[a * 3 + 2], N[b * 3 + 2]) / 10; strip.append(shapely.LineString([(N[a * 3] / 10, N[a * 3 + 1] / 10), (N[b * 3] / 10, N[b * 3 + 1] / 10)]).buffer(half + (1 if h > .4 else .3), cap_style='flat')); high.append(h)
    for t in json.load(open(rails))['tracks']:
        if t.get('tunnel') in (None, 'no') and len(t['line']) > 1: strip.append(shapely.LineString([((x + 73.95) * 84478, (y - 40.73) * 111049) for x, y in t['line']]).buffer(3.5, cap_style='flat')); high.append(-1e3)
    return np.array(strip), np.array(high)


def drawn(old):
    """What the map drew in the city before: outlines, heights and feet."""
    city = shapely.from_wkb(open(f'{RAW}/nyc.wkb', 'rb').read()); shapely.prepare(city); P, H, L = [], [], []
    for f in glob.glob(f'{old}/b/*.json'):
        for rows in json.load(open(f)).values():
            for b in rows:
                if len(b) >= 8: P.append(shapely.Polygon(np.reshape(b[2:], (-1, 2)).cumsum(0) / 10)); H.append(b[0] / 10); L.append(b[1] / 10)
    for f in glob.glob(f'{old}/m/*.json'):
        for k, (boxes, shapes) in json.load(open(f)).items():
            i, j = map(int, k.split('_'))
            if not city.intersects(shapely.box(i * 2000, j * 2000, i * 2000 + 2000, j * 2000 + 2000)): continue
            r = np.frombuffer(base64.b64decode(boxes), [('x', '<u2'), ('y', '<u2'), ('w', 'u1'), ('d', 'u1'), ('a', 'u1'), ('h', 'u1')]); x, y = (i + r['x'] / 65535) * 2000, (j + r['y'] / 65535) * 2000; ok = shapely.contains_xy(city, x, y); r, x, y = r[ok], x[ok], y[ok]
            w, d, a = r['w'] * .2, r['d'] * .2, r['a'] * np.pi / 256; c, n = np.cos(a), np.sin(a)
            if len(r): P += list(shapely.polygons(np.stack([np.c_[x + u * w * c - v * d * n, y + u * w * n + v * d * c] for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 1))); H += (r['h'] * .25).tolist(); L += [0] * len(r)
            v = np.frombuffer(base64.b64decode(shapes), '<u2'); o = 0
            while o < len(v):
                h, n = v[o] / 10, int(v[o + 1]); p = shapely.Polygon(v[o + 2:o + 2 + 2 * n].astype(np.int16).reshape(-1, 2) / 4 + (i * 2000 + 1000, j * 2000 + 1000)); o += 2 + 2 * n
                if city.contains(p.centroid): P.append(p); H.append(h); L.append(0)
    return shapely.make_valid(np.array(P)), np.array(H), np.array(L)


def outline(q, foot):
    """A polygon as one ring, with a slit to each courtyard as in the city's model, and the foot of the wall under each edge (none along slits)."""
    q = shapely.Polygon(q.exterior, [r for r in q.interiors if shapely.Polygon(r).area > 6]); a = np.array(q.exterior.coords)[:-1]
    for hole in q.interiors:
        b = np.array(hole.coords)[:-1]; far = np.hypot(*(a[:, None] - b[None]).transpose(2, 0, 1)); i, j = np.unravel_index(far.argmin(), far.shape)
        if shapely.LinearRing(b).is_ccw == q.exterior.is_ccw: b = b[::-1]; j = len(b) - 1 - j
        a = np.concatenate([a[:i + 1], b[j:], b[:j + 1], a[i:]])
    after = np.roll(a, -1, 0); low = np.full(len(a), float(foot))
    if len(q.interiors): there = {tuple(np.round((*u, *v), 2)) for u, v in zip(a, after)}; low[[tuple(np.round((*v, *u), 2)) in there for u, v in zip(a, after)]] = np.nan
    return a, low, len(a) * (1 if np.sum(a[:, 0] * after[:, 1] - after[:, 0] * a[:, 1]) > 0 else -1)


if __name__ == '__main__':
    old, rails = sys.argv[1:3]; t = time.time(); say = lambda *a: print(round(time.time() - t), 's', *a, flush=True); m = np.load(f'{W}/match.npz'); f = pd.read_pickle(f'{RAW}/foot.pkl'); G = shapely.make_valid(shapely.from_wkb(f.g.values)); area = m['area']
    h = pd.to_numeric(f.height_roof, errors='coerce').values * .3048; year = pd.to_numeric(f.construction_year, errors='coerce').fillna(0).to_numpy(int, copy=True); code = f.feature_code.astype(str).values
    keep = np.isin(code, ['2100', '5110', '1004']) & (area >= 18) & (h >= 1.5)   # buildings, garages, and tanks
    strip, high = tracks(old, rails); i, j = shapely.STRtree(strip).query(G, predicate='intersects'); on = np.zeros(len(G), bool); on[i[h[i] > high[j] - 3]] = True; keep &= ~on
    marks = shapely.STRtree(shapely.convex_hull(np.array([shapely.MultiPoint(np.reshape(k['v'], (-1, 3))[:, :2] / 10 + (k['x'] / 10, k['y'] / 10)) for k in json.load(open(f'{old}/landmarks.json'))])))
    i, j = marks.query(G, predicate='intersects'); inside = shapely.area(shapely.intersection(G[i], marks.geometries[j])) > .6 * np.maximum(area[i], 1); gone = np.zeros(len(G), bool); gone[i[inside]] = True; keep &= ~gone; say(keep.sum(), 'buildings;', on.sum(), 'on tracks and', gone.sum(), 'under landmarks left out')

    # The model stands where its height is about the recorded one; before 2013 a larger difference is more likely a machine room counted or not.
    top = m['top'] - m['base']; off = abs(top - h); same = keep & (m['iou'] > .7) & ((off < np.maximum(3.5, .15 * h)) | (year < 2013) & (off < np.maximum(8, .35 * h))); P, H, L = drawn(old); middle = shapely.point_on_surface(P)
    # Some were rebuilt while the records still describe the old building. Volunteers know most new towers: they replace a model they cover, and stand on top of one they only touch.
    was = np.maximum(top, h); tall = np.flatnonzero(H > 30); i, j = shapely.STRtree(G).query(middle[tall], predicate='within'); peak = np.zeros(len(G)); np.maximum.at(peak, j, H[tall[i]]); up = same[j] & (peak[j] > 1.25 * was[j]); i, j = tall[i[up]], j[up]
    share = shapely.area(shapely.intersection(P[i], G[j])); cover = np.bincount(j, share, len(G)) / area; cover[shapely.STRtree(G).query(shapely.points([((x + 73.95) * 84478, (y - 40.73) * 111049) for y, x in WRONG]), predicate='within')[1]] = -1
    same[cover > .6] = False; year[cover > .6] = 2025; added = i[(cover[j] >= 0) & (cover[j] <= .6) & (H[i] > 1.25 * was[j]) & (share > .6 * shapely.area(P[i]))]; say(same.sum(), 'from the model,', (keep & ~same).sum(), 'others, of which', (cover > .6).sum(), 'rebuilt;', len(added), 'towers on top')
    new = np.flatnonzero(keep & ~same); i, j = shapely.STRtree(P).query(G[new], predicate='intersects'); inside = shapely.within(middle[j], G[new][i]); blocks = {}
    for a, b in zip(i[inside], j[inside]):
        if H[b] > 2: blocks.setdefault(a, []).append(b)
    rows = []   # (row in foot.pkl or below 0, [(polygon, top, foot)])
    for a, k in enumerate(new):
        l = blocks.get(a, []); peak = max((H[b] for b in l), default=0); better = l and (peak > max(30, h[k] * 1.1) or len(l) > 1 and peak > .8 * h[k]) and sum(P[b].area for b in l) > .5 * area[k]
        rows.append((k, [(P[b], H[b], L[b]) for b in l] if better else [(G[k], h[k], 0.)]))
    known = np.zeros(len(P), bool); mark = known.copy(); mark[added] = True; known[shapely.STRtree(G[keep | on | gone]).query(middle, predicate='within')[0]] = True; known[marks.query(middle, predicate='within')[0]] = True
    for b in np.flatnonzero((~known | mark) & (shapely.area(P) > 40)): rows.append((-2 if mark[b] else -1, [(P[b], H[b], L[b])]))

    with ProcessPoolExecutor(3) as pool: models = list(pool.map(pieces, AREAS))
    say('model read'); out = {k: [] for k in ('foot', 'base', 'np', 'top', 'n', 'xy', 'low', 'src')}; runs = lambda a, b: np.concatenate([np.arange(p, q) for p, q in zip(a, b)])
    def add(**v): [out[k].append(np.asarray(v[k])) for k in out]
    for number, d in zip(AREAS, models):
        w = np.flatnonzero(same & (m['da'] == number)); w = w[np.argsort(m['n'][w])]; first, end = np.searchsorted(d['b'], m['n'][w]), np.searchsorted(d['b'], m['n'][w], 'right'); ok = end > first; w, first, end = w[ok], first[ok], end[ok]
        p = runs(first, end); at = np.r_[0, np.cumsum(d['n'])]; c = runs(at[p], at[p + 1]); base = d['base'][d['b'][p]]
        add(foot=w, base=m['base'][w], np=end - first, top=d['top'][p] - base, n=d['n'][p] * np.where(d['ccw'][p], 1, -1), xy=d['xy'][c], low=d['low'][c] - np.repeat(base, d['n'][p]), src=np.zeros(len(w), np.int8))
    foot, count, tops, rings = [], [], [], []
    for k, l in rows:
        own = [(z, outline(q, low)) for g, z, low in l for q in shapely.get_parts(shapely.simplify(g, .15)) if q.geom_type == 'Polygon' and q.area >= 8]
        if own: foot.append(k); count.append(len(own)); tops += [z for z, _ in own]; rings += [r for _, r in own]
    add(foot=foot, base=np.full(len(foot), np.nan), np=count, top=tops, n=[r[2] for r in rings], xy=np.concatenate([r[0] for r in rings]), low=np.concatenate([r[1] for r in rings]), src=np.select([np.array(foot) >= 0, np.array(foot) == -1], [1, 2], 3).astype(np.int8))
    out = {k: np.concatenate(v) for k, v in out.items()}; foot = out['foot']; np.savez(f'{W}/city.npz', **out, year=np.where(foot >= 0, year[foot], 2025), garage=(foot >= 0) & (code[foot] == '5110')); say(len(foot), 'buildings,', len(out['top']), 'roofs,', len(out['xy']), 'corners')
