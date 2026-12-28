"""Stone figures of famous buildings, sculpted here from scratch.   figures.py [name ...]    needs numpy, scipy, scikit-image, numba

Each figure is a solid described by a field of distances (below nought inside the stone) on a fine grid: ellipsoids, limbs, slabs and lofted robes run together, then folds, locks and feathers
pressed into the surface. Its skin is then thinned to a few thousand triangles; what is lost of the fine relief lives on in the normals and in how open each corner is to the sky.

Writes site/data/figures.json: {name: {size, levels: [{n, t, data}, a coarser one]}}, read by figure() in site/js/famous-figures.js. x runs to the right of someone who stands in front,
y to the back, z up, nought is the middle of the foot; 32767 * size = the longest reach along any axis in metres. `data` is the base64 of raw-deflated bytes, one run after the other, for
n corners and t triangles (against the clock seen from outside):
    how many steps the walk has, how many numbers it names      two bytes each
    the walk from triangle to triangle over their edges, see walk(): a byte a step, then the corners named by number: all low bytes, all high bytes
    x of all corners, then y, then z, in 32 / 32767 of the reach, as how far each strays from the parallelogram over the edge it was reached by: low bytes, high bytes; the sign in the lowest bit
    how each normal strays from that of the bare triangles, level and across, in 1 / 16: a signed byte each
    openness to the sky, 0 to 20, as the step from the corner before: a signed byte
The corners come in the order the walk meets them, so no list of indices is needed; this takes 38 percent less room than plain columns of steps with a list of indices.
"""
import base64, heapq, json, os, sys, tempfile, time, zlib
os.environ.setdefault('NUMBA_CACHE_DIR', os.path.join(tempfile.gettempdir(), 'figures-numba'))
import numpy as np, numba as nb
from scipy import ndimage, sparse
from scipy.interpolate import RectBivariateSpline
from scipy.sparse.linalg import spsolve
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../site/data/figures.json')
A = lambda *v: np.array(v, float)
unit = lambda v: np.asarray(v, float) / max(1e-9, np.linalg.norm(v))
fast = nb.njit(parallel=True, fastmath=True, cache=True)


@nb.njit(fastmath=True, inline='always')
def join(a, b, k):
    if k <= 0: return min(a, b)
    h = max(k - abs(a - b), 0.) / k; return min(a, b) - h * h * k * .25


@fast
def _limb(F, o, h, i0, i1, P, R, k, flat, cut):
    n = len(P) - 1; w0, w1, w2 = flat[0], flat[1], flat[2]
    for i in nb.prange(i0[0], i1[0]):
        x = o[0] + i * h
        for j in range(i0[1], i1[1]):
            y = o[1] + j * h
            for l in range(i0[2], i1[2]):
                z = o[2] + l * h; best = 1e9
                for s in range(n):
                    ax, ay, az = P[s, 0], P[s, 1], P[s, 2]; bx, by, bz = P[s + 1, 0] - ax, P[s + 1, 1] - ay, P[s + 1, 2] - az; px, py, pz = x - ax, y - ay, z - az
                    t = (px * bx + py * by + pz * bz) / (bx * bx + by * by + bz * bz + 1e-12); t = 0. if t < 0 else 1. if t > 1 else t
                    dx, dy, dz = px - t * bx, py - t * by, pz - t * bz; q = dx * dx + dy * dy + dz * dz
                    if flat[3] > 0: e = dx * w0 + dy * w1 + dz * w2; q += e * e * (flat[3] * flat[3] - 1)
                    d = np.sqrt(q) - (R[s] + t * (R[s + 1] - R[s])); best = min(best, d)
                if flat[3] > 1: best /= flat[3] ** .5
                F[i, j, l] = -join(-F[i, j, l], best, k) if cut else join(F[i, j, l], best, k)


@fast
def _ball(F, o, h, i0, i1, c, M, r, k, cut):
    for i in nb.prange(i0[0], i1[0]):
        x = o[0] + i * h - c[0]
        for j in range(i0[1], i1[1]):
            y = o[1] + j * h - c[1]
            for l in range(i0[2], i1[2]):
                z = o[2] + l * h - c[2]
                a, b, g = (M[0, 0] * x + M[0, 1] * y + M[0, 2] * z) / r[0], (M[1, 0] * x + M[1, 1] * y + M[1, 2] * z) / r[1], (M[2, 0] * x + M[2, 1] * y + M[2, 2] * z) / r[2]
                k0 = np.sqrt(a * a + b * b + g * g); a /= r[0]; b /= r[1]; g /= r[2]; k1 = np.sqrt(a * a + b * b + g * g); d = k0 * (k0 - 1) / max(k1, 1e-6) if k0 > .02 else -min(r[0], r[1], r[2])
                F[i, j, l] = -join(-F[i, j, l], d, k) if cut else join(F[i, j, l], d, k)


@fast
def _slab(F, o, h, i0, i1, c, M, r, round_, k, cut):
    for i in nb.prange(i0[0], i1[0]):
        x = o[0] + i * h - c[0]
        for j in range(i0[1], i1[1]):
            y = o[1] + j * h - c[1]
            for l in range(i0[2], i1[2]):
                z = o[2] + l * h - c[2]
                a, b, g = abs(M[0, 0] * x + M[0, 1] * y + M[0, 2] * z) - r[0] + round_, abs(M[1, 0] * x + M[1, 1] * y + M[1, 2] * z) - r[1] + round_, abs(M[2, 0] * x + M[2, 1] * y + M[2, 2] * z) - r[2] + round_
                d = np.sqrt(max(a, 0.) ** 2 + max(b, 0.) ** 2 + max(g, 0.) ** 2) + min(max(a, b, g), 0.) - round_
                F[i, j, l] = -join(-F[i, j, l], d, k) if cut else join(F[i, j, l], d, k)


@fast
def _press(F, o, h, i0, i1, P, W, H, sharp):
    """Raises (or, below nought, sinks) the skin along a line: W wide to each side, H high."""
    n = len(P) - 1
    for i in nb.prange(i0[0], i1[0]):
        x = o[0] + i * h
        for j in range(i0[1], i1[1]):
            y = o[1] + j * h
            for l in range(i0[2], i1[2]):
                f = F[i, j, l]
                z = o[2] + l * h; best = 0.
                for s in range(n):
                    ax, ay, az = P[s, 0], P[s, 1], P[s, 2]; bx, by, bz = P[s + 1, 0] - ax, P[s + 1, 1] - ay, P[s + 1, 2] - az; px, py, pz = x - ax, y - ay, z - az
                    t = (px * bx + py * by + pz * bz) / (bx * bx + by * by + bz * bz + 1e-12); t = 0. if t < 0 else 1. if t > 1 else t
                    dx, dy, dz = px - t * bx, py - t * by, pz - t * bz; w = W[s] + t * (W[s + 1] - W[s]); q = np.sqrt(dx * dx + dy * dy + dz * dz) / max(w, 1e-6)
                    if q < 1:
                        e = (1 - q) if sharp else (1 - q * q) ** 2; e *= H[s] + t * (H[s + 1] - H[s])
                        if abs(e) > abs(best): best = e
                F[i, j, l] = f - best


@fast
def _march(F, o, h, P, D, far, out):
    """Where rays from P along D first meet the stone."""
    n0, n1, n2 = F.shape
    for q in nb.prange(len(P)):
        t = 0.; last = 1.; found = False
        while t < far:
            v = look(F, o, h, P[q, 0] + t * D[q, 0], P[q, 1] + t * D[q, 1], P[q, 2] + t * D[q, 2])
            if v <= 0: t -= h * .5 * (1 if last == 1. else -v / (last - v + 1e-9)); found = True; break
            last = v; t += h * .5
        out[q] = t if found else -1.


@nb.njit(fastmath=True)
def look(F, o, h, x, y, z):
    a, b, c = (x - o[0]) / h, (y - o[1]) / h, (z - o[2]) / h; n0, n1, n2 = F.shape
    if a < 0 or b < 0 or c < 0 or a >= n0 - 1 or b >= n1 - 1 or c >= n2 - 1: return 1.
    i, j, l = int(a), int(b), int(c); a -= i; b -= j; c -= l
    return ((F[i, j, l] * (1 - c) + F[i, j, l + 1] * c) * (1 - b) + (F[i, j + 1, l] * (1 - c) + F[i, j + 1, l + 1] * c) * b) * (1 - a) + ((F[i + 1, j, l] * (1 - c) + F[i + 1, j, l + 1] * c) * (1 - b) + (F[i + 1, j + 1, l] * (1 - c) + F[i + 1, j + 1, l + 1] * c) * b) * a


@fast
def _loft(F, o, h, i0, i1, Z, C, k, pleat):
    """A robe or column: at height Z[s] its middle is C[s, 0:2], its half widths C[s, 2:4] (front) and C[s, 4] (back), C[s, 5] how deep the pleats, C[s, 6] how far they are turned."""
    n = len(Z)
    for l in nb.prange(i0[2], i1[2]):
        z = o[2] + l * h; s = 0
        while s < n - 2 and z > Z[s + 1]: s += 1
        t = (z - Z[s]) / (Z[s + 1] - Z[s]); t = min(max(t, 0.), 1.); t = t * t * (3 - 2 * t) * .5 + t * .5; c = C[s] * (1 - t) + C[s + 1] * t; over = max(z - Z[-1], Z[0] - z)
        for i in range(i0[0], i1[0]):
            x = o[0] + i * h - c[0]
            for j in range(i0[1], i1[1]):
                y = o[1] + j * h - c[1]; b = c[3] if y < 0 else c[4]; u, v = x / c[2], y / b; k0 = np.sqrt(u * u + v * v); k1 = np.sqrt((u / c[2]) ** 2 + (v / b) ** 2)
                d = k0 * (k0 - 1) / max(k1, 1e-6) if k0 > .05 else -min(c[2], b)
                if c[5] > 0:
                    a = (np.arctan2(u, -v) + c[6]) / (2 * np.pi) * len(pleat); a = a % len(pleat); m = int(a); a -= m; d += c[5] * (1 - (pleat[m % len(pleat)] * (1 - a) + pleat[(m + 1) % len(pleat)] * a)) * min(k0, 1.2)
                if over > 0: d = np.sqrt(max(d, 0.) ** 2 + over * over) if d > 0 else over
                elif d < 0: d = max(d, over)
                F[i, j, l] = join(F[i, j, l], d, k)


def curve(P, n=8):
    """A smooth line through the given points (any number of columns)."""
    P = np.asarray(P, float)
    if len(P) < 3: return np.concatenate([P[:1] + (P[1:] - P[:1]) * t for t in np.linspace(0, 1, 3)[:, None]]) if len(P) == 2 and n > 1 else P
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); t = np.linspace(0, 1, n, endpoint=False)[:, None]
    return np.vstack([.5 * (2 * Q[i] + (Q[i + 1] - Q[i - 1]) * t + (2 * Q[i - 1] - 5 * Q[i] + 4 * Q[i + 1] - Q[i + 2]) * t ** 2 + (3 * Q[i] - Q[i - 1] - 3 * Q[i + 1] + Q[i + 2]) * t ** 3) for i in range(1, len(P))] + [P[-1:]])


def turn(yaw=0, pitch=0, roll=0):
    """Rows are a part's own right, back and up. yaw turns it to the viewer's right (seen from above against the clock), pitch lifts its face, roll tips it to the viewer's right."""
    a, b, c = np.radians([yaw, pitch, roll]); ca, sa, cb, sb, cc, sc = np.cos(a), np.sin(a), np.cos(b), np.sin(b), np.cos(c), np.sin(c)
    Rz = A([ca, -sa, 0], [sa, ca, 0], [0, 0, 1]); Rx = A([1, 0, 0], [0, cb, sb], [0, -sb, cb]); Ry = A([cc, 0, sc], [0, 1, 0], [-sc, 0, cc]); return (Rz @ Rx @ Ry).T


def along(d, up=(0, 0, 1)):
    """A part whose own up runs along d."""
    d = unit(d); r = np.cross(up, d); r = unit(r if np.linalg.norm(r) > 1e-3 else A(1, 0, 0)); return np.vstack([r, np.cross(d, r), d])


