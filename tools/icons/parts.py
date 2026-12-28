"""Buildings in the shape volunteers drew for OpenStreetMap, part by part, taken from Overture Maps. Each area keeps its own in parts-AREA.json.

`stacked()` turns a pile of overlapping blocks into clean faces: it cuts the pile at every height where something starts or ends, joins what stands there into one outline and keeps only the walls, ledges and undersides one can see.
To add a building:   python3 tools/icons/parts.py add OV.pkl AREA NAME KEY     (KEY is x,y in map metres, a name on the map, or Overture's id; see gather() for OV.pkl)
Then   parted(NAME, look, area=AREA)   gives it with its own walls.
"""
import json
import os
import sys

import numpy as np
import shapely

from kit import Building, sliced

held = lambda area: os.path.join(os.path.dirname(os.path.abspath(__file__)), f'parts-{area}.json')


READ = {}


def ring(r): c = np.array(r.coords)[:-1, :2]; return c[np.hypot(*(c - np.roll(c, 1, 0)).T) > .05]


def tidy(g, eps=.12): return [q for q in shapely.get_parts(shapely.simplify(shapely.buffer(shapely.make_valid(g), 0), eps)) if q.geom_type == 'Polygon' and q.area > .4]


def axis(poly):
    """Middle, long direction, and half length and half width of the smallest rectangle around it."""
    c = np.array(shapely.minimum_rotated_rectangle(poly).exterior.coords)[:4]; u, v = c[1] - c[0], c[2] - c[1]; a, b = np.hypot(*u), np.hypot(*v)
    return (c.mean(0), u / a, a / 2, b / 2) if a >= b else (c.mean(0), v / b, b / 2, a / 2)


def cap(poly, z, high, kind, bearing=None, across=False):
    """The roof of one part from its eaves at z up to `high`, as faces."""
    p, out = ring(poly.exterior), []; m, u, L, W = axis(poly); v = np.array([-u[1], u[0]]); h = high - z
    if across: u, v, L, W = v, u, W, L
    if kind in ('pyramidal', 'hipped', 'dome', 'onion', 'cone', 'mansard'):
        if kind == 'hipped': tops = [(m + u * np.clip((q - m) @ u, W - L, L - W), high) for q in p]
        elif kind == 'mansard': tops = [(m + (q - m) * .78, high) for q in p]
        else: tops = [(m, high)] * len(p)
        rows = [[(q, z) for q in p], tops]
        if kind in ('dome', 'onion'): rows = [[(m + (q - m) * np.cos(t) * (1.12 if kind == 'onion' and .1 < t < 1 else 1), z + h * np.sin(t)) for q in p] for t in np.linspace(0, np.pi / 2, 6)]
        for a, b in zip(rows, rows[1:]):
            for i in range(len(p)): j = (i + 1) % len(p); out.append([(*a[i][0], a[i][1]), (*a[j][0], a[j][1]), (*b[j][0], b[j][1]), (*b[i][0], b[i][1])])
        if kind == 'mansard': out.append([(*q, high) for q, _ in tops])
        return out
    if kind == 'skillion':
        d = np.array([np.sin(np.radians(bearing)), np.cos(np.radians(bearing))]) if bearing is not None else v; s = p @ d; a, b = s.min(), s.max(); rise = [lambda q, a=a, b=b: high - h * (q @ d - a) / (b - a)]; cuts = []
    elif kind == 'round': edges = np.cos(np.linspace(np.pi, 0, 9)) * W; f = lambda t: z + h * np.sqrt(max(1 - (t / W) ** 2, 0)); cuts = edges[1:-1]; rise = [(lambda q, a=a, b=b, y=f(a), w=f(b): y + (w - y) * ((q - m) @ v - a) / (b - a)) for a, b in zip(edges, edges[1:])]
    else: cuts = [0.]; rise = [lambda q: high - h * abs((q - m) @ v) / W] * 2
    far = 4 * L; bands = [-far, *cuts, far]
    for a, b, f in zip(bands, bands[1:], rise):
        strip = shapely.Polygon([m + u * s * far + v * t for s, t in ((-1, a), (1, a), (1, b), (-1, b))]) if len(cuts) else None
        for q in shapely.get_parts(shapely.intersection(poly, strip) if strip is not None else poly):
            if q.geom_type == 'Polygon': c = ring(q.exterior); out.append([(*e, f(e)) for e in c])
    for a, b in zip(p, np.roll(p, -1, 0)):   # the walls below a roof that is not level along them
        ts = sorted({0., 1., *(t for k in cuts if abs((b - a) @ v) > 1e-6 and 0 < (t := (k - (a - m) @ v) / ((b - a) @ v)) < 1)}); q = [a + (b - a) * t for t in ts]; top = [(*e, rise[min(int(np.searchsorted(cuts, (e - m) @ v)), len(rise) - 1)](e)) for e in q]
        if max(t[2] for t in top) > z + .1: out.append([(*a, z), (*b, z), *top[::-1]])
    return out


