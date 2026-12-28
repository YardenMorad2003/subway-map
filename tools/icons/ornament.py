"""Ornament for tools/icons with few triangles: a wall's own axes to hang things on, columns, porticos, arched windows, cornices, domes and spires.

Looks are names of styles from kit.style(). Everything stands a hand's width in front of the wall behind it, so that the two don't flicker.
"""
import numpy as np

from kit import ccw, circle


class Front:
    """A wall of building `b` from a to c, seen from outside with a on the left. Points are (u, v, z): metres along the wall from a, metres out from it, height."""
    def __init__(self, b, a, c): self.b = b; self.a = np.array(a, float); d = np.subtract(c, a); self.width = float(np.hypot(*d)); self.t = d / self.width; self.n = np.array([self.t[1], -self.t[0]])

    def at(self, u, v, z): return (*(self.a + self.t * u + self.n * v), z)

    def panel(self, points, look, v=.08): self.b.face([self.at(u, v, z) for u, z in points], look)

    def pane(self, u0, u1, z0, z1, look, v=.08): self.panel([(u0, z0), (u1, z0), (u1, z1), (u0, z1)], look, v)

    def box(self, u0, u1, z0, z1, look, out=1., back=0., roof=None, under=True):
        """A block standing out from the wall: front, two sides, top and, unless it stands on the ground, its underside."""
        p, roof = self.at, look if roof is None else roof; f = self.b.face
        f([p(u0, out, z0), p(u1, out, z0), p(u1, out, z1), p(u0, out, z1)], look); f([p(u0, back, z0), p(u0, out, z0), p(u0, out, z1), p(u0, back, z1)], look); f([p(u1, out, z0), p(u1, back, z0), p(u1, back, z1), p(u1, out, z1)], look)
        f([p(u0, out, z1), p(u1, out, z1), p(u1, back, z1), p(u0, back, z1)], roof)
        if under and z0 > .5: f([p(u0, back, z0), p(u1, back, z0), p(u1, out, z0), p(u0, out, z0)], look)

    def arch(self, u, w, z0, z1, look, v=.08, steps=6):
        """A window with a round top; z1 is the crown of the arch."""
        r = w / 2; self.panel([(u - r, z0), (u + r, z0), *((u + r * np.cos(t), z1 - r + r * np.sin(t)) for t in np.linspace(0, np.pi, steps + 1))], look, v)

    def spread(self, n, u0=0., u1=None): u1 = self.width if u1 is None else u1; return [u0 + (u1 - u0) * (i + .5) / n for i in range(n)]

    def arches(self, n, share, z0, z1, look, u0=0., u1=None, **more):
        """n arched windows side by side, each `share` of its bay wide."""
        for u in self.spread(n, u0, u1): self.arch(u, share * ((self.width if u1 is None else u1) - u0) / n, z0, z1, look, **more)

    def panes(self, n, share, z0, z1, look, u0=0., u1=None, v=.08):
        for u in self.spread(n, u0, u1): w = share * ((self.width if u1 is None else u1) - u0) / n / 2; self.pane(u - w, u + w, z0, z1, look, v)

    def column(self, u, v, z0, z1, r, look, sides=6, cap=.14):
        """Round, with a square block of `cap` of its height on top."""
        x, y = self.at(u, v, 0)[:2]; top = z1 - (z1 - z0) * cap * .5; self.b.loft([(z0, circle(x, y, r, sides, 15)), (top, circle(x, y, r * .86, sides, 15))], look)
        if cap: self.box(u - r * 1.2, u + r * 1.2, top, z1, look, v + r * 1.2, v - r * 1.2)

    def columns(self, n, u0, u1, v, z0, z1, r, look, **more):
        """n of them, the first at u0 and the last at u1."""
        for u in np.linspace(u0, u1, n): self.column(u, v, z0, z1, r, look, **more)

    def gable(self, u0, u1, z, rise, look, out=1., back=0., field=None, roof=None):
        """A pediment: a low triangle on a cornice, its field a little deeper."""
        m, p, f = (u0 + u1) / 2, self.at, self.b.face; roof = roof or look; self.box(u0, u1, z - .5, z, look, out + .5, back); f([p(u0, out, z), p(u1, out, z), p(m, out, z + rise)], look)
        if field: d = .82; f([p(m + (u0 - m) * d, out + .06, z + rise * .09), p(m + (u1 - m) * d, out + .06, z + rise * .09), p(m, out + .06, z + rise * (.09 + d))], field)
        f([p(u1, out + .5, z), p(u1, back, z), p(m, back, z + rise), p(m, out + .5, z + rise)], roof); f([p(u0, back, z), p(u0, out + .5, z), p(m, out + .5, z + rise), p(m, back, z + rise)], roof)
        for u in (u0, u1): f([p(u, out, z), p(u, out + .5, z), p(m, out + .5, z + rise), p(m, out, z + rise)][::1 if u == u0 else -1], look)

    def portico(self, n, u0, u1, z0, z1, r, look, deep=4., band=2.4, rise=0., steps=0, shade=None, field=None, roof=None, **more):
        """Columns `deep` metres in front of the wall on a floor at z0, with a beam `band` metres high on them, up to z1, and a pediment above if `rise` is given. steps: how far the stairs run out."""
        if steps:
            k = max(2, int(round(z0 / 1.2)))
            for i in range(k): self.box(u0 - 1.5 * r, u1 + 1.5 * r, 0 if i == 0 else z0 * i / k, z0 * (i + 1) / k, look, deep + r * 1.4 + steps * (1 - (i + 1) / k))
        elif z0 > .3: self.box(u0 - 1.5 * r, u1 + 1.5 * r, 0, z0, look, deep + r * 1.4)
        if shade: self.pane(u0, u1, z0, z1 - band, shade)
        self.columns(n, u0, u1, deep, z0, z1 - band, r, look, **more); self.box(u0 - 1.3 * r, u1 + 1.3 * r, z1 - band, z1, look, deep + 1.2 * r)
        if rise: self.gable(u0 - 1.6 * r, u1 + 1.6 * r, z1, rise, look, deep + 1.2 * r, 0., field, roof)

    def cornice(self, z, high, out, look, u0=0., u1=None): self.box(u0, self.width if u1 is None else u1, z, z + high, look, out)