class Clay:
    def __init__(s, lo, hi, step):
        s.o, s.h = A(*lo), step; s.F = np.full([int(np.ceil(v / step)) + 1 for v in A(*hi) - s.o], .5, np.float32); s.keen = []
    def part(s, lo, hi):
        n = np.array(s.F.shape); return np.clip(np.floor((np.asarray(lo) - s.o) / s.h).astype(int), 0, n), np.clip(np.ceil((np.asarray(hi) - s.o) / s.h).astype(int) + 1, 0, n)
    def limb(s, P, R, k=.02, flat=None, cut=False, n=10):
        """A round limb through points, as thick as R. flat = (direction, how many times thinner that way)."""
        P = np.asarray(P, float); R = np.broadcast_to(np.asarray(R, float), len(P)); Q = curve(np.c_[P, R], n) if len(P) > 2 else np.c_[P, R]; P, R = Q[:, :3].copy(), np.maximum(Q[:, 3], .001).copy(); f = A(0, 0, 0, 0)
        if flat: f = np.r_[unit(flat[0]), flat[1]]
        pad = R.max() + k + 2 * s.h; _limb(s.F, s.o, s.h, *s.part(P.min(0) - pad, P.max(0) + pad), P, R, k, f, cut); return s
    def ball(s, c, r, k=.02, M=None, cut=False):
        r = np.broadcast_to(np.asarray(r, float), 3).copy(); M = np.eye(3) if M is None else M; e = np.sqrt(((M * r[:, None]) ** 2).sum(0)) + k + 2 * s.h; c = A(*c); _ball(s.F, s.o, s.h, *s.part(c - e, c + e), c, M.copy(), r, k, cut); return s
    def slab(s, c, r, round_=.01, k=0., M=None, cut=False):
        r = A(*r); M = np.eye(3) if M is None else M; e = np.abs(M * r[:, None]).sum(0) + k + 2 * s.h; c = A(*c); _slab(s.F, s.o, s.h, *s.part(c - e, c + e), c, M.copy(), r, round_, k, cut); return s
    def loft(s, rows, k=.02, pleat=None):
        """rows: height, middle x, y, half width, front, back, pleat depth, pleat turn."""
        R = np.array([list(r) + [0] * (8 - len(r)) for r in rows], float); Z, C = R[:, 0].copy(), R[:, 1:].copy(); lo = [(C[:, 0] - C[:, 2]).min(), (C[:, 1] - C[:, 3]).min(), Z[0]]; hi = [(C[:, 0] + C[:, 2]).max(), (C[:, 1] + C[:, 4]).max(), Z[-1]]; pad = k + 3 * s.h
        _loft(s.F, s.o, s.h, *s.part(np.array(lo) - pad, np.array(hi) + pad), Z, C, k, np.ones(4) if pleat is None else np.asarray(pleat, float)); return s
    def press(s, P, w, h, sharp=False, n=6):
        P = np.asarray(P, float); Q = np.c_[P, np.broadcast_to(np.asarray(w, float), len(P)), np.broadcast_to(np.asarray(h, float), len(P))]; Q = curve(Q, n) if len(P) > 2 else Q; W = np.maximum(Q[:, 3], .002).copy(); pad = W.max()
        _press(s.F, s.o, s.h, *s.part(Q[:, :3].min(0) - pad, Q[:, :3].max(0) + pad), Q[:, :3].copy(), W, Q[:, 4].copy(), sharp); return s
    def onto(s, P, D, far=9.):
        """The points of the skin seen from P along D (one direction or many); points that miss stay out."""
        P = np.atleast_2d(np.asarray(P, float)).copy(); D = np.broadcast_to(np.asarray(D, float), P.shape); D = (D / np.linalg.norm(D, axis=1)[:, None]).copy(); t = np.zeros(len(P)); _march(s.F, s.o, s.h, P, D, far, t); hit = t >= 0; return (P + D * t[:, None])[hit]
    def fold(s, xz, w, h, sharp=False, D=(0, 1, 0), n=7):
        """A fold drawn as the viewer sees it, x and z, laid onto the front."""
        C = curve(xz, n) if len(xz) > 2 else np.linspace(xz[0], xz[1], 9); D = unit(D); side = unit(np.cross(D, A(0, 0, 1))); up = np.cross(side, D); far = max(s.F.shape) * s.h * 1.5
        P = C[:, :1] * side + C[:, 1:2] * up - D * far * .5; Q = s.onto(P, D, far)
        if len(Q) < 2: return s
        m = np.linspace(0, 1, len(Q)); f = lambda v: np.interp(m, np.linspace(0, 1, len(np.atleast_1d(v))), np.atleast_1d(v)); return s.press(Q, f(w), f(h), sharp, 1)
    def sheet(s, L, thick, k=.02, folds=0, deep=0., sway=0., seed=0, gather=1.):
        """Cloth hung over a net of points L (rows from its top edge down, columns across), with `folds` running down it that deepen from the top."""
        L = np.asarray(L, float); far = max(np.linalg.norm(np.diff(L, axis=0), axis=2).sum(0).max(), np.linalg.norm(np.diff(L, axis=1), axis=2).sum(1).max()); n = int(far / s.h * (3.5 if folds else 1.7)) + 2; a, b = L.shape[:2]; g = np.meshgrid(np.linspace(0, a - 1, n), np.linspace(0, b - 1, n), indexing='ij')
        P = np.stack([RectBivariateSpline(np.arange(a), np.arange(b), L[..., i], kx=min(3, a - 1), ky=min(3, b - 1))(g[0][:, 0], g[1][0]) for i in range(3)], -1); u, v = np.gradient(P, axis=0), np.gradient(P, axis=1); N = np.cross(v, u); N /= np.maximum(np.linalg.norm(N, axis=2), 1e-9)[..., None]
        if folds: q, w = g[0] / (a - 1), g[1] / (b - 1); p = pleats(folds, seed, .5, .4); w = w + sway * np.sin(q * 3 + seed) / folds; P = P + N * (np.interp((w % 1) * len(p), np.arange(len(p)), p) * deep * np.clip(.15 + q * 1.4, 0, 1) ** gather)[..., None]
        P = P.reshape(-1, 3); pad = thick + k + 3 * s.h; i0, i1 = s.part(P.min(0) - pad, P.max(0) + pad); p = (P - s.o) / s.h - i0; q = np.round(p).astype(int); m = tuple(i1 - i0); e = ((q >= 0) & (q < m)).all(1); q = np.ravel_multi_index(q[e].T, m); w = np.bincount(q, minlength=np.prod(m)).reshape(m)
        near = ndimage.distance_transform_edt(w == 0, return_distances=False, return_indices=True); d = sum((np.arange(m[i]).reshape([-1 if j == i else 1 for j in range(3)]) - (np.bincount(q, p[e, i], np.prod(m)).reshape(m) / np.maximum(w, 1))[tuple(near)]) ** 2 for i in range(3)); d = ndimage.gaussian_filter(np.sqrt(d).astype(np.float32), .7) * s.h - thick; t = tuple(slice(x, y) for x, y in zip(i0, i1)); f = s.F[t]; m = np.maximum(k - np.abs(f - d), 0) / max(k, 1e-9); s.F[t] = np.minimum(f, d) - m * m * k * .25; return s
    def own(s, f, lo, hi, k=0., cut=False):
        """Any other body: f(x, y, z) gives the distance."""
        i0, i1 = s.part(lo, hi); g = np.ogrid[tuple(slice(a, b) for a, b in zip(i0, i1))]; d = np.broadcast_to(f(*[o + s.h * q for o, q in zip(s.o, g)]), i1 - i0); t = tuple(slice(a, b) for a, b in zip(i0, i1)); F = -s.F[t] if cut else s.F[t]
        m = np.minimum(F, d); m -= np.maximum(k - np.abs(F - d), 0) ** 2 / (4 * k) if k > 0 else 0; s.F[t] = -m if cut else m; return s
    def drum(s, c, R, deep, k=0., M=None, cut=False, ring=0.):
        """A round disc across its own y, or with `ring` a ring that thick."""
        c = A(*c); M = np.eye(3) if M is None else M; e = R + ring + deep + k + 2 * s.h
        def f(x, y, z): p = [M[i, 0] * (x - c[0]) + M[i, 1] * (y - c[1]) + M[i, 2] * (z - c[2]) for i in range(3)]; q = np.hypot(p[0], p[2]) - R; return np.hypot(q, p[1]) - ring if ring else np.maximum(q, np.abs(p[1]) - deep)
        return s.own(f, c - e, c + e, k, cut)
    def rough(s, lo, hi, size, deep, seed=0):
        """Turns what stands there into split rock."""
        i0, i1 = s.part(lo, hi); m = i1 - i0; g = np.random.default_rng(seed).uniform(-1, 1, np.ceil(m * s.h / size).astype(int) + 3); at = np.meshgrid(*[np.arange(n) * s.h / size + .5 for n in m], indexing='ij', sparse=False); s.F[tuple(slice(a, b) for a, b in zip(i0, i1))] += (deep * (np.abs(ndimage.map_coordinates(g, at, order=3)) * 2.2 - .5)).astype(np.float32); return s


# ---- from the solid to a few triangles

@nb.njit(fastmath=True)
def _cost(q, x, y, z): return q[0] * x * x + 2 * q[1] * x * y + 2 * q[2] * x * z + 2 * q[3] * x + q[4] * y * y + 2 * q[5] * y * z + 2 * q[6] * y + q[7] * z * z + 2 * q[8] * z + q[9]


@nb.njit(fastmath=True)
def _best(q, a, b):
    """Where the joined corner strays least from the planes of both, and by how much."""
    d = q[0] * (q[4] * q[7] - q[5] * q[5]) - q[1] * (q[1] * q[7] - q[5] * q[2]) + q[2] * (q[1] * q[5] - q[4] * q[2]); m = (a + b) * .5; far = ((a - b) ** 2).sum(); tr = q[0] + q[4] + q[7]
    if abs(d) > 1e-5 * tr ** 3:
        x = -(q[3] * (q[4] * q[7] - q[5] * q[5]) - q[1] * (q[6] * q[7] - q[5] * q[8]) + q[2] * (q[6] * q[5] - q[4] * q[8])) / d; y = -(q[0] * (q[6] * q[7] - q[8] * q[5]) - q[3] * (q[1] * q[7] - q[5] * q[2]) + q[2] * (q[1] * q[8] - q[6] * q[2])) / d; z = -(q[0] * (q[4] * q[8] - q[5] * q[6]) - q[1] * (q[1] * q[8] - q[6] * q[2]) + q[3] * (q[1] * q[5] - q[4] * q[2])) / d
        if (x - m[0]) ** 2 + (y - m[1]) ** 2 + (z - m[2]) ** 2 < far * 1.5: return x, y, z, _cost(q, x, y, z)
    c, x, y, z = 1e30, 0., 0., 0.
    for t in (0., .25, .5, .75, 1.):
        p = a + (b - a) * t; e = _cost(q, p[0], p[1], p[2])
        if e < c: c, x, y, z = e, p[0], p[1], p[2]
    return x, y, z, c


@nb.njit(fastmath=True)
def _odds(area, N, u, v): return area[u] * area[v] / (area[u] + area[v] + 1e-30) * ((N[u] - N[v]) ** 2).sum()


@nb.njit(fastmath=True)
def thin(V, T, W, goal, N, much):
    """Joins corners, cheapest first (Garland and Heckbert), until `goal` triangles are left. W says how much a corner matters.
    Joining corners whose normals (or light, N) differ costs extra, so that furrows survive in which there is little to gain in shape."""
    V, T, N = V.copy(), T.copy(), N.copy(); area = np.zeros(len(V)); nv, nt = len(V), len(T); Q = np.zeros((nv, 10)); head = np.full(nv, -1); nxt = np.full(nt * 3, -1); stamp = np.zeros(nv, np.int64); live = np.ones(nt, np.bool_)
    for t in range(nt):
        a, b, c = T[t]; n = np.cross(V[b] - V[a], V[c] - V[a]); l = np.sqrt((n * n).sum())
        for i in range(3): nxt[t * 3 + i] = head[T[t, i]]; head[T[t, i]] = t * 3 + i
        if l < 1e-15: continue
        n /= l; d = -(n * V[a]).sum(); w = l * (W[a] + W[b] + W[c]); x, y, z = n; g = (V[a] + V[b] + V[c]) / 3; e = 2e-5
        q = np.array([x * x + e, x * y, x * z, x * d - e * g[0], y * y + e, y * z, y * d - e * g[1], z * z + e, z * d - e * g[2], d * d + e * (g * g).sum()]) * w
        for i in range(3): Q[T[t, i]] += q; area[T[t, i]] += w
    heap = [(0., 0, 0, 0, 0)]; heap.pop()
    for t in range(nt):
        for i in range(3):
            u, v = T[t, i], T[t, (i + 1) % 3]
            if u < v: x, y, z, c = _best(Q[u] + Q[v], V[u], V[v]); heap.append((c + _odds(area, N, u, v) * much, u, v, 0, 0))
    heapq.heapify(heap); left = nt; mark = np.zeros(nv, np.int64); tick = 0
    while left > goal and len(heap):
        c, u, v, su, sv = heapq.heappop(heap)
        if stamp[u] != su or stamp[v] != sv: continue
        x, y, z, c = _best(Q[u] + Q[v], V[u], V[v]); p = np.array([x, y, z]); tick += 2; both = 0; ok = True
        for w in (u, v):
            k = head[w]
            while k >= 0:
                t = k // 3
                if live[t]:
                    i = k % 3; a, b = T[t, (i + 1) % 3], T[t, (i + 2) % 3]
                    for r in (a, b):
                        if w == u: mark[r] = tick
                        elif mark[r] == tick: mark[r] = tick + 1; both += 1
                    if a != u and a != v and b != u and b != v:
                        n = np.cross(V[a] - V[w], V[b] - V[w]); m = np.cross(V[a] - p, V[b] - p); nn, mm = np.sqrt((n * n).sum()), np.sqrt((m * m).sum())
                        if (n * m).sum() < .3 * nn * mm or mm < 1e-3 * ((V[a] - V[b]) ** 2).sum(): ok = False
                k = nxt[k]
        if not ok or both != 2: continue
        V[u] = p; Q[u] += Q[v]; N[u] = (N[u] * area[u] + N[v] * area[v]) / (area[u] + area[v] + 1e-30); area[u] += area[v]; stamp[u] += 1; stamp[v] = -1; k = head[v]; last = -1
        while k >= 0:
            t = k // 3
            if live[t]:
                T[t, k % 3] = u
                if T[t, 0] == T[t, 1] or T[t, 1] == T[t, 2] or T[t, 2] == T[t, 0]: live[t] = False; left -= 1
            last = k; k = nxt[k]
        if last >= 0: nxt[last] = head[u]; head[u] = head[v]
        k = head[u]; before = -1; tick += 2
        while k >= 0:
            t = k // 3; after = nxt[k]
            if not live[t]:
                if before < 0: head[u] = after
                else: nxt[before] = after
            else:
                before = k; i = k % 3
                for r in (T[t, (i + 1) % 3], T[t, (i + 2) % 3]):
                    if mark[r] != tick: mark[r] = tick; x, y, z, c = _best(Q[u] + Q[r], V[u], V[r]); heapq.heappush(heap, (c + _odds(area, N, u, r) * much, u, r, stamp[u], stamp[r]))
            k = after
    return V, T[live]


