"""Tools for uptown.py and its two neighbours, uptown_halls.py and uptown_bronx.py."""
import base64
import json
import os
import zlib

import numpy as np
import shapely

import kit
from kit import shared, NAMES, Building, Model, bevelled, circle, dressed, merged, modelled, notched, place, plain, rect, sliced, style

GRID, HERE = -29.24, os.path.dirname(os.path.abspath(__file__)); SAME = {}


def real(colour, glass=False, shine=0.):
    """Photographs show walls in the full sun, which makes them paler than they are. This takes a colour read off one to what the wall gives back of the light: red brick .15 to .2, buff brick
    .3 to .35, limestone and concrete .3 to .45, white brick .55; metal and glass panels .2 to .35; panes .03 to .12, because what one sees in them is the sky, which the map adds by itself."""
    v = [(int(colour[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)]; l = .3 * v[0] + .59 * v[1] + .11 * v[2]; knee, slope = (.035, .34) if glass else (.13, .52) if shine >= .15 else (.2, .6)
    k = (knee + (l - knee) * slope) / l if l > knee else 1.
    if not glass and shine < .15: v = [l + (q - l) * (.58 if v[2] < .5 * v[0] else .74) for q in v]   # and they show brick more orange than it is, as does our own film curve
    return ''.join(f'{round(min(q * k, 1.) ** (1 / 2.2) * 255):02x}' for q in v)


def near_by(hex_, steps):
    """The nearest of the colours that walls share (kit.shared), so that the table of styles stays short."""
    return ''.join(f'{round(min(v, 1.) ** (1 / 2.2) * 255):02x}' for v in shared([(int(hex_[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)], steps))


def look(name, **q):
    """A style, or the one that is already in the table with the same numbers. Colours as in photographs, see real()."""
    s = q.get('shine', 0.); n = 18 if q.get('kind') == 'solid' else 26; q = {k: near_by(real(v, k == 'glass', s), n) if k in ('wall', 'sill', 'glass') and v else v for k, v in q.items()}; k = json.dumps(q, sort_keys=True)
    if k not in SAME: SAME[k] = style(name, **{**q, 'x': tuple(q.get('x', (.2, .8))), 'y': tuple(q.get('y', (.25, .95)))})
    return SAME[k]


def solid(colour, shine=0., night=0.): return look('plain ' + colour + str(shine) + str(night), wall=colour, kind='solid', shine=shine, night=night)


def own(b):
    """The corners of its faces, in the building's own axes (they are kept in the map's)."""
    return [np.c_[p[:, :2] @ b.R.T, p[:, 2]] for _, p in b.faces]


def side(b, way, at=.5, z=30., inner=False):
    """Where a wall stands: the outermost one that faces `way` ('n', 's', 'e', 'w' of the building) at the share `at` of its length and height z. Returns the place along the wall and how far out it is."""
    axis, sign = dict(e=(0, 1), w=(0, -1), n=(1, 1), s=(1, -1))[way]; l = []
    for p in own(b):
        if p[:, 2].min() <= z <= p[:, 2].max() and np.ptp(p[:, 2]) > 1: e = np.array([a + (q - a) * (z - a[2]) / (q[2] - a[2]) for a, q in zip(p, np.roll(p, -1, 0)) if (a[2] - z) * (q[2] - z) <= 0 and a[2] != q[2]]); l += [e] if len(e) > 1 else []
    t = np.concatenate([e[:, 1 - axis] for e in l]); u = t.min() + (t.max() - t.min()) * at; out = [np.interp(u, *(lambda o: (e[o, 1 - axis], e[o, axis]))(np.argsort(e[:, 1 - axis]))) for e in l if e[:, 1 - axis].min() - .05 <= u <= e[:, 1 - axis].max() + .05]
    return u, max(out, key=lambda v: v * sign), axis, sign


def bay(b, way, at, wide, deep, low, high, walls, lid=None, cut=0., z=None):
    """Something as tall as many floors that stands out from a wall: a stack of balconies, a glass bay. `cut` slants its sides."""
    u, v, axis, sign = side(b, way, at, z or (low + high) / 2); w = wide / 2; p = [(u - w, v - sign * .5), (u - w, v), (u - w + cut, v + sign * deep), (u + w - cut, v + sign * deep), (u + w, v), (u + w, v - sign * .5)]
    b.prism([q if axis else q[::-1] for q in p], low, high, walls, lid, floor=lid)


def balconies(edge, dark='2b2f31', floor=3., rail=.36, name='balcony'):
    """Stacked balconies from afar: rails or slab edges, and dark gaps between them."""
    return look(name + edge + dark + str(floor), wall=edge, glass=dark, kind='bands', bay=2.4, floor=floor, x=(.0, 1.), y=(rail, .96), gloss=.35, vary=.6, deep=1.1, night=0.)


ROWS = {r['name']: r for r in json.load(open(f'{HERE}/uptown-walls.json'))}


def dull(colour, by=None):
    """Brick and stone look yellower in our evening sun than in the photographs the colours were read from: a little greyer, tan ones the most."""
    v = [int(colour[i:i + 2], 16) for i in (0, 2, 4)]; by = by or (.6 if (v[1] - v[2]) > .5 * (v[0] - v[2]) else .85); m = .35 * v[0] + .5 * v[1] + .15 * v[2]; return ''.join(f'{round(m + (q - m) * by):02x}' for q in v)


def walls(name):
    """The styles of a row of uptown-walls.json, (up to this height, style) from the ground up, and the heights where they change."""
    row = ROWS[name]; own = {k: v for k, v in row.items() if k not in ('bin', 'name', 'base', 'top', 'bal')}; tiers = []

    def make(part, q): return look(name + part, **{k: dull(v) if k in ('wall', 'sill') and q.get('shine', 0) < .15 else v for k, v in q.items()})
    if 'base' in row: q = {**{k: v for k, v in own.items() if k != 'sill'}, **row['base']}; tiers.append((q.pop('to'), make(' base', q)))
    if 'top' in row: q = {**own, **row['top']}; tiers += [(q.pop('from'), make('', own)), (999, make(' top', q))]
    else: tiers.append((999, make('', own)))
    return tiers, [z for z, _ in tiers[:-1]]


def across(outline):
    """The turn of a building, from the longest walls of its outline; within 45 degrees of Manhattan's."""
    p = np.array(outline.exterior.coords); d = np.diff(p, axis=0); a = np.degrees(np.arctan2(d[:, 1], d[:, 0])); l = np.hypot(*d.T); m = np.degrees(np.angle((l * np.exp(4j * np.radians(a))).sum())) / 4
    return GRID + (m - GRID + 45) % 90 - 45


def shoulder(b):
    """Height of the main roof: the highest one that is not just a machine room's (a box of up to 16 m on less than two fifths of the roof below). And whether there is such a box on it."""
    roofs = []
    for p in own(b):
        if np.ptp(p[:, 2]) < .5: q = p[:, :2]; r = np.roll(q, -1, 0); roofs.append((p[:, 2].mean(), abs((q[:, 0] * r[:, 1] - q[:, 1] * r[:, 0]).sum() / 2)))
    if not roofs: return max(p[:, 2].max() for _, p in b.faces), False
    roofs.sort(reverse=True); top, best = roofs[0][0], None
    for z, _ in roofs:
        if top - z > 16: break
        level = sum(q for h, q in roofs if abs(h - z) < 1.3); above = sum(q for h, q in roofs if h > z + 1.3)
        if above and level > 1.5 * above and top - z > 2 and (best is None or level > best[1]): best = z, level
    return (best[0], True) if best else (top, False)


def hung(b, sides, n, wide, deep, rail, kind, low, floor=3.):
    """Stacks of balconies, n on each of the sides ('nesw' of the building), from height `low` to near the top of the wall behind them. Column "bal" of uptown-walls.json."""
    w = balconies(dull(rail), '33383a' if kind != 'glass' else '3a4448', floor, dict(bars=.24, glass=.34).get(kind, .4)); lid = solid(dull(rail)); high = shoulder(b)[0]
    for way in sides:
        i = 1 if way in 'ew' else 0; spans = {}
        for top in (high - 3, high * .85, high * .7, high * .5):   # the span of the walls at that height
            t = [p[:, i] for p in own(b) if p[:, 2].min() <= top - 1 <= p[:, 2].max() and np.ptp(p[:, 2]) > 1]
            if t: t = np.concatenate(t); spans[top] = np.ptp(t)
        for top, size in spans.items():
            if size < .6 * max(spans.values()): continue
            k = max(1, min(n, int(size * .8 / wide)))
            for j in range(k):
                try: bay(b, way, (j + .5) / k, wide, deep, low, top, w, lid, z=top - 1)
                except ValueError: pass   # a gap in the front just there
            break


LIVED_IN = {'The Carlyle', '101 Central Park West', 'Beacon Hotel', '230 Riverside Drive', 'The Park Laurel (15 West 63rd Street)', 'The Oliver Cromwell (12 West 72nd Street)', 'George Washington High School (549 Audubon Avenue)', 'Presbyterian Building (Columbia-Presbyterian)', '733 Park Avenue',
            'The Sherry-Netherland', 'The Pierre', 'The Barbizon', 'The Chatsworth', '55 Central Park West', 'The BankNote (1201 Lafayette Avenue)', 'Trafalgar House, 188 East 70th Street', 'Interchurch Center', 'The Langham', 'The Kenilworth', 'Hotel des Artistes', '241 Central Park West',
            '279 Central Park West', '295 Central Park West', '336 Central Park West', '444 Central Park West', 'Hunter College North Building, 695 Park Avenue', 'New York Hospital, 540 East 68th Street wing', 'Memorial Hospital (MSK), 1275 York Avenue'}   # small tops with windows in them


def tower(name, extra=None, least=.6, simple=None):
    """The city's own shape with the walls of its row; extra(building) adds to it. `simple`: arguments for simpler()."""
    row = ROWS[name]; tiers, cuts = walls(name); faces, g, c = Model.read(row['bin']); turn = GRID
    if 'bal' in row: turn = across(max(shapely.get_parts(g), key=lambda q: q.area))
    b = dressed(name, simpler(faces, turn=turn, **simple) if simple else faces, c, plain(*tiers), turn, cuts=cuts, least=least)
    if 'top' not in row and row['floor'] < 4.5 and name not in LIVED_IN:   # machine rooms have no windows
        z, box_ = shoulder(b); blind = NAMES[solid(dull(row['wall']), row.get('shine', 0.))]
        if box_: b.faces = [(blind if p[:, 2].min() > z - .7 and np.ptp(p[:, 2]) > .5 else s, p) for s, p in b.faces]
    if 'bal' in row: hung(b, *row['bal'], row['floor'])
    if extra: extra(b)
    return b


def simpler(faces, tol=1., small=25., gap=1.6, turn=GRID):
    """The same building with fewer corners: its roofs are sorted into levels at least `gap` m apart, and every level becomes an upright block. For models with hundreds of ledges."""
    a = np.radians(turn); R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]); tops = []; out = []
    for p in faces:
        q = shapely.Polygon(p[:, :2] @ R.T)
        if len(p) > 2 and q.area > .3 and abs(np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0)[2] / 2) > .3: tops.append((p[:, 2].mean(), shapely.make_valid(q)))
    tops.sort(key=lambda t: -t[0]); levels = []
    for z, q in tops:
        if levels and levels[-1][0] - z < gap: l = levels[-1]; l[0] = max(z, (l[0] * l[2] + z * q.area) / (l[2] + q.area)); l[1].append(q); l[2] += q.area
        else: levels.append([z, [q], q.area])
    have, kept = shapely.Polygon(), []
    for z, l, _ in levels:
        g = shapely.union_all([have, *l]).buffer(tol * .6, join_style='mitre').buffer(-tol * 1.2, join_style='mitre').buffer(tol * .6, join_style='mitre'); g = shapely.union_all([shapely.Polygon(c.exterior, [h for h in c.interiors if shapely.Polygon(h).area > small]) for c in shapely.get_parts(shapely.simplify(g, tol)) if c.geom_type == 'Polygon' and c.area > small])
        if g.is_empty or g.area - have.area < small: continue
        have = shapely.union_all([have, g]); kept.append((z, have))
    for i, (z, g) in enumerate(kept):
        low = kept[i + 1][0] if i + 1 < len(kept) else 0.; roof = shapely.difference(g, kept[i - 1][1]) if i else g
        for c in shapely.get_parts(g):
            for r in (c.exterior, *c.interiors): q = np.array(r.coords) @ R; out += [np.array([(*q[k], low), (*q[k + 1], low), (*q[k + 1], z), (*q[k], z)]) for k in range(len(q) - 1)]
        for c in shapely.get_parts(roof):
            if c.geom_type != 'Polygon' or c.area < .3: continue
            for t in ([c] if not c.interiors else shapely.get_parts(shapely.constrained_delaunay_triangles(c))): q = np.array(t.exterior.coords)[:-1] @ R; out.append(np.c_[q, np.full(len(q), z)])
    return out


def ribbed(name, width, narrow, least=.6, simple=None):
    """tower() with another style on walls narrower than `width` m: ribs, rounded ends, piers."""
    tiers, cuts = walls(name); look_ = plain(*tiers); faces, _, c = Model.read(ROWS[name]['bin'])
    return dressed(name, simpler(faces, **simple) if simple else faces, c, lambda z, n, m, lo, hi, a: narrow if abs(n[2]) < .3 and hi - lo > 3 and a / (hi - lo) < width else look_(z, n, m, lo, hi, a), cuts=cuts, least=least)


def lot(bin_, turn=GRID):
    """The outline of a building today in its own axes, and its middle on the map."""
    _, g, c = Model.read(bin_); g = max(shapely.get_parts(g), key=lambda q: q.area); a = np.radians(turn); R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]); return (np.array(shapely.simplify(g, .4).exterior.coords)[:-1] - c) @ R.T, c


