"""Smooth bodies from distance functions: shapes that melt into each other, cut into triangles at the end. y points to where they face, x to their own right, z up."""
import numpy as np

from kit import Mesh, fewer, shaded, unit

A = lambda *v: np.array(v, np.float32)


class Clay:
    """Collects shapes. `melt` is how far (m) a shape flows into those before it. Each has a tone; the nearest shape gives a corner its tone."""
    def __init__(self, t): self.l, self.t, self.dents = [], t, []
    def add(self, f, low, high, melt=.03, t=None, cut=False): self.l.append((f, np.asarray(low, float), np.asarray(high, float), melt, self.t if t is None else t, cut)); return self

    def ball(self, c, r, melt=.03, t=None, cut=False, turn=(0, 0, 0)):
        """An ellipsoid with radii r (one number or three), turned by degrees about x, y, z."""
        c, r = A(*c), np.broadcast_to(np.asarray(r, np.float32), 3); R = rot(*turn)
        def f(p): q = (p - c) @ R; k = np.sqrt(((q / r) ** 2).sum(-1)); k2 = np.sqrt(((q / (r * r)) ** 2).sum(-1)); return k * (k - 1) / np.maximum(k2, 1e-6)
        m = r.max(); return self.add(f, c - m, c + m, melt, t, cut)

    def limb(self, path, r, melt=.03, t=None, cut=False, flat=None):
        """A round limb through points, with a radius at each. flat = (direction, share): pressed flat along a direction."""
        P = [A(*p) for p in path]; r = np.broadcast_to(np.asarray(r, np.float32), len(P))
        def f(p):
            out = None
            for a, b, u, v in zip(P, P[1:], r, r[1:]):
                q, d = p - a, b - a; h = np.clip((q @ d) / max(float(d @ d), 1e-9), 0, 1)
                w = q - h[..., None] * d
                if flat is not None: n = unit(np.asarray(flat[0], np.float32)); w = w + (w @ n)[..., None] * n * (1 / flat[1] - 1)
                e = np.sqrt((w * w).sum(-1)) - (u + (v - u) * h); out = e if out is None else np.minimum(out, e)
            return out * (flat[1] if flat is not None else 1)
        lo, hi = np.min(P, 0) - r.max(), np.max(P, 0) + r.max(); return self.add(f, lo, hi, melt, t, cut)

    def slab(self, c, half, round_=.01, melt=.01, t=None, cut=False, turn=(0, 0, 0)):
        """A box with round edges."""
        c, h = A(*c), A(*half) - round_; R = rot(*turn)
        def f(p): q = np.abs((p - c) @ R) - h; return np.sqrt((np.maximum(q, 0) ** 2).sum(-1)) + np.minimum(q.max(-1), 0) - round_
        m = float(np.linalg.norm(half)); return self.add(f, c - m, c + m, melt, t, cut)

    def cloth(self, rings, melt=.03, t=None, folds=0, deep=.0, swing=.6, open_=None, cut=False, sway=0.):
        """Hanging cloth, or any upright body: rings of (height, x, y, half width, half depth) going up or down, with folds that deepen towards the hem."""
        R = np.array(sorted(rings), np.float32); low, high = R[0, 0], R[-1, 0]
        def f(p):
            z = np.clip(p[..., 2], low, high); k = [np.interp(z, R[:, 0], R[:, i]).astype(np.float32) for i in range(1, 5)]; dx, dy = p[..., 0] - k[0], p[..., 1] - k[1]; a = np.arctan2(dy / k[3], dx / k[2]); down = 1 - (z - low) / max(high - low, 1e-6)
            g = 1 + (deep * down ** swing * (np.sin(a * folds + 1.7 * np.sin(a * 2 + 1) + sway * down * 3) + .45 * np.sin(a * (folds * 2 + 1) + 2)) if folds else 0); s = np.sqrt((dx / k[2]) ** 2 + (dy / k[3]) ** 2) / g; d = (s - 1) * np.minimum(k[2], k[3]) * .9; e = np.maximum(low - p[..., 2], p[..., 2] - high); return np.where(e > 0, np.maximum(d, 0) * .7 + e, np.maximum(d, -.5 * np.minimum(p[..., 2] - low, high - p[..., 2]) - 1e-4))
        m = R[:, 3:].max() * (1.3 + deep); return self.add(f, (R[:, 1].min() - m, R[:, 2].min() - m, low), (R[:, 1].max() + m, R[:, 2].max() + m, high), melt, t, cut)

    def __call__(self, p, tones=False):
        d = np.full(p.shape[:-1], 9., np.float32); near = np.full(p.shape[:-1], 9., np.float32); T = np.zeros(p.shape[:-1], np.uint8)
        for f, lo, hi, k, t, cut in self.l:
            e = f(p.astype(np.float32)).astype(np.float32)
            if tones and not cut: w = e < near; T[w] = t; near = np.minimum(near, e)
            if cut: h = np.maximum(k - np.abs(-e - d), 0) / k; d = np.maximum(d, -e) + h * h * k * .25
            else: h = np.maximum(k - np.abs(e - d), 0) / k; d = np.minimum(d, e) - h * h * k * .25
        return (d, T) if tones else d

    def mesh(self, step, bumps=None):
        """Triangles with corners `step` metres apart. bumps(p) may add a little to the distance: folds, fur, bark."""
        from skimage.measure import marching_cubes
        lo = np.min([l[1] for l in self.l if not l[5]], 0) - step * 3; hi = np.max([l[2] for l in self.l if not l[5]], 0) + step * 3; n = np.ceil((hi - lo) / step).astype(int) + 1; assert n.prod() < 2.2e7, n; B = 8; c = [np.arange(0, k, B) for k in n]
        # first coarsely, so that only blocks near the surface are worked out in full
        D = np.full(n, 1., np.float32); X, Y, Z = np.meshgrid(*[lo[i] + (c[i] + B / 2) * step for i in range(3)], indexing='ij'); far = np.abs(self(np.stack([X, Y, Z], -1))) < step * B * 1.3 + .02; inside = self(np.stack([X, Y, Z], -1)) < 0
        for i, j, k in np.ndindex(far.shape):
            s = tuple(slice(a * B, min(a * B + B, m)) for a, m in zip((i, j, k), n))
            if not far[i, j, k]: D[s] = -1 if inside[i, j, k] else 1; continue
            g = np.stack(np.meshgrid(*[lo[q] + np.arange(s[q].start, s[q].stop) * step for q in range(3)], indexing='ij'), -1); D[s] = self(g) + (bumps(g) if bumps else 0)
        v, f, _, _ = marching_cubes(D, 0., spacing=(step,) * 3); v = v + lo; return Mesh(v, f, self(v[:, None], True)[1][:, 0])


