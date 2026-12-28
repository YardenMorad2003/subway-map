"""Reads the colour of every roof outside the city from the states' free photos from above, and which way its ridge runs.

usage: python3 tools/photo/roofs.py read WORK [squares at most]     one photo of each square of 2 km, about 1 m to a pixel; only the numbers are kept
       python3 tools/photo/roofs.py pack WORK site/data             writes site/data/r/   (read and pack again after tools/tight.py changes the houses)

The photos are taken before the trees have leaves: New Jersey 2020 (NJ Office of GIS), New York's latest (NYS ITS GIS), Connecticut 2023 (CT ECO), elsewhere US Geological Survey.
A roof's colour is the middle of its pixels, without the darkest (shade, trees) and the brightest (skylights). Its ridge is where the light changes: the two halves of a pitched roof are not equally bright.
site/data/r/I_J.json holds blocks of 24 x 24 squares: for each square, and with an f behind its name for the large houses of f/, the base64 of deflated bytes, one for each house in the order of blocks() in shapes.js:
five bits for the colour (the list is in "palette"), and above them 1 a ridge along the longer side, 2 across it, 3 an even roof, 0 cannot tell.
"""
import base64
import concurrent.futures as cf
import glob
import io
import json
import math
import os
import sys
import time
import urllib.request
import zlib

import numpy as np
from PIL import Image, ImageDraw

SIDE = 2048
Q = 'bboxSR=3857&imageSR=3857&size=%d,%d&format=jpg&f=image' % (SIDE, SIDE)
FROM = {'nj': 'https://maps.nj.gov/arcgis/rest/services/Basemap/Orthos_Natural_2020_NJ_WM/MapServer/export', 'ny': 'https://orthos.its.ny.gov/arcgis/rest/services/wms/Latest/MapServer/export',
        'ct': 'https://cteco.uconn.edu/ctraster/rest/services/images/Ortho_2023/ImageServer/exportImage', 'us': 'https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/export'}


