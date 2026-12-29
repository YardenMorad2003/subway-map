"""Job 146: the shape of well-known buildings below 59th Street, repaired where one misses something at once.

build.py's last step but one (`repair()`), on the finished buildings. Each entry of REPAIRS names a building and what is added or exchanged, in Manhattan's street grid: u runs along the streets to the east, v along the avenues to the north, metres from the building's middle, z above the street. No new wall patterns: every new part wears a pattern its building already has.
What is on record and what is from memory stands at each entry; team/buildings/shapes-146.md has the marks of the 100 most seen buildings.
"""
import numpy as np
import shapely

import kit

TURN = -29.24


def _frame():
    a = np.radians(TURN); return np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])


def _normal(p):
    n = np.cross(p[1] - p[0], p[2] - p[0]); l = np.linalg.norm(n); return n / l if l > 1e-9 else np.zeros(3)


def main(b, low=-1e9, high=1e9):
    """The pattern most of the upright walls between two heights wear."""
    area = {}
    for s, p in b.faces:
        n = np.cross(p[1] - p[0], p[2] - p[0])
        if s and abs(n[2]) < .3 * np.linalg.norm(n) and p[:, 2].min() >= low and p[:, 2].max() <= high: area[s] = area.get(s, 0) + np.linalg.norm(n)
    return max(area, key=area.get) if area else 0


def solid(b):
    """A pattern without windows (kind 3 and up) that the building already wears on level faces (parapet tops, ledges); 0, the roof seen from above, if it has none."""
    n = {}
    for s, p in b.faces:
        if s and kit.STYLES[s][2] >= 3 and abs(_normal(p)[2]) > .95: n[s] = n.get(s, 0) + 1
    return max(n, key=n.get) if n else 0


class Part:
    """Draws into a building in the street grid, with kit.Building's own ways (prism, loft, box, beam)."""
    def __init__(self, b): self.b = b; self.t = kit.Building('', b.x, b.y, turn=TURN); self.t.faces = []
    def __enter__(self): return self.t
    def __exit__(self, *a): self.b.faces += self.t.faces


def look(s):
    """A pattern by its row, as kit's drawing ways want it (None for 0, the roof seen from above)."""
    if not s: return None
    kit.NAMES[f'#{s}'] = s; return f'#{s}'


def drop(b, test):
    """Takes faces away: test(style, points in the street grid) says which."""
    R = _frame(); keep = [(s, p) for s, p in b.faces if not test(s, np.c_[p[:, :2] @ R.T, p[:, 2]])]; n = len(b.faces) - len(keep); b.faces = keep; return n


def octagon(u0, u1, v0, v1, c):
    return [(u0 + c, v0), (u1 - c, v0), (u1, v0 + c), (u1, v1 - c), (u1 - c, v1), (u0 + c, v1), (u0, v1 - c), (u0, v0 + c)]


def hearst(b):
    """Hearst Tower: the corners are cut in and out every four storeys ('bird's mouths') between the triangles of the steel grid. From memory; the size of the cut is a guess. The straight walls of the tower go, a faceted shaft comes."""
    s = main(b, 36, 190); u0, u1, v0, v1 = -28.4, 21.7, -18.9, 19.3; low, high = 35.3, 188.1
    drop(b, lambda st, p: st == s and p[:, 2].min() >= low - 2)
    n = 10; rings = [(low + (high - low) * i / n, octagon(u0, u1, v0, v1, 5.2 if i % 2 else .05)) for i in range(n + 1)]
    with Part(b) as t: t.loft(rings, look(s))


def standard_oil(b):
    """26 Broadway: the stepped pyramid with its lantern on top of the tower (landmark report LP-1930 names the pyramid; its size is by eye)."""
    s = main(b, 120, 150); c = (.5, -7.45); z = 146.8
    with Part(b) as t:
        for i, h in enumerate((5.4, 4.4, 3.4, 2.4, 1.5)): t.box(*c, 2 * h, 2 * h, z + i * 2.3, z + (i + 1) * 2.3, look(s), roof=look(solid(b)))
        t.box(*c, 1.6, 1.6, z + 11.5, z + 15.5, look(s), roof=look(solid(b)))


