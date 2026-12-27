"""Where the sun stood when each photo was taken, for every 250 m.

usage: python3 tools/walls/sun.py score PART PARTS, then python3 tools/walls/sun.py fit      after lean.py

Heights tell which ground lies in shadow for any sun; the right sun is the one whose light and shadow match the bright and dark ground of the photo. A window is judged together with those around it that
lean alike, which are from the same flight. Writes walls/sun_{key}.npz: sun[a, b] = azimuth in degrees from east, elevation, how well it fits (0 to 1), spots; windows as in lean_{key}.npz.
"""
import glob
import os
import sys

import cv2
import numba as nb
import numpy as np

from naip import KEYS, W, squares
from scene import PAD, heights, photo

AZ, EL = np.arange(-190, 11, 10.), np.array([15, 22, 30, 38, 46, 54, 62, 70.]); STEP = 4


@nb.njit(cache=True, fastmath=True)
def score(T, bright, ground, az, el, at, m, out):
    top = T.max(); S = len(T); tan = np.tan(el * np.pi / 180)
    for a in range(len(az)):
        c, s = np.cos(az[a] * np.pi / 180), np.sin(az[a] * np.pi / 180)
        for wv in range(4):
            for wu in range(4):
                n = 0; lit = np.zeros(len(el)); both = np.zeros(len(el)); one = 0.; two = 0.
                for v in range(at + wv * m, at + wv * m + m):
                    for u in range(at + wu * m, at + wu * m + m):
                        if not ground[v, u]: continue
                        steep = 0.   # the slope of the lowest sun that reaches this spot
                        for k in range(1, 75):
                            p, q = int(u + c * k + .5), int(v - s * k + .5)
                            if p < 0 or q < 0 or p >= S or q >= S or top / (k * STEP) < steep: break
                            steep = max(steep, T[q, p] / (k * STEP))
                        n += 1; one += bright[v, u]; two += bright[v, u] ** 2
                        for e in range(len(el)):
                            if tan[e] > steep: lit[e] += 1; both[e] += bright[v, u]
                for e in range(len(el)):
                    if n >= 80 and lit[e] >= 15 and n - lit[e] >= 15: p = lit[e] / n; out[a, e, wv, wu] = (both[e] / n - p * one / n) / np.sqrt(p * (1 - p) * max(two / n - (one / n) ** 2, 1e-9))


def measure(i, j):
    todo = [k for k in KEYS if not os.path.exists(f'{W}/sun/{k}/{i}_{j}.npz') and os.path.exists(f'{W}/n/{k}/{i}_{j}.jpg')]
    if not todo: return
    S = (1000 + 2 * PAD) // STEP; T = heights(i, j)[1].reshape(S, STEP * 2, S, STEP * 2).max((1, 3)); m = 250 // STEP; at = PAD // STEP + 1
    for k in todo:
        f = np.load(f'{W}/lean_{k}.npz'); u, v = i * 4 + 1 - f['lo'][0], j * 4 + 1 - f['lo'][1]; l = np.nanmedian(f['L'][u:u + 2, v:v + 2].reshape(-1, 2), 0); hidden = np.zeros_like(T)
        for z in range(0, int(T.max()) + STEP, STEP): hidden = np.maximum(hidden, cv2.warpAffine(((T >= z) & (T > 0)).astype(np.float32), np.float32([[1, 0, l[0] * z / STEP], [0, 1, -l[1] * z / STEP]]), (S, S)))
        ground = (hidden < .3) & (T <= 0); bright = np.log(photo(k, i, j).astype(np.float32).mean(2) + 8).reshape(S, STEP * 2, S, STEP * 2).mean((1, 3)); out = np.zeros((len(AZ), len(EL), 4, 4)); score(T, bright, ground, AZ, EL, at, m, out)
        n = ground[at:at + 4 * m, at:at + 4 * m].reshape(4, m, 4, m).sum((1, 3)); os.makedirs(f'{W}/sun/{k}', exist_ok=True); np.savez(f'{W}/sun/{k}/{i}_{j}.npz', s=out.transpose(3, 2, 0, 1)[:, ::-1].astype(np.float32), n=n.T[:, ::-1])


def fit(key):
    f = np.load(f'{W}/lean_{key}.npz'); lo, L = f['lo'], np.nan_to_num(f['L']); size = L.shape[:2]; S, n, R = np.zeros((*size, len(AZ), len(EL)), np.float32), np.zeros(size, np.float32), 3
    for p in glob.glob(f'{W}/sun/{key}/*.npz'):
        i, j = (int(v) for v in os.path.basename(p)[:-4].split('_')); d = np.load(p); a, b = i * 4 - lo[0], j * 4 - lo[1]
        if a >= 0 and b >= 0 and a + 4 <= size[0] and b + 4 <= size[1]: S[a:a + 4, b:b + 4], n[a:a + 4, b:b + 4] = d['s'], d['n']
    out = np.zeros((*size, 4), np.float32); top = lambda a, b, c: np.clip((a - c) / (2 * (a - 2 * b + c) - 1e-9), -.5, .5)
    for a, b in np.argwhere(n > 0):
        A, B = slice(max(0, a - R), a + R + 1), slice(max(0, b - R), b + R + 1); da, db = np.ogrid[A.start:min(A.stop, size[0]), B.start:min(B.stop, size[1])]; w = np.exp(-((L[A, B] - L[a, b]) ** 2).sum(-1) / .02 - ((da - a) ** 2 + (db - b) ** 2) / 4) * np.minimum(n[A, B], 900); s = np.tensordot(w, S[A, B], 2) / max(w.sum(), 1e-6)
        x, y = np.unravel_index(s.argmax(), s.shape); az, el = AZ[x], EL[y]
        if 0 < x < len(AZ) - 1: az += 10 * top(s[x - 1, y], s[x, y], s[x + 1, y])
        if 0 < y < len(EL) - 1: el += 8 * top(s[x, y - 1], s[x, y], s[x, y + 1])
        out[a, b] = az, el, s.max(), n[a, b]
    np.savez(f'{W}/sun_{key}.npz', sun=out, lo=lo); print(key, 'fit', np.median(out[n > 0][:, 2]).round(2), flush=True)


if __name__ == '__main__':
    cv2.setNumThreads(1)
    if sys.argv[1] == 'fit': [fit(k) for k in KEYS]
    else: [measure(int(i), int(j)) for i, j in squares()[int(sys.argv[2])::int(sys.argv[3])]]
