"""Fronts one recognizes, from 59th Street up (round six, job 115): the best-known apartment houses, halls and hotels of Uptown Manhattan and the Bronx
keep the shape other files gave them and get their own front here: as many windows side by side as the real house has and grouped as there, the real number of floors,
the stone floors at the foot, bands, another top and a cornice, in the colours of the real materials. front(all_) in build.py runs it right after single().

The rows are in fronts_north_rows.py, one for each building, with what is on record and what is a guess. A row:
  (name, {way: bays}, floors, wall, zones, facts, guessed)                 optional at the end: a dict with f (height of a floor, m), glass, trim, win (width of a window, m), tall (windows from, to as a share of the floor)
  name    as the building is called in its own file, or a part of it that only this building has
  way     e, s, w, n: where the wall looks in Manhattan's grid (e is the East River side), or degrees (0 east, 90 north); several letters share one row of bays
  bays    how many windows the widest wall on that side has, or groups from left to right for somebody who stands outside:
          '6' six windows, '2d' two pairs, '1t' a group of three, 'p' a pier without windows, 'q' a strip of quoins (stone at a corner, colour `quoin` in the dict), 'w' one wide window. '3 p 6 p 3' and so on. Narrower walls on that side (towers, setbacks) get bays of the same width.
          One part with a star ('1*', 'w*', 'q 1* q'): the number is not on record; as many as fit, at 3.3 m for a single window (or `bay` in the dict at the end).
  floors  of the main block, from the sidewalk to the main cornice
  wall    a colour of WALLS below, or six hex digits (true reflectance, see the README); None where the source names none: then the colour the building had stays, as the nearest of WALLS
  zones   from the ground up, split by |: 'N colour' = up to floor N in that colour with the windows of the house, '.' is the wall; 'N shop colour', 'N arcade colour' (openings two bays wide over all floors of the zone),
          'N blank colour', 'N keep' (as the other file drew it), 'band colour' (a course of stone at the foot of the next zone), 'cornice colour' (at the top of the zone before). The last zone goes to the top.
No wall gets more than two triangles for each strip and zone, and the styles are shared: bays, floors and colours go in steps (see style()).
"""
import os
import re

import numpy as np

import kit
import rhythm
from kit import NAMES, STYLES

GRID = dict(e=-29.24, n=60.76, w=150.76, s=240.76)
WALLS = dict(red='805d53', dark='6c4f47', brown='7a6452', rose='8f6a5c', orange='91694f', buff='9c927f', tan='a2957e', yellow='a99c7a', cream='b5ad9b', grey='8e8b85', white='c4c1b8', iron='5d5049',
             lime='b0aa9c', sooty='9f998b', granite='918f8b', terra='b9ae98', brownstone='5e4a3d', marble='c2c0ba', copper='5f7a68', slate='4b4e53', black='2c2d2f', bronze='4a4034', glassy='3a444b', concrete='9a968c', pink='a88475', taupe='7d7568')
MADE = {}
REAL = .515   # how much panes differ, and a mark: site/js/icons.js draws rows with exactly this value as windows cut into the wall one by one, however high the floors are (others only under 3.3 m)


def hexed(c): return WALLS.get(c, c)


def step(v, by, low, high): return round(min(max(round(v / by) * by, low), high), 3)


