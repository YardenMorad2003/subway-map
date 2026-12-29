"""The Upper West Side, 59th to 110th Street between Central Park and the Hudson: the apartment houses of 1885 to 1941 that make up its avenues, and what came after them.

Measured: outline, steps and heights (the city's 3-D model of 2014), which walls stand on a street, on the line to a neighbour or in a yard. On record: architect, year, style and stuff of about 370 of them (the city's list of buildings in
historic districts), year, use and storeys of the others (its tax lots). upper-west.json holds a row for each: building number, title, year, brick, foot, rhythm of the windows, crown, storeys.
Made up, or the likeliest for the year and the architect: the shade of the brick wherever the record says no more than "brick" and no photo showed it, the rhythm of the windows, which houses kept their cornice, and the plain brick on
the walls that look at a neighbour or a yard. Those by name further down were drawn by hand from what is known about them.
"""
import functools
import json
import os

import numpy as np
import shapely

from kit import NAMES, STYLES, Building, Model, circle, rect, rgb, shared, style

HERE = os.path.dirname(os.path.abspath(__file__)); GRID = -29.24; FOOT = 12.4   # height of the stone foot: a ground floor of 4.8 m and two of 3.8
BRICKS = dict(red='754a3c', wine='684438', rust='8a604a', brown='655242', dark='4f443b', tan='917e68', buff='a19079', sand='b0a48e', cream='bab09d', grey='96918a', white='c3bfb6', lime='b0a795', salmon='9b7f6e')   # how much light they give back
SIDES = dict(red=('6d5042', '7a6656'), wine=('5f493d', '6d5042'), rust=('7a6656', '6d5042'), brown=('6b5c4d', '5f493d'), dark=('5f493d', '6b5c4d'), tan=('8a7a66', '6b5c4d'), buff=('8f826e', '7a6656'), sand=('8f826e', '8a7a66'), cream=('8f826e', '8a7a66'), grey=('7f7a71', '6b5c4d'), white=('8f826e', '7f7a71'), lime=('8a7a66', '7f7a71'), salmon=('7a6656', '8a7a66'))   # common brick behind them
FEET = dict(lime='b0a795', soot='938b7d', brownstone='6d594c', granite='8b8680')
FEW = ('dark', 'grey', 'white', 'salmon', 'lime')
OLD = dict(gloss=.55, vary=.8)
PLANS = dict(   # how windows sit in the wall
    single=dict(bay=2.6, x=(.31, .69), y=(.24, .77), deep=.28, **OLD), pair=dict(bay=1.8, x=(.13, .87), y=(.24, .77), every=2, thick=.36, deep=.28, **OLD), triple=dict(bay=1.55, x=(.08, .92), y=(.22, .78), every=3, thick=.3, deep=.28, **OLD),
    close=dict(bay=2.1, x=(.27, .73), y=(.22, .76), deep=.28, **OLD), wide=dict(bay=3.3, x=(.18, .82), y=(.3, .82), deep=.2, gloss=.6, vary=.9), estate=dict(bay=2.7, x=(.27, .73), y=(.32, .8), deep=.18, gloss=.6, vary=.9),
    yard=dict(bay=3.2, x=(.35, .65), y=(.27, .75), deep=.2, gloss=.5, vary=.9), lot=dict(bay=6.6, x=(.42, .57), y=(.3, .72), deep=.2, gloss=.45, vary=.9), foot=dict(bay=3.1, x=(.27, .73), y=(.16, .8), deep=.4, gloss=.6, vary=.6), panes=dict(bay=2.9, x=(.09, .91), y=(.14, .92), deep=.15, gloss=.9, vary=.6))
RHYTHM = dict(plain=('single',), pairs=('pair',), close=('close',), ends=('pair', 'single'), middle=('single', 'pair'), bays=('triple', 'single'), rich=('triple', 'pair'), wide=('wide',), estate=('estate',), panes=('panes',), corners=('wide', 'single'))   # what stands at the ends of a front, and between them


def calm(c, keep=.56):
    """The low sun of the map is warm and makes brick look stronger than it is: a little less colour, as bright as before."""
    v = np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], float); m = v @ (.3, .59, .11); return ''.join(f'{int(round(q)):02x}' for q in np.clip(m + (v - m) * keep, 0, 255))


def dim(c, k): c = np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)]) / 255; return ''.join(f'{int(round(255 * v)):02x}' for v in np.clip(c * k ** (1 / 2.2), 0, 1))


def wall(tone, plan, floor=3.1, glass='1d2226', sill=None, start=None, **own):
    """A style from the tables above; tone is a name or a colour. The table of styles is short, so what only a house or two would need takes the next best."""
    if tone in FEW: plan = dict(triple='pair', close='single', estate='wide', panes='panes' if tone == 'grey' else 'wide').get(plan, plan)
    elif plan == 'panes' and tone in ('rust', 'tan', 'buff', 'wine', 'red'): plan = 'wide'
    if plan == 'estate' or plan == 'close' and tone not in ('red', 'buff'): plan = 'wide' if plan == 'estate' else 'single'
    if floor in (2.95, 3.3): floor = 2.8 if plan == 'wide' else 3.1
    c = calm(BRICKS.get(tone) or FEET.get(tone) or tone); n = f'uws {tone} {plan} {floor} {glass} {sill} {start} {sorted(own.items())}'
    if n in NAMES: return n
    return style(n, c, glass, sill or dim(c, .86), floor=floor, start=round(FOOT % floor, 2) if start is None else start, **{**PLANS[plan], **own})


def solid(tone, shine=0., night=0.):
    c = calm(BRICKS.get(tone) or FEET.get(tone) or tone); n = f'uws solid {c} {shine} {night}'
    if n not in NAMES: style(n, c, kind='solid', shine=shine, night=night); r = STYLES[NAMES[n]]; r[8:11] = r[12:15] = r[16:19] = shared(rgb(c)); r[19:22] = 0, 0, 0
    return n


