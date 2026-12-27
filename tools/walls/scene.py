"""What stands where, for the other tools here: walls, heights and photos of a place, and which wall a photo shows."""
import functools
import os

import cv2
import numba as nb
import numpy as np

from naip import W
SHAPES = os.path.dirname(W) + '/shapes'; CELL = 2000; PAD = 150


@functools.lru_cache(6)
def walls(i, j):
    """The walls of a 2 km square of roofs.py: ends a and b, the way out N, length l, foot, top, roof, and the building (its number in tidy_*.npy)."""
    f = f'{SHAPES}/cells/{i}_{j}.npz'
    if not os.path.exists(f): return None
    d = dict(np.load(f)); a = d['xy'] / 10 + np.array([i, j]) * CELL; n = d['n']; at = np.r_[0, np.cumsum(n)]; roof = np.repeat(np.arange(len(n)), n); after = np.arange(1, len(a) + 1); after[at[1:] - 1] = at[:-1]; b = a[after]; e = b - a; l = np.hypot(*e.T)
    turn = np.sign(np.add.reduceat(a[:, 0] * b[:, 1] - b[:, 0] * a[:, 1], at[:-1]))[roof]; N = np.c_[e[:, 1], -e[:, 0]] / np.maximum(l, 1e-6)[:, None] * turn[:, None]
    return dict(a=a, b=b, N=N, l=l, foot=d['foot'], top=np.where(d['kind'] > 0, d['eaves'], d['top'])[roof], roof=roof, building=d['near'][np.repeat(np.arange(len(d['count'])), d['count'])[roof]], n=n, high=d['top'], xy=a, at=at)


@functools.lru_cache(16)
def _photo(key, i, j): f = f'{W}/n/{key}/{i}_{j}.jpg'; return cv2.imread(f) if os.path.exists(f) else None


def photo(key, i, j, pad=PAD):
    """One square kilometre with `pad` metres around it, blue green red: column (x - 1000 i + pad) * 2, row (1000 (j + 1) + pad - y) * 2."""
    p = pad * 2; out = np.zeros((2000 + 2 * p, 2000 + 2 * p, 3), np.uint8)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            q = _photo(key, i + a, j + b); x, y = p + a * 2000, p - b * 2000
            if q is not None: X, Y, X1, Y1 = max(0, x), max(0, y), min(len(out), x + 2000), min(len(out), y + 2000); out[Y:Y1, X:X1] = q[Y - y:Y1 - y, X - x:X1 - x]
    return out


def heights(i, j, pad=PAD):
    """Heights on the same grid as photo(): of roofs alone, and with the trees of the 2017 scan."""
    S = 1000 + 2 * pad; H = np.zeros((S * 2, S * 2), np.float32); ox, oy = i * 1000 - pad, j * 1000 - pad
    for I in range(ox // CELL, (ox + S) // CELL + 1):
        for J in range(oy // CELL, (oy + S) // CELL + 1):
            E = walls(I, J)
            if E is None: continue
            xy, at = E['xy'] - (ox, oy), E['at']; lo, hi = np.minimum.reduceat(xy, at[:-1]), np.maximum.reduceat(xy, at[:-1])
            for r in np.argsort(E['high'], kind='stable'):
                if hi[r].min() >= 0 and lo[r].max() <= S: cv2.fillPoly(H, [np.round(np.c_[xy[at[r]:at[r + 1], 0], S - xy[at[r]:at[r + 1], 1]] * 32).astype(np.int32)], float(E['high'][r]), shift=4)
    D = np.zeros_like(H)
    for a in range(ox // 500, (ox + S) // 500 + 1):
        for b in range(oy // 500, (oy + S) // 500 + 1):
            f = f'{SHAPES}/scan/{a}_{b}.npy'
            if not os.path.exists(f): continue
            g = np.load(f)[::-1]; x, y = (a * 500 - ox) * 2, (oy + S - (b + 1) * 500) * 2; X, X1, Y, Y1 = max(0, x), min(2 * S, x + 1000), max(0, y), min(2 * S, y + 1000)
            if X1 > X and Y1 > Y: D[Y:Y1, X:X1] = g[Y - y:Y1 - y, X - x:X1 - x]
    z = np.where(D > 0, (D - 1000) / 100, np.nan); low = cv2.erode(cv2.resize(np.nan_to_num(z, nan=1e3).astype(np.float32), None, fx=.125, fy=.125, interpolation=cv2.INTER_NEAREST), np.ones((9, 9), np.uint8))
    tree = np.nan_to_num(z - cv2.resize(cv2.blur(low, (9, 9)), (2 * S, 2 * S))); tree[(H > 0) | (tree < 2.5) | (tree > 28)] = 0; return H, np.maximum(H, tree.astype(np.float32))


@nb.njit(cache=True, fastmath=True)
def cover(H, lx, ly):
    """The height of what each pixel shows, in a photo that leans by (lx, ly) metres per metre of height."""
    h, w = H.shape; out = np.zeros((h, w), np.float32); step = min(1. / max(max(abs(lx), abs(ly)) * 2, .02), 8.)
    for v in range(h):
        for u in range(w):
            z = H[v, u]
            if z <= 0: continue
            for k in range(int(z / step) + 2):
                t = min(k * step, z); a = int(u + lx * t * 2 + .5); b = int(v - ly * t * 2 + .5)
                if 0 <= a < w and 0 <= b < h and t > out[b, a]: out[b, a] = t
    return out


@nb.njit(cache=True, fastmath=True)
def look(im, C, a, b, N, foot, top, lx, ly, wall, high, along, rgb):
    """Samples the walls that lean into view: which wall, how high, how far along it, and the colour. Returns how many."""
    h, w, _ = im.shape; n = 0; cap = len(wall)
    for i in range(len(a)):
        f = -(lx * N[i, 0] + ly * N[i, 1]); H = top[i] - foot[i]; wide = f * H   # metres of photo the wall takes up
        if f < .06 or H < 3 or wide < .8: continue
        na = max(1, int(np.hypot(b[i, 0] - a[i, 0], b[i, 1] - a[i, 1]) / .7)); nh = max(1, int(wide / .45))
        if na * nh > 3000: r = np.sqrt(na * nh / 3000.); na = max(1, int(na / r)); nh = max(1, int(nh / r))
        for p in range(na):
            t = (p + .5) / na; x = a[i, 0] + (b[i, 0] - a[i, 0]) * t; y = a[i, 1] + (b[i, 1] - a[i, 1]) * t
            for q in range(nh):
                s = (q + .5) / nh; z = foot[i] + H * s
                if (1 - s) * wide < .35 or s * wide < .2: continue   # neither the edge of the roof nor the ground
                u = int((x + lx * z) * 2); v = int(-(y + ly * z) * 2)
                if u < 1 or v < 1 or u >= w - 1 or v >= h - 1 or C[v, u] > z + 1.2 + .25 / max(f, .1): continue
                if n >= cap: return n
                wall[n] = i; high[n] = z; along[n] = t; rgb[n, 0] = im[v, u, 2]; rgb[n, 1] = im[v, u, 1]; rgb[n, 2] = im[v, u, 0]; n += 1
    return n