def style(kind, colour, bay, floor, o):
    """A row of the table for this kind of bay; equal ones are made once. Bays go in steps of .4 m and floors of .2 m, so that houses share rows: a strip of up to five bays still shows its true number."""
    win, glass, trim, (y0, y1) = o.get('win', 1.25), o.get('glass', '262b2e'), hexed(o.get('trim', colour)), o.get('tall', (.22, .8)); floor = floor if kind in ('shop', 'arcade') else step(floor, .2, 2.6, 6.2)
    if kind == 'blank': k = ('blank', colour)
    elif kind == 'shop': bay = step(bay, .6, 3.6, 7.2); floor = step(floor, .5, 3.5, 12.); k = (kind, colour, bay, floor)
    elif kind == 'arcade': bay = step(bay, .6, 3.6, 7.2); floor = step(floor, .5, 3.5, 12.); k = (kind, colour, bay, floor)
    else: bay = step(bay, .4, 2.4, 9.2); k = (kind, colour, bay, floor, win, glass, trim, y0, y1)
    if k in MADE: return MADE[k]
    name = 'north ' + ' '.join(map(str, k)); c = hexed(colour)
    if kind == 'blank': kit.style(name, c, kind='solid')
    elif kind == 'shop': kit.style(name, c, '1f2428', '3a3835', bay=bay, floor=floor, x=(.09, .91), y=(.1, .8), deep=.5, gloss=.8, every=-1)
    elif kind == 'arcade': kit.style(name, c, '23282c', trim, bay=bay, floor=floor, x=(.2, .8), y=(.06, .86), deep=.7, gloss=.7, every=-1)
    elif kind == '1': x = min(.5 * win / bay, .4); kit.style(name, c, glass, trim, bay=bay, floor=floor, x=(round(.5 - x, 3), round(.5 + x, 3)), y=(y0, y1), deep=.3, every=-1, vary=REAL)
    elif kind == 'w': x = min(.5 * 1.9 * win / bay, .42); kit.style(name, c, glass, trim, bay=bay, floor=floor, x=(round(.5 - x, 3), round(.5 + x, 3)), y=(y0, y1), deep=.3, every=-1, vary=REAL)
    else: n = 2 if kind == 'd' else 3; w = min(win, (bay - .9) / n - .3); rhythm.grouped(name, bay, n, round(w, 2), .3, c, glass=glass, sill=trim, floor=floor, y=(y0, y1), deep=.3, vary=REAL)
    MADE[k] = name; return name


WIDE = {'1': 1., 'w': 1.3, 'd': 1.6, 't': 2.25, 'p': .5, 'q': .3}


def bays(text, width=0., unit=3.3):
    """'3 p 2d 1t' as a list of bays: (kind, how wide beside a single window). One part may end in *: as many of it as fill the width, at `unit` metres for a single window."""
    out = []; star = None
    for t in str(text).split():
        m = re.fullmatch(r'(\d*)([dtpwq]?)(\*?)', t); n, k = int(m[1] or 1), m[2] or '1'
        if m[3]: star = (len(out), k)
        else: out += [(k, WIDE[k])] * n
    if star: at, k = star; out[at:at] = [(k, WIDE[k])] * max(1, round((width / unit - sum(w for _, w in out)) / WIDE[k]))
    return out


def strips(row, most=5):
    """Bays that stand side by side and are alike become strips of at most five (three groups): [(kind, bays, width)]."""
    out = []
    for k, w in row:
        if out and out[-1][0] == k and k not in 'pq' and out[-1][1] < (most if k in '1w' else 3): out[-1] = (k, out[-1][1] + 1, out[-1][2] + w)
        else: out.append((k, 1, w))
    return out


def widths(b, ways):
    """How wide the widest wall on each side is, in metres: walls in one plane count together."""
    a = np.degrees(np.arctan2(b.R[0][1], b.R[0][0])); found = {}
    for s, p in b.faces:
        n = np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0); l = np.linalg.norm(n)
        if not s or l < 4 or abs(n[2]) > .05 * l or STYLES[s][2] == 3: continue
        m = n[:2] / np.hypot(*n[:2]); d = np.degrees(np.arctan2(m[1], m[0])); t = np.array([-m[1], m[0]]); u = p[:, :2] @ t
        for w in ways:
            for sign in (1, -1):   # some of the city's faces are turned over: the side is found by the wall's place, away from the middle
                if abs((d - w + (0 if sign > 0 else 180) + 180) % 360 - 180) < 20 and sign * (p[:, :2].mean(0) @ m) > 0: k = (w, round(float(p[0, :2] @ m) / 1.5)); lo, hi = found.get(k, (1e9, -1e9)); found[k] = (min(lo, u.min()), max(hi, u.max()))
    return {w: max([hi - lo for (v, _), (lo, hi) in found.items() if v == w], default=0.) for w in ways}


