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
    if floor in (2.95, 3.3): floor = 2.8 if plan in ('wide', 'estate') else 3.1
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


HIGH = {1089703: 50.3, 1056462: 46.3, 1079453: 38.2, 1085591: 38.2, 1028830: 54.9}   # not in the model: the outline drawn up to the height in the city's list


def upright(ground, high):
    out = []
    for g in shapely.get_parts(ground):
        q = np.array(shapely.simplify(g, .3).exterior.coords)[:-1, :2]; out += [np.array([(*a, 0), (*c, 0), (*c, high), (*a, high)]) for a, c in zip(q, np.roll(q, -1, 0))] + [np.c_[q, np.full(len(q), high)]]
    return out


class House:
    """A building of the city's model taken apart: level roofs, and walls as shapes of (way along, height) with their outward side."""
    def __init__(self, bin_):
        faces, ground, self.at = Model.read(bin_); faces = faces or upright(ground, HIGH[bin_]); self.roofs, self.walls, self.slopes = [], [], []; at = np.array([*self.at, 0]); self.ground = shapely.make_valid(shapely.transform(ground, lambda p: p - self.at))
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


def house(title, bin_, tone, foot='lime', rhythm='ends', crown='none', floor=3.1, glass='1d2226', trim=None, h=None, side=None):
    """One of the many. crown: 'none', 'cornice' (stone), 'copper' (green), 'dark' (painted metal), 'small', 'band' (the top storeys in stone); a plus joins two of them."""
    h = h or House(bin_); b = Building(title, *h.at, GRID); luck = (sum(map(ord, title)) * 7919 % 997) / 997; low = FOOT if foot else 0.; common = side or SIDES.get(tone, ('7a6656', '6b5c4d'))[int(luck * 7) % 2]; trim = trim or ('lime' if foot in (None, 'lime') else foot); marks = crown.split('+')
    start = round(FOOT % floor, 2); upto = lambda z: start + floor * np.floor((z - .85 - start) / floor); brick = solid(tone); cap = solid(trim)
    for z, _, p in h.roofs: put(b, None, p)
    for p in h.slopes: put(b, solid('5a5b5c'), p)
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
        if front[i] and dormers and l > 4:
            t = (c - a) / l; n = np.array([t[1], -t[0]]); k = max(1, round((l - 1) / gap)); lean = lambda z: (z - low) / high * deep
            for z0 in [low + .6 + 3.7 * r for r in range(1 + (high > 8.5))]:
                z1 = z0 + min(2.4, high * .42); o = lean(z0) - .25; wide = .95 if z0 < low + 2 else .75
                for s in (np.arange(k) + .5) / k * l:
                    at = lambda u, o, z: (*(a + t * (s + u) - n * o), z); top = z1 + .7; more += [(dormers, [at(-wide, o, z0), at(wide, o, z0), at(wide, o, z1), at(0, o, top), at(-wide, o, z1)]), (solid('2a2f33'), [at(.4 - wide, o - .05, z0 + .4), at(wide - .4, o - .05, z0 + .4), at(wide - .4, o - .05, z1 - .1), at(.4 - wide, o - .05, z1 - .1)]),
                        (look, [at(-wide, o, z1), at(0, o, top), at(0, lean(top), top), at(-wide, lean(z1), z1)]), (look, [at(0, o, top), at(wide, o, z1), at(wide, lean(z1), z1), at(0, lean(top), top)]), (dormers, [at(-wide, o, z0), at(-wide, o, z1), at(-wide, lean(z1), z1)]), (dormers, [at(wide, o, z0), at(wide, lean(z1), z1), at(wide, o, z1)])]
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
    h = House(bin_); more = steep(h, pitch, inset, solid(roof), None, True, level) if pitch else []; b = Building(title, *h.at, GRID); stone = solid(tone); high = max(z for z, *_ in h.roofs); top = edges(h, high) if tip else None
    for z, _, p in h.roofs:
        if not tip or z < high - .3: put(b, None, p)
    for p, n, t, u, kind in h.walls:
        z0, z1, a, c = p[:, 2].min(), p[:, 2].max(), u.min(), u.max(); z1_ = min(z1, tower) if tip and z1 > high - 1 else z1; look = wall(tone, 'foot', 11., bay=bay, x=(.37, .63), y=(.2, .8), deep=.5, start=5.5 * round(max(0, z0) / 5.5) % 11) if c - a > 3.4 and z1_ - z0 > 7 else stone; b.faces += [(NAMES[l], q) for l, q in pieces(p, n, t, u, [(a, c, z0, z1_, look)])]
    if tip: spire(b, top, tower, tip, solid(roof))
    [put(b, look, p) for look, p in more]; return b