@functools.cache
def streets():
    """The middle lines of the streets here, on the map."""
    out = []
    for v in json.load(open(f'{HERE}/../../site/data/streets.json')).values():
        for r in v:
            if len(r) > 5 and -46000 < r[2] < 2000 and 40000 < r[3] < 90000: out.append(shapely.LineString(np.cumsum(np.array(r[2:], float).reshape(-1, 2), 0) / 10))
    return shapely.STRtree(out)


def street(a, b=None):
    """How far the nearest street is from a place, or whether the line from a to b meets one."""
    t = streets()
    if b is not None: return len(t.query(shapely.LineString([a, b]), predicate='intersects')) > 0
    i, d = t.query_nearest(shapely.Point(a), return_distance=True, all_matches=False); return d[0]


HIGH = {1089703: 50.3, 1056462: 46.3, 1079453: 38.2, 1085591: 38.2, 1028830: 54.9, 1090817: 56.4}   # not in the model, or as the house before it: the outline drawn up to the height in the city's list
SCALE = {1030505: .83, 1030534: .78, 1030891: .84}   # too high in the model by the laser scan of 2017


def upright(ground, high):
    out = []
    for g in shapely.get_parts(ground):
        q = np.array(shapely.simplify(g, .3).exterior.coords)[:-1, :2]; out += [np.array([(*a, 0), (*c, 0), (*c, high), (*a, high)]) for a, c in zip(q, np.roll(q, -1, 0))] + [np.c_[q, np.full(len(q), high)]]
    return out


