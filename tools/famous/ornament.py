"""Carve the ornament for the famous buildings: site/data/ornament.webp and site/js/famous-ornament.js.

usage: python3 tools/famous/ornament.py [SITE_DIR]      (needs numpy, scipy, pillow and a free serif font)

Every piece is a height field in pixels, drawn by code: tubes and leaves swept along curves, bosses, petals in polar coordinates, outlines with a bevel.
It is drawn SS times larger, and its normals and its openness to the sky are then shrunk. x runs to the right and y DOWN while drawing.
The picture holds three grey planes of 1024 x 1024 on top of each other: 128 + 127 nx, 128 + 127 ny (y up), and openness (255 = open face, 0 = a hole).
"""
import os
import sys
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree

np.seterr(all='ignore')   # roots of negative numbers outside an outline are masked anyway
SS, N, PAD = 3, 1024, 2
PI = np.pi
FONT = '/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf'   # SIL Open Font License
A = lambda *v: np.array(v, float)
up = lambda deg: A(np.sin(np.radians(deg)), -np.cos(np.radians(deg)))   # 0 = up, 90 = right
mix = lambda a, b, t: a + (b - a) * t
def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
bump = lambda x, w: np.exp(-(x / w) ** 2)
def smax(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.maximum(a, b) + h * h * k / 4

# --- cross-sections: u runs from -1 to 1 across the stroke, t from 0 to 1 along it ---------------------------------------
ROUND = lambda u, t: np.sqrt(np.maximum(0, 1 - u * u))
SOFT = lambda u, t: np.maximum(0, 1 - u * u)
FLAT = lambda u, t: np.minimum(1, (1 - np.abs(u)) * 4)
RIDGE = lambda u, t: np.maximum(0, 1 - np.abs(u) ** 1.3)
SCOOP = lambda u, t: np.where(np.abs(u) > .62, np.sqrt(np.maximum(0, 1 - ((np.abs(u) - .7) / .3) ** 2)), .42 + .5 * (u / .62) ** 2)
VEIN = lambda u, t: np.maximum(0, 1 - np.abs(u) ** 2.4) ** .7 * (1 - .5 * bump(u, .16))
FINGER = lambda u, t: np.maximum(0, 1 - np.abs(u) ** 2.6) ** .75 * (1 - .16 * bump(u, .2))
REEDS = lambda u, t: np.sqrt(np.maximum(0, 1 - u * u)) * .55 + .45 * np.abs(np.cos(1.5 * PI * np.clip(u, -1, 1))) ** .6 * (np.abs(u) < .99)
BAND = lambda u, t: np.minimum(1, (1 - np.abs(u)) * 5) * (1 - .45 * step(.68, .5, np.abs(u)))
taper = lambda a=.6, b=.7: lambda t: np.maximum(0, t / a) ** .6 * (t < a) + (t >= a) * np.maximum(0, 1 - ((t - a) / (1 - a)) ** 2) ** b   # a pointed leaf, widest at a

def curve(P, ds=.2, closed=False):
    """A smooth line through the points, resampled evenly."""
    P = np.asarray(P, float)
    if closed: P = np.vstack([P, P[:1]])
    if len(P) > 2 and len(P) < 60:
        k = np.r_[0, np.cumsum(np.sqrt(np.hypot(*np.diff(P, axis=0).T)) + 1e-6)]
        P = CubicSpline(k, P, bc_type='periodic' if closed else 'natural')(np.linspace(0, k[-1], 60 * len(P)))
    k = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    s = np.linspace(0, k[-1], max(3, int(k[-1] / ds)))
    return np.c_[np.interp(s, k, P[:, 0]), np.interp(s, k, P[:, 1])]

def spiral(c, r0, r1, a0, turns, p=1.):
    """From radius r0 at the angle a0 (degrees, 0 = right, 90 = down) inwards to r1. Negative turns run against the clock."""
    t = np.linspace(0, 1, 400); a = np.radians(a0) + 2 * PI * turns * t; r = r1 + (r0 - r1) * (1 - t) ** p
    return np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a)]

def frame(C):
    T = np.gradient(C, axis=0); T /= np.maximum(1e-9, np.hypot(*T.T))[:, None]
    return T, np.c_[-T[:, 1], T[:, 0]]

class Relief:
    def __init__(s, w, h, wrap=False):
        s.w, s.h, s.wrap = w, h, wrap; s.n, s.m = round(w * SS), round(h * SS)
        s.x, s.y = np.meshgrid((np.arange(s.n) + .5) / SS, (np.arange(s.m) + .5) / SS); s.H = np.zeros((s.m, s.n)); s.hole = None
    def like(s): r = Relief(s.w, s.h, s.wrap); r.H -= 99; return r
    def shifts(s): return (-s.w, 0, s.w) if s.wrap else (0,)
    def put(s, sl, h, ok, op, k):
        H = s.H[sl]
        H[ok] = {'max': lambda: np.maximum(H[ok], h[ok]), 'smax': lambda: smax(H[ok], h[ok], k), 'add': lambda: H[ok] + h[ok], 'set': lambda: h[ok]}[op]()
    def sweep(s, C, w, z, prof=ROUND, lift=0., op='max', k=1.):
        """A stroke along the line C; w = half width, z = height, both numbers or functions of t."""
        C = np.asarray(C, float)
        if len(C) < 60: C = curve(C)
        t = np.linspace(0, 1, len(C)); f = lambda v: np.broadcast_to(v(t) if callable(v) else v, t.shape).astype(float)
        W, Z, L = f(w), f(z), f(lift); T, _ = frame(C); m = W.max() + .5
        for dx in s.shifts():
            x0, x1 = C[:, 0].min() + dx - m, C[:, 0].max() + dx + m; y0, y1 = C[:, 1].min() - m, C[:, 1].max() + m
            i0, i1, j0, j1 = max(0, int(y0 * SS)), min(s.m, int(y1 * SS) + 2), max(0, int(x0 * SS)), min(s.n, int(x1 * SS) + 2)
            if i1 <= i0 or j1 <= j0: continue
            sl = np.s_[i0:i1, j0:j1]; X, Y = s.x[sl] - dx, s.y[sl]
            d, i = cKDTree(C).query(np.c_[X.ravel(), Y.ravel()], distance_upper_bound=m); far = i >= len(C); i[far] = 0
            sg = np.sign(T[i, 0] * (Y.ravel() - C[i, 1]) - T[i, 1] * (X.ravel() - C[i, 0])); ok = ~far & (d < W[i])
            u = sg * d / np.maximum(W[i], 1e-6); u[~ok] = 1
            s.put(sl, (L[i] + Z[i] * prof(u, t[i])).reshape(X.shape), ok.reshape(X.shape), op, k)
        return s
    def field(s, fn, op='max', k=1.):
        """fn(x, y) gives the height, and NaN where it leaves the stone alone."""
        for dx in s.shifts():
            h = fn(s.x - dx, s.y); s.put(np.s_[:, :], h, ~np.isnan(h), op, k)
        return s
    def ball(s, x, y, r, z, ry=None, lift=0., op='max', k=1., p=.5, rot=0.):
        ry = ry or r; c, q = np.cos(np.radians(rot)), np.sin(np.radians(rot))
        def f(X, Y):
            X, Y = X - x, Y - y; e = ((X * c + Y * q) / r) ** 2 + ((Y * c - X * q) / ry) ** 2
            return np.where(e < 1, lift + z * np.maximum(0, 1 - e) ** p, np.nan)
        return s.field(f, op, k)
    def shape(s, sdf, z, bevel=1.2, lift=0., op='max', p=1.):
        """Everything inside an outline (sdf < 0) stands z high with a bevelled edge."""
        return s.field(lambda X, Y: (lambda d: np.where(d < 0, lift + z * np.minimum(1, -d / bevel) ** p, np.nan))(sdf(X, Y)), op)
    def lay(s, o, lift=0., k=0):
        """Lay another relief on this one."""
        ok = o.H > -50; s.H[ok] = (smax(s.H[ok], o.H[ok] + lift, k) if k else np.maximum(s.H[ok], o.H[ok] + lift)); return s
    def flip(s, both=True): s.H = np.maximum(s.H, s.H[:, ::-1]) if both else s.H[:, ::-1]; return s

box = lambda cx, cy, hw, hh, r=0.: lambda X, Y: (lambda a, b: np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - r)(np.abs(X - cx) - hw + r, np.abs(Y - cy) - hh + r)
disc = lambda cx, cy, rx, ry=None: lambda X, Y: (np.hypot((X - cx) / rx, (Y - cy) / (ry or rx)) - 1) * min(rx, ry or rx)

# --- carved parts that many pieces share --------------------------------------------------------------------------------
def acanthus(R, C, width, z, lobes=4, fingers=3, lift=0., rib=1., base=.0, tip=1., eyes=1., spread=1., bulge=.3, sides=(-1, 1), shape=None):
    """An acanthus leaf along the line C. Every lobe is a hand of rounded fingers that run down to the midrib. A lobe leans, so its upper finger lies over the lobe above it, with a drilled eye where they part."""
    C = curve(C); T, Nn = frame(C); n = len(C); L = n * .2; q = R.like(); sh = shape or (lambda a: .66 + .44 * np.sin(PI * (a * .75 + .15)))
    def at(a, s):   # a along the leaf in pixels, s across
        i = np.clip(a / L * (n - 1), 0, n - 1).astype(int); return C[i] + Nn[i] * s[:, None] + T[i] * np.maximum(0, a - L)[:, None]
    def finger(st, mid, end, wd, zz, lf, tp=.62):
        tt = np.linspace(0, 1, 40)[:, None]; B = (1 - tt) ** 2 * st + 2 * tt * (1 - tt) * (2 * mid - (st + end) / 2) + tt ** 2 * end
        q.sweep(curve(at(B[:, 0], B[:, 1])), lambda t: wd * taper(tp, .62)(t * .86 + .14), lambda t: zz * (.34 + .66 * np.sin(PI * (.06 + t * .72))), FINGER, lift=lf)
    q.sweep(C, lambda t: width * .5 * np.minimum(1, t * 4 + .3) * (1 - t ** 3), z * .3, SOFT)
    gap = (L * .84 - base * L) / lobes; G = np.linspace(-1, 1, fingers) if fingers > 1 else [0.]
    for k in range(lobes)[::-1]:
        a = k / max(1, lobes - 1); ln = width * sh(a); a0 = base * L + gap * k; ph = mix(62, 34, a) * spread
        for sd in sides:
            for g in G[::-1]:
                an = np.radians(ph + g * 34); l2 = ln * (.74 - .2 * abs(g) - .06 * g); mid = A(a0 + gap * (.5 - .3 * g), ln * (.4 - .06 * g)); end = mid + l2 * A(np.cos(an), np.sin(an)); st = A(a0 - gap * .5 - gap * .1 * g, ln * .06); F = A(1, sd)
                finger(st * F, mid * F, end * F, ln * .3 / (fingers / 3) ** .8 * (1.05 - .2 * abs(g)), z, -z * .2 * g)
            if eyes and k < lobes - 1:
                e = at(np.array([a0 + gap * 1.0]), np.array([sd * ln * .5]))[0]; q.ball(e[0], e[1], max(.8, ln * .075) * eyes, -z, op='add', p=.6)
    if tip:
        for g in (-1, 1, -.5, .5, 0):
            an = np.radians(g * 40); l2 = width * .62 * tip * (1 - .2 * abs(g)); st = A(L * .66, width * .06 * g); end = A(L * .9 + l2 * np.cos(an), l2 * 1.15 * np.sin(an)); finger(st, (st + end) / 2 + A(0, width * .03 * g), end, width * .2, z, z * .16 * (1 - abs(g)))
    q.H[q.H > -50] += z * bulge
    if rib: q.sweep(C, lambda t: rib * width * mix(.12, .04, t), lambda t: z * mix(.5, .2, t), ROUND, lift=z * (.5 + bulge))
    return R.lay(q, lift)

