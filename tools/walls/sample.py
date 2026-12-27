"""Reads the colour of every building's walls from the leaning photos, apart for walls in the sun and in the shade.

usage: python3 tools/walls/sample.py PART PARTS      after lean.py, sun.py and streets.py

Writes walls/s/{key}/{i}_{j}.npy, a row per building, side and light: 4 x building + 2 on a street + 1 in the sun; how many samples; how well the sun is known; cosine to the sun; how far the wall leans into
view; the mean colour of its dark, middle and bright thirds; the sun's azimuth and elevation; and the way the wall faces, in eighths of a turn from east.
"""
import os
import sys

import cv2
import numba as nb
import numpy as np

from naip import KEYS, W, squares
from scene import PAD, SHAPES, cover, heights, look, photo, walls


@nb.njit(cache=True, fastmath=True)
def light(T, p, z, N, s, rise, out):
    """Is a point of a wall in the sun? T: heights at 1 m."""
    top = T.max()
    for n in range(len(p)):
        out[n] = N[n, 0] * s[0] + N[n, 1] * s[1] > .02; x, y, k = p[n, 0] + N[n, 0] * 1.2, -p[n, 1] - N[n, 1] * 1.2, 1.
        while out[n] and z[n] + k * rise <= top:
            u, v = int(x + s[0] * k), int(y - s[1] * k)
            if u < 0 or v < 0 or u >= T.shape[1] or v >= T.shape[0]: break
            if T[v, u] > z[n] + k * rise + .6: out[n] = False
            k += 1. if k < 30 else 2.


def square(i, j):
    todo = [k for k in KEYS if not os.path.exists(f'{W}/s/{k}/{i}_{j}.npy') and os.path.exists(f'{W}/n/{k}/{i}_{j}.jpg')]; E = walls(i // 2, j // 2)
    if E is None or not todo: return
    front = np.load(f'{SHAPES}/fronts/{i // 2}_{j // 2}.npy') >= 0; c = (E['a'] + E['b']) / 2 - (i * 1000, j * 1000); good = ~np.isnan(E['foot']) & (E['l'] > 1.2) & (E['top'] > 3.5); H, T = heights(i, j); S = len(H); flat = H.reshape(S // 2, 2, S // 2, 2).max((1, 3)); corner = np.array([i * 1000 - PAD, (j + 1) * 1000 + PAD])
    for key in todo:
        im = photo(key, i, j); f, g = np.load(f'{W}/lean_{key}.npz'), np.load(f'{W}/sun_{key}.npz')['sun']; lean, known, lo, rows = f['L'], f['n'], f['lo'], []
        for a, b in np.ndindex(4, 4):
            w = i * 4 + a - lo[0], j * 4 + b - lo[1]; L = lean[w]; az, el, fit, _ = g[w]; k = np.flatnonzero(good & (c[:, 0] // 250 == a) & (c[:, 1] // 250 == b) & (-(E['N'] @ L) > .05))
            if np.hypot(*L) <= .05 or known[w] < 100 or fit < .12 or not len(k): continue
            u, v, m = (a * 250 + PAD) * 2, ((3 - b) * 250 + PAD) * 2, 280; box = slice(max(0, v - m), v + 500 + m), slice(max(0, u - m), u + 500 + m); C = np.full((S, S), 1e4, np.float32); C[box] = cover(T[box], L[0], L[1])
            A, B, N = E['a'][k] - corner, E['b'][k] - corner, E['N'][k]; cap = len(k) * 400 + 4000; wall, high, along, rgb = np.empty(cap, np.int32), np.empty(cap, np.float32), np.empty(cap, np.float32), np.empty((cap, 3), np.uint8)
            n = look(im, C, A, B, N, E['foot'][k].astype(float), E['top'][k], L[0], L[1], wall, high, along, rgb); e = wall[:n]
            if n < 5: continue
            s = np.array([np.cos(np.radians(az)), np.sin(np.radians(az))]); lit = np.zeros(n, np.bool_); light(flat, A[e] + (B[e] - A[e]) * along[:n, None], high[:n].astype(float), N[e], s, np.tan(np.radians(el)), lit)
            q = rgb[:n].astype(np.float32); row = E['building'][k][e] * 4 + front[k][e] * 2 + lit; o = np.lexsort((q @ np.float32([.3, .55, .15]), row)); row, q, e = row[o], q[o], e[o]; who, start, many = np.unique(row, return_index=True, return_counts=True); of = np.repeat(np.arange(len(who)), many)
            rank = (np.arange(n) - np.repeat(start, many) + .5) / np.repeat(many, many); mean = lambda v: np.bincount(of, v) / many; r = [who, many, np.full(len(who), fit), mean((N @ s)[e]) * np.cos(np.radians(el)), mean(-(N @ L)[e])]
            for low, top in ((.08, .33), (.33, .66), (.66, .93)): t = ((rank >= low) & (rank <= top)).astype(float); r += [np.bincount(of, t * q[:, z]) / np.maximum(np.bincount(of, t), 1e-6) for z in range(3)]
            rows.append(np.stack(r + [np.full(len(who), az), np.full(len(who), el), (np.round(np.degrees(np.arctan2(N[:, 1], N[:, 0])) / 45) % 8)[e][start]], 1))
        os.makedirs(f'{W}/s/{key}', exist_ok=True); np.save(f'{W}/s/{key}/{i}_{j}.npy', np.concatenate(rows) if rows else np.zeros((0, 17)))


if __name__ == '__main__':
    cv2.setNumThreads(1)
    for i, j in squares()[int(sys.argv[1])::int(sys.argv[2])]: square(int(i), int(j))