def bankers(b):
    """14 Wall Street: the roof is a pyramid of seven steps, not a smooth one (landmark report LP-1949). Step heights by eye."""
    slope = [s for s, p in b.faces if abs(_normal(p)[2]) > .2 and abs(_normal(p)[2]) < .95 and p[:, 2].max() > 160]
    if not slope: return
    s = slope[0]; drop(b, lambda st, p: st == s and p[:, 2].max() > 160 and p[:, 2].min() < 140)
    c = (6.05, -15.45); z = 138.0; n = 7
    with Part(b) as t:
        for i in range(n): h = 11.4 - (11.4 - 1.8) * i / (n - 1); t.box(*c, 2 * h, 2 * h + .9, z + i * 3.7, z + (i + 1) * 3.7, look(s), roof=look(solid(b)))


def cornice(b, z, out, depth, low=None):
    """A ledge all round the roof outline found at height z: `out` metres out, `depth` metres deep."""
    flats = [shapely.Polygon(p[:, :2]) for s, p in b.faces if abs(_normal(p)[2]) > .95 and abs(p[:, 2].mean() - z) < .4]
    if not flats: return
    g = shapely.union_all([f.buffer(.05) for f in flats if f.is_valid]); g = max(shapely.get_parts(g), key=lambda q: q.area).simplify(.4); o = g.buffer(out, join_style='mitre').simplify(.2); s = main(b); solid_ = solid(b)
    ring = np.array(shapely.orient_polygons(o).exterior.coords[:-1]); top = z + .2; bottom = top - depth
    for a, c in zip(ring, np.roll(ring, -1, 0)): b.faces.append((s, np.array([(*a, bottom), (*c, bottom), (*c, top), (*a, top)])))
    for q in (bottom, top):
        for t in shapely.get_parts(shapely.constrained_delaunay_triangles(shapely.Polygon(ring, [np.array(g.exterior.coords[:-1])]))): b.faces.append((solid_, np.c_[np.array(shapely.orient_polygons(t).exterior.coords[:3])[::1 if q == top else -1], [q] * 3]))


def flatiron(b):
    """Flatiron Building: the heavy cornice that stands out all round the top (landmark report LP-0219). How far it stands out is by eye."""
    cornice(b, 87.2, 1.7, 2.6)


def radio_city(b):
    """Radio City Music Hall: the marquee round the corner of Sixth Avenue and 50th Street and the two upright signs above it, without lettering. From memory; sizes by eye."""
    s = main(b, 0, 30); u0, v0 = -35.5, -30.6
    with Part(b) as t:
        t.prism([(u0 - 3.2, v0 - 3.2), (u0 + 34, v0 - 3.2), (u0 + 34, v0), (u0, v0), (u0, v0 + 40), (u0 - 3.2, v0 + 40)], 5.2, 7.4, look(s), roof=look(solid(b)), floor=look(solid(b)))
        t.box(u0 - 1.6, v0 + 9, 3.0, 1.1, 8.5, 34, look(s), roof=look(solid(b))); t.box(u0 + 9, v0 - 1.6, 1.1, 3.0, 8.5, 34, look(s), roof=look(solid(b)))


REPAIRS = {'Hearst Tower': hearst, '26 Broadway (Standard Oil Building)': standard_oil, '14 Wall Street (Bankers Trust)': bankers, 'Flatiron Building': flatiron, 'Radio City Music Hall': radio_city}


def repair(all_, base=None, only=None):
    by = {b.name: b for b in all_}; n = 0
    for name, f in REPAIRS.items():
        if only and name not in only: continue
        b = by.get(name)
        if b is None: print('shapes_south: no building called', name); continue
        before = len(b.faces); f(b); b.thrifty = False; n += 1; print(f'shapes_south: {name}: {len(b.faces) - before:+d} faces')
    print(f'shapes_south: {n} buildings repaired')