def rosette(R, cx, cy, r, z, n=8, rings=2, lift=0., turn=0., eye=.24, notch=.1):
    for j in range(rings):
        rj = r * (1 - .36 * j / max(1, rings - 1) * (rings > 1) ); off = PI / n * (j % 2) + turn
        def f(X, Y):
            X, Y = X - cx, Y - cy; rr = np.hypot(X, Y); ph = ((np.arctan2(X, -Y) - off) * n / (2 * PI) + .5) % 1 * 2 - 1
            e = rj * (1 - .2 * np.abs(ph) ** 3 - notch * bump(ph, .22)); q = rr / e; a = np.abs(ph)
            edge = np.minimum((1 - q) * rj, (1 - a) * rr * PI / n)
            h = (.45 + .55 * np.sin(PI * np.clip(q * 1.05 - .15, 0, 1))) * (.72 + .28 * (a / .75) ** 2) * (1 - .3 * bump(ph, .13) * step(.95, .5, q))
            return np.where(edge > 0, lift + z * (.35 * j + h * np.minimum(1, edge / (rj * .1)) ** .6), np.nan)
        R.field(f)
    if eye:
        R.ball(cx, cy, r * eye, z * .55, lift=lift + z * (.35 * rings + .35))
        if r > 14:
            for i in range(9): c = A(cx, cy) + up(i * 40) * r * eye * .72; R.ball(*c, r * eye * .3, z * .25, lift=lift + z * (.35 * rings + .62))
            R.ball(cx, cy, r * eye * .36, z * .3, lift=lift + z * (.35 * rings + .85))
    return R

def laurel(R, p, deg, ln, w, z, lift=0., bend=0.):
    d = up(deg); s = up(deg + 90); return R.sweep(curve([p, p + d * ln * .5 + s * bend * ln * .5, p + d * ln]), lambda t: w * taper(.45, .8)(t * .94 + .06), z, VEIN, lift=lift)

def fruits(R, C, w, z, seed=1, lift=0., size=3.6, leaves=True):
    """A garland: a round body with leaves sticking out and fruit packed on it: apples with a dimple, pears, small bunches of grapes, a leaf now and then."""
    rnd = np.random.default_rng(seed); C = curve(C); T, Nn = frame(C); n = len(C); L = n * .2; wf = w if callable(w) else lambda t: 0 * t + w
    R.sweep(C, lambda t: wf(t) * .85, lambda t: wf(t) * .5 * z, ROUND, lift=lift)
    if leaves:
        for a in np.arange(size, L, size * 1.3):
            i = int(a / L * (n - 1)); W = float(wf(np.array([i / n]))[0])
            for sd in (-1, 1):
                d = T[i] * .8 * (1 if i < n / 2 else -1) + Nn[i] * sd; p = C[i] + Nn[i] * sd * W * .4
                laurel(R, p, np.degrees(np.arctan2(d[0], -d[1])) + rnd.uniform(-14, 14), W * .62 + size * 1.0, size * .62, size * .7 * z, lift=lift + W * .15 * z)
    a, j = size * .4, 0
    while a < L - size * .3:
        i = int(a / L * (n - 1)); W = float(wf(np.array([i / n]))[0]); m = max(1, int(round(W * 1.45 / size)))
        for u in ((np.arange(m) + .5) / m * 2 - 1) if m > 1 else (0.,):
            u = u * .7; o = rnd.uniform(-.5, .5, 2) * size * .3; p = C[i] + Nn[i] * (u * W) + o + T[i] * (size * .55 * ((j + int((u + 1) * 5)) % 2)); r = size * rnd.uniform(.8, 1.08); k = (j * 7 + int((u + 1) * 7)) % 7; h = lift + W * z * .5 * np.sqrt(1 - u * u)
            if k == 3:
                for v in range(7): g = p + up(v * 60) * r * .62 * (v > 0); R.ball(*g, r * .4, r * .5 * z, lift=h + r * z * (.3 + .25 * (v == 0)))
            elif k == 5: b = rnd.uniform(0, 360); R.ball(*(p + up(b) * r * .5), r * .55, r * .8 * z, lift=h); R.ball(*p, r * .85, r * .95 * z, lift=h)
            else: R.ball(*p, r, r * .95 * z, lift=h); R.ball(p[0] + r * .2, p[1] + r * .3, r * .2, -r * .3 * z, op='add') if k % 2 else None
        a += size * 1.75; j += 1
    return R

def ribbon(R, C, w, z, lift=0., waves=2., fork=True):
    C = curve(C); T, _ = frame(C)
    R.sweep(C, lambda t: w * (.62 + .38 * np.cos(2 * PI * waves * t) ** 2) * (.25 + .75 * step(0, .14, t)), lambda t: z * (.75 + .25 * np.sin(2 * PI * waves * t)), lambda u, t: FLAT(u, t) * (.62 + .38 * u * np.sin(2 * PI * waves * t + .8) - .22 * bump(u, .2)), lift=lift)
    if fork:
        e = C[-1] + T[-1] * w * .4; R.field(lambda X, Y: (lambda a, b: np.where((a > -w * 1.1) & (np.abs(b) < (a + w * 1.1) * .55), 0., np.nan))((X - e[0]) * T[-1][0] + (Y - e[1]) * T[-1][1], (Y - e[1]) * T[-1][0] - (X - e[0]) * T[-1][1]), 'set')
    return R

def volute(R, c, r, a0, turns, w, z, lift=0., eye=True, prof=SCOOP, lead=None):
    S_ = spiral(c, r, w * 1.1, a0, turns, .85); P = np.vstack([curve(np.vstack([lead, S_[:1], S_[8:9]]))[:-6], S_]) if lead is not None else S_
    P = curve(P); R.sweep(P, lambda t: w * mix(1, .6, t), lambda t: z * mix(1, 1.1, t), prof, lift=lift)
    if eye: R.ball(c[0], c[1], w * 1.25, z * .7, lift=lift + z * .55)
    return R

def lines(R, rows):
    """Horizontal mouldings: (y from, y to, height, 'flat' or 'roll')."""
    for a, b, z, kind in rows:
        R.field(lambda X, Y: np.where((Y > a) & (Y < b), z * np.sqrt(np.maximum(0, 1 - ((Y - (a + b) / 2) / (b - a) * 2) ** 2)) if kind == 'roll' else z * np.clip(np.minimum((Y - a) if a > 0 else 9, (b - Y) if b < R.h else 9) / .8, 0, 1), np.nan))
    return R

# --- strips: each function draws one repeat, w wide and h high ------------------------------------------------------------
def egg_dart(w, h):
    R = Relief(w, h, True); c = w / 2; lines(R, [(0, 4, 4, 'flat'), (h - 2.5, h, 2, 'flat')])
    def shell(X, Y, rx, ry): return np.hypot((X - c) / rx, np.where(Y > 17, (Y - 17) / ry, 0)) - 1
    R.field(lambda X, Y: (lambda e: np.where((e < 0) & (Y > 4), 7 * np.sqrt(np.maximum(0, 1 - ((e + .09) / .09) ** 2)) * (e > -.18) + 1.2 * (e <= -.18), np.nan))(shell(X, Y, w * .36, h - 20)))
    R.field(lambda X, Y: (lambda e: np.where((e < 0) & (Y > 4), 11 * np.sqrt(np.maximum(0, 1 - (e + 1) ** 2)) * step(3, 8, Y), np.nan))(np.hypot((X - c) / (w * .225), np.where(Y > 17, (Y - 17) / (h - 26.5), (Y - 17) / 20)) - 1))
    R.sweep([(0, 5), (0, h * .5), (0, h - 5)], lambda t: 1.7 + 2.6 * step(.35, .62, t) * step(1.02, .72, t), 6, RIDGE); R.sweep([(0, 4), (0, 13)], 3, 5, SOFT)
    for s in (-1, 1): R.sweep([(s * 1.5, h - 17), (s * 5.5, h - 21), (s * 6.5, h - 26)], lambda t: 1.6 * (1 - t * .6), 4, ROUND)
    return R

def anthemion(w, h):
    R = Relief(w, h, True); b = h - 13; lines(R, [(0, 2.5, 2.5, 'flat'), (h - 2.5, h, 2.5, 'flat')])
    for k in (4, 3, 2, 1, 0):   # palmette, the outer leaves curl down
        for s in ((-1, 1) if k else (1,)):
            a = k * 21; l = (h - 19) * (1 - .055 * k); d, e = up(s * a), up(s * (a + 10 + k * 13)); p = A(w / 4, b)
            R.sweep([p + d * 5, p + d * l * .6, p + d * l * .86 + e * l * .1], lambda t: 1.1 + 3.3 * np.sqrt(np.maximum(0, t)) * np.sqrt(np.clip((1.03 - t) * 6, 0, 1)), 5, SCOOP, lift=.25 * (4 - k))
    R.ball(w / 4, b, 6.5, 5, lift=2); R.ball(w / 4, b, 3, 2.5, lift=5.5)
    for k, a in ((3, 62), (2, 40), (1, 19), (0, 0)):   # lotus
        for s in ((-1, 1) if k else (1,)):
            l = (h - 17) * (1.02 - .09 * k); p = A(w * .75, b + 3); d, e = up(s * a * .75), up(s * (a * 1.45))
            R.sweep([p, p + d * l * .5, p + d * l * .5 + e * l * .5], lambda t: 5 * taper(.45, .8)(t * .95 + .05), 5.5, VEIN if k % 2 == 0 else RIDGE, lift=.5 * (3 - k))
    R.ball(w * .75, b + 5, 7, 5, ry=4.5, lift=2)
    for s in (-1, 1):   # the S-scrolls that join them
        x = w / 4 + s * 21; volute(R, (x, h - 10), 6.8, 90 if s > 0 else 90, -.95 * s, 1.9, 4.5, lead=[(w / 4 + s * 3, b + 6), (w / 4 + s * 10, h - 4.2)], lift=1.5)
        x = w * .75 - s * 20; volute(R, (x, h - 12.5), 5.2, -90, .9 * s * -1, 1.8, 4.5, lead=[(w * .75 - s * 5, b + 7), (w * .75 - s * 12, h - 13)], lift=1)
    return R

def raise_mask(M, bevel, z, wrap=True):
    M3 = np.tile(M, (1, 3)) if wrap else M; d = nd.distance_transform_edt(M3) / SS; d = d[:, M.shape[1]:2 * M.shape[1]] if wrap else d; return z * np.minimum(1, d / bevel)