class House:
    """A building of the city's model taken apart: level roofs, and walls as shapes of (way along, height) with their outward side."""
    def __init__(self, bin_):
        faces, ground, self.at = Model.read(bin_); faces = upright(ground, HIGH[bin_]) if bin_ in HIGH else [p * (1, 1, SCALE.get(bin_, 1)) for p in faces]; self.roofs, self.walls, self.slopes = [], [], []; at = np.array([*self.at, 0]); self.ground = shapely.make_valid(shapely.transform(ground, lambda p: p - self.at))
        for p in faces:
            p = p - at; n = np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0) / 2; l = np.linalg.norm(n)
            if l < .4: continue
            if abs(n[2]) > .95 * l: self.roofs.append((float(p[:, 2].mean()), shapely.make_valid(shapely.Polygon(p[:, :2])), p)) if p[:, 2].mean() > 1 else None
            elif abs(n[2]) > .1 * l: self.slopes.append(p)
            else: self.walls.append((p, n[:2] / np.hypot(*n[:2]), l))
        z = sorted({round(h * 2) / 2 for h, *_ in self.roofs}, reverse=True); whole = max(self.ground.area, 1.); self.top, have = z[0] if z else 0., 0.
        for h in z:
            have += sum(g.area for q, g, _ in self.roofs if abs(q - h) < .3)
            if have > .3 * whole: self.top = max(q for q, *_ in self.roofs if abs(q - h) < .3); break
        self.hull = shapely.minimum_rotated_rectangle(self.ground).exterior; self.sort()

    def out(self, p, n):
        """The outward side of a wall: away from the roof above it."""
        m, z = p[:, :2].mean(0), p[:, 2]; mid = (z.min() + z.max()) / 2; s = [any(h > mid and shapely.contains_xy(g, *(m + n * e)) for h, g, _ in self.roofs) for e in (.4, -.4)]; return -n if s[0] and not s[1] else n if s[1] and not s[0] else n * (1 if n @ m >= 0 else -1)

    def sort(self):
        """front: on a street. lot: on the line to the next house. yard: all others."""
        new = []
        for p, n, l in self.walls:
            n = self.out(p, n); t = np.array([-n[1], n[0]]); u = p[:, :2] @ t; m = p[:, :2].mean(0); wide = np.ptp(u); at = m + self.at; far = np.abs(shapely.distance(self.hull, shapely.points(p[:, :2]))).max()
            own = any(h > p[:, 2].min() + 3 and g.intersects(shapely.LineString([m + n * .5, m + n * 26])) for h, g, _ in self.roofs)
            if street(at + n * .3, at + n * 27) and (not own or far > 3): kind = 'front'
            elif far > 2.5 and wide < 26 and street(at) < 24 and not own: kind = 'front'
            else: kind = 'lot' if far < 1.3 and wide > 5 else 'yard'
            new.append([p, n, t, u, kind])
        ways = [w[1] for w in new if w[4] == 'front' and np.ptp(w[3]) > 6]
        for w in new:   # the back of a house between two others looks into the yard
            if w[4] == 'lot' and len(ways) and all(w[1] @ v < -.8 or w[1] @ v > .8 for v in ways): w[4] = 'yard'
        self.walls = self.bends(new)

    def bends(self, walls, least=1.5):
        """Round corners and bays come in slivers of a foot: joined to faces wide enough for a window."""
        by, out = {}, []
        for w in walls:
            z = w[0][:, 2]; k = (round(z.min(), 1), round(z.max(), 1)); (by.setdefault(k, []) if len(w[0]) == 4 and np.ptp(w[3]) < 1.3 and np.ptp(z) > 6 else out).append(w)
        for (z0, z1), ws in by.items():
            ends = [(w[2] * w[3].min() + w[1] * (w[0][0, :2] @ w[1]), w[2] * w[3].max() + w[1] * (w[0][0, :2] @ w[1])) for w in ws]; free = set(range(len(ws))); at = {}
            for i, (a, _) in enumerate(ends): at.setdefault(tuple(np.round(a * 5).astype(int)), []).append(i)
            def after(i):
                k = np.round(ends[i][1] * 5).astype(int); return next((j for dx in (0, 1, -1) for dy in (0, 1, -1) for j in at.get((k[0] + dx, k[1] + dy), ()) if j in free and ws[i][1] @ ws[j][1] > .55), None)
            follows = {after(i) for i in range(len(ws))}
            for i in sorted(range(len(ws)), key=lambda i: i in follows):
                if i not in free: continue
                line = [i]; free.discard(i)
                while (j := after(line[-1])) is not None: line.append(j); free.discard(j)
                if len(line) < 3: out += [ws[j] for j in line]; continue
                p = np.array([ends[line[0]][0]] + [ends[j][1] for j in line]); far = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; k = max(1, int(far[-1] // least)); q = np.c_[np.interp(np.linspace(0, far[-1], k + 1), far, p[:, 0]), np.interp(np.linspace(0, far[-1], k + 1), far, p[:, 1])]; kinds = [ws[j][4] for j in line]; kind = max(set(kinds), key=kinds.count)
                for a, c in zip(q, q[1:]):
                    d = c - a; d = d / np.hypot(*d); f = np.array([(*a, z0), (*c, z0), (*c, z1), (*a, z1)]); out.append([f, np.array([d[1], -d[0]]), d, f[:, :2] @ d, kind])
        return out


def pieces(p, n, t, u, cells):
    """Cuts a wall into cells (u0, u1, z0, z1, look) and gives the faces of each."""
    o = p[0, :2] @ n; z = p[:, 2]; rect_ = len(p) == 4 and all(min(abs(a - u.min()), abs(a - u.max())) < .05 for a in u) and all(min(abs(a - z.min()), abs(a - z.max())) < .05 for a in z); shape = None if rect_ else shapely.make_valid(shapely.Polygon(np.c_[u, z]))
    for u0, u1, z0, z1, look in cells:
        if rect_:
            a, b, c, d = max(u0, u.min()), min(u1, u.max()), max(z0, z.min()), min(z1, z.max())
            if b - a > .05 and d - c > .05: yield look, np.array([(*(t * a + n * o), c), (*(t * b + n * o), c), (*(t * b + n * o), d), (*(t * a + n * o), d)])
        else:
            for q in shapely.get_parts(shapely.intersection(shape, shapely.box(u0, z0, u1, z1))):
                if q.geom_type == 'Polygon' and q.area > .1: r = np.array(shapely.geometry.polygon.orient(q).exterior.coords)[:-1]; yield look, np.c_[np.outer(r[:, 0], t) + n * o, r[:, 1]]


def put(b, look, p): b.faces.append((0 if look is None else NAMES[look], np.asarray(p, float)))


def thirds(lo, hi, rhythm, luck):
    """Parts of a front, side by side: (from, to, plan)."""
    plans = RHYTHM[rhythm]; w = hi - lo
    if len(plans) == 1 or w < 11: return [(lo, hi, plans[-1] if w < 11 else plans[0])]
    e = (dict(pair=4.4, triple=5.2, single=3.2, wide=4.).get(plans[0], 4.) + luck * .8) * (1 if w < 26 else 1.25)
    if w < 38: return [(lo, lo + e, plans[0]), (lo + e, hi - e, plans[1]), (hi - e, hi, plans[0])]
    m = (lo + hi) / 2; return [(lo, lo + e, plans[0]), (lo + e, m - e / 2, plans[1]), (m - e / 2, m + e / 2, plans[0]), (m + e / 2, hi - e, plans[1]), (hi - e, hi, plans[0])]


def ledge(b, a, c, n, z, tall, out, look, under=True):
    """A ledge of stone or metal along the top of a wall from a to c, which catches the light and throws a line of shade."""
    d = (c - a) / np.hypot(*(c - a)); a, c = a - d * out * .8, c + d * out * .8; e, f = a + n * out, c + n * out; lo, hi = z - tall, z
    put(b, look, [(*e, lo), (*f, lo), (*f, hi), (*e, hi)]); put(b, look, [(*e, hi), (*f, hi), (*c, hi), (*a, hi)])
    if under: put(b, look, [(*a, lo), (*c, lo), (*f, lo), (*e, lo)])


def house(title, bin_, tone, foot='lime', rhythm='ends', crown='none', floor=3.1, glass='1d2226', trim=None, h=None, side=None, slope='5a5b5c'):
    """One of the many. crown: 'none', 'cornice' (stone), 'copper' (green), 'dark' (painted metal), 'small', 'band' (the top storeys in stone); a plus joins two of them."""
    h = h or House(bin_); b = Building(title, *h.at, GRID); luck = (sum(map(ord, title)) * 7919 % 997) / 997; low = FOOT if foot else 0.; common = side or SIDES.get(tone, ('7a6656', '6b5c4d'))[int(luck * 7) % 2]; trim = trim or ('lime' if foot in (None, 'lime') else foot); marks = crown.split('+')
    start = round(FOOT % floor, 2); upto = lambda z: start + floor * np.floor((z - .85 - start) / floor); brick = solid(tone); cap = solid(trim)
    for z, _, p in h.roofs: put(b, None, p)
    for p in h.slopes: put(b, solid(slope), p)
    for p, n, t, u, kind in h.walls:
        z0, z1 = p[:, 2].min(), p[:, 2].max(); a, c = u.min(), u.max(); cells = []
        if z0 > h.top - 1.2 and z1 - z0 < 9.5:   # stairs, lifts and tanks on the roof
            if z1 - z0 > .3: b.faces += [(NAMES[l], q) for l, q in pieces(p, n, t, u, [(a, c, z0, z1, solid(common))])]
            continue
        if kind == 'front' and c - a > 1.25:
            end = upto(z1) if z1 - max(z0, low) > floor + 1 else z1; body = end - 2 * floor if 'band' in marks and z1 > h.top - 4 and end - low > 7 * floor else end
            if low and z0 < 3: cells.append((a, c, z0, min(low, z1), wall(foot, 'foot', 3.8, start=1.)))
            if z1 > low: cells += [(q, r, max(low, z0), body, wall(tone, plan, floor, glass)) for q, r, plan in thirds(a, c, rhythm, luck)]
            if end > body: cells.append((a, c, body, end, wall(trim, 'single', floor, glass)))
            if z1 > end: cells.append((a, c, end, z1, cap if 'band' in marks or 'trim' in marks else brick))
        elif kind == 'front': cells = [(a, c, z0, low, solid(foot or tone)), (a, c, low, z1, brick)] if low and z0 < low < z1 else [(a, c, z0, z1, brick)]
        elif c - a < 2.2: cells = [(a, c, z0, z1, solid(common))]
        else:
            end = upto(z1) if z1 - z0 > 2 * floor else z1; look = wall(common, 'lot' if kind == 'lot' else 'yard'); cells = [(a, c, max(z0, .7), z1, look)]
            if z0 < .6: cells.append((a, c, z0, .7, solid(common)))
        b.faces += [(NAMES[l], q) for l, q in pieces(p, n, t, u, cells)]
        if kind == 'front' and c - a > 5 and z1 > h.top - 1 and z0 < h.top - 8:
            e, f = t * a + n * (p[0, :2] @ n), t * c + n * (p[0, :2] @ n)
            for m in marks:
                if m in LEDGES: out, tall, colour = LEDGES[m]; ledge(b, e, f, n, z1 + .3, tall, out, solid(colour or trim))
        if kind == 'front' and low and c - a > 8 and z0 < 1 and luck < .6: ledge(b, t * a + n * (p[0, :2] @ n), t * c + n * (p[0, :2] @ n), n, low + .1, .5, .3, solid(foot), False)
    return b


LEDGES = dict(cornice=(.95, 1.3, None), copper=(1.05, 1.2, '6f8d80'), dark=(.9, 1.1, '4a4039'), small=(.45, .8, None), white=(.9, 1.2, 'c3bfb6'))


# ---------------------------------------------------------------- the ones by name

def edges(h, level, reach=.7):
    """The main roof at a level: its corners, counter-clockwise."""
    g = shapely.union_all([shapely.buffer(q, .05, join_style='mitre') for z, q, _ in h.roofs if abs(z - level) < reach]); return np.array(shapely.geometry.polygon.orient(shapely.simplify(max(shapely.get_parts(g), key=shapely.area), .35)).exterior.coords)[:-1]


def drawn_in(p, d):
    """The outline with each edge moved inward by its own distance."""
    t = np.roll(p, -1, 0) - p; t = t / np.hypot(*t.T)[:, None]; n = np.c_[-t[:, 1], t[:, 0]]; out = []
    for i in range(len(p)):
        j = i - 1; det = t[j, 0] * t[i, 1] - t[j, 1] * t[i, 0]
        if abs(det) < .05: out.append(p[i] + n[i] * d[i]); continue
        a, c = p[i] + n[j] * d[j], p[i] + n[i] * d[i]; w = c - a; out.append(a + t[j] * (w[0] * t[i, 1] - w[1] * t[i, 0]) / det)
    return np.array(out)


def windowed(a, c, low, high, deep, look, stone, gap=3.4):
    """Dormers in rows on a steep roof that rises from the line a-c and leans back by `deep` over its height."""
    l = np.hypot(*(c - a)); t = (c - a) / l; n = np.array([t[1], -t[0]]); k = max(1, round((l - 1) / gap)); out = []; lean = lambda z: (z - low) / high * deep
    for z0 in [low + .6 + 3.7 * r for r in range(1 + (high > 8.5))]:
        z1 = z0 + min(2.4, high * .42); o = lean(z0) - .25; wide = .95 if z0 < low + 2 else .75; top = z1 + .7
        for s in (np.arange(k) + .5) / k * l:
            at = lambda u, o, z: (*(a + t * (s + u) - n * o), z); out += [(stone, [at(-wide, o, z0), at(wide, o, z0), at(wide, o, z1), at(0, o, top), at(-wide, o, z1)]), (solid('2a2f33'), [at(.4 - wide, o - .05, z0 + .4), at(wide - .4, o - .05, z0 + .4), at(wide - .4, o - .05, z1 - .1), at(.4 - wide, o - .05, z1 - .1)]),
                (look, [at(-wide, o, z1), at(0, o, top), at(0, lean(top), top), at(-wide, lean(z1), z1)]), (look, [at(0, o, top), at(wide, o, z1), at(wide, lean(z1), z1), at(0, lean(top), top)]), (stone, [at(-wide, o, z0), at(-wide, o, z1), at(-wide, lean(z1), z1)]), (stone, [at(wide, o, z0), at(wide, lean(z1), z1), at(wide, o, z1)])]
    return out


def hipped(b, p, eaves, rise, deep, look):
    """A roof over a convex outline that rises from every edge until it is `deep` metres in, and is level there."""
    p = np.asarray(p, float)[:, :2]; e = np.roll(p, -1, 0) - p; e = e / np.hypot(*e.T)[:, None]; n = np.c_[-e[:, 1], e[:, 0]]; g = np.c_[n, -(n * p).sum(1)]; far = 200.   # the distance from edge i is g[i] @ (x, y, 1)
    def cut(q, h):
        out = []
        for u, v in zip(q, np.roll(q, -1, 0)):
            d, f = h[:2] @ u + h[2], h[:2] @ v + h[2]
            if d >= -1e-9: out.append(u)
            if d * f < -1e-12: out.append(u + (v - u) * d / (d - f))
        return np.array(out).reshape(-1, 2)
    for i in range(len(p)):
        q = p.copy()
        for h in [g[j] - g[i] for j in range(len(p)) if j != i] + [np.array([*-g[i][:2], deep - g[i][2]])]: q = cut(q, h) if len(q) else q
        if len(q) > 2: put(b, look, np.c_[q, eaves + (q @ g[i][:2] + g[i][2]) / deep * rise])
    q = p.copy()
    for h in g: q = cut(q, h - (0, 0, deep)) if len(q) else q
    if len(q) > 2: put(b, None, np.c_[q, np.full(len(q), eaves + rise)])


def gable(b, x0, x1, y0, y1, eaves, ridge, look, ends, along='y'):
    """A pitched roof over a rectangle in the building's own axes, with its two pointed end walls."""
    f = (lambda x, y, z: (x, y, z)) if along == 'y' else (lambda x, y, z: (y, x, z)); (a, c, d, e) = (x0, x1, y0, y1) if along == 'y' else (y0, y1, x0, x1); m = (a + c) / 2
    for q, l in (([(c, d, eaves), (c, e, eaves), (m, e, ridge), (m, d, ridge)], look), ([(a, e, eaves), (a, d, eaves), (m, d, ridge), (m, e, ridge)], look), ([(a, d, eaves), (c, d, eaves), (m, d, ridge)], ends), ([(c, e, eaves), (a, e, eaves), (m, e, ridge)], ends)): q = [f(*v) for v in q]; b.face(q if along == 'y' else q[::-1], l)


def steep(h, high, deep, look, dormers=None, all_=False, level=None, gap=3.4, back='6b5c4d'):
    """Takes the top storeys of a house and leans them back as a steep roof on its street sides, with dormers if `dormers` names their stone. Returns what to draw after the walls."""
    level = level or h.top; low = level - high; g = shapely.union_all([shapely.buffer(q, .05, join_style='mitre') for z, q, _ in h.roofs if low < z]); g = max(shapely.get_parts(g), key=shapely.area); more = []; whole = shapely.Polygon(shapely.simplify(g, .2).exterior)
    p = np.array(shapely.geometry.polygon.orient(max(shapely.get_parts(shapely.simplify(shapely.buffer(shapely.buffer(g, -1.4, join_style='mitre'), 1.4, join_style='mitre'), .9)), key=shapely.area)).exterior.coords)[:-1]
    lines = [shapely.LineString([w[2] * w[3].min() + w[1] * (w[0][0, :2] @ w[1]), w[2] * w[3].max() + w[1] * (w[0][0, :2] @ w[1])]) for w in h.walls if w[4] == 'front' and w[0][:, 2].max() > low + 2 and w[0][:, 2].min() < low]; front = np.array([all_ or sum(shapely.intersection(shapely.buffer(shapely.LineString([a, c]), 1.6), l).length for l in lines) > .5 * np.hypot(*(c - a)) for a, c in zip(p, np.roll(p, -1, 0))]); q = drawn_in(p, np.where(front, deep, 0.)); new = []
    for w in h.walls:
        z = w[0][:, 2]
        if z.max() <= low or not shapely.dwithin(whole, shapely.Point(w[0][:, :2].mean(0)), .3): new.append(w); continue
        if z.max() > level + 1 and (all_ or np.ptp(z) < 14 and z.min() > low): new.append(w); continue   # what stands on the roof
        if z.min() < low: w[0][:, 2] = np.minimum(z, low); new.append(w)
    h.walls = new; h.roofs = [r for r in h.roofs if r[0] <= low or r[0] > level + 1] + [(level, None, np.c_[q, np.full(len(q), level)])]; o = np.array(shapely.geometry.polygon.orient(whole).exterior.coords)[:-1]; more.append((dormers or look, np.c_[o, np.full(len(o), low + .02)]))
    for i in range(len(p)):
        j = (i + 1) % len(p); a, c, e, f = p[i], p[j], q[j], q[i]; l = np.hypot(*(c - a)); more.append((look if front[i] else solid(back), [(*a, low), (*c, low), (*e, level), (*f, level)]))
        if front[i] and dormers and l > 4: more += windowed(a, c, low, high, deep, look, dormers, gap)
    h.top = low if level == h.top else h.top; return more


def with_roof(title, bin_, tone, roof, high, deep=2.4, foot='lime', rhythm='rich', crown='cornice', dormers='lime', **k):
    """A house of about 1900 under a mansard."""
    h = House(bin_); more = steep(h, high, deep, solid(roof), solid(dormers)); b = house(title, bin_, tone, foot, rhythm, crown, h=h, **k); [put(b, look, p) for look, p in more]; return b


def spire(b, outline, low, high, look, top=.15):
    """A pointed roof on an outline."""
    p = np.asarray(outline)[:, :2]; m = p.mean(0)
    for a, c in zip(p, np.roll(p, -1, 0)): put(b, look, [(*a, low), (*c, low), (*(m + (c - m) * top), high), (*(m + (a - m) * top), high)])


def church(title, bin_, tone, level, roof, pitch, inset, tower=None, tip=None, bay=5.2):
    """Walls of stone with tall windows, a pitched roof on the nave (`level`: its top in the model), and a pointed one from height `tower` to `tip` on what stands highest."""
    h = House(bin_); more = steep(h, pitch, inset, None, None, True, level) if pitch else []; b = Building(title, *h.at, GRID); stone = solid(tone); high = max(z for z, *_ in h.roofs); top = edges(h, high) if tip else None
    for z, _, p in h.roofs:
        if not tip or z < high - .3: put(b, None, p)
    for p, n, t, u, kind in h.walls:
        z0, z1, a, c = p[:, 2].min(), p[:, 2].max(), u.min(), u.max(); z1_ = min(z1, tower) if tip and z1 > high - 1 else z1; look = wall(tone, 'foot', 11., bay=bay, x=(.37, .63), y=(.2, .8), deep=.5, start=5.5 * round(max(0, z0) / 5.5) % 11) if c - a > 3.4 and z1_ - z0 > 7 else stone; b.faces += [(NAMES[l], q) for l, q in pieces(p, n, t, u, [(a, c, z0, z1_, look)])]
    if tip: spire(b, top, tower, tip, solid(roof))
    [put(b, look, p) for look, p in more]; return b


def st_urban():
    """Robert T. Lyons, 1905: a mansard of slate with two rows of dormers, and on the corner of 89th Street a round tower under a dome with a lantern."""
    b = with_roof('The St. Urban (285 Central Park West)', 1031514, 'cream', '53565a', 11., 2.4); h = House(1031514); g = max((q for z, q, _ in h.roofs if z > 55), key=shapely.area); m = np.array(g.centroid.coords[0]); r = np.sqrt(g.area / np.pi); slate, stone = solid('53565a'), solid('lime'); w = np.linspace(0, 2 * np.pi, 13)[:-1]; round_ = lambda k, z: [(m[0] + k * np.cos(q), m[1] + k * np.sin(q), z) for q in w]
    b.faces = [(s, p) for s, p in b.faces if not (p[:, 2].min() > 41.5 and (np.hypot(*(p[:, :2] - m).T) < r + .4).all())]; rings = [(41, r), (50, r), (50.2, r + .5), (50.8, r + .5), (53, r * .97), (55.5, r * .78), (57.4, r * .42), (57.6, r * .3), (60, r * .3), (61.5, .05)]
    for i, ((z, k), (y, l)) in enumerate(zip(rings, rings[1:])):
        for u, v in zip(range(12), [*range(1, 12), 0]): put(b, wall('cream', 'single') if i == 0 else stone if i < 3 or i == 7 else slate, [round_(k, z)[u], round_(k, z)[v], round_(l, y)[v], round_(l, y)[u]])
    return b


def apple_bank():
    """The Central Savings Bank of York & Sawyer, 1928: a palace of rusticated limestone with arched windows two storeys high and a hipped roof of red tiles. Outline from the model, the roof from the laser scan of 2017: eaves at 36 m, a crest at 42 that runs round a sunken court, and at the north end a hall that stands 7 m higher. The arches are by eye."""
    h = House(1030545); b = Building('Apple Bank (Central Savings Bank, 2100 Broadway)', *h.at, GRID); g = shapely.union_all([shapely.buffer(q, .05, join_style='mitre') for z, q, _ in h.roofs if z > 30]); p = np.array(shapely.geometry.polygon.orient(shapely.simplify(max(shapely.get_parts(g), key=shapely.area), .5)).exterior.coords)[:-1]; eaves = 36.
    stone, small, dark = solid('lime'), wall('lime', 'single', 3.6, start=0.), solid('2a2f33')
    for a, c in zip(p, np.roll(p, -1, 0)):
        l = np.hypot(*(c - a)); t = (c - a) / l; n = np.array([t[1], -t[0]]); at = lambda s, o, z: (*(a + t * s + n * o), z)
        put(b, small, [at(0, 0, 0), at(l, 0, 0), at(l, 0, 7.2), at(0, 0, 7.2)]); put(b, stone, [at(0, 0, 7.2), at(l, 0, 7.2), at(l, 0, 26.2), at(0, 0, 26.2)]); put(b, small, [at(0, 0, 26.2), at(l, 0, 26.2), at(l, 0, 34.2), at(0, 0, 34.2)]); put(b, stone, [at(0, 0, 34.2), at(l, 0, 34.2), at(l, 0, eaves), at(0, 0, eaves)])
        if l > 7:
            k = max(1, int((l - 2) // 6.4))
            for s in (np.arange(k) + .5) / k * l: w = np.linspace(0, np.pi, 9); put(b, dark, [at(s - 1.9, .06, 9), at(s + 1.9, .06, 9), *(at(s + 1.9 * np.cos(q), .06, 20.6 + 1.9 * np.sin(q)) for q in w)])
        if l > 3: ledge(b, a, c, n, eaves + .3, 1.6, 1.3, stone)
    hipped(b, p, eaves + .2, 6., 8., None); 
    b.box(3., 19.5, 14., 7.5, 42, 49.5, stone, None); b.box(3., 25.2, 16., 4., 40, 44, stone, None); return b


def lowenstein():
    """Fordham's Lowenstein Center, 1969: upright ribs of pale stone from the plaza to the roof."""
    h = House(1028830); b = Building('Leon Lowenstein Center (113 West 60th Street)', *h.at, GRID); ribs = wall('sand', 'foot', 3.9, '20262a', '6f6a60', bay=1.9, x=(.3, .7), y=(.04, .96), deep=.6, start=6.)
    for z, _, p in h.roofs: put(b, None, p)
    for p, n, t, u, kind in h.walls: b.faces += [(NAMES[l], q) for l, q in pieces(p, n, t, u, [(u.min(), u.max(), 0, 6, solid('5c5a55')), (u.min(), u.max(), 6, 51, ribs), (u.min(), u.max(), 51, 99, solid('sand'))])]
    return b


def blessed_sacrament():
    """A Gothic church of grey stone, 1917: a steep roof from 71st Street to a lower choir and a block behind it. The model has only a box; these heights are the laser scan's. The great window over the door is by eye."""
    h = House(1029777); b = Building('Church of the Blessed Sacrament (152 West 71st Street)', *h.at, GRID); stone, nave, dark = solid('soot'), wall('soot', 'foot', 11., bay=5.2, x=(.37, .63), y=(.2, .8), deep=.5, start=5.5), solid('2a2f33'); y0, y1 = -29.4, 29.4
    for a, c in (((-12, y0), (12, y0)), ((12, y0), (12, y1)), ((12, y1), (-12, y1)), ((-12, y1), (-12, y0))): b.wall(a, c, 0, 27.5, nave)
    gable(b, -12, 12, -10, y1, 27.5, 40.5, None, stone); gable(b, -12, 12, -21, -10, 27.5, 33.5, None, stone); b.box(0, -25.2, 24, 8.4, 27.5, 37, stone, None); [b.box(x, -23.5, 3, 5, 37, 44.5, stone, stone) for x in (-5, 5)]
    for x in (-10.4, 10.4): b.box(x, y1 - 1.2, 3., 2.8, 0, 32, stone, stone); b.loft([(32, rect(x, y1 - 1.2, 2.6, 2.4)), (37, rect(x, y1 - 1.2, .1, .1))], stone)
    w = np.linspace(0, np.pi, 9); b.face([(3.4, y1 + .08, 9), (-3.4, y1 + .08, 9), *((-3.4 * np.cos(q), y1 + .08, 21 + 5 * np.sin(q)) for q in w)], dark); return b


def ansonia():
    """Paul E. M. Duboy, 1904. The model has its steep roofs and the caps of its corner towers; dormers, lanterns and the pale terracotta are by eye."""
    h = House(1030544); slate, stone = solid('5a5f61'), solid('lime'); more = []
    for p in h.slopes:
        low, high = p[:, 2].min(), p[:, 2].max(); q = p[p[:, 2] < low + .3]
        if len(q) < 2 or low > 56: continue
        far = np.hypot(*(q[:, None, :2] - q[None, :, :2]).transpose(2, 0, 1)); i, j = np.unravel_index(far.argmax(), far.shape); a, c = q[i, :2], q[j, :2]; n = np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0); n = n * np.sign(n[2]); o = n[:2] / np.hypot(*n[:2]); a, c = (a, c) if np.cross(np.r_[c - a, 0], np.r_[o, 0])[2] < 0 else (c, a)
        if np.hypot(*(c - a)) > 3.5: more += windowed(a, c, low, high - low, np.hypot(*n[:2]) and (high - low) * n[2] / np.hypot(*n[:2]), slate, stone, 3.6)
    h.top = 53.; b = house('The Ansonia', 1030544, 'cream', 'lime', 'bays', 'cornice', h=h, slope='5a5f61'); [put(b, l, q) for l, q in more]
    for x, y in ((14.8, 27.8), (32., -27.4)):
        w = np.linspace(0, 2 * np.pi, 13)[:-1]; ring_ = lambda r: np.c_[x + r * np.cos(w), y + r * np.sin(w)]; b.loft([(68.4, ring_(2.1)), (69.4, ring_(1.5)), (70, ring_(.6))], slate); b.loft([(70, ring_(.5)), (72, ring_(.5)), (73.4, ring_(.05))], stone)
    return b


def museum():
    """The south and west of the American Museum of Natural History: Cady's castle of pink granite on 77th Street (1890 to 1908), its wings and the halls in its courts. Outlines from the city's list; heights, pitched roofs and pointed towers from
    the laser scan of 2017, on the same level as its northern part (uptown_halls.py). Windows and stone are by eye."""
    b = Building('American Museum of Natural History, 77th Street', -2012.3, 5611.0, GRID); up = 6.; stone, brick, plain = wall('91847a', 'foot', 6.4, bay=3.6, x=(.27, .73), y=(.18, .82), deep=.6, start=1.2), wall('6b5c4d', 'wide', 5.6, start=1.2), solid('91847a'); tiles = solid('6a4f45')
    def block(x0, x1, y0, y1, high, look=brick): b.box((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, 0, high + up, look, None)
    def wing(x0, x1, y0, y1, eaves, ridge, along, look=stone): b.box((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, 0, eaves + up, look, False); gable(b, x0, x1, y0, y1, eaves + up, ridge + up, None, plain, along)
    def pavilion(x0, x1, y0, y1, eaves, ridge): b.box((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, 0, eaves + up, stone, False); deep = min(x1 - x0, y1 - y0) / 2 - .4; q = Building('', 0, 0); hipped(q, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], eaves + up, ridge - eaves, deep, None); [b.face(p, None) for _, p in q.faces]
    def tower(x, y, r, eaves, tip): ring = lambda r, k=14: circle(x, y, r, k); b.loft([(0, ring(r)), (eaves + up - 6, ring(r))], wall('91847a', 'foot', 6.4, bay=2.6, x=(.32, .68), y=(.18, .82), deep=.5, start=1.2)); b.loft([(eaves + up - 6, ring(r + .4)), (eaves + up - 5.2, ring(r + .4))], plain); b.loft([(eaves + up - 5.2, ring(r)), (eaves + up, ring(r))], wall('91847a', 'panes', 5.2, bay=1.6, x=(.2, .8), y=(.1, .85), deep=.6, start=2.4)); b.loft([(eaves + up, ring(r + .7)), (eaves + up + (tip - eaves) * .5, ring(r * .55)), (tip + up, ring(.1))], tiles)
    wing(-142, -84, -27, -5, 29, 33.5, 'x'); wing(-44, 16, -27, -5, 29, 33.5, 'x'); pavilion(-85, -43, -27.4, -5, 32, 41.5); pavilion(14, 34, -30.6, -7, 34, 43); pavilion(-163, -141, -28, -6, 34, 43)   # along 77th Street
    wing(-159.5, -139, -6, 44, 30, 34.5, 'y'); wing(13.5, 34, -7, 42, 30, 34.5, 'y')   # on Columbus Avenue and on Central Park West
    for v in ((39.1, -32.5, 6.4, 38, 49), (-164, -34, 6.2, 38, 47.5), (-83.8, -33, 4.6, 32.8, 38.8), (-40.6, -33, 4.6, 32.8, 38.8)): tower(*v)
    block(-37, 14, -5, 4, 35); block(-34, 13.4, 4, 37, 13); block(-78, -50, -5, 54, 32); block(-50, -37, -5, 37, 24); block(-134, -78, 9, 24, 24); block(-139, -78, -5, 9, 8); block(-130, -100, 24, 43, 29); block(-100, -78, 24, 28, 24); block(-77, -46, 54, 79, 14)
    front = [(-79, 43), (-79, 98), (-123, 98), (-123, 96), (-133, 94), (-137, 89), (-141, 87), (-141, 77), (-139, 75), (-141, 68), (-150, 67), (-152, 61), (-158, 59), (-158, 43)]; pale = solid('b3a598'); b.prism(front, 0, 31, pale, None); glass = solid('2b3338', .25); w = np.linspace(0, 2 * np.pi, 13)[:-1]   # the Gilder Center of 2023: outline from the city's list, five storeys, its cave-like openings by eye
    for (ax, ay), (cx, cy) in zip(front[4:], front[5:]):
        d = np.array([cx - ax, cy - ay]); l = np.hypot(*d); d = d / l; n = np.array([d[1], -d[0]])
        if l > 6: [b.face([(*(np.array([ax, ay]) + d * (l * .5 + l * k * np.cos(q)) + n * .08), z + h * np.sin(q)) for q in w], glass) for z, k, h in ((6, .32, 4.2), (16.5, .4, 4.), (25.5, .3, 3.))]
    b.box(-62.4, -33, 26, 13, 0, 13, plain, plain); b.box(-62.4, -45, 16, 12, 0, 7, plain, plain); w = np.linspace(0, np.pi, 9)   # the porch, with the arch one drove under
    for y, r, top in ((-39.6, 3.6, 7.2), (-51.1, 3.2, 3.2)): b.face([(-62.4 - r, y, .2), (-62.4 + r, y, .2), *((-62.4 + r * np.cos(v), y, top - r + r * np.sin(v) + r * (top > 6) * .4) for v in w)], solid('2a2f33'))
    return b


def named():
    """The street fronts of these are known; what goes with each is said beside it. Shapes are the city's, roofs and spires that the model draws flat are by eye."""
    slate, green, tile = '53565a', '6d8b7f', '6e4a3b'
    return [
        with_roof('The Dorilton (171 West 71st Street)', 1029873, 'red', slate, 10., 2., crown='cornice+band'),   # Janes & Leo, 1902: red brick and limestone under a huge mansard
        house('Hotel Alamac (154 West 71st Street)', 1029778, 'buff', 'lime', 'close', 'band'),
        st_urban(),   # Robert T. Lyons, 1905
        with_roof('The Clarendon (137 Riverside Drive)', 1033929, 'red', green, 9., 2., crown='cornice+band'),   # its copper roof was the ballroom of William Randolph Hearst
        with_roof('The Manhasset, south (301 West 108th Street)', 1057305, 'red', slate, 7.5, 1.6), with_roof('The Manhasset, north (300 West 109th Street)', 1085323, 'red', slate, 7.5, 1.6),
        with_roof('Hotel Marseilles (230 West 103rd Street)', 1056548, 'red', slate, 6.5, 2., crown='cornice'),
        house('Hotel Lucerne (201 West 79th Street)', 1032632, 'wine', '7a5648', 'close', 'cornice+band', trim='84604f'),   # brick and terracotta the colour of plums
        house('Hotel Belleclaire (250 West 77th Street)', 1030866, 'red', 'lime', 'bays', 'copper+band'), house('The Studio Building (44 West 77th Street)', 1028821, 'cream', 'lime', 'panes', 'small'),
        house('Level Club (253 West 73rd Street)', 1030558, 'sand', 'lime', 'close', 'cornice'), house('Pythian Temple (135 West 70th Street)', 1029786, 'sand', 'soot', 'wide', 'small'),
        house('Cliff Dwelling (243 Riverside Drive)', 1057054, 'salmon', 'salmon', 'pairs', 'band', trim='sand'), house('Schwab House (11 Riverside Drive)', 1030994, 'red', 'granite', 'wide', 'none', 2.8),
        house('The Laureate (2150 Broadway)', 1088786, 'lime', 'lime', 'panes', 'small'), house('Calhoun School (433 West End Avenue)', 1033742, 'cream', None, 'panes', 'none', 3.7),
        church('First Church of Christ, Scientist (361 Central Park West)', 1055263, 'b3aea2', 29.5, 'a39f95', 6, 6.5, 38, 56), church("St. Michael's Church (225 West 99th Street)", 1084034, 'sand', 25.5, tile, 6.5, 5, 46, 51.5), church('Church of St. Paul the Apostle (8 Columbus Avenue)', 1076229, 'granite', 43.4, '5f6a68', 13, 9),
        church('Congregation Rodeph Sholom (7 West 83rd Street)', 1031230, 'lime', 34.9, slate, 0, 0), church('Church of St. Paul and St. Andrew (263 West 86th Street)', 1033195, 'buff', 26.3, tile, 8, 6.5, 38, 42.5), church("B'nai Jeshurun (257 West 88th Street)", 1033304, 'sand', 33.2, slate, 0, 0),
        museum(), ansonia(), with_roof('The Langham', 1028670, 'white', slate, 8., 2.2, crown='cornice'), with_roof('The Kenilworth', 1028765, 'red', slate, 7., 2., crown='cornice+band'), with_roof('The Chatsworth', 1030972, 'red', slate, 8., 2., crown='cornice+band'),   # 1907, 1908 and 1904
        apple_bank(), lowenstein(), blessed_sacrament()]


def rows(): return json.load(open(f'{HERE}/upper-west.json'))


def buildings():
    out = []
    for bin_, title, year, tone, foot, rhythm, crown, floor in rows(): out.append(house(title, bin_, tone, foot, rhythm, crown, floor))
    return out + named()
