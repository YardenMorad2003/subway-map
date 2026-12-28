"""Smooth bodies from distance functions: shapes that melt into each other, cut into triangles at the end. y points to where they face, x to their own right, z up."""
import numpy as np

from kit import Mesh, fewer, shaded, unit

A = lambda *v: np.array(v, np.float32)


class Clay:
    """Collects shapes. `melt` is how far (m) a shape flows into those before it. Each has a tone; the nearest shape gives a corner its tone."""
    def __init__(self, t): self.l, self.t, self.dents, self.heads = [], t, [], []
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

    def __call__(self, p, tones=False, near_=None):
        d = np.full(p.shape[:-1], 9., np.float32); near = np.full(p.shape[:-1], 9., np.float32); T = np.zeros(p.shape[:-1], np.uint8)
        for f, lo, hi, k, t, cut in near_ or self.l:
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
            g = np.stack(np.meshgrid(*[lo[q] + np.arange(s[q].start, s[q].stop) * step for q in range(3)], indexing='ij'), -1); a, b = g[0, 0, 0], g[-1, -1, -1]; D[s] = self(g, near_=[q for q in self.l if (q[1] - q[3] - .06 < b).all() and (q[2] + q[3] + .06 > a).all()]) + (bumps(g) if bumps else 0)
        v, f, _, _ = marching_cubes(D, 1.3e-5, spacing=(step,) * 3); v = v + lo; return Mesh(v, f, self(v[:, None], True)[1][:, 0])


def rot(x, y, z):
    x, y, z = np.radians([x, y, z]); cx, sx, cy, sy, cz, sz = np.cos(x), np.sin(x), np.cos(y), np.sin(y), np.cos(z), np.sin(z)
    return (np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])).astype(np.float32)


