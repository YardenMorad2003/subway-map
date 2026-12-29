"""Finds green roofs, roof farms and more plants in the federal government's photo of 30 August 2019 (NAIP, 60 cm, with near infrared): the city's own photos of Brooklyn, Queens and the Bronx are taken before the leaves come.

usage: python3 tools/roofs/summer.py site/data [PROCESSES] [all]      after summer_get.py; writes $PHOTO_WORK/roofs/summer/{i}_{j}.pkl, one for each square of 2 km

In this photo tall buildings lean. How far is found from the picture itself: the outlines of the roofs, moved by lean x height, must fall on its edges; then each building may move a little more on its own.
A roof is only read where no taller building hides it. Green = greener than red and blue, and bright in the infrared. Even patches of 12 square metres and more are lawns; smaller ones that the laser scan of 2017 saw standing up are plants.
Green that goes on beyond the edge of the roof is a street tree and is left out, and so is what grew on empty lots where a newer house stands today.
"""
import os
import pickle
import sys
import time
from multiprocessing import Pool

import cv2
import numba
import numpy as np
from shapely.geometry import Polygon
from shapely.ops import unary_union

from common import CELL, Roofs
from photos import area

W = os.environ.get('PHOTO_WORK', '/tmp/w'); N = CELL * 2; ONE = np.ones((3, 3), np.uint8); BEND = 7.5e-5   # the lean grows with the distance from the line the plane flew along


def photo(i, j):
    """The square, row 0 in the south: blue, green, red, infrared."""
    out = np.zeros((N, N, 4), np.uint8)
    for a in (0, 1):
        for b in (0, 1):
            f = f'{W}/naip/{i * 2 + a}_{j * 2 + b}.npz'
            if not os.path.exists(f): continue
            d = np.load(f); im = np.dstack([cv2.imdecode(d['rgb'], 1), cv2.imdecode(d['ir'], 0)])[::-1]
            tall = 111049 / 84478; y = ((np.arange(2000) + .5) / 2000 - .5) / tall * 2000 + 999.5   # the service makes pixels square in degrees, so a tile holds more of the north and south than asked for
            out[b * 2000:(b + 1) * 2000, a * 2000:(a + 1) * 2000] = cv2.remap(im, np.tile(np.arange(2000, dtype=np.float32), (2000, 1)), np.tile(y.astype(np.float32)[:, None], (1, 2000)), cv2.INTER_LINEAR)
    return out


def scan(i, j):
    out = np.zeros((N, N), np.uint16)
    for a in range(4):
        for b in range(4):
            f = f'{W}/shapes/scan/{i * 4 + a}_{j * 4 + b}.npy'
            if os.path.exists(f): out[b * 1000:(b + 1) * 1000, a * 1000:(a + 1) * 1000] = np.load(f)
    return np.where(out > 0, out / 100 - 10, np.nan).astype(np.float32)


@numba.njit(cache=True)
def score(gx, gy, p, h, k, dx, dy):
    """How well outlines [x, y, normal x, normal y] (pixels) lie on edges of the picture, when moved by (dx, dy), and to the east by (k + BEND x) * h."""
    s = 0.
    for q in range(len(p)):
        x, y = int(p[q, 0] + dx + (k + BEND * (p[q, 0] - 2000)) * h[q]), int(p[q, 1] + dy)
        if 0 <= x < gx.shape[1] and 0 <= y < gx.shape[0]: s += abs(gx[y, x] * p[q, 2] + gy[y, x] * p[q, 3])
    return s / max(len(p), 1)


@numba.njit(cache=True)
def moved(gx, gy, p, h, k, dx, dy, rx, ry, step):
    b, at = -1., (dx, dy); n, m = int(round(rx / step)), int(round(ry / step))
    for u in range(-n, n + 1):
        for v in range(-m, m + 1):
            s = score(gx, gy, p, h, k, dx + u * step, dy + v * step) - .002 * (abs(u) + abs(v)) * step
            if s > b: b, at = s, (dx + u * step, dy + v * step)
    return at, b


def edges(im):
    g = np.log(cv2.GaussianBlur(cv2.cvtColor(im[..., :3], cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), .8) + 20); x, y = cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1); m = np.minimum(1, .35 / np.maximum(np.hypot(x, y), 1e-6)); return cv2.GaussianBlur(x * m, (0, 0), .7), cv2.GaussianBlur(y * m, (0, 0), .7)