def roof(b):
    """The height of the main roof: the level with the most roof, not counting what lies in the lowest third (yards, wings of one floor)."""
    top = max(p[:, 2].max() for _, p in b.faces); at = {}
    for _, p in b.faces:
        n = np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0) / 2
        if abs(n[2]) > .9 * np.linalg.norm(n) and p[:, 2].mean() > .35 * top: z = round(float(p[:, 2].mean())); at[z] = at.get(z, 0) + abs(n[2])
    return max(at, key=lambda z: at[z] + at.get(z - 1, 0) + at.get(z + 1, 0)) if at else top


def own_colour(b):
    """The colour the building's own file gave its largest windowed wall, as the nearest of the brick and stone colours of WALLS: for rows whose source names no colour."""
    area = {}
    for s, p in b.faces:
        n = np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0)
        if s and STYLES[s][2] != 3 and abs(n[2]) < .05 * np.linalg.norm(n) and p[:, 2].max() > 14: area[s] = area.get(s, 0) + np.linalg.norm(n)
    if not area: return 'buff'
    c = np.array(STYLES[max(area, key=area.get)][8:11]) ** (1 / 2.2); names = ['red', 'dark', 'brown', 'rose', 'orange', 'buff', 'tan', 'yellow', 'cream', 'grey', 'white', 'lime', 'sooty', 'iron', 'taupe', 'pink']
    return min(names, key=lambda k: np.abs(np.array([int(WALLS[k][i:i + 2], 16) / 255 for i in (0, 2, 4)]) - c).sum())


def one(b, sides, floors, wall, zones, o):
    a = float(np.degrees(np.arctan2(b.R[0][1], b.R[0][0]))); ways = {}; wall = wall or own_colour(b)
    for k, v in sides.items():
        for w in ([k] if not isinstance(k, str) else [GRID[c] for c in k]): ways[w] = v
    wide = widths(b, ways); ways = {w: bays(v, wide[w], o.get('bay', 3.3)) if isinstance(v, str) else [('1', 1.)] * v for w, v in ways.items()}; high = roof(b); f = step(o.get('f') or high / floors, .2, 2.6, 6.2); new = 0
    parts = [z.split() for z in zones.split('|')]; rows = []; z = 0.; held = None   # rows: (top, layout, colour)
    for i, p in enumerate(parts):
        if p[0] == 'band': held = hexed(p[1] if len(p) > 1 else 'lime'); continue
        if p[0] == 'cornice':
            top, lay, c = rows[-1]; rows[-1] = (top - .65, lay, c); rows.append((top, 'blank', p[1] if len(p) > 1 else 'lime')); continue
        top = float(p[0]) * f if float(p[0]) < 90 else 1e4; lay = p[1] if p[1] in ('shop', 'arcade', 'blank', 'keep') else 'body'; c = (p[2] if len(p) > 2 else wall) if lay != 'body' else p[1]; c = wall if c == '.' else c
        if held: rows.append((z + .7, 'blank', held)); held = None
        rows.append((top, lay, c)); z = top
    for way, row in ways.items():
        if wide[way] < 5: print('  no wall looks', way, 'on', b.name); continue
        low = [0.] + [r[0] for r in rows[:-1]]; before = len(STYLES); kept = list(b.faces)
        for row in (row, [r for r in row if r[0] not in 'pq'], [('1', 1.)] * max(1, round(wide[way] / o.get('bay', 3.3)))):   # narrow strips of stone are only allowed where they are large enough to be seen (rhythm.py): else the side goes without them
            unit = wide[way] / sum(w for _, w in row)

            def columns(top, lay, c, z0, row=row, unit=unit):
                if lay == 'keep': return lambda w: [(1., None)]
                if lay == 'blank': return style('blank', c, 0, 0, o)
                if lay in ('shop', 'arcade'): return style(lay, c, 2 * unit if unit < 3.4 else unit, min(top, high) - z0, o)

                def cut(w):
                    inner = [r for r in row if r[0] not in 'pq']; most = max(inner, key=lambda r: sum(x == r for x in inner))
                    l = strips(row) if w > .9 * wide[way] else strips([most] * max(1, round(w / unit / most[1]))) if w / unit < 2.6 or len(set(inner)) == 1 else strips((inner * 9)[:max(1, round(w / unit / np.mean([v for _, v in inner])))])
                    if (min(top, high) - z0) * WIDE['q'] * unit < 17: l = strips([r for k, n, v in l for r in [(k, v / n)] * n if k != 'q'])
                    return [(v, style('blank', c, 0, 0, o) if k == 'p' else style('blank', o.get('quoin', 'lime'), 0, 0, o) if k == 'q' else style(k, c, WIDE[k] * unit, f, o)) for k, n, v in l]
                return cut
            try: rhythm.ruled(b, lambda d, name, way=way: name is not None and name[0] == '#' and STYLES[int(name[1:])][2] != 3 and abs((d + a - way + 180) % 360 - 180) < 20, [(top, columns(top, lay, c, z0)) for (top, lay, c), z0 in zip(rows, low)], 2.6); break
            except AssertionError as e: b.faces = list(kept); print('  ', b.name, way, 'plainer:', str(e)[:90])
        new += len(STYLES) - before
    return f, new


