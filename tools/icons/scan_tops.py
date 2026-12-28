"""Finds out what stands on the roofs of the drawn buildings, from the city's laser scans, and writes tops.json for tops.py: stair houses, machine rooms, tanks, cooling towers.

usage: python3 tools/icons/scan_tops.py site/data/icons.json [NAME ...]      after build.py with TOPS=0; needs laspy, lazrs, numba, pyproj, scipy, shapely; 1 to 4 MB of scan for each building, kept in $SCAN (/tmp/scan). PART=0/4 to PART=3/4 share the work out

The scan of 2017 covers New York City, the one of 2014 (thinner) also Jersey City and Hoboken; both are free (NOAA Digital Coast 9306 and 4920). What a later building has on its roof is not in them:
nothing is written for one that the scan doesn't show at its drawn height. For each roof the scan is laid over the drawn shape; what stands higher than drawn by more than 1.3 m becomes a box along the walls.
"""
import base64
import io
import json
import os
import sys
import threading
import zlib
from concurrent.futures import ThreadPoolExecutor

import laspy
import numba
import numpy as np
import pyproj
import shapely
import urllib3
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__)); KEEP = os.environ.get('SCAN', '/tmp/scan'); STEP = .5; MOST = 9
SCANS = {9306: (562538., 4482568., 47488.), 4920: None}   # number at NOAA and the octree's box: west, south, side
pool = urllib3.PoolManager(num_pools=4, maxsize=48, retries=urllib3.Retry(6, backoff_factor=.4, status_forcelist=[500, 502, 503, 504]), timeout=60)
UTM = pyproj.Transformer.from_crs(4326, 6347, always_xy=True); COUNT = {}


def get(scan, path):
    f = f'{KEEP}/{scan}/{path}'
    if os.path.exists(f): return open(f, 'rb').read()
    v = pool.request('GET', f'https://noaa-nos-coastal-lidar-pds.s3.amazonaws.com/entwine/geoid18/{scan}/{path}').data; os.makedirs(os.path.dirname(f), exist_ok=True); part = f'{f}.{threading.get_ident()}'; open(part, 'wb').write(v); os.replace(part, f); return v


def pieces(scan, west, south, east, north, deep=10):
    """Names of the octree's files in a box."""
    if scan not in COUNT: b = json.loads(get(scan, 'ept.json'))['bounds']; SCANS[scan] = b[0], b[1], b[3] - b[0]; COUNT[scan] = json.loads(get(scan, 'ept-hierarchy/0-0-0-0.json'))
    W, S, side = SCANS[scan]; count = COUNT[scan]; out, todo = [], [(0, 0, 0, 0)]
    while todo:
        d, i, j, k = todo.pop(); name = f'{d}-{i}-{j}-{k}'; n = count.get(name); s = side / 2 ** d; a, b = W + i * s, S + j * s
        if n is None or a > east or a + s < west or b > north or b + s < south: continue
        if n == -1: count.update(json.loads(get(scan, f'ept-hierarchy/{name}.json'))); n = count.get(name, 0)
        if d >= 7 and n > 0: out.append(name)
        if d < deep: todo += [(d + 1, 2 * i + p, 2 * j + q, 2 * k + r) for p in (0, 1) for q in (0, 1) for r in (0, 1)]
    return out


@numba.njit(cache=True)
def paint(G, X, Y, Z, back, backs, s, o, A, w, h):
    for i in range(len(X)):
        if back[i] != backs[i]: continue   # the last return: what the light could not get through
        x, y = X[i] * s[0] + o[0], Y[i] * s[1] + o[1]; a, b = x * A[0, 0] + y * A[1, 0] + A[2, 0], x * A[0, 1] + y * A[1, 1] + A[2, 1]
        if a < 0 or b < 0: continue
        p, q = int(a / .5), int(b / .5)
        if p >= w or q >= h: continue
        z = Z[i] * s[2] + o[2]
        if z > G[q, p]: G[q, p] = z


