"""The parapets of drawn buildings, with a light coping: the edge that one sees around every flat roof from the air.

usage: python3 tools/icons/parapets.py MODULE ...      after new buildings came into tools/icons/MODULE.py: looks up how high the laser scan of 2017 found their parapets (reads
                                                   $PHOTO_WORK/shapes/cells from tools/shapes/roofs.py) and keeps it in tops-MODULE.json, which belongs in the repository
In a file of buildings:  from parapets import finish;  return finish(list_of_buildings, 'MODULE')      no scan is needed for that

Measured: the height of a parapet, where the scan knows the roof. Made up: 1.1 m elsewhere, the coping, all colours. What stands on the roofs comes from elsewhere (site/js/roof.js).
"""
import importlib
import json
import os
import sys

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon

from kit import NAMES, STYLES, shared, style

HERE = os.path.dirname(os.path.abspath(__file__))


def colour(rgb, by=1.):
    """A plain style in about this colour (linear numbers), one of a few hundred for the whole city."""
    v = [int(np.clip(round(c ** (1 / 2.2) * 255), 0, 255)) for c in shared(np.asarray(rgb) * by, 14)]; return plain(''.join(f'{q:02x}' for q in v))


def plain(hex_, **q):
    name = 'top ' + hex_ + str(q); return name if name in NAMES else style(name, hex_, **{'kind': 'solid', **q})


def flat(p):
    """0 for a wall, 1 for a level face, 2 for a slope."""
    a = np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0) / 2; l = np.linalg.norm(a); return 0 if abs(a[2]) < .02 * l or l < .01 else 1 if abs(a[2]) > .998 * l and np.ptp(p[:, 2]) < .4 else 2


def levels(b, least=45.):
    """The open roofs of a building: [height, their ground as polygons, all that stands higher]."""
    f = [(flat(p), p) for _, p in b.faces]; g = [(k, p[:, 2].min(), p[:, 2].max(), shapely.make_valid(Polygon(p[:, :2]))) for k, p in f if k]; out = []
    top = sorted(((h, s) for k, _, h, s in g if k == 1 and h > 5), key=lambda v: v[0]); steps = []
    for h, s in top:
        if steps and h - steps[-1][0] < .3: steps[-1][1].append(s); steps[-1][0] = max(h, steps[-1][0])
        else: steps.append([h, [s]])
    for h, s in steps:
        high = [q.buffer(.02) for k, _, m, q in g if m > h + .3]; over = shapely.union_all(high) if high else Polygon(); open_ = shapely.union_all(shapely.buffer(np.array(s), .03)).difference(over).buffer(-.3, join_style='mitre').buffer(.28, join_style='mitre')
        parts = [q for q in shapely.get_parts(open_) if q.geom_type == 'Polygon' and q.area > least]
        if parts: out.append((h, parts, over))
    return out


def edges(b):
    """Upright walls as ground lines with their lowest and highest point and style."""
    out = []
    for id_, p in b.faces:
        if flat(p) or np.ptp(p[:, 2]) < .3: continue
        q = p[:, :2]; d = q - q[0]; far = d[(d ** 2).sum(1).argmax()]; l = np.hypot(*far)
        if l < .3: continue
        t = d @ far / l; out.append((q[t.argmin()], q[t.argmax()], p[:, 2].min(), p[:, 2].max(), id_))
    return out


def near(walls, m, tol=.45):
    """Those walls that pass by a place."""
    if not walls: return []
    a, e = (np.array([w[k] for w in walls]) for k in (0, 1)); d = e - a; t = np.clip(((m - a) * d).sum(1) / np.maximum((d ** 2).sum(1), 1e-6), 0, 1); return [walls[k] for k in np.flatnonzero(np.hypot(*(a + d * t[:, None] - m).T) < tol)]


