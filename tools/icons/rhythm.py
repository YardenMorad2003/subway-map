"""Fronts with the rhythm of the real ones. A style repeats one bay from end to end; most well-known towers don't: they have solid corners, windows in groups between thick piers, another middle, other floors at the top.
So a wall is cut into upright strips and level zones here, each with a style of its own. Every strip takes whole bays from edge to edge (icons() in site/js/city-worker.js), so what stands beside each other fits.

ruled(building, which, rows) cuts all walls that wear the style `which` (or a list), or those for which which(outward direction in degrees in the building's own axes, name) says yes.
  rows: [(up to this height in metres, columns), ...] from the ground up; the last one goes to the top
  columns: a style for the whole width, or [(metres, style), ...] from left to right, seen from outside; they are stretched together to the width of the wall. Or a function of the width that gives such a list.
A strip costs two triangles for each zone. Strips under .8 m, and small ones under 2.5 m, are left out from far away (city-worker.js), which would leave holes: so they are not allowed.
"""
import numpy as np
import shapely

import kit
from kit import NAMES


def spread(width, first, unit, last=None):
    """Columns with as many whole units as fit between the two ends."""
    last = first[::-1] if last is None else last; u = sum(w for w, _ in unit); return first + unit * max(1, round((width - sum(w for w, _ in first + last)) / u)) + last


def grouped(name, width, n, window, gap, wall, **more):
    """A style for strips `width` metres wide with one group of two or three windows in each: how wide a window is, and the narrow pier between two of them, in metres. The wide piers stand where strips meet. No more triangles than one even row."""
    bay = width / n; x = .5 * window / bay; assert n in (2, 3) and x < .5 and n * window + (n - 1) * gap < width, name
    return kit.style(name, wall, bay=round(bay, 3), x=(round(.5 - x, 3), round(.5 + x, 3)), every=-1 - n, thick=gap, **more)


def outward(b, p, n):
    """1 or -1: the city's model turns the faces of some buildings over, so the side with the higher roof beside a wall counts as inside."""
    t = np.array([-n[1], n[0]]); u = p[:, :2] @ t
    if not b.lids: return 1
    at = np.array([p[0, :2] + t * (u.min() + a * np.ptp(u) - u[0]) + s * d * n for a in (.2, .5, .8) for d in (.5, 2., 4.) for s in (1, -1)]); over = shapely.contains_xy(np.array([g for _, g in b.lids], object)[:, None], at[None, :, 0], at[None, :, 1])
    high = np.where(over, np.array([r[:, 2].max() for r, _ in b.lids])[:, None], 0).max(0); votes = np.sign(high[1::2] - high[::2]).sum()
    return 1 if votes >= 0 else -1


def beside(q, p):
    """Is this the missing piece of a wall that looks the other way only because the side was guessed wrong? It fills a gap of the wall, or carries on where it ends."""
    t = np.array([-q[0][1], q[0][0]]); flat = lambda w: shapely.make_valid(shapely.Polygon(np.c_[(w[:, :2] - q[1]) @ t, w[:, 2]])); own = flat(p).buffer(.05); return sum(own.intersection(flat(w)).area > .04 * min(np.ptp(p[:, 2]), np.ptp(w[:, 2])) for w in q[2]) > 0


def ruled(b, which, rows, least=6.):
    """See above. Walls in one plane, which the city's model often cuts up, count as one."""
    names = {v: k for k, v in NAMES.items()}; named = set([which] if isinstance(which, str) else which) if not callable(which) else None; out, planes = [], []; b.lids = []
    for s, p in b.faces:
        n = np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0); l = np.linalg.norm(n)
        if l and abs(n[2]) > .3 * l: b.lids.append((p, shapely.make_valid(shapely.Polygon(p[:, :2]))))
    for s, p in sorted(b.faces, key=lambda f: -np.linalg.norm(np.cross(f[1] - f[1][0], np.roll(f[1], -1, 0) - f[1][0]).sum(0))):
        n = np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0); l = np.linalg.norm(n)
        if l < .2 or abs(n[2]) > .02 * l: out.append((s, p)); continue
        n = n[:2] / np.hypot(*n[:2]); n = n * outward(b, p, n); own = b.R @ n
        if not (names.get(s) in named if named is not None else which(np.degrees(np.arctan2(own[1], own[0])) % 360, names.get(s))): out.append((s, p)); continue
        for q in planes:
            if abs(n @ q[0]) > .996 and np.abs((p[:, :2] - q[1]) @ q[0]).max() < .4 and (n @ q[0] > 0 or beside(q, p)): q[2].append(p); break
        else: planes.append((n, p[0, :2], [p], s))
    for n, o, walls, s in planes:
        t = np.array([-n[1], n[0]]); wall = shapely.union_all([shapely.make_valid(shapely.Polygon(np.c_[(p[:, :2] - o) @ t, p[:, 2]])).buffer(.06, join_style='mitre') for p in walls]).buffer(-.06, join_style='mitre')   # t runs to the right for somebody who stands outside
        z = -1.
        for top, columns in rows[:-1] + [(1e4, rows[-1][1])]:
            for part in shapely.get_parts(shapely.intersection(wall, shapely.box(wall.bounds[0], z, wall.bounds[2], top))):   # what hangs together in this zone gets its columns by its own width
                lo, _, hi, _ = part.bounds if part.geom_type == 'Polygon' else (0, 0, 0, 0)
                if part.geom_type != 'Polygon' or part.area < .05: continue
                c = columns(hi - lo) if callable(columns) else columns; c = [(1., c)] if isinstance(c, str) or not callable(columns) and hi - lo < least else c; c = [(1., names[s])] if not isinstance(c[0][1], str) else c; w = np.array([v for v, _ in c], float); edge = lo + np.r_[0, np.cumsum(w)] / w.sum() * (hi - lo); edge[-1] = hi
                for a, e, (_, look) in zip(edge, edge[1:], c):
                    for q in shapely.get_parts(shapely.intersection(part, shapely.box(a, -1, e, 1e4))):
                        if q.geom_type != 'Polygon' or q.area < .05: continue
                        r = np.array(shapely.geometry.polygon.orient(shapely.simplify(q, .02)).exterior.coords)[:-1]; high = np.ptp(r[:, 1])
                        if len(c) > 1 and high > 6 and q.area > .5 * high * (e - a): assert e - a > .8 and (e - a >= 2.5 or q.area >= 16), (b.name, look, round(e - a, 2), round(high, 1))
                        out.append((NAMES[look], np.c_[o + np.outer(r[:, 0], t), r[:, 1]]))
            z = top
    b.faces = out; return b
