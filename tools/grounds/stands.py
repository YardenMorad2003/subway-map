"""Bowls, stands, light masts and fields for stadiums and ball grounds: what stadiums.py and parks.py build with. Metres, x east, y north, z up, so that a part stands on the map with turn 0."""
import os
import sys

import numpy as np
import shapely

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'places'))
from kit import MADE, Mesh, Solid, part, place, put, tone, unit

CONCRETE, PALE, GREY, DARK, STEEL, WHITE, CLOTH, BLACK = tone('a7a49c', 'stone'), tone('c6c3ba', 'stone'), tone('7e7f7d', 'stone'), tone('3c3e40', 'matt'), tone('8f9699', 'metal'), tone('e4e5e2', 'matt'), tone('eceeed', 'matt'), tone('16181b', 'glass')
TURF, TURF2, LINE, CLAY, COURT, APRON, LAMP = tone('3f6b2c', 'lawn'), tone('375f28', 'lawn'), tone('dcdeda', 'matt'), tone('a8754c', 'matt'), tone('33548c', 'matt'), tone('4d7550', 'matt'), tone('fff4dc', 'lamp')
circle = lambda r, n, x=0., y=0., a=0.: np.c_[x + r * np.cos(a + np.arange(n) / n * 2 * np.pi), y + r * np.sin(a + np.arange(n) / n * 2 * np.pi)]
at = lambda p, z: [(q[0], q[1], z) for q in p]


def ccw(p): p = np.asarray(p, float); p = p[:-1] if np.allclose(p[0], p[-1]) else p; return p if (p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]).sum() > 0 else p[::-1]
def turned(p, a, x=0., y=0.): c, s = np.cos(np.radians(a)), np.sin(np.radians(a)); p = np.asarray(p, float); return np.c_[p[:, 0] * c - p[:, 1] * s + x, p[:, 0] * s + p[:, 1] * c + y]
def rounded(w, d, r, n=5):
    """A rectangle w by d around 0 with round corners."""
    return np.concatenate([[(sx * (w / 2 - r) + r * np.cos(a), sy * (d / 2 - r) + r * np.sin(a)) for a in np.radians(np.linspace(b, b + 90, n))] for sx, sy, b in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270))])


def hit(ring, c, a):
    """Where rays from c in the directions a (radians) leave a ring."""
    line = shapely.LinearRing(ring); out = []
    for q in a:
        g = shapely.intersection(line, shapely.LineString([c, (c[0] + 999 * np.cos(q), c[1] + 999 * np.sin(q))])); p = shapely.get_coordinates(g); out.append(p[np.argmax(np.hypot(*(p - c).T))])
    return np.array(out)


def evenly(ring, n, c):
    """The directions from c to n places that lie evenly along a ring."""
    r = shapely.LinearRing(ring); p = np.array([r.interpolate(i / n, normalized=True).coords[0] for i in range(n)]) - c; return np.sort(np.arctan2(p[:, 1], p[:, 0]))


class Bowl:
    """Stands between the edge of a field and the outline of a building. `u` runs from 0 at the field to 1 at the outline; section after section goes round, with an aisle before each."""
    def __init__(self, s, field, out, n, c=(0., 0.), aisle=1.3, open_=lambda a: False):
        self.s, self.c = s, np.asarray(c, float); a = evenly(out, n, self.c); mid = np.hypot(*(hit(out, self.c, a) - self.c).T); w = aisle / mid; b = np.sort(np.r_[a, a + w]) if aisle else a; self.a, self.step = b, 2 if aisle else 1; self.p, self.q = hit(field, self.c, b), hit(out, self.c, b); self.open = [open_(np.degrees(v) % 360) for v in b]
    def ring(self, u): return self.p + (self.q - self.p) * u
    def tier(self, u0, z0, u1, z1, t, stairs=None, back=None, under=None):
        """A sloping stand; `back` a wall behind it down to that height, `under` the tone of its lower side."""
        A, B, n = self.ring(u0), self.ring(u1), len(self.a)
        for i in range(n):
            j = (i + 1) % n
            if self.open[i]: continue
            way = stairs is not None and self.step == 2 and i % 2 == 0; self.s.face([(*A[i], z0), (*B[i], z1), (*B[j], z1), (*A[j], z0)], stairs if way else t(self.a[i]) if callable(t) else t)
            if back is not None: self.s.face([(*B[j], z1), (*B[i], z1), (*B[i], back), (*B[j], back)], CONCRETE)
            if under is not None: self.s.face([(*A[i], z0 - .6), (*B[i], z1 - 1.2), (*B[j], z1 - 1.2), (*A[j], z0 - .6)][::-1], under)
    def wall(self, u, z, Z, t, inside=False, every=1):
        A, n = self.ring(u), len(self.a); k = list(range(0, n, every))
        for i, j in zip(k, k[1:] + k[:1]):
            if self.open[i]: continue
            f = [(*A[i], z), (*A[j], z), (*A[j], Z), (*A[i], Z)]; self.s.face(f[::-1] if inside else f, t)
    def flat(self, u0, u1, z, t, Z=None):
        """A walkway or a roof ring between u0 and u1, seen from above."""
        A, B, n = self.ring(u0), self.ring(u1), len(self.a); Z = z if Z is None else Z
        for i in range(n):
            j = (i + 1) % n
            if not self.open[i]: self.s.face([(*A[i], z), (*B[i], Z), (*B[j], Z), (*A[j], z)], t)