def outline(p):
    q = np.roll(p, -1, 0); out = []
    for a, b in zip(p, q):
        l = np.hypot(*(b - a)); n = int(l / 2)
        if n > 1: t = (np.arange(n) + .5) / n; out.append(np.column_stack([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, np.full(n, (b[1] - a[1]) / l), np.full(n, -(b[0] - a[0]) / l)]))
    return np.concatenate(out) if out else np.zeros((0, 4))


def lean(im, L, i, j):
    """For every roof of a square how far it lies from its place in the photo, in pixels, and the leans that occur (pixels per metre of height, in the middle of the square). The plane flew north and south, so roofs only lean to the east or west; where two flights meet, houses beside each other lean in opposite ways."""
    gx, gy = edges(im); o = np.array([i, j]) * CELL; P = [outline((r[0] - o) * 2) for r in L]; mid = np.array([p[:, :2].mean(0) if len(p) else (-1, -1) for p in P]).reshape(-1, 2); H = np.array([r[1] for r in L]); d = np.zeros((len(L), 2)); n = 8; side = N // n; pick = lambda sel: (np.concatenate([P[r] for r in sel]), np.concatenate([np.full(len(P[r]), H[r]) for r in sel]))
    tries = np.arange(-1.6, 1.601, .04); near = np.full((n, n), np.nan); votes = np.zeros(len(tries)); ok = np.array([len(p) > 12 for p in P], bool) & (H > 5) & (H < 80)
    for a in range(n):
        for b in range(n):
            here = np.flatnonzero(ok & (np.abs(mid[:, 0] - (a + .5) * side) < side * .7) & (np.abs(mid[:, 1] - (b + .5) * side) < side * .7))[:500]
            if len(here) < 10: continue
            p, h = pick(here); v = np.array([score(gx, gy, p, h, t, 0., 0.) for t in tries]); v -= np.median(v); near[a, b] = tries[v.argmax()]; votes[v.argmax()] += v.max()
    v = np.convolve(votes, [.5, 1, 1, 1, .5], 'same'); ks = []
    while v.max() > .1 * max(votes.sum(), 1e-9) and len(ks) < 4: k = int(v.argmax()); w = slice(max(0, k - 2), k + 3); ks.append(float((tries[w] * votes[w]).sum() / votes[w].sum())); v[max(0, k - 5):k + 6] = 0
    own = {}
    for r in range(len(L)): own.setdefault(L[r][3], []).append(r)
    for v in own.values():
        if not ks or not sum(len(P[r]) for r in v): continue
        p, h = pick(v); c = mid[v].mean(0) // side; c = near[int(np.clip(c[0], 0, n - 1)), int(np.clip(c[1], 0, n - 1))]; found = []
        for k in ks: at, s = moved(gx, gy, p, h, k, 0., 0., 2. + .10 * h.max(), 2., 1.); s *= 1.12 if abs(k - c) < .15 else 1; s0 = score(gx, gy, p, h, k, 0., 0.) * (1.12 if abs(k - c) < .15 else 1); found.append((s, k, at if s > s0 * 1.1 and len(p) > 12 else (0., 0.)))
        s, k, e = max(found)
        for r in v: d[r] = e[0] + (k + BEND * (mid[r, 0] - 2000)) * H[r], e[1]
    return d, [round(k, 2) for k in ks]


def seen(L, d, i, j):
    """Which roof the photo shows where: number + 1, or -1 for a wall."""
    o = np.array([i, j]) * CELL; out = np.zeros((N, N), np.int32); tiers = {}
    for r in L: tiers.setdefault(r[3], []).append(r[1])
    tiers = {k: np.unique(v) for k, v in tiers.items()}   # a wall starts at the next lower roof of its building
    for r in np.argsort([r[1] for r in L], kind='stable'):
        p = (L[r][0] - o) * 2 - .5; n = int(np.ceil(np.hypot(*d[r]) / 1.5)); t = tiers[L[r][3]]; k = np.searchsorted(t, L[r][1] - 1); low = t[k - 1] if k else 0
        for t in range(int(n * max(low, 0) / max(L[r][1], 1)), n): cv2.fillPoly(out, [np.round((p + d[r] * t / n) * 16).astype(np.int32)], -1, shift=4)
        cv2.fillPoly(out, [np.round((p + d[r]) * 16).astype(np.int32)], int(r) + 1, shift=4)
    return out