def stacked(blocks):
    """blocks: (outline, foot, eaves, top, kind of roof, its bearing, across, tag, tag of the roof). Returns [(corners, tag, True for a sloping roof)]."""
    zs = np.unique(np.round([z for b in blocks for z in (b[1], b[2])], 1)); zs = zs[np.r_[True, np.diff(zs) > .15]]; out, open_ = [], {}; near = lambda z: zs[np.abs(zs - z).argmin()]; blocks = [(b[0], near(b[1]), near(b[2]), *b[2:]) for b in blocks]; before = shapely.Polygon()
    def close(k): a, b, low, high, tag = open_.pop(k); out.append(([(*a, low), (*b, low), (*b, high), (*a, high)], tag, False))
    for i in range(len(zs)):
        live = [b for b in blocks if b[1] <= zs[i] < b[2]]; now = shapely.union_all([b[0] for b in live], grid_size=.02) if live else shapely.Polygon(); now = shapely.union_all(tidy(now)) if live else now; high = zs[i + 1] if i + 1 < len(zs) else zs[i]
        sloping = shapely.union_all([b[0] for b in blocks if b[2] == zs[i] and b[4] - b[3] > .1] or [shapely.Polygon()])
        for g, up in ((shapely.difference(shapely.difference(before, now), sloping), True), (shapely.difference(now, before), False)):   # ledges and undersides
            if zs[i] < .2: continue
            for q in tidy(shapely.buffer(shapely.buffer(g, -.12, join_style='mitre'), .12, join_style='mitre')):
                for t in ([q] if not q.interiors else shapely.get_parts(shapely.constrained_delaunay_triangles(q))):
                    c = ring(t.exterior)
                    if len(c) < 3: continue
                    c = c if shapely.LinearRing(c).is_ccw == up else c[::-1]; out.append(([(*e, zs[i]) for e in c], None if up else 'under', False))
        seen = set()
        for q in shapely.get_parts(now):
            if q.geom_type != 'Polygon' or q.is_empty: continue
            for hole, r in enumerate((q.exterior, *q.interiors)):
                c = ring(r)
                if len(c) < 3: continue
                c = c if shapely.LinearRing(c).is_ccw == (not hole) else c[::-1]
                for a, b in zip(c, np.roll(c, -1, 0)):
                    d = b - a; inside = shapely.Point((a + b) / 2 + np.array([-d[1], d[0]]) / np.hypot(*d) * .4); own = [t for t in live if shapely.contains(t[0], inside)]; tag = min(own, key=lambda t: t[0].area)[8] if own else (live[0][8] if live else ''); k = (*np.round(a, 1), *np.round(b, 1), tag); seen.add(k)
                    if k in open_: open_[k][3] = high
                    else: open_[k] = [a, b, zs[i], high, tag]
        for k in [k for k in open_ if k not in seen]: close(k)
        before = now
    for k in list(open_): close(k)
    for b in blocks:
        if b[4] - b[3] > .1: out += [(f, b[9], True) for f in cap(b[0], b[3], b[4], b[5], b[6], b[7])]
    return [(np.array(f, float), t, r) for f, t, r in out if len(f) > 2 and np.ptp(np.array(f)[:, 2]) + np.ptp(np.array(f)[:, 0]) + np.ptp(np.array(f)[:, 1]) > .3]


