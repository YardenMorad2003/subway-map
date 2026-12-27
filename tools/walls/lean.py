"""How far the federal photos lean, for every 250 m.

usage: python3 tools/walls/lean.py score PART PARTS, then python3 tools/walls/lean.py fit      after naip.py

A roof h metres high appears L x h metres away from its true place, the same way all over a few hundred metres. We know every roof's outline and height, so L is the shift for which the outlines
lie on edges in the photo. The best L of a window can be a fluke, so windows vote together: along a flight line it changes slowly. Writes walls/lean_{key}.npz: lo, the window at [0, 0]; L; q, how clear; n.
"""
import glob
import os
import sys

import cv2
import numba as nb
import numpy as np
from scipy.ndimage import maximum_filter

from naip import KEYS, W, squares
from scene import photo, walls

LX, LY = np.arange(-33, 34) * .02, np.arange(-22, 23) * .03; ALL = np.array([(a, b) for a in LX for b in LY]); NX, NY = len(LX), len(LY); PAD = 150


@nb.njit(cache=True, fastmath=True)
def score(gx, gy, u, v, N, h, L):
    out = np.zeros(len(L))
    for k in range(len(L)):
        for i in range(len(u)):
            a = int(u[i] + L[k, 0] * h[i] * 2); b = int(v[i] - L[k, 1] * h[i] * 2)
            if 0 <= a < gx.shape[1] - 1 and 0 <= b < gx.shape[0] - 1: out[k] += abs(gx[b, a] * N[i, 0] - gy[b, a] * N[i, 1])
    return out


