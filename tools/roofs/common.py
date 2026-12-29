"""Shared by the scripts in this folder: the roofs as the map draws them (d/ and icons.json), and the bytes of site/data/u/."""
import base64
import json
import os
import sys
import zlib

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE + '/../shapes', HERE + '/../icons']; CELL = 2000; SHED = {4: (0, 1), 5: (1, 0)}


def unzip(v): return zlib.decompress(base64.b64decode(v), -15)
def packed(b): z = zlib.compressobj(9, zlib.DEFLATED, -15); return base64.b64encode(z.compress(b) + z.flush()).decode()
def one(v): return np.clip(np.round(v), 0, 255).astype(np.uint8).tobytes()
def two(v): v = np.clip(np.round(v), 0, 65535).astype('<u2'); return (v & 255).astype(np.uint8).tobytes() + (v >> 8).astype(np.uint8).tobytes()


def columns(raw):
    """The lists of one square of u/, see pack.py; `bytes` has them as they are written."""
    P, S, R, C = (int(v) for v in np.frombuffer(raw[:16], '<u4')); b = np.frombuffer(raw, np.uint8, offset=16); at = 0; e, out = {}, dict(P=P, S=S, bytes={})
    for n, w, size in [('kind', 1, P), ('x', 2, P), ('y', 2, P), ('z', 2, P), ('a', 1, P), ('b', 1, P), ('turn', 1, P), ('h', 1, P), ('tone', 0, P), ('Kind', 1, S), ('Z', 2, S), ('Turn', 1, S), ('rings', 1, S), ('Tone', 0, S), ('Gx', 1, S), ('Gy', 1, S), ('ring', 1, R), ('X', 2, C), ('Y', 2, C)]:
        if w: v = b[at:at + w * size].reshape(w, size); at += w * size; out[n] = v[0].astype(int) | (v[1].astype(int) << 8 if w == 2 else 0)
        else: v = b[at:at + 3 * size].reshape(size, 3); at += 3 * size; out[n] = v
        out['bytes'][n] = v
    return out


def slopes(D, raw):
    """The planes of the roofs of a square, [a, b, c] for height = a + b x + c y, as planes() in site/js/shapes.js; None for flat ones and for real slopes. City houses often have a roof that falls a few hands' breadths towards the garden: things stand on it as on a flat one."""
    S = int(D['head'][3]); b = np.frombuffer(raw, np.uint8)[D['before'] - 3 * S:D['before']].astype(int); eaves, rise = (b[:S] | b[S:2 * S] << 8) / 10, b[2 * S:].astype(np.int8) / 48; at = np.r_[D['first'], len(D['p'])]; out, s = [None] * D['R'], -1
    for r in np.nonzero(D['kind'] & 7)[0]:
        s += 1; kind = D['kind'][r] & 7
        if kind not in SHED or abs(rise[s]) > .13: continue
        p = D['p'][at[r]:at[r + 1]] / 10; e = np.roll(p, -1, 0) - p; l = np.hypot(*e.T); q = int(np.argmax(l > l.max() - 1e-7)); c, n = e[q] / l[q]; u, v = p[:, 0] * c + p[:, 1] * n, p[:, 1] * c - p[:, 0] * n; U, V = np.ptp(u), np.ptp(v); mu, mv = (u.min() + u.max()) / 2, (v.min() + v.max()) / 2; x, y = mu * c - mv * n, mu * n + mv * c
        if U < V: c, n = -n, c
        bu, bv = SHED[kind]; B, C = rise[s] * (bu * c - bv * n), rise[s] * (bu * n + bv * c); out[r] = (eaves[s] - B * x - C * y, B, C)
    return out


class Roofs:
    """Which roof lies where. Rings are [corners, height, flat, building, box, plane]."""
    def __init__(self, site):
        from on_roofs import drawn
        self.site = site; self.files = {}; self.icons = []; self.spill = {}
        for p, z, flat, b in drawn(f'{site}/icons.json')[0]:
            q = p[:, :2]; n = np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0); plane = None
            if abs(n[2]) > .87 * np.linalg.norm(n): B, C = -n[:2] / n[2]; plane = (float((p[:, 2] - B * p[:, 0] - C * p[:, 1]).mean()), float(B), float(C))   # up to 30 degrees, such as the domed roof of an arena
            self.icons.append((q, z, plane is not None, ('icon', b), *q.min(0), *q.max(0), plane))
    def raw(self, i, j):
        f = f'{self.site}/d/{i // 3}_{j // 3}.json'
        if f not in self.files:
            if len(self.files) > 6: self.files.pop(next(iter(self.files)))
            self.files[f] = json.load(open(f)) if os.path.exists(f) else {}
        return self.files[f].get(f'{i}_{j}')
    def rings(self, i, j):
        from on_roofs import unpack
        v = self.raw(i, j); out = []
        if v:
            raw = unzip(v); D = unpack(raw); at = np.r_[D['first'], len(D['p'])]; P = D['p'] / 10 + np.array([i, j]) * CELL; lean = slopes(D, raw)
            for r in range(D['R']): p = P[at[r]:at[r + 1]]; out.append((p, D['top'][r], (D['kind'][r] & 7) == 0 or lean[r] is not None, (i, j, int(D['of'][r])), *p.min(0), *p.max(0), lean[r]))
        return out
    def all(self, i, j):
        """The roofs of a square, those of its neighbours that reach into it, and the drawn buildings."""
        def spill(a, b):
            if (a, b) not in self.spill: self.spill[a, b] = [r for r in self.rings(a, b) if r[4] < a * CELL or r[5] < b * CELL or r[6] > (a + 1) * CELL or r[7] > (b + 1) * CELL]
            return self.spill[a, b]
        x0, y0 = i * CELL, j * CELL; own = self.rings(i, j); to = lambda r, x, y: (*r[:8], r[8] and (r[8][0] + r[8][1] * x + r[8][2] * y, *r[8][1:])); more = [to(r, -a * CELL, -b * CELL) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b for r in spill(i + a, j + b)] + [to(r, x0, y0) for r in self.icons if r[4] < x0 + CELL and r[6] > x0 and r[5] < y0 + CELL and r[7] > y0]
        return own + [r for r in more if r[4] < x0 + CELL and r[6] > x0 and r[5] < y0 + CELL and r[7] > y0]
    def square(self, i, j):
        """A picture of a square, half a metre to a pixel, row 0 in the south: the number of the highest roof; and for each number three figures: height, and its rise with x and y. Height 0: nothing can stand there."""
        x0, y0 = i * CELL, j * CELL; L = self.all(i, j)
        own = np.zeros((CELL * 2, CELL * 2), np.int32); top = np.array([r[1] for r in L]); fit = np.array([(0., 0., 0.)] + [r[8] or (r[1], 0., 0.) if r[2] else (0., 0., 0.) for r in L])
        for k in np.argsort(top, kind='stable'): cv2.fillPoly(own, [np.round((L[k][0] - (x0, y0)) * 32 - 8).astype(np.int32)], int(k) + 1, shift=4)
        return own, fit
