#!/usr/bin/env python3
"""Heights of the bare ground (no houses, no trees, no bridges) for the hills of the map, from the federal 3D Elevation Program (USGS 3DEP, public domain): the grid with a step of a third of an arc second, about 10 m.

    pip install rasterio opencv-python-headless
    python3 tools/hills/heights.py site/data/hills.bin site/data/bridges.json site/data/raised.json [WORK]

Only the parts needed are read, about 60 MB; WORK (a folder) keeps what was read, so that a second run takes seconds. The file holds two areas, the city in steps of 20 m and all the map's suburbs in steps of 160 m.
Each area holds two grids, one behind the other: the ground, and what has to be added to bridges less the ground. The great bridges are already as high above the sea as they really are,
so over them nothing is added; all other raised roads are measured from the streets below and rise with the ground. In between it eases over RAMP metres (made up).
Each is a grid in steps of 25 cm (the city) or 1 m, row after row from south to north, each number less the one before it and the row's first less the one below; all low bytes, then all high bytes; all four grids together are deflated.
The first line, before the packed part, says where the areas lie, for each: x, y of the south-west place, metres between two places, columns, rows, steps of height in a metre. Map metres as everywhere: x = (lon + 73.95) * 84478, y = (lat - 40.73) * 111049.

This map has all its roads and railways on the ground: a street that crosses a motorway in a cutting on a bridge, or passes under a railway on a bank, lies in one plane with it. So that such a street does not dive
into the cutting or climb over the bank, cuttings and banks narrower than NARROW metres and deeper than DEEP are taken out of the city's ground (made up: the ground there is that of their edges)."""
import json, math, os, sys, zlib
import cv2, numpy as np, rasterio
from rasterio.windows import from_bounds
OUT, BRIDGES, RAISED = sys.argv[1:4]; WORK = sys.argv[4] if len(sys.argv) > 4 else None
SOFT, RAMP, BESIDE, NARROW, DEEP = 14, 380, 45, 90, 2.5   # how far the ground is smoothed, so that walls beside sunken roads become slopes; how long the easing beyond a bridge is, and how far to its sides
CITY = (-27200, -27200, 22400, 23200, 20, 10)   # Tottenville to Yonkers, Newark to Little Neck: west, south, east, north, metres between two places, metres between two places read
WIDE = (-108000, -144000, 180000, 156000, 160, 80)   # all the squares that have houses
SHEETS = 'https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/13/TIFF/current/{0}/USGS_13_{0}.tif'
lon = lambda x: x / 84478 - 73.95; lat = lambda y: y / 111049 + 40.73; smooth = lambda t: (t := np.clip(t, 0, 1)) * t * (3 - 2 * t)