def heights(threads, x0, y0, w, h, scan=9306):
    """Height picture of a box of the map, two pixels to a metre: metres above the sea, -99 where nothing was hit."""
    m = np.array([(x, y) for x in (0, w / 4, w / 2) for y in (0, h / 4, h / 2)], float); at = m + (x0, y0); u = np.array(UTM.transform(at[:, 0] / 84478 - 73.95, at[:, 1] / 111049 + 40.73)).T; c = u.mean(0); A = np.linalg.lstsq(np.c_[u - c, np.ones(9)], m, rcond=None)[0]; G = np.full((h, w), -99.)
    for raw in threads.map(lambda k: get(scan, f'ept-data/{k}.laz'), pieces(scan, *(u.min(0) - 1), *(u.max(0) + 1))):
        p = laspy.read(io.BytesIO(raw)); H = p.header; q = p.points; e = np.asarray(q.classification); ok = (e != 7) & (e != 18) & (e != 12); small = lambda v: np.asarray(v).astype(np.uint8)[ok]
        paint(G, np.asarray(q.X)[ok], np.asarray(q.Y)[ok], np.asarray(q.Z)[ok], small(q.return_number), small(q.number_of_returns), np.array(H.scales), np.array(H.offsets) - (*c, 0), A, w, h)
    return G


def drawn(faces, X, Y):
    """The same picture of the building as it is drawn; and the way its longest walls run, in radians."""
    D = np.zeros(X.shape); turn = np.zeros(90)
    for p in faces:
        q = np.roll(p, -1, 0); n = np.cross(p - p[0], q - p[0]).sum(0) / 2; l = np.linalg.norm(n)
        if l < .3: continue
        if abs(n[2]) < .2 * l:
            e = (q - p)[:, :2]; k = np.hypot(*e.T); a = np.degrees(np.arctan2(e[:, 1], e[:, 0])) % 90; np.add.at(turn, a.astype(int) % 90, k * (k > 1)); continue
        g = shapely.make_valid(shapely.Polygon(p[:, :2])); x0, y0, x1, y1 = g.bounds; s = (slice(max(0, int((y0 - Y[0, 0]) / STEP)), int((y1 - Y[0, 0]) / STEP) + 2), slice(max(0, int((x0 - X[0, 0]) / STEP)), int((x1 - X[0, 0]) / STEP) + 2)); u, v = X[s], Y[s]
        if not u.size: continue
        z = (n @ p.mean(0) - n[0] * u - n[1] * v) / n[2]; D[s] = np.where(shapely.contains_xy(g, u, v), np.maximum(D[s], z), D[s])
    t = np.convolve(np.r_[turn[-2:], turn, turn[:2]], [.3, .7, 1, .7, .3], 'valid'); return D, np.radians(t.argmax() + .5)


def cut(u, v, deep=0):
    """Boxes along the walls around a patch of cells; an L or a T is divided where that wastes least."""
    a, b, c, d = u.min() - STEP / 2, u.max() + STEP / 2, v.min() - STEP / 2, v.max() + STEP / 2; area = (b - a) * (d - c)
    if deep < 3 and area > 24 and len(u) * STEP ** 2 < .74 * area:
        best = None
        for k, w in enumerate((u, v)):
            for at in np.arange(w.min() + 2, w.max() - 1.5, 1.):
                l = w < at
                if l.sum() < 12 or (~l).sum() < 12: continue
                waste = sum(np.ptp(u[m]) * np.ptp(v[m]) for m in (l, ~l)); best = min(best or (1e9,), (waste, k, at))
        if best and best[0] < .8 * area: l = (u, v)[best[1]] < best[2]; return [np.flatnonzero(l)[i] for i in cut(u[l], v[l], deep + 1)] + [np.flatnonzero(~l)[i] for i in cut(u[~l], v[~l], deep + 1)]
    return [np.arange(len(u))]