def start(name, bin_=None): p, c = lot(bin_ or ROWS[name]['bin']); b = Building(name, *c, GRID); b.lot = p; return b


def stack(b, outline, name=None, tiers=None, low=0., roof=None):
    """Walls of a row on an outline, up to each tier's height."""
    for high, s in tiers: b.prism(outline, low, high, s, roof); low = high


def box(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def crown(b, x0, y0, x1, y1, low, high, wide, look_, every=3., deep=.8):
    """Upright piers all round, open between them."""
    for (ax, ay), (bx, by) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        n = max(1, round(np.hypot(bx - ax, by - ay) / every)); w, d = (wide, deep) if ay == by else (deep, wide)
        for i in range(n): t = i / n; b.box(ax + (bx - ax) * t, ay + (by - ay) * t, w, d, low, high, look_, look_)


def arched(b, x, y, z, w, h, look_, axis=(1, 0), sharp=1., n=9):
    """An opening with a round (sharp 1) or steep (2 and more) top, laid on a wall: middle of its foot, width, height."""
    a = np.linspace(0, np.pi, n); r = w / 2; pts = [(-r, z), (r, z)] + [(r * np.cos(t), z + h - r * sharp + r * sharp * np.sin(t)) for t in a]; b.face([(x + axis[0] * u, y + axis[1] * u, v) for u, v in pts], look_)


def arches(b, p, q, n, z, w, h, look_, sharp=1., out=.06):
    """A row of n such openings along the wall from p to q (left to right, seen from outside)."""
    p, q = np.array(p, float), np.array(q, float); d = (q - p) / np.hypot(*(q - p)); o = np.array([d[1], -d[0]]) * out
    for i in range(n): m = p + (q - p) * (i + .5) / n + o; arched(b, *m, z, w, h, look_, d, sharp)


def city(name, look_, turn=GRID, least=.4, cuts=(), title=None, simple=None):
    """A lower building in the shape of the city's 3-D model, from uptown-model.json. look_ as for kit.modelled()."""
    x, y, data = SHAPES[name]; v = np.frombuffer(zlib.decompress(base64.b64decode(data), -15), '<i2').astype(float); at, faces = 0, []
    while at < len(v): n = int(v[at]); faces.append(v[at + 1:at + 1 + 3 * n].reshape(-1, 3) / 20 + (x, y, 0)); at += 1 + 3 * n
    return dressed(title or name, simpler(faces, turn=turn, **simple) if simple else faces, (x, y), look_, turn, least, cuts)


def column(b, x, y, r, low, high, look_, n=8): b.prism(circle(x, y, r, n, 180 / n), low, high, look_, False)


def colonnade(b, p, q, n, r, low, high, look_, sides=8):
    """n columns from p to q, both ends included."""
    for t in np.linspace(0, 1, n): column(b, p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, r, low, high, look_, sides)


def drop(b, inside):
    """Takes away the faces for which inside(corners) is true."""
    b.faces = [f for f, p in zip(b.faces, own(b)) if not inside(p)]


def dome(b, x, y, r, low, high, look_, n=20, rows=6, top=.05):
    t = np.linspace(0, np.pi / 2 - top, rows); b.loft([(low + (high - low) * np.sin(q), circle(x, y, r * np.cos(q), n)) for q in t], look_, look_)


def ball(b, x, y, z, r, look_, n=20, rows=12): t = np.linspace(-np.pi / 2 + .05, np.pi / 2 - .05, rows + 1); b.loft([(z + r * np.sin(q), circle(x, y, r * np.cos(q), n)) for q in t], look_, look_)


path = f'{HERE}/uptown-model.json'; SHAPES = json.load(open(path)) if os.path.exists(path) else {}