def body(c, H=1.8, at=(0, 0, 0), turn=0., hands=((-.30, .08, .80), (.30, .08, .80)), feet=((-.11, .02), (.12, .10)), head=(0, 0, 0), wear='coat', hair='short', beard=False, hat=None, seat=None, skin=None, cloth=None, wide=1., legs=None, lift=0., lean=0., elbows=(None, None), hem=0.):
    """A person H metres tall into the clay `c`. Lengths below are for 1.8 m. hands: where each hand is, its own left one first; feet: x and y; wear: coat (to the knee), long (to the ankle), robe, suit, none.
    seat: height of a seat, if sitting. legs: ((knee, foot), (knee, foot)) as places, instead of feet. lift raises the hips; lean bends the trunk forward (degrees); elbows: which way each points; hem lets the coat fly back.
    Returns a function that turns a place by the body (in 1.8 m measures) into one of the clay."""
    k = H / 1.8; R = rot(0, 0, turn); W = lambda p: tuple(np.asarray(p, float) @ R.T * k + at); s = lambda v: np.asarray(v) * k; sit = seat is not None; drop = lift if not sit else seat / k - .86; T = rot(-lean, 0, 0); mid = np.array((0, 0, .95))
    up = lambda p: (np.asarray(p, float) - mid) @ T.T + mid + (0, 0, drop); B = lambda p: W(up(p)); skin = c.t if skin is None else skin; cloth = c.t if cloth is None else cloth; m = .05 * k; a = (0, 0, turn); w2 = wide
    # trunk
    c.ball(B((0, 0, .96)), s((.170 * w2, .130, .15)), m, cloth, turn=a); c.ball(B((0, 0, 1.13)), s((.150 * w2, .115, .19)), m, cloth, turn=a); c.ball(B((0, .010, 1.315)), s((.190 * w2, .135, .170)), m, cloth, turn=a); c.limb([B((-.180 * w2, -.012, 1.435)), B((0, -.022, 1.495)), B((.180 * w2, -.012, 1.435))], s([.068, .080, .068]), m, cloth)
    # head: a skull, a narrower jaw, cheek bones, brow, nose, eyes under lids, lips and chin
    c.limb([B((0, -.018, 1.47)), B((0, .004, 1.60))], s([.062, .054]), .03 * k, skin); hx, hy, hz = head; h0 = up((0, .015, 1.68)); N = rot(-hx, hy, hz); F = lambda p: tuple((h0 + N @ (np.asarray(p, float) * 1.04)) @ R.T * k + at); G = R @ N; c.heads.append((F((0, 0, 0)), .17 * k))
    def ball(p, r, melt, t=skin, cut=False, **q):
        n = len(c.l); c.ball(F(p), s(r), melt * k, t, cut); f, lo, hi, *rest = c.l[n]; o, rr = A(*F(p)), A(*np.broadcast_to(s(r), 3))
        def g(x): y = (x - o) @ G.astype(np.float32); u = np.sqrt(((y / rr) ** 2).sum(-1)); v = np.sqrt(((y / (rr * rr)) ** 2).sum(-1)); return u * (u - 1) / np.maximum(v, 1e-6)
        c.l[n] = (g, lo, hi, *rest)
    ball((0, -.018, .030), (.074, .094, .086), .02); ball((0, .030, -.030), (.058, .062, .070), .03); ball((0, .058, -.078), (.030, .030, .024), .03); [ball((e * .042, .058, -.012), (.022, .024, .020), .02) for e in (-1, 1)]
    c.limb([F((-.040, .070, .036)), F((0, .083, .034)), F((.040, .070, .036))], s([.012, .012, .012]), .016 * k, skin); c.limb([F((0, .090, .022)), F((0, .100, -.018))], s([.0095, .0140]), .010 * k, skin)
    for e in (-1, 1): ball((e * .030, .096, .012), (.017, .016, .011), .010, cut=True); ball((e * .030, .078, .010), .0135, .004); ball((e * .076, -.004, -.004), (.011, .020, .030), .008)
    ball((0, .092, -.045), (.022, .010, .0065), .008); ball((0, .088, -.058), (.019, .011, .007), .008); ball((0, .101, -.0515), (.022, .006, .0022), .003, cut=True)
    lock = lambda l, r, melt=.010: [ball(p, r, melt) for p in l]; polar = lambda q, t, d=0.: ((.082 + d) * np.cos(t) * np.sin(q), -.020 + (.100 + d) * np.sin(t) * np.sin(q), .030 + (.094 + d) * np.cos(q))
    if hair: ball((0, -.026, .040), (.080, .093, .088), .010)
    if hair == 'short': lock([polar(q, t + q) for q, n in ((.30, 5), (.72, 9), (1.15, 13), (1.58, 15), (1.95, 15)) for t in np.arange(n) / n * 6.283 if not (np.sin(t + q) > .50 - .28 * (1.6 - q) and q > .72) and not (q > 1.7 and np.sin(t + q) > .1)], (.024, .024, .022), .014)
    if hair == 'curls': lock([polar(q, t + q, .006) for q, n in ((.25, 4), (.62, 8), (1.0, 11), (1.4, 14), (1.8, 14), (2.15, 12)) for t in np.arange(n) / n * 6.283 if not (np.sin(t + q) > .62 - .2 * (1.6 - q) and q > .9)], .026, .008)
    if hair == 'long': lock([polar(q, t + q) for q, n in ((.30, 5), (.72, 9), (1.15, 13), (1.58, 15)) for t in np.arange(n) / n * 6.283 if not (np.sin(t + q) > .5 and q > .72)], (.024, .024, .022), .014); ball((0, -.090, -.015), (.062, .056, .070), .03); c.limb([F((0, -.10, -.03)), F((0, -.10, -.13))], s([.045, .025]), .03 * k, skin)
    if hair == 'loose': lock([polar(q, t + q) for q, n in ((.30, 5), (.72, 9), (1.15, 13)) for t in np.arange(n) / n * 6.283 if not (np.sin(t + q) > .5 and q > .72)], (.026, .026, .022), .014); [c.limb([F(polar(1.5, t)), F((.10 * np.cos(t), -.03 + .09 * np.sin(t), -.08)), F((.115 * np.cos(t), -.05 + .08 * np.sin(t), -.20))], s([.032, .036, .018]), .02 * k, skin) for t in np.linspace(3.0, 6.42, 8)]
    if beard: lock([(x, y, z) for x, y, z in ((0, .080, -.095), (-.022, .072, -.090), (.022, .072, -.090), (-.044, .050, -.062), (.044, .050, -.062), (0, .080, -.122), (-.018, .070, -.115), (.018, .070, -.115), (-.056, .028, -.032), (.056, .028, -.032))], (.020, .020, .026), .014); c.limb([F((-.028, .088, -.044)), F((0, .098, -.036)), F((.028, .088, -.044))], s([.006, .009, .006]), .006 * k, skin)
    if hat == 'top': c.limb([F((0, -.012, .092)), F((0, -.016, .235))], s([.082, .086]), .006 * k, cloth); ball((0, -.012, .305), (.12, .12, .055), .004, cut=True); ball((0, -.008, .080), (.125, .145, .012), .010, cloth)
    if hat == 'fedora': c.limb([F((0, -.012, .092)), F((0, -.014, .140))], s([.086, .070]), .010 * k, cloth); ball((0, -.004, .078), (.135, .160, .012), .012, cloth)
    if hat == 'helmet': ball((0, -.005, .058), (.100, .118, .074), .008, cloth); ball((0, -.002, .050), (.150, .172, .011), .022, cloth)
    if hat == 'cap': ball((0, -.018, .070), (.092, .104, .050), .008, cloth); ball((0, -.004, .105), (.080, .085, .022), .02, cloth); ball((0, .088, .050), (.060, .055, .009), .014, cloth)
    if hat == 'slouch': ball((0, -.012, .080), (.084, .098, .066), .010, cloth); ball((0, -.002, .066), (.150, .170, .011), .016, cloth)
    if hat == 'tricorn': ball((0, -.012, .078), (.090, .103, .055), .008, cloth); [c.limb([F((np.sin(t) * .17, np.cos(t) * .17, .080)), F((np.sin(t + 1.047) * .10, np.cos(t + 1.047) * .10, .105)), F((np.sin(t + 2.094) * .17, np.cos(t + 2.094) * .17, .080))], s([.014, .030, .014]), .03 * k, cloth) for t in (0, 2.094, 4.189)]
    # arms: the elbow lies where two bones of 0.29 and 0.27 m meet, pointing down and out
    dressed_ = wear in ('coat', 'long', 'robe', 'suit')
    for e, q, way in zip((-1, 1), hands, elbows):
        a0, b0 = up(np.array((e * .205 * w2, -.012, 1.425))) - (0, 0, drop), np.array(q, float); d = b0 - a0; L = np.linalg.norm(d); b0 = a0 + d * min(1, .545 / L); d = b0 - a0; L = np.linalg.norm(d); u = d / L; x = (L * L + .29 ** 2 - .27 ** 2) / (2 * L); y = np.sqrt(max(.29 ** 2 - x * x, 0)); o = np.array((e * .75, -.55, -.65) if way is None else way, float); o -= u * (o @ u); o /= np.linalg.norm(o) + 1e-9; el = a0 + u * x + o * y; w = unit(b0 - el); g = .010 if dressed_ and wear != 'robe' else 0; V = lambda p: W(np.asarray(p) + (0, 0, drop))
        c.limb([V(a0), V(a0 * .5 + el * .5 + o * .006), V(el)], s([.066 + g, .054 + g, .046 + g]), .035 * k, cloth if dressed_ else skin); c.limb([V(el), V(el * .6 + b0 * .4), V(b0 - w * .015)], s([.046 + g, .045 + g, .030 + g * 1.2]), .02 * k, cloth if dressed_ and wear != 'robe' else skin)
        # a hand: palm, bent fingers, thumb
        n = np.array((-e, .25, 0.)); n -= w * (n @ w); n = unit(n); z = np.cross(w, n) * -e; c.limb([V(b0), V(b0 + w * .060)], s([.026, .037]), .012 * k, skin, flat=(tuple(R @ n), .62)); c.limb([V(b0 + w * .065), V(b0 + w * .108 + n * .010), V(b0 + w * .130 + n * .038)], s([.036, .031, .020]), .010 * k, skin, flat=(tuple(R @ n), .60)); th = np.array((0, 1., .3)); th -= w * (th @ w) + n * (th @ n); th = unit(th); c.limb([V(b0 + w * .022 + th * .016), V(b0 + w * .062 + th * .044 + n * .014)], s([.014, .011]), .008 * k, skin)
    # legs
    bare = wear == 'none'
    for i, e in enumerate((-1, 1)):
        if legs: hip, knee, foot = np.array((e * .095, .0, .92 + drop)), np.array(legs[i][0], float), np.array(legs[i][1], float)
        elif sit: hip, knee, foot = np.array((e * .10, .02, .90 + drop)), np.array((e * .13 + feet[i][0] * .2, .47, .93 + drop)), np.array((feet[i][0], feet[i][1] + .45, .10))
        else: hip = np.array((e * .092, 0, .92)); foot = np.array((*feet[i], .10)); knee = (hip + foot) / 2 + (0, .03 + abs(feet[i][1]) * .15, .01)
        l = 0. if bare or wear == 'robe' else .012; t = skin if bare else cloth; c.limb([W(hip), W(hip * .5 + knee * .5 + (0, .012, 0)), W(knee)], s([.094, .080 + l, .056 + l]), .04 * k, t); c.limb([W(knee), W(knee * .68 + foot * .32 - (0, .014, 0)), W(foot * .85 + knee * .15), W(foot)], s([.056 + l, .060 + l, .042 + l * 1.4, .040 + l * 1.7]), .02 * k, t)
        d = foot - knee; g = np.array((e * .32, 1., 0)) if abs(d[2]) > .5 * np.linalg.norm(d) else np.array((0, .4, .9)); g = unit(g); dn = np.array((0, 0, -1.)) if abs(d[2]) > .5 * np.linalg.norm(d) else unit(d); q = foot + dn * .062; c.limb([W(q - g * .045), W(q + g * .08), W(q + g * .165 + dn * .006)], s([.038, .042, .028]), .02 * k, t); c.limb([W(foot), W(q + g * .06)], s([.040, .036]), .02 * k, t)
    f = np.mean(feet, 0); up_ = lambda z, x, y, a_, b_: (W((0, 0, z + drop))[2], *W((x, y, 0))[:2], *s((a_ * w2, b_)))
    if legs is None and not sit:
        if wear == 'coat': c.cloth([up_(.50, f[0] * .7, f[1] * .5 - .03 - hem, .250, .195), up_(.78, 0, -.01 - hem * .4, .205, .160), up_(1.08, 0, 0, .162, .124)], .03 * k, cloth, folds=5, deep=.10, swing=.7)
        if wear == 'long': c.cloth([up_(.16, f[0] * .8, f[1] * .5 - .04 - hem, .29, .23), up_(.70, 0, -.01 - hem * .4, .215, .17), up_(1.08, 0, 0, .165, .124)], .03 * k, cloth, folds=6, deep=.12, swing=.7)
        if wear in ('coat', 'long'): z = .50 if wear == 'coat' else .16; c.limb([W((0, .30, z - .06)), W((0, .23, .74)), W((0, .165, 1.00))], s([.105, .062, .010]), .012 * k, cloth, cut=True)   # open in front
        if wear == 'robe': c.cloth([up_(.02, f[0], f[1] * .6 - .02 - hem, .29, .25), up_(.5, f[0] * .5, .01 - hem * .4, .225, .19), up_(.92, 0, 0, .188, .152), up_(1.12, 0, 0, .150, .114)], .03 * k, cloth, folds=8, deep=.15, swing=.35, sway=.5)
    elif wear in ('robe', 'long', 'coat') and legs is None:
        z = seat / k; c.cloth([(W((0, 0, .06 if wear != 'coat' else .45))[2], *W((0, .42, 0))[:2], *s((.28, .21))), (W((0, 0, z + .06))[2], *W((0, .36, 0))[:2], *s((.23, .17)))], .06 * k, cloth, folds=6, deep=.14); [c.limb([W((e * .1, .0, z + .06)), W((e * .13, .42, z + .05))], s([.12, .10]), .05 * k, cloth) for e in (-1, 1)]
    if wear in ('coat', 'long', 'suit'): [c.limb([B((e * .080, .075, 1.475)), B((e * .078, .140, 1.37)), B((e * .010, .142, 1.17))], s([.018, .024, .008]), .008 * k, cloth) for e in (-1, 1)]; [c.limb([B((0, -.075, 1.545)), B((e * .062, -.015, 1.545)), B((e * .034, .058, 1.500))], s([.016, .018, .012]), .010 * k, cloth) for e in (-1, 1)]; ball_ = B((0, .115, 1.44)); c.ball(ball_, s((.018, .012, .030)), .006 * k, cloth)
    if wear == 'robe':
        for o in (0, .05, .10): c.limb([B((-.18, .01 + o * .2, 1.47 - o * .5)), B((-.02, .125, 1.30 - o)), B((.14, .10, 1.06 - o * .8)), B((.19, -.02, .98 - o * .6))], s([.024, .020, .022, .026]), .014 * k, cloth)
        c.limb([B((-.14, -.06, 1.44)), B((0, -.13, 1.25)), B((.16, -.08, 1.0))], s([.035, .030, .035]), .02 * k, cloth)
    return W