def blocks_of(name, area):
    if area not in READ: READ[area] = json.load(open(held(area)))
    m = READ[area][name]; out = []
    for low, eaves, top, kind, bearing, across, tag, roof, *rings in m['p']:
        c = [np.cumsum(np.reshape(r, (-1, 2)), 0) / 10 for r in rings]; out.append((shapely.make_valid(shapely.Polygon(c[0], c[1:])), low / 10, eaves / 10, top / 10, kind, bearing, across, tag, roof))
    return out, (m['x'] / 10, m['y'] / 10)


def parted(name, look, area, turn=-29.24, title=None, change=None, least=0., cuts=()):
    """A building from parts-AREA.json. look(z, n, c, low, high, area, tag, roof) as for kit.modelled(), with the colour volunteers noted for the wall ('' if none, 'under' for an underside) and whether it is a sloping roof. change(blocks) may alter the blocks first; walls are cut at the heights in `cuts`."""
    blocks, middle = blocks_of(name, area); blocks = change(blocks) if change else blocks; b = Building(title or name, *middle, turn); inv = b.R.T
    pieces = stacked(blocks)
    for z in cuts: pieces = [(q, t, r) for p, t, r in pieces for q in (sliced(p, z) if p[:, 2].min() < z - .05 and p[:, 2].max() > z + .05 else [p])]
    for p, tag, roof in pieces:
        q = np.c_[p[:, :2] @ inv, p[:, 2]]; r = np.roll(q, -1, 0); n = np.cross(q - q[0], r - q[0]).sum(0) / 2; area = np.linalg.norm(n)
        if area < max(least, .05): continue
        s = look(q[:, 2].mean(), n / area, q.mean(0), q[:, 2].min(), q[:, 2].max(), area, tag, roof)
        if s is not False: b.face(q, s)
    return b


def gather(ov, key):
    """The parts of a building from a pickle of two tables, Overture's `building` and `building_part` for New York, with outlines `g` in map metres. key: x,y in map metres, the building's name or id."""
    B, P = ov
    try: x, y = map(float, key.split(',')); t = shapely.STRtree(B.g.values); i = t.query(shapely.Point(x, y), predicate='within'); r = B.iloc[min(i, key=lambda k: B.g.values[k].area) if len(i) else t.nearest(shapely.Point(x, y))]
    except ValueError: r = B[(B.id == key) | (B.n == key)].iloc[0]
    q = P[P.building_id == r.id]; q = q if len(q) else B[B.id == r.id]; mid = np.round(np.array(shapely.minimum_rotated_rectangle(r.g).centroid.coords[0]), 1); num = lambda v: None if v is None or v != v else float(v); text = lambda v: v.lower() if isinstance(v, str) else ''; rows = []
    for _, s in q.iterrows():
        top = num(s.height) or (num(s.num_floors) or 0) * 3.6 or num(r.height)
        if not top: continue
        low, kind = num(s.min_height) or 0., text(s.roof_shape); rise = (num(s.roof_height) or (0 if kind in ('flat', '') else min(top - low, 4.))) if kind not in ('flat', '') else 0.
        for g in shapely.get_parts(s.g):
            if g.geom_type != 'Polygon': continue
            g = shapely.simplify(g, .1); rings = [np.diff(np.round((np.array(c.coords)[:-1] - mid) * 10).astype(int), axis=0, prepend=0).ravel().tolist() for c in (g.exterior, *g.interiors)]; rows.append([round(low * 10), round((top - rise) * 10), round(top * 10), kind if rise else '', num(s.roof_direction), text(s.get('roof_orientation')) == 'across', text(s.facade_color), text(s.roof_color), *rings])
    return dict(x=round(mid[0] * 10), y=round(mid[1] * 10), p=rows)


if __name__ == '__main__' and sys.argv[1:2] == ['add']:
    import pickle
    _, _, ov, area, name, key = sys.argv; all_ = json.load(open(held(area))) if os.path.exists(held(area)) else {}; all_[name] = gather(pickle.load(open(ov, 'rb')), key); json.dump(all_, open(held(area), 'w'), separators=(',', ':')); print(name, len(all_[name]['p']), 'parts, walls', sorted({p[6] for p in all_[name]['p']}))