def outlines(i, j):
    E = walls(i // 2, j // 2); r = np.random.default_rng(1)
    if E is None: return None
    c = (E['a'] + E['b']) / 2 - (i * 1000, j * 1000); I = np.flatnonzero((c >= 0).all(1) & (c < 1000).all(1) & (E['l'] > 2) & (E['top'] > 5) & (E['top'] < 260) & (E['top'] - E['foot'] > 3))
    if len(I) < 50: return None
    m = np.maximum(1, E['l'][I].astype(int)); q = np.repeat(I, m); t = np.concatenate([(np.arange(n) + .5) / n for n in m])[:, None]; p = E['a'][q] * (1 - t) + E['b'][q] * t - (i * 1000, j * 1000); w = np.clip(p // 250, 0, 3) @ [4, 1]; out = []
    for a in range(16): s = r.permutation(np.flatnonzero(w == a))[:1500]; out.append((p[s], E['N'][q[s]], E['top'][q[s]]))
    return out


def measure(key, i, j):
    f = f'{W}/z/{key}/{i}_{j}.npz'; parts = None if os.path.exists(f) or not os.path.exists(f'{W}/n/{key}/{i}_{j}.jpg') else outlines(i, j)
    if parts is None: return
    g = cv2.GaussianBlur(photo(key, i, j), (0, 0), 1.).astype(np.float32) @ np.float32([.3, .4, .3]); gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0) / 8, cv2.Sobel(g, cv2.CV_32F, 0, 1) / 8; k = np.minimum(1, 12 / np.maximum(np.hypot(gx, gy), 1e-3)); gx, gy = gx * k, gy * k; out = np.zeros((16, len(ALL)), np.float16)
    for a, (p, N, h) in enumerate(parts):
        if len(p) >= 100: out[a] = score(gx, gy, (p[:, 0] + PAD) * 2, (1000 - p[:, 1] + PAD) * 2, N, h, ALL) / len(p)
    os.makedirs(os.path.dirname(f), exist_ok=True); np.savez(f, s=out, n=[len(p[0]) for p in parts])


def peak(s, i, j):
    """Between the steps of the grid."""
    r = [LX[i], LY[j]]; top = lambda a, b, c: np.clip(.5 * (a - c) / (a - 2 * b + c - 1e-6), -.5, .5)
    if 0 < i < NX - 1: r[0] += .02 * top(s[i - 1, j], s[i, j], s[i + 1, j])
    if 0 < j < NY - 1: r[1] += .03 * top(s[i, j - 1], s[i, j], s[i, j + 1])
    return r


def fit(key):
    F = glob.glob(f'{W}/z/{key}/*.npz'); at = np.array([[int(v) for v in os.path.basename(f)[:-4].split('_')] for f in F]); lo = at.min(0) * 4 - 1; size = at.max(0) * 4 + 5 - lo; S = np.zeros((*size, NX, NY), np.float32); n = np.zeros(size)
    for f, (i, j) in zip(F, at):
        d = np.load(f); s, m = d['s'].astype(np.float32), d['n']; z = (s - s.mean(1, keepdims=True)) / (s.std(1, keepdims=True) + 1e-6) * np.sqrt(np.minimum(m, 1500) / 1500)[:, None]; z[m < 100] = 0; a, b = i * 4 - lo[0], j * 4 - lo[1]; S[a:a + 4, b:b + 4] = z.reshape(4, 4, NX, NY); n[a:a + 4, b:b + 4] = m.reshape(4, 4)
    S = np.clip(S, -1, 8); wide = np.stack([maximum_filter(s, size=(1, 5, 3)) for s in S]); near = [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1)]; shift = lambda v, a, b: np.roll(np.roll(v, a, 0), b, 1)   # neighbours may lean a little differently
    vote = S + sum(shift(wide, a, b) * (.3 if a * b else .45) for a, b in near if a or b); L = ALL[vote.reshape(*size, -1).argmax(-1)]
    for _ in range(6):   # agree with the neighbours, or stand by one's own evidence
        c = np.stack([shift(L, a, b) for a, b in near], 2); x, y = np.clip(np.round((c[..., 0] - LX[0]) / .02).astype(int), 0, NX - 1), np.clip(np.round((c[..., 1] - LY[0]) / .03).astype(int), 0, NY - 1); I, J = np.ogrid[:size[0], :size[1]]
        same = (np.hypot(*np.moveaxis(c[:, :, :, None] - c[:, :, None], -1, 0)) < .09).sum(-1); L = np.take_along_axis(c, (wide[I[..., None], J[..., None], x, y] + same * .35).argmax(-1)[..., None, None], 2)[:, :, 0]
    fine, q = L.copy(), np.zeros(size); known = np.argwhere(n >= 100)
    for a, b in known:
        s = S[a, b].copy()
        for da, db in near:
            u, v = a + da, b + db
            if (da or db) and 0 <= u < size[0] and 0 <= v < size[1] and np.hypot(*(L[u, v] - L[a, b])) < .09: s += .35 * S[u, v]
        t = np.where(np.hypot(*(ALL - L[a, b]).T).reshape(NX, NY) < .075, s, -9); i, j = np.unravel_index(t.argmax(), t.shape); fine[a, b] = peak(s, i, j); q[a, b] = S[a, b, i, j]
    out = fine.copy()
    for a, b in known:   # a level plane through the windows of the same flight line
        U, V = np.meshgrid(np.arange(max(0, a - 3), min(size[0], a + 4)), np.arange(max(0, b - 4), min(size[1], b + 5)), indexing='ij'); ok = (np.hypot(*np.moveaxis(fine[U, V] - fine[a, b], -1, 0)) < .03 + .05 * np.hypot(U - a, V - b)) & (n[U, V] >= 100)
        if ok.sum() < 6: continue
        X, Y, w0 = np.c_[np.ones(ok.sum()), (U - a)[ok], (V - b)[ok]], fine[U, V][ok], np.sqrt(np.clip(q[U, V][ok], .3, 6)); w = w0
        for _ in range(3): c = np.linalg.lstsq(X * w[:, None], Y * w[:, None], rcond=None)[0]; w = w0 / (1 + (np.hypot(*(Y - X @ c).T) / .02) ** 2) ** .5
        if np.hypot(*(c[0] - fine[a, b])) < .12: out[a, b] = c[0]
    np.savez(f'{W}/lean_{key}.npz', lo=lo, L=out, q=q, n=n); print(key, len(known), 'windows, clearness', np.median(q[n > 1000]).round(1), flush=True)


if __name__ == '__main__':
    cv2.setNumThreads(1)
    if sys.argv[1] == 'fit': [fit(k) for k in KEYS]
    else:
        for key in KEYS:
            for i, j in squares()[int(sys.argv[2])::int(sys.argv[3])]: measure(key, int(i), int(j))
