"""Measures every tree of the city in the laser scan of 2017: how high its crown reaches, where it starts, how wide it is, and how far its middle stands from the trunk. Writes that behind the byte for size and kind.

usage: python3 tools/trees/crowns.py measure WORK site/data [square ...]     (needs numpy, scipy, numba, laspy[lazrs], pyproj, urllib3, opencv; about 30 GB pass through, half an hour on four cores; goes on after a stop)
       python3 tools/trees/crowns.py collect WORK crowns.npz                 all squares in one file
       python3 tools/trees/crowns.py put crowns.npz site/data                writes them into t/, a minute; run it once on trees that carry no measures yet (squares that do are left alone), and after it the steps that take trees away or plant some (grounds, waterside, tracks, inside, ashore ...)
       python3 tools/trees/crowns.py outside WORK site/data [square ...]     the same for New Jersey and Nassau, from the federal scans (tools/suburbs/roof-scan.py says which), an hour and a half for all, nearest first
       python3 tools/trees/crowns.py pack WORK outside.npz                   and
       python3 tools/trees/crowns.py put-outside outside.npz site/data       their trees as files of their own, z/, which city.js takes instead of planting trees from the photo

Measured, in the city: its scan was flown in May 2017, with leaves on, and levels 7 and 8 of it (tools/shapes/scan.py says whose it is) hold three to four points to a square metre. A square metre belongs to trees where the highest
point is more than 2.5 m over the ground, no building of the map stands there, and light went on through it, as it does through leaves and not through roofs and trucks. Every top in this picture of the leaves is a tree, and has all that
lies downhill from it. A tree's width is that of a circle as large as what it got, its top the 95th hundredth of the heights there, the foot of its crown the 5th of all points in the leaves. So where crowns grow into each other,
where one ends and the other begins is worked out, not seen. Trees in the sidewalk stand where the city's list has them and take the top nearest to the trunk: how far off the middle of the crown is, is the way they lean.
All others were an invented grid inside the leaves before; now each stands under the middle of its crown, and has the kind that the grid had there. Trees in the sidewalk that the scan does not show are drawn small: planted since, or young then.
Outside the city the scans are from March and April (2014, around Paterson 2017), before the leaves: branches let most of the light through. Where hardly any came down, the tree is an evergreen; the other kinds are made up, by size.
Growth since is left out.
"""
import glob
import io
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Pool

import numba
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..'), os.path.join(HERE, '../shapes'), os.path.join(HERE, '../roofs'), HERE]
from scipy.spatial import cKDTree
from tight import HIGH, WIDE, felled, trees  # noqa: E402

CELL, STEP, RIM = 2000, 2000 / 4096, 16; N = CELL + 2 * RIM   # metres; a pixel is one metre


