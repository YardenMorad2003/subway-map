"""Gives the walls of the drawn buildings the red and yellow of real bricks, and corrects fronts whose colour is on record.

paint.json comes from tools/walls/drawn.py. Drawn by eye, red brick came out brown: it sends back about 1.5 times as much red as green, while real ones, measured in a laboratory, send back 1.7 to 2.9 times as much (SPECTRA in tools/walls/again.py). fired() keeps the order in which
they were drawn, darkness included, and moves them into that range; within it, the reddest in the aerial photos become the reddest. A style worn by several buildings follows them all together, so the table of styles gets no longer by it.
"""
import json
import os

import numpy as np

from kit import STYLES

SEEN = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'paint.json'))); LUM = np.array([.3, .59, .11]); linear = lambda h: np.array([(int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)])
def ratios(c): c = np.maximum(np.asarray(c, float), 1e-3); return np.log(c[0] / c[1]), np.log(c[0] / c[2]), float(c @ LUM)
def colour(a, z, l): c = np.array([1, np.exp(-a), np.exp(-z)]); return [round(float(v), 4) for v in np.clip(c / (c @ LUM) * l, .004, 1)]


def baked(c, t, brick=True):
    """A wall's colour as a real brick has it. t: 0 to 1, how red the photos show it."""
    a, z, l = ratios(c)
    if a > .30 and l < .27 and .9 * a < z < 1.75 * a + .06 and brick: a = np.clip(.35 + (a - .30) * 1.12 + (t - .5) * .22, .30, 1.02); return colour(a, 1.5 * a + .02, l * (1 - .10 * (t - .5)))   # red; the blue goes with the green as in the measured bricks, 1.3 to 1.6 times as far in logarithms
    if .12 < a <= .36 and .26 < z < 1.05 and .10 < l < .45 and brick: k = .55 + .9 * t; a *= .95 + .35 * k; return colour(a, min(z * (.85 + .4 * k), 1.95 * a + .14), l)   # buff, tan, yellow; no more yellow than the measured tan brick, or it looks like a lemon
    return list(c)


def spared(all_, first, most=100):
    """Rows from `first` on give way to one with much the same windows and colour, if there is one, so that no more than `most` are left: the largest walls first."""
    area = {}
    for b in all_:
        for s, p in b.faces:
            if s >= first: area[s] = area.get(s, 0) + float(np.linalg.norm(np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0)))
    worn = {s for b in all_ for s, _ in b.faces if s}; R = np.array(STYLES, float); C = np.log(np.maximum(R[:, 8:11], .004)); own = sorted(area, key=lambda s: -area[s]); groups = {}
    for s in sorted(worn - set(own)): groups.setdefault(R[s, 2], []).append(s)
    for wide in np.arange(1, 9, .25):
        to, held = {}, {k: list(v) for k, v in groups.items()}
        for s in own:
            g = held.setdefault(R[s, 2], []); solid = R[s, 2] == 3; tint = np.abs(C[g] - C[s]) / (.07 + .03 * wide) if g else np.ones((0, 3)); off = np.abs(R[g] - R[s])[:, [0, 1, 4, 5, 6, 7, 11, 16, 17, 18, 20, 21, 23]] / np.array([.4, .2, .06, .06, .06, .06, .15, .025, .025, .025, .5, .3, .06]) / wide if g else np.ones((0, 13))
            worst = np.maximum(tint.max(1), 0 if solid else off.max(1)) if len(g) else np.ones(0)
            if len(g) and worst.min() <= 1: to[s] = g[int(worst.argmin())]
            else: g.append(s)
        if len(own) - len(to) <= most: break
    for b in all_: b.faces = [(to.get(s, s), p) for s, p in b.faces]
    return len(own), len(own) - len(to), wide


def fired(all_):
    """Before merged() in build.py."""
    red = {(x, y): (v + .5) / 10 for x, y, v in SEEN['red']}; near = lambda b: next((red[k] for k in ((round(b.x) + i, round(b.y) + j) for i in (0, -1, 1) for j in (0, -1, 1)) if k in red), None)
    how, wide, new = {}, {}, 0
    for b in all_:
        b.red = near(b)
        if b.red is None: b.red = float(np.random.default_rng(int(abs(b.x) * 7 + abs(b.y) * 13)).random())
        for s, p in b.faces:
            if s: a = float(np.linalg.norm(np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0))); how[s] = how.get(s, 0) + a * b.red; wide[s] = wide.get(s, 0) + a
    for s in how:
        r = STYLES[s]
        if r[2] == 3 and r[11] > .25 or r[11] > .3: continue
        t = how[s] / max(wide[s], 1e-6); was = list(r[8:11]); r[8:11] = baked(was, t)
        if r[8:11] != was: k = (np.array(r[12:15]) / np.maximum(was, 1e-4)); new += 1; r[12:15] = [round(float(v), 4) for v in np.clip(np.array(r[8:11]) * k, .004, 1)] if np.ptp(k) < .15 * k.mean() else r[12:15]   # ledges of the same brick go with it
    fronts = {(x, y): v for x, y, *v in SEEN['front']}; rows, done, first = {}, 0, len(STYLES)
    for b in all_:
        v = next((fronts[k] for k in ((round(b.x) + i, round(b.y) + j) for i in (0, -1, 1) for j in (0, -1, 1)) if k in fronts), None)
        if not v: continue
        _, wanted, ways, old, why = v; to, hit, area = linear(wanted), 0, {}; a, z, l = ratios(to)
        if not why.startswith('painted') and a > .30 and .9 * a < z < 1.75 * a + .06: to = colour(a, 1.5 * a + .02, l)   # as in baked()
        def way(p): q = np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0); t = np.degrees(np.arctan2(q[1], q[0])); return np.linalg.norm(q), abs(q[2]) < .5 * np.linalg.norm(q) and min([abs((t - w + 180) % 360 - 180) for w in ways] or [0]) < 20
        front = [bool(s) and way(p) for s, p in b.faces]
        for (s, _), f in zip(b.faces, front):
            if f and f[1] and STYLES[s][2] != 3 and STYLES[s][11] <= .3: area[s] = area.get(s, 0) + f[0]
        if not area: continue
        was = np.array(STYLES[max(area, key=area.get)][8:11])   # the wall that most of the front is made of
        for n, (s, p) in enumerate(b.faces):
            if not s or STYLES[s][11] > .3 or old and not front[n][1]: continue
            c = np.array(STYLES[s][8:11]); d = np.log(np.maximum(c, .003) / np.maximum(was, .003))
            if np.abs(d).max() > .5: continue   # another wall than the front: a base of stone, a side of common brick
            k = (s, wanted)
            if k not in rows: r = list(STYLES[s]); k_ = np.exp(d.mean()); r[8:11] = [round(float(min(u * k_, .85)), 4) for u in to]; e = np.log(np.maximum(r[12:15], .003) / np.maximum(c, .003)); r[12:15] = [round(float(u), 4) for u in np.minimum(np.array(r[8:11]) * np.exp(e.mean()), .85)] if np.abs(e).max() < .4 else r[12:15]; rows[k] = len(STYLES); STYLES.append(r)
            b.faces[n] = (rows[k], p); hit += 1
        done += hit > 0
    many, left, wide = spared(all_, first); print(new, 'styles of brick in the colours of real bricks;', done, 'of', len(fronts), 'fronts in the colour on record,', left, 'styles more for them instead of', many, f'(as far apart as {wide:.2f})')