def quick(slow):
    """rhythm.outward() with the same answers, some twenty times as fast: all its points are asked of all roofs at once, and a wall asked about again (once for each side of a building) is remembered."""
    import shapely
    seen, lids = {}, {}
    def outward(b, p, n):
        k = (id(b), p.tobytes(), float(n[0]), float(n[1]))   # the roofs of a building stay as they are, whatever is done to its walls
        if k not in seen:
            if id(b.lids) not in lids: lids.clear(); lids[id(b.lids)] = (b.lids, np.array([g for _, g in b.lids], object), np.array([r[:, 2].max() for r, _ in b.lids]))   # the list itself is kept so that its place in memory is not given to another
            _, shapes, tops = lids[id(b.lids)]
            if not len(tops): return 1
            t = np.array([-n[1], n[0]]); u = p[:, :2] @ t; m = np.array([p[0, :2] + t * (u.min() + a * np.ptp(u) - u[0]) + s * d * n for a in (.2, .5, .8) for d in (.5, 2., 4.) for s in (1, -1)])
            high = np.where(shapely.contains_xy(shapes[:, None], m[None, :, 0], m[None, :, 1]), tops[:, None], 0.).max(0).reshape(9, 2); seen[k] = 1 if np.sign(high[:, 1] - high[:, 0]).sum() >= 0 else -1
        return seen[k]
    return outward


def front(all_, only=None):
    from fronts_north_rows import ROWS
    by = {}; first = len(STYLES); slow = rhythm.outward; rhythm.outward = quick(slow) if not os.environ.get('SLOW') else slow
    for b in all_: by.setdefault(b.name, []).append(b)
    for name, sides, floors, wall, zones, *rest in ROWS:
        o = rest[2] if len(rest) > 2 else {}; found = by.get(name) or [b for n, l in by.items() if name in n for b in l]
        if only and not any(q.lower() in name.lower() for q in only): continue
        if len(found) != 1: print('fronts_north:', name, 'fits', len(found), 'buildings', [b.name for b in found][:4]); continue
        b = found[0]; own = {}
        for s, _ in b.faces: own.setdefault(int(s), '#%d' % s)
        back = {v: k for k, v in NAMES.items() if v in own}; NAMES.update({v: k for k, v in own.items()})   # ruled() knows walls by the name of their style: for a while each style of this building is called by its number
        faces = len(b.faces); f, new = one(b, sides, floors, wall, zones, o)
        for v in own.values(): del NAMES[v]
        for s, n in back.items(): NAMES[n] = s
        if getattr(b, 'thrifty', False): b.thrifty = False   # or build.py's thrifty() would give its walls to a house that looks alike
        print(f'  {b.name}: floors of {f} m, {len(b.faces) - faces} faces more')
    rhythm.outward = slow
    print(len(ROWS), 'fronts from 59th Street up,', len(STYLES) - first, 'styles'); assert len(STYLES) - first <= 900
