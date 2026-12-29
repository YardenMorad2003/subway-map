"""Finds the containers in the yards of the ports on free aerial photos (New Jersey 2020, New York City 2022), so that each stack stands where one stood that day, in its colour. How many boxes high a stack is, is made up.

A box is a bar of 12.2 x 2.44 m of one colour that is no asphalt. Rows run along a few directions in each port, which are given below; in every patch of 90 m the direction that explains most of the picture wins."""
import math

import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates, uniform_filter1d, minimum_filter, maximum_filter

from photo import Photo

# where: corners of the yard on the map; photo; directions of its rows in degrees against the clock from east; how high the stacks get
PORTS = {
    'newark': ([(-17560, -4640), (-17300, -4310), (-16770, -4640), (-16430, -4930), (-16700, -5130), (-16330, -5330), (-16480, -5560), (-17100, -5000)], 'nj', (50.6, -39.4), 4.4),
    'maher': ([(-17650, -4960), (-17480, -4990), (-15985, -6235), (-16150, -6620), (-16420, -6780), (-16960, -6420), (-17280, -5920), (-17640, -5300)], 'nj', (50.7, -39.3), 3.6),
    'apm': ([(-17900, -7050), (-17750, -6620), (-17420, -6420), (-16470, -6750), (-16400, -6980), (-16760, -7760), (-17450, -7440), (-17700, -7330)], 'nj', (-26.5, 62.2), 2.8),
    'corbin': ([(-18220, -6220), (-18040, -6190), (-17990, -6500), (-18150, -6700), (-18230, -6600)], 'nj', (74, -16), 4),
    'bayonne': ([(-11650, -5920), (-11320, -5920), (-10650, -6380), (-10180, -6480), (-9900, -6700), (-10060, -6900), (-10650, -6560), (-11420, -6200)], 'nj', (-29, 61, 14.5), 3.8),
    'howland': ([(-20260, -9900), (-19700, -9500), (-19300, -9850), (-19350, -10300), (-19900, -10700), (-20380, -10250)], 'nj', None, 3.6),
    'redhook': ([(-5120, -4930), (-4900, -4800), (-4560, -4420), (-4430, -4520), (-4560, -4880), (-4870, -5200)], '2022', None, 3),
}


def inside(poly, x, y):
    r = np.zeros(x.shape, bool)
    for (a, b), (c, d) in zip(poly, poly[1:] + poly[:1]): r ^= ((b > y) != (d > y)) & (x < (c - a) * (y - b) / ((d - b) or 1e-9) + a)
    return r