def tidy(V, T):
    used = np.unique(T); m = np.full(len(V), -1); m[used] = np.arange(len(used)); return V[used], m[T]


@fast
def _open(D, o, h, P, N, S, out):
    """What share of the light of an even sky reaches P: rays along S through D, the distance to the nearest stone in cells."""
    n0, n1, n2 = D.shape
    for q in nb.prange(len(P)):
        got = 0.; all_ = 0.; x0, y0, z0 = (P[q, 0] - o[0]) / h + N[q, 0] * 1.6, (P[q, 1] - o[1]) / h + N[q, 1] * 1.6, (P[q, 2] - o[2]) / h + N[q, 2] * 1.6
        for s in range(len(S)):
            w = S[s, 0] * N[q, 0] + S[s, 1] * N[q, 1] + S[s, 2] * N[q, 2]
            if w < .04: continue
            all_ += w; t = 0.; free = True
            while True:
                i, j, l = int(x0 + t * S[s, 0] + .5), int(y0 + t * S[s, 1] + .5), int(z0 + t * S[s, 2] + .5)
                if i < 0 or j < 0 or l < 0 or i >= n0 or j >= n1 or l >= n2: break
                d = D[i, j, l]
                if d < .9: free = False; break
                t += max(d - .4, .6)
            if free: got += w
        out[q] = got / all_


def ball_of(n):
    i = np.arange(n) + .5; z = 1 - 2 * i / n; a = np.pi * (1 + 5 ** .5) * i; r = np.sqrt(1 - z * z); return np.c_[r * np.cos(a), r * np.sin(a), z]


@fast
def _slope(F, o, h, P, out):
    for q in nb.prange(len(P)):
        x, y, z = P[q]; e = h * .75; g = np.array([look(F, o, h, x + e, y, z) - look(F, o, h, x - e, y, z), look(F, o, h, x, y + e, z) - look(F, o, h, x, y - e, z), look(F, o, h, x, y, z + e) - look(F, o, h, x, y, z - e)]); out[q] = g / max(np.sqrt((g * g).sum()), 1e-9)


def faces(V, T): n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); a = np.linalg.norm(n, axis=1); return n / np.maximum(a, 1e-12)[:, None], a / 2


def creased(V, T, limit):
    """Gives a corner once for every smooth patch around it, so that hard edges stay hard."""
    n, a = faces(V, T); top = np.arange(len(T) * 3)
    def find(i):
        while top[i] != i: top[i] = top[top[i]]; i = top[i]
        return i
    seen = {}
    for t, (p, q, r) in enumerate(T):
        for i, (u, v) in enumerate(((p, q), (q, r), (r, p))):
            other = seen.pop((v, u), None)
            if other is None: seen[u, v] = (t, i); continue
            t2, i2 = other
            if n[t] @ n[t2] > limit: top[find(t * 3 + i)] = find(t2 * 3 + (i2 + 1) % 3); top[find(t * 3 + (i + 1) % 3)] = find(t2 * 3 + i2)
    root = np.array([find(i) for i in range(len(top))]); keep, back = np.unique(root, return_inverse=True); return V[T.reshape(-1)[keep]], back.reshape(-1, 3)


class Solid:
    """The finished clay: its skin, and the light on it."""
    def __init__(s, clay, floor=0.):
        from skimage.measure import marching_cubes
        F = ndimage.gaussian_filter(np.clip(clay.F, -4 * clay.h, 4 * clay.h), .65); s.F, s.o, s.h = F, clay.o, clay.h
        if floor is not None: l = int(round((floor - clay.o[2]) / clay.h)); F[:, :, :l] = 4 * s.h
        for i in range(3): e = [slice(None)] * 3; e[i] = [0, -1]; F[tuple(e)] = 4 * s.h
        lab, n = ndimage.label(F < 0)
        if n > 1: sizes = np.bincount(lab.ravel())[1:]; F[(lab > 0) & (lab != 1 + sizes.argmax())] = 4 * s.h; print('   loose bits', sorted(sizes)[-6:-1][::-1])
        V, T, _, _ = marching_cubes(F, 0.); s.V, s.T = V.astype(float) * s.h + s.o, T[:, ::-1].astype(np.int64)
        if (np.einsum('ij,ij->i', s.V[s.T[:, 0]], np.cross(s.V[s.T[:, 1]], s.V[s.T[:, 2]])).sum()) < 0: s.T = s.T[:, ::-1].copy()
        k = 2 if F.size > 9e6 else 1; G = F[::k, ::k, ::k] if k == 1 else ndimage.minimum_filter(F, 2)[::k, ::k, ::k]; s.D = ndimage.distance_transform_edt(G > 0).astype(np.float32); s.k = k; s.rays = ball_of(160); s.keen = clay.keen
    def care(s):
        """How much each corner of the fine skin matters: little where nobody can look in, much in faces."""
        N = s.slope(s.V); all_, s.rays = s.rays, ball_of(64); W = .06 + np.clip(s.light(s.V, N), 0, .6); s.rays = all_; s.looks = np.c_[N, (W - .06) * 2]
        for c, r, w in s.keen: d = np.linalg.norm((s.V - c) / r, axis=1); W *= 1 + (w - 1) * np.clip(2 - 2 * d, 0, 1)
        return W
    def light(s, P, N): out = np.zeros(len(P)); _open(s.D, s.o, s.h * s.k, P, N, s.rays, out); return out
    def slope(s, P): out = np.zeros((len(P), 3)); _slope(s.F, s.o, s.h, P, out); return out
    def bake(s, V, T, limit):
        """Corners, triangles, and for each corner the normal and openness that, spread over the triangles, come closest to those of the fine skin."""
        X, J = creased(V, T, limit); n, a = faces(X, J); C = np.zeros((len(X), 3)); np.add.at(C, J.ravel(), np.repeat(n * a[:, None], 3, 0)); C /= np.maximum(np.linalg.norm(C, axis=1), 1e-12)[:, None]
        g = 5; B = np.array([(i + 1 / 3, j + 1 / 3) for i in range(g) for j in range(g - i)]) / g; B = np.c_[B, 1 - B.sum(1)]; m = len(B); rows = np.arange(len(J) * m); at = np.einsum('mk,tkx->tmx', B, X[J]).reshape(-1, 3); D = np.einsum('mk,tkx->tmx', B, C[J]).reshape(-1, 3) + np.repeat(n, m, 0); D /= np.linalg.norm(D, axis=1)[:, None]
        reach = s.h * 6; t = np.zeros(len(at)); best = np.full(len(at), 9.); last = None
        for u in np.linspace(-reach, reach, 25):   # the crossing nearest to the thinned skin
            f = np.zeros(len(at)); _look(s.F, s.o, s.h, at + D * u, f)
            if last is not None: hit = (last <= 0) & (f > 0); z = u - (reach / 12) * f / np.maximum(f - last, 1e-9); better = hit & (np.abs(z) < best); t[better] = z[better]; best[better] = np.abs(z[better])
            last = f
        P = at + D * t[:, None]; N = s.slope(P); bad = (np.einsum('ij,ij->i', N, D) < -.2) | (best > 8); N[bad] = np.repeat(n, m, 0)[bad]; L = s.light(P, N)
        w = np.sqrt(np.repeat(a, m) / a.sum()); M = sparse.csr_matrix((np.tile(B, (len(J), 1)).ravel() * np.repeat(w, 3), (np.repeat(rows, 3), np.repeat(J, m, 0).reshape(-1))), (len(at), len(X))); S = (M.T @ M).tocsc(); e = .06; d = S.diagonal() * e + 1e-9
        R = M.T @ (np.c_[N, L] * w[:, None]) + np.c_[C, np.bincount(J.ravel(), np.repeat(np.bincount(np.repeat(np.arange(len(J)), m), L) / m, 3) * np.repeat(a, 3), len(X)) / np.maximum(np.bincount(J.ravel(), np.repeat(a, 3), len(X)), 1e-12)] * d[:, None]
        Y = np.column_stack([spsolve(S + sparse.diags(d), R[:, i]) for i in range(4)]); N = Y[:, :3] / np.maximum(np.linalg.norm(Y[:, :3], axis=1), 1e-9)[:, None]; return X, J, N, np.clip(Y[:, 3], 0, 1)


@fast
def _look(F, o, h, P, out):
    for q in nb.prange(len(P)): out[q] = look(F, o, h, P[q, 0], P[q, 1], P[q, 2])


# ---- packing

FINE, EVEN, LIGHT = 32, 16, 20   # places are kept in steps of 32 / 32767 of the reach, how normals stray in steps of 1 / 16, openness in 1 / 20


def walk(T, n):
    """Triangles in the order of a walk from edge to edge, corners in the order they are met. Tells how the next triangle hangs on the last waiting edge a-b: 0 a new corner, 1 the corner the
    waiting edge after b leads to, 2 the one the edge before a comes from, 3 no triangle there, 4 a corner given by its number. When no edge waits, three corners start anew (0 or 4)."""
    left = {}; 
    for t, (a, b, c) in enumerate(T.tolist()): left[a, b] = (t, c); left[b, c] = (t, a); left[c, a] = (t, b)
    done = np.zeros(len(T), bool); new = np.full(n, -1); order, ops, far, out, guess = [], [], [], [], []; after, before, wait, stack = {}, {}, set(), []
    def corner(c, g=None):
        if new[c] < 0: new[c] = len(order); order.append(c); guess.append(g); return 0
        return 4
    def wants(a, b, d):   # an edge that waits for a triangle a, b, c
        wait.add((a, b)); after[a] = b; before[b] = a; stack.append((a, b, d))
    def side(a, b, c):   # the edge a-b of a triangle just laid, c its third corner
        if (a, b) in wait: wait.discard((a, b))
        else: wants(b, a, c)
    first = 0
    while True:
        while stack:
            a, b, d = stack.pop()
            if (a, b) not in wait: continue
            t, c = left.get((a, b), (-1, -1))
            if t < 0 or done[t]: ops.append(3); wait.discard((a, b)); continue
            op = 0 if new[c] < 0 else 1 if after.get(b) == c and (b, c) in wait else 2 if before.get(a) == c and (c, a) in wait else 4; ops.append(op)
            if op == 0: corner(c, (a, b, d))
            if op == 4: far.append(len(order) - 1 - new[c])
            done[t] = True; out.append((a, b, c)); wait.discard((a, b)); side(b, c, a); side(c, a, b)
        while first < len(T) and done[first]: first += 1
        if first == len(T): break
        t = first; done[t] = True; a, b, c = T[t].tolist()
        for i, v in enumerate((a, b, c)):
            op = corner(v, (order[-1],) if order else None); ops.append(op)
            if op == 4: far.append(len(order) - 1 - new[v])
        out.append((a, b, c)); side(a, b, c); side(b, c, a); side(c, a, b)
    return np.array(order), new[np.array(out)], ops, far, [None if g is None else tuple(int(new[i]) for i in g) for g in guess]


def runs(v):
    """Whole numbers, made positive (0, -1, 1, -2 ...), all low bytes and then all high bytes."""
    v = np.asarray(v, np.int64); z = np.where(v < 0, -2 * v - 1, 2 * v); assert (z < 65536).all(); return (z & 255).astype(np.uint8).tobytes() + (z >> 8).astype(np.uint8).tobytes()


