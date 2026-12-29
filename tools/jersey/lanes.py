"""Paints the lanes of New Jersey's highways that lie on the ground.

usage: python3 tools/jersey/lanes.py WORK      (after tools/streets/lines.py; reads WORK/lines_some.pkl, writes WORK/lines.pkl)

tools/streets/lines.py measures from curb to curb, and where several carriageways lie side by side there is only one wide sheet of asphalt. So here every carriageway is painted
from its own middle line: its lanes as OpenStreetMap has them (three on a highway and one on a ramp where nobody wrote it down), each 3.6 m wide. Worked out, not measured.
"""
import collections, pickle, sys
import numpy as np, shapely, shapely.ops
CELL, LANE, FAST = 2000, 3.6, ('motorway', 'trunk', 'motorway_link', 'trunk_link'); SOLID, DASH, DOUBLE = range(3)


def straight(p, slack=.4, most=88.):
    """A bent line as straight pieces, each at most so far off it."""
    line = shapely.simplify(shapely.LineString(p), slack); c = shapely.get_coordinates(shapely.segmentize(line, most)); return zip(c[:-1], c[1:])


if __name__ == '__main__':
    work = sys.argv[1]; lines = pickle.load(open(f'{work}/lines_some.pkl', 'rb')); segs = [s for s in pickle.load(open(f'{work}/segs.pkl', 'rb')) if not s['up']]; fast = [s for s in segs if s['kind'] in FAST and len(s['m']) > 1]
    ends = collections.Counter(s[e] for s in segs if s['kind'] not in FAST for e in 'ab'); count = collections.Counter(); far = 0.
    for s in fast:   # not into the crossings at the end of a ramp
        g = shapely.LineString(s['m']); s['many'] = s['lanes'] or (1 if 'link' in s['kind'] else 3); a, b = (12. if ends[s[e]] else 0. for e in 'ab'); s['g'] = shapely.ops.substring(g, a, g.length - b) if g.length > a + b + 6 else None
    fast = [s for s in fast if s['g'] is not None and s['g'].length > 4]; half = np.array([s['many'] * LANE / 2 for s in fast]); tree = shapely.STRtree([s['g'] for s in fast]); core = shapely.buffer(np.array([s['g'] for s in fast], object), half - .5, cap_style='flat'); full = shapely.buffer(np.array([s['g'] for s in fast], object), half + .1, cap_style='flat')
    for k, s in enumerate(fast):
        other = [q for q in tree.query(full[k].buffer(12)) if q != k and full[q].intersects(full[k])]; before = [q for q in other if (half[q], s['g'].length and q) > (half[k], k)]   # where two run into each other, the wider one keeps its lines
        cut = shapely.union_all(core[other]) if other else None; under = shapely.union_all(full[before]) if before else None; n = s['many']; w = half[k]
        paint = [(-w, SOLID, .15), (w, SOLID, .15)] + [(-w + t * LANE, DASH, .12) for t in range(1, n)]
        if s['one']: paint[1] = (w, DOUBLE, .15)   # the left edge is yellow
        elif n > 1: paint[1 + n // 2] = (-w + n // 2 * LANE, DOUBLE, .5)
        for off, kind, wide in paint:
            g = shapely.offset_curve(s['g'], off, join_style='mitre', mitre_limit=2.) if off else s['g']; hide = cut if abs(off) == w else under
            if hide is not None: g = shapely.difference(g, hide)
            for part in shapely.get_parts(shapely.line_merge(g) if g.geom_type == 'MultiLineString' else g):
                if part.geom_type != 'LineString' or part.length < 4: continue
                run = 0.
                for u, v in straight(shapely.get_coordinates(part)):
                    m = (u + v) / 2; long = float(np.hypot(*(v - u))); own = lines.get((int(m[0] // CELL), int(m[1] // CELL)))
                    if own is not None and long > .3: own[0].append((kind, *m, float(np.arctan2(*(v - u)[::-1])), long, wide, float(run % 12))); count[kind] += 1; far += long
                    run += long
    pickle.dump(lines, open(f'{work}/lines.pkl', 'wb')); print(len(fast), 'carriageways,', sum(count.values()), 'marks,', round(far / 1000), 'km of lines')