@numba.njit(cache=True)
def paint(top, many, soft, low, X, Y, Z, kind, back, backs):
    """The highest point of each square metre, how many first points it has and how many of those went on; and the ground on 2 m."""
    for n in range(len(X)):
        a, b = int(np.floor(X[n])), int(np.floor(Y[n]))
        if a < 0 or b < 0 or a >= N or b >= N: continue
        if kind[n] == 2: low[b // 2, a // 2] = min(low[b // 2, a // 2], Z[n])
        elif kind[n] == 1:
            if back[n] == 1:
                many[b, a] += 1; soft[b, a] += backs[n] > 1; top[b, a] = max(top[b, a], Z[n])


@numba.njit(cache=True)
def tops(g):
    """Places higher than all within a reach that grows with their height: a large crown has many bumps, a small one a single top."""
    out = []
    for b in range(1, N - 1):
        for a in range(1, N - 1):
            h = g[b, a]
            if h < 3: continue
            r = min(.9 + .15 * h, 5.5); q = int(r); high = True
            for v in range(max(b - q, 0), min(b + q + 1, N)):
                for u in range(max(a - q, 0), min(a + q + 1, N)):
                    if (u - a) ** 2 + (v - b) ** 2 <= r * r and (g[v, u] > h or g[v, u] == h and (v < b or v == b and u < a)): high = False; break
                if not high: break
            if high: out.append((a, b))
    return out


@numba.njit(cache=True)
def flood(g, order, owner, X, Y, reach):
    """Every place of the crowns goes to the tree whose top one comes to by walking uphill; small tops of their own go to the nearest tree around."""
    n = len(order)
    for turn in range(40):
        left = 0; got = 0
        for q in order:
            b, a = q // N, q % N
            if owner[b, a] >= 0: continue
            best, whose = -1., -1
            for v in range(max(b - 1, 0), min(b + 2, N)):
                for u in range(max(a - 1, 0), min(a + 2, N)):
                    t = owner[v, u]
                    if t >= 0 and g[v, u] > best and (a - X[t]) ** 2 + (b - Y[t]) ** 2 < reach[t] ** 2: best, whose = g[v, u], t
            if whose >= 0: owner[b, a] = whose; got += 1
            else: left += 1
        if not got or not left: break


@numba.njit(cache=True)
def sums(leaf, owner, n):
    A, U, V = np.zeros(n), np.zeros(n), np.zeros(n); H = np.zeros((n, 90), np.int32)
    for b in range(N):
        for a in range(N):
            t = owner[b, a]
            if t >= 0: A[t] += 1; U[t] += a + .5; V[t] += b + .5; H[t, min(int(leaf[b, a] * 2), 89)] += 1
    return A, U, V, H


@numba.njit(cache=True)
def inside(owner, base, X, Y, Z, kind, n):
    H = np.zeros((n, 90), np.int32)
    for q in range(len(X)):
        a, b = int(np.floor(X[q])), int(np.floor(Y[q]))
        if kind[q] != 1 or a < 0 or b < 0 or a >= N or b >= N or owner[b, a] < 0: continue
        h = Z[q] - base[b, a]
        if h > 2.2: H[owner[b, a], min(int(h * 2), 89)] += 1
    return H


def hundredth(H, p):
    """The height below which a share p of what a tree got lies, from counts in steps of half a metre."""
    c = np.cumsum(H, 1); want = c[:, -1:] * p; k = (c >= np.maximum(want, 1e-9)).argmax(1); r = np.arange(len(H)); before = np.where(k > 0, c[r, k - 1], 0); return (k + (want[:, 0] - before) / np.maximum(H[r, k], 1)) / 2


def cloud(i, j, threads):
    import laspy
    import scan
    m = np.array([(x, y) for x in (-RIM, 1000, CELL + RIM) for y in (-RIM, 1000, CELL + RIM)], float) + (i * CELL, j * CELL); u = np.array(scan.TO_UTM.transform(m[:, 0] / 84478 - 73.95, m[:, 1] / 111049 + 40.73)).T; c = u.mean(0); A = np.linalg.lstsq(np.c_[u - c, np.ones(9)], m - (i * CELL - RIM, j * CELL - RIM), rcond=None)[0]
    def one(k):
        q = laspy.read(io.BytesIO(scan.get(f'ept-data/{k}.laz'))); x, y = np.asarray(q.x) - c[0], np.asarray(q.y) - c[1]; X, Y = x * A[0, 0] + y * A[1, 0] + A[2, 0], x * A[0, 1] + y * A[1, 1] + A[2, 1]; kind = np.asarray(q.classification).astype(np.uint8)
        s = (X >= 0) & (Y >= 0) & (X < N) & (Y < N) & ((kind == 1) | (kind == 2)); return X[s].astype(np.float32), Y[s].astype(np.float32), np.asarray(q.z)[s].astype(np.float32), kind[s], np.asarray(q.return_number)[s].astype(np.uint8), np.asarray(q.number_of_returns)[s].astype(np.uint8)
    parts = list(threads.map(one, scan.pieces(*u.min(0), *u.max(0), 8))); return [np.concatenate(v) for v in zip(*parts)]


def listed(site, i, j, packs={}):
    f = f'{site}/t/{i // 6}_{j // 6}.json'
    if f not in packs:
        if len(packs) > 3: packs.pop(next(iter(packs)))
        packs[f] = json.load(open(f)) if os.path.exists(f) else {}
    v = packs[f].get(f'{i}_{j}'); return felled(v) if v else (np.zeros(0, int),) * 3


def leaves(X, Y, Z, kind, back, backs, roof):
    """A picture of the crowns, metres over the ground, 0 elsewhere, and the ground."""
    import cv2
    from scipy.ndimage import median_filter, minimum_filter
    top, many, soft, low = np.full((N, N), -99, np.float32), np.zeros((N, N), np.float32), np.zeros((N, N), np.float32), np.full((N // 2, N // 2), 999, np.float32); paint(top, many, soft, low, X, Y, Z, kind, back, backs); wide = 5
    while (low > 900).any() and wide < 260: near = minimum_filter(low, wide); low = np.where(low > 900, near, low); wide *= 2
    base = cv2.resize(median_filter(minimum_filter(low, 5)[::2, ::2], 5), (N, N), interpolation=cv2.INTER_LINEAR); ones = np.ones((3, 3), np.uint8)
    top = np.where(many > 0, top, cv2.dilate(top, ones)); leaf = top - base; box = lambda v: cv2.boxFilter(v, -1, (5, 5), normalize=False); through = box(soft) / np.maximum(box(many), 1)
    edge = cv2.dilate(roof.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0; leaf[(leaf < 2.5) | (leaf > 38) | (through < np.where(edge, .62, .28)) | roof] = 0; solid = cv2.morphologyEx((leaf > 0).astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)); return np.where(solid > 0, leaf, 0).astype(np.float32), base.astype(np.float32)


NEAR = np.array([[0, .9, .92, .9, 0], [.9, .97, .98, .97, .9], [.92, .98, 1, .98, .92], [.9, .97, .98, .97, .9], [0, .9, .92, .9, 0]])   # rather right above the trunk than beside it


def measure(X, Y, leaf, base, points, light=None):
    """The trees that stand in the sidewalk at (X, Y), and all others that show: x, y, top, foot of the crown, half the width, and the distance of the middle from the trunk in x and y, in metres; top 0 where none is seen."""
    import cv2
    n = len(X); g = cv2.GaussianBlur(leaf, (0, 0), 1.1) * (leaf > 0); peak = np.array(tops(g), float).reshape(-1, 2); h = g[peak[:, 1].astype(int), peak[:, 0].astype(int)]
    # A tree on the list takes the top above or beside its trunk, the nearest pairs first; where there is none of its own, but leaves, it gets its share of the crown there.
    known = cKDTree(np.c_[X, Y]) if n else None; mark = np.c_[X, Y].astype(float); high = np.zeros(n); taken = np.zeros(len(peak), bool)
    if n:
        d, near = known.query(peak, k=3, distance_upper_bound=6); d, near = d.reshape(len(peak), -1), near.reshape(len(peak), -1); has = np.zeros(n, bool); q, c = np.nonzero(d < 1.2 + .17 * h[:, None])
        for e in np.argsort(d[q, c]):
            a, t = q[e], near[q[e], c[e]]
            if not taken[a] and not has[t]: taken[a] = has[t] = True; mark[t] = peak[a]; high[t] = h[a]
        for t in np.flatnonzero(~has):
            a, b = int(np.clip(X[t], 3, N - 4)), int(np.clip(Y[t], 3, N - 4)); w = g[b - 2:b + 3, a - 2:a + 3] * NEAR; e = int(w.argmax())
            if (w > 0).sum() > 3: high[t] = w.max(); mark[t] = a - 2 + e % 5, b - 2 + e // 5
        # tops right beside those trees belong to them
        on = np.flatnonzero(high > 0); d, near = cKDTree(mark[on]).query(peak) if len(on) else (np.full(len(peak), 99.), None); taken |= d < .10 * h + .6
    mark = np.r_[mark, peak[~taken]]; high = np.r_[high, h[~taken]]; many = len(mark); X, Y = np.r_[X, peak[~taken, 0] + .5], np.r_[Y, peak[~taken, 1] + .5]; owner = np.full((N, N), -1, np.int32); live = high > 0
    for t in np.flatnonzero(live)[::-1]: owner[int(mark[t, 1]), int(mark[t, 0])] = t
    order = np.flatnonzero(leaf.ravel() > 0); order = order[np.argsort(-g.ravel()[order], kind='stable')]; flood(g, order, owner, mark[:, 0], mark[:, 1], np.minimum(3 + .38 * high, 13)); A, U, V, H = sums(leaf, owner, many); deep = np.zeros(many)
    thick = cv2.distanceTransform((leaf > 0).astype(np.uint8), cv2.DIST_L2, 3); at = owner >= 0; np.maximum.at(deep, owner[at], thick[at]); seen = live & (A >= 5) & (deep >= 1.4)
    A = np.maximum(A, 1); U, V, R = U / A, V / A, np.sqrt(A / np.pi); T = np.where(seen, hundredth(H, .95), 0); foot = np.where(seen, hundredth(inside(owner, base, points[0], points[1], points[2], points[3], many), .05), 0)
    X[n:], Y[n:] = U[n:], V[n:]; out = np.c_[X, Y, T, foot, R * seen, (U - X) * seen, (V - Y) * seen]; return out if light is None else (out, np.bincount(owner[at], light[at], many) / A)


def square(k):
    import cv2
    i, j = map(int, k.split('_')); f = f'{WORK}/{k}.npz'
    if os.path.exists(f): return k, 0, 0
    t = time.time(); x, y, kind = listed(SITE, i, j); n = len(x); more = [listed(SITE, i + a, j + b) + (a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b]
    with ThreadPoolExecutor(16) as threads: points = cloud(i, j, threads)
    global roofs; roof = np.zeros((N, N), bool)
    if roofs is None: from common import Roofs; roofs = Roofs(SITE)
    if roofs.raw(i, j): own, _ = roofs.square(i, j); roof[RIM:-RIM, RIM:-RIM] = cv2.erode((own > 0).astype(np.uint8), np.ones((3, 3), np.uint8)).reshape(CELL, 2, CELL, 2).min((1, 3)) > 0
    street = kind & 128 > 0; X, Y, old, was = [x[street] * STEP + RIM], [y[street] * STEP + RIM], [np.c_[x, y] * STEP + RIM], [kind]
    for u, v, w, a, b in more: p, q = u * STEP + a * CELL + RIM, v * STEP + b * CELL + RIM; near = (p > 0) & (q > 0) & (p < N) & (q < N); s = near & (w & 128 > 0); X.append(p[s]); Y.append(q[s]); old.append(np.c_[p, q][near]); was.append(w[near])
    leaf, base = leaves(*points, roof); many = sum(map(len, X)); own = int(street.sum()); out = measure(np.concatenate(X), np.concatenate(Y), leaf, base, points)
    # The others only where the city's map of leaves had trees too, which keeps out scaffolds, cranes and masts; the kind is that of the tree that stood there.
    new = out[many:]; new = new[(new[:, 2] > 0) & (new[:, :2] >= RIM).all(1) & (new[:, :2] < RIM + CELL).all(1)]; kinds = np.zeros(0, np.uint8)
    if len(new) and len(np.concatenate(old)): d, near = cKDTree(np.concatenate(old)).query(new[:, :2]); keep = d < new[:, 4] + 3; new = new[keep]; kinds = (np.concatenate(was)[near[keep]] >> 4 & 7).astype(np.uint8)
    else: new = new[:0]
    new[:, :2] -= RIM; np.savez_compressed(f + '.t.npz', x=x[street].astype(np.uint16), y=y[street].astype(np.uint16), street=out[:own, 2:].astype(np.float32), new=new[:, :5].astype(np.float32), kind=kinds, cover=(leaf[RIM:-RIM, RIM:-RIM] > 0).mean(), leaf=np.packbits(leaf[RIM:-RIM, RIM:-RIM] > 0)); os.replace(f + '.t.npz', f); return k, n, time.time() - t


# --- outside the city: New Jersey and Nassau ---
def federal(site, work):
    """tools/suburbs/roof-scan.py, which knows where the federal scans are and the outlines of the houses."""
    import importlib.util
    was = sys.argv; sys.argv = ['', f'{work}/federal', site]; s = importlib.util.spec_from_file_location('federal', os.path.join(HERE, '../suburbs/roof-scan.py')); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); sys.argv = was; return m


def bare(R, k):
    """The same picture of the crowns from scans flown in March and April: branches without leaves, between which much light goes down to the ground. The points of the deepest crowns too, and how much light reached the ground."""
    import cv2
    import laspy
    from scipy.ndimage import median_filter, minimum_filter
    i, j = map(int, k.split('_')); a, b = R.merc(i * CELL - RIM, j * CELL - RIM), R.merc((i + 1) * CELL + RIM, (j + 1) * CELL + RIM); best = None; roof = np.zeros((N, N), np.uint8); met = np.zeros((102, 102), bool)
    for name in R.SCANS:
        c = R.ABOUT[name]['boundsConforming']
        if not (a[0] < c[3] and b[0] > c[0] and a[1] < c[4] and b[1] > c[1]): continue
        P = []
        with ThreadPoolExecutor(16) as pool:
            for d in pool.map(lambda q: R.get(f'{name}/ept-data/{q}.laz'), R.nodes(name, (*a, *b))):
                if not d: continue
                l = laspy.read(io.BytesIO(d)); x, y = np.asarray(l.x), np.asarray(l.y); s = (x > a[0]) & (x < b[0]) & (y > a[1]) & (y < b[1])
                if s.any(): P.append(np.c_[(np.degrees(x[s] / R.R) + 73.95) * 84478 - i * CELL + RIM, (np.degrees(2 * np.arctan(np.exp(y[s] / R.R)) - np.pi / 2) - 40.73) * 111049 - j * CELL + RIM, np.asarray(l.z)[s], np.asarray(l.classification)[s], np.asarray(l.return_number)[s], np.asarray(l.number_of_returns)[s]].astype(np.float32))
        P = np.concatenate(P) if P else np.zeros((0, 6), np.float32); ground = np.isin(P[:, 3], R.SCANS[name]); s = (P[:, 0] >= 0) & (P[:, 1] >= 0) & (P[:, 0] < N) & (P[:, 1] < N); P, ground = P[s], ground[s]; cell = (P[:, 1] / 20).astype(int) * 102 + (P[:, 0] / 20).astype(int); fresh = ~met.ravel()[cell]   # a later scan only fills the holes of the first
        met.ravel()[cell] = True; best = (P, ground) if best is None else (np.r_[best[0], P[fresh]], np.r_[best[1], ground[fresh]])
        if met.mean() > .995: break
    if best is None or len(best[0]) < 1e5: return None
    P, ground = best; s = (P[:, 0] >= 0) & (P[:, 1] >= 0) & (P[:, 0] < N) & (P[:, 1] < N) & (ground | np.isin(P[:, 3], (1, 3, 4, 5, 17))); P, ground = P[s], ground[s]
    for text in R.texts(k).values():
        bx, sh = R.houses(text); c, n = np.cos(bx[:, 4]), np.sin(bx[:, 4])
        for q in [*np.stack([np.c_[bx[:, 0] + p * bx[:, 2] * c - q * bx[:, 3] * n, bx[:, 1] + p * bx[:, 2] * n + q * bx[:, 3] * c] for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 1), *sh]: cv2.fillPoly(roof, [np.round((q + RIM) * 16).astype(np.int32)], 1, shift=4)
    low = np.full((N // 2, N // 2), 999, np.float32); np.minimum.at(low.ravel(), (P[ground, 1] // 2).astype(int) * (N // 2) + (P[ground, 0] // 2).astype(int), P[ground, 2]); dry = cv2.resize(cv2.dilate((low < 900).astype(np.uint8), np.ones((13, 13), np.uint8)), (N, N), interpolation=cv2.INTER_NEAREST); wide = 5   # no ground within 12 m: water, with ships and piers
    while (low > 900).any() and wide < 260: near = minimum_filter(low, wide); low = np.where(low > 900, near, low); wide *= 2
    q, w = np.nonzero(roof[::3, ::3]); s = ~within(np.c_[w * 3. - RIM + i * CELL, q * 3. - RIM + j * CELL]); whole = met[q[s] * 3 // 20, w[s] * 3 // 20].mean() if s.sum() > 200 else 1.   # how much of the land outside the city the scan covers, going by the houses
    base = cv2.resize(median_filter(minimum_filter(low, 5)[::2, ::2], 5), (N, N), interpolation=cv2.INTER_LINEAR); at = P[:, 1].astype(int) * N + P[:, 0].astype(int); h = P[:, 2] - base.ravel()[at]; first = P[:, 4] == 1; count = lambda s: cv2.boxFilter(np.bincount(at[s], minlength=N * N).reshape(N, N).astype(np.float32), -1, (5, 5), normalize=False)
    many = np.maximum(count(first), 1); down = count(first & (h < 1.5)) / many; through = down + count(first & (h >= 1.5) & (P[:, 5] > 1)) / many; top = np.zeros(N * N, np.float32); s = ~ground & (h < 40); np.maximum.at(top, at[s], h[s]); top = top.reshape(N, N)
    five = np.ones((5, 5), np.uint8); inner, rim = cv2.erode(roof, five) > 0, cv2.dilate(roof, five) > 0; leaf = np.where((dry > 0) & (top > 2.5) & (top < 38) & (through > np.where(inner, .35, np.where(rim, .7, .22))), top, 0).astype(np.float32); three = np.ones((3, 3), np.uint8)
    full = cv2.morphologyEx((leaf > 0).astype(np.uint8), cv2.MORPH_CLOSE, three); full = cv2.morphologyEx(full, cv2.MORPH_OPEN, three); leaf = np.where(full > 0, np.where(leaf > 0, leaf, cv2.dilate(leaf, three)), 0)
    return leaf, base.astype(np.float32), (P[:, 0], P[:, 1], P[:, 2], np.where(ground, 2, 1).astype(np.uint8)), down, whole


def within(P, city=[]):
    """Which places are in the five boroughs, by the outline in suburb-trees.js."""
    import re
    if not city: city.append(np.array(re.search(r'const CITY = \[([^\]]+)\]', open(os.path.join(HERE, '../../site/js/suburb-trees.js')).read())[1].split(','), float).reshape(-1, 2))
    inside = np.zeros(len(P), bool)
    for (ax, ay), (bx, by) in zip(city[0], np.roll(city[0], 1, 0)):
        if ay != by: inside ^= ((ay > P[:, 1]) != (by > P[:, 1])) & (P[:, 0] < ax + (bx - ax) * (P[:, 1] - ay) / (by - ay))
    return inside


def beyond(got, k):
    """The trees of a square outside the city, for its file. Measured: place, height, width, foot, and from how little light came down to the ground in March that some are evergreen. Made up: the other kinds, by size."""
    i, j = map(int, k.split('_')); new, light = got['new'].astype(float), got['light']; new[:, 4] += .35   # bare twigs then, leaves in summer
    high, half = new[:, 2], new[:, 4]; s = (high < most(half)) & ((high > 5) | (half > 2.6)) & (half > 1.6)   # not every shrub
    P = new[:, :2] + (i * CELL, j * CELL); inside = within(P)
    for a, b, c, d in DOCKS: s &= ~((P[:, 0] > a) & (P[:, 0] < c) & (P[:, 1] > b) & (P[:, 1] < d))
    s &= ~inside; new, light, high = new[s], light[s], high[s]; luck = (np.sin(new[:, 0] * 12.9898 + new[:, 1] * 78.233) * 43758.5453) % 1; sort = np.select([(light < .18) & (high > 6) & (new[:, 4] > 1.8) & (new[:, 4] < 4.8) & (high > 2.2 * new[:, 4]), high > 16, high > 9], [6, LARGE[(luck * len(LARGE)).astype(int)], MIDDLE[(luck * len(MIDDLE)).astype(int)]], SMALL[(luck * len(SMALL)).astype(int)])
    X, Y = (np.clip(np.floor(new[:, c] / STEP), 0, 4095).astype(np.int64) for c in (0, 1)); zero = np.zeros(len(new)); return trees(X, Y, sort << 4 | coded(sort, new[:, 2], new[:, 3], new[:, 4], zero, zero))


LARGE, MIDDLE, SMALL = np.array([1, 1, 5, 5, 5, 5, 4, 4, 0]), np.array([5, 5, 5, 2, 2, 4, 0, 0, 3, 1]), np.array([7, 7, 7, 2, 2, 0, 5, 3]); DOCKS = [[-17500, -7900, -16400, -4400], [-16400, -7900, -15900, -5500]]   # kinds as in tree-shapes.js, and the container docks of Newark and Elizabeth, as in suburb-trees.js


def outer(k):
    f = f'{WORK}/out/{k}.npz'; t = time.time()
    if os.path.exists(f): return k, 0, 0
    got = bare(FEDERAL, k)
    if got is None: return k, -1, 0
    leaf, base, points, down, whole = got; out, light = measure(np.zeros(0), np.zeros(0), leaf, base, points, down); s = (out[:, 2] > 0) & (out[:, :2] >= RIM).all(1) & (out[:, :2] < RIM + CELL).all(1); new = out[s, :5]; new[:, :2] -= RIM
    np.savez_compressed(f + '.t.npz', new=new.astype(np.float32), light=light[s].astype(np.float32), cover=(leaf > 0).mean(), whole=whole); os.replace(f + '.t.npz', f); return k, len(new), time.time() - t


FINE = 1.05 + 4.05 * (t := (np.arange(64) / 4 - .375) / 15) + 4.9 * t ** 3   # half crowns in metres: a sixteenth of the range, and quarters of it, as trees.js reads them


def coded(sort, top, foot, half, u, v):
    """The number behind a tree's place, without its kind: how high, how wide, where the crown starts, which way it leans."""
    big = (top - 1.2) / HIGH[sort]; at = np.abs(FINE - big[:, None]).argmin(1); big = FINE[at]; wide = np.clip(1 + np.round(np.log(np.maximum(half, .1) / (big * WIDE[sort]) / .5) / np.log(1.1)), 1, 15).astype(np.int64)
    low = np.clip(np.round(foot / top / .044), 0, 15).astype(np.int64); off = [np.clip(np.round(w / .8), -3, 3).astype(np.int64) & 7 for w in (u, v)]; return at >> 2 | (wide | low << 4 | off[0] << 8 | off[1] << 11 | (at & 3) << 14) << 8


def most(half): return 7 + 3.3 * half   # what is far higher than wide is the edge of a roof or a mast


def filled(new, kind, street, leaf):
    """In a wood many crowns have no top of their own, or run up slim between the others. Those get the width that belongs to their height; and where the leaves are still not covered, more trees stand, as wide as the gap and nearly as high as the next one."""
    import cv2
    if not len(new): return new, kind
    new = new.astype(float); deep = cv2.boxFilter(leaf.astype(np.float32), -1, (31, 31))[np.minimum(new[:, 1].astype(int), CELL - 1), np.minimum(new[:, 0].astype(int), CELL - 1)] > .6; new[:, 4] = np.where(deep, np.maximum(new[:, 4], (new[:, 2] - 6.9) / 3.3), new[:, 4]); fine = new[:, 2] < most(new[:, 4]); new, kind = new[fine], kind[fine]
    if not len(new): return new, kind
    drawn = np.zeros((CELL, CELL), np.uint8); disc = lambda x, y, r: cv2.circle(drawn, (int(x * 16 - 8), int(y * 16 - 8)), int(r * 16), 1, -1, shift=4); known = cKDTree(new[:, :2])
    for x, y, r in np.r_[new[:, [0, 1, 4]], street]: disc(x, y, r)
    for turn in range(3):
        far = cv2.distanceTransform((leaf > 0).astype(np.uint8) & (1 - drawn), cv2.DIST_L2, 5); b, a = np.nonzero((far >= 1.9) & (far >= cv2.dilate(far, np.ones((5, 5), np.uint8)))); more = []
        for q in np.argsort(-far[b, a]):
            if drawn[b[q], a[q]]: continue
            r = min(far[b[q], a[q]] * 1.3, 6); more.append((a[q] + .5, b[q] + .5, r)); disc(a[q] + .5, b[q] + .5, r)
        if not more: break
        more = np.array(more); d, near = known.query(more[:, :2]); s = d < 25; more, near = more[s], near[s]; top = np.minimum(new[near, 2] * .85, most(more[:, 2]) - .1); new = np.r_[new, np.c_[more[:, :2], top, top * .22, more[:, 2]]]; kind = np.r_[kind, kind[near]]
    return new, kind


def put(got, x, y, kind):
    """The trees of a square as they were measured. Those in the sidewalk stay where the city's list has them; the others, which were an invented grid inside the leaves, make way for the crowns that show."""
    street = kind & 128 > 0; where = {(a, b): n for n, (a, b) in enumerate(zip(got['x'].tolist(), got['y'].tolist()))}; at = np.array([where.get(p, -1) for p in zip(x[street].tolist(), y[street].tolist())], int); k = kind[street] & 255; sort = np.where(k >> 4 & 7 == 6, 3, k >> 4 & 7); m = got['street'][at].astype(float) if len(got['street']) else np.zeros((len(at), 5))
    seen = (at >= 0) & (m[:, 0] > 0); m[:, 0] = np.minimum(m[:, 0], most(m[:, 2])); m[:, 1] = np.minimum(m[:, 1], m[:, 0] * .5); k = np.where(seen, k & 240, np.where(at < 0, k, k & 240 | np.minimum(k & 15, 5))); k[seen] |= coded(sort[seen], *m[seen].T)   # not seen: planted since, or very small then; not in the file: moved since, stays as it was
    new = got['new'].astype(float); fine = (new[:, 2] > 0) & (new[:, 2] < most(new[:, 4])) & (cKDTree(np.c_[x, y][~street] * STEP).query(new[:, :2])[0] < np.minimum(new[:, 4] * .5 + 2.5, 6)) if (~street).any() else np.zeros(len(new), bool)   # only where the map of leaves had something: bridges and masts let light through too
    new, sort = new[fine], got['kind'][fine].astype(int); X, Y = (np.clip(np.floor(new[:, c] / STEP), 0, 4095).astype(np.int64) for c in (0, 1))
    import cv2; close = cv2.dilate(np.unpackbits(got['leaf'])[:250000].reshape(500, 500), np.ones((3, 3), np.uint8)); left = ~street & (close[(y * STEP / 4).astype(int), (x * STEP / 4).astype(int)] == 0)   # where the scan saw no leaves: planted since, in new parks for example
    zero = np.zeros(len(new)); return np.r_[x[street], X, x[left]], np.r_[y[street], Y, y[left]], np.r_[k, sort << 4 | coded(sort, new[:, 2], new[:, 3], new[:, 4], zero, zero), kind[left]], (len(x), int(street.sum()), int(seen.sum()), len(X), int(left.sum()))


roofs = FEDERAL = None
if __name__ == '__main__':
    what, *rest = sys.argv[1:]
    if what == 'measure':
        WORK, SITE = rest[:2]; os.makedirs(WORK, exist_ok=True); index = json.load(open(f'{SITE}/index.json')); todo = rest[2:] or [k for f in sorted(glob.glob(f'{SITE}/t/*.json')) for k in json.load(open(f))]
        from common import Roofs
        roofs = Roofs(SITE)   # a minute and a half, once for all
        with Pool(4) as pool:
            for k, n, s in pool.imap_unordered(square, todo): print(k, n, round(s, 1), flush=True)

    if what == 'collect':
        all_ = {}
        for f in sorted(glob.glob(f'{rest[0]}/*_*.npz')):
            if f.endswith('.t.npz'): continue
            d = np.load(f); k = os.path.basename(f)[:-4]; m = np.nan_to_num(d['street']); street = np.c_[np.round(m[:, :3] * 10), np.round(m[:, 3:] * 10)].astype(np.int16); leaf = np.unpackbits(d['leaf']).reshape(CELL, CELL); seen = m[:, 0] > 0; new, kind = filled(d['new'], d['kind'], np.c_[d['x'] * STEP + m[:, 3], d['y'] * STEP + m[:, 4], m[:, 2]][seen], leaf); new = np.round(new * 10).astype(np.uint16)
            all_.update({f'{k}/x': d['x'], f'{k}/y': d['y'], f'{k}/street': street, f'{k}/new': new, f'{k}/kind': kind, f'{k}/leaf': np.packbits(leaf.reshape(500, 4, 500, 4).max((1, 3)))})
        np.savez_compressed(rest[1], **all_); print(len(all_) // 6, 'squares', os.path.getsize(rest[1]) // 1000, 'KB')
    if what == 'put':
        d = np.load(rest[0]); have = {k.split('/')[0] for k in d.files}; sum_ = np.zeros(5, int)
        for f in sorted(glob.glob(f'{rest[1]}/t/*.json')):
            v = json.load(open(f))
            for k in v:
                x, y, kind = felled(v[k])
                if k not in have or (kind >> 8).any(): continue
                got = {c: d[f'{k}/{c}'] for c in ('x', 'y', 'street', 'new', 'kind', 'leaf')}; got['street'], got['new'] = got['street'] / 10, got['new'] / 10; x, y, kind, about = put(got, x, y, kind); sum_ += about; v[k] = trees(x, y, kind)
            json.dump(v, open(f, 'w'), separators=(',', ':'))
        print('trees before, in sidewalks, of these measured, others found, old ones kept:', *sum_)
    if what == 'outside':
        WORK, SITE = rest[:2]; os.makedirs(f'{WORK}/out', exist_ok=True); FEDERAL = federal(SITE, WORK); os.makedirs(FEDERAL.WORK, exist_ok=True); todo = rest[2:] or sorted(FEDERAL.everywhere(), key=lambda c: np.hypot(int(c.split('_')[0]) + 5, (int(c.split('_')[1]) - 5) * .8))
        with Pool(4) as pool:
            for k, n, s in pool.imap_unordered(outer, todo): print(k, n, round(s, 1), flush=True)
    if what == 'pack':   # WORK/out as one file for the team
        all_ = {}
        for f in sorted(glob.glob(f'{rest[0]}/out/*_*.npz')):
            if f.endswith('.t.npz'): continue
            d = np.load(f); k = os.path.basename(f)[:-4]
            if d['whole'] > .97: all_[f'{k}/new'] = np.round(d['new'] * 10).astype(np.uint16); all_[f'{k}/light'] = np.round(d['light'] * 100).astype(np.uint8)
        np.savez_compressed(rest[1], **all_); print(len(all_) // 2, 'squares', os.path.getsize(rest[1]) // 1000, 'KB')
    if what == 'put-outside':
        d = np.load(rest[0]); site = rest[1]; os.makedirs(f'{site}/z', exist_ok=True); files = {}; n = 0
        for k in sorted({k.split('/')[0] for k in d.files}):
            i, j = map(int, k.split('_')); text = beyond({'new': d[f'{k}/new'] / 10, 'light': d[f'{k}/light'] / 100}, k); files.setdefault(f'{i // 2}_{j // 2}', {})[k] = text; n += len(felled(text)[0])
        for f in glob.glob(f'{site}/z/*.json'): os.remove(f)
        size = 0
        for f, v in files.items(): t = json.dumps(v, separators=(',', ':')); open(f'{site}/z/{f}.json', 'w').write(t); size += len(t)
        index = json.load(open(f'{site}/index.json')); index['z'] = sorted(files); json.dump(index, open(f'{site}/index.json', 'w'), separators=(',', ':')); print(n, 'trees outside the city,', len(files), 'files,', size // 1000, 'KB')