def pack(X, J, N, L, size):
    """A normal is kept as how far it strays from that of the bare triangles: sideways (level) and across."""
    order, J, ops, far, guess = walk(J, len(X)); q = np.round(X[order] / size / FINE).astype(int); N, L = N[order], L[order]; p = np.zeros_like(q)
    for i, g in enumerate(guess): p[i] = 0 if g is None else q[g[0]] if len(g) == 1 else q[g[0]] + q[g[1]] - q[g[2]]
    e = np.cross(q[J[:, 1]] - q[J[:, 0]], q[J[:, 2]] - q[J[:, 0]]).astype(float); C = np.zeros((len(q), 3)); np.add.at(C, J.ravel(), np.repeat(e, 3, 0)); C /= np.maximum(np.linalg.norm(C, axis=1), 1e-9)[:, None]
    u = np.stack([-C[:, 1], C[:, 0], 0 * C[:, 0]], 1); flat = np.hypot(C[:, 0], C[:, 1]) < .02; u[flat] = (1, 0, 0); u /= np.linalg.norm(u, axis=1)[:, None]; v = np.cross(C, u); a, b = np.einsum('ij,ij->i', N, u), np.einsum('ij,ij->i', N, v); m = np.maximum(np.hypot(a, b), 1e-9); m = np.where(np.einsum('ij,ij->i', N, C) < 0, 1, np.minimum(m, 1)) / m
    tilt = np.round(np.r_[a * m, b * m] * EVEN).astype(np.int8); l = np.round(L * LIGHT).astype(int); raw = np.r_[len(ops), len(far)].astype('<u2').tobytes() + bytes(ops) + runs(far) + runs((q - p).T.ravel()) + tilt.tobytes() + np.diff(l, prepend=0).astype(np.int8).tobytes()
    z = zlib.compressobj(9, zlib.DEFLATED, -15, 9); data = z.compress(raw) + z.flush(); return {'n': len(q), 't': len(J), 'data': base64.b64encode(data).decode()}


# ---- anatomy

def pleats(n, seed=0, deep=.5, even=.35, m=720):
    """Heights 0 to 1 around a robe: n round ridges with narrow furrows between, no two alike."""
    r = np.random.default_rng(seed); w = 1 + even * r.uniform(-1, 1, n); e = np.r_[0, np.cumsum(w)] / w.sum(); a = np.arange(m) / m; i = np.searchsorted(e, a, 'right') - 1; f = (a - e[i]) / (e[i + 1] - e[i]); top = 1 - deep * r.uniform(0, 1, n); return np.sqrt(np.clip(1 - (2 * f - 1) ** 2, 0, 1)) * top[i]


def trace(clay, P, flow, long, steps=9, wave=0., turns=1., seed=0, lift=0.):
    """Lines that start at P and run over the skin where flow(P) sends them, swaying a little. Returns steps x points x 3."""
    r = np.random.default_rng(seed); P = np.asarray(P, float).copy(); long = np.broadcast_to(np.asarray(long, float), len(P)); phase = r.uniform(0, 2 * np.pi, len(P)); out = []; f = np.zeros(len(P)); n = np.zeros((len(P), 3))
    for i in range(steps):
        for _ in range(3): _slope(clay.F, clay.o, clay.h, P, n); _look(clay.F, clay.o, clay.h, P, f); P -= n * np.clip(f, -.1, .1)[:, None]
        out.append(P + n * lift); d = flow(P); d = d - np.einsum('ij,ij->i', d, n)[:, None] * n; d /= np.maximum(np.linalg.norm(d, axis=1), 1e-6)[:, None]; d = d + np.cross(n, d) * (wave * np.sin(phase + i / (steps - 1) * turns * 2 * np.pi))[:, None]; P = P + d * (long / (steps - 1))[:, None]
    return np.array(out)


