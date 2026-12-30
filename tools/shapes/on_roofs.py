"""Finds what stands on flat roofs in the city's laser scan of 2017: lift and stair houses, water tanks (also those on top of a lift house), cooling towers, air conditioners and ducts.

usage: python3 tools/shapes/on_roofs.py site/data [i_j ...]      after scan.py; reads $PHOTO_WORK/shapes/scan, rewrites the things in site/data/d/ and writes site/data/tops.json

Works from the roofs the map shows, not from the city's records, so it can run again at any time: after pack.py, and after tools/icons has drawn more buildings.
Buildings without a scan at hand keep what they have. tools/shapes/pack.py describes the format; here a thing on roof 255 stands on the last thing that isn't.
tops.json has the same for the buildings of icons.json, whose roofs aren't in d/: {"i_j": bytes, deflated, in base64}, being uint32 T and then
  [T] height of the roof, 2 bytes, 0.1 m   [T] x, y, 2 bytes each, 0.1 m from the square's south-west corner   [T] half width, half depth, 0.2 m   [T] angle, 180/256 degrees, even: machines.py marks its machines with odd ones   [T] height, 0.1 m   [T] red, green, blue of the walls
"""
import base64
import glob
import json
import os
import sys
import time
import zlib
from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np
from scipy.ndimage import percentile_filter

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'icons'))
from fold import unfolded
from tops import BY_HAND

W = os.environ.get('PHOTO_WORK', '/tmp/w') + '/shapes'; SHIFT = np.array([-.122, .918]); CELL, PAD, STACKED = 2000, 40, 255   # SHIFT: see roofs.py


def zigzag(v): return np.where(v & 1, -(v + 1 >> 1), v >> 1)
def two(v): v = np.clip(np.round(v), 0, 65535).astype('<u2'); return (v & 255).astype(np.uint8).tobytes() + (v >> 8).astype(np.uint8).tobytes()
def signed(v): v = np.round(v).astype(np.int64); return two(np.where(v < 0, -2 * v - 1, 2 * v))
def one(v): return np.clip(np.round(v), 0, 255).astype(np.uint8).tobytes()
def unzip(v): return zlib.decompress(base64.b64decode(v), -15)
def part(v, p): s = np.sort(v); q = (np.asarray(p) / 100 * (len(s) - 1) + .5).astype(int); return s[q]   # np.percentile, but five times as fast on short lists
def packed(b): z = zlib.compressobj(9, zlib.DEFLATED, -15); return base64.b64encode(z.compress(b) + z.flush()).decode()