def mast(s, x, y, h, toward, lamps=(6, 3), r=.32, t=STEEL, plain=False):
    """A light mast; the rack of lamps looks toward a place."""
    d = np.array([toward[0] - x, toward[1] - y], float); d /= np.hypot(*d) or 1; e = np.array([-d[1], d[0]]); w, H = lamps[0] * .85, lamps[1] * .85
    s.turned([(r, 0), (r * .6, h)], 4 if plain else 6, t, x, y)
    f = np.array([x, y]) + d * .45; tilt = .28; c = [(*(f + e * k * w / 2 + d * (tilt * H if z else 0)), h - H * .3 + z) for k, z in ((-1, 0), (1, 0), (1, H), (-1, H))]; c = np.array(c); s.face(c[::-1], DARK)
    if plain: s.face(c, LAMP); return
    s.face(c - np.r_[d * .1, 0], DARK)
    for i in range(lamps[0]):
        for j in range(lamps[1]):
            a, b = (i + .14) / lamps[0], (i + .86) / lamps[0]; u, v = (j + .14) / lamps[1], (j + .86) / lamps[1]; P = lambda q, k: c[0] + (c[1] - c[0]) * q + (c[3] - c[0]) * k + np.r_[d * .12, 0]; f_ = [P(a, u), P(b, u), P(b, v), P(a, v)]; s.face(f_ if np.cross(f_[1] - f_[0], f_[3] - f_[0])[:2] @ d > 0 else f_[::-1], LAMP)


def screen(s, a, b, z, Z, back=1.2, frame=STEEL):
    """A scoreboard from a to b (its face to the left of that way), with a dark face."""
    a, b = np.asarray(a, float), np.asarray(b, float); d = (b - a) / np.hypot(*(b - a)); n = np.array([-d[1], d[0]]); A, B = a - n * back, b - n * back
    s.loft([at([a, A, B, b], z), at([a, A, B, b], Z)], frame, 'ab'); f = [a + d * .5 + n * .06, b - d * .5 + n * .06]; s.face([(*f[1], z + .5), (*f[0], z + .5), (*f[0], Z - .5), (*f[1], Z - .5)], BLACK)


def strip(s, a, b, w, z, t=LINE):
    a, b = np.asarray(a, float), np.asarray(b, float); d = (b - a) / np.hypot(*(b - a)); n = np.array([-d[1], d[0]]) * w / 2; s.face([(*(a - n), z), (*(b - n), z), (*(b + n), z), (*(a + n), z)], t)


def football(s, a, z=.3, x=0., y=0., ends=TURF2):
    """An American football field, its long side in the direction a (degrees)."""
    T = lambda p: turned(p, a, x, y); q = lambda x0, x1, y0, y1, t, h=z: s.face(at(T([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]), h), t); Y = .9144; W = 24.4
    for i in range(10): q((-50 + 10 * i) * Y, (-40 + 10 * i) * Y, -W, W, TURF if i % 2 else TURF2)
    for e in (-1, 1): q(*sorted((e * 50 * Y, e * 60 * Y)), -W, W, ends)
    for i in range(21): strip(s, *T([((-50 + 5 * i) * Y, -W), ((-50 + 5 * i) * Y, W)]), .32, z + .05)
    for e in (-1, 1): strip(s, *T([(-60 * Y, e * W), (60 * Y, e * W)]), 1., z + .05); strip(s, *T([(e * 60 * Y, -W), (e * 60 * Y, W)]), 1., z + .05)