def locks(clay, P, flow, long, r, wave=.6, turns=1., seed=0, k=.004, flat=1.6, steps=8, lift=0.):
    """Strands of hair, each a thin limb that swells and tapers, half sunk in the skin."""
    L = trace(clay, P, flow, long, steps, wave, turns, seed, lift); q = np.linspace(0, 1, steps); w = np.interp(q, [0, .25, .6, 1], [.55, 1, .9, .15]); n = np.zeros((L.shape[1], 3)); _slope(clay.F, clay.o, clay.h, L[steps // 2].copy(), n)
    for i in range(L.shape[1]): clay.limb(L[:, i], w * (r if np.isscalar(r) else r[i]), k, (n[i], flat), n=2)


class Frame:
    """A place with its own right, back and up and its own unit, to build in."""
    def __init__(s, at, size, M=None): s.at, s.k, s.M = A(*at), size, np.eye(3) if M is None else M
    def __call__(s, *p): return s.at + s.k * (s.M.T @ A(*p))
    def way(s, *p): return s.M.T @ A(*p)


def head(c, at, H, M, woman=False, beard=False, hair='bun', seed=1):
    """A head H high from chin to crown around its middle `at`; eyes on the middle line, face to its own -y."""
    f = Frame(at, H, M); c.keen.append((f(0, -.25, 0), .6 * H, 25)); b = lambda p, r, k=.05, cut=False, N=None: c.ball(f(*p), np.array(r) * H, k * H, M if N is None else N @ M, cut); l = lambda P, R, k=.03, **o: c.limb([f(*p) for p in P], np.asarray(R) * H, k * H, **o); w = .93 if woman else 1.
    rng = np.random.default_rng(seed)
    if hair == 'bun':   # parted in the middle, waves drawn back over the ears into a knot
        b((0, .09, .16), (.355, .43, .375), .02); b((0, -.36, .02), (.23, .17, .27), .03, True); b((0, .52, .06), (.16, .16, .15), .05)
        for s in (-1, 1):
            b((s * .27, -.05, .08), (.10, .22, .17), .05)
            for i in range(9):
                a = i / 8; P = [f(s * .015, -.31 + a * .30, .39 + a * .10), f(s * (.17 + .02 * a), -.285 + a * .28, .27 + .16 * a), f(s * (.31 + .03 * a), -.10 + a * .22, .10 + .18 * a), f(s * (.24 + .06 * a), .26 + a * .08, .04 + .16 * a), f(s * .05, .47, .06 + .08 * a)]; c.press(P, .055 * H, (.038 if i % 2 == 0 else -.034) * H, n=5)
    if hair == 'curls':
        b((0, .08, .15), (.35, .44, .38), .02); q = ball_of(180); q = q[(q[:, 2] > -.35 + .55 * np.maximum(0, -q[:, 1])) & ~((q[:, 1] < -.55) & (q[:, 2] < .55))]
        for v in q: b(tuple(A(0, .08, .14) + v * A(.345, .43, .37) + rng.normal(0, .008, 3)), [.07 + .015 * rng.uniform()] * 3, .015)
    b((0, .06, .13), (.315, .41, .36)); b((0, -.10, -.06), (.265 * w, .29, .36), .08); b((0, -.13, -.27), (.235 * w, .225, .2), .08); b((0, -.285, -.415), (.095, .08, .075), .07)
    for s in (-1, 1):
        b((s * .165, -.225, -.115), (.085, .085, .065), .07); b((s * .13, -.20, -.25), (.12, .10, .14), .08); b((s * .135, -.400, -.002), (.092, .085, .050), .025, True); l([(s * .05, -.345, .06), (s * .13, -.355, .095), (s * .225, -.26, .055)], [.032, .036 if not woman else .028, .022], .04)
        b((s * .135, -.272, -.006), (.062, .068, .044), .006); l([(s * .06, -.325, .012), (s * .135, -.342, .042), (s * .21, -.29, .008)], [.016, .021, .014], .008); b((s * .04, -.395, -.185), (.034, .045, .03), .02); b((s * .315, .02, -.03), (.03, .07, .10), .02)
    l([(0, -.335, .06), (0, -.395, -.06), (0, -.435, -.15)], [.036, .038, .052], .035); l([(-.085, -.325, -.302), (-.03, -.375, -.282), (0, -.374, -.288), (.03, -.375, -.282), (.085, -.325, -.302)], [.010, .024, .023, .024, .010], .012); l([(-.065, -.325, -.338), (0, -.362, -.345), (.065, -.325, -.338)], [.012, .032, .012], .012)
    c.press([f(-.105, -.33, -.318), f(0, -.395, -.312), f(.105, -.33, -.318)], .022 * H, -.040 * H); c.press([f(-.05, -.36, -.385), f(.05, -.36, -.385)], .035 * H, -.02 * H)
    if beard:
        b((0, -.20, -.42), (.215, .20, .22), .05); b((0, -.22, -.62), (.14, .14, .16), .06); l([(-.13, -.32, -.33), (-.05, -.385, -.255), (0, -.375, -.25), (.05, -.385, -.255), (.13, -.32, -.33)], [.025, .042, .03, .042, .025], .01); b((0, -.385, -.325), (.05, .03, .016), .01)
        for _ in range(34): a = rng.uniform(-1.25, 1.25); t = rng.uniform(0, 1); b((.235 * np.sin(a) * (1 - .35 * t) + rng.normal(0, .008), -.19 - .20 * np.cos(a) * (1 - .15 * t), -.30 - .32 * t + .10 * (1 - np.cos(a))), (.045, .045, .07), .012)
    return f


def palm(d, p):
    """How a hand is set whose fingers point along d and whose palm looks to p."""
    u = -unit(d); b = -unit(A(*p) - u * (A(*p) @ u)); return np.vstack([np.cross(b, u), b, u])


def hand(c, wrist, H, M, curl=.4, spread=.12, side=1):
    """A hand from the wrist along its own -z, palm to its own -y, thumb to its own x * side. curl 0 = flat, 1 = a fist."""
    f = Frame(wrist, H, M); c.ball(f(0, .01, -.21), np.array([.165, .075, .21]) * H, .06 * H, M)
    for i in range(4):
        x = (.115 - .078 * i) * side; a = curl * 1.5; l = [.32, .37, .345, .27][i]; p = A(x, 0, -.36); q = [p]
        for j, m in enumerate((.45, .32, .23)): b = a * (.35 + j * .75); g = spread * (1.5 - i) * side * .8; p = p + l * m * A(np.sin(g), -np.sin(min(b, 2.9)), -np.cos(min(b, 2.9))); q.append(p)
        c.limb([f(*v) for v in q], np.array([.046, .043, .038, .030]) * H, .012 * H, n=3)
    c.limb([f(.11 * side, -.02, -.10), f(.21 * side, -.07 - .05 * curl, -.24), f((.22 - .10 * curl) * side, -.11 - .12 * curl, -.36)], np.array([.06, .052, .036]) * H, .03 * H)
    return f


def arm(c, S, E, W, H, bulk=1., k=.08):
    """From shoulder over elbow to wrist, bare."""
    S, E, W = A(*S), A(*E), A(*W); u, v = unit(E - S), unit(W - E); L, m = np.linalg.norm(E - S), np.linalg.norm(W - E); n = unit(np.cross(u, v)) if np.linalg.norm(np.cross(u, v)) > .05 else A(1, 0, 0); front = unit(np.cross(n, u))
    c.limb([S, S + u * L * .35, S + u * L * .75, E], np.array([.27, .235, .20, .165]) * H * bulk, k * H); c.ball(S + u * .22 * H, A(.30, .30, .40) * H * bulk, k * H, along(u)); c.ball(S + u * L * .52 + front * .09 * H * bulk, A(.165, .165, .42) * H * bulk, .06 * H, along(u)); c.ball(S + u * L * .52 - front * .09 * H * bulk, A(.165, .165, .46) * H * bulk, .06 * H, along(u))
    c.limb([E, E + v * m * .28, E + v * m * .7, W], np.array([.17, .20, .135, .105]) * H * bulk ** .6, .06 * H); return along(v)


def leg(c, P, K, B, toe, H, bulk=1., bare=True):
    """From hip over knee to ankle; toe is where the foot points."""
    P, K, B = A(*P), A(*K), A(*B); u, v = unit(K - P), unit(B - K); L, m = np.linalg.norm(K - P), np.linalg.norm(B - K); t = unit(toe); fore = unit(t - u * (t @ u)); back = -unit(t - v * (t @ v)); side = np.cross(fore, u)
    c.limb([P, P + u * L * .35, P + u * L * .8, K], np.array([.44, .41, .29, .235]) * H * bulk, .12 * H); c.ball(K + fore * .07 * H, np.full(3, .19) * H * bulk ** .5, .06 * H)
    c.limb([K, K + v * m * .3, K + v * m * .75, B], np.array([.225, .23, .155, .12]) * H * bulk ** .5, .08 * H); c.ball(K + v * m * .30 + back * .10 * H, A(.20, .20, .50) * H * bulk ** .6, .08 * H, along(v))
    if bare:
        for s in (-1, 1): c.ball(K - u * .55 * H + side * s * .17 * H + fore * .10 * H, A(.15, .15, .42) * H * bulk, .07 * H, along(u)); c.ball(B + np.cross(t, A(0, 0, 1)) * s * .10 * H, np.full(3, .065) * H, .04 * H)
        c.ball(P + u * L * .45 + fore * .15 * H, A(.24, .22, .85) * H * bulk, .10 * H, along(u))
    foot(c, B, t, H)


def foot(c, B, t, H):
    s = np.cross(t, A(0, 0, 1)); d = A(0, 0, -1); f = lambda a, b, h: B + (t * a + s * b + d * h) * H; c.limb([f(-.16, 0, .16), f(.12, 0, .10), f(.42, 0, .20)], np.array([.13, .15, .11]) * H, .06 * H); c.ball(f(.5, 0, .235), A(.20, .24, .085) * H, .05 * H, np.vstack([s, -t, -d]))
    for i in range(5): x = .15 - .075 * i; c.limb([f(.58, x, .235), f(.80 - .035 * i - .02 * (i == 0), x * 1.05, .25)], np.array([.055 if i == 0 else .042, .05 if i == 0 else .036]) * H, .012 * H)


def torso(c, hip, chest, neck, H, turn_hip, turn_chest, bulk=1.):
    """A bare man's trunk between the middle of the hips, of the ribs, and the pit of the neck. The turns say how hips and ribs are set."""
    h, r = Frame(hip, H, turn_hip), Frame(chest, H, turn_chest); b = lambda f, p, q, k=.12: c.ball(f(*p), np.array(q) * H * A(bulk, bulk, 1), k * H, f.M); mid = lambda x, y, t: r(x, y, -.35) * (1 - t) + h(x, y, .25) * t
    b(h, (0, .03, 0), (.66, .45, .50)); b(r, (0, .04, .02), (.78, .53, .92), .1); c.limb([h(0, 0, .2), mid(0, -.02, .5), r(0, 0, -.3)], np.array([.64, .63, .68]) * H * bulk, .25 * H, (turn_hip[1], 1.35)); b(r, (0, .12, .52), (.88, .34, .36), .16)
    for s in (-1, 1):
        b(r, (s * .36, -.33, .30), (.42, .22, .30), .10); b(r, (s * .60, .10, -.05), (.24, .40, .72), .16); b(h, (s * .38, .30, -.18), (.36, .36, .42), .12); b(h, (s * .60, .02, .24), (.18, .36, .20), .10); c.limb([r(s * .10, .10, 1.12), r(s * .45, .10, .92), r(s * .84, .08, .74)], np.array([.19, .21, .20]) * H * bulk, .16 * H)
        c.press([r(s * .03, -.60, .10), r(s * .35, -.56, .02), r(s * .72, -.30, .22)], .09 * H, -.06 * H); c.press([r(s * .06, -.58, -.22), r(s * .32, -.50, -.45), r(s * .60, -.30, -.75)], .09 * H, -.05 * H); c.press([mid(s * .33, -.50, .1), mid(s * .36, -.48, .6), h(s * .30, -.46, .05)], .08 * H, -.04 * H); c.press([h(s * .68, -.28, .22), h(s * .42, -.44, .02), h(s * .12, -.46, -.30)], .08 * H, -.06 * H)
        for t in (.12, .45, .8): c.press([mid(s * .02, -.58, t), mid(s * .30, -.52, t)], .06 * H, -.03 * H)
    c.press([r(0, -.60, .55), r(0, -.60, 0), mid(0, -.56, .3), h(0, -.5, .1)], .07 * H, -.05 * H); c.limb([r(0, .10, .7), neck], np.array([.34, .24]) * H, .14 * H); return h, r


# ---- the figures

def lion(h=.0145):
    """Patience and Fortitude: a heavy, upright head, a mane that hangs like a curtain to the slab, the haunch as high as the back."""
    c = Clay((-.80, -1.78, -.02), (.80, 1.78, 1.92), h); T = .13; both = (-1, 1)
    c.ball((0, .45, .52), (.36, .95, .36), .1); c.ball((0, -.10, .56), (.41, .55, .40), .12); c.ball((0, .10, .80), (.13, .95, .10), .14); c.ball((0, 1.22, .52), (.36, .44, .40), .14); c.ball((0, -.45, .62), (.40, .42, .46), .1)
    for s in both:
        # foreleg: shoulder, elbow on the slab, paw
        c.ball((s * .34, -.28, .62), (.17, .34, .36), .10, turn(0, 16)); c.limb([(s * .40, -.40, .62), (s * .45, -.10, .28)], [.17, .15], .09); c.limb([(s * .46, -.08, .27), (s * .44, -.55, .30), (s * .40, -1.05, .245), (s * .385, -1.34, .225)], [.135, .145, .112, .098], .04); c.ball((s * .47, .02, .235), (.10, .13, .10), .05)
        c.press([(s * .60, -.15, .36), (s * .57, -.60, .31), (s * .50, -1.05, .27)], .055, -.018); c.ball((s * .385, -1.44, .235), (.145, .16, .115), .04)
        for i in range(4): x = s * .385 + (i - 1.5) * .076; e = .03 * abs(i - 1.5); c.limb([(x, -1.42 + e, .305), (x * 1.0, -1.58 + e, .285), (x, -1.655 + e, .185)], [.036, .049, .042], .010)
        # flank, haunch, knee, hind foot
        for i in range(4): c.press([(s * .30, .02 + i * .14, .80), (s * .42, .05 + i * .14, .60), (s * .38, -.02 + i * .14, .38)], .055, .011)
        c.ball((s * .34, 1.20, .54), (.19, .40, .40), .07); c.limb([(s * .36, 1.38, .72), (s * .43, 1.02, .70), (s * .46, .92, .52)], [.17, .15, .13], .07); c.limb([(s * .46, .94, .60), (s * .49, 1.18, .36), (s * .47, 1.48, .20)], [.135, .125, .08], .05)
        c.press([(s * .42, 1.22, .90), (s * .56, 1.26, .62), (s * .56, 1.40, .36)], .07, -.028); c.press([(s * .33, .76, .84), (s * .42, .80, .60), (s * .44, .78, .36)], .08, -.035)
        c.limb([(s * .48, 1.52, .21), (s * .52, 1.15, .20), (s * .54, .80, .20)], [.085, .078, .075], .03); c.ball((s * .545, .70, .205), (.115, .13, .085), .03)
        for i in range(4): x = s * .545 + (i - 1.5) * .058; c.limb([(x, .70, .24), (x, .585, .235), (x, .54, .175)], [.032, .040, .034], .008)
    # the clay under the mane, then the head
    c.limb([(0, -.18, .98), (0, -.42, 1.30)], [.36, .34], .1); c.ball((0, -.42, 1.24), (.41, .34, .42), .08); c.limb([(0, -.46, 1.02), (0, -.50, .70), (0, -.50, .40)], [.34, .37, .40], .10, ((0, 1, 0), 1.18)); c.ball((0, -.05, .88), (.36, .36, .30), .12); c.ball((0, -.22, 1.22), (.34, .29, .42), .08); c.ball((0, -.42, 1.50), (.27, .27, .19), .06)
    c.ball((0, -.62, 1.36), (.225, .23, .235), .05); c.limb([(0, -.70, 1.25), (0, -.87, 1.215)], [.18, .145], .05)
    c.limb([(0, -.70, 1.470), (0, -.86, 1.385), (0, -.965, 1.300)], [.10, .088, .080], .03, ((0, .5, 1), 1.5)); c.ball((0, -.975, 1.275), (.100, .045, .052), .018)
    for s in both:
        c.ball((s * .080, -.905, 1.170), (.092, .095, .080), .018); c.ball((s * .150, -.800, 1.385), (.052, .070, .038), .03, cut=True); c.ball((s * .142, -.742, 1.385), (.044, .042, .034), .006); c.limb([(s * .07, -.835, 1.435), (s * .15, -.795, 1.445), (s * .215, -.68, 1.395)], [.032, .040, .028], .03); c.limb([(s * .10, -.80, 1.352), (s * .145, -.785, 1.345), (s * .19, -.73, 1.365)], [.012, .015, .011], .01)
        c.ball((s * .165, -.70, 1.26), (.075, .10, .10), .05); c.press([(s * .040, -1.02, 1.258), (s * .075, -1.00, 1.27)], .024, -.028); c.press([(s * .10, -.94, 1.30), (s * .155, -.84, 1.20), (s * .15, -.80, 1.09)], .035, -.016)
    c.limb([(-.125, -.80, 1.065), (0, -.880, 1.050), (.125, -.80, 1.065)], [.048, .072, .048], .02); c.ball((0, -.87, 1.00), (.085, .075, .065), .03); c.press([(0, -1.03, 1.245), (0, -1.00, 1.16)], .02, -.026)
    c.press([(-.20, -.80, 1.080), (-.10, -.93, 1.105), (0, -.98, 1.128), (.10, -.93, 1.105), (.20, -.80, 1.080)], .034, -.055)
    # the mane, lowest layer first: long locks away from the face, down the neck and in towards the breast
    def flow(P):
        d = P - A(0, -.70, 1.34); r = np.hypot(d[:, 0], d[:, 2]); near = np.clip(1.5 - r / .34, 0, 1) * (P[:, 1] < -.30); o = np.c_[d[:, 0] / r, 0 * r + .9, d[:, 2] / r]
        low = np.c_[np.where(P[:, 1] < -.55, -.35, .15) * P[:, 0] / .4, np.clip((P[:, 1] + .42) * 1.6, -.45, .55), 0 * r - 1]; return o * near[:, None] + low * (1 - near[:, None])
    def ring(m, x, y, z, rx, rz, a0, a1, long, r, seed, wave=.42, lift=.010, k=.012): a = np.linspace(a0, a1, m) + np.random.default_rng(seed).uniform(-.05, .05, m); P = np.c_[x + np.sin(a) * rx, np.full(m, y), z + np.cos(a) * rz]; locks(c, P, flow, long, r, wave, .9, seed, k, 1.45, 10, lift)
    ring(6, 0, -.10, 1.05, .40, .10, -1.5, 1.5, .44, .078, 2); ring(13, 0, -.34, 1.18, .42, .40, -2.2, 2.2, .78, .080, 3); ring(8, 0, -.80, .84, .34, .04, -1.7, 1.7, .56, .078, 1, .5); ring(13, 0, -.52, 1.24, .38, .34, -2.35, 2.35, .84, .076, 4)
    ring(6, 0, -.80, .98, .23, .02, -1.4, 1.4, .62, .070, 7, .5)
    for s in both: c.ball((s * .245, -.47, 1.535), (.088, .055, .075), .02, turn(s * -30, 0, s * 35)); c.ball((s * .250, -.525, 1.53), (.054, .045, .046), .012, turn(s * -30, 0, s * 35), True)
    ring(14, 0, -.64, 1.34, .29, .27, -2.5, 2.5, .68, .062, 5, .40, .010); ring(6, 0, -.70, 1.34, .20, .20, -.95, .95, .42, .054, 6, .5, .014)
    # tail, slab
    c.limb([(.05, 1.58, .40), (.30, 1.67, .24), (.52, 1.60, .185), (.66, 1.30, .18), (.69, .98, .18)], [.075, .062, .052, .046, .042], .02); c.ball((.69, .88, .195), (.06, .13, .062), .02)
    c.slab((0, 0, T / 2), (.76, 1.70, T / 2), .004); c.keen = [(A(0, -.85, 1.25), .42, 14), (A(0, -.5, 1.2), .8, 3), (A(-.38, -1.5, .25), .3, 7), (A(.38, -1.5, .25), .3, 7)]; return Solid(c)


def wing(c, S, E, W, d0, d1, L0, L1, w, n=(0, 1, 0), hands=9, arms=6):
    """A spread wing: shoulder, elbow, wrist; its longest feathers fan out from the way d0 (tip) to d1 (body), L0 to L1 long and w wide, in three rows, the short ones in front."""
    S, E, W, d0, d1, n = A(*S), A(*E), A(*W), unit(d0), unit(d1), unit(n)
    for share, wide, front in ((1., 1., 0.), (.60, .95, .5), (.32, .85, .95)):
        for i in range(hands + arms):
            t = min(i / (hands - 1), 1); q = max(i - hands + 1, 0) / arms; d = unit(d0 * (1 - t) ** 1.2 + d1 * t); p = W + (E - W) * min(t * .5 + q, 1) + (S - E) * max(q - .5, 0) * 1.6; L = (L0 * (1 - t) + L1 * t) * share * (1 - .15 * q); o = n * w * (.05 * i - .9 * front)
            c.limb([p + o, p + d * L * .55 + o, p + d * L + o], np.array([.8, 1.05, .55]) * w * wide, .12 * w, (n, 2.4), n=4)
    c.limb([S, E, W, W + d0 * L0 * .30], np.array([2.1, 1.75, 1.35, .7]) * w, .5 * w, (n, 1.35))


def eagle_at(c, f, look_=0, tail=True, legs=True):
    """The body of an eagle one unit from the talons to the shoulders, built in a frame."""
    H, M = f.k, f.M; b = lambda p, r, k=.05, N=None, cut=False: c.ball(f(*p), np.array(r) * H, k * H, M if N is None else N @ M, cut); l = lambda P, R, k=.03, flat=None, **o: c.limb([f(*p) for p in P], np.asarray(R) * H, k * H, None if flat is None else (f.way(*flat[0]), flat[1]), **o)
    b((0, .05, .62), (.25, .24, .44), .05, turn(0, -12)); b((0, -.06, .78), (.25, .22, .30), .06); l([(0, .0, .95), (0, -.02, 1.12), (0, -.03, 1.26)], [.20, .145, .115], .06)
    if legs:
        for s in (-1, 1):
            l([(s * .13, 0, .45), (s * .15, -.05, .22), (s * .15, -.03, .09)], [.13, .095, .05], .03); l([(s * .15, -.03, .12), (s * .15, -.03, .0)], [.036, .036], .01)
            for a in (-.45, 0, .45): x = s * .15 + np.sin(a) * .17; l([(s * .15, -.05, .02), ((s * .15 + x) / 2, -.13, .035), (x, -.05 - np.cos(a) * .17, -.02), (x, -.05 - np.cos(a) * .20, -.075)], [.035, .032, .028, .008], .01)
    if tail:
        for i in (-3, 3, -2, 2, -1, 1, 0): l([(i * .02, .20, .38), (i * .065, .30, .05), (i * .10, .34, -.22 + abs(i) * .025)], [.05, .062, .045], .004, ((0, 1, .2), 2.2), n=3)
    rng = np.random.default_rng(3)
    for r, z in enumerate(np.linspace(.32, 1.02, 8)):   # breast feathers, from below up
        for i in range(7): a = (i - 3 + .5 * (r % 2)) * .42; p = f(np.sin(a) * .23, -np.cos(a) * .20 + .0, z); q = c.onto(p - f.way(np.sin(a), -np.cos(a), 0) * -.4 * H, f.way(-np.sin(a), np.cos(a), 0), H * 2); (c.ball(q[0], A(.055, .022, .075) * H, .008 * H, turn(np.degrees(a), 18) @ M) if len(q) else None)
    eagle_head(c, Frame(f(0, -.03, 1.33), H, turn(look_) @ M))


def eagle_head(c, g):
    c.keen.append((g(0, -.1, 0), .25 * g.k, 8))
    H = g.k; hb = lambda p, r, k=.02, cut=False: c.ball(g(*p), np.array(r) * H, k * H, g.M, cut)
    hb((0, -.02, .02), (.105, .145, .10), .05); hb((0, -.12, .035), (.075, .10, .055), .03); c.limb([g(0, -.15, .02), g(0, -.24, .015), g(0, -.285, -.03), g(0, -.28, -.085)], np.array([.058, .050, .034, .008]) * H, .01 * H); c.limb([g(0, -.13, -.035), g(0, -.22, -.045)], np.array([.04, .02]) * H, .01 * H)
    for s in (-1, 1): hb((s * .085, -.115, .02), (.03, .035, .022), .01, True); hb((s * .068, -.105, .018), (.022, .026, .018), .004); c.limb([g(s * .045, -.17, .055), g(s * .09, -.09, .055), g(s * .09, -.01, .045)], np.array([.018, .022, .012]) * H, .01 * H)


def eagle(h=.02):
    c = Clay((-2.12, -.75, -.02), (2.12, .75, 2.9), h); f = Frame((0, 0, .78), 1.12); c.ball((0, 0, .40), .40, .01)
    for s in (-1, 1): wing(c, (s * .20, .10, 1.78), (s * .62, .14, 2.12), (s * 1.06, .10, 2.42), (s, -.05, .10), (s * .22, .03, -1), 1.0, .92, .082)
    eagle_at(c, f, -65); return Solid(c)


def robe(c, H, rows, seed, n=24, deep=.45, even=.35): c.loft(rows, .05 * H, pleats(n, seed, deep, even)); return c


def around(rows, net):
    """Points of cloth laid round a robe: net gives for each an angle (0 = in front, growing to the viewer's right), a height, and how far off the robe it hangs."""
    Z = [r[0] for r in rows]; out = []
    for p in net:
        out.append([])
        for a, z, off in p: q = [np.interp(z, Z, [r[i] for r in rows]) for i in (1, 2, 3, 4, 5)]; a = np.radians(a); out[-1].append((q[0] + np.sin(a) * (q[2] + off), q[1] - np.cos(a) * ((q[3] if np.cos(a) > 0 else q[4]) + off), z))
    return out


def robed(h=.0115):
    H = .425; c = Clay((-.62, -.60, -.01), (.62, .5, 3.05), h); c.slab((0, 0, .035), (.42, .37, .035), .005); R = [(.05, 0, .02, .36, .30, .27, .06), (.35, 0, .02, .315, .26, .24, .055), (.95, .01, .01, .285, .235, .23, .05), (1.45, .02, 0, .285, .215, .225, .04), (1.80, .01, 0, .235, .18, .185, .03), (1.95, 0, 0, .228, .175, .175, .025), (2.15, 0, 0, .255, .195, .18, .025), (2.33, 0, .02, .25, .16, .15, .012), (2.44, 0, .03, .15, .11, .12, 0)]
    robe(c, H, R, 4, 21); c.limb([(-.12, -.04, 1.45), (-.15, -.17, .90), (-.15, -.06, .22)], [.17, .13, .11], .09); foot(c, A(-.15, -.16, .16), unit(A(-.25, -1, 0)), H); foot(c, A(.13, -.13, .16), unit(A(.2, -1, 0)), H)
    for s in (-1, 1): c.ball((s * .11, -.150, 2.13), (.10, .09, .10), .07)
    c.limb([(-.25, .02, 2.33), (0, .04, 2.42), (.25, .02, 2.33)], [.075, .095, .075], .08); c.limb([(0, .03, 2.38), (0, .0, 2.60)], [.105, .09], .06); head(c, (0, -.02, 2.765), H, turn(-12, -8), True); c.limb([(-.12, .05, 2.90), (-.02, -.13, 2.955), (.12, .02, 2.92)], [.02, .032, .02], .015)
    # the cloak: from under her left arm across to the right hip and round the legs, its upper edge rolled
    net = [[(105, 1.98, .05), (107, 1.86, .06), (109, 1.72, .065), (110, 1.55, .06)], [(52, 1.92, .05), (54, 1.68, .06), (57, 1.40, .07), (60, 1.10, .07)], [(6, 1.76, .045), (8, 1.42, .055), (10, 1.05, .065), (12, .70, .07)], [(-45, 1.58, .04), (-45, 1.18, .055), (-42, .78, .06), (-40, .40, .07)], [(-95, 1.50, .035), (-95, 1.12, .045), (-92, .74, .05), (-90, .36, .06)], [(-150, 1.55, .03), (-150, 1.2, .04), (-150, .80, .05), (-150, .40, .05)]]
    c.sheet(around(R, net), .022, .02, 6, .070, 1.5, 6, .3); c.limb([p[0] for p in around(R, net)], [.05, .055, .055, .05, .045, .04], .02)
    S, E, W = A(.255, .02, 2.31), A(.35, -.02, 1.84), A(.12, -.27, 1.96); arm(c, S, E, W, H, .82); hand(c, W, H, along(-unit(W - E)) , .7); c.limb([S, (S + E) / 2, E, E + (0, -.02, -.30), E + (.0, 0, -.75), E + (-.01, .02, -1.0)], [.11, .12, .125, .10, .08, .04], .05)
    for i in range(3): c.press([E + (-.06 + .06 * i, -.10, .02), E + (-.05 + .05 * i, -.12, -.35), E + (-.03 + .03 * i, -.10, -.85)], .035, -.03)
    c.slab((.10, -.30, 2.04), (.11, .025, .155), .004, .005, turn(8, 12, -8))
    S, E, W = A(-.255, .02, 2.31), A(-.345, .03, 1.80), A(-.34, -.10, 1.37); arm(c, S, E, W, H, .80); hand(c, W, H, palm((-.02, -.12, -1), (1, .3, 0)), .35, side=-1); c.limb([S, S + (E - S) * .45], [.115, .105], .04)
    for i in range(3): c.press([S + (.05 - .06 * i, -.11, .03), S + (.02 - .055 * i, -.13, -.12), S + (.0 - .05 * i, -.12, -.24)], .025, -.018)
    return Solid(c)


def robed2(h=.0115):
    H = .42; c = Clay((-.68, -.62, -.01), (.68, .55, 3.05), h); c.slab((0, 0, .035), (.42, .37, .035), .005)
    R = [(.20, 0, .02, .30, .25, .24, .05), (.6, 0, .02, .29, .24, .23, .05), (1.2, 0, .01, .29, .235, .235, .045), (1.65, 0, 0, .28, .215, .22, .035), (2.05, 0, 0, .295, .215, .205, .025), (2.28, 0, .02, .31, .18, .17, .015), (2.43, 0, .03, .19, .12, .13, 0)]; robe(c, H, R, 11, 17, .6)
    for s in (-1, 1): c.limb([(s * .13, .02, .4), (s * .13, .0, .16)], [.075, .055], .03); foot(c, A(s * .13, -.04, .17), unit(A(s * .3, -1, 0)), H)
    c.limb([(-.32, .02, 2.32), (0, .04, 2.42), (.32, .02, 2.32)], [.085, .115, .085], .08); c.limb([(0, .03, 2.38), (0, .0, 2.62)], [.125, .11], .06); head(c, (0, -.03, 2.765), H, turn(14, 0), False, True, 'curls')
    net = [[(120, 2.32, .05), (122, 1.9, .07), (124, 1.45, .08), (126, .95, .08)], [(62, 2.28, .05), (62, 1.78, .06), (64, 1.25, .07), (66, .72, .08)], [(20, 2.02, .05), (18, 1.52, .06), (18, 1.02, .07), (18, .52, .08)], [(-28, 1.68, .05), (-28, 1.25, .06), (-26, .85, .07), (-24, .46, .08)], [(-80, 1.62, .05), (-80, 1.25, .06), (-78, .90, .07), (-76, .55, .08)], [(-140, 1.8, .05), (-140, 1.4, .06), (-140, 1.0, .07), (-140, .6, .08)]]
    c.sheet(around(R, net), .025, .02, 7, .065, 1.4, 3, .3); c.limb([p[0] for p in around(R, net)], [.05, .06, .065, .06, .05, .04], .02)
    S, E, W = A(-.31, .02, 2.30), A(-.40, -.02, 1.80), A(-.14, -.30, 1.96); arm(c, S, E, W, H, .95); hand(c, W, H, along(-unit(W - E)), .5, side=-1); c.limb([S, (S + E) / 2, E, E + (.02, -.05, -.3)], [.115, .13, .13, .08], .05)
    S, E, W = A(.31, .02, 2.30), A(.40, .03, 1.76), A(.40, -.12, 1.34); arm(c, S, E, W, H, 1.); hand(c, W, H, along((-.05, .25, 1)), .6); c.limb([S, (S + E) / 2, E, E + (0, 0, -.35), E + (-.02, 0, -.9)], [.115, .13, .135, .11, .06], .05); c.limb([W + (-.12, -.02, -.10), W + (.14, -.06, -.06)], [.045, .045], .005); return Solid(c)


def seated(h=.018):
    H = .60; c = Clay((-1.25, -1.62, -.01), (1.25, 1.10, 4.65), h); both = (-1, 1)
    c.slab((0, -.15, .12), (1.12, 1.17, .12), .01); c.slab((0, .15, .85), (.95, .62, .65), .02); c.slab((0, .62, 1.9), (.80, .14, 1.55), .03); c.drum((0, .62, 3.35), .56, .14, .02); c.slab((0, .60, 3.36), (.88, .17, .07), .02)
    for s in both: c.slab((s * .88, .0, 1.95), (.13, .66, .10), .02); c.slab((s * .88, -.52, 1.1), (.11, .12, .85), .02); c.drum((s * .88, -.60, 1.93), .17, .14, .01, A([0, 1, 0], [1, 0, 0], [0, 0, 1])); c.ball((s * .88, -.56, .36), (.14, .20, .13), .03); c.drum((s * .88, -.60, 1.93), .10, .20, .01, A([0, 1, 0], [1, 0, 0], [0, 0, 1]), ring=0)
    c.ball((0, .10, 1.85), (.52, .45, .36), .1); c.loft([(1.6, 0, .15, .52, .42, .36, .04), (2.1, 0, .14, .42, .35, .32, .05), (2.35, 0, .12, .385, .31, .28, .04), (2.75, 0, .10, .43, .33, .28, .04), (3.05, 0, .12, .43, .28, .26, .03), (3.26, 0, .14, .25, .17, .18, 0)], .08, pleats(17, 5)); c.limb([(-.36, .1, 2.36), (-.2, -.17, 2.36), (.2, -.17, 2.36), (.36, .1, 2.36)], .045, .02)
    for s, kx, by in ((-1, -.38, -1.0), (1, .36, -.78)): c.limb([(s * .26, .05, 1.84), (kx * .95, -.45, 1.88), (kx, -.82, 1.82)], [.30, .27, .21], .12); c.limb([(kx, -.84, 1.76), (kx, -.92, 1.1), (kx * .95, by, .42)], [.21, .18, .14], .12); foot(c, A(kx, by - .06, .38), unit(A(s * .2, -1, 0)), H)
    # the skirt falls from the lap over both knees and hangs in between
    c.sheet([[(-.56, -.10, 2.16), (-.30, -.24, 2.20), (0, -.22, 2.14), (.28, -.24, 2.20), (.55, -.10, 2.16)], [(-.72, -.55, 2.02), (-.38, -.78, 2.10), (0, -.62, 1.84), (.36, -.78, 2.10), (.70, -.55, 2.02)], [(-.74, -.80, 1.55), (-.40, -1.07, 1.62), (-.02, -.72, 1.30), (.36, -1.06, 1.62), (.70, -.78, 1.55)], [(-.72, -.82, 1.0), (-.42, -1.10, 1.0), (-.04, -.80, .85), (.36, -1.02, 1.0), (.70, -.76, 1.0)], [(-.74, -.88, .42), (-.44, -1.14, .50), (-.06, -.92, .34), (.36, -.98, .50), (.72, -.82, .42)]], .045, .05, 15, .13, .8, 8, .8)
    for i, (a, b) in enumerate(((1.98, 1.62), (1.80, 1.36), (1.60, 1.12), (1.38, .9))): c.fold([(-.36, a), (-.16, b + .08), (.02, b), (.18, b + .06), (.35, a - .02)], [.04, .06, .065, .06, .04], [.03, .07, .075, .07, .03])
    # a cloak over her left shoulder and across the lap
    c.sheet([[(.50, .22, 3.12), (.30, .0, 3.22), (.16, -.04, 3.20)], [(.52, -.05, 2.80), (.34, -.26, 2.85), (.14, -.27, 2.85)], [(.50, -.12, 2.40), (.32, -.27, 2.42), (.08, -.28, 2.42)], [(.56, -.30, 2.12), (.36, -.44, 2.20), (.06, -.38, 2.12)]], .035, .04, 5, .07, .8, 4, .5)
    for s in both: c.ball((s * .165, -.19, 2.80), (.15, .13, .15), .10)
    c.limb([(-.40, .10, 3.06), (0, .12, 3.24), (.40, .10, 3.06)], [.12, .15, .12], .12); c.limb([(0, .10, 3.18), (0, .04, 3.52)], [.15, .125], .08); head(c, (0, .0, 3.80), H, turn(0, -6), True)
    c.limb([(-.24, .0, 4.03), (0, -.22, 4.05), (.24, .0, 4.03)], [.035, .045, .035], .02)
    for i in range(8): a = i * np.pi / 4 + .2; c.slab((np.sin(a) * .235, .03 - np.cos(a) * .25, 4.12), (.055, .03, .07), .01, .02, turn(np.degrees(a)))
    S, E, W = A(-.42, .10, 3.02), A(-.80, .02, 2.40), A(-.86, -.55, 2.16); arm(c, S, E, W, H, .85); hand(c, W, H, palm((-.02, -.9, -.25), (0, .1, -1)), .55, side=-1); c.limb([S, S + (E - S) * .5], [.175, .16], .05)
    S, E, W = A(.42, .10, 3.02), A(.82, -.12, 2.52), A(.93, -.66, 2.86); arm(c, S, E, W, H, .85); hand(c, W, H, palm((.0, -.5, .8), (-1, -.4, 0)), .95, side=1); c.limb([S, S + (E - S) * .5], [.175, .16], .05); c.limb([(.93, -.84, .24), (.93, -.80, 4.40)], [.042, .042], .005); c.ball((.93, -.80, 4.46), (.09, .09, .13), .02); c.drum((.93, -.80, 4.30), .06, .02, .01, A([1, 0, 0], [0, 0, 1], [0, -1, 0]))
    return Solid(c)


def bust(h=.0085):
    H = .42; c = Clay((-.50, -.62, -.01), (.50, .32, 2.03), h); c.slab((0, .12, 1.0), (.30, .14, 1.0), .004); X = A([0, 1, 0], [1, 0, 0], [0, 0, 1])
    # the bracket: a scroll below, a leaf up its front, a girdle of cloth
    c.own(lambda x, y, z: np.maximum(np.maximum(np.abs(x) - (.15 + .10 * np.clip(z / 1.0, 0, 1)), z - .95), np.maximum(.10 - z, -y - np.interp(np.broadcast_to(z, z.shape), [0, .15, .3, .6, .95], [.10, .16, .15, .21, .26]))) * .9, (-.4, -.4, 0), (.4, .1, 1.0), .02); c.drum((0, -.13, .17), .15, .185, .01, X); c.drum((0, -.13, .17), .10, .205, 0, X); c.drum((0, -.13, .17), .045, .225, 0, X)
    c.sheet([[(-.07, -.27, .30), (0, -.31, .28), (.07, -.27, .30)], [(-.17, -.23, .45), (0, -.27, .45), (.17, -.23, .45)], [(-.20, -.24, .65), (0, -.28, .65), (.20, -.24, .65)], [(-.13, -.28, .82), (0, -.33, .83), (.13, -.28, .82)], [(-.05, -.36, .88), (0, -.38, .87), (.05, -.36, .88)]], .018, .01)
    for s in (-1, 1):
        for i in range(4): c.press([(0, -.33, .34 + i * .12), (s * .09, -.32, .44 + i * .11), (s * .18, -.27, .48 + i * .10)], .028, -.022)
    c.press([(0, -.34, .28), (0, -.32, .5), (0, -.33, .7), (0, -.38, .86)], .03, .025)
    c.loft([(.86, 0, -.08, .27, .22, .2, .035), (.98, 0, -.08, .235, .19, .2, .03), (1.12, 0, -.08, .235, .175, .2, .02), (1.22, 0, -.08, .245, .18, .2, .02), (1.40, 0, -.06, .255, .16, .18, .012), (1.50, 0, -.05, .15, .11, .14, 0)], .04, pleats(15, 2)); c.limb([(-.23, -.06, .99), (-.12, -.25, .97), (.12, -.25, .97), (.23, -.06, .99)], .035, .015)
    for s in (-1, 1): c.ball((s * .11, -.225, 1.21), (.10, .085, .10), .06); arm(c, (s * .255, -.06, 1.37), (s * .345, -.14, .98), (s * .17, -.33, 1.10), H, .80); c.limb([(s * .255, -.06, 1.37), (s * .30, -.10, 1.18)], [.105, .10], .04)
    hand(c, A(-.17, -.33, 1.10), H, palm((.85, -.1, .25), (0, 1, 0)), .3, side=-1); hand(c, A(.17, -.33, 1.10), H, palm((-.85, -.22, .12), (0, 1, 0)), .3, side=1)
    c.limb([(0, -.05, 1.42), (0, -.09, 1.60)], [.105, .092], .06); head(c, (0, -.12, 1.745), H, turn(0, -8), True); c.slab((0, .0, 1.97), (.33, .27, .03), .004); c.drum((0, -.02, 1.93), .20, .03, .01, A([1, 0, 0], [0, 0, 1], [0, -1, 0])); return Solid(c)


def deco_eagle(h=.016):
    """All in steps and straight lines, its wings folded like organ pipes."""
    c = Clay((-.95, -.80, -.01), (.95, .56, 3.04), h); c.slab((0, .08, .13), (.84, .44, .13), .004); c.slab((0, .02, .33), (.66, .44, .09), .004)
    for i in range(6):
        w, t = .80 - .115 * i, 2.18 + .135 * i; c.slab((0, .16 - .05 * i, (t + .40) / 2), (w, .15, (t - .40) / 2), .004)
        for s in (-1, 1):
            if i < 5: x = s * (w - .058); c.limb([(x, .0 - .05 * i, .52 + .05 * i), (x, .0 - .05 * i, t - .09)], [.056, .056], .0, n=2); c.press([(x, -.08 - .05 * i, .5), (x, -.08 - .05 * i, t - .25)], .02, -.018)
    c.ball((0, -.17, 1.50), (.245, .27, .92), .02)
    for i in range(8): z = 2.08 - i * .155; w = [.19, .21, .22, .225, .22, .21, .19, .16][i]; c.fold([(-w, z + .10), (0, z - .05), (w, z + .10)], [.055] * 3, [.028, .036, .028], n=2)
    for s in (-1, 1):
        c.limb([(s * .15, -.18, 1.05), (s * .16, -.24, .62)], [.15, .10], .02)
        for i in range(3): c.press([(s * (.10 + .055 * i), -.40, 1.0), (s * (.11 + .05 * i), -.36, .65)], .02, -.02)
        for a in (-1, 0, 1): c.limb([(s * .16 + a * .065, -.28, .52), (s * .16 + a * .085, -.44, .50), (s * .16 + a * .085, -.49, .40)], [.045, .042, .016], .005)
    # head: a wedge with a heavy brow and a hooked beak
    c.limb([(0, -.12, 2.25), (0, -.16, 2.72)], [.235, .195], .03); c.ball((0, -.20, 2.78), (.185, .24, .17), .02); c.limb([(0, -.36, 2.77), (0, -.52, 2.74), (0, -.585, 2.66), (0, -.575, 2.54)], [.115, .085, .058, .012], .01, ((1, 0, 0), 1.25)); c.limb([(0, -.36, 2.68), (0, -.48, 2.655)], [.075, .04], .01)
    for s in (-1, 1): c.ball((s * .145, -.36, 2.765), (.055, .06, .032), .01, cut=True); c.ball((s * .12, -.345, 2.765), (.034, .036, .028), .0); c.limb([(s * .055, -.45, 2.845), (s * .15, -.36, 2.835), (s * .19, -.18, 2.80)], [.025, .034, .02], .008); c.press([(s * .19, -.25, 2.62), (s * .20, -.22, 2.45), (s * .21, -.2, 2.3)], .03, -.022); c.press([(s * .10, -.33, 2.55), (s * .11, -.31, 2.4), (s * .12, -.33, 2.25)], .03, -.022)
    return Solid(c)


def mercury(h=.041):
    """The Glory of Commerce as it stands on 42nd Street: the clock's round frame between two halves of a curved gable is part of it. The dial, left plain, is 2.1 m in radius around x 0, z 2.95 at y -1.2."""
    H = 1.14; c = Clay((-10.1, -2.75, -.05), (10.1, 2.35, 14.8), h); both = (-1, 1); rng = np.random.default_rng(4); fall = lambda x: np.sqrt(10.9 ** 2 - x * x) - 6.7   # the back of the gable
    # sill, gable, fruit under it, clock
    def gable(x, y, z): r = np.hypot(x, z + 6.7); side = np.maximum(np.abs(x) - 8.7, 2.2 - np.abs(x)); return np.maximum(np.minimum(np.minimum(np.maximum(np.abs(r - 10.62) - .28, -1.45 - y), np.maximum(np.abs(r - 10.15) - .22, -1.22 - y)), np.maximum(r - 10.3, -.75 - y)), np.maximum(side, np.maximum(y - 1.25, -z)))
    c.own(gable, (-9, -1.6, 0), (9, 1.4, 4.6)); c.slab((0, 0, .2), (8.95, 1.5, .2), .03); c.slab((0, .3, 2.4), (3., .95, 2.4), .1)
    for s in both:
        c.slab((s * 9.3, .1, .45), (.72, 1.25, .45), .05)
        for i in range(46): x = rng.uniform(2.9, 7.2); z = .5 + rng.uniform(0, 1) ** 1.3 * max(fall(x) - 1.7, .1); r = rng.uniform(.18, .36); c.ball((s * x, -.85, z), (r, .3, r), .05)
        c.limb([(s * 2.9, -.9, 2.9), (s * 3.4, -1.0, 1.9), (s * 3.1, -1.1, .9), (s * 2.0, -1.2, .45)], [.16, .28, .34, .22], .06)
    c.drum((0, .2, 2.95), 2.74, 1.55); c.drum((0, -1.35, 2.95), 2.56, 0, .05, ring=.14); c.drum((0, -1.6, 2.95), 2.1, .4, cut=True); c.drum((0, -1.35, 2.95), 2.17, 0, .02, ring=.07)
    # rocks, and the eagle behind Mercury's legs
    for p, r in (((0, .7, 6.3), (2.3, 1.0, 1.4)), ((-2.5, .4, 5.3), (1.3, 1.0, 1.4)), ((2.4, .4, 5.3), (1.3, 1.0, 1.4)), ((-2.9, .4, 7.0), (.55, .5, .75)), ((3.0, .5, 7.5), (.5, .45, .8)), ((1.35, .3, 5.85), (.75, .8, .6)), ((-4.8, .2, 3.3), (2.1, 1.1, 1.1)), ((4.9, .2, 3.3), (2.1, 1.1, 1.1)), ((-7., .2, 1.6), (1.2, 1.0, 1.1)), ((7.2, .2, 1.6), (1.2, 1.0, 1.1)), ((-7.4, -.1, 3.1), (.75, .7, 1.2))): c.ball(p, r, .25)
    c.rough((-3.9, -1.2, 5.5), (4.0, 2., 9.), .75, .34, 2); c.ball((0, 1.05, 8.5), (1.15, .75, 1.8), .2); c.limb([(-.2, .7, 9.2), (-.75, .35, 9.35), (-1.20, -.05, 9.0)], [.55, .42, .33], .2); eagle_head(c, Frame((-1.32, -.22, 8.95), 3.0, turn(-60, -8)))
    for s in both: wing(c, (s * .8, 1.0, 9.7), (s * 2.0, 1.05, 10.2), (s * 3.4, .95, 10.3), (s, 0, -.04), (s * .30, 0, -1), 2.1, 1.75, .25)
    # Mercury
    c.sheet([[(-2.3, .45, 13.6), (-1.2, .55, 13.95), (-.2, .6, 13.5), (.9, .5, 13.4), (1.6, .5, 13.0)], [(-3.0, .55, 12.9), (-1.8, .95, 12.6), (-.2, .75, 12.4), (1.1, .9, 12.5), (2.0, .5, 12.2)], [(-3.5, .30, 11.9), (-1.9, .85, 11.3), (-.1, .8, 11.2), (1.2, .9, 11.3), (2.35, .3, 11.5)], [(-2.7, .1, 10.75), (-1.6, .6, 10.2), (0, .8, 9.8), (1.0, .7, 10.2), (1.75, .2, 10.5)]], .10, .08, 8, .34, 2.6, 12, .5)
    torso(c, (-.02, .05, 10.2), (-.10, .02, 12.0), (-.24, .0, 13.15), H, turn(6, 0, 7), turn(-4, 4, -3)); c.limb([(-.22, .02, 13.0), (-.22, -.06, 13.5)], np.array([.25, .22]) * H, .15)
    leg(c, (-.42, .05, 10.1), (-.62, -.25, 8.05), (-.47, .05, 6.2), (-.35, -1, 0), H, 1.05); leg(c, (.42, .05, 9.95), (.92, -.72, 8.15), (1.35, .15, 6.65), (.4, -1, -.15), H, 1.05)
    head(c, (-.24, -.12, 13.88), H, turn(-14, 6), hair='curls'); c.ball((-.22, .0, 14.22), (.40, .46, .30), .03); c.ball((-.22, -.03, 14.14), (.60, .68, .055), .02, turn(-14, 6))
    for s in both: wing(c, (-.22 + s * .36, .0, 14.2), (-.22 + s * .50, .05, 14.38), (-.22 + s * .62, .1, 14.48), (s * .9, .5, .55), (s * .9, .5, -.35), .50, .34, .065, hands=4, arms=1)
    S, E, W = A(-1.12, .05, 12.82), A(-2.45, .05, 12.5), A(-3.55, -.4, 13.05); arm(c, S, E, W, H, 1.02); hand(c, W, H * 1.08, palm((-1, -.25, .25), (0, -.7, 1)), .18, .2, -1)
    S, E, W = A(.92, .05, 12.88), A(1.95, .2, 12.2), A(2.35, -.55, 13.0); arm(c, S, E, W, H, 1.02); hand(c, W, H * 1.08, palm((.2, -.4, 1), (-.6, -1, 0)), .95, side=1)
    p, q = A(2.25, -.60, 12.1), A(2.72, -1.0, 14.45); c.limb([p, q], .055, .01); c.ball(q, .11, .02); t = np.linspace(0, 1, 9); v = unit(q - p); e = unit(np.cross(v, A(0, 1, 0)))
    for s in both: c.limb([p + (q - p) * (.60 + .34 * u) + e * s * .24 * np.sin(u * 2.5 * np.pi) * (.5 + .6 * u) for u in t], .055, .01, n=3); c.limb([q - v * .08, q + e * s * .28 + v * .12, q + e * s * .5 + v * .02], [.06, .09, .04], .01, ((0, 1, 0), 1.8))
    c.sheet([[(-.95, -.05, 10.35), (-.45, -.62, 10.15), (.10, -.68, 10.10), (.55, -.60, 10.25), (.95, .0, 10.5)], [(-1.0, -.05, 10.0), (-.5, -.66, 9.75), (.10, -.74, 9.7), (.6, -.66, 9.9), (1.0, .0, 10.2)], [(-.98, -.05, 9.7), (-.55, -.62, 9.4), (.05, -.62, 9.15), (.62, -.62, 9.45), (1.02, .0, 9.8)]], .07, .06, 6, .16, 1.5, 5); c.limb([(.95, .0, 10.45), (1.2, .1, 9.7), (1.15, .3, 8.9)], [.18, .28, .16], .08, ((1, 0, .3), 1.5))
    # Hercules, at the left: beehive, wheel and anchor beside him
    c.ball((-4.45, .1, 4.1), (1.15, .9, .7), .2); torso(c, (-4.4, -.05, 4.75), (-4.62, .0, 6.1), (-4.78, -.05, 7.15), H * 1.04, turn(0, 8, 0), turn(12, 4, -14), 1.08); c.limb([(-4.76, .0, 7.0), (-4.85, -.12, 7.45)], np.array([.29, .26]) * H, .15); head(c, (-4.92, -.26, 7.86), H * 1.05, turn(38, 14, -6), beard=True, hair='curls')
    S, E, W = A(-5.55, .05, 6.55), A(-6.6, .2, 5.45), A(-7.0, -.65, 6.0); arm(c, S, E, W, H, 1.18); hand(c, W, H * 1.1, palm((-.5, -.8, -.3), (0, 0, -1)), .45, side=-1); S, E, W = A(-3.72, .05, 6.98), A(-2.65, .2, 6.95), A(-2.15, -.5, 6.15); arm(c, S, E, W, H, 1.18); hand(c, W, H * 1.1, palm((.3, -.5, -.8), (0, .8, -.5)), .5, side=1); c.ball((-2.1, .1, 5.7), (.75, .7, .6), .2)
    leg(c, (-4.85, -.15, 4.7), (-6.35, -1.25, 4.75), (-6.8, -1.2, 2.55), (-.6, -1, -.2), H, 1.1); leg(c, (-3.95, -.2, 4.7), (-3.75, -1.85, 4.75), (-4.7, -1.55, 3.3), (-.6, -1, -.1), H, 1.1)
    c.sheet([[(-5.35, -.35, 5.25), (-4.5, -.72, 5.0), (-3.55, -.35, 5.2)], [(-6.3, -1.35, 5.15), (-4.9, -1.25, 4.75), (-3.45, -1.95, 5.15)], [(-6.75, -1.62, 4.2), (-5.2, -1.5, 3.8), (-3.3, -2.15, 4.2)], [(-7.0, -1.45, 3.3), (-5.6, -1.45, 2.95), (-3.3, -1.75, 3.4)]], .09, .10, 9, .24, 1., 7)
    for i in range(6): c.drum((-7.35, -.35, 4.35 + i * .26), .72 - .012 * i * i, .16, .04, A([1, 0, 0], [0, 0, 1], [0, -1, 0]))
    M = turn(-25, 0, 20); c.drum((-8.55, -.75, 2.2), .85, .16, .02, M); c.drum((-8.55, -.95, 2.2), .55, .14, 0, M, True); c.drum((-8.55, -.85, 2.2), .22, .28, .02, M)
    for i in range(12): a = i * np.pi / 6; c.slab(A(-8.55, -.75, 2.2) + M.T @ A(np.cos(a) * .92, 0, np.sin(a) * .92), (.12, .15, .12), .02, .02, turn(0, 0, -np.degrees(a)) @ M)
    c.limb([(-9.45, -1.0, 1.15), (-7.75, -1.15, 3.6)], .12, .02); c.limb([(-9.95, -1.0, 2.2), (-9.75, -1.0, 1.35), (-9.3, -1.0, 1.05), (-8.6, -1.0, 1.05), (-8.1, -1.0, 1.3)], [.05, .17, .2, .17, .05], .02); c.limb([(-8.3, -1.1, 3.7), (-7.3, -1.1, 3.05)], .09, .02); c.drum((-7.65, -1.15, 3.75), .2, 0, .01, ring=.07)
    # Minerva, at the right: scroll, globe, books and a wreath
    M = turn(-10, 6, 6); c.ball((4.3, .1, 4.1), (1.15, .9, .7), .2); c.ball((3.95, .0, 6.1), A(.74, .52, .88) * H, .1, M); c.ball((4.05, -.02, 4.9), A(.72, .55, .55) * H, .1); c.limb([(4.05, -.02, 4.9), (4.0, -.02, 5.45), (3.95, 0, 6.0)], [.66, .60, .70], .3, ((0, 1, 0), 1.25)); c.limb([(3.15, .05, 6.72), (4.05, .05, 6.98), (5.0, .05, 6.62)], [.24, .27, .24], .2); c.limb([(4.1, .02, 6.9), (4.4, -.14, 7.35)], np.array([.24, .21]) * H, .15)
    for s in both: c.ball((3.96 + s * .32, -.50, 6.18), (.33, .30, .33), .15)
    c.sheet([[(3.2, -.35, 6.85), (4.1, -.55, 6.6), (4.95, -.35, 6.75)], [(3.2, -.62, 6.2), (3.95, -.80, 6.1), (4.75, -.62, 6.2)], [(3.35, -.52, 5.4), (4.0, -.68, 5.4), (4.7, -.52, 5.4)]], .05, .12, 9, .12, .6, 2); c.limb([(3.3, .1, 5.55), (3.4, -.45, 5.5), (4.0, -.65, 5.45), (4.65, -.45, 5.5), (4.75, .1, 5.55)], .1, .05)
    head(c, (4.66, -.30, 7.72), H * 1.05, turn(-14, -14, 17), True); c.ball((4.66, -.12, 7.98), (.43, .52, .36), .04, turn(-14, -14, 17)); c.limb([(4.62, -.55, 8.26), (4.72, -.2, 8.46), (4.78, .2, 8.34), (4.74, .45, 7.9)], [.06, .11, .12, .08], .04, ((1, 0, -.3), 1.4))
    S, E, W = A(3.12, .05, 6.68), A(2.45, .2, 5.6), A(1.75, -.6, 6.15); arm(c, S, E, W, H, .92); hand(c, W, H * 1.05, palm((-.7, -.6, .1), (0, -.3, -1)), .8, side=-1); c.limb([(1.45, -1.0, 5.75), (1.35, -.8, 6.75)], .13, .02)
    S, E, W = A(5.0, .05, 6.55), A(6.05, -.45, 5.65), A(5.20, -.62, 6.78); arm(c, S, E, W, H, .92); hand(c, W, H * 1.05, palm((-.12, .22, 1), (-1, .1, .1)), .45, side=-1)
    c.limb([(4.4, -.2, 4.75), (5.65, -1.35, 5.0), (6.9, -1.35, 2.8)], [.55, .42, .22], .2); c.limb([(3.8, -.2, 4.7), (4.35, -1.85, 4.75), (5.6, -1.55, 3.1)], [.55, .42, .22], .2); foot(c, A(7.05, -1.35, 2.5), unit(A(.8, -1, -.3)), H)
    c.sheet([[(3.35, -.45, 5.2), (4.05, -.75, 5.1), (4.75, -.45, 5.2)], [(3.55, -1.6, 5.05), (4.6, -1.9, 5.05), (5.85, -1.45, 5.35)], [(3.75, -2.1, 4.0), (5.1, -2.0, 3.8), (6.7, -1.65, 4.1)], [(3.9, -1.8, 3.3), (5.6, -1.75, 2.75), (7.3, -1.55, 2.75)]], .09, .10, 11, .24, 1., 9)
    c.ball((6.95, -.1, 4.55), .95, .02); c.drum((6.95, -.1, 4.55), .97, .06, .02, turn(30, 0, 25)); c.slab((7.7, -.7, 2.5), (.7, .5, .2), .03, .02, turn(12, 0, 14)); c.slab((7.75, -.7, 2.92), (.6, .45, .18), .03, .02, turn(-8, 0, 14))
    c.limb([(7.6, -1.1, 4.3), (9.0, -1.1, 2.3)], .10, .02); c.drum((9.0, -1.05, 1.95), .66, 0, .02, ring=.20)
    for i in range(14): a = i * 2 * np.pi / 14; c.ball((9.0 + .66 * np.cos(a), -1.2, 1.95 + .66 * np.sin(a)), (.17, .15, .30), .02, turn(0, 0, -np.degrees(a) + 35))
    c.keen += [(A(0, -1.4, 2.95), 5.2, 4), (A(-4.4, 1, 10), 2.4, 3), (A(4.4, 1, 10), 2.4, 3), (A(-.2, -.2, 12), 4, 2)]; return Solid(c, 0.)


KEEN = .005   # how much a lost furrow counts against a lost shape, as a share of the figure's reach
FIGURES = {'lion': (lion, 4000, 800), 'mercury': (mercury, 8000, 2000), 'eagle': (eagle, 3000, 600), 'robed': (robed, 3500, 700), 'robed2': (robed2, 3500, 700), 'seated': (seated, 4000, 800), 'bust': (bust, 2000, 450), 'deco_eagle': (deco_eagle, 1500, 350)}


def make(name, say=print):
    f, *goals = FIGURES[name]; t = time.time(); s = f(); t1 = time.time(); size = max(np.abs(s.V).max(), .01) / 32767 * 1.0005; levels, shown = [], []; V, T = s.V, s.T; W = s.care()
    for i, goal in enumerate(goals): X, J, N, L = s.bake(*tidy(*thin(V, T, W, goal, s.looks, (KEEN * size * 32767) ** 2)), [.25, .1][i]); levels.append(pack(X, J, N, L, size)); shown.append((X, J, N, L))
    say(f"{name:11} {len(s.T):7} triangles -> {[(l['n'], l['t'], len(l['data'])) for l in levels]}   {np.ptp(s.V, axis=0).round(2)} m   {t1 - t:.0f} + {time.time() - t1:.0f} s"); return {'size': float(f'{size:.6g}'), 'levels': levels}, shown, s


if __name__ == '__main__':
    all_ = json.load(open(OUT)) if os.path.exists(OUT) else {}
    for name in sys.argv[1:] or FIGURES: all_[name] = make(name)[0]
    with open(OUT, 'w') as f: json.dump({k: all_[k] for k in FIGURES if k in all_}, f, separators=(',', ':'))
    print(os.path.getsize(OUT), 'bytes')