def rims(b, h, part, over, walls, high, thick=.42, fine=.3):
    """A parapet along the outer edges of an open roof, but not where the building goes on upwards."""
    part = part.simplify((fine, .5, .9)[(len(part.exterior.coords) > 16) + (len(part.exterior.coords) > 40)]); add = lambda look, p: b.faces.append((NAMES[look], np.array(p, float))); n = 0
    for ring in [part.exterior, *part.interiors]:
        p = np.array(ring.coords)[:-1]
        if not shapely.is_ccw(ring): p = p[::-1]
        if len(p) < 3 or ring is not part.exterior and Polygon(ring).area < 12: continue
        inner_ = ring is not part.exterior; e = np.roll(p, -1, 0) - p; l = np.hypot(*e.T); e = e / np.maximum(l, 1e-6)[:, None]; inward = np.c_[-e[:, 1], e[:, 0]] * (-1 if inner_ else 1); has, looks = [], []
        for k in range(len(p)):
            m = p[k] + e[k] * l[k] / 2; by = near(walls, m); below = [w for w in by if w[2] < h - 1 and abs(w[3] - h) < .5]
            up = any(w[3] > h + .5 and w[2] < h + 1.5 for w in by) or over.intersects(Point(*(m - inward[k] * .7)).buffer(.35)); has.append(l[k] > .5 and not up); looks.append(max(below, key=lambda w: w[3] - w[2])[4] if below else None)
        for k in range(len(p)):
            if not has[k]: continue
            s = STYLES[looks[k]] if looks[k] is not None else None; rgb = np.array(s[8:11]) if s else np.array([.33, .31, .28]); light = float(rgb @ (.3, .6, .1)); j, i = (k + 1) % len(p), k - 1
            def corner(v, o, mate):   # where the inner edge turns
                if not has[mate]: return p[v] + inward[k] * thick
                m = inward[k] + inward[mate]; q = 1 + inward[k] @ inward[mate]; return p[v] + m * thick / max(q, .5)
            a, c = p[k], p[j]; ia, ic = corner(k, k, i), corner(j, k, j); z = h + high
            wall = colour(rgb, .96); cope = colour(rgb * .4 + np.array([.27, .26, .24])); back = colour(rgb * .35 + .09)
            add(wall, [(*a, h), (*c, h), (*c, z), (*a, z)]); add(cope, [(*a, z), (*c, z), (*ic, z), (*ia, z)]); add(back, [(*ic, h), (*ia, h), (*ia, z), (*ic, z)]); n += 1
    return n


def finish(all_, area, skip=()):
    """Gives all buildings of a list their parapets. `skip`: names, or beginnings of names, that have their own or none."""
    known = json.load(open(f'{HERE}/tops-{area}.json')) if os.path.exists(f'{HERE}/tops-{area}.json') else {}
    for b in all_:
        b.tops = True   # for rims.py, which gives the others theirs
        if skip and b.name.startswith(tuple(skip)): continue
        roofs, open_, walls = known.get(b.name, []), levels(b), edges(b)
        for z, parts, over in open_:
            for g in parts:
                c = g.representative_point(); at = [r for r in roofs if abs(r[2] - z) < 2.6]; r = min(at, key=lambda r: np.hypot(r[0] - b.x - c.x, r[1] - b.y - c.y)) if at else None
                rims(b, z, g, over, walls, float(np.clip(r[3], .35, 1.6)) if r else 1.1)
    return all_


def gather(module):
    """Writes tops-MODULE.json: for each building its level roofs as [x, y, height, height of the parapet], map metres."""
    W = os.environ.get('PHOTO_WORK', '/tmp/w') + '/shapes/cells'; C, out = {}, {}
    def cell(i, j):
        if (i, j) not in C:
            f = f'{W}/{i}_{j}.npz'; C[i, j] = None
            if os.path.exists(f): d = dict(np.load(f)); at = np.r_[0, np.cumsum(d['n'])]; C[i, j] = d, np.array([d['xy'][a:e].mean(0) / 10 + (i * 2000, j * 2000) for a, e in zip(at[:-1], at[1:])]), at
        return C[i, j]
    for b in importlib.import_module(module).buildings():
        g = shapely.make_valid(np.array([Polygon(p[:, :2] + (b.x, b.y)) for _, p in b.faces])); mark = shapely.union_all(g[shapely.area(g) > .5]).buffer(.5); x0, y0, x1, y1 = mark.bounds; roofs = []; shapely.prepare(mark)
        for i in range(int(x0 // 2000), int(x1 // 2000) + 1):
            for j in range(int(y0 // 2000), int(y1 // 2000) + 1):
                if not (c := cell(i, j)): continue
                d, mid, at = c
                for r in np.flatnonzero((mid[:, 0] > x0) & (mid[:, 0] < x1) & (mid[:, 1] > y0) & (mid[:, 1] < y1) & (d['area'] > 40) & (d['kind'] == 0)):
                    v = shapely.make_valid(Polygon(d['xy'][at[r]:at[r + 1]] / 10 + (i * 2000, j * 2000))).representative_point()
                    if mark.contains(v): roofs.append([round(v.x), round(v.y), round(float(d['top'][r]), 1), round(float(d['rim'][r]), 1)])
        if roofs: out[b.name] = roofs
    json.dump(out, open(f'{HERE}/tops-{module}.json', 'w'), separators=(',', ':')); print(module, len(out), 'buildings', os.path.getsize(f'{HERE}/tops-{module}.json') // 1000, 'KB')


if __name__ == '__main__':
    for m in sys.argv[1:]: gather(m)