def st_urban():
    """Robert T. Lyons, 1905: a mansard of slate with two rows of dormers, and on the corner of 89th Street a round tower under a dome with a lantern."""
    b = with_roof('The St. Urban (285 Central Park West)', 1031514, 'cream', '53565a', 11., 3.2); h = House(1031514); g = max((q for z, q, _ in h.roofs if z > 55), key=shapely.area); m = np.array(g.centroid.coords[0]); r = np.sqrt(g.area / np.pi); slate, stone = solid('53565a'), solid('lime'); w = np.linspace(0, 2 * np.pi, 13)[:-1]; round_ = lambda k, z: [(m[0] + k * np.cos(q), m[1] + k * np.sin(q), z) for q in w]
    b.faces = [(s, p) for s, p in b.faces if not (p[:, 2].min() > 41.5 and (np.hypot(*(p[:, :2] - m).T) < r + .4).all())]; rings = [(41, r), (50, r), (50.2, r + .5), (50.8, r + .5), (53, r * .97), (55.5, r * .78), (57.4, r * .42), (57.6, r * .3), (60, r * .3), (61.5, .05)]
    for i, ((z, k), (y, l)) in enumerate(zip(rings, rings[1:])):
        for u, v in zip(range(12), [*range(1, 12), 0]): put(b, wall('cream', 'single') if i == 0 else stone if i < 3 or i == 7 else slate, [round_(k, z)[u], round_(k, z)[v], round_(l, y)[v], round_(l, y)[u]])
    return b