def find(poly, source, ways, high, name, quick=False):
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]; p = Photo(min(xs) - 60, min(ys) - 60, max(xs) + 60, max(ys) + 60, 18, source); a = p.a.astype(np.float32); m = p.metre
    a = gaussian_filter(a, (.35, .35, 0)); top, low = a.max(2), a.min(2); lum = a.mean(2); sat = (top - low) / np.maximum(top, 1); base = np.median(lum[(sat < .12)]); quick or print(name, a.shape, 'asphalt', round(float(base)))
    green = (a[..., 1] > a[..., 0] * 1.02) & (a[..., 1] > a[..., 2] * 1.02) & (sat < .35); box = ((sat > .23) & (lum > 48) & ~(green & (sat < .22)) & ~((a[..., 2] >= top - 1) & (lum < 62))) | (lum > base + 58)
    box &= ~((lum < .52 * base) & (a[..., 2] >= top - 6))   # shade is dark and blue
    n = int(17 / m); big = maximum_filter(minimum_filter((lum > base + 45).astype(np.uint8), n), int(n * 1.25)); box &= big == 0; soft = box.astype(np.float32)   # large white roofs are no boxes
    if quick and soft.mean() < .008: return []
    cx, cy, R = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, math.hypot(max(xs) - min(xs), max(ys) - min(ys)) / 2 + 20; step = .5; best = []
    def lay(deg, both=False):
        t = math.radians(deg); c, s = math.cos(t), math.sin(t); g = np.arange(-R, R, step, np.float32); U, V = np.meshgrid(g, g); X, Y = cx + U * c - V * s, cy + U * s + V * c; u, v = p.where(X, Y); q = [np.asarray(v, np.float32), np.asarray(u, np.float32)]; ok = inside(poly, X, Y)
        M = map_coordinates(soft, q, order=1, cval=0) * ok; C = [map_coordinates(a[..., i], q, order=1) for i in range(3)]; L, W = int(12.2 / step), 5; res = [X, Y]
        for long in (L, L // 2) if both else (L,):
            f = lambda z: uniform_filter1d(uniform_filter1d(z, long, axis=1), W, axis=0); cover = f(M); mean = [f(z) for z in C]; res += [cover, mean, np.sqrt(sum(uniform_filter1d((uniform_filter1d(z, W, axis=0) - k) ** 2, long, axis=1) for z, k in zip(C, mean)))]
        return res
    if ways is None:   # the long sides of the boxes make most of the edges in the picture
        gx, gy = np.gradient(gaussian_filter(lum, .8), axis=1), -np.gradient(gaussian_filter(lum, .8), axis=0); u, v = np.meshgrid(np.arange(a.shape[1]), np.arange(a.shape[0])); near = maximum_filter(soft, 5) > 0; strong = np.hypot(gx, gy) * near; along = (np.degrees(np.arctan2(gy, gx)) + 90) % 180; hist = np.bincount((along * 2).astype(int).ravel() % 360, np.minimum(strong, 60).ravel() ** 2, 360); hist = np.convolve(np.r_[hist[-6:], hist, hist[:6]], np.ones(13) / 13, 'same')[6:-6]
        ways = [int(hist.argmax()) / 2]; rest = hist * (np.minimum(np.abs(np.arange(360) / 2 - ways[0]), 180 - np.abs(np.arange(360) / 2 - ways[0])) > 20); ways += [int(rest.argmax()) / 2] if rest.max() > hist.max() * .3 else []; quick or print('  directions', ways)
    layers = []
    for d in ways:   # the exact direction
        if quick: layers.append((d, *lay(d, True))); continue
        tries = [(float(((c := lay(d + e))[2] > .82).__and__(c[4] < 30).mean()), d + e) for e in (-2, -1, 0, 1, 2)]; d = max(tries)[1]; layers.append((d, *lay(d, True)))
    found = []
    for d, X, Y, cover, mean, spread, *short in layers:
        used = np.zeros(cover.shape, bool); W = 5
        for long, cover, mean, spread, least in ((12.2, cover, mean, spread, .56), (12.2, cover, mean, spread, .44), (6.1, *short, .60)):   # long boxes first, then those half as long where one still fits
            good = cover - spread / 150; L = int(long / step) + 1; order = np.argwhere(good > least); order = order[np.argsort(-good[tuple(order.T)], kind='stable')]; h, w = L // 2, W // 2
            for j, i in order:
                if used[max(0, j - w):j + w + 1, max(0, i - h):i + h + 1].any(): continue
                used[max(0, j - w):j + w + 1, max(0, i - h):i + h + 1] = True; found.append((float(good[j, i]) * long / 12.2, float(X[j, i]), float(Y[j, i]), d, [int(z[j, i]) for z in mean], long))
    # where two directions claim the same ground, the one with more of the picture around wins
    best, cell = {}, 45
    for g, x, y, d, c, _ in found: k = (int(x // cell), int(y // cell)); best.setdefault(k, {}).setdefault(d, 0); best[k][d] += g
    def score(x, y, d): i, j = int(x // cell), int(y // cell); return sum(best.get((i + a, j + b), {}).get(d, 0) * (2 if not a and not b else .5) for a in (-1, 0, 1) for b in (-1, 0, 1))
    keep = [f for f in found if f[3] == max((l[0] for l in layers), key=lambda d: score(f[1], f[2], d))]; out = []
    hash_ = lambda a, b: math.sin(a * 12.9898 + b * 78.233) * 43758.5453 % 1
    for g, x, y, d, c, long in keep:
        i, j = x / 70, y / 70; field = .5 + .5 * math.sin(i * 1.7 + 3 * math.sin(j)) * math.cos(j * 1.3 + 2 * math.sin(i * .7)); lonely = score(x, y, d) < 12; tiers = 1 + round((high - 1) * min(1, (.35 + .65 * field)) - (hash_(round(x), round(y)) > .6) * .9); tiers = max(1, min(tiers, 5)) if not lonely else 1
        out.append((round(x, 1), round(y, 1), d, tiers, c, long))
    quick or print('  ', name, len(out), 'stacks', [(round(l[0], 1), sum(o[2] == l[0] for o in out)) for l in layers]); return out


def all_ports(): return {k: find(*v, k) for k, v in PORTS.items()}


if __name__ == '__main__':
    import json, sys
    names = sys.argv[2:] or list(PORTS); json.dump({k: find(*PORTS[k], k) for k in names}, open(sys.argv[1], 'w'))