def unpack(raw):
    """A square of d/: its parts, and every corner in 0.1 m from the square's corner."""
    head = np.frombuffer(raw[:28], '<u4').astype(int); B, R, C, S, F, T, styled = head; b = np.frombuffer(raw, np.uint8); at = 28
    def take(n): nonlocal at; at += n; return b[at - n:at]
    def word(n): lo = take(n).astype(np.int64); return lo | take(n).astype(np.int64) << 8
    roofs, wall, face, many, small = (take(B) for _ in range(5)); n, top, kind = word(R), word(R), take(R); d = np.stack([zigzag(word(C)), zigzag(word(C))], 1); take(-(-C // 4) + 2 * F + 3 * S); before = at
    T = [take(T), zigzag(word(T)), zigzag(word(T)), take(T), take(T), take(T), take(T)]
    first = np.r_[0, np.cumsum(n)[:-1]]; of = np.repeat(np.arange(B), roofs); lead = np.r_[0, np.cumsum(roofs)[:-1]]; four = first[n == 4]; d[four + 3] -= d[four + 1]; start = np.cumsum(d[first[lead]], 0); step = d.copy()
    begin = start[of] + np.where(np.isin(np.arange(R), lead)[:, None], 0, d[first]); step[first] = 0; run = np.cumsum(step, 0); roof = np.repeat(np.arange(R), n); p = run - run[first][roof] + begin[roof]
    return dict(head=head, raw=raw, before=before, after=at, B=B, R=R, many=many.astype(int), n=n, top=top / 10, kind=kind, of=of, lead=lead, first=first, start=start, p=p, T=T, wall=wall)


def drawn(file):
    """The faces of icons.json that one sees from above: [points in metres, height, level?, building], and the colour of each building's walls."""
    d = json.load(open(file)); v = unfolded(d).astype(float); at = 0; out, tint = [], []
    for b, (name, ox, oy, high, faces) in enumerate(d['list']):
        paint = {}
        for _ in range(faces):
            s, n = int(v[at]), int(v[at + 1]); p = v[at + 2:at + 2 + 3 * n].reshape(-1, 3) / 20 + (ox, oy, 0); at += 2 + 3 * n; q = np.roll(p, -1, 0); a = np.cross(p - p[0], q - p[0]).sum(0) / 2; size = np.linalg.norm(a)
            if s and abs(a[2]) < .1 * size: paint[s] = paint.get(s, 0) + size
            if abs(a[2]) > max(.05 * size, .3) and p[:, 2].max() > 3 and name not in BY_HAND: out.append((p, p[:, 2].mean(), abs(a[2]) > .995 * size, b))   # some are drawn the other way round; undersides lie below another face
        s = max(paint, key=paint.get) if paint else 0; c = np.array(d['styles'][s][8:11]); tint.append(tuple(c ** (1 / 2.2) * 255) if s and c.max() > .06 else (150, 150, 146))   # glass towers have metal on top
    return out, tint


def scan(i, j):
    n = (CELL + 2 * PAD) * 2; out = np.zeros((n, n), np.uint16); have = np.zeros((n, n), bool); x0, y0 = i * CELL - PAD, j * CELL - PAD
    for tx in range(x0 // 500, (x0 + CELL + 2 * PAD) // 500 + 1):
        for ty in range(y0 // 500, (y0 + CELL + 2 * PAD) // 500 + 1):
            f = f'{W}/scan/{tx}_{ty}.npy'
            if not os.path.exists(f): continue
            tile = np.load(f); a, b = (tx * 500 - x0) * 2, (ty * 500 - y0) * 2; a0, b0, a1, b1 = max(a, 0), max(b, 0), min(a + 1000, n), min(b + 1000, n)
            if a1 > a0 and b1 > b0: out[b0:b1, a0:a1] = tile[b0 - b:b1 - b, a0 - a:a1 - a]; have[b0:b1, a0:a1] = True
    for _ in range(2):   # pixels between two passes of the laser take the middle height of those around them
        y, x = np.nonzero(out[1:-1, 1:-1] == 0); near = np.sort(np.stack([out[y + 1 + a, x + 1 + b] for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b], 1), 1); k = (near > 0).sum(1); ok = k >= 3; out[y[ok] + 1, x[ok] + 1] = near[ok, 8 - (k[ok] + 1) // 2]
    return out, have


def level(z):
    """The height of a roof itself, whatever stands on it: the lowest height that many points share."""
    lo = part(z, 2); k = np.clip(((z - lo) * 4).astype(int), 0, 400); c = np.convolve(np.bincount(k, minlength=8).astype(float), [.5, 1, 1, .5], 'same'); g = int(np.flatnonzero(c >= .55 * c.max())[0]); near = z[np.abs(z - lo - g / 4) < .6]
    return float(part(near, 50)) if len(near) else float(part(z, 50))


def boxes(u, v, r, deep=2):
    """One or a few upright boxes over some pixels: [middle u, v, half width, half depth, which pixels]."""
    box = lambda k: (u[k].min() - .25, u[k].max() + .25, v[k].min() - .25, v[k].max() + .25); a, b, c, d = box(slice(None)); size = (b - a) * (d - c); fill = len(u) / 4 / size; best = None
    if deep and fill < .74 and len(u) > 28:
        for t, lo, hi in ((u, a, b), (v, c, d)):
            for cut in np.arange(lo + 1, hi - .9, .5):
                k = t < cut
                if k.sum() < 6 or (~k).sum() < 6: continue
                s = sum((q[1] - q[0]) * (q[3] - q[2]) for q in (box(k), box(~k)))
                if best is None or s < best[0]: best = s, k
        if best and best[0] < .86 * size: k = best[1]; return boxes(u[k], v[k], r[k], deep - 1) + boxes(u[~k], v[~k], r[~k], deep - 1)
    # ragged edges: a box as large as what it holds, around the middle of the bulk
    if fill < .8: a, b, c, d = *part(u, [4, 96]) + (-.25, .25), *part(v, [4, 96]) + (-.25, .25)
    return [((a + b) / 2, (c + d) / 2, (b - a) / 2, (d - c) / 2, r, fill)]


def tank(u, v, r, base):
    """Is it a water tank: round, 3 to 8 m across, on legs, with a pointed lid? Then its middle, radius and height."""
    w, d = np.ptp(u) + .5, np.ptp(v) + .5; peak = part(r, 95) - base
    if not (2.8 < w < 8.2 and 2.8 < d < 8.2 and max(w, d) / min(w, d) < 1.36 and 3.3 < peak < 13): return None
    R = np.sqrt(len(u) / 4 / np.pi); x, y = u.mean(), v.mean(); far = np.hypot(u - x, v - y) / R; mid, rim = r[far < .4], r[(far > .65) & (far < .95)]
    if len(mid) < 2 or len(rim) < 4: return None
    cone = mid.mean() - part(rim, 50); corner = np.mean(far > 1.16)   # a square of the same size has 9% of itself out there
    return (x, y, max(1.5, R), peak) if corner < .055 and (cone > .35 or cone > .15 and peak > 5.5) and len(u) / 4 > .6 * w * d else None


def find(over, L, axes, tall_enough):
    """Things on the roofs of one picture. over: metres above the roof, 0 where there is none or at its edge; axes: the way each roof faces."""
    out = []; ones = np.ones((3, 3), np.uint8); high = (over > 2.1).astype(np.uint8); n, lab, stats, _ = cv2.connectedComponentsWithStats(high, connectivity=4)
    def pixels(lab, stats, k):
        x, y, w, h, a = stats[k]; yy, xx = np.nonzero(lab[y:y + h, x:x + w] == k); return yy + y, xx + x
    def add(yy, xx, base, parent):
        """Everything over `base` at these pixels: a tank, or boxes with what stands on them in turn."""
        r = over[yy, xx]; roof = np.bincount(L[yy, xx]).argmax(); g = axes[roof]; c, s = np.cos(g), np.sin(g); px, py = xx / 2 + .25, yy / 2 + .25; u, v = px * c + py * s, py * c - px * s; back = lambda a, b: (a * c - b * s, a * s + b * c)
        if (t := tank(u, v, r, base)) and tall_enough[roof]: out.append((roof, *back(t[0], t[1]), t[2], 0, g, t[3], parent, 0)); return
        if len(r) > 24:   # what sticks out of its top
            h = level(r); up = r > h + 1.3
            if .02 < up.mean() < .62:
                y0, x0 = yy.min(), xx.min(); m = np.zeros((yy.max() - y0 + 1, xx.max() - x0 + 1), np.uint8); m[yy[up] - y0, xx[up] - x0] = 1; q, l, st, _ = cv2.connectedComponentsWithStats(m, connectivity=4); kids = [k for k in range(1, q) if st[k][4] >= 7]
            else: kids = []
        else: kids = []; h = float(part(r, 60)); up = np.zeros(len(r), bool)
        if kids: r = np.where(up, h, r)
        if part(np.abs(r - part(r, 50)), 70) > 1.6 and not kids: return   # leaves, or something being built
        # turned another way than the building?
        got = boxes(u, v, r)
        if len(got) == 1 and got[0][5] < .72 and len(r) > 20:
            (cx, cy), (p, q), turn = cv2.minAreaRect(np.stack([px, py], 1).astype(np.float32)); a = np.deg2rad(turn); U, V = px * np.cos(a) + py * np.sin(a), py * np.cos(a) - px * np.sin(a); other = boxes(U, V, r, 0)
            if other[0][5] > got[0][5] * 1.22: got, g, u, v = other, a, U, V; c, s = np.cos(a), np.sin(a)
        first = len(out)
        for a, b, w, d, z, fill in got:
            top = float(part(z, 60)) - base; k = np.sqrt(np.clip(fill, .5, 1) / 1) if fill < .7 else 1
            if min(w, d) < .35 or w * d * 4 < 1 or top < .6: continue
            out.append((roof, *back(a, b), max(w * k, .4), max(d * k, .4), g, top, parent, fill if part(z, 85) - part(z, 30) < .8 else -fill))
        if parent < 0 and len(out) > first:
            for k in kids:
                y, x = np.nonzero(l == k); y, x = y + y0, x + x0; q = min(range(first, len(out)), key=lambda e: np.hypot(out[e][1] - x.mean() / 2, out[e][2] - y.mean() / 2)); add(y, x, h, q)
    for k in range(1, n):
        a = stats[k][4]
        if 7 <= a <= 6000: add(*pixels(lab, stats, k), 0, -1)
    low = ((over > .7) & (cv2.dilate(high, ones) == 0)).astype(np.uint8); n, lab, stats, _ = cv2.connectedComponentsWithStats(low, connectivity=4)
    for k in range(1, n):
        if 7 <= stats[k][4] <= 3000: add(*pixels(lab, stats, k), 0, -1)
    return out


def square(job):
    key, raw, site = job; i, j = map(int, key.split('_')); t0 = time.time(); Z, have = scan(i, j)
    if not have.any(): return key, None, None, 0, 0, 0
    size = len(Z); corner = np.array([i * CELL - PAD, j * CELL - PAD]) + SHIFT; D = unpack(raw); at = np.r_[D['first'], len(D['p'])]; home = np.array([i, j]) * CELL; P = D['p'] / 10 + home
    rings = [(P[at[r]:at[r + 1]], D['top'][r], (D['kind'][r] & 7) == 0, D['of'][r]) for r in range(D['R'])]; mine = len(rings)
    box = lambda p: p[:, 0].max() > home[0] - PAD and p[:, 0].min() < home[0] + CELL + PAD and p[:, 1].max() > home[1] - PAD and p[:, 1].min() < home[1] + CELL + PAD
    rings += [(p[:, :2], z, flat, D['B'] + b) for p, z, flat, b in ICONS if box(p)]; N = len(rings); top = np.array([r[1] for r in rings]); flat = np.array([r[2] for r in rings]); of = np.array([r[3] for r in rings]); own = np.zeros((size, size), np.int32)
    for k in np.argsort(top, kind='stable'): cv2.fillPoly(own, [np.round((rings[k][0] - corner) * 32 - 8).astype(np.int32)], int(k) + 1, shift=4)
    _, same = np.unique(of * 100000 + np.round(top * 2).astype(np.int64) * 2 + flat, return_inverse=True); M = same.max() + 2; to = np.r_[0, same + 1]; L = to[own]; lead = np.zeros(M, int); lead[same + 1] = np.arange(N); level_ = np.r_[False, flat[lead[1:]]]; heights = np.r_[0, top[lead[1:]]]
    def way(p): e = np.roll(p, -1, 0) - p; q = np.hypot(*e.T).argmax(); return np.arctan2(e[q, 1], e[q, 0]) % (np.pi / 2)
    longest = np.zeros(M); axes = np.zeros(M)
    for k in range(N): p = rings[k][0]; l = np.hypot(*(np.roll(p, -1, 0) - p).T).max(); m = same[k] + 1; axes[m], longest[m] = (way(p), l) if l > longest[m] else (axes[m], longest[m])
    inner = cv2.erode(L.astype(np.float32), np.ones((3, 3), np.uint8)) == cv2.dilate(L.astype(np.float32), np.ones((3, 3), np.uint8)); z = Z / 100. - 10
    ground = np.where((L == 0) & (Z > 0), z, np.nan)   # height of the land: the lower points outside of buildings, by blocks of 20 m
    g = ground[:size // 40 * 40, :size // 40 * 40].reshape(size // 40, 40, -1, 40).swapaxes(1, 2).reshape(size // 40, size // 40, -1)
    with np.errstate(all='ignore'):
        import warnings; warnings.simplefilter('ignore'); g = np.nanpercentile(g, 25, axis=2)
        for _ in range(12):
            miss = np.isnan(g)
            if not miss.any(): break
            q = np.pad(g, 1, constant_values=np.nan); near = np.nanmean([q[1 + a:q.shape[0] - 1 + a, 1 + b:q.shape[1] - 1 + b] for a in (-1, 0, 1) for b in (-1, 0, 1)], 0); g[miss] = near[miss]
    g = percentile_filter(g, 25, size=7)   # courtyards are often other roofs
    ok = inner & (L > 0) & (Z > 0); lab = L[ok]; order = np.argsort(lab, kind='stable'); vals = z[ok][order]; begin = np.searchsorted(lab[order], np.arange(M + 1)); mid = np.full(M, np.nan); ys, xs = np.nonzero(ok); ys, xs = ys[order], xs[order]
    area = np.bincount(L.ravel(), minlength=M) / 4; seen = np.bincount(L[have].ravel(), minlength=M) / 4 > .97 * area; good = np.zeros(M, bool)
    for m in range(1, M):
        s = slice(begin[m], begin[m + 1])
        if not level_[m] or begin[m + 1] - begin[m] < 40: continue
        mid[m] = level(vals[s]); y, x = np.median(ys[s]) / 40, np.median(xs[s]) / 40; land = g[min(int(y), len(g) - 1), min(int(x), len(g) - 1)]; good[m] = abs(mid[m] - land - heights[m]) < max(4.5, .07 * heights[m]) or np.isnan(land)
    over = np.where(inner & good[L] & (Z > 0), z - np.nan_to_num(mid)[L], 0).astype(np.float32); over[over > 28] = 0
    things = find(over, L, axes, heights > 13); roof_of = {}
    rows = []; icon = []; changed = np.zeros(M, bool); keep = {}
    for q, (m, x, y, w, d, turn, h, parent, fill) in enumerate(things):
        if d and parent < 0:   # what is left of a parapet, or the edge of a roof that isn't quite where the map has it
            py, px = int(np.clip(y * 2, 2, size - 3)), int(np.clip(x * 2, 2, size - 3)); thin, long_ = sorted((w, d)); r = int(thin * 2 + 2.5); edge = (L[max(0, py - r):py + r + 1, max(0, px - r):px + r + 1] != m).mean()
            if (thin < 1.05 and long_ > 3.2 * thin and edge > .1) or (h > 12 and area[m] < 60) or w * d * 4 > .7 * area[m]: continue
            if heights[m] < 11 and (fill < .72 or h < 1 or w * d * 4 < 1.7 or not .5 < w / d < 2 and thin < .6): continue   # branches over a low roof: uneven (fill below 0), ragged or thin
        if parent >= 0 and parent not in keep: continue
        px, py = int(np.clip(x * 2, 0, size - 1)), int(np.clip(y * 2, 0, size - 1)); r = own[py, px] - 1
        if r < 0 or L[py, px] != m: r = lead[m]
        X, Y = x + corner[0], y + corner[1]; row = [r, X, Y, w, d, turn % np.pi, h, parent]; keep[q] = row; rows.append((q, row))
    kids = {}
    for q, row in rows: kids.setdefault(row[7], []).append((q, row))
    per = {}
    for q, row in sorted(kids.get(-1, []), key=lambda a: -a[1][3] * max(a[1][4], a[1][3] * (a[1][4] == 0)) * a[1][6]): per.setdefault(row[0] if row[0] >= mine else -1 - D['of'][row[0]], []).append((q, row))
    # d/: buildings whose roofs the scan covers get the new things, the others keep theirs
    covered = np.ones(D['B'], bool); np.logical_and.at(covered, D['of'], seen[same[:mine] + 1]); old = D['T']; oldat = np.r_[0, np.cumsum(D['many'])]; T = [[] for _ in range(7)]; many = np.zeros(D['B'], int)
    for b in range(D['B']):
        if not covered[b]:
            s = slice(oldat[b], oldat[b + 1]); many[b] = D['many'][b]
            for a, v in zip(T, old): a.extend(v[s].tolist())
            continue
        sx, sy = D['start'][b]
        for q, row in per.get(-1 - b, []):
            group = [row] + [r for _, r in kids.get(q, [])]
            if many[b] + len(group) > 250 or row[0] - D['lead'][b] > 254: continue
            for e in group:
                many[b] += 1
                for a, v in zip(T, (STACKED if e is not row else row[0] - D['lead'][b], (e[1] - home[0]) * 10 - sx, (e[2] - home[1]) * 10 - sy, max(e[3] * 5, 1), e[4] and max(e[4] * 5, 1), round(e[5] / np.pi * 128) % 128 * 2, e[6] * 10)): a.append(v)
    n = len(T[0]); head = D['head'].copy(); B, R = D['B'], D['R']; head[5] = n; body = np.array(T, float); at_many = 28 + 3 * B
    out = head.astype('<u4').tobytes() + raw[28:at_many] + many.astype(np.uint8).tobytes() + raw[at_many + B:D['before']] + one(body[0]) + signed(body[1]) + signed(body[2]) + one(body[3]) + one(body[4]) + (np.round(body[5]).astype(int) % 256).astype(np.uint8).tobytes() + one(body[6]) + raw[D['after']:]
    # drawn buildings, each in the square its middle is in
    rowz = []
    for r, group in per.items():
        if r < 0: continue
        for q, row in group:
            if not (home[0] <= row[1] < home[0] + CELL and home[1] <= row[2] < home[1] + CELL): continue
            tint = TINT[of[r] - D['B']]; rowz.append([top[r], *row[1:7], tint])
            rowz += [[top[r] + row[6], *e[1:7], tint] for _, e in kids.get(q, [])]
    icon = np.uint32(0).tobytes()   # an entry says that the scan was read here, so the map makes nothing up
    if rowz: a = np.array([v[:7] for v in rowz]); c = np.array([v[7] for v in rowz]); icon = np.uint32(len(a)).tobytes() + two(a[:, 0] * 10) + two((a[:, 1] - home[0]) * 10) + two((a[:, 2] - home[1]) * 10) + one(np.maximum(a[:, 3] * 5, 1)) + one(np.where(a[:, 4] > 0, np.maximum(a[:, 4] * 5, 1), 0)) + (np.round(a[:, 5] / np.pi * 128).astype(int) % 128 * 2).astype(np.uint8).tobytes() + one(a[:, 6] * 10) + b''.join(one(c[:, k]) for k in range(3))
    return key, packed(out), packed(icon), int(len(old[0])), n, len(rowz), int((body[4] == 0).sum()) if n else 0, round(time.time() - t0, 1)


def setup(site):
    global ICONS, TINT; cv2.setNumThreads(1); ICONS, TINT = drawn(f'{site}/icons.json')


if __name__ == '__main__':
    site, *only = sys.argv[1:]; files = {f: json.load(open(f)) for f in sorted(glob.glob(f'{site}/d/*.json'))}; jobs = [(k, unzip(v), site) for d in files.values() for k, v in d.items() if not only or k in only]; tops = json.load(open(f'{site}/tops.json')) if os.path.exists(f'{site}/tops.json') else {}; total = np.zeros(4, int); before = sum(map(os.path.getsize, files))
    with ProcessPoolExecutor(int(os.environ.get('JOBS', 4)), initializer=setup, initargs=(site,)) as pool:
        for key, new, icon, *n in pool.map(square, jobs):
            if not new: continue
            for d in files.values():
                if key in d: d[key] = new
            tops[key] = icon
            total += n[:4]; print(key, *n, flush=True)
    for f, d in files.items(): json.dump(d, open(f, 'w'), separators=(',', ':'))
    json.dump(dict(sorted(tops.items())), open(f'{site}/tops.json', 'w'), separators=(',', ':')); print('things before, now, on drawn buildings, water tanks:', *total, '|', before >> 10, 'KB before,', sum(map(os.path.getsize, files)) >> 10, 'KB now, tops.json', os.path.getsize(f'{site}/tops.json') >> 10, 'KB')
    from columns import clean; clean(site)
    from machines import run; run(site, only)   # the city's own list of cooling machines and water tanks; ends with crowns.clear()
