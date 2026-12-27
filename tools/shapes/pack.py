"""Packs the city's buildings for the map: site/data/d, and the city's share of f/, the large buildings seen from further away.

usage: python3 tools/shapes/pack.py OLD site/data      after roofs.py; reads $PHOTO_WORK/shapes and the records looks.py uses

OLD is a copy of the whole site/data made before the first run: its m/ and f/ still hold simple boxes in the city, which are left out here, and its b/ is no longer used.
Writes site/data/d/{X}_{Y}.json, each 3 x 3 squares of 2 km: {"i_j": bytes, deflated, in base64}. The bytes, for B buildings, R roofs, C corners,
S sloping roofs, F feet and T things on roofs. Numbers of two bytes are stored as all their low bytes, then all their high bytes; "zigzag" is 0, -1, 1, -2, ...
  header       7 x uint32: B, R, C, S, F, T, 0
  buildings    [B] roofs   [B] wall, an entry of the palette in looks.json   [B] things on it   [B] 1 if it is a small one, seen only from nearby
  roofs        [R] corners, 2 bytes   [R] height, 2 bytes, 0.1 m   [R] flat: 8 x parapet in 0.1 m; sloping: kind + 8 x (step + 2)
  corners      [C] x, 2 bytes, zigzag   [C] y, the same: 0.1 m from the corner before. A building starts from the last building's start, a roof from its building's
               start, and the fourth corner of four from where it would close a parallelogram
  walls        [C / 4] two bits per edge, lowest first: 0 down to the ground, 1 no wall, 2 down to the next foot
  feet         [F] 2 bytes, 0.1 m
  sloping      [S] height at the eaves, 2 bytes, 0.1 m   [S] rise per metre, signed, 1/48
  things       [T] roof within the building   [T] x, y, 2 bytes each, zigzag, 0.1 m from the building's start   [T] half width, half depth, 0.2 m (depth 0: water tower)
               [T] angle, 180/256 degrees   [T] height, 0.1 m
"""
import base64
import glob
import json
import os
import sys
import time
import zlib
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
import shapely

sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', d) for d in ('photo', 'metro')]
RAW = os.environ.get('PHOTO_WORK', '/tmp/w'); W = RAW + '/shapes'
CELL, BLOCK, FAR_BLOCK, TALL, WIDE = 2000, 3, 12, 16, 1500


def two(v): v = np.clip(np.round(v), 0, 65535).astype('<u2'); return (v & 255).astype(np.uint8).tobytes() + (v >> 8).astype(np.uint8).tobytes()
def zigzag(v): v = np.asarray(v, np.int64); return two(np.where(v < 0, -2 * v - 1, 2 * v))
def one(v): return np.clip(np.round(v), 0, 255).astype(np.uint8).tobytes()


def curve(x, y):
    """Order along a Hilbert curve, so that neighbours follow each other."""
    x, y = x.astype(np.int64).copy(), y.astype(np.int64).copy(); d = np.zeros(len(x), np.int64); s = 1024
    while s:
        a, b = (x & s) > 0, (y & s) > 0; d += s * s * ((3 * a) ^ b); swap = ~b; flip = swap & a; x[flip], y[flip] = 2047 - x[flip], 2047 - y[flip]; x[swap], y[swap] = y[swap], x[swap]; s >>= 1
    return d