def greek_key(w, h):
    R = Relief(w, h, True); c = w / 8; y0 = (h - 7 * c) / 2; M = np.zeros_like(R.H, bool)
    for x0, y_, x1, y1 in ((0, 6, 7, 6), (0, 0, 0, 6), (0, 0, 6, 0), (6, 0, 6, 4), (2, 4, 6, 4), (2, 2, 2, 4), (2, 2, 4, 2)): M |= (R.x > x0 * c) & (R.x < (x1 + 1) * c) & (R.y > y0 + y_ * c) & (R.y < y0 + (y1 + 1) * c)
    R.H = raise_mask(M, 1.1, 3.4); return lines(R, [(0, 2.6, 3.4, 'flat'), (h - 2.6, h, 3.4, 'flat')])

def rinceau(w, h):
    P, c, A_ = w / 2, h / 2, h / 2 - 7; R = Relief(w, h, True); lines(R, [(0, 1.6, 2, 'flat'), (h - 1.6, h, 2, 'flat')])
    for k, f in ((0, 1), (1, -1)):
        Y = lambda y: c + f * (y - c); xs = np.linspace(-P / 2, P / 2, 90); cx = P / 2 + k * P; m = lambda L: [(k * P + x, Y(y)) for x, y in L]
        sp = spiral((P / 2, c), A_, 8.5, -90, 1.22, .9); path = np.vstack([np.c_[xs, c - A_ * np.sin(PI * xs / P)][:-1], sp]); path = np.c_[path[:, 0] + k * P, Y(path[:, 1])]
        C = curve(path); T, _ = frame(C); ce = A(cx, c)
        for t0, side, ln, wd in ((.50, -1, 15, 5), (.62, 1, 12, 4.4), (.70, -1, 11, 4), (.78, 1, 9, 3.4)):   # leaflets peel off the scroll
            i = int(t0 * len(C)); o = (C[i] - ce) / np.hypot(*(C[i] - ce)) * side; R.sweep([C[i], C[i] + T[i] * ln * .5 + o * ln * .28, C[i] + T[i] * ln * .7 + o * ln * .62], lambda t: wd * taper(.5, .7)(t * .92 + .08), 4, VEIN, lift=.8)
        acanthus(R, m([(-8, c + 5), (-7, c - 9), (-14, 9), (-26, 8)]), 9, 4.5, 3, 3, lift=.8, eyes=.8); acanthus(R, m([(8, c - 5), (7, c + 9), (13, h - 10), (25, h - 9)]), 9, 4.5, 3, 3, lift=.8, eyes=.8)
        R.sweep(curve(path), lambda t: 2.9 - 1.0 * t, 4.6, REEDS, lift=1.6)
        R.sweep(m([(-9, c + 6), (0, c), (6, c - 5)]), lambda t: 3 + 2.6 * t, 5.4, REEDS, lift=1.8); rosette(R, cx, c, 10, 5, 6, 2, lift=1.4, eye=.3)
    return R

def guilloche(w, h):
    R = Relief(w, h, True); c, a = h / 2, h / 2 - 8.2; x = np.linspace(-w * .25, w * 1.25, 400); lines(R, [(0, 2.4, 3, 'flat'), (h - 2.4, h, 3, 'flat')])
    up_ = lambda s: np.c_[x, c - s * a * np.cos(PI * x / w)]
    lo = np.cos(2 * PI * (x / w - .5)); R.sweep(up_(-1), 5, 5, REEDS); z = np.where(lo > 0, lo * lo * (3 - 2 * lo), 1.5 * lo)[90:-90]; q = R.like(); q.sweep(up_(1)[90:-90], 5.3, 5, REEDS, lift=lambda t: 3.2 * np.interp(t, np.linspace(0, 1, len(z)), z)); R.lay(q)
    R.ball(0, c, 4.6, 4.5); R.ball(0, c, 2, 1.5, lift=4)
    for y in (6.2, h - 6.2): R.ball(w / 2, y, 2.4, 3)
    return R

def loops(w, h):
    R = Relief(w, h, True); lines(R, [(0, 3, 4, 'flat'), (h - 3, h, 4, 'flat')]); a = curve([(-w, h - 6.5), (-w, h * .66), (-w * .82, h * .4), (-w * .42, h * .19), (0, 8)]); b = np.c_[-a[:, 0], a[:, 1]]
    R.sweep(a, 3, 5, BAND, lift=.2); R.sweep(b, 3.1, 5, BAND, lift=lambda t: .2 + 3.4 * bump(t - .69, .17))
    R.sweep([(w / 2, h * .5), (w / 2, h * .66), (w / 2, h - 7)], lambda t: 5.6 * taper(.7, .5)(t * .93 + .07), 6, VEIN); R.ball(w / 2, h * .43, 2.4, 4); R.ball(0, 6, 3, 6); R.shape(box(0, h - 5, 5, 2.4, .8), 6, 1); return R.ball(0, h * .33, 2.3, 3.5)

def swags(w, h):
    R = Relief(w, h, True); lines(R, [(0, 2, 2.5, 'flat'), (h - 2, h, 2.5, 'flat')])
    for s in (-1, 1):
        ribbon(R, [(s * 4, 20), (s * 8, 34), (s * 3.5, 47), (s * 10, 61)], 4, 4.5, waves=1.2)
        ribbon(R, [(s * 5, 14), (s * 16, 7.5), (s * 28, 9), (s * 36, 17)], 3.2, 3.5, waves=1)
    fruits(R, [(9, 19), (w * .26, h * .53), (w / 2, h * .65), (w * .74, h * .53), (w - 9, 19)], lambda t: 3.6 + 7.6 * np.sin(PI * t) ** 1.2, .85, 11, size=4.9)
    return rosette(R, 0, 16, 13.5, 6.5, 7, 2, lift=1.5)

def gothic_arcade(w, h):
    R = Relief(w, h, True); c = w / 2; lines(R, [(0, 2.6, 5, 'flat'), (h - 3.2, h, 5, 'flat')]); s0 = 30; hw = w * .5 - 4.4; r = hw * 1.45; Q = lambda X, Y: (Y > 2.6) & (Y < h - 3.2)
    inside = lambda X, Y: np.maximum(np.hypot(X - c - hw + r, np.minimum(Y - s0, 0)), np.hypot(X - c + hw - r, np.minimum(Y - s0, 0))) - r
    def tre(X, Y): a = np.abs(X - c); return np.minimum(np.minimum(np.hypot(a, Y - s0 + 8) - 6.2, np.hypot(a - 6.2, Y - s0 - 1.5) - 5.6), np.where(Y > s0 + 2, a - hw + 4.2, 9))
    roll = lambda e, wd, z, b=0., m=None: R.field(lambda X, Y: (lambda d: np.where((np.abs(d) < wd) & Q(X, Y) & (m(X, Y) if m else True), b + z * np.sqrt(np.maximum(0, 1 - (d / wd) ** 2)), np.nan))(e(X, Y)))
    R.field(lambda X, Y: (lambda d, t: np.where(Q(X, Y) & (np.abs(X - c) <= c), np.where(d > 0, 4.2, np.where(t > 0, 1.6, 1.6 - 6.5 * np.minimum(1, -t / 1.6))), np.nan))(inside(X, Y), tre(X, Y)), 'set')
    roll(inside, 2.1, 4, 3.6); roll(tre, 1.3, 3, 1.4, lambda X, Y: inside(X, Y) < 0)
    R.sweep([(0, s0 + 2), (0, h - 4)], 2.9, 7.5, ROUND); R.shape(box(0, s0, 4.6, 2.8, .8), 9, 1.2); R.shape(box(0, h - 6, 4.4, 2.8, .5), 8.6, 1.2)
    return R.field(lambda X, Y: (lambda d: np.where(d < 0, 4.2 - 5 * np.minimum(1, -d / 1.4), np.nan))(np.min([np.hypot(X - v[0], Y - 11.5 - v[1]) for v in (up(k * 120) * 2.8 for k in range(3))], 0) - 2.7), 'set')

def leaf_dart(w, h):
    R = Relief(w, h, True); lines(R, [(0, 1.8, 3, 'flat')]); c = w / 2
    def heart(X, Y): X = np.abs(X - c); q = np.clip((Y - 2) / (h - 4), 0, 1); return X - (w * .40 * np.sqrt(np.clip(1 - q ** 2.1, 0, 1)) * (.86 + .14 * np.sin(q * 5)))
    R.field(lambda X, Y: (lambda d, a: np.where((d < 0) & (Y > 1.8), 5.5 * np.minimum(1, -d / 1.4) ** .6 * (.62 + .38 * np.abs(np.sin((Y * .55 - a * .42) * .9)) ** .7) + 1.2 * step(6, 0, a), np.nan))(heart(X, Y), np.abs(X - c)))
    R.sweep([(c, 2), (c, h - 1.5)], lambda t: 2 - 1.2 * t, 2.2, ROUND, lift=5); R.sweep([(0, 2), (0, h * .55), (0, h - .5)], lambda t: 1.4 + 1.5 * t, 5, RIDGE); return R

def bead_reel(w, h):
    R = Relief(w, h, True); c = h / 2; R.ball(w / 2, c, w * .31, 7.5, ry=h * .38)
    for x, r in ((-2.4, .33), (2.4, .33)): R.ball(x, c, 2.3, 6, ry=h * r)
    R.field(lambda X, Y: np.where(np.abs(Y - c) < 1.4, 2.5, np.nan)); return lines(R, [(0, 1.4, 2, 'flat'), (h - 1.4, h, 2, 'flat')])

def deco_fans(w, h):
    R = Relief(w, h, True); b = h - 4; lines(R, [(0, 2.4, 4, 'flat'), (h - 4, h, 4, 'flat')]); rx, r0 = w * .40, h - 13
    def chev(X, Y): v = (Y + np.abs(X) * 1.15 - 3) / 8.; return np.where((Y > 2.4) & (Y < b), .6 + 4.2 * np.minimum(1, (v % 1) * 1.25) * np.minimum(1, (1 - v % 1) * 7), np.nan)
    R.field(lambda X, Y: np.where((X >= -w / 2) & (X < w / 2), chev(X, Y), np.nan))
    e = lambda X, Y, q=0.: (np.hypot((X - w / 2) / (rx + q), (Y - b) / (r0 + q)) - 1) * r0
    R.field(lambda X, Y: np.where((e(X, Y, 4.5) < 0) & (Y < b), 4.5 * np.minimum(1, -e(X, Y, 4.5) / 1.) + .5, np.nan), 'set')
    def fan(X, Y):
        d = e(X, Y); q = 1 + d / r0; a = np.arctan2((X - w / 2) / rx, (b - Y) / r0); ph = ((a / PI * 9 + .5) % 1) * 2 - 1; return np.where((Y < b) & (d < -.02 * r0 * ph * ph), 5 + (1.6 + 3.2 * q) * np.sqrt(np.clip(1 - np.abs(ph) ** 2.2, 0, 1)) * np.minimum(1, -d / 1.6), np.nan)
    R.field(fan); R.field(lambda X, Y: (lambda r: np.where((r < 12) & (Y < b), 7.5 + 3.5 * np.sqrt(np.maximum(0, 1 - (r / 12) ** 2)) - 2.4 * (np.abs(r - 8) < 1), np.nan))(np.hypot(X - w / 2, Y - b))); return R

