"""Compares every roof with the city's laser scan of 2017 and works out what the map draws of it.

usage: python3 tools/shapes/roofs.py [i j]      reads $PHOTO_WORK/shapes/city.npz and scan/, writes cells/{i}_{j}.npz

Finds pitched roofs and their slope, how high parapets stand, and what is on flat roofs (stair heads, machine rooms, water towers).
It also leaves out walls nobody can see, where two buildings touch. Squares are 2 km; the scan has two points to a metre.
"""
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import cv2
import numba
import numpy as np
import shapely

W = os.environ.get('PHOTO_WORK', '/tmp/w') + '/shapes'
SHIFT = np.array([-.122, .918])   # from the scan's coordinates to the ones the city's web data uses
CELL, PAD = 2000, 60              # metres; buildings this far outside a square are read too, for the walls they hide
FLAT, GABLE, GABLE_ACROSS, HIP, SHED_ACROSS, SHED, CUT_HIP = range(7)   # kinds of roof; "across" means along the shorter side
NONE = np.nan


def scan(i, j):
    """The scan around one square in centimetres + 1000 (0: no point)."""
    n = (CELL + 2 * PAD) * 2; out = np.zeros((n, n), np.uint16); x0, y0 = i * CELL - PAD, j * CELL - PAD
    for tx in range(x0 // 500, (x0 + CELL + 2 * PAD) // 500 + 1):
        for ty in range(y0 // 500, (y0 + CELL + 2 * PAD) // 500 + 1):
            f = f'{W}/scan/{tx}_{ty}.npy'
            if not os.path.exists(f): continue
            tile = np.load(f); a, b = (tx * 500 - x0) * 2, (ty * 500 - y0) * 2; a0, b0, a1, b1 = max(a, 0), max(b, 0), min(a + 1000, n), min(b + 1000, n)
            if a1 > a0 and b1 > b0: out[b0:b1, a0:a1] = tile[b0 - b:b1 - b, a0 - a:a1 - a]
    return out


@numba.njit(cache=True)
def tidy(n, xy, low, tol):
    """Rings on a 0.1 m grid, counter-clockwise, without corners that make no difference. Feet of walls stay with their edges."""
    N, P, F = np.zeros(len(n), np.int64), np.empty((len(xy), 2), np.int64), np.empty(len(xy)); at = to = 0
    same = lambda a, b: (np.isnan(a) and np.isnan(b)) or abs(a - b) < .3
    for k in range(len(n)):
        m = abs(n[k]); ring = np.round(xy[at:at + m] * 10).astype(np.int64); foot = low[at:at + m].copy(); at += m
        if n[k] < 0:   # turn it round: the edge that started at a corner now ends there
            ring = ring[::-1].copy(); back = foot[::-1].copy(); foot = np.empty(m)
            for q in range(m): foot[q] = back[(q + 1) % m]
        keep = np.ones(m, np.bool_)
        for q in range(m): keep[q] = ring[q, 0] != ring[(q + 1) % m, 0] or ring[q, 1] != ring[(q + 1) % m, 1]
        ring, foot = ring[keep], foot[keep]; m = len(ring)
        if m < 3: continue
        # start at the sharpest corner, then stretch each edge as far as the corners it skips stay within reach
        turn = np.zeros(m)
        for q in range(m):
            a, b, c = ring[q - 1], ring[q], ring[(q + 1) % m]; ux, uy, vx, vy = b[0] - a[0], b[1] - a[1], c[0] - b[0], c[1] - b[1]
            turn[q] = abs(ux * vy - uy * vx) / np.sqrt(float((ux * ux + uy * uy) * (vx * vx + vy * vy)))
        s = int(turn.argmax()); q = 0; start = to
        while q < m:
            a = ring[(s + q) % m]; P[to] = a; F[to] = foot[(s + q) % m]; to += 1; e = q + 1
            while e < m and same(foot[(s + q) % m], foot[(s + e) % m]):
                b = ring[(s + e + 1) % m]; dx, dy = b[0] - a[0], b[1] - a[1]; size = np.sqrt(float(dx * dx + dy * dy)); fits = size > 0
                for w in range(q + 1, e + 1):
                    c = ring[(s + w) % m]; along = (c[0] - a[0]) * dx + (c[1] - a[1]) * dy
                    if not fits or abs((c[0] - a[0]) * dy - (c[1] - a[1]) * dx) > tol * size or along < 0 or along > size * size: fits = False; break
                if not fits: break
                e += 1
            q = e
        area = 0
        for q in range(start, to): r = start + (q + 1 - start) % (to - start); area += P[q, 0] * P[r, 1] - P[r, 0] * P[q, 1]
        if to - start < 3 or area < 400: to = start; continue   # under 2 square metres
        N[k] = to - start
    return N, P[:to], F[:to]


@numba.njit(cache=True)
def frame(ring):
    """The box a roof is measured in: middle, direction of the longest edge, and half sizes U >= V. The map works it out the same way."""
    m = len(ring); best, c, s = -1., 1., 0.
    for q in range(m):
        dx, dy = float(ring[(q + 1) % m, 0] - ring[q, 0]), float(ring[(q + 1) % m, 1] - ring[q, 1]); d = np.sqrt(dx * dx + dy * dy)
        if d > best + 1e-6: best, c, s = d, dx / d, dy / d
    u, v = ring[:, 0] * c + ring[:, 1] * s, -ring[:, 0] * s + ring[:, 1] * c
    U, V, mu, mv = (u.max() - u.min()) / 2, (v.max() - v.min()) / 2, (u.max() + u.min()) / 2, (v.max() + v.min()) / 2; x, y = mu * c - mv * s, mu * s + mv * c
    if U < V: U, V, c, s = V, U, -s, c
    return x / 10, y / 10, c, s, U / 10, V / 10


@numba.njit(cache=True)
def frames(n, xy):
    out, at = np.empty((len(n), 6)), 0
    for k in range(len(n)): out[k] = frame(xy[at:at + n[k]]); at += n[k]
    return out


def labels(n, xy, top, corner, size):
    """Which roof is seen from above at each pixel, 1 and up. Blocks drawn by volunteers can lie inside each other, so the highest comes last."""
    out, at = np.zeros((size, size), np.int32), np.r_[0, np.cumsum(n)]; p = np.round((xy / 10 - corner) * 32 - 8).astype(np.int32)   # sixteenths of a pixel
    for k in np.argsort(top, kind='stable').tolist(): cv2.fillPoly(out, [p[at[k]:at[k + 1]]], k + 1, shift=4)
    return out


@numba.njit(cache=True)
def inner(L, Z, n):
    """Scanned pixels well inside each roof, sorted by roof."""
    H, S = L.shape; count = np.zeros(n + 1, np.int64); ok = np.zeros((H, S), np.bool_)
    for y in range(1, H - 1):
        for x in range(1, S - 1):
            k = L[y, x]
            if k == 0 or Z[y, x] == 0: continue
            if (L[y - 1:y + 2, x - 1:x + 2] == k).all(): ok[y, x] = True; count[k] += 1
    start = np.cumsum(count); at, out = start[:-1].copy(), np.empty(start[-1], np.int64)
    for y in range(1, H - 1):
        for x in range(1, S - 1):
            if ok[y, x]: k = L[y, x] - 1; out[at[k]] = y * S + x; at[k] += 1
    return start, out


@numba.njit(cache=True)
def line(d, z):
    """z = a + b d, hardly minding points that stick out. Returns a, b and the mean miss of the best three quarters."""
    w = np.ones(len(d)); a = b = 0.
    for _ in range(6):
        s, sd, sz, dd, dz = w.sum(), (w * d).sum(), (w * z).sum(), (w * d * d).sum(), (w * d * z).sum(); D = s * dd - sd * sd
        if D < 1e-9: a, b = sz / max(s, 1e-9), 0.
        else: b = (s * dz - sd * sz) / D; a = (sz - b * sd) / s
        for q in range(len(d)): r = abs(z[q] - a - b * d[q]); w[q] = 1. if r < .15 else .15 / r if r < .8 else .02 / r
    r = np.abs(z - a - b * d); r.sort(); return a, b, r[:max(1, int(len(r) * .75))].mean()


@numba.njit(cache=True)
def pitched(u, v, z, U, V):
    """The simple roof that fits best: kind, step (ridge offset, or where a hip is cut off), height at the eaves, rise per metre, miss, and the miss of a flat roof."""
    m = np.median(z); r = np.abs(z - m); r.sort(); flat = r[:max(1, int(len(r) * .75))].mean(); best = (FLAT, 0, m, 0., flat)
    for kind in (GABLE, GABLE_ACROSS):
        t, T = (v, V) if kind == GABLE else (u, U)
        for o in range(-2, 3):
            a, b, e = line(T - np.abs(t - o * .15 * T), z); e *= 1.1 if o else 1.
            if b > .12 and e < best[4]: best = (kind, o, a, b, e)
    d = np.minimum(V - np.abs(v), U - np.abs(u)); a, b, e = line(d, z)
    if b > .12 and e < best[4] * .95: best = (HIP, 0, a, b, e)
    for o in (1, 2):
        a, b, e = line(np.minimum(o * .3 * V, d), z)
        if b > .25 and e < best[4] * .85: best = (CUT_HIP, o, a, b, e)
    for kind in (SHED_ACROSS, SHED):
        a, b, e = line(v if kind == SHED_ACROSS else u, z)
        if abs(b) > .06 and e < best[4] * .85: best = (kind, 0, a, b, e)
    return best[0], best[1], best[2], best[3], best[4], flat


@numba.njit(cache=True)
def measure(start, pixels, size, corner, Z, box, small):
    """Per roof: middle height, 10th and 90th percentile, points, then pitched()."""
    out = np.full((len(start) - 1, 10), np.nan)
    for k in range(len(out)):
        p = pixels[start[k]:start[k + 1]]; m = len(p)
        if m < 12: continue
        z, x, y = np.empty(m), np.empty(m), np.empty(m)
        for q in range(m): r, c = p[q] // size, p[q] % size; z[q] = Z[r, c] / 100. - 10; x[q] = (c + .5) / 2 + corner[0]; y[q] = (r + .5) / 2 + corner[1]
        s = np.sort(z); out[k, 0], out[k, 1], out[k, 2], out[k, 3] = s[m // 2], s[int(m * .1)], s[int(m * .9)], m
        if small[k]:
            cx, cy, c, si, U, V = box[k]; f = pitched((x - cx) * c + (y - cy) * si, (y - cy) * c - (x - cx) * si, z, U, V)
            out[k, 4], out[k, 5], out[k, 6], out[k, 7], out[k, 8], out[k, 9] = f
    return out


@numba.njit(cache=True)
def best_cut(t, z, lowest):
    """Where along t to cut a roof in two so that each side is as level as possible: place, and the squared miss before and after. Sides are at least `lowest` pixels large."""
    lo = t.min(); m = int((t.max() - lo) * 2) + 2; c, s, q = np.zeros(m), np.zeros(m), np.zeros(m)
    for i in range(len(t)): b = int((t[i] - lo) * 2); c[b] += 1; s[b] += z[i]; q[b] += z[i] * z[i]
    c, s, q = np.cumsum(c), np.cumsum(s), np.cumsum(q); C, S, Q = c[-1], s[-1], q[-1]; all_ = Q - S * S / C; best, at = all_, NONE
    for b in range(1, m - 1):
        if c[b] < lowest or C - c[b] < lowest: continue
        e = q[b] - s[b] ** 2 / c[b] + Q - q[b] - (S - s[b]) ** 2 / (C - c[b])
        if e < best: best, at = e, lo + (b + 1) / 2
    return at, all_, best


def recut(ring, x, y, z, top):
    """Cuts a roof that the model shows level, but the scan in steps, along the building's own directions. Returns [(ring, height)...] or None if it is better left alone."""
    cx, cy, c, s, U, V = frame(ring); u, v = (x - cx) * c + (y - cy) * s, (y - cy) * c - (x - cx) * s; mid = np.median(z); w = np.clip(z, mid - 25, mid + 25); parts = []; todo = [(np.arange(len(z)), -1e4, 1e4, -1e4, 1e4)]
    while todo:
        p, u0, u1, v0, v1 = todo.pop(); a, before, ea = best_cut(u[p], w[p], 140); b, _, eb = best_cut(v[p], w[p], 140); e = min(ea, eb)
        if len(todo) + len(parts) > 11 or not (e < .8 * before and before - e > 1.5 * len(p) ** .5 * 12): parts.append((p, u0, u1, v0, v1)); continue
        if ea <= eb: k = u[p] < a; todo += [(p[k], u0, a, v0, v1), (p[~k], a, u1, v0, v1)]
        else: k = v[p] < b; todo += [(p[k], u0, u1, v0, b), (p[~k], u0, u1, b, v1)]
    level = [float(np.median(z[p])) for p, *_ in parts]; miss = lambda h, p: np.minimum(np.abs(z[p] - h), 6).sum()
    if sum(miss(h, p[0]) for h, p in zip(level, parts)) > .6 * miss(top, slice(None)): return None
    if sum(len(p) for h, (p, *_) in zip(level, parts) if np.percentile(np.abs(z[p] - h), 65) < .7) < .75 * len(z): return None   # leaves, or something being built
    whole = shapely.make_valid(shapely.polygons(ring / 10)); out = []
    for h, (p, *b) in zip(level, parts):
        box = np.array([(b[0], b[2]), (b[1], b[2]), (b[1], b[3]), (b[0], b[3])]).clip(-1e3, 1e3); out.append([shapely.intersection(whole, shapely.polygons(box @ np.array([(c, s), (-s, c)]) + (cx, cy))), h])
    for k in range(len(out) - 1, 0, -1):   # neighbours of one height become one roof again, unless that would leave a hole
        for q in range(k):
            if abs(out[q][1] - out[k][1]) < .8:
                g = shapely.union(out[q][0].buffer(.02), out[k][0].buffer(.02)).buffer(-.02).simplify(.05)
                if g.geom_type == 'Polygon' and not len(g.interiors): out[q] = [g, (out[q][1] * out[q][0].area + out[k][1] * out[k][0].area) / (out[q][0].area + out[k][0].area)]; del out[k]; break
    done = []
    for g, h in out:
        for g in shapely.get_parts(g):
            if g.geom_type != 'Polygon' or g.area < 3: continue
            if len(g.interiors): return None
            r = np.round(shapely.get_coordinates(shapely.orient_polygons(g))[:-1] * 10).astype(np.int64); r = r[(r != np.roll(r, 1, 0)).any(1)]
            if len(r) > 2: done.append((r, h))
    return done if len(done) and min(h for _, h in done) > 1.5 else None


@numba.njit(cache=True)
def parapets(L, Z, middle):
    """How high the edge of each roof stands above its middle: the 70th percentile of its outermost pixels."""
    H, S = L.shape; n = len(middle); count = np.zeros(n + 1, np.int64); out = np.zeros(n)
    edge = lambda y, x, k: L[y - 1, x] != k or L[y + 1, x] != k or L[y, x - 1] != k or L[y, x + 1] != k
    for y in range(1, H - 1):
        for x in range(1, S - 1):
            k = L[y, x]
            if k and Z[y, x] and edge(y, x, k): count[k] += 1
    start = np.cumsum(count); at, v = start[:-1].copy(), np.empty(start[-1], np.float32)
    for y in range(1, H - 1):
        for x in range(1, S - 1):
            k = L[y, x]
            if k and Z[y, x] and edge(y, x, k): v[at[k - 1]] = Z[y, x] / 100. - 10 - middle[k - 1]; at[k - 1] += 1
    for k in range(n):
        s = v[start[k]:start[k + 1]]; s = s[(s > -.6) & (s < 2.4)]
        if len(s) > 8: s = np.sort(s); out[k] = s[int(len(s) * .7)]
    return out


@numba.njit(cache=True)
def above(L, Z, middle, flat):
    """Height over flat roofs, away from their edges."""
    H, S = L.shape; out = np.zeros((H, S), np.float32)
    for y in range(1, H - 1):
        for x in range(1, S - 1):
            k = L[y, x]
            if k and flat[k - 1] and Z[y, x] and L[y - 1, x] == k and L[y + 1, x] == k and L[y, x - 1] == k and L[y, x + 1] == k: out[y, x] = Z[y, x] / 100. - 10 - middle[k - 1]
    return out


def things(L, over, top, area, corner):
    """What stands on flat roofs: [roof, x, y, half width, half depth, angle, height, is it a water tower]."""
    n, lab, stats, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx((over > 1.1).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((2, 2), np.uint8)), connectivity=4); out = []
    for k in range(1, n):
        x, y, w, h, a = stats[k]
        if a < 8 or a > 4000: continue
        m = lab[y:y + h, x:x + w] == k; r = over[y:y + h, x:x + w][m]; r = r[r > .8]; roof = int(np.bincount(L[y:y + h, x:x + w][m]).argmax()) - 1
        if roof < 0 or len(r) < 6 or a / 4 > .45 * area[roof]: continue
        (cx, cy), (p, q), turn = cv2.minAreaRect(np.argwhere(m)[:, ::-1].astype(np.float32)); p, q = p + 1, q + 1; fill = a / (p * q); lo, hi = sorted((p / 2, q / 2))
        if top[roof] < 11 and np.percentile(r, 85) - np.percentile(r, 30) > .9: continue   # leaves over a low roof
        if fill < .35 and a > 60: continue
        peak = np.percentile(r, 92); tower = 3.4 < peak < 13 and 2.2 < lo and hi < 7.5 and hi / lo < 1.45 and top[roof] > 14 and a < 130; s = np.sqrt(np.clip(fill, .45, 1)) / 4
        out.append((roof, corner[0] + (x + cx + .5) / 2, corner[1] + (y + cy + .5) / 2, p * s, q * s, np.deg2rad(turn) % np.pi, peak if tower else np.percentile(r, 60), tower))
    return np.array(out, float).reshape(-1, 8)


@numba.njit(cache=True)
def height(kind, step, eaves, rise, box, x, y):
    cx, cy, c, s, U, V = box; u, v = (x - cx) * c + (y - cy) * s, (y - cy) * c - (x - cx) * s
    if kind == GABLE: return eaves + rise * (V - abs(v - step * .15 * V))
    if kind == GABLE_ACROSS: return eaves + rise * (U - abs(u - step * .15 * U))
    if kind == HIP: return eaves + rise * min(V - abs(v), U - abs(u))
    if kind == CUT_HIP: return eaves + rise * min(step * .3 * V, V - abs(v), U - abs(u))
    if kind == SHED_ACROSS: return eaves + rise * v
    if kind == SHED: return eaves + rise * u
    return eaves


@numba.njit(cache=True)
def hidden(n, xy, low, L, corner, kind, step, eaves, rise, box, lowest):
    """New feet for the walls: nan where a neighbour hides all of one, or just under the neighbour's roof."""
    out, at, size = low.copy(), 0, L.shape[0]
    for k in range(len(n)):
        for q in range(n[k]):
            if not low[at + q] < .5: continue
            a, b = xy[at + q] / 10, xy[at + (q + 1) % n[k]] / 10; dx, dy = b[0] - a[0], b[1] - a[1]; d = np.sqrt(dx * dx + dy * dy); m = max(1, int(np.ceil(d / 1.5))); least = 1e9; own = -1e9; first = True
            for i in range(m):
                t = (i + .5) / m; x, y = a[0] + dx * t, a[1] + dy * t; px, py = int((x + dy / d * .7 - corner[0]) * 2), int((y - dx / d * .7 - corner[1]) * 2)
                other = L[py, px] - 1 if 0 <= px < size and 0 <= py < size else -1; own = max(own, height(kind[k], step[k], eaves[k], rise[k], box[k], x, y))
                h = lowest[other] if other >= 0 else 0.
                if h < least: least = h; first = other < k   # of two equal roofs, the first keeps the parapet between them
            if least > own + .05 or (abs(least - own) <= .05 and first): out[at + q] = np.nan
            else: out[at + q] = max(0., least - 1.5) if least > 2.5 else 0.
        at += n[k]
    return out


def one(cell):
    i, j = cell; C = CITY; t = time.time(); x, y = C['at'].T; near = np.flatnonzero((x >= i * CELL - PAD) & (x < (i + 1) * CELL + PAD) & (y >= j * CELL - PAD) & (y < (j + 1) * CELL + PAD))
    own = (np.floor(C['at'][near] / CELL) == cell).all(1); near = np.r_[near[own], near[~own]]; mine = int(own.sum())
    if not mine: return cell, 0
    span = lambda first, k: np.concatenate([np.arange(first[a], first[a + 1]) for a in k]); roofs = span(C['roof_at'], near); corners = span(C['corner_at'], roofs)
    n, xy, low, top = C['n'][roofs], C['xy'][corners], C['low'][corners].astype(float), C['top'][roofs].astype(float); of = np.repeat(np.arange(len(near)), C['np'][near]); src, base = C['src'][near], C['base'][near].copy()
    Z = scan(i, j); size = len(Z); corner = np.array([i * CELL - PAD, j * CELL - PAD]) + SHIFT; L = labels(n, xy, top, corner, size); box = frames(n, xy); area = np.bincount(L.ravel(), minlength=len(n) + 1)[1:] / 4
    # ground level for buildings the model doesn't have: the lowest points around them
    first = np.r_[0, np.cumsum(C['np'][near])]; begin = np.r_[0, np.cumsum(n)]
    for b in np.flatnonzero(np.isnan(base)):
        c = xy[begin[first[b]]:begin[first[b + 1]]] / 10 - corner; (x0, y0), (x1, y1) = np.clip((c.min(0) - 5) * 2, 0, size).astype(int), np.clip((c.max(0) + 5) * 2, 0, size).astype(int); g = Z[y0:y1, x0:x1][L[y0:y1, x0:x1] == 0]; g = g[g > 0]
        if len(g) > 20: base[b] = np.percentile(g, 10) / 100 - 10
    floor = base[of]; start, pixels = inner(L, Z, len(n)); r = measure(start, pixels, size, corner, Z, box, (area < 700) & (top < 22)); mid = r[:, 0] - floor; count = C['np'][near].astype(np.int64)
    # Roofs the model shows level, while the scan has them in steps, are cut up; then everything is measured again.
    wrong = np.isfinite(mid) & (C['year'][near][of] < 2017) & (area > 60) & (r[:, 3] > 250) & (r[:, 2] - r[:, 1] > 2) & ((np.abs(mid - top) > 2) | (r[:, 2] - r[:, 1] > 3)) & ~((r[:, 4] > 0) & (r[:, 8] < .6)); new = {}
    for k in np.flatnonzero(wrong):
        q = pixels[start[k]:start[k + 1]]; got = recut(xy[begin[k]:begin[k + 1]], (q % size + .5) / 2 + corner[0], (q // size + .5) / 2 + corner[1], Z[q // size, q % size] / 100 - 10 - floor[k], top[k])
        if got: new[k] = got
    if new:
        rings, feet, heights, home = [], [], [], []
        for k in range(len(n)):
            for ring, h in new.get(k) or [(xy[begin[k]:begin[k + 1]], top[k])]: rings.append(ring); feet.append(np.zeros(len(ring)) if k in new else low[begin[k]:begin[k + 1]]); heights.append(h); home.append(of[k])
        n, xy, low, top, of = np.array([len(v) for v in rings]), np.concatenate(rings), np.concatenate(feet), np.array(heights), np.array(home); count = np.bincount(of, minlength=len(near)); first, begin = np.r_[0, np.cumsum(count)], np.r_[0, np.cumsum(n)]
        L = labels(n, xy, top, corner, size); box = frames(n, xy); area = np.bincount(L.ravel(), minlength=len(n) + 1)[1:] / 4; floor = base[of]; start, pixels = inner(L, Z, len(n)); r = measure(start, pixels, size, corner, Z, box, (area < 700) & (top < 22)); mid = r[:, 0] - floor
    # Buildings changed after the scan keep the height on record; roofs the scan sees clearly take the scan's.
    seen = np.isfinite(mid) & (C['year'][near][of] < 2017); clear = seen & (r[:, 2] - r[:, 1] < 1.2) & (np.abs(mid - top) < np.maximum(6, .25 * top)); odd = clear & (np.abs(mid - top) > 1.5) & (r[:, 3] > 60); top[odd] = mid[odd]
    kind, step, eaves, rise = np.zeros(len(n), np.int64), np.zeros(len(n), np.int64), top.copy(), np.zeros(len(n)); miss, plain = r[:, 8], r[:, 9]
    fits = seen & (r[:, 4] > 0) & (np.abs(mid - top) < 5) & (((miss < .5 * plain) & (miss < .45)) | ((miss < .72 * plain) & (plain > .5) & (miss < .8) & (top < 14)))
    height_ = lambda k, x, y: height(int(r[k, 4]), int(r[k, 5]), r[k, 6] - floor[k], r[k, 7], box[k], x, y)
    for k in np.flatnonzero(fits):
        c = xy[begin[k]:begin[k + 1]] / 10; h = [height_(k, *p) for p in c] + [height_(k, box[k, 0], box[k, 1])]
        if min(h) > 1.2 and max(h) - min(h) < 9 and abs(r[k, 7]) < 2.6: kind[k], step[k], eaves[k], rise[k] = int(r[k, 4]), int(r[k, 5]), r[k, 6] - floor[k], r[k, 7]
    flat = kind == FLAT; rim = parapets(L, Z, np.where(np.isfinite(r[:, 0]), r[:, 0], top + np.nan_to_num(floor))); rim[~seen | (area < 12)] = 0; rim[~seen & (top > 15)] = 1.; rim = np.where(rim < .25, 0, np.minimum(rim, 1.5)); rim[~flat] = 0
    group = of * 100000 + np.round(top * 10).astype(np.int64); _, which = np.unique(group, return_inverse=True); share = np.zeros(which.max() + 1); np.maximum.at(share, which, np.where(area > 30, rim, 0)); rim = np.where(flat, share[which], 0)
    lowest = np.where(flat, top, np.array([min(height(kind[k], step[k], eaves[k], rise[k], box[k], *p) for p in xy[begin[k]:begin[k + 1]] / 10) if not flat[k] else 0 for k in range(len(n))]))
    foot = np.where(low >= .5, np.maximum(low - 1.5, 0), hidden(n, xy, low, L, corner, kind, step, eaves, rise, box, lowest)); foot[foot < 1] = 0   # a little under the lower roof, which lies behind its parapet
    T = things(L, above(L, Z, r[:, 0], flat & seen & (np.abs(mid - top) < 5)), top, area, corner); T = T[of[T[:, 0].astype(int)] < mine]; m = first[mine]; c = begin[m]
    np.savez_compressed(f'{W}/cells/{i}_{j}.npz', near=near[:mine], count=count[:mine], n=n[:m], xy=(xy[:c] - np.array(cell) * CELL * 10).astype(np.int32), foot=foot[:c].astype(np.float32), top=top[:m], kind=kind[:m], step=step[:m], eaves=eaves[:m], rise=rise[:m], rim=rim[:m], area=area[:m], things=T)
    walls = np.isfinite(foot[:c]); return cell, mine, m, c, int(walls.sum()), int(np.isfinite(low[:c]).sum()), int((kind[:m] > 0).sum()), len(T), int(T[:, 7].sum()), sum(k < m for k in new), round(time.time() - t, 1)


def setup():
    global CITY; CITY = {k: np.load(f'{W}/tidy_{k}.npy', mmap_mode='r') for k in ('at', 'roof_at', 'corner_at', 'np', 'n', 'xy', 'low', 'top', 'src', 'base', 'year')}


def prepare():
    d = np.load(f'{W}/city.npz'); n, xy, low = tidy(d['n'], d['xy'], d['low'].astype(float), 1.5); keep = n > 0; b = np.repeat(np.arange(len(d['np'])), d['np'])[keep]
    # Outlines known only from volunteers give way to the city's own where the two overlap.
    c = np.r_[0, np.cumsum(n[keep])]; g = shapely.make_valid(shapely.polygons([shapely.linearrings(xy[c[r]:c[r + 1]] / 10) for r in range(len(b))])); extra = d['src'][b] == 2; q, k = shapely.STRtree(g[~extra]).query(g[extra], predicate='intersects')
    shared = np.bincount(q, shapely.area(shapely.intersection(g[extra][q], g[~extra][k])), extra.sum()); gone = np.isin(b, b[extra][shared > .25 * shapely.area(g[extra])]); print(len(np.unique(b[gone])), 'double outlines left out')
    xy, low = xy[np.repeat(~gone, n[keep])], low[np.repeat(~gone, n[keep])]; b = b[~gone]; keep[np.flatnonzero(keep)[gone]] = False; count = np.bincount(b, minlength=len(d['np'])); there = count > 0
    out = dict(n=n[keep], xy=xy, low=low, top=d['top'][keep], np=count[there], src=d['src'][there], base=d['base'][there], year=d['year'][there], foot=d['foot'][there], garage=d['garage'][there]); out['roof_at'] = np.r_[0, np.cumsum(out['np'])]; out['corner_at'] = np.r_[0, np.cumsum(out['n'])]
    out['at'] = xy[out['corner_at'][out['roof_at'][:-1]]] / 10; print(len(d['xy']), 'corners,', len(xy), 'after tidying;', there.sum(), 'buildings,', keep.sum(), 'roofs', flush=True)
    for k, v in out.items(): np.save(f'{W}/tidy_{k}.npy', v)


if __name__ == '__main__':
    os.makedirs(f'{W}/cells', exist_ok=True)
    if not os.path.exists(f'{W}/tidy_at.npy'): prepare()
    setup(); cells = [tuple(map(int, sys.argv[1:3]))] if len(sys.argv) > 2 else [tuple(map(int, c)) for c in np.unique(np.floor(np.load(f'{W}/tidy_at.npy') / CELL).astype(int), axis=0)]; t = time.time(); total = np.zeros(9)
    if len(cells) == 1: print(one(cells[0])); sys.exit()
    with ProcessPoolExecutor(4, initializer=setup) as pool:
        for k, r in enumerate(pool.map(one, cells)):
            if r[1]: total += r[1:10]
            if k % 40 == 39: print(k + 1, 'of', len(cells), round(time.time() - t), 's', flush=True)
    print(dict(zip(('buildings', 'roofs', 'corners', 'walls', 'walls before', 'pitched', 'things', 'water towers', 'recut'), total.astype(int).tolist())))