def rot(x, y, z):
    x, y, z = np.radians([x, y, z]); cx, sx, cy, sy, cz, sz = np.cos(x), np.sin(x), np.cos(y), np.sin(y), np.cos(z), np.sin(z)
    return (np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])).astype(np.float32)


def body(c, H=1.8, at=(0, 0, 0), turn=0., hands=((-.30, .08, .80), (.30, .08, .80)), feet=((-.11, .02), (.12, .10)), head=(0, 0, 0), wear='coat', hair='short', beard=False, hat=None, seat=None, skin=None, cloth=None, wide=1.):
    """A person H metres tall into the clay `c`. Lengths below are for 1.8 m. hands: where each hand is, its own left one first; feet: x and y; wear: coat (to the knee), long (to the ankle), robe, suit, none.
    seat: height of a seat, if sitting. Returns a function that turns a place by the body (in 1.8 m measures) into one of the clay."""
    k = H / 1.8; R = rot(0, 0, turn); W = lambda p: tuple(np.asarray(p, float) @ R.T * k + at); s = lambda v: np.asarray(v) * k; sit = seat is not None; drop = 0 if not sit else seat / k - .86; up = lambda p: (p[0], p[1], p[2] + drop); B = lambda p: W(up(p)); skin = c.t if skin is None else skin; cloth = c.t if cloth is None else cloth; m = .05 * k
    c.ball(B((0, 0, .96)), s((.165 * wide, .125, .15)), m, cloth, turn=(0, 0, turn)); c.ball(B((0, -.005, 1.14)), s((.155 * wide, .115, .20)), m, cloth, turn=(0, 0, turn)); c.ball(B((0, .005, 1.32)), s((.185 * wide, .125, .17)), m, cloth, turn=(0, 0, turn)); c.limb([B((-.165 * wide, -.01, 1.435)), B((0, -.02, 1.47)), B((.165 * wide, -.01, 1.435))], s([.062, .075, .062]), m, cloth)
    c.limb([B((0, -.015, 1.47)), B((0, .0, 1.585))], s([.058, .052]), .03 * k, skin); hx, hy, hz = head; h0 = np.array(up((0, .015, 1.68))); RR = R @ rot(-hx, hy, hz); F = lambda p: tuple((h0 + rot(-hx, hy, hz) @ np.asarray(p, float)) @ R.T * k + at)
    a = (0, 0, turn); c.ball(F((0, -.005, .022)), s((.076, .095, .098)), .02 * k, skin, turn=a); c.ball(F((0, .025, -.045)), s((.056, .066, .066)), .03 * k, skin, turn=a); c.limb([F((0, .088, .018)), F((0, .112, -.020))], s([.010, .015]), .012 * k, skin); c.limb([F((-.035, .083, .034)), F((.035, .083, .034))], s(.013), .018 * k, skin); c.ball(F((0, .083, -.052)), s((.024, .014, .010)), .012 * k, skin); c.ball(F((0, .075, -.088)), s((.022, .020, .018)), .02 * k, skin)
    for e in (-1, 1): c.ball(F((e * .029, .099, .014)), s(.013), .012 * k, skin, cut=True); c.ball(F((e * .078, -.005, -.002)), s((.012, .022, .032)), .008 * k, skin)
    if hair == 'short': c.ball(F((0, -.022, .040)), s((.084, .096, .092)), .012 * k, skin, turn=a)
    if hair == 'long': c.ball(F((0, -.022, .040)), s((.088, .100, .095)), .012 * k, skin, turn=a); c.ball(F((0, -.085, -.02)), s((.060, .050, .075)), .03 * k, skin, turn=a)
    if hair == 'curls': [c.ball(F((.088 * np.cos(t) * np.sin(q), -.02 + .098 * np.sin(t) * np.sin(q) - .01, .03 + .092 * np.cos(q))), s(.026), .016 * k, skin) for q in (.3, .8, 1.25, 1.7) for t in np.arange(0, 6.28, .62) if not (np.sin(t) > .35 and q > .9)]
    if beard: c.ball(F((0, .068, -.095)), s((.050, .038, .055)), .02 * k, skin, turn=a)
    if hat == 'top': c.cloth([(F((0, 0, .085))[2], *F((0, -.01, .1))[:2], *s((.088, .105))), (F((0, 0, .25))[2], *F((0, -.015, .1))[:2], *s((.090, .108)))], .01 * k, cloth); c.ball(F((0, -.005, .088)), s((.135, .155, .012)), .008 * k, cloth)
    if hat == 'helmet': c.ball(F((0, -.005, .055)), s((.108, .125, .078)), .008 * k, cloth, turn=a); c.ball(F((0, -.002, .052)), s((.155, .175, .012)), .02 * k, cloth, turn=a)
    if hat == 'cap': c.ball(F((0, -.012, .072)), s((.096, .108, .060)), .008 * k, cloth, turn=a); c.ball(F((0, .085, .048)), s((.062, .055, .010)), .015 * k, cloth, turn=a)
    if hat == 'tricorn': c.ball(F((0, -.01, .075)), s((.092, .105, .055)), .008 * k, cloth, turn=a); [c.limb([F((np.sin(t) * .17, np.cos(t) * .17, .075)), F((np.sin(t + 2.094) * .17, np.cos(t + 2.094) * .17, .075))], s(.026), .03 * k, cloth) for t in (0, 2.094, 4.189)]
    # arms: the elbow lies where two bones of 0.29 and 0.27 m meet, pointing down and out
    for e, q in zip((-1, 1), hands):
        a0, b0 = np.array((e * .195 * wide, -.01, 1.425)), np.array(q, float); d = b0 - a0; L = np.linalg.norm(d); b0 = a0 + d * min(1, .545 / L); d = b0 - a0; L = np.linalg.norm(d); u = d / L; x = (L * L + .29 ** 2 - .27 ** 2) / (2 * L); y = np.sqrt(max(.29 ** 2 - x * x, 0)); o = np.array((e * .75, -.55, -.65)); o -= u * (o @ u); o /= np.linalg.norm(o) + 1e-9; el = a0 + u * x + o * y; w = unit(b0 - el); sleeve = .012 if wear in ('coat', 'long', 'robe', 'suit') else 0
        c.limb([B(a0), B(a0 * .5 + el * .5 + o * .006), B(el)], s([.066 + sleeve, .056 + sleeve, .046 + sleeve]), .035 * k, cloth); c.limb([B(el), B(el * .6 + b0 * .4), B(b0 - w * .02)], s([.046 + sleeve, .043 + sleeve, .033 + sleeve]), .02 * k, cloth); c.ball(B(b0 + w * .045), s(.043), .015 * k, skin); c.limb([B(b0 + w * .05), B(b0 + w * .105 - np.array((0, 0, .012)))], s([.034, .020]), .015 * k, skin)
    boot = cloth
    for e, (fx, fy) in zip((-1, 1), feet):
        if sit: hip, knee, foot = np.array((e * .10, .02, .90 + drop)), np.array((e * .13 + fx * .2, .47, .90 + drop + .03)), np.array((fx, fy + .45, .10))
        else: hip = np.array((e * .092, 0, .92)); foot = np.array((fx, fy, .10)); knee = (hip + foot) / 2 + (0, .03 + abs(fy) * .15, .01)
        l = .014 if wear in ('suit', 'coat') else .004; c.limb([W(hip), W(hip * .5 + knee * .5), W(knee)], s([.092, .080 + l, .060 + l]), .04 * k, cloth); c.limb([W(knee), W(knee * .65 + foot * .35 - (0, .012, 0)), W(foot)], s([.060 + l, .060 + l, .044 + l]), .02 * k, cloth); g = np.array(((e * .35 + fx * .8), 1., 0)); g /= np.linalg.norm(g); c.limb([W(foot + (0, -.02, -.055)), W(foot + g * .10 + (0, 0, -.062)), W(foot + g * .175 + (0, 0, -.068))], s([.046, .042, .032]), .02 * k, boot)
    f = np.mean(feet, 0)
    if not sit:
        if wear == 'coat': c.cloth([(W((0, 0, .50))[2], *W((f[0] * .7, f[1] * .5 - .02, 0))[:2], *s((.235 * wide, .185))), (W((0, 0, .80))[2], *W((0, 0, 0))[:2], *s((.195 * wide, .150))), (W((0, 0, 1.06))[2], *W((0, 0, 0))[:2], *s((.160 * wide, .118)))], .03 * k, cloth, folds=5, deep=.05)
        if wear == 'long': c.cloth([(W((0, 0, .16))[2], *W((f[0] * .8, f[1] * .5 - .03, 0))[:2], *s((.27 * wide, .22))), (W((0, 0, .72))[2], *W((0, -.01, 0))[:2], *s((.205 * wide, .165))), (W((0, 0, 1.06))[2], *W((0, 0, 0))[:2], *s((.165 * wide, .122)))], .03 * k, cloth, folds=7, deep=.07)
        if wear == 'robe': c.cloth([(W((0, 0, .03))[2], *W((f[0], f[1] * .6 - .02, 0))[:2], *s((.27, .235))), (W((0, 0, .5))[2], *W((f[0] * .5, .01, 0))[:2], *s((.215, .185))), (W((0, 0, .92))[2], *W((0, 0, 0))[:2], *s((.185, .150))), (W((0, 0, 1.12))[2], *W((0, 0, 0))[:2], *s((.150, .112)))], .03 * k, cloth, folds=9, deep=.10, swing=.35, sway=.5)
    elif wear in ('robe', 'long', 'coat'):
        z = seat / k; c.cloth([(W((0, 0, .10 if wear != 'coat' else .45))[2], *W((0, .42, 0))[:2], *s((.27, .20))), (W((0, 0, z + .06))[2], *W((0, .36, 0))[:2], *s((.23, .17)))], .06 * k, cloth, folds=7, deep=.09); c.limb([W((-.1, .0, z + .06)), W((-.13, .42, z + .05))], s([.12, .10]), .05 * k, cloth); c.limb([W((.1, .0, z + .06)), W((.13, .42, z + .05))], s([.12, .10]), .05 * k, cloth)
    if wear in ('coat', 'long', 'suit'): [c.limb([B((e * .085, .085, 1.46)), B((e * .070, .128, 1.36)), B((e * .012, .130, 1.16))], s([.016, .022, .010]), .012 * k, cloth) for e in (-1, 1)]; c.ball(B((0, .065, 1.485)), s((.028, .022, .020)), .01 * k, cloth)
    if wear == 'robe': c.limb([B((-.17, .02, 1.46)), B((-.02, .125, 1.28)), B((.13, .10, 1.02)), B((.17, -.02, .95))], s([.040, .034, .036, .040]), .02 * k, cloth); c.limb([B((-.12, .06, 1.46)), B((.03, .125, 1.22)), B((.15, .07, .98))], s([.022, .022, .026]), .015 * k, cloth)
    return W


def smooth(c, step, *faces, reach=None, shade=True, bumps=None):
    """The clay as one mesh for each number of triangles asked for, with the dark of its hollows."""
    m = c.mesh(step, bumps); full = fewer(m, 60000)
    full = shaded(full, reach) if shade else full; return [fewer(full, n) for n in faces]