def deco_leaves(w, h):
    R = Relief(w, h, True); lines(R, [(0, 1.8, 3, 'flat'), (h - 1.8, h, 3, 'flat')]); b = h - 3
    for s in (-1, 1):
        volute(R, (w / 2 + s * 20, h * .42), 8.6, 90, -1.35 * s, 2, 4.4, lead=[(w / 2 + s * 1, b), (w / 2 + s * 10, b - 1)], prof=RIDGE)
        for k, (a, l) in enumerate(((58, 15), (32, 23), (0, 28))): R.sweep([A(w / 2, b), A(w / 2, b) + up(s * a * .7) * l * .55, A(w / 2, b) + up(s * a * .7) * l * .55 + up(s * a * 1.3) * l * .5], lambda t: 3.9 * taper(.55, .7)(t * .94 + .06), 5.5, RIDGE, lift=.7 * k)
        R.sweep([(w / 2 + s * (w / 2), b), (w / 2 + s * (w / 2 - 3.5), h * .6), (w / 2 + s * (w / 2 - 1), 5)], lambda t: 2.6 * taper(.5, .7)(t * .9 + .1), 4.5, RIDGE)
    return R

def rope(w, h):
    R = Relief(w, h, True); c = h / 2
    def f(X, Y):
        v = (Y - c) / (c - .3); a = np.arcsin(np.clip(v, -1, 1)); ph = ((X / w - a / PI * 1.0) % 1) * 2 - 1; return np.where(np.abs(v) < 1, 5 * np.sqrt(np.maximum(0, 1 - v * v)) * .7 + 3.2 * np.sqrt(1 - np.abs(ph) ** 2.2) * (1 - .5 * v * v), np.nan)
    return R.field(f, 'set')

def letters(w, h):
    """V-cut capitals. The thin strokes are widened a little, as a chisel would."""
    R = Relief(w, h); q = 4; k = SS * q; cap = 27.; f = ImageFont.truetype(FONT, 1000); size = cap / ((f.getbbox('H')[3] - f.getbbox('H')[1]) / 1000); f = ImageFont.truetype(FONT, round(size * k)); x = 0.; at = {}
    im = Image.new('L', (R.n * q, R.m * q)); d = ImageDraw.Draw(im); base = cap + 1.6   # high in the row, for the tail of the Q
    bb = {c: f.getbbox(c, anchor='ls') for c in CHARS}; free = w - sum(b[2] - b[0] for b in bb.values()) / k; gap = free / len(CHARS)
    for c in CHARS: b = bb[c]; at[c] = [round(x), round((b[2] - b[0]) / k + gap)]; d.text((at[c][0] * k + (at[c][1] * k - b[2] + b[0]) / 2 - b[0], base * k), c, font=f, fill=255, anchor='ls'); x += (b[2] - b[0]) / k + gap
    D = nd.distance_transform_edt(nd.distance_transform_edt(np.asarray(im) < 128) < .38 * k) / k; R.H = -1.55 * D.reshape(R.m, q, R.n, q).mean((1, 3)); R.at = at; return R
CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789&.,'-"

# --- panels -------------------------------------------------------------------------------------------------------------
def rim(R, w=3., z=4., inset=0., roll=False):
    f = box(R.w / 2, R.h / 2, R.w / 2 - inset, R.h / 2 - inset)
    return R.field(lambda X, Y: (lambda d: np.where((d < 0) & (d > -w), z * (np.sqrt(np.maximum(0, 1 - ((d + w / 2) / w * 2) ** 2)) if roll else np.minimum(1, np.where(inset > 0, np.minimum(-d, d + w), d + w) / .9)), np.nan))(f(X, Y)))

def shell(R, cx, cy, r, z, n=9, span=100, lift=0.):
    for k in range(n)[::1]:
        a = (k / (n - 1) * 2 - 1) * span; wd = r * np.radians(span) / (n - 1) * .97; q = r * (1 - .1 * abs(a) / span) - wd; R.sweep([A(cx, cy) + up(a) * r * .08, A(cx, cy) + up(a) * q * .5, A(cx, cy) + up(a) * q], lambda t: .5 + (wd - .5) * t, lambda t: z * (.4 + .6 * t), ROUND, lift=lift)
    return R

def cartouche(w, h):
    R = Relief(w, h); c = w / 2; my = 114; rx, ry = 25, 39; a = np.linspace(0, 2 * PI, 60)[:-1]; ov = lambda q: np.c_[c + (rx + q) * np.sin(a), my - (ry + q) * np.cos(a)]
    for s in (-1, 1):   # ribbons, garlands and leaves behind the frame
        X = lambda x: c + s * x
        ribbon(R, [(X(40), 160), (X(50), 174), (X(43), 187), (X(53), 201)], 4.2, 4.5, waves=1.2); ribbon(R, [(X(30), 38), (X(46), 32), (X(44), 18), (X(56), 9)], 4.2, 4.5, waves=1.2)
        fruits(R, [(X(36), 48), (X(47), 74), (X(49.5), 106), (X(47), 138), (X(40), 162)], lambda t: 3.2 + 3.4 * np.sin(PI * np.minimum(1, t * 1.1)), .9, 4, size=4.6)
        acanthus(R, [(X(10), 172), (X(22), 184), (X(33), 188), (X(43), 198)], 10, 6, 3, 3, lift=1)
    R.shape(disc(c, my, rx + 17, ry + 18), 5.5, 3.); R.sweep(curve(ov(16), closed=True), 2.6, 8.5); R.sweep(curve(ov(1.5), closed=True), 3, 10.5)
    for i in range(40): t = i / 40 * 2 * PI; R.ball(c + (rx + 8.6) * np.sin(t), my - (ry + 8.6) * np.cos(t), 3, 5, lift=5)
    R.field(lambda X, Y: (lambda e: np.where(e < 1, 4 + 8 * np.sqrt(np.maximum(0, 1 - e * .92)), np.nan))(((X - c) / (rx - 1.8)) ** 2 + ((Y - my) / (ry - 1.8)) ** 2), 'set')
    for s in (-1, 1):   # the big strapwork scrolls
        X = lambda x: c + s * x
        volute(R, (X(33), 54), 12.5, 90, -1.45 * s, 5, 10.5, lift=3, lead=[(X(3), 60), (X(18), 67)]); volute(R, (X(29), 172), 12, -90, 1.45 * s, 5, 10.5, lift=3, lead=[(X(3), 168), (X(16), 160)])
        volute(R, (X(44), 101), 7.5, 0 if s > 0 else 180, 1.2 * s, 3.4, 9.5, lift=2.5, lead=[(X(40), 124)]); volute(R, (X(44), 128), 7.5, 0 if s > 0 else 180, -1.2 * s, 3.4, 9.5, lift=2.5, lead=[(X(40), 105)])
    shell(R, c, 60, 37, 9, 7, 66, lift=4); R.ball(c, 60, 11, 8, ry=7, lift=6); rosette(R, c, 59, 7, 4, 6, 1, lift=12)
    acanthus(R, [(c, 156), (c, 176), (c, 197)], 13.5, 8, 3, 3, lift=6)
    R.shape(box(c, 226, 48, 21), 5, 1.8); R.shape(box(c, 226, 43.5, 16.5), 1., 1.6, op='set'); R.H = np.where((np.abs(R.x - c) < 43.5) & (np.abs(R.y - 226) < 16.5), np.minimum(R.H, 1), R.H)
    rosette(R, c, 226, 15.5, 7, 7, 2, lift=1)
    for s in (-1, 1): acanthus(R, [(c + s * 13, 226), (c + s * 26, 225.5), (c + s * 38, 226)], 11, 5.5, 2, 3, lift=1)
    return R

def rosette_panel(w, h):
    R = Relief(w, h); c = w / 2; a = np.linspace(0, 2 * PI, 40)[:-1]; R.sweep(curve(np.c_[c + 57 * np.cos(a), c + 57 * np.sin(a)], closed=True), 3.2, 5.5)
    for i in range(8): laurel(R, A(c, c) + up(i * 45 + 22.5) * 24, i * 45 + 22.5, 28, 7.5, 6)
    for i in range(8): acanthus(R, [A(c, c) + up(i * 45) * r for r in (14, 28, 46)], 14.5, 8, 2, 3, lift=2.5, base=.22, eyes=1.2)
    return rosette(R, c, c, 23, 9, 6, 2, lift=7, eye=.27)

def wreath(w, h):
    R = Relief(w, h); c, cy, r = w / 2, h / 2 - 5, 40.5
    for s in (-1, 1):
        ribbon(R, [(c + s * 4, cy + r + 4), (c + s * 16, cy + r + 10), (c + s * 30, cy + r + 5), (c + s * 42, cy + r + 13), (c + s * 57, cy + r + 8)], 5, 5.5, waves=1.7); a = np.radians(np.linspace(4, 176, 40))
        R.sweep(np.c_[c + s * r * np.sin(a), cy + r * np.cos(a)], 4, 4)
        for i in range(11)[::-1]:
            t = np.radians(12 + i * 15.6); p = A(c + s * r * np.sin(t), cy + r * np.cos(t)); d = np.degrees(np.arctan2(s * np.cos(t), np.sin(t)))
            for o in (-44, 44, 0): laurel(R, p + up(d + o) * 1, d + o * .9, 21 - i * .35, 5.4, 6, lift=2.5 + (o == 0) * 2.4, bend=-.004 * o)
            for o in (-1, 1): R.ball(*(p + up(d + 90 * o) * 9 + up(d) * 13), 2.6, 4, lift=1.5)
        ribbon(R, [(c, cy + r + 1), (c + s * 13, cy + r - 9), (c + s * 23, cy + r - 2), (c + s * 14, cy + r + 7), (c, cy + r + 2)], 4.2, 6, lift=9, waves=1, fork=False)
    R.ball(c, cy + r + 1, 6, 7, ry=6.5, lift=10); return R