def columns(b, at=0):
    def one(n): nonlocal at; at += n; return b[at - n:at].astype(np.int64)
    def two(n): lo = one(n); return lo | one(n) << 8
    def signed(n): v = two(n); return np.where(v & 1, -(v + 1) // 2, v // 2)
    return one, two, signed, lambda n: np.cumsum(signed(n))


def houses(text):
    """Boxes [x, y, half width, half depth, angle] and the outlines of the other shapes, in metres from the square's corner."""
    b = np.frombuffer(zlib.decompress(base64.b64decode(text), -15), np.uint8); n, m, k = np.frombuffer(b[:12].tobytes(), '<u4').astype(int); one, two, signed, steps = columns(b, 12)
    x, y = steps(n) / 16384 * 2000, steps(n) / 16384 * 2000; w, d = one(n) * .2, one(n) * .2; turn = (np.cumsum(one(n)) & 255) * math.pi / 256; one(n); many = one(m); two(m); x0, y0 = steps(m) * .25 + 1000, steps(m) * .25 + 1000; dx, dy = signed(k) * .25, signed(k) * .25; out, at = [], 0
    for i in range(m): e = at + many[i] - 1; out.append(np.c_[x0[i] + np.r_[0, np.cumsum(dx[at:e])], y0[i] + np.r_[0, np.cumsum(dy[at:e])]]); at = e
    return np.c_[x, y, w, d, turn], out


def merc(x, y): return math.radians(x / 84478 - 73.95) * 6378137, math.log(math.tan(math.pi / 4 + math.radians(y / 111049 + 40.73) / 2)) * 6378137


def photo(kind, i, j):
    a, b = merc(i * 2000, j * 2000), merc(i * 2000 + 2000, j * 2000 + 2000); url = f'{FROM[kind]}?bbox={a[0]:.2f},{a[1]:.2f},{b[0]:.2f},{b[1]:.2f}&{Q}'
    for k in range(4):
        try: return np.asarray(Image.open(io.BytesIO(urllib.request.urlopen(url, timeout=90).read())).convert('RGB'))
        except Exception as e: err = e; time.sleep(2 + 4 * k)
    print(kind, i, j, err, flush=True); return None


def measure(im, boxes, shapes):
    """For each house red, green, blue, how well a step across and along its box explains the light (0 to 255), how much the light varies, and whether there was a photo."""
    n = len(boxes); k = SIDE / 2000; c, s = np.cos(boxes[:, 4]), np.sin(boxes[:, 4]); corners = np.stack([np.c_[boxes[:, 0] + u * boxes[:, 2] * c - v * boxes[:, 3] * s, boxes[:, 1] + u * boxes[:, 2] * s + v * boxes[:, 3] * c] for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 1)
    ids = Image.new('I', (SIDE, SIDE), 0); pen = ImageDraw.Draw(ids); rings = [*corners, *shapes]; out = np.zeros((len(rings), 7), np.uint8)
    for q, r in enumerate(rings): p = [(x * k, SIDE - y * k) for x, y in r]; pen.polygon(p, fill=q + 1)
    for r in rings: p = [(x * k, SIDE - y * k) for x, y in r]; pen.line(p + p[:1], fill=0)   # without the rim: ground and walls show there
    ids = np.asarray(ids).ravel(); at = np.flatnonzero(ids); of = ids[at] - 1; px = im.reshape(-1, 3)[at].astype(np.float32); light = px @ np.array([.3, .59, .11], np.float32); o = np.lexsort((light, of)); of, px = of[o], px[o]
    start = np.searchsorted(of, np.arange(len(rings))); size = np.bincount(of, minlength=len(rings)); rank = (np.arange(len(of)) - start[of] + .5) / size[of]; keep = (rank > .35) & (rank < .8) | (size[of] < 5); many = np.maximum(np.bincount(of[keep], minlength=len(rings)), 1)
    for a in range(3): out[:, a] = np.round(np.bincount(of[keep], px[keep, a], len(rings)) / many)
    mid = np.array([r.mean(0) for r in rings]).reshape(-1, 2) * k; small = size == 0; X, Y = np.clip(mid[:, 0].astype(int), 0, SIDE - 1), np.clip((SIDE - mid[:, 1]).astype(int), 0, SIDE - 1); out[small, :3] = im[Y[small], X[small]]
    g = (np.arange(8) - 3.5) / 4 * .9; u, v = (t.ravel() for t in np.meshgrid(g, g)); x = boxes[:, :1] + u * boxes[:, 2:3] * c[:, None] - v * boxes[:, 3:4] * s[:, None]; y = boxes[:, 1:2] + u * boxes[:, 2:3] * s[:, None] + v * boxes[:, 3:4] * c[:, None]
    l = im[np.clip(SIDE - y * k, 0, SIDE - 1).astype(int), np.clip(x * k, 0, SIDE - 1).astype(int)] @ np.array([.3, .59, .11]); var = np.maximum(l.var(1), 1); half = lambda t: ((l[:, t > 0].mean(1) - l[:, t < 0].mean(1)) / 2) ** 2 / var
    out[:n, 3] = np.clip(half(u) * 255, 0, 255); out[:n, 4] = np.clip(half(v) * 255, 0, 255); out[:n, 5] = np.clip(np.sqrt(var) / np.maximum(l.mean(1), 8) * 400, 0, 255)
    rgb = im[Y, X].astype(int); out[:, 6] = ~((rgb.min(1) > 252) | (rgb.max(1) < 4)); return out


def likely(i, j):
    x, y = i * 2000 + 1000, j * 2000 + 1000; lat, lon = y / 111049 + 40.73, x / 84478 - 73.95
    if lon < -74.72 and lat > 41.3 or lon < -75.2: return ['us', 'nj', 'ny']
    if lon < -73.9 and lat < 41.0 + (-73.9 - lon) * .45 and not (lon > -74.0 and lat < 40.6): return ['nj', 'ny', 'us']
    return ['ct', 'ny', 'us'] if lon > -73.73 + max(0, 41.1 - lat) * .6 and lat > 40.985 else ['ny', 'nj', 'ct', 'us']


def square(cell, texts, work):
    path = f'{work}/{cell}.npz'
    if os.path.exists(path): return 0
    i, j = map(int, cell.split('_')); lists = {k: houses(t) for k, t in texts.items()}; got = {}
    for kind in likely(i, j):
        if kind == 'us' and got and min((v[:, 6] > 0).mean() for v in got.values()) > .97: break
        im = photo(kind, i, j)
        if im is None: continue
        for k, (b, s) in lists.items():
            new = measure(im, b, s); new[:, 6] *= 1 + list(FROM).index(kind)
            if k in got: old = got[k]; new = np.where(old[:, 6:] > 0, old, new)
            got[k] = new
        if all((v[:, 6] > 0).all() for v in got.values()): break
    if got: np.savez(path + '.t.npz', **got); os.replace(path + '.t.npz', path)
    return 1


def read(work, site='site/data', most=1 << 30):
    os.makedirs(work, exist_ok=True); all_ = {}
    for kind in 'mf':
        for f in glob.glob(f'{site}/{kind}/*.json'):
            for cell, text in json.load(open(f)).items(): all_.setdefault(cell, {})[kind] = text
    near = sorted(all_, key=lambda c: math.hypot(*(int(v) + .5 for v in c.split('_'))))[:most]; t0 = time.time(); done = 0
    with cf.ProcessPoolExecutor(12) as pool:
        for r in cf.as_completed([pool.submit(square, c, all_[c], work) for c in near]):
            done += 1
            try: r.result()
            except Exception as e: print('failed', repr(e), flush=True)
            if done % 50 == 0: print(done, 'of', len(near), round(time.time() - t0), 's', flush=True)


def even(all_, cells):
    """The photos were taken on different days with different cameras. Each square gets the factor that brings the middle roof of its surroundings to the same grey."""
    mid = np.log(np.array([np.maximum(np.median(all_[c], 0), 8) for c in cells])); many = np.array([len(all_[c]) for c in cells]); at = np.array([[int(v) for v in c.split('_')] for c in cells], float); goal = np.log([121, 119, 115]); out = {}
    for q, c in enumerate(cells):
        w = many * np.exp(-((at - at[q]) ** 2).sum(1) / (2 * 2.5 ** 2)); m = (mid * w[:, None]).sum(0) / w.sum(); light = (goal - m).mean(); out[c] = np.exp((goal - m - light) * .9 + light * .6)
    return out


def palette(v, n=32):
    """n colours that stand for all of them (k-means)."""
    rng = np.random.default_rng(1); v = v[rng.choice(len(v), min(len(v), 60000), False)]; order = v[np.argsort(v @ [.3, .59, .11])]; c = order[np.linspace(0, len(v) - 1, n * 2 + 1).astype(int)[1::2]] + rng.normal(0, 4, (n, 3))
    for _ in range(40): near = ((v[:, None] - c[None]) ** 2).sum(2).argmin(1); c = np.array([v[near == k].mean(0) if (near == k).any() else v[rng.integers(len(v))] for k in range(n)])
    grey = (c @ [.3, .59, .11])[:, None]; c = np.where(grey < 72, 40 + grey * .45 + (c - grey) * .3, c); c = np.where(grey > 190, 190 + (grey - 190) * .45 + (c - grey) * .5, c); return c[np.argsort(c @ [.3, .59, .11])]   # nearly black is the shade of a tree, not a roof, and the photos burn out on white ones


def pack(work, site):
    raw = {}
    for f in glob.glob(f'{work}/*.npz'):
        if '.t.' not in f: z = np.load(f); raw[os.path.basename(f)[:-4]] = {k: z[k] for k in z}
    rgb = {c: np.concatenate([a[a[:, 6] > 0, :3] for a in v.values()]).astype(float) for c, v in raw.items()}; cells = [c for c in rgb if len(rgb[c])]; gain = even(rgb, cells); hues = palette(np.concatenate([rgb[c] * gain[c] for c in cells])); files, count = {}, np.zeros(4, int)
    for c in cells:
        i, j = map(int, c.split('_')); part = files.setdefault(f'{i // 24}_{j // 24}', {'palette': np.clip(np.round(hues), 0, 255).astype(int).tolist()})
        for k, a in raw[c].items():
            if not len(a): continue
            v = a[:, :3] * gain[c]; near = np.concatenate([((v[q:q + 4000, None] - hues[None]) ** 2).sum(2).argmin(1) for q in range(0, len(v), 4000)]); u, w, vary = (a[:, q].astype(float) for q in (3, 4, 5)); long, wide = longer(work, site, c, k, len(a)); n = len(long)
            step = np.zeros((len(a), 2)); step[:n] = np.where(long[:, None], np.c_[w[:n], u[:n]], np.c_[u[:n], w[:n]])   # a step of the light across the house, and along it
            sign = np.where((step[:, 0] > 55) & (step[:, 0] > 1.7 * step[:, 1]), 1, np.where((step[:, 1] > 90) & (step[:, 1] > 3 * step[:, 0]), 2, np.where((vary < 45) & (vary > 0) & (step.max(1) < 55), 3, 0))); sign[a[:, 6] == 0] = 0; count += np.bincount(sign, minlength=4)
            z = zlib.compressobj(9, zlib.DEFLATED, -15, 9); part[c + ('f' if k == 'f' else '')] = base64.b64encode(z.compress((near | sign << 5).astype(np.uint8).tobytes()) + z.flush()).decode()
    os.makedirs(f'{site}/r', exist_ok=True)
    for f in glob.glob(f'{site}/r/*.json'): os.remove(f)
    for k, v in files.items(): json.dump(v, open(f'{site}/r/{k}.json', 'w'), separators=(',', ':'))
    index = json.load(open(f'{site}/index.json')); index['r'] = sorted(files); json.dump(index, open(f'{site}/index.json', 'w'), separators=(',', ':'))
    print(len(cells), 'squares,', count.sum(), 'roofs, ridge unknown, along, across, even light:', (count / count.sum()).round(3).tolist(), len(files), 'files', sum(len(json.dumps(v)) for v in files.values()) // 1000, 'KB'); print(np.round(hues).astype(int).tolist())


LISTS = {}
def longer(work, site, cell, kind, n):
    """For each box, whether its first side is the longer one."""
    i, j = map(int, cell.split('_')); size = 6 if kind == 'm' else 12; f = f'{site}/{kind}/{i // size}_{j // size}.json'
    if f not in LISTS: LISTS[f] = json.load(open(f))
    b, s = houses(LISTS[f][cell]); assert len(b) + len(s) == n, 'the houses have changed: read again'; return b[:, 2] >= b[:, 3], None


if __name__ == '__main__':
    if sys.argv[1] == 'pack': pack(sys.argv[2], sys.argv[3])
    if sys.argv[1] == 'read': read(sys.argv[2], most=int(sys.argv[3]) if len(sys.argv) > 3 else 1 << 30)