def horse(c, k=1., at=(0, 0, 0), turn=0., legs='walk', head=(0, 0), tail=0., saddle=True, t=None):
    """A horse 1.65 m high at the withers times k, its feet at height 0. legs: walk, stand, paw or trot. head: how far it turns (degrees) and how far it is tucked in (m). Returns a function from its measures to places."""
    R = rot(0, 0, turn); W = lambda p: tuple((np.asarray(p, float) * k) @ R.T + at); s = lambda v: np.asarray(v) * k; a = (0, 0, turn); t = c.t if t is None else t; b = lambda p, r, m=.08, tilt=0: c.ball(W(p), s(r), m * k, t, turn=(tilt, 0, turn)); l = lambda p, r, m=.05, **q: c.limb([W(v) for v in p], s(r), m * k, t, **q)
    b((0, .02, 1.26), (.285, .62, .315)); b((0, .50, 1.27), (.255, .33, .36), tilt=-18); b((0, -.56, 1.33), (.285, .37, .31)); b((0, .42, 1.50), (.12, .30, .15)); [b((e * .13, -.58, 1.24), (.17, .30, .32)) for e in (-1, 1)]; [b((e * .14, .52, 1.20), (.135, .20, .32), tilt=14) for e in (-1, 1)]; [b((e * .09, .72, 1.24), (.11, .12, .17)) for e in (-1, 1)]
    h, tuck = head; Q = rot(0, 0, h); N = lambda p, f: np.array((0, .72, 1.42)) + (rot(0, 0, h * f) @ (np.array(p, float) - (0, .72, 1.42))); pr = tuple(R @ Q @ (1, 0, 0))
    l([(0, .52, 1.38), N((0, .80, 1.66), .4), N((0, .98 - tuck * .5, 1.92), .8), N((0, 1.06 - tuck, 2.06), 1)], [.27, .205, .150, .115], .08, flat=(pr, .66)); H = lambda x, y, z: N((x, 1.08 - tuck + y, 2.06 + z), 1); y, z = .245 - tuck * .55, -.42
    l([H(0, 0, .0), H(0, y * .45, z * .40), H(0, y * .95, z * .92)], [.130, .098, .066], .04, flat=(pr, .74)); l([H(0, y * .95, z * .92), H(0, y * 1.10, z * 1.03)], [.066, .056], .03); l([H(0, -.03, -.13), H(0, y * .4 - .09, z * .5 - .07)], [.085, .055], .05, flat=(pr, .7))
    for e in (-1, 1): l([H(e * .052, -.02, .10), H(e * .062, .012, .185), H(e * .058, .025, .235)], [.030, .028, .008], .02); c.ball(W(H(e * .083, y * .33, z * .24)), s(.021), .012 * k, t); c.ball(W(H(e * .045, y * 1.10 + .015, z * .98)), s((.013, .016, .018)), .01 * k, t, cut=True); l([H(e * .080, y * .2, z * .2), H(e * .070, y * .95, z * .75)], [.010, .010], .008)   # ears, eyes, nostrils, the bridle
    c.limb([W(H(0, y * 1.10 + .03, z * 1.07)), W(H(0, y * .9 - .06, z * 1.07))], s([.012, .012]), .012 * k, t, cut=True)
    for i, v in enumerate(np.linspace(0, 1, 9)): p = N((0, .98 - tuck * v - .06 - .55 * (1 - v) ** 1.1 + .02 * (i % 2), 2.16 - .60 * (1 - v) ** 1.1), .4 + .6 * v); q = N((0, .98 - tuck * v - .10 - .55 * (1 - v) + .04, 1.94 - .52 * (1 - v)), .4 + .6 * v); l([p, q + R.T @ R @ np.array((-.11, 0, -.02))], [.045, .026], .03)   # the mane falls to one side
    l([H(0, .02, .13), H(0, .10, .04), H(0, .13, -.06)], [.045, .035, .012], .02)
    l([(0, -.84, 1.50), (0, -1.00, 1.42 + tail * .3), (0, -1.09 - tail * .3, 1.12 + tail * .3), (.02, -1.06 - tail * .4, .74 + tail * .2), (.02, -1.00 - tail * .4, .46 + tail * .2)], [.050, .072, .105, .100, .035], .05); l([(.05, -1.02, 1.30), (.07, -1.13 - tail * .3, .95 + tail * .2), (.05, -1.05 - tail * .4, .58 + tail * .2)], [.05, .06, .02], .03)
    # knee, fetlock and hoof of each leg: left fore, right fore, left hind, right hind
    F, B = [(.62, .62), (.62, .15), (.68, .0)], [(-.86, .62), (-.74, .16), (-.68, .0)]; up = [(.93, .80), (.76, .52), (.74, .36)]; out = [(.80, .66), (.88, .20), (.97, .02)]; back = [(.50, .60), (.32, .17), (.36, .0)]; hf = [(-.66, .62), (-.44, .16), (-.36, .0)]; hb = [(-.98, .66), (-1.05, .20), (-1.02, .0)]
    for (x, up_, high), v in zip(((-.15, .58, 1.05), (.15, .58, 1.05), (-.16, -.56, 1.08), (.16, -.56, 1.08)), dict(stand=(F, F, B, B), walk=(up, back, hf, hb), paw=(F, up, B, hb), trot=(back, up, hf, hb))[legs]):
        (ky, kz), (fy, fz), (hy, hz) = v; fore = up_ > 0; l([(x, up_, high), (x, (up_ + ky) / 2 + (.02 if fore else .05), (high + kz) / 2), (x, ky, kz)], [.115, .082, .056] if fore else [.150, .100, .060], .05); l([(x, ky, kz), (x, (ky + fy) / 2, (kz + fz) / 2), (x, fy, fz)], [.055, .036, .044], .015); d = unit(np.array((0, hy - fy, hz - fz, ))); l([(x, fy, fz), tuple(np.array((x, hy, hz)) - d * .085)], [.043, .046], .012); l([tuple(np.array((x, hy, hz)) - d * .085), tuple(np.array((x, hy, hz)) - d * .035)], [.058, .074], .008)
        if hz <= .02: c.ball(W((x, hy, -.06)), s((.2, .2, .06)), .004 * k, t, cut=True)
    if saddle: b((0, -.02, 1.535), (.20, .30, .075), .03); b((0, -.30, 1.60), (.17, .06, .09), .03); l([(0, .22, 1.56), (0, .25, 1.70)], [.05, .035], .03); [c.cloth([(W((0, 0, .98))[2], *W((e * .235, -.10, 0))[:2], *s((.085, .36))), (W((0, 0, 1.45))[2], *W((e * .20, -.08, 0))[:2], *s((.10, .34)))], .02 * k, t) for e in (-1, 1) if turn == 0]
    return W