def lion(w, h):
    R = Relief(w, h); c, cy = w / 2, 57
    for ring, (n, r0, r1, wd, z, li) in enumerate(((19, 30, 57, 6.6, 7, 0), (17, 24, 49, 6.2, 7, 4), (15, 18, 40, 5.4, 6.5, 8))):
        for i in range(n):
            a = (i + .5 * (ring % 2)) / n * 360 + 180 / n; s = 1 if a < 180 else -1; k = 1 - .06 * np.cos(np.radians(a)); o = A(c, cy + 2)
            R.sweep([o + up(a) * r0, o + up(a + s * 5) * mix(r0, r1, .4) * k, o + up(a + s * 2) * mix(r0, r1, .75) * k, o + up(a - s * 9) * r1 * k], lambda t: wd * taper(.45, .8)(t * .93 + .07), lambda t: z * (.7 + .3 * np.sin(PI * t)), lambda u, t: ROUND(u, t) * .7 + .3 * np.abs(np.cos(PI * 1.5 * u)) * (np.abs(u) < 1), lift=li)
    for i in range(7): x = (i - 3) * 4; R.sweep([(c + x * .8, cy + 38), (c + x * 1.25, cy + 47), (c + x * .85, cy + 60 - abs(x) * .5)], lambda t: 3.4 * taper(.4, .8)(t * .92 + .08), 7, lift=9)
    for s in (-1, 1): R.ball(c + s * 23.5, cy - 23, 8.5, 13, ry=9, lift=9, rot=s * 30); R.ball(c + s * 24, cy - 22, 5, -10, ry=6, op='add', rot=s * 30)
    q = R.like(); X, Y = R.x - c, R.y - cy; ax = np.abs(X); g = lambda x, y, a, b: np.exp(-((ax - x) / a) ** 2 - ((Y - y) / b) ** 2)
    hw = nd.gaussian_filter1d(np.interp(Y, [-32, -30, -24, -12, 0, 12, 22, 29, 31], [0, 11, 19.5, 24, 24.5, 22.5, 18, 11, 0]), 4, axis=0); u = np.clip(ax / np.maximum(hw, .1), 0, 1); f = 8 + 15 * (1 - u ** 2.6) ** .55 * nd.gaussian_filter1d(np.interp(Y, [-32, -20, -8, 20, 31], [.45, .85, 1, .9, .5]), 4, axis=0)
    f += 5 * np.exp(-((Y + 13 - ax * .10 + np.maximum(0, ax - 12) * -.5) / 3.6) ** 2) * step(23, 14, ax) * step(1, 5, ax) + 3 * g(6, -22, 4.5, 6) - 3.5 * g(0, -20, 2.4, 9) - 7 * g(11.5, -6, 6.5, 3.8)   # brows and frown
    f += 6.5 * np.maximum(0, 1 - (ax / (7.5 + .12 * np.maximum(0, Y))) ** 2.2) * step(-15, -5, Y) * step(15, 9, Y) + 3 * g(18, 5, 5, 6) - 3 * g(14.5, 9, 2.6, 6) + .9 * np.sin(ax * 1.5 + Y * .5) * step(15, 19, ax) * step(-4, 4, Y)   # nose, cheekbones, fur
    q.H = np.where(ax < hw, f, -99); mouth = (X / 13.5) ** 2 + ((Y - 26 + ax * .22) / 8) ** 2 < 1; q.H[mouth] = 0
    for s in (-1, 1):
        q.field(lambda X_, Y_: (lambda x, y: np.where((x / 5.4) ** 2 + (y / 3.0) ** 2 < 1, 16.5 + 5 * np.sqrt(np.maximum(0, 1 - (x / 5.6) ** 2 - (y / 3.4) ** 2)), np.nan))(s * (X_ - c) - 11.5, Y_ - cy + 5.8 + (s * (X_ - c) - 11.5) * .22)); q.ball(c + s * 11, cy - 6, 1.5, -3, op='add')
        q.sweep([(c + s * 5, cy - 3.6), (c + s * 8, cy - 8.4), (c + s * 13, cy - 10), (c + s * 18.4, cy - 7)], 1.7, 3.6, lift=20); q.sweep([(c + s * 6, cy - 3.2), (c + s * 11, cy - 2.6), (c + s * 17, cy - 6)], 1., 1.8, lift=18.5)
        q.ball(c + s * 8.2, cy + 16.5, 11, 13, ry=9.5, lift=17); q.sweep([(c + s * 8, cy + 22.5), (c + s * 8.1, cy + 29)], lambda t: 2.1 * (1.08 - t), 8, lift=11)
        for i in range(4): q.sweep([(c + s * (5 + i * .8), cy + 12.5 + i * 2.7), (c + s * 11, cy + 14 + i * 2.8), (c + s * 17, cy + 13.4 + i * 3.4)], .8, -1.8, op='add')
    q.field(lambda X_, Y_: (lambda x, y: np.where((y > -4.5) & (y < 5) & (x < 9 - np.maximum(0, y) * 1.4), 27 + 5 * np.minimum(1, np.minimum(9 - np.maximum(0, y) * 1.4 - x, y + 4.5) / 3), np.nan))(np.abs(X_ - c), Y_ - cy - 9))
    for s in (-1, 1): q.ball(c + s * 4.6, cy + 10.6, 2.3, -7, ry=1.7, op='add')
    q.sweep([(c, cy + 13), (c, cy + 23)], 1.1, -5, op='add'); q.sweep([(c - 11, cy + 30), (c - 6, cy + 35), (c, cy + 36), (c + 6, cy + 35), (c + 11, cy + 30)], lambda t: 1.6 + 3 * np.sin(PI * t), lambda t: 5 + 5 * np.sin(PI * t), lift=6)
    for x in range(-2, 3): q.ball(c + x * 2.7, cy + 31.4, 1.2, 4, lift=8)
    for x, l in ((-17, 5), (17, 5), (-11, 9), (11, 8), (-5, 12), (6, 13), (0, 17)): q.sweep([(c + x * .55, cy - 35), (c + x * 1.15 + 1, cy - 31 + l * .5), (c + x * 1.3 - 1, cy - 31 + l)], lambda t: 3.8 * taper(.4, .8)(t * .92 + .08), 6, lambda u, t: ROUND(u, t) * .7 + .3 * np.abs(np.cos(PI * 1.5 * u)) * (np.abs(u) < 1), lift=17 - abs(x) * .25)
    q.H[mouth & (q.H == 0)] = -2; R.H[q.H > -50] = -3; return R.lay(q)

def mask(w, h):
    R = Relief(w, h); c, cy = w / 2, 60; shell(R, c, 74, 66, 7, 13, 112)
    for s in (-1, 1):
        volute(R, (c + s * 42, 106), 10, -90, 1.4 * s, 4, 8, lift=2, lead=[(c + s * 4, 117), (c + s * 22, 104)])
        acanthus(R, [(c + s * 4, 104), (c + s * 14, 112), (c + s * 27, 117)], 8, 5, 2, 3, lift=1)
        th = np.linspace(.04, 2.15, 120)
        for k in range(5)[::-1]:   # waves of hair from the parting to the jaw
            d = 1.5 + 3.5 * k + 1.8 * np.sin(th * 8.5 + k * .55) * step(0, .5, th); R.sweep(np.c_[c + s * (20.5 + d) * np.sin(th), cy - 3 - (27.5 + d) * np.cos(th)], lambda t: 3.1 * (1 - .35 * t), 5.5, SOFT, lift=lambda t: 13 - 1.9 * k - 4 * t)
        R.ball(c + s * 21, cy + 24, 6, 8, lift=3); R.ball(c + s * 21, cy + 24, 3, 3, lift=9)
    X, Y = R.x - c, R.y - cy; ax = np.abs(X); g = lambda x, y, a, b: np.exp(-((ax - x) / a) ** 2 - ((Y - y) / b) ** 2)
    hw = np.interp(Y, [-31, -29, -24, -14, -4, 4, 12, 18, 23, 27, 29, 30.5], [0, 8, 15.5, 20.3, 21.4, 20.8, 18.4, 15, 11, 6.8, 3.8, 0]); hw = nd.gaussian_filter1d(hw, 4, axis=0); v = np.interp(Y, [-31, -22, -11, 0, 10, 20, 26, 31], [.45, .78, .97, 1, 1, .95, .82, .3]); u = np.clip(ax / np.maximum(hw, .1), 0, 1)
    f = 4 + 18 * nd.gaussian_filter1d(v, 4, axis=0) * (1 - u ** 2.4) ** .55
    brow = np.interp(ax, [0, 3, 10, 17], [-5.5, -7, -10, -6.5]); f += 2.4 * np.exp(-((Y - brow) / 2.3) ** 2) * step(20, 14, ax) - 5 * g(9.2, -3.2, 6, 3.6) + 1.8 * g(12, 7, 6, 5.5) - 1.5 * g(10, 15, 3.5, 5) + 3 * g(0, 26, 6, 3.8) - 2.4 * g(0, 22.2, 7, 1.9)
    wn = 2.3 + 1.9 * step(-7, 8, Y); f += (1.5 + 7.5 * step(-9, 7.5, Y)) * np.maximum(0, 1 - (ax / wn) ** 1.7) * step(-13, -7, Y) * step(11, 9.2, Y) + 3.6 * np.sqrt(np.maximum(0, 1 - ((ax - 3.9) / 2.3) ** 2 - ((Y - 7.6) / 2.6) ** 2)) + 1.2 * g(1.6, 13, 1, 2.2)
    R.H = np.where((hw > .5) & (ax < hw), np.maximum(f, 4), R.H)
    lens = lambda e, a, b, lf, z, y0, bend: R.field(lambda X_, Y_: (lambda x, y: np.where((x / a) ** 2 + (y / b) ** 2 < 1, lf + z * np.sqrt(np.maximum(0, 1 - (x / a) ** 2 - (y / b) ** 2)), np.nan))(X_ - c - e, Y_ - cy - y0 - bend * (X_ - c - e) ** 2))
    for s in (-1, 1):
        lens(s * 9, 5.4, 2.9, 15.6, 3.6, -3, 0); R.sweep([(c + s * 3.2, cy - 2), (c + s * 6, cy - 5.3), (c + s * 10, cy - 6.2), (c + s * 15.6, cy - 2.4)], 1.15, 2, lift=18); R.sweep([(c + s * 4, cy - 1.8), (c + s * 9, cy - .1), (c + s * 14.6, cy - 2.2)], .85, 1.4, lift=17.4); R.ball(c + s * 8.8, cy - 3.2, 1.25, -2.4, op='add')
    for s in (-1, 1): lens(s * 3, 4.6, 1.7, 20.6, 3.2, 15.4, .02)
    lens(0, 5.6, 2.2, 21, 3.6, 19, -.015); R.sweep([(c - 7.6, cy + 16.9), (c - 2.5, cy + 16.6), (c, cy + 17.2), (c + 2.5, cy + 16.6), (c + 7.6, cy + 16.9)], .85, -4, op='add')
    for k in range(-3, 4): R.ball(c + k * 4.6, cy - 38 + .10 * k * k * 1.6, 2.4, 4, lift=11)
    return R

def capital(w, h):
    p = 31.5; R = Relief(2 * p, h, True)   # two leaves, repeated four times
    def leaf(x, y0, y1, W, z, lift, L, base):   # a broad blade, the lobes on it, and the tip that falls forward
        R.sweep([(x, y0), (x, (y0 + y1) / 2), (x, y1 + 2)], lambda t: W * (.78 + .16 * step(0, .7, t)), z * .8, lambda u, t: (1 - np.abs(u) ** 5) ** .6 * (.7 + .3 * u * u), lift=lift)
        acanthus(R, [(x, y0), (x, (y0 + y1) / 2), (x, y1 - 3)], W, z * .8, L, 3, lift=lift + z * .3, tip=0, base=base, rib=1.25, eyes=1.35, spread=.95, bulge=.2, shape=lambda a: 1.03 - .06 * a)
        R.ball(x, y1 - .5, W * .98, z * .75, ry=5.6, lift=lift + z * .8)
        for k in (-2, 2, -1, 1, 0): R.sweep([(x + k * W * .2, y1 - 5 + abs(k) * 1.4), (x + k * W * .35, y1 - 1.5), (x + k * W * .42, y1 + 10 - 2.4 * abs(k))], lambda t: W * .24 * taper(.6, .45)(t * .7 + .3), lambda t: z * (.45 + .6 * np.sin(PI * (.1 + .66 * t))), FINGER, lift=lift + z * .95 + z * .12 * (2 - abs(k)))
    for i in range(2):
        R.sweep([(i * p, 78), (i * p, 40), (i * p, 3)], lambda t: 9.4 * taper(.62, .6)(t * .86 + .14), 5, lambda u, t: VEIN(u, t) * (.8 + .2 * u * u)); R.sweep([(i * p, 78), (i * p, 6)], lambda t: 1.6 - t, 2.5, lift=3.5); leaf((i + .5) * p, h, 15, 12.8, 8, 1, 5, .36)
    for i in range(2): leaf(i * p, h + 1, 64, 13.6, 9, 8, 3, 0)
    lines(R, [(h - 3, h, 10, 'flat')]); q = Relief(w, h, True); q.H = np.tile(R.H, (1, 4)); return q

