"""Ornament for tools/icons with few triangles: a wall's own axes to hang things on, columns, porticos, arched windows, cornices, domes and spires.

Looks are names of styles from kit.style(). Everything stands a hand's width in front of the wall behind it, so that the two don't flicker.
"""
import os

import numpy as np
import shapely

from kit import NAMES, STYLES, ccw, circle, style
from party import lot_walls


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


def clone(id_, name, times=1.):
    """The number of a style like another one, its wall `times` as light."""
    if name not in NAMES:
        s = [*STYLES[id_]]; s[8:11], s[12:15] = [round(v * times, 4) for v in s[8:11]], [round(v * times, 4) for v in s[12:15]]; NAMES[name] = len(STYLES); STYLES.append(s)
    return NAMES[name]


def bare_wall(s):
    """The number of the plain wall in the colour of style s."""
    r, g, b, shine = (round(v * 50) / 50 if v > .06 else round(v, 2) for v in STYLES[s][8:12]); name = f'plain {r} {g} {b} {shine}'
    if name not in NAMES: NAMES[name] = len(STYLES); STYLES.append([1, 1, 3, 0, 0, 0, 0, 0, r, g, b, shine, r, g, b, 0, r, g, b, 0, 0, 0, 0, 0])
    return NAMES[name]


def lean(make):
    """For a file's buildings(): takes the styles that it added and no building uses, or that are there twice, out of the table again."""
    def run(): start = len(STYLES); return compact(start, make())
    return run


def compact(start, buildings):
    old, new, rows = STYLES[start:], {}, {}
    for i in sorted({i for b in buildings for i, _ in b.faces if i >= start}): r = old[i - start]; new[i] = rows.setdefault(near(r), (start + len(rows), r))[0]
    STYLES[start:] = [[*r] for _, r in rows.values()]; [NAMES.pop(n) for n in [n for n, i in NAMES.items() if i >= start]]
    for b in buildings: b.faces = [(new.get(i, i), p) for i, p in b.faces]
    return buildings


def near(r):
    """The same for styles that nobody can tell apart: a floor within 2 cm, a window within 2 % of its bay, a colour within one of 40 steps."""
    c = lambda v: tuple(round(q ** (1 / 2.2) * 40) for q in v); return r[2], round(r[0], 1), round(r[1] * 33), r[3], *(round(v * 50) for v in r[4:8]), c(r[8:11]), round(r[11], 1), c(r[12:15]), round(r[15], 1), c(r[16:19]), *(round(v, 1) for v in r[19:23]), round(r[23], 2)


def aged(b, k):
    """All walls of stone and brick of a building darker with soot (k below 1) or cleaner. Glass and metal stay."""
    b.faces = [(clone(i, f'aged {i} {k}', k), p) if i and STYLES[i][11] < .15 and STYLES[i][23] < .2 else (i, p) for i, p in b.faces]; return b


def parapets(b, high=1.1, wide=.55, least=90, budget=110):
    """Nothing if rims.py is there, with which build.py gives all drawn buildings a parapet as high as the laser scan shows it. Else the edge of a roof as one sees it from the air: the wall goes on a little above it, with light coping. Only where nothing taller stands next to it, the highest and largest roofs first, until `budget` triangles are used up."""
    if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rims.py')): return b
    walls, roofs = [], {}
    for i, p in b.faces:
        n = np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0) / 2; a = np.linalg.norm(n)
        if a < .5: continue
        if abs(n[2]) > .995 * a:
            if i == 0 and p[0, 2] > 8: roofs.setdefault(round(float(p[:, 2].mean()) / .3), []).append(p)
        elif abs(n[2]) < .3 * a: walls.append((i, shapely.LineString([p[(p[:, :2] @ (-n[1], n[0])).argmin(), :2], p[(p[:, :2] @ (-n[1], n[0])).argmax(), :2]]), p[:, 2].min(), p[:, 2].max()))
    if not walls: return b
    add = lambda look, c: b.faces.append((look, np.array(c, float))); lines = shapely.STRtree([w[1] for w in walls]); rings = []
    for l in roofs.values():
        z = float(max(p[:, 2].max() for p in l)); g = shapely.union_all(shapely.make_valid(np.array([shapely.Polygon(p[:, :2]) for p in l])), grid_size=.02)
        rings += [(z, shapely.simplify(shapely.buffer(shapely.buffer(q, .05, join_style='mitre'), -.05, join_style='mitre'), .3)) for q in shapely.get_parts(g) if q.geom_type == 'Polygon' and q.area > least]
    for z, g in sorted(rings, key=lambda q: -q[0] * q[1].area ** .5):
        if g.geom_type != 'Polygon': continue
        p = ccw(np.array(g.exterior.coords)[:-1, :2]); d = np.roll(p, -1, 0) - p; long_ = np.hypot(*d.T); n = np.c_[d[:, 1], -d[:, 0]] / long_[:, None]; m = np.roll(n, 1, 0); q = p - wide * (n + m) / np.maximum(1 + (n * m).sum(1), .5)[:, None]
        for i in np.argsort(-long_):
            j = (i + 1) % len(p)
            if long_[i] < 1.6 or budget < 6: break
            at = [k for k in lines.query(shapely.Point((p[i] + p[j]) / 2).buffer(.5), predicate='intersects') if abs(np.dot(np.diff(np.array(walls[k][1].coords), axis=0)[0], n[i])) < .3 * walls[k][1].length]
            under = [k for k in at if abs(walls[k][3] - z) < .5]
            if not under or any(walls[k][3] > z + 1.6 for k in at) or STYLES[walls[under[0]][0]][23] > .3: continue
            s = walls[under[0]][0]; plain = bare_wall(s) if s else 0; rim = coping(STYLES[s]); budget -= 6
            add(plain, [(*p[i], z), (*p[j], z), (*p[j], z + high), (*p[i], z + high)]); add(rim, [(*p[i], z + high), (*p[j], z + high), (*q[j], z + high), (*q[i], z + high)]); add(plain, [(*q[j], z), (*q[i], z), (*q[i], z + high), (*q[j], z + high)])
    return b


def coping(s):
    """What lies on a parapet: metal on glass towers, else stone a little lighter than the wall."""
    name, colour, shine = ('coping metal', '8f9496', .2) if s[11] > .2 else ('coping light', 'b9b4a8', 0) if np.dot(s[8:11], (.25, .67, .08)) > .28 else ('coping', '9c958a', 0)
    return NAMES[name] if name in NAMES else NAMES[style(name, colour, kind='solid', shine=shine)]


def finished(buildings, soot=(), bare=()):
    """The last touch: common brick towards the neighbours (party.py), soot or a recent cleaning on stone and brick, then parapets. `soot` names buildings and how light they are (1 is as drawn); for all others a small difference from house to house is made up, so that neighbours of the same stone can be told apart. `bare` get no parapets."""
    soot = dict(soot)
    for b in lot_walls(buildings):
        k = soot.get(b.name) or (.86, .92, 1, 1, 1.06)[sum(map(ord, b.name)) % 5]
        if k != 1: aged(b, k)
        if b.name not in bare: parapets(b)
    return buildings
