#!/usr/bin/env python3
"""Heights of the bare ground (no houses, no trees, no bridges) for the trial of hills, from the federal 3D Elevation Program (USGS 3DEP, public domain): the grid with a step of a third of an arc second, about 10 m.

    pip install rasterio opencv-python-headless
    python3 tools/hills/heights.py site/data/hills.bin site/data/bridges.json

Only the part needed is read, a few MB. The file holds two grids, one behind the other: the ground, and what has to be added to bridges less the ground. The great bridges are already as high above the sea as they really are,
so over them nothing is added; all other raised roads are measured from the streets below and rise with the ground. In between it eases over RAMP metres (made up).
Each is a grid in steps of 25 cm, row after row from south to north, each number less the one before it and the row's first less the one below; all low bytes, then all high bytes, deflated.
Its first line, before the packed part, says where it lies: x, y of the south-west place, metres between two places, columns, rows. Map metres as everywhere: x = (lon + 73.95) * 84478, y = (lat - 40.73) * 111049."""
import json, math, sys, zlib
import cv2, numpy as np, rasterio
from rasterio.windows import from_bounds
OUT, BRIDGES = sys.argv[1:3]; STEP, SOFT, RAMP, BESIDE = 20, 14, 380, 45   # metres between two places; how far the ground is smoothed, so that walls beside sunken roads become slopes; how long the easing beyond a bridge is, and how far to its sides
X0, Y0, X1, Y1 = -9600, 5200, 7600, 22400   # Edgewater to the Bronx River, 96th Street to Yonkers
SHEETS = 'https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/13/TIFF/current/{0}/USGS_13_{0}.tif'

fine = 10; w, h = (X1 - X0) // fine, (Y1 - Y0) // fine; lon = lambda x: x / 84478 - 73.95; lat = lambda y: y / 111049 + 40.73; a = np.zeros((h, w), np.float32)
for west in range(math.floor(lon(X0)), math.floor(lon(X1)) + 1):   # a sheet is one degree wide and named by its north-west corner
    for south in range(math.floor(lat(Y0)), math.floor(lat(Y1)) + 1):
        with rasterio.open(SHEETS.format(f'n{south + 1}w{-west:03}')) as d:
            m = .001; box = max(lon(X0) - m, d.bounds.left), max(lat(Y0) - m, d.bounds.bottom), min(lon(X1) + m, d.bounds.right), min(lat(Y1) + m, d.bounds.top)
            win = from_bounds(*box, d.transform).round_offsets().round_lengths(); part = d.read(1, window=win); t = d.window_transform(win)
        X, Y = np.meshgrid(lon(X0 + fine * (np.arange(w) + .5)), lat(Y0 + fine * (np.arange(h) + .5))); u, v = (X - t.c) / t.a - .5, (Y - t.f) / t.e - .5
        got = cv2.remap(part, u.astype(np.float32), v.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); here = (X >= west) & (X < west + 1) & (Y >= south) & (Y < south + 1); a[here] = got[here]
a = np.where(np.isfinite(a) & (a > 0), a, 0); a = cv2.GaussianBlur(a, (0, 0), SOFT / fine); k = STEP // fine; a = a.reshape(h // k, k, w // k, k).mean((1, 3)); 
b = a.copy(); px, py = np.meshgrid(X0 + STEP * (np.arange(a.shape[1]) + .5), Y0 + STEP * (np.arange(a.shape[0]) + .5)); smooth = lambda t: (t := np.clip(t, 0, 1)) * t * (3 - 2 * t)
for g in json.load(open(BRIDGES))['great']:
    (x, y), way, (s0, s1) = g['at'], np.array(g['way']) / math.hypot(*g['way']), g['s']; along = (px - x) * way[0] + (py - y) * way[1]; side = np.abs((py - y) * way[0] - (px - x) * way[1])
    deck = np.interp(along, np.linspace(s0, s1, len(g['high'])), g['high']); own = np.maximum(0, a - deck)   # a road that runs through a hill may not vanish in it
    far = np.maximum(np.maximum(s0 - along, along - s1), 0) / RAMP; k = np.maximum(smooth(far), smooth((side - g['half'] - 15) / BESIDE)); b = b * k + np.minimum(b, own) * (1 - k)

def pack(v):
    q = np.round(v * 4).astype(np.int32); d = q.copy(); d[:, 1:] -= q[:, :-1]; d[1:, 0] -= q[:-1, 0]; t = d.astype('<i2').tobytes(); return t[0::2] + t[1::2]
z = zlib.compressobj(9, zlib.DEFLATED, -15); packed = z.compress(pack(a) + pack(np.round(b * 4) / 4 - np.round(a * 4) / 4)) + z.flush()
head = json.dumps([X0 + STEP / 2, Y0 + STEP / 2, STEP, a.shape[1], a.shape[0]]).encode() + b'\n'; open(OUT, 'wb').write(head + packed); print(a.shape, 'highest', round(float(a.max()), 1), 'bytes', len(head) + len(packed))