def curl(R, x, y, r, z, lift):
    """The tip of a leaf that falls forward: the last lobe rolls over the top and hangs down."""
    R.ball(x, y - r * .25, r * .95, z * .8, ry=r * .62, lift=lift)
    for k in (-2, 2, -1, 1, 0): R.sweep([(x + k * r * .2, y - r * .7 + abs(k) * r * .1), (x + k * r * .36, y - r * .3), (x + k * r * .46, y + r * (.72 - .2 * abs(k)))], lambda t: r * .27 * taper(.55, .5)(t * .72 + .28), lambda t: z * (.35 + .65 * np.sin(PI * (.1 + .7 * t))), FINGER, lift=lift + z * .16 * (2 - abs(k)))
    return R

def foliage(w, h):
    R = Relief(w, h); c, b = w / 2, h - 8; rim(R, 3, 4.5)
    for s in (-1, 1):
        X = lambda x: c + s * x; ce = A(X(58), 60); sp = spiral(ce, 43, 12, 90, -1.55 * s, .95); C = curve(np.vstack([curve([(X(5), b - 3), (X(26), b - 3), sp[0], sp[12]])[:-8], sp[8:]])); T, _ = frame(C); n = len(C)
        ang = lambda deg: ce + (43 - 31 * (90 - deg) / 558) * A(s * np.cos(np.radians(deg)), np.sin(np.radians(deg)))   # a point of the scroll
        for a0, tip_, ln in ((62, (117, 113), .9), (24, (118, 66), 1), (-22, (116, 14), 1), (-72, (30, 9), 1), (-140, (12, 40), .8)):
            p, e = ang(a0), A(X(tip_[0]), tip_[1]); t = (ang(a0 - 6) - p); t /= np.hypot(*t); l = np.hypot(*(e - p)); acanthus(R, [p, p + t * l * .5 + (e - p) * .1, e], 9.5 * ln, 5.5, 3, 3, lift=.4, tip=.8)
        for i, sd, ln in ((.50, 1, 18), (.58, -1, 11), (.66, 1, 15), (.76, 1, 12)):
            j = int(i * n); o = (C[j] - ce) / np.hypot(*(C[j] - ce)) * -sd; acanthus(R, [C[j], C[j] + T[j] * ln * .5 + o * ln * .2, C[j] + T[j] * ln * .8 + o * ln * .6], ln * .33, 4.5, 2, 3, lift=.6, eyes=0)
        R.sweep(C, lambda t: 3.9 - 1.6 * t, 6, REEDS, lift=1.8); rosette(R, *ce, 14, 7, 7, 2, lift=2); R.ball(*ang(66), 5, 6.5, lift=2.5)
    for k in (2, 1, 0):
        for s in ((-1, 1) if k else (1,)): p = A(c, b - 30); R.sweep([p, p + up(s * k * 9) * 40, p + up(s * k * 9) * 52 + up(s * k * 40) * (24 - 6 * k)], lambda t: 1.5 + 5.6 * np.sqrt(np.maximum(0, t)) * np.sqrt(np.clip((1.02 - t) * 6, 0, 1)), 7, SCOOP, lift=2 + .5 * (3 - k))
    acanthus(R, [(c, b + 2), (c, b - 22), (c, b - 50)], 17, 9, 4, 3, lift=5); return R

def quatrefoil(w, h):
    R = Relief(w, h); c = w / 2; rim(R, 5, 7); rim(R, 3.2, 4.5, 6, True); q4 = lambda X, Y, r=20.5, o=20.5: np.minimum(np.hypot(np.abs(X - c) - o, Y - c), np.hypot(X - c, np.abs(Y - c) - o)) - r
    quad = lambda X, Y: np.minimum(q4(X, Y), np.maximum(np.abs(X - c), np.abs(Y - c)) - 14)
    R.field(lambda X, Y: np.where(np.maximum(np.abs(X - c), np.abs(Y - c)) < c - 9, np.where(quad(X, Y) > 0, 5.5, -4.), np.nan), 'set')
    R.field(lambda X, Y: (lambda d: np.where(np.abs(d - 1) < 2.8, 5 + 5 * np.sqrt(np.maximum(0, 1 - ((d - 1) / 2.8) ** 2)), np.nan))(quad(X, Y))); R.field(lambda X, Y: (lambda d: np.where(np.abs(d + 4) < 1.6, 4.5 * np.sqrt(np.maximum(0, 1 - ((d + 4) / 1.6) ** 2)) - 1, np.nan))(quad(X, Y)))
    for i in range(4):   # sunk trefoils in the corners, leaves in the lobes
        o = 45 + i * 90; p = A(c, c) + up(o) * 60; t3 = lambda X, Y: np.min([np.hypot(X - p[0] - v[0], Y - p[1] - v[1]) - q for v, q in ((up(o) * 6.4, 5.4), (up(o + 118) * 6.4, 5.4), (up(o - 118) * 6.4, 5.4), (up(0) * 0, 4))], 0)
        R.field(lambda X, Y: (lambda d: np.where(d < 0, 5.5 - 8 * np.minimum(1, -d / 1.5), np.nan))(t3(X, Y)), 'set'); R.field(lambda X, Y: (lambda d: np.where(np.abs(d - .6) < 1.4, 5.5 + 2.4 * np.sqrt(np.maximum(0, 1 - ((d - .6) / 1.4) ** 2)), np.nan))(t3(X, Y)))
        acanthus(R, [A(c, c) + up(i * 90) * r for r in (6, 18, 31)], 13, 7, 3, 3, lift=-4)
    return rosette(R, c, c, 12.5, 7, 6, 2, lift=0)

def tracery(w, h):
    R = Relief(w, h); c, s0, hw = w / 2, 92., w / 2 - 9; r = hw * 1.55; low = h - 8
    arch = lambda X, Y, cx, hw, s0, r: np.maximum(np.where(Y < s0, np.maximum(np.hypot(X - cx - hw + r, Y - s0), np.hypot(X - cx + hw - r, Y - s0)) - r, np.abs(X - cx) - hw), Y - low)
    big = arch(R.x, R.y, c, hw, s0, r); lx = np.abs(R.x - c) - hw / 2 - .8; hl = hw / 2 - 1.5; sl = 144.; lan = arch(lx, R.y, 0, hl, sl, hl * 1.7); ry = 70.; rose = np.hypot(R.x - c, R.y - ry) - 38.5
    ph = np.arctan2(R.x - c, ry - R.y); k = np.round(ph / (PI / 4)) * PI / 4; q = np.hypot(np.abs(R.x - c) - 5, np.abs(R.y - ry) - 5) - 6.2; foil = np.minimum(np.hypot(R.x - c - 25.4 * np.sin(k), R.y - ry + 25.4 * np.cos(k)) - 8.6, q)
    x2 = np.abs(lx); tre = np.min([np.hypot(x2, R.y - sl + 14.5) - 9.4, np.hypot(x2 - 9.2, R.y - sl) - 9.2, np.where((R.y > sl), x2 - hl + 3.4, 9), np.hypot(x2, R.y - sl + 1) - 6], 0)   # the light under a trefoil head
    side = np.maximum(big + 7.5, np.maximum(-rose + 5, -lan + 4.5)); side = np.where(np.abs(R.x - c) > 15, side, 9); mid = np.where((R.y > 104) & (np.abs(R.x - c) < 14), np.maximum(-rose + 5, -lan + 4.5), 9)
    hole = (np.maximum(rose + 3, foil) < 0) | (np.maximum(lan + 2.4, tre) < 0) | (side < 0) | (mid < 0); d = nd.distance_transform_edt(~hole) / SS
    R.H = np.where(big > 0, 3., np.minimum(1, d / 2.2) ** .7 * 5 + 1.); roll = lambda e, wd, z, b=0.: R.field(lambda X, Y: np.where((np.abs(e) < wd) & (big < 3.8) & ~hole, b + z * np.sqrt(np.maximum(0, 1 - (e / wd) ** 2)), np.nan))
    roll(big + .5, 4, 9, 3); R.field(lambda X, Y: np.where((big > 6) & (big < 8.4), 3 + 3.2 * np.sqrt(np.maximum(0, 1 - ((big - 7.2) / 1.2) ** 2)), np.nan)); roll(lan, 2.4, 6.5, 4.); roll(rose, 2.6, 6.5, 4)
    R.sweep([(c, 146), (c, low)], 3.4, 8.5, lift=4); R.shape(box(c, 146, 5.6, 3, 1), 13.5, 1.4); R.field(lambda X, Y: np.where(Y > low, 6 + 5 * np.minimum(1, (Y - low) / 3), np.nan)); hole &= R.H < 6.2
    for s in (-1, 1):   # sunk trefoils in the wall beside the arch
        p = A(c + s * 48, 18); t3 = lambda X, Y: np.min([np.hypot(X - p[0] - v[0], Y - p[1] - v[1]) - q for v, q in ((up(0) * 5.6, 4.8), (up(118) * 5.6, 4.8), (up(-118) * 5.6, 4.8), (up(0) * 0, 3.6))], 0); R.field(lambda X, Y: (lambda d: np.where(d < 0, 3 - 7 * np.minimum(1, -d / 1.5), np.nan))(t3(X, Y)), 'set')
    rim(R, 2.5, 6); R.hole = hole; return R

def deco_panel(w, h):
    R = Relief(w, h); c = w / 2; zig = lambda y, p, a: a * (np.abs(((y / p) % 1) * 2 - 1) * 2 - 1)
    R.field(lambda X, Y: (lambda x, v: np.where(x < 21, 2 + 7 * np.abs((v / 13) % 1) ** 1.1 * np.minimum(1, (21 - x) / 1.2), np.nan))(np.abs(X - c), Y + np.abs(X - c) * 1.05 + 5)); R.sweep([(c, -4), (c, h + 4)], 3.2, 12, RIDGE)
    for s in (-1, 1):
        for i, x in enumerate((56, 51.2, 46.4)): R.sweep([(c + s * x, -4), (c + s * x, h + 4)], 2.1, 4 + i, RIDGE)
        ys = np.linspace(-4, h + 4, 400)
        for o, z in ((0, 8), (6.4, 6)): R.sweep(np.c_[c + s * (35 - o + zig(ys, 38, 4.5)), ys], 3.2, z, RIDGE)
    R.H[box(c, c, c - 4, c - 4)(R.x, R.y) > 0] = 0; return rim(R, 3, 7)