def tops(threads, faces, at, scan):
    """What the scan shows above the drawn roofs of one building: its boxes [x, y, wide, deep, foot, top, 1 if it is a round tank], the turn of its walls, and the share of the roof that the scan confirms. Metres, from the building's middle."""
    v = np.concatenate(faces); x0, y0 = np.floor(v[:, :2].min(0)) - 3; x1, y1 = np.ceil(v[:, :2].max(0)) + 3; w, h = int((x1 - x0) / STEP), int((y1 - y0) / STEP); X, Y = np.meshgrid(x0 + (np.arange(w) + .5) * STEP, y0 + (np.arange(h) + .5) * STEP); D, a = drawn(faces, X, Y)
    L = heights(threads, x0 + at[0], y0 + at[1], w, h, scan)
    for _ in range(2): L = np.where(L < -90, ndimage.grey_dilation(L, 3), L)
    stands = D > 3; core = ndimage.binary_erosion(stands, iterations=2) & (D > .35 * D.max())
    if core.sum() < 60 or (L[core] > -90).mean() < .5: return None
    def level_(L): d = (L - D)[core & (L > -90)]; n, e = np.histogram(d, np.arange(d.min() - 1, d.max() + 2, .5)); return e[np.convolve(n, [1, 1, 1], 'same').argmax()] + .25
    def moved(L, i, j): return np.roll(L, (j, i), (0, 1))
    g = level_(L); fit = {(i, j): (np.abs(moved(L, i, j)[core] - D[core] - g) < 1).mean() - .002 * (abs(i) + abs(j)) for i in range(-6, 7) for j in range(-6, 7)}; i, j = max(fit, key=fit.get); L = moved(L, i, j); g = level_(L); round_ = ~ndimage.binary_dilation(stands, iterations=2) & (L > -90); sea = float(np.percentile(L[round_], 15)) if round_.sum() > 50 else g
    on, main = stands & (L > -90), core & (L > -90); off = L - D - g; share = (np.abs(off[main]) < 1.2).mean(); above = ((off[main] > 1.2) & (off[main] < 14)).mean(); fact = dict(share=round(float(share), 2), taller=round(float(g - sea), 1), shift=[i / 2, j / 2])
    if share < .3 or share + above < .55 or abs(g - sea) > 25: return fact
    boxes = []; level = np.round(D / .4).astype(int) * on; c, s = np.cos(a), np.sin(a)
    for k in np.unique(level[level > 0]):
        region = ndimage.binary_dilation(level == k) & (np.abs(D - k * .4) < .45)
        if region.sum() * STEP ** 2 < 45: continue
        part = off[region]; m = np.median(part[np.abs(part) < 2.5]) if (np.abs(part) < 2.5).sum() > .25 * len(part) else None
        if m is None: continue
        up = np.where(region, off - m, 0); edge = region & ~ndimage.binary_erosion(region, iterations=3); low = ndimage.grey_erosion(np.where(on, D, 0), 9) < k * .4 - 1.5; z = float(np.median(D[region]))
        core = ndimage.binary_erosion(region, iterations=2) | (region & ~low & ~edge); high = ndimage.binary_opening(core & (up > 1.3), np.ones((3, 3))); lab, n = ndimage.label(high)
        for q in range(1, n + 1):
            i = np.flatnonzero(lab.ravel() == q)
            if len(i) < 20: continue
            x, y, o = X.ravel()[i], Y.ravel()[i], up.ravel()[i]; U, V = x * c + y * s, -x * s + y * c
            for j in cut(U, V):
                if len(j) < 18: continue
                zs = o[j]; t = float(np.percentile(zs, 55)); a0, a1, b0, b1 = U[j].min() - .25, U[j].max() + .25, V[j].min() - .25, V[j].max() + .25; W_, H_ = a1 - a0, b1 - b0; m0, m1 = (a0 + a1) / 2, (b0 + b1) / 2; tank = t > 3.8 and 2.5 < min(W_, H_) and max(W_, H_) < 6.5 and max(W_, H_) < 1.3 * min(W_, H_) and len(j) * STEP ** 2 < .92 * W_ * H_
                boxes.append([m0 * c - m1 * s, m0 * s + m1 * c, W_, H_, z, z + (float(np.percentile(zs, 85)) if tank else t), int(tank)])
                more = j[zs > t + 2.2]
                if len(more) > 30 and not tank:
                    a0, a1, b0, b1 = *np.percentile(U[more], [4, 96]), *np.percentile(V[more], [4, 96])
                    if (a1 - a0) * (b1 - b0) < 1.8 * len(more) * STEP ** 2 and min(a1 - a0, b1 - b0) > 1.5: m0, m1 = (a0 + a1) / 2, (b0 + b1) / 2; boxes.append([m0 * c - m1 * s, m0 * s + m1 * c, a1 - a0, b1 - b0, z + t, z + float(np.median(o[more])), 0])
    boxes.sort(key=lambda b: -b[2] * b[3] * (b[5] - b[4]) ** .5); most = int(np.clip(MOST + main.sum() * STEP ** 2 / 900, MOST, 20))
    return dict(**fact, turn=round(float(np.degrees(a)), 1), boxes=[[round(float(v), 1) for v in b[:6]] + [b[6]] for b in boxes[:most]])