def look(R, i, j):
    """The photo with every roof moved back to its place, and where it can be believed."""
    im = photo(i, j); own, fit = R.square(i, j); L = R.all(i, j); d, ks = lean(im, L, i, j)
    y, x = np.mgrid[0:N, 0:N].astype(np.float32); D = np.r_[[(0, 0)], d].astype(np.float32); mx, my = x + D[own][..., 0], y + D[own][..., 1]; back = cv2.remap(im, mx, my, cv2.INTER_LINEAR); s = cv2.remap(seen(L, d, i, j).astype(np.float32), mx, my, cv2.INTER_NEAREST).astype(np.int32)
    top = np.r_[0, [r[1] for r in L]]; sure = (own > 0) & (s > 0) & (np.abs(top[np.maximum(s, 0)] - top[own]) < 1.5); return dict(im=im, back=back, own=own, fit=fit, L=L, d=d, ks=ks, sure=sure)


def green(back):
    b, g, r, n = (cv2.GaussianBlur(back, (0, 0), .6)[..., k].astype(np.float32) for k in range(4)); S = b + g + r + 1; return (2 * g - r - b) / S, (n - r) / (n + r + 1), S / 3


def rings(m, least, eps, x0, y0, roof, hole=2., white=None):
    """Outlines of a mask with their holes, in map metres, cut at the edge of the roof."""
    cs, hi = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); out = []
    for k, c in enumerate(cs):
        if hi[0][k][3] >= 0 or len(c) < 3: continue
        make = lambda c: (c[:, 0] + .5) / 2 + (x0, y0); p = Polygon(make(c)).buffer(0); h = hi[0][k][2]
        while h >= 0:
            if cv2.contourArea(cs[h]) / 4 > hole: p = p.difference(Polygon(make(cs[h])).buffer(0))
            h = hi[0][h][0]
        p = p.buffer(.4, join_style=2).simplify(eps).intersection(roof)
        if white is not None: p = p.difference(white)
        for g in getattr(p, 'geoms', [p]):
            if g.geom_type == 'Polygon' and g.area >= least: out.append([np.array(r.coords)[:-1] for r in [g.exterior, *(q for q in g.interiors if Polygon(q).area > hole * .6)]])
    return out


def white(x, y, w, h):
    """Letters and machines on a large green roof, sharp, from the city's photo of 2022."""
    im = cv2.cvtColor(area('22', 20, x, y + h, int(w * 5), int(h * 5), .2), cv2.COLOR_BGR2GRAY)[::-1]; m = (im > max(140, 1.5 * np.median(im))).astype(np.uint8); cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    return unary_union([Polygon((c[:, 0] + .5) / 5 + (x, y)).buffer(.1).simplify(.12) for c in cs if len(c) > 5 and cv2.contourArea(c) / 25 > .8])


def lines(im):
    """How strongly light and dark change from place to place: edges of roofs, whatever the light."""
    g = np.log(cv2.GaussianBlur(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 1) + 20); return cv2.GaussianBlur(np.hypot(cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)), (0, 0), 1.5)


def there(p):
    """Did this roof look alike in the city's photos of 2018 and 2022? If not, the house is newer than the summer photo, and the green is what grew on the empty lot."""
    lo, hi = p.min(0) - 3, p.max(0) + 3; w, h = np.minimum(np.ceil((hi - lo) / .3), 900).astype(int); m = np.zeros((h, w), np.uint8); cv2.fillPoly(m, [np.round((p - (lo[0], hi[1])) / (.3, -.3)).astype(np.int32)], 1); a, b = (lines(area(y, 19, lo[0], hi[1], w, h, .3))[m > 0] for y in ('18', '22'))
    return len(a) > 50 and np.corrcoef(a, b)[0, 1] > .22