def apple_bank():
    """The Central Savings Bank of York & Sawyer, 1928: a palace of rusticated limestone with arched windows two storeys high and a hipped roof of red tiles. Outline from the model; the heights of the arches and of the eaves are by eye."""
    h = House(1030545); b = Building('Apple Bank (Central Savings Bank, 2100 Broadway)', *h.at, GRID); g = shapely.union_all([shapely.buffer(q, .05, join_style='mitre') for z, q, _ in h.roofs if z > 30]); p = np.array(shapely.geometry.polygon.orient(shapely.simplify(max(shapely.get_parts(g), key=shapely.area), .5)).exterior.coords)[:-1]; eaves = 34.
    stone, small, dark, tile = solid('lime'), wall('lime', 'single', 3.6, start=0.), solid('2a2f33'), solid('7d4f3f')
    for a, c in zip(p, np.roll(p, -1, 0)):
        l = np.hypot(*(c - a)); t = (c - a) / l; n = np.array([t[1], -t[0]]); at = lambda s, o, z: (*(a + t * s + n * o), z)
        put(b, small, [at(0, 0, 0), at(l, 0, 0), at(l, 0, 7.2), at(0, 0, 7.2)]); put(b, stone, [at(0, 0, 7.2), at(l, 0, 7.2), at(l, 0, 25.2), at(0, 0, 25.2)]); put(b, small, [at(0, 0, 25.2), at(l, 0, 25.2), at(l, 0, 32.4), at(0, 0, 32.4)]); put(b, stone, [at(0, 0, 32.4), at(l, 0, 32.4), at(l, 0, eaves), at(0, 0, eaves)])
        if l > 7:
            k = max(1, int((l - 2) // 6.4))
            for s in (np.arange(k) + .5) / k * l: w = np.linspace(0, np.pi, 9); put(b, dark, [at(s - 1.9, .06, 9), at(s + 1.9, .06, 9), *(at(s + 1.9 * np.cos(q), .06, 19.6 + 1.9 * np.sin(q)) for q in w)])
        if l > 3: ledge(b, a, c, n, eaves + .3, 1.6, 1.3, stone)
    q = drawn_in(p, np.full(len(p), 6.5)); [put(b, tile, [(*p[i], eaves + .2), (*p[(i + 1) % len(p)], eaves + .2), (*q[(i + 1) % len(p)], 40.5), (*q[i], 40.5)]) for i in range(len(p))]; put(b, None, np.c_[q, np.full(len(q), 40.5)]); return b


def lowenstein():
    """Fordham's Lowenstein Center, 1969: upright ribs of pale stone from the plaza to the roof."""
    h = House(1028830); b = Building('Leon Lowenstein Center (113 West 60th Street)', *h.at, GRID); ribs = wall('sand', 'foot', 3.9, '20262a', '6f6a60', bay=1.9, x=(.3, .7), y=(.04, .96), deep=.6, start=6.)
    for z, _, p in h.roofs: put(b, None, p)
    for p, n, t, u, kind in h.walls: b.faces += [(NAMES[l], q) for l, q in pieces(p, n, t, u, [(u.min(), u.max(), 0, 6, solid('5c5a55')), (u.min(), u.max(), 6, 51, ribs), (u.min(), u.max(), 51, 99, solid('sand'))])]
    return b


def amsterdam_170():
    """170 Amsterdam Avenue by Handel Architects, 2014: slanting columns of pale concrete cross in front of the glass."""
    h = House(1030346); b = Building('170 Amsterdam Avenue', *h.at, GRID); net = style('uws net', 'a5a199', '222a30', '3a4146', bay=6.8, floor=13.6, kind='net', every=3.1, thick=.13, y=(.1, .9), gloss=.95, vary=.5); foot = wall('grey', 'panes', 3.1, start=0.)
    for z, _, p in h.roofs: put(b, None, p)
    for p, n, t, u, kind in h.walls: b.faces += [(NAMES[l], q) for l, q in pieces(p, n, t, u, [(u.min(), u.max(), 0, 99, foot if p[:, 2].min() > h.top - 1.2 else net if kind != 'yard' or np.ptp(u) > 9 else foot)])]
    return b


def blessed_sacrament():
    """A Gothic church of grey stone, 1917, with a steep roof and a slim spire. The model has only a block as high as the spire: eaves and ridge are estimates."""
    h = House(1029777); b = Building('Church of the Blessed Sacrament (152 West 71st Street)', *h.at, GRID); p = np.concatenate([w[0][:, :2] for w in h.walls]) @ b.R.T; (x0, y0), (x1, y1) = p.min(0), p.max(0); m = (x0 + x1) / 2; stone, slate, nave = solid('soot'), solid('565a5e'), wall('soot', 'foot', 11., bay=5.2, x=(.37, .63), y=(.2, .8), deep=.5, start=9.)
    for a, c in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))): b.wall(a, c, 0, 21, nave)
    for y, s in ((y0, 1), (y1, -1)): b.face([(x0, y, 21), (x1, y, 21), (m, y, 33)][::s], stone)
    b.face([(x1, y0, 21), (x1, y1, 21), (m, y1, 33), (m, y0, 33)], slate); b.face([(x0, y1, 21), (x0, y0, 21), (m, y0, 33), (m, y1, 33)], slate); b.box(m, (y0 + y1) / 2, 2.4, 2.4, 30, 36, stone, stone); b.loft([(36, rect(m, (y0 + y1) / 2, 2.4, 2.4)), (45, rect(m, (y0 + y1) / 2, .1, .1))], slate)
    c = 'soot'; [b.box(x, y1 - 1.6, 3., 3.2, 0, 29, stone, stone) for x in (x0 + 1.6, x1 - 1.6)]; w = np.linspace(0, np.pi, 9); b.face([(m + 3.2, y1 + .08, 9), (m - 3.2, y1 + .08, 9), *((m - 3.2 * np.cos(q), y1 + .08, 19 + 5 * np.sin(q)) for q in w)], solid('2a2f33')); return b