def large(b): return b[2] * b[3] > 60 or (b[5] - b[4] > 6.5 and b[2] * b[3] > 25)   # a machine floor, a set-back or a crown, no single machine


if __name__ == '__main__':
    path, *only = sys.argv[1:]; d = json.load(open(path)); v, at = np.frombuffer(zlib.decompress(base64.b64decode(d['data']), -15), '<i2').astype(float), 0; part, parts = map(int, os.environ.get('PART', '0/1').split('/')); f = HERE + '/tops.json'; old = json.load(open(f)) if os.path.exists(f) else {}
    todo = []
    for name, x, y, _, count in d['list']:
        l = []
        for _ in range(count): n = int(v[at + 1]); l.append(v[at + 2:at + 2 + 3 * n].reshape(-1, 3) / 20); at += 2 + 3 * n
        if not only or any(o.lower() in name.lower() for o in only): todo.append((name, x, y, l))
    todo = todo[part::parts]; threads = ThreadPoolExecutor(24)
    def one(t):
        name, x, y, l = t
        try:
            r = None if x < -6350 and y < 4200 else tops(threads, l, (x, y), 9306)
            if r is None or 'boxes' not in r: r = max((r or {}, tops(threads, l, (x, y), 4920) or {}), key=lambda r: ('boxes' in r, r.get('share', 0)))   # the first scan lost some roofs above 200 m
        except Exception as e: r = dict(error=repr(e)[:120])
        return name, x, y, r
    with ThreadPoolExecutor(int(os.environ.get('JOBS', '6'))) as work:
        for name, x, y, r in work.map(one, todo):
            print(f'{name[:44]:44s}', 'nothing in the scan' if not r else {k: (len(v) if k == 'boxes' else v) for k, v in r.items()}, flush=True)
            if r and 'boxes' in r: r['boxes'] = [b for b in r['boxes'] if large(b) or (x < -6350 and y < 4200)]   # in New York the small things come from the roofs' own list (tools/roofs)
            if r and r.get('boxes'): old[name] = dict(at=[x, y], turn=r['turn'], boxes=r['boxes'])
            else: old.pop(name, None)
    import fcntl; lock = open(KEEP + '/lock', 'w'); fcntl.flock(lock, fcntl.LOCK_EX); names = {t[0] for t in todo}; now = json.load(open(f)) if os.path.exists(f) else {}; old = {**{k: v for k, v in now.items() if k not in names}, **{k: v for k, v in old.items() if k in names}}; old = dict(sorted(old.items()))
    json.dump(old, open(f, 'w'), separators=(',', ':'), ensure_ascii=False); print(len(old), 'buildings', os.path.getsize(f) // 1024, 'KB')