def pack(cell):
    f = f'{W}/cells/{cell[0]}_{cell[1]}.npz'
    if not os.path.exists(f): return cell, b'', None
    d = np.load(f); count, n, xy, foot, top = d['count'].astype(int), d['n'].astype(int), d['xy'].astype(np.int64), d['foot'], d['top']; kind, T = d['kind'], d['things']; look = LOOK[d['near']]
    roof_at, corner_at = np.r_[0, np.cumsum(count)], np.r_[0, np.cumsum(n)]; of = np.repeat(np.arange(len(count)), count); start = xy[corner_at[roof_at[:-1]]]; area = d['area']
    high = np.zeros(len(count)); np.maximum.at(high, of, top); ground = np.bincount(of, area); small = (ground < 45) & (high < 5)
    on = of[T[:, 0].astype(int)] if len(T) else np.zeros(0, int); T = T[np.argsort(on, kind='stable')]; on = np.sort(on); within = T[:, 0].astype(int) - roof_at[on]; ok = (within < 256) & (np.arange(len(on)) - np.searchsorted(on, on) < 255); T, on, within = T[ok], on[ok], within[ok]
    order = np.argsort(curve(*np.clip(start.T // 10, 0, 2047)), kind='stable'); parts = []   # a building with over 255 roofs goes in several parts
    for b in order:
        for a in range(roof_at[b], roof_at[b + 1], 255): parts.append((b, a, min(a + 255, roof_at[b + 1])))
    part = np.array(parts); roofs = np.concatenate([np.arange(a, b) for _, a, b in parts]); corners = np.concatenate([np.arange(corner_at[r], corner_at[r + 1]) for r in roofs]); m = n[roofs]; begin = np.r_[0, np.cumsum(m)[:-1]]
    home = np.repeat(np.arange(len(part)), part[:, 2] - part[:, 1]); origin = xy[corner_at[part[:, 1]]]; p = xy[corners]; step = np.empty_like(p); step[1:] = p[1:] - p[:-1]; step[begin] = p[begin] - origin[home]
    lead = np.r_[0, np.flatnonzero(np.diff(home)) + 1]; step[begin[lead]] = origin - np.r_[[[0, 0]], origin[:-1]]; four = begin[m == 4]; step[four + 3] = p[four + 3] - (p[four] + p[four + 2] - p[four + 1])
    feet = foot[corners]; code = np.where(np.isnan(feet), 1, np.where(feet > 0, 2, 0)).astype(np.uint8); bits = np.pad(code, (0, -len(code) % 4)).reshape(-1, 4); bits = bits[:, 0] | bits[:, 1] << 2 | bits[:, 2] << 4 | bits[:, 3] << 6
    k = kind[roofs]; slope = k > 0; first = part[:, 1] == roof_at[part[:, 0]]; things = np.concatenate([np.arange(np.searchsorted(on, b), np.searchsorted(on, b, 'right')) for b in part[first, 0]])
    many = np.where(first, np.bincount(on, minlength=len(count))[part[:, 0]], 0); T, on, within = T[things], on[things], within[things]; at = T[:, 1:3] * 10 - np.array(cell) * CELL * 10 - xy[corner_at[roof_at[on]]] if len(T) else np.zeros((0, 2)); at = np.round(at)
    out = np.array([len(part), len(roofs), len(corners), slope.sum(), (code == 2).sum(), len(T), 0], '<u4').tobytes()
    out += one(part[:, 2] - part[:, 1]) + look[part[:, 0]].tobytes() + one(many) + one(small[part[:, 0]]) + two(m) + two(top[roofs] * 10) + one(np.where(slope, k + 8 * (d['step'][roofs] + 2), np.round(d['rim'][roofs] * 10) * 8))
    out += zigzag(step[:, 0]) + zigzag(step[:, 1]) + bits.tobytes() + two(feet[code == 2] * 10) + two(d['eaves'][roofs][slope] * 10) + np.clip(np.round(d['rise'][roofs][slope] * 48), -127, 127).astype(np.int8).tobytes()
    tower = T[:, 7] > 0; out += one(within) + zigzag(at[:, 0]) + zigzag(at[:, 1]) + one(np.where(tower, (T[:, 3] + T[:, 4]) / 2, T[:, 3]) * 5) + one(np.where(tower, 0, np.maximum(T[:, 4] * 5, 1))) + one(np.round(T[:, 5] / np.pi * 256) % 256) + one(T[:, 6] * 10)
    z = zlib.compressobj(9, zlib.DEFLATED, -15); zipped = z.compress(out) + z.flush()
    far = np.flatnonzero((top >= TALL) & (area > np.where(top > 60, 15, 40)) | (ground[of] >= WIDE) & (area > 200)); g = shapely.polygons([shapely.linearrings(xy[corner_at[r]:corner_at[r + 1]] / 10 + np.array(cell) * CELL) for r in far]) if len(far) else np.zeros(0, object)
    if not len(far): return cell, zipped, None
    g, whose = shapely.get_parts(shapely.simplify(shapely.make_valid(g), .8), return_index=True); ok = (shapely.get_type_id(g) == 3) & (shapely.area(g) > 15); return cell, zipped, (g[ok], top[far][whose[ok]])


def choose(part):
    pick, _ = CHOOSER; return np.array([pick(g, h, [abs(int(x)) // 3, abs(int(y)) // 3, int(h * 10 // 50)], None if f < 0 else f) for g, h, f, x, y in zip(*part)], np.uint8)


def looks():
    """A wall for every building of the city, kept in looks.npy."""
    global CHOOSER; from looks import chooser; CHOOSER = chooser(RAW); foot, count, top, at, corner_at, xy = (np.load(f'{W}/tidy_{k}.npy') for k in ('foot', 'np', 'top', 'roof_at', 'corner_at', 'xy'))
    outline = shapely.from_wkb(pd.read_pickle(f'{RAW}/foot.pkl').g.values); g = np.where(foot >= 0, outline[foot], None)
    for b in np.flatnonzero(foot < 0): r = max(range(at[b], at[b + 1]), key=lambda r: corner_at[r + 1] - corner_at[r]); g[b] = shapely.convex_hull(shapely.multipoints(xy[corner_at[r]:corner_at[r + 1]] / 10))
    c = shapely.get_coordinates(shapely.centroid(g)); parts = [np.arange(a, min(a + 9000, len(g))) for a in range(0, len(g), 9000)]; h = np.maximum.reduceat(top, at[:-1])
    with ProcessPoolExecutor(4) as pool: np.save(f'{W}/looks.npy', np.concatenate(list(pool.map(choose, [(g[p], h[p], foot[p], *c[p].T) for p in parts]))))


def outside(entry, i, j, city):
    """One square of m/ or f/ without the city's buildings."""
    b, s = (base64.b64decode(v) for v in entry); r = np.frombuffer(b, [('x', '<u2'), ('y', '<u2'), ('rest', 'V4')]); r = r[~shapely.contains_xy(city, (i + r['x'] / 65535) * CELL, (j + r['y'] / 65535) * CELL)]; v, o, keep = np.frombuffer(s, '<u2'), 0, []
    while o < len(v):
        n = int(v[o + 1]); c = v[o + 2:o + 2 + 2 * n].astype(np.int16).reshape(-1, 2) / 4 + (i * CELL + CELL / 2, j * CELL + CELL / 2)
        if not shapely.contains_xy(city, *c.mean(0)): keep.append(v[o:o + 2 + 2 * n])
        o += 2 + 2 * n
    return [r.tobytes(), b''.join(k.tobytes() for k in keep)]


def save(site, folder, blocks):
    os.makedirs(f'{site}/{folder}', exist_ok=True)
    for f in glob.glob(f'{site}/{folder}/*.json'): os.remove(f)
    for name, v in blocks.items(): json.dump(v, open(f'{site}/{folder}/{name}.json', 'w'), separators=(',', ':'))
    sizes = sorted(os.path.getsize(f'{site}/{folder}/{n}.json') for n in blocks); print(folder, len(blocks), 'files,', round(sum(sizes) / 1e6, 1), 'MB, largest', round(sizes[-1] / 1e6, 1), flush=True); return sorted(blocks)


if __name__ == '__main__':
    old, site = sys.argv[1:3]; t = time.time()
    if not os.path.exists(f'{W}/looks.npy'): looks(); print('walls chosen', round(time.time() - t), 's', flush=True)
    from buildings import encode
    LOOK = np.load(f'{W}/looks.npy'); cells = [tuple(map(int, os.path.basename(f)[:-4].split('_'))) for f in glob.glob(f'{W}/cells/*.npz')]; near, far = {}, {}; city = shapely.from_wkb(open(f'{RAW}/nyc.wkb', 'rb').read()); shapely.prepare(city)
    text = lambda v: base64.b64encode(v).decode(); block = lambda i, j, n: f'{i // n}_{j // n}'
    with ProcessPoolExecutor(4) as pool:
        for (i, j), z, big in pool.map(pack, sorted(cells)):
            if z: near.setdefault(block(i, j, BLOCK), {})[f'{i}_{j}'] = text(z)
            if big:
                for (a, b), v in encode(big[0], np.full(len(big[1]), WIDE), big[1])[1].items(): e = far.setdefault((a, b), [b'', b'']); e[0] += bytes(v[0]); e[1] += bytes(v[1])
    print('packed', round(time.time() - t), 's', flush=True); index = json.load(open(f'{old}/index.json')); index.pop('b', None); save(site, 'd', near); index['d'] = sorted(k for v in near.values() for k in v)
    for folder, side, own in (('m', 6, {}), ('f', FAR_BLOCK, far)):
        blocks = {}
        for f in glob.glob(f'{old}/{folder}/*.json'):
            for k, v in json.load(open(f)).items(): i, j = map(int, k.split('_')); e = own.setdefault((i, j), [b'', b'']); rest = outside(v, i, j, city); e[0], e[1] = rest[0] + e[0], rest[1] + e[1]
        for (i, j), e in sorted(own.items()):
            if e[0] or e[1]: blocks.setdefault(block(i, j, side), {})[f'{i}_{j}'] = [text(v) for v in e]
        index[folder] = save(site, folder, blocks)
    json.dump(index, open(f'{site}/index.json', 'w'), separators=(',', ':')); print(round(time.time() - t), 's')
