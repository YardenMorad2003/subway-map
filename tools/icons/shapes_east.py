"""Shapes one knows at once, east of Manhattan and in New Jersey (job 148): well-known buildings whose drawn shape was a plain box get the steps, shifts and lower parts that make their outline.

Nothing here is measured. The outlines on the ground and the full heights stay as they were drawn (those are from the cities' records); where a step lies, how deep it is and how high the parts are is from memory
of the building and so a guess, told for each one in TABLE. build.py calls shaped() after single() and before fronts_east.fronted(). `python3 tools/icons/shapes_east.py` prints the list.
"""
import numpy as np
import shapely
from shapely import affinity

from kit import NAMES, STYLES
from fronts_east import S, sliced


def upright(p): n = np.cross(p[1] - p[0], p[2] - p[0]); return abs(n[2]) < .05 * np.linalg.norm(n)


def outline(b, z):
    """The outline of a building at height z, from the walls that pass it."""
    lines = []
    for _, p in b.faces:
        if len(p) > 2 and upright(p) and p[:, 2].min() < z < p[:, 2].max(): q = p[:, :2]; i = int(np.argmax(np.linalg.norm(q - q[0], axis=1))); lines.append(shapely.LineString([np.round(q[0], 1), np.round(q[i], 1)]))
    g = shapely.get_parts(shapely.polygonize(list(shapely.get_parts(shapely.unary_union(lines))))); assert len(g), b.name
    return shapely.orient_polygons(max(g, key=lambda q: q.area))


def wall_of(b, z):
    """The style most of the walls wear at height z; walls on the lot line, with hardly a window, only if the building has no others."""
    area = {}
    for s, p in b.faces:
        if s and upright(p) and p[:, 2].min() < z < p[:, 2].max(): area[s] = area.get(s, 0) + np.ptp(p[:, 2]) * np.linalg.norm(np.ptp(p[:, :2], 0))
    seen = {s: a for s, a in area.items() if STYLES[s][2] != 3 and (STYLES[s][5] - STYLES[s][4]) * (STYLES[s][7] - STYLES[s][6]) > .15}; return max(seen or area, key=area.get)


def rebuilt(b, cut, parts):
    """Everything above `cut` metres goes; parts [(polygon, low, high, style number)] stand there instead, each with its walls and a roof that shows the photo from above."""
    faces = []
    for s, p in b.faces:
        if p[:, 2].max() <= cut + .05: faces.append((s, p))
        elif p[:, 2].min() < cut - .05 and upright(p): faces.append((s, sliced(p, cut)[0]))
    for g, low, high, s in parts:
        if g.is_empty or g.geom_type != 'Polygon' or high <= low: continue
        q = np.array(shapely.orient_polygons(g).exterior.coords[:-1])
        for a, c in zip(q, np.roll(q, -1, 0)): faces.append((s, np.array([(*a, low), (*c, low), (*c, high), (*a, high)])))
        faces.append((0, np.c_[q, np.full(len(q), high)]))
    b.faces = faces


def inset(g, d): return shapely.buffer(g, -d, join_style='mitre')


def stepped(steps, cut=0.):
    """steps [(from, how far in)]: above each height the outline stands that much further in; the last part ends at the top."""
    def make(b):
        top = max(p[:, 2].max() for _, p in b.faces); z0 = steps[0][0]; g = outline(b, z0 + 1); s = wall_of(b, z0 + 1)
        rebuilt(b, cut or z0, [(inset(g, d), z, nxt, s) for (z, d), nxt in zip(steps, [z for z, _ in steps[1:]] + [top])])
    return make


def stacked(n, shift, low=0.):
    """A tower of n boxes one upon the other, each pushed `shift` metres to and fro along the tower's long side."""
    def make(b):
        top = max(p[:, 2].max() for _, p in b.faces); g = outline(b, low + 1); s = wall_of(b, low + 1); r = np.array(g.minimum_rotated_rectangle.exterior.coords); e = max((r[1] - r[0], r[2] - r[1]), key=np.linalg.norm); e = e / np.linalg.norm(e); h = (top - low) / n
        rebuilt(b, low, [(affinity.translate(g, *(e * shift * (i % 2 * 2 - 1) * .5)), low + i * h, low + (i + 1) * h, s) for i in range(n)])
    return make


def eagle(b):
    top = max(p[:, 2].max() for _, p in b.faces); g = outline(b, 5); glass = wall_of(b, 5); brick = NAMES[S('7a5a48', '30373b', bay=6., floor=4.2, n=3, window=1.6, gap=.14, y=(.28, .9), deep=.25)]; r = np.array(g.minimum_rotated_rectangle.exterior.coords); w = min(np.linalg.norm(r[1] - r[0]), np.linalg.norm(r[2] - r[1])); t = inset(g, .1 * w)
    rebuilt(b, 0, [(g, 0, 30, brick), (t, 30, top - 30, glass), (inset(t, .07 * w), top - 30, top - 14, glass), (inset(t, .14 * w), top - 14, top, glass)])


def loews(b):
    g = outline(b, 5); s = wall_of(b, 5); x0, y0, x1, y1 = g.bounds; cut = x0 + .68 * (x1 - x0); front = shapely.intersection(g, shapely.box(cut, y0, x1, y1)); hall = shapely.intersection(g, shapely.box(x0, y0, cut, y1)); c = front.centroid
    rebuilt(b, 0, [(hall, 0, 27, NAMES[S('8f887a', kind='solid')]), (front, 0, 20, s), (shapely.intersection(front, shapely.box(c.x - 5, c.y - 5, c.x + 5, c.y + 5)), 20, 25, s)])


TABLE = {
    'The Brooklyn Tower': ('the six-sided shaft now steps in three times towards the top', 'the heights of the steps (236, 276 and 304 m) and their depth', stepped([(34, 0), (236, 1.8), (276, 3.6), (304, 5.4)], cut=34)),
    'Journal Squared 1': ('three boxes one upon the other, pushed a little to and fro', 'that the push is 3 m and along the long side', stacked(3, 3.)),
    'Journal Squared 2': ('three boxes one upon the other above the lower part, pushed a little to and fro', 'that the push is 3 m and along the long side', stacked(3, 3., low=66)),
    'Journal Squared 3': ('three boxes one upon the other, pushed a little to and fro', 'that the push is 3 m and along the long side', stacked(3, 3.)),
    'Eagle Lofts': ('the old brick factory of eight floors as the foot, a slimmer glass tower on it that steps in twice at the top (before: one glass box as wide as the whole lot)', 'how far the tower stands back (a tenth of the width of the lot), the heights of the steps, the brick tone', eagle),
    'Loew’s Jersey Theatre': ('a lower front house with a raised middle towards the square and the higher plain hall behind it (before: one box)', 'where the front ends, all three heights', loews),
}


def shaped(all_):
    by = {b.name: b for b in all_}; n = 0
    for name, (_, _, make) in TABLE.items():
        if name not in by: print('shapes_east: not found:', name); continue
        make(by[name]); by[name].thrifty = False; n += 1
    print(n, 'shapes repaired east of Manhattan and in New Jersey')


def notes(): return '\n'.join(f'- **{name}**. Now: {now}. Guessed: {guess}.' for name, (now, guess, _) in TABLE.items())


def buildings(): return []


if __name__ == '__main__': print(notes())