def solid(m):
    """Leaves out crumbs and hollows inside."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    _, i, j = np.unique(np.round(m.v * 2e4).astype(int), axis=0, return_index=True, return_inverse=True); f = j.ravel()[m.f]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]; m = Mesh(m.v[i], f, m.t[i])
    n, k = connected_components(coo_matrix((np.ones(len(m.f) * 2), (np.r_[m.f[:, 0], m.f[:, 1]], np.r_[m.f[:, 1], m.f[:, 2]])), shape=(len(m.v),) * 2)); k = k[m.f[:, 0]]; vol = np.bincount(k, np.einsum('ij,ij->i', m.v[m.f[:, 0]], np.cross(m.v[m.f[:, 1]], m.v[m.f[:, 2]])), n) * np.sign(np.sum(np.einsum('ij,ij->i', m.v[m.f[:, 0]], np.cross(m.v[m.f[:, 1]], m.v[m.f[:, 2]])))); f = m.f[(vol > vol.max() * .002)[k]]; u, i = np.unique(f, return_inverse=True); return Mesh(m.v[u], i.reshape(-1, 3), m.t[u])


def plainer(m, n):
    """fewer(), and where touching parts keep it from getting there, once more after joining corners that lie close together."""
    out = fewer(m, n); g = np.abs(m.v).max() / 160
    while len(out.f) > n * 1.2 and g < np.abs(m.v).max() / 12:
        _, i, j = np.unique(np.round(out.v / g).astype(int), axis=0, return_index=True, return_inverse=True); f = j.ravel()[out.f]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]; _, k = np.unique(np.sort(f, 1), axis=0, return_index=True); out = fewer(Mesh(out.v[i], f[np.sort(k)], out.t[i], out.o[i]), n); g *= 1.35
    return out


def swell(m, heads, back=False):
    """Blows up the heads, so that making a mesh plainer spends more triangles on faces; `back` undoes it."""
    v = m.v.copy()
    for o, R in heads[::-1] if back else heads:
        r = np.linspace(0, 6, 600); w = r * (1 + 1.1 * np.exp(-r * r)); d = v - o; l = np.linalg.norm(d, axis=1) / R; v = o + d * ((np.interp(l, w, r) if back else np.interp(l, r, w)) / np.maximum(l, 1e-9))[:, None] if len(v) else v
        far = l > 5; v[far] = (o + d)[far]
    return Mesh(v, m.f, m.t, m.o)


def smooth(c, step, *faces, reach=None, shade=True, bumps=None):
    """The clay as one mesh for each number of triangles asked for, with the dark of its hollows."""
    m = solid(c.mesh(step, bumps)); full = fewer(m, 60000)
    full = shaded(full, reach) if shade else full; return [tidy(swell(plainer(swell(full, c.heads), n), c.heads, True), (500, 250, 125)[min(i, 2)]) for i, n in enumerate(faces)]


def tidy(m, steps=500):
    """The same mesh in half the bytes: corners on a grid of so many steps from the middle to the furthest one (500, 250 or 125: kit.packed() then stores few different numbers), and triangles in the order of a walk round one corner after another, so that they share corners with those just before them."""
    step = np.abs(m.v).max() / steps; v = np.round(m.v / step) * step; q = np.round(m.v / step).astype(int); f = [t for t in m.f.tolist() if len({tuple(q[k]) for k in t}) == 3]; n = len(f); by, around = {}, {}
    for i, t in enumerate(f):
        for k in range(3): by[t[k], t[(k + 1) % 3]] = i; around.setdefault(t[k], []).append(i)
    left, out, names, seen, at, start = [True] * n, [], [], set(), 0, sorted(range(n), key=lambda i: v[f[i][0], 2])
    def emit(i, t):
        left[i] = False; out.append(t); names.extend(k for k in t if k not in seen and not seen.add(k))
    p = 0
    while len(out) < n:
        if p == len(names):
            while not left[start[at]]: at += 1
            emit(start[at], f[start[at]])
        c = names[p]; p += 1; l = [i for i in around[c] if left[i]]
        while l:
            best = None
            for i in l:
                k = f[i].index(c); t = f[i][k:] + f[i][:k]; j = by.get((t[1], t[0]))
                if j is not None and not left[j]: best = i, t; break
            if not best: k = f[l[0]].index(c); best = l[0], f[l[0]][k:] + f[l[0]][:k]
            emit(*best); l = [i for i in l if left[i]]
    return Mesh(v, np.array(out), m.t, m.o)