def soccer(s, a, l=110., w=70., z=.3, x=0., y=0., ground=True):
    T = lambda p: turned(p, a, x, y); q = lambda x0, x1, y0, y1, t, h=z: s.face(at(T([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]), h), t); L, W = l / 2, w / 2; k = z + .05; b = .3
    if ground:
        for i in range(14): q(-L - 3 + (l + 6) / 14 * i, -L - 3 + (l + 6) / 14 * (i + 1), -W - 3, W + 3, TURF if i % 2 else TURF2)
    line = lambda *p: [strip(s, u, v, b, k) for u, v in zip(T(p), T(p)[1:])]; line((-L, -W), (L, -W), (L, W), (-L, W), (-L, -W)); line((0, -W), (0, W)); line(*[(9.15 * np.cos(v), 9.15 * np.sin(v)) for v in np.linspace(0, 2 * np.pi, 25)])
    for e in (-1, 1): line((e * L, -20.15), (e * (L - 16.5), -20.15), (e * (L - 16.5), 20.15), (e * L, 20.15)); line((e * L, -9.16), (e * (L - 5.5), -9.16), (e * (L - 5.5), 9.16), (e * L, 9.16)); s.beam((*T([(e * L, -3.66)])[0], z + 2.4), (*T([(e * L, 3.66)])[0], z + 2.4), .15, LINE)


def tennis(s, a, z=.12, x=0., y=0., apron=(36.6, 18.3), court=COURT, ground=APRON):
    T = lambda p: turned(p, a, x, y); A, B = apron[0] / 2, apron[1] / 2; s.face(at(T([(-A, -B), (A, -B), (A, B), (-A, B)]), z), ground); s.face(at(T([(-11.89, -5.49), (11.89, -5.49), (11.89, 5.49), (-11.89, 5.49)]), z + .05), court); k = z + .1
    line = lambda *p: strip(s, *T(p), .12, k); [line((-11.89, e), (11.89, e)) for e in (-5.49, -4.115, 4.115, 5.49)]; [line((e, -5.49), (e, 5.49)) for e in (-11.89, 11.89)]; [line((e, -4.115), (e, 4.115)) for e in (-6.4, 6.4)]; line((-6.4, 0), (6.4, 0)); p = T([(0, -6.4), (0, 6.4)]); s.sheet([(*p[0], z), (*p[1], z), (*p[1], z + 1.0), (*p[0], z + 1.0)], DARK); s.beam((*p[0], z + 1.02), (*p[1], z + 1.02), .1, LINE)


def bleacher(s, ring, toward, low=.9, seats=None, high=None, wall=GREY):
    """Benches in rows on the box round an outline, rising away from the place they look at."""
    c = np.array(shapely.oriented_envelope(shapely.Polygon(ring)).exterior.coords)[:-1]; m = c.mean(0); toward = np.asarray(toward, float); best = max(range(4), key=lambda i: ((c[i] + c[(i + 1) % 4]) / 2 - m) @ (toward - m) / np.hypot(*(toward - m)) * (1 if np.hypot(*(c[(i + 1) % 4] - c[i])) > 3 else 0) / np.hypot(*((c[i] + c[(i + 1) % 4]) / 2 - m)) + .35 * (np.hypot(*(c[(i + 1) % 4] - c[i])) > np.hypot(*(c[(i + 2) % 4] - c[(i + 1) % 4]))))
    a, b, d, e = (c[(best + k) % 4] for k in range(4)); deep = np.hypot(*(d - b)); high = high or low + deep * .42; f = [(*a, low), (*b, low), (*d, high), (*e, high)]; f = f if np.cross(np.subtract(f[1], f[0]), np.subtract(f[3], f[0]))[2] > 0 else f[::-1]; s.face(f, seats or ROWS)
    for u, v, zu, zv in ((a, b, low, low), (b, d, low, high), (d, e, high, high), (e, a, high, low)): p = [(*u, 0), (*v, 0), (*v, zv), (*u, zu)]; n = np.cross(np.subtract(p[1], p[0]), np.subtract(p[3], p[0]))[:2]; s.face(p if n @ ((u + v) / 2 - m) > 0 else p[::-1], wall)
    return high

ROWS = tone('9a9ea1', 'seats')