def named():
    """The street fronts of these are known; what goes with each is said beside it. Shapes are the city's, roofs and spires that the model draws flat are by eye."""
    slate, green, tile = '53565a', '6d8b7f', '6e4a3b'
    return [
        with_roof('The Dorilton (171 West 71st Street)', 1029873, 'red', slate, 10., 3., crown='cornice+band'),   # Janes & Leo, 1902: red brick and limestone under a huge mansard
        house('Hotel Alamac (154 West 71st Street)', 1029778, 'buff', 'lime', 'close', 'band'),
        st_urban(),   # Robert T. Lyons, 1905
        with_roof('The Clarendon (137 Riverside Drive)', 1033929, 'red', green, 9., 2.6, crown='cornice+band'),   # its copper roof was the ballroom of William Randolph Hearst
        with_roof('The Manhasset, south (301 West 108th Street)', 1057305, 'red', slate, 7.5, 2.4), with_roof('The Manhasset, north (300 West 109th Street)', 1085323, 'red', slate, 7.5, 2.4),
        with_roof('Hotel Marseilles (230 West 103rd Street)', 1056548, 'red', slate, 6.5, 2.4, crown='cornice'),
        house('Hotel Lucerne (201 West 79th Street)', 1032632, 'wine', '7a5648', 'close', 'cornice+band', trim='84604f'),   # brick and terracotta the colour of plums
        house('Hotel Belleclaire (250 West 77th Street)', 1030866, 'red', 'lime', 'bays', 'copper+band'), house('The Studio Building (44 West 77th Street)', 1028821, 'cream', 'lime', 'panes', 'small'),
        house('Level Club (253 West 73rd Street)', 1030558, 'sand', 'lime', 'close', 'cornice'), house('Pythian Temple (135 West 70th Street)', 1029786, 'sand', 'soot', 'wide', 'small'),
        house('Cliff Dwelling (243 Riverside Drive)', 1057054, 'salmon', 'salmon', 'pairs', 'band', trim='sand'), house('Schwab House (11 Riverside Drive)', 1030994, 'red', 'granite', 'wide', 'none', 2.8),
        house('The Laureate (2150 Broadway)', 1088786, 'lime', 'lime', 'panes', 'small'), house('Calhoun School (433 West End Avenue)', 1033742, 'cream', None, 'panes', 'none', 3.7),
        church('First Church of Christ, Scientist (361 Central Park West)', 1055263, 'b3aea2', 29.5, 'b3aea2', 0, 0, 38, 56), church("St. Michael's Church (225 West 99th Street)", 1084034, 'sand', 25.5, tile, 9, 4.5, 41, 51.5), church('Church of St. Paul the Apostle (8 Columbus Avenue)', 1076229, 'granite', 29.2, '5f6a68', 7, 5),
        church('Congregation Rodeph Sholom (7 West 83rd Street)', 1031230, 'lime', 34.9, slate, 0, 0), church('Church of St. Paul and St. Andrew (263 West 86th Street)', 1033195, 'buff', 26.3, tile, 7, 4, 34, 42.5), church("B'nai Jeshurun (257 West 88th Street)", 1033304, 'sand', 33.2, slate, 0, 0),
        apple_bank(), lowenstein(), amsterdam_170(), blessed_sacrament()]


def rows(): return json.load(open(f'{HERE}/upper-west.json'))


def buildings():
    out = []
    for bin_, title, year, tone, foot, rhythm, crown, floor in rows(): out.append(house(title, bin_, tone, foot, rhythm, crown, floor))
    return out + named()