def trophy(w, h):
    R = Relief(w, h); c, cy = w / 2, 92
    for s in (-1, 1):
        ribbon(R, [(c + s * 8, 26), (c + s * 26, 16), (c + s * 40, 28), (c + s * 54, 18)], 4.2, 4.5, waves=1.6); ribbon(R, [(c + s * 30, 130), (c + s * 46, 142), (c + s * 38, 158), (c + s * 52, 174)], 4.2, 4.5, waves=1.6)
        for i in range(8):   # palm and laurel behind the shield
            p = A(c + s * (22 + 26 * np.sin(i / 7 * PI * .9)), 142 - i * 13); d = s * (30 - i * 9)
            for o in (-42, 0, 42): laurel(R, p, d + o, 17, 4.6, 4.4, lift=.6 + (o == 0) * 1.4)
    d = up(32)   # torch and sword, crossed
    a, b = A(c, cy) - d * 88, A(c, cy) + d * 60; R.sweep([a, b], lambda t: 2.6 + 3.6 * step(.55, 1, t), 6.5, REEDS, lift=3)
    for q, wd in ((.72, 6), (.8, 7.2), (.99, 9)): e = mix(a, b, q); R.sweep([e - d * 1.8, e + d * 1.8], wd, 8.5, ROUND, lift=2.5)
    for g, l in ((-28, 22), (26, 20), (-12, 29), (10, 26), (0, 32)): v = up(32 + g); R.sweep([b + v * 1, b + v * l * .5 + up(122) * g * .06, b + d * l + up(122) * np.sin(g) * 1.6], lambda t: 5.4 * taper(.35, .8)(t * .9 + .1), 6.5, VEIN, lift=3.5)
    v = up(-32); a, b = A(c, cy) + v * 82, A(c, cy) - v * 74; R.sweep([a, b], lambda t: np.minimum(4.4, 1 + t * 40), 6, RIDGE, lift=3); e = b - v * -10; R.sweep([e - up(58) * 13, e + up(58) * 13], 3, 8, ROUND, lift=3); R.sweep([b, b - v * 10], 2.6, 8, REEDS, lift=3); R.ball(*(b - v * 12), 4.6, 9, lift=2)
    sh = lambda X, Y: (lambda x, y: np.maximum(np.where(y < 0, x - 31 + 3 * np.cos(y / 34 * PI) , np.hypot(np.maximum(0, x + 22), y * .93) - 50), -y - 37 + 5 * np.cos(x / 33 * PI * 1.5)))(np.abs(X - c), Y - cy)
    R.shape(sh, 12, 2.5, op='set'); R.shape(lambda X, Y: sh(X, Y) + 4.4, 9, .6, op='set'); R.field(lambda X, Y: (lambda q: np.where(q + 4.6 < 0, 9 + 6 * np.sqrt(np.clip(-(q + 4.6) / 27, 0, 1)), np.nan))(sh(X, Y)), 'set')
    for i in range(5): laurel(R, A(c, cy + 2), i * 72, 21, 7.4, 6, lift=13)   # a star on the shield
    return rosette(R, c, cy + 2, 6, 3.5, 6, 1, lift=17)

def figure(R, x, y, k, pose, z=7.):
    """A small standing figure in a long robe, k pixels high, feet at y. The weight rests on one leg."""
    P = lambda a, b: (x + a * k * pose, y - b * k); mid = lambda b: .035 * np.sin(PI * np.clip(b / .8, 0, 1))
    def robe(X, Y):
        b = (y - Y) / k; hw = np.interp(b, [0, .03, .25, .45, .58, .7, .77, .81, .86], [.165, .155, .13, .12, .085, .115, .11, .045, .04]); u = ((X - x) / k * pose - mid(b)) / hw
        fold = .30 * np.cos(u * 7.5 + 2.5 * b) * step(.56, .4, b) + .12 * np.cos((b * 60) + 8 * np.abs(u)) * step(.55, .62, b) * step(.78, .7, b); knee = .3 * bump(b - .3, .1) * bump(u - .35, .4)
        return np.where((np.abs(u) < 1) & (b > 0) & (b < .86), 1.5 + z * (np.sqrt(np.maximum(0, 1 - u * u)) * (.85 + fold) + knee), np.nan)
    R.sweep([P(-.25, .0), P(-.25, 1.0)], k * .016, z * .6, lift=1); R.ball(*P(-.25, .98), k * .04, z * .8, lift=1); R.field(robe)
    R.sweep([P(-.10, .60), P(.04, .50), P(.13, .38), P(.17, .14)], lambda t: k * (.05 - .012 * t), z * .55, RIDGE, lift=z * .75)   # the cloak
    R.sweep([P(.11, .74), P(.2, .6), P(.1, .5)], k * .04, z * .8, lift=3); R.sweep([P(-.09, .74), P(-.19, .64), P(-.25, .78)], k * .04, z * .8, lift=3)
    R.ball(*P(.015, .91), k * .068, z * 1.1, ry=k * .088, lift=3); return R.ball(*P(.015, .955), k * .074, z * .8, ry=k * .058, lift=3.5)

def door(w, h):
    R = Relief(w, h); R.H += 4; rim(R, 3, 6.5); cw, ch = 48, 53
    for i in range(2):
        for j in range(3):
            cx, cy = w / 2 + (i - .5) * 57, h / 2 + (j - 1) * 60.5; f = box(cx, cy, cw / 2, ch / 2)
            R.shape(lambda X, Y: f(X, Y) - 2.6, 3, 1.3, lift=4); R.shape(f, 0, 1, lift=0, op='set'); R.field(lambda X, Y: (lambda d: np.where(np.abs(d + 1.6) < 1.5, 3.5 * np.sqrt(1 - ((d + 1.6) / 1.5) ** 2), np.nan))(f(X, Y)))
            y1 = cy + ch / 2 - 3.5; R.shape(box(cx, y1 + .5, cw / 2 - 3, 2.6), 3, 1)
            R.field(lambda X, Y: (lambda r: np.where((np.abs(r - 18.5) < 1.6) & (Y < cy - 4), 3.4 * np.sqrt(np.maximum(0, 1 - ((r - 18.5) / 1.6) ** 2)), np.nan))(np.hypot(X - cx, Y - cy + 4)))
            if (i + j) % 2: figure(R, cx, y1 - 1.5, 43, 1, 6.5)
            else: figure(R, cx - 9, y1 - 1.5, 41, -1, 6); figure(R, cx + 9, y1 - 1.5, 39, 1, 6.5)
    for j in range(4):
        for i in range(3): rosette(R, w / 2 + (i - 1) * 57, h / 2 + (j - 1.5) * 60.3, 4.4, 3, 6, 1, lift=4)
    return R

def balusters(w, h):
    R = Relief(w, h, True); p = w / 8; ys = np.array([15, 18, 19, 22, 23, 28, 36, 44, 54, 60, 63, 64, 67, 68, 72, 76.5]); rs = np.array([9.5, 9.5, 6.4, 6.4, 5, 4.4, 5.6, 8.6, 11.6, 9.6, 6, 8.4, 8.4, 6.4, 7.6, 10.5])
    r = np.interp(R.y, ys, rs); x = (R.x + p / 2) % p - p / 2; ok = (np.abs(x) < r) & (R.y > 14) & (R.y < 77); R.H[:] = 0; R.H[ok] = 1.5 * np.sqrt(np.maximum(0, r ** 2 - x ** 2))[ok]; R.hole = ~ok & (R.y > 14) & (R.y < 77)
    for i in range(8):
        for k in range(-2, 3): R.sweep([(i * p + k * 2.6, 40), (i * p + k * 4.3, 52), (i * p + k * 4, 59)], lambda t: 2.2 * taper(.6, .6)(t * .9 + .1), 2.4, SOFT, lift=0, op='add')
    return lines(R, [(0, 5, 18, 'flat'), (5, 10, 16, 'roll'), (10, 14.5, 11, 'flat'), (76.5, 82, 13, 'flat'), (82, h, 18, 'flat')])

def grille(w, h):
    R = Relief(w, h, True); p = w / 4; R.H[:] = -40
    for y, r in ((3, 2.6), (12, 1.7), (h - 12, 1.7), (h - 3, 2.6)): R.field(lambda X, Y: np.where(np.abs(Y - y) < r, 5 * np.sqrt(np.maximum(0, 1 - ((Y - y) / r) ** 2)), np.nan))
    for i in range(4):
        x = i * p; m = x + p / 2; R.sweep([(x, 2), (x, h - 2)], 2.2, 6.5); R.sweep([(m, 2), (m, h - 2)], 1.7, 5.5); c = h / 2
        for s in (-1, 1):
            for v in (-1, 1):
                Y = lambda y: c + v * y; volute(R, (m + s * 14, Y(21)), 8.2, 90 if v < 0 else -90, 1.35 * s * v, 1.6, 5, prof=ROUND, lead=[(m + s * 2, Y(0)), (m + s * 5, Y(7))])
                R.sweep([(m + s * 29, Y(30)), (m + s * 25, Y(12)), (m + s * 20, Y(0))], 1.4, 4.5)
            R.ball(m + s * 20, c, 2.8, 5.5)
        for k in range(8): R.ball(x + (k + .5) * p / 8, 7.5, 2.1, 4); R.ball(x + (k + .5) * p / 8, h - 7.5, 2.1, 4)
        rosette(R, m, c, 7.5, 5, 6, 1, lift=3); R.ball(x, c, 4, 7)
    R.hole = R.H < -20; R.H[R.hole] = 0; return R

def coffer(w, h):
    R = Relief(w, h); c = w / 2; f = box(c, c, c, c)
    R.field(lambda X, Y: (lambda d: np.select([d < 5, d < 6, d < 9.5, d < 14, d < 18], [0 * d, 0 * d - 4, -4 + 3 * np.sqrt(np.maximum(0, 1 - ((d - 7.8) / 1.8) ** 2)), 0 * d - 8, -8 - 0 * d], -14. + 0 * d))(-f(X, Y)), 'set')
    for i in range(12):
        t = (i - 5.5) * 6.1
        for a, b in ((c + t, 11.9), (c + t, h - 11.9), (11.9, c + t), (w - 11.9, c + t)): R.ball(a, b, 2.7, 4.5, lift=-8)
    for i in range(4): acanthus(R, [A(c, c) + up(45 + i * 90) * r for r in (14, 26, 39)], 9, 5, 2, 3, lift=-14)
    return rosette(R, c, c, 25, 7.5, 8, 2, lift=-14)

def drop(w, h):
    R = Relief(w, h); c = w / 2; R.sweep([(c, 2), (c, h - 4)], 1, 2.5); volute(R, (c - 6, 9), 5, -90, -1.1, 1.6, 4, lead=[(c, 14), (c - 1, 7)]); volute(R, (c + 6, 9), 5, -90, 1.1, 1.6, 4, lead=[(c, 14), (c + 1, 7)])
    for i in range(5):
        y, k = 14 + i * 14.5, 1 - i * .1
        for s in (-1, 1): R.sweep([(c, y), (c + s * 6 * k, y + 5), (c + s * 9 * k, y + 14 * k)], lambda t: 3.6 * k * taper(.5, .7)(t * .92 + .08), 4.5, VEIN, lift=.6)
        R.sweep([(c, y), (c, y + 9), (c, y + 17 * k)], lambda t: 4 * k * taper(.5, .7)(t * .92 + .08), 5.5, VEIN, lift=1.6)
    return R