def read(box, name):
    """The ground of an area, on a grid of `fine` metres."""
    X0, Y0, X1, Y1, step, fine = box; kept = WORK and os.path.join(WORK, name + '.npy')
    if kept and os.path.exists(kept): return np.load(kept)
    w, h = (X1 - X0) // fine, (Y1 - Y0) // fine; a = np.zeros((h, w), np.float32); X, Y = np.meshgrid(lon(X0 + fine * (np.arange(w) + .5)), lat(Y0 + fine * (np.arange(h) + .5)))
    for west in range(math.floor(lon(X0)), math.floor(lon(X1)) + 1):   # a sheet is one degree wide and named by its north-west corner
        for south in range(math.floor(lat(Y0)), math.floor(lat(Y1)) + 1):
            try: d = rasterio.open(SHEETS.format(f'n{south + 1}w{-west:03}'))
            except rasterio.errors.RasterioIOError: continue   # open sea
            with d:
                m = .01; b = max(lon(X0) - m, d.bounds.left), max(lat(Y0) - m, d.bounds.bottom), min(lon(X1) + m, d.bounds.right), min(lat(Y1) + m, d.bounds.top)
                if b[0] >= b[2] or b[1] >= b[3]: continue
                win = from_bounds(*b, d.transform).round_offsets().round_lengths(); less = max(1, min(16, 2 ** int(math.log2(max(1, fine / 20)))))   # the sheet's smaller copies for the wide area
                part = d.read(1, window=win, out_shape=(max(1, round(win.height / less)), max(1, round(win.width / less)))); t = d.window_transform(win)
            part = np.where(part > -1000, part, 0).astype(np.float32); sx, sy = win.width / part.shape[1], win.height / part.shape[0]
            u, v = (X - t.c) / (t.a * sx) - .5, (Y - t.f) / (t.e * sy) - .5; got = cv2.remap(part, u.astype(np.float32), v.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            here = (X >= west) & (X < west + 1) & (Y >= south) & (Y < south + 1); a[here] = got[here]; print(name, f'n{south + 1}w{-west:03}', part.shape, flush=True)
    a = np.where(np.isfinite(a) & (a > 0), a, 0)
    if kept: os.makedirs(WORK, exist_ok=True); np.save(kept, a)
    return a

def level(a, fine):
    """Without narrow cuttings and banks."""
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (NARROW // fine | 1,) * 2); ease = lambda d: smooth((d - DEEP + 1) / 2)
    up = cv2.morphologyEx(a, cv2.MORPH_CLOSE, k) - a; a = a + up * ease(up) * (a > .5)   # not the water between piers
    down = a - cv2.morphologyEx(a, cv2.MORPH_OPEN, k); return a - down * ease(down)

def grids(box, a, bridges):
    X0, Y0, X1, Y1, step, fine = box; k = step // fine; h, w = a.shape; a = cv2.GaussianBlur(a, (0, 0), SOFT / fine) if fine < SOFT else a; a = a.reshape(h // k, k, w // k, k).mean((1, 3))
    b = a.copy(); px, py = np.meshgrid(X0 + step * (np.arange(a.shape[1]) + .5), Y0 + step * (np.arange(a.shape[0]) + .5))
    for g in bridges:
        (x, y), way, (s0, s1) = g['at'], np.array(g['way']) / math.hypot(*g['way']), g['s']; reach = max(abs(s0), abs(s1)) + RAMP + 4 * step
        j0, j1, i0, i1 = (int(np.clip((v - o) / step, 0, n)) for v, o, n in ((y - reach, Y0, a.shape[0]), (y + reach, Y0, a.shape[0]), (x - reach, X0, a.shape[1]), (x + reach, X0, a.shape[1])))
        if j0 >= j1 or i0 >= i1: continue
        s = np.s_[j0:j1, i0:i1]; along = (px[s] - x) * way[0] + (py[s] - y) * way[1]; side = np.abs((py[s] - y) * way[0] - (px[s] - x) * way[1])
        deck = np.interp(along, np.linspace(s0, s1, len(g['high'])), g['high']); own = np.maximum(0, a[s] - deck)   # a road that runs through a hill may not vanish in it
        far = np.maximum(np.maximum(s0 - along, along - s1), 0) / RAMP; k = np.maximum(smooth(far), smooth((side - g['half'] - 15) / max(BESIDE, step))); b[s] = b[s] * k + np.minimum(b[s], own) * (1 - k)
    return a, b

def pack(v, per):
    q = np.round(v * per).astype(np.int32); d = q.copy(); d[:, 1:] -= q[:, :-1]; d[1:, 0] -= q[:-1, 0]; t = d.astype('<i2').tobytes(); return t[0::2] + t[1::2]

great = json.load(open(BRIDGES))['great'] + json.load(open(RAISED))['great']; head, body = [], b''
for box, name in ((CITY, 'city'), (WIDE, 'wide')):
    a = read(box, name); a, b = grids(box, level(a, box[5]) if name == 'city' else a, great)
    per = 4 if name == 'city' else 1; part = pack(a, per) + pack(np.round(b * per) / per - np.round(a * per) / per, per); print(len(zlib.compress(part, 9)))
    head.append([box[0] + box[4] / 2, box[1] + box[4] / 2, box[4], a.shape[1], a.shape[0], per]); body += part; print(name, a.shape, 'highest', round(float(a.max()), 1))
z = zlib.compressobj(9, zlib.DEFLATED, -15); packed = z.compress(body) + z.flush(); head = json.dumps(head).encode() + b'\n'; open(OUT, 'wb').write(head + packed); print('bytes', len(head) + len(packed))