def solve(o, i, j):
    """Lawns [rings, height, colour, sure] and plants [x, y, height of the roof, radius, height, colour, sure]; `sure`: how far away it was in the photo (x, y), how green, bright, infrared and greener than red, the part that is seen, the size of the whole patch."""
    own, back, d, L, x0, y0 = o['own'], o['back'], o['d'], o['L'], i * CELL, j * CELL; f = cv2.GaussianBlur(back, (0, 0), .5).astype(np.float32); b, g, r, n_ = (f[..., k] for k in range(4)); ex, V = (2 * g - r - b) / (b + g + r + 1), (b + g + r) / 3
    leaf = lambda b, g, r, n, ex, V: (g > r * 1.045) & (g > b * 1.06) & (ex > .042) & (V > 24) & (n > r * 1.18); yes = leaf(b, g, r, n_, ex, V) & (V < 170)
    h = cv2.GaussianBlur(o['im'], (0, 0), .7).astype(np.float32); B, G, R_, Q = (h[..., k] for k in range(4)); raw = leaf(B, G, R_, Q, (2 * G - R_ - B) / (B + G + R_ + 1), (B + G + R_) / 3)
    F = o['fit'][own].astype(np.float32); at = (np.arange(N, dtype=np.float32) + .5) / 2; tall = scan(i, j) - (F[..., 0] + F[..., 1] * at[None] + F[..., 2] * at[:, None]); known = np.isfinite(tall) & (F[..., 0] != 0)   # above the roof as it is drawn
    v, w_ = tall[known], own[known]; order = np.lexsort((v, w_)); v, w_ = v[order], w_[order]; first = np.searchsorted(w_, np.arange(len(L) + 2)); base = np.array([v[(a + b) // 2] if b > a + 30 else np.nan for a, b in zip(first[:-1], first[1:])], np.float32); of = {}   # the drawn height may be a little off: the middle height of what the laser saw there is the roof
    for q in np.flatnonzero(np.isfinite(base)): of.setdefault(L[q - 1][3], []).append(base[q])
    own_ = {k: float(np.median(v)) for k, v in of.items()}; at_ = {k: None for k in own_}; hill = {}   # houses that the scan of 2017 saw at the height they are drawn; others are newer, and then the photo shows an empty lot with weeds. The scan counts from the sea and the map is flat, so the neighbours say how high the ground is
    for q in range(1, len(L) + 1):
        k = L[q - 1][3]
        if k in own_ and at_[k] is None: at_[k] = L[q - 1][0].mean(0) // 125; hill.setdefault(tuple(at_[k]), []).append(own_[k])
    def ground(c, wide=1): v = [h for a in range(-wide, wide + 1) for b in range(-wide, wide + 1) for h in hill.get((c[0] + a, c[1] + b), [])]; return np.median(v) if len(v) > 9 or wide > 3 else ground(c, wide + 1)
    fair = {k: abs(own_[k] - ground(at_[k])) < 4.5 for k in own_}; stood = {q: fair[L[q - 1][3]] for q in range(1, len(L) + 1) if L[q - 1][3] in own_}
    base = np.array([base[q] if np.isfinite(base[q]) or not q else np.median(of[L[q - 1][3]]) if L[q - 1][3] in of else 0 for q in range(len(L) + 1)], np.float32); over = tall - base[own]
    over = np.where(known & (over > -3) & (over < 14), over, 0)
    top = np.r_[0, [r[1] for r in L]][own]; m = (yes & (F[..., 0] != 0) & (top > 4.5) & (top < 330)).astype(np.uint8); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, ONE) & (own > 0); lawn, shrub = [], []
    n, lab, st, _ = cv2.connectedComponentsWithStats(np.where(m > 0, 1, 0).astype(np.uint8), connectivity=4); size = np.bincount(own.ravel(), minlength=len(L) + 1) / 4
    seen_ = np.bincount(lab[o['sure']], minlength=n)
    for k in range(1, n):
        x, y, w, t, size_ = st[k]; big = size_ > 12000
        if size_ < 4 or seen_[k] < .4 * size_: continue   # hidden, unless it is one piece with green that is seen: the building in front may be newer than the photo
        X, Y, X1, Y1 = max(0, x - 3), max(0, y - 3), min(N, x + w + 3), min(N, y + t + 3); box = (slice(Y, Y1), slice(X, X1)); all_ = lab[box] == k; O = own[box]; ids, c = np.unique(O[all_], return_counts=True)
        rim = cv2.dilate(all_.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & (O == 0)   # beside the roof: does the green go on there?
        if rim.sum() > 3:
            q = int(ids[c.argmax()]) - 1; yy, xx = np.nonzero(rim); on = raw[np.clip(np.round(yy + Y + d[q][1]).astype(int), 0, N - 1), np.clip(np.round(xx + X + d[q][0]).astype(int), 0, N - 1)].sum() / max((cv2.dilate(all_.astype(np.uint8), np.ones((5, 5), np.uint8)) - all_).sum(), 1)
            if on > (.12 if size_ < 1600 else .35): continue
        for q, cnt in zip(ids, c):
            if q == 0 or q in stood: continue
            plain = size_ > 240 and cnt > 40 and L[q - 1][1] > 8 and ex[box][all_].mean() > .095 and (n_[box][all_] / (r[box][all_] + 1)).mean() > 2.1 and (g[box][all_] / (r[box][all_] + 1)).mean() > 1.07   # far out there is no scan at hand, and many shingle roofs are greenish: only what is plainly a plant
            if plain: stood[q] = bool(there(L[q - 1][0]))
        all_ = all_ & np.isin(O, [q for q in ids if stood.get(q)]); ids, c = np.unique(O[all_], return_counts=True)
        if all_.sum() < .4 * size_: continue
        how = lambda e: (float(ex[box][e].mean()), float(V[box][e].mean()), float((n_[box][e] / (r[box][e] + 1)).mean()), float((g[box][e] / (r[box][e] + 1)).mean()))
        high = over[box]; low = all_ & (high < .6) if known[box].any() else all_; wide = size_ > 1200 and low.sum() > .55 * size_
        if wide: low = all_ & (high < 1.5)
        low = cv2.morphologyEx(low.astype(np.uint8), cv2.MORPH_OPEN, ONE)
        if big:   # a whole green roof: with the part that lies in the shade of a tower, but without letters on it
            hull = np.zeros(low.shape, np.uint8); cv2.fillConvexPoly(hull, cv2.convexHull(np.argwhere(low)[:, ::-1].astype(np.int32)), 1); one_ = np.isin(O, np.flatnonzero(np.r_[False, [r[3] in {L[q - 1][3] for q in ids if q} for r in L]])); low = cv2.medianBlur((hull.astype(bool) & one_ & (yes[box] | (V[box] < 30))).astype(np.uint8), 3); all_ = all_ | (low > 0); ids, c = np.unique(O[all_], return_counts=True)
        cut = white(x0 + X / 2, y0 + Y / 2, (X1 - X) / 2, (Y1 - Y) / 2) if big else None; whole = back[box][yes[box] & all_][:, :3].mean(0) if big else None
        a, part, s2, _ = cv2.connectedComponentsWithStats(low, connectivity=4); low[(s2[:, 4] < 48)[part]] = 0
        for q, cnt in zip(ids, c):
            if q == 0 or cnt < 4: continue
            z = float(L[q - 1][1]); mine = (all_ & (O == q)).astype(np.uint8); e = low & mine
            if e.sum() > 16:
                roof = Polygon(L[q - 1][0]).buffer(0); t_ = whole if big else back[box][e > 0][:, :3].mean(0)
                for p in rings(e, 3, .3, x0 + X / 2, y0 + Y / 2, roof, .8 if big else 2., cut): lawn.append((p, z, tuple(t_), (*(d[q - 1] / 2), *how(e > 0), seen_[k] / size_, size_ / 4)))
            if wide: continue
            rest = mine & (1 - low); D = cv2.distanceTransform(cv2.copyMakeBorder(rest, 1, 1, 1, 1, cv2.BORDER_CONSTANT), cv2.DIST_L2, 3)[1:-1, 1:-1]
            for _ in range(200):
                e = int(D.argmax()); v, u = divmod(e, D.shape[1]); r_ = D[v, u]
                if r_ < .95: break
                rad = min(r_ + .15, 4.); yy, xx = np.ogrid[-v:D.shape[0] - v, -u:D.shape[1] - u]; e = yy * yy + xx * xx; circ = e <= rad * rad + .5; H = float(np.percentile(high[circ], 80)) if known[box].any() else 0.; D[e <= (rad * 1.1) ** 2 + .5] = 0
                if H > 4.5 or size[q] < 15 or ((H < .4 or size_ < 8) if known[box].any() else size_ < 12) or ex[box][circ].mean() < .055: continue
                shrub.append((x0 + (X + u + .5) / 2, y0 + (Y + v + .5) / 2, z, rad / 2, H, tuple(back[box][circ][:, :3].mean(0)), (*(d[q - 1] / 2), *how(circ), seen_[k] / size_, size_ / 4)))
    return dict(lawn=lawn, shrub=shrub)


def one(q):
    i, j = q; name = f'{W}/roofs/summer/{i * 4}_{j * 4}.pkl'
    if os.path.exists(name) or not all(os.path.exists(f'{W}/naip/{i * 2 + a}_{j * 2 + b}.npz') for a in (0, 1) for b in (0, 1)): return q, 0, 0, None
    o = look(ROOFS, i, j); s = solve(o, i, j); pickle.dump(s, open(name, 'wb')); return q, len(s['lawn']), len(s['shrub']), o['ks']


def begin(site): global ROOFS; cv2.setNumThreads(1); ROOFS = Roofs(site)


if __name__ == '__main__':
    from photos import CORE
    os.makedirs(W + '/roofs/summer', exist_ok=True); squares = list(CORE); t = time.time()
    if 'all' in sys.argv: squares += sorted({(int(f.split('_')[0]) // 2, int(f.split('_')[1][:-4]) // 2) for f in os.listdir(W + '/naip')} - set(CORE))
    with Pool(int(next((v for v in sys.argv[2:] if v.isdigit()), 3)), begin, (sys.argv[1],)) as own:
        for n, v in enumerate(own.imap_unordered(one, squares)): print(n + 1, len(squares), *v, round(time.time() - t), 's', flush=True)