def fronts(b, outline):
    """A Front for every edge of an outline in the building's own axes, counter-clockwise from its first corner."""
    p = ccw(outline); return [Front(b, a, c) for a, c in zip(p, np.roll(p, -1, 0))]


def grown(outline, out):
    """The outline moved outwards (inwards if negative) corner by corner."""
    p = ccw(outline); d = np.roll(p, -1, 0) - p; n = np.c_[d[:, 1], -d[:, 0]] / np.hypot(*d.T)[:, None]; m = np.roll(n, 1, 0); return p + out * (n + m) / np.maximum(1 + (n * m).sum(1), .3)[:, None]


def ledge(b, outline, z, high, out, look):
    """A cornice all around: out at an angle, a short upright face, and back in on top."""
    b.loft([(z, grown(outline, .02)), (z + high * .45, grown(outline, out)), (z + high, grown(outline, out)), (z + high + .02, grown(outline, -.1))], look)


def dome(b, x, y, r, z, high, look, n=14, rows=4, top=.06, start=0.):
    b.loft([(z + high * np.sin(t), circle(x, y, r * np.cos(t) + top * r * (t > 1.5), n, start)) for t in np.linspace(0, np.pi / 2, rows + 1)], look, look)


def spire(b, outline, z, top, look, at=None, point=.02):
    p = np.asarray(outline, float)[:, :2]; m = p.mean(0) if at is None else np.array(at, float); b.loft([(z, p), (top, m + (p - m) * point)], look)