def eagle(w, h):
    R = Relief(w, h); c = w / 2
    for s in (-1, 1):
        for row, (n, l0, l1, wd, li) in enumerate(((9, 38, 34, 4.4, 0), (8, 27, 20, 3.9, 2.2), (6, 15, 11, 3.6, 4.4))):
            for i in range(n)[::-1]:
                t = i / (n - 1); p = A(c + s * mix(10, 41, t), mix(30, 14, t) + 5 * np.sin(PI * t) * -1 + row * 0); a = mix(188, 152, t) if row == 0 else mix(186, 146, t); l = l0 * (.72 + .3 * np.sin(PI * (.25 + t * .6))); d = up(s * a) * A(1, 1)
                R.sweep([p, p + d * l * .5 + A(s * 2, 0), p + d * l + A(s * 1, 0)], lambda q: wd * np.sqrt(np.clip((1.02 - q) * 5, 0, 1)) * (.7 + .3 * q), 5, VEIN, lift=li)
        R.sweep([(c + s * 7, 36), (c + s * 20, 22), (c + s * 36, 11), (c + s * 48, 10), (c + s * 54, 18)], lambda t: 5 - 2.2 * t, 7, ROUND, lift=5.5)
    for k in range(-2, 3): R.sweep([(c + k * 2, 60), (c + k * 4.5, 76), (c + k * 5.6, 85 - abs(k) * 1.5)], lambda t: 3.6, 5, VEIN, lift=1)
    R.sweep([(c, 22), (c, 38), (c, 62)], lambda t: 7 + 5 * np.sin(PI * t ** .8) - 3 * t, 13, ROUND, lift=3)
    for j in range(5):
        for k in range(-2, 3): R.ball(c + (k + .5 * (j % 2)) * 4.1, 30 + j * 5, 2.8, 2.4, ry=3.6, op='add', lift=0)
    sh = lambda X, Y: (lambda x, y: np.maximum(np.where(y < 0, x - 13, np.hypot(np.maximum(0, x + 9), y) - 21.5), -y - 11))(np.abs(X - c), Y - 56); R.shape(sh, 17, 1.6); R.shape(lambda X, Y: np.maximum(sh(X, Y) + 2.5, 0 * X + (np.abs(((X - c) / 5.2) % 1 - .5) - .3) * 5), 18.6, .8); R.shape(lambda X, Y: np.maximum(sh(X, Y) + 2, Y - 52), 19, .8)
    R.ball(c, 17, 7, 13, ry=8, lift=6); R.sweep([(c + 2, 15), (c + 9, 15.5), (c + 12, 21)], lambda t: 3.8 * (1.05 - t * .9), 8, ROUND, lift=11); R.ball(c + 3, 14, 1.4, -5, op='add'); R.sweep([(c - 1, 12), (c + 6, 11.6)], 1.2, 3, lift=16); return R

def flutes(w, h):
    R = Relief(w, h, True); p = w / 16
    def f(X, Y):
        x = (X % p) - p / 2; r = p * .4; d = np.hypot(x, np.maximum(0, np.maximum(r + 3 - Y, Y - (h - r - 3)))) / r; return np.where(d < 1, -5.5 * np.sqrt(np.maximum(0, 1 - d * d)), np.nan)
    return R.field(f, 'set')

# --- the sheet: name, x, y, width, height of its place, repeats in it, how it wraps, the function ---------------------------
STRIPS = [('egg_dart', 56, 16, egg_dart), ('anthemion', 64, 8, anthemion), ('greek_key', 40, 32, greek_key), ('rinceau', 64, 6, rinceau), ('guilloche', 40, 24, guilloche), ('loops', 64, 32, loops), ('swags', 72, 8, swags),
          ('gothic_arcade', 64, 24, gothic_arcade), ('leaf_dart', 32, 32, leaf_dart), ('bead_reel', 24, 32, bead_reel), ('deco_fans', 56, 16, deco_fans), ('deco_leaves', 40, 16, deco_leaves), ('rope', 16, 64, rope)]
PANELS = [('cartouche', 0, 0, 128, 256, 0, cartouche), ('tracery', 128, 0, 128, 256, 0, tracery), ('trophy', 256, 0, 128, 192, 0, trophy), ('door', 384, 0, 128, 192, 0, door), ('rosette', 512, 0, 128, 128, 0, rosette_panel),
          ('lion', 640, 0, 128, 128, 0, lion), ('acanthus', 768, 0, 256, 128, 8, capital), ('mask', 512, 128, 128, 128, 0, mask), ('quatrefoil', 640, 128, 128, 128, 0, quatrefoil), ('foliage', 768, 128, 256, 128, 0, foliage),
          ('coffer', 0, 256, 96, 96, 0, coffer), ('drop', 96, 256, 32, 96, 0, drop), ('eagle', 128, 256, 128, 96, 0, eagle), ('wreath', 256, 192, 128, 128, 0, wreath), ('deco_panel', 384, 192, 128, 128, 0, deco_panel),
          ('flutes', 256, 320, 256, 32, 16, flutes), ('balusters', 512, 256, 256, 96, 8, balusters), ('grille', 768, 256, 256, 96, 4, grille)]
LETTER_ROW = 40
def layout():
    y, out = 0, []
    for name, h, n, fn in STRIPS: out.append((name, 0, y, N, h, n, fn)); y += h
    out.append(('letters', 0, y, N, LETTER_ROW, 0, letters)); y += LETTER_ROW
    return out + [(n, x, y + q, w, h, k, f) for n, x, q, w, h, k, f in PANELS]

def light(R):
    """Normals and openness of one relief at its final size. Openness: how high the stone around stands in 12 directions, and how deep a place lies under its surroundings."""
    m = 30; mode = 'wrap' if R.wrap else 'edge'; H = nd.gaussian_filter(R.H, .9, mode=['nearest', 'wrap' if R.wrap else 'nearest']); P = np.pad(np.pad(H, ((m, m), (0, 0)), 'edge'), ((0, 0), (m, m)), mode).astype(np.float32)
    gy, gx = np.gradient(P[m - 1:-m + 1, m - 1:-m + 1] * SS); gx, gy = gx[1:-1, 1:-1], gy[1:-1, 1:-1]; k = 1.15 / np.maximum(1, np.hypot(gx, gy) / 2.6); gx, gy = gx * k, gy * k; nz = 1 / np.sqrt(1 + gx * gx + gy * gy); V = [-gx * nz, gy * nz, nz]
    sky = 0
    for i in range(12):
        a = i * PI / 6; hi = 0
        for r in (2, 4, 7, 12, 19, 29):
            dy, dx = round(r * np.sin(a)), round(r * np.cos(a)); hi = np.maximum(hi, (P[m + dy:P.shape[0] - m + dy, m + dx:P.shape[1] - m + dx] - H) * SS / np.hypot(dx, dy))
        sky = sky + (1 - hi / np.sqrt(1 + hi * hi)) / 12
    low = sum(np.clip((nd.gaussian_filter(P, r)[m:-m, m:-m] - H) / z, 0, 1) for r, z in ((3, 1.5), (8, 3.), (18, 5.5))) / 3
    O = np.clip(1.05 * sky ** 1.6 * (1 - .85 * low), 30 / 255, 1)
    if R.hole is not None:
        O[R.hole] = 0
        for v, q in zip(V, (0, 0, 1)): v[R.hole] = q
    f = lambda a: a.reshape(R.m // SS, SS, R.n // SS, SS).mean((1, 3)); nx, ny, nz, O = map(f, (*V, O)); l = np.sqrt(nx * nx + ny * ny + nz * nz); return nx / l, ny / l, O

def carve(job):
    name, x, y, w, h, n, fn = job; strip = w == N and fn is not letters
    if strip: p = w * SS // n / SS; big = fn(p, h - 2 * PAD)
    else: big = fn(w - (0 if w == N else 2 * PAD), h - 2 * PAD)
    if strip: big.H = np.tile(big.H, (1, 1 if big.n % SS == 0 else SS)); big.n = big.H.shape[1]
    planes = light(big)
    if strip: planes = [np.tile(a, (1, w // a.shape[1])) for a in planes]
    q = 0 if w == N else PAD; planes = [np.pad(np.pad(a, ((PAD, PAD), (0, 0)), 'edge'), ((0, 0), (q, q)), 'wrap' if big.wrap else 'edge') for a in planes]
    return name, planes, getattr(big, 'at', None)

def sheet(only=None, procs=3):
    jobs = [j for j in layout() if not only or j[0] in only]; nx, ny, O = np.zeros((N, N)), np.zeros((N, N)), np.ones((N, N)); at = None
    with Pool(procs) as pool:
        for (name, x, y, w, h, *_), (_, planes, a) in zip(jobs, pool.imap(carve, jobs)):
            for big, part in zip((nx, ny, O), planes): big[y:y + h, x:x + w] = part
            at = a or at
    return np.vstack([128 + 127 * nx, 128 + 127 * ny, 255 * O]).clip(0, 255).round().astype(np.uint8), at

def coarse(im):
    """Fewer grey levels: steps of 4 or 8 on calm stone, 16 where the carving is busy and nobody can tell. Lossless WebP finds the repeats of a strip and stores them once,
    so at the same size it stays much closer to the drawing than lossy WebP does (which needs quality 13 here), without blocks, and flat stone stays exactly 128, 128, 255."""
    out = []
    for v, c, calm, busy in zip(np.split(im.astype(int), 3), (128, 128, 255), (22, 22, 13), (42, 42, 35)):
        r = nd.maximum_filter(v, 3, mode='wrap') - nd.minimum_filter(v, 3, mode='wrap'); st = np.select([r < calm, r <= busy], [4, 8], 16); out.append(np.round((v - c) / st) * st + c)
    return np.vstack(out).clip(0, 255).astype(np.uint8)

def main(site):
    im, at = sheet(); out = os.path.join(site, 'data/ornament.webp'); im = coarse(im)
    Image.fromarray(im).convert('RGB').save(out, lossless=True, quality=100, method=6)
    P = lambda w: 0 if w == N else PAD; rows = [f"  {n}: [{x + P(w)}, {y + PAD}, {w - 2 * P(w)}, {h - 2 * PAD}, {k}]," for n, x, y, w, h, k, _ in layout() if n != 'letters']; ly = next(j for j in layout() if j[0] == 'letters')
    js = ["// Written by tools/famous/ornament.py. Places of the carved ornament in one plane (1024 x 1024) of data/ornament.webp, in pixels, y from the top.",
          "// The picture holds three planes on top of each other: 128 + 127 nx, 128 + 127 ny (y up), openness to the sky (255 = open, 0 = a hole in tracery, balusters and grille).",
          "// name: [x, y, width, height, repeats side by side in that width]. 0 repeats = a single panel. The strips 1024 wide tile over the whole width, the narrower ones with repeats tile over their own width.",
          "export const ORNAMENT = {", *rows, "};", "", "// The row of V-cut capitals: letter: [x, width]. The widths hold the space between two letters, so words are set by adding them up. The capitals reach from 1.6 to 28.6 pixels down the row; below that are only the tail of the Q and the comma.",
          f"export const LETTERS_AT = [{ly[2] + PAD}, {LETTER_ROW - 2 * PAD}];", "export const LETTERS = {", "  " + ", ".join(f"{('%r' % c) if c != chr(39) else chr(34) + c + chr(34)}: [{a}, {b}]" for c, (a, b) in at.items()), "};", "", "export const NAMES = [null, ...Object.keys(ORNAMENT), 'letters'], RECT = { ...ORNAMENT, letters: [0, LETTERS_AT[0], 1024, LETTERS_AT[1], 0] };   // ornament by number; 0 is none", ""]
    open(os.path.join(site, 'js/famous-ornament.js'), 'w').write('\n'.join(js)); print(os.path.getsize(out), 'bytes')

if __name__ == '__main__': main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../site'))
