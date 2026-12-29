"""Real fronts for Lower Manhattan, below 14th Street (round six, job 113).

The buildings themselves are drawn by lower.py, wallst.py, village.py, midrise.py, scanned.py and others, most with one pattern of windows from the sidewalk to the roof.
Here the walls of the best known ones are cut into what one sees on the real front: the base, the shaft, the top floors, bands and cornices between them,
solid corners, windows in pairs and threes, each with its own size of window, as rhythm.ruled() does it for the famous towers. No shape changes, only walls.

build.py calls front(all_, base) as its last step before save(). It works on the finished buildings, so it can be tried on a built icons.json without the city's
model:   python3 tools/icons/fronts_south.py site/data/icons.json OUT.json [NAME ...]      (--measure NAME prints the walls of a building)

fronts_south_rows.py holds the buildings and says for each what is known and from where; whatever is not named there (widths of windows, colours of bands, how deep
windows lie) is by eye or a guess. Colours are true reflectance, as everywhere in tools/icons (see README): where a row gives none, the wall keeps the colour it had.
"""
import os

import numpy as np

import kit
import rhythm
from kit import NAMES, STYLES

FEW = .156   # walls with less window than this stand towards the neighbours (site/js/icons.js): they stay as they are


def hexed(c): return ''.join(f'{int(round(min(max(float(v), 0), 1) ** (1 / 2.2) * 255)):02x}' for v in c)


class S:
    """A pattern of windows for a zone or a column. Whatever is not given comes from the building's own wall.
    wall, glass, sill: a colour as hex, or a number, so many times as light as the wall's own.   n: floors in the zone (else floor=metres)   bays: how many on a wall of `on` metres (else bay=metres)   wide: so many of the wall's own bays
    group=2 or 3 with gap=metres: windows in pairs or threes, a narrow pier between them.   every, thick: a thicker pier every so many bays (kit.style)."""
    def __init__(self, **k): self.k = k


class P:
    """A band without windows: a cornice, a course, a blank corner. Colour as hex, or so many times as light as the wall."""
    def __init__(self, wall=1., night=None, shine=None): self.wall, self.night, self.shine = wall, night, shine


class C:
    """Corners: `edge` metres of one thing at both ends of a wall, another between. Walls under `least` metres are all middle."""
    def __init__(self, edge, ends, middle, least=None): self.edge, self.ends, self.middle, self.least = edge, ends, middle, least or 3 * edge + 4


class U:
    """Units side by side: `first` at both ends (a list of (metres, thing)), `unit` repeated between as often as it fits. Walls too short for one unit take `short`."""
    def __init__(self, first, unit, short=None): self.first, self.unit, self.short = first, unit, short


class Maker:
    """Makes the styles for one building, with its own wall as the start."""
    def __init__(self, b, row, low, high): self.b, self.row, self.low, self.high, self.count = b, row, low, high, 0

    def colour(self, v, own): return v if isinstance(v, str) else hexed(np.asarray(own) * (1. if v is None else v))

    def name(self): self.count += 1; return f'south {self.b.name} {self.count}'

    def plain(self, p):
        r = self.row; name = self.name(); kit.style(name, self.colour(p.wall, r[8:11]), kind='solid', shine=r[11] if p.shine is None else p.shine, night=r[23] if p.night is None else p.night); return name

    def window(self, s, z0, z1):
        r, k = self.row, dict(s.k); wall = self.colour(k.pop('wall', None), r[8:11]); glass = self.colour(k.pop('glass', None), r[16:19]); sill = k.pop('sill', None); sill = self.colour(sill, r[12:15]) if sill is not None else None
        if 'n' in k: k['floor'] = round((z1 - z0) / k.pop('n'), 3)
        if 'wide' in k: k['bay'] = round(r[0] * k.pop('wide'), 3)
        if 'bays' in k: k['bay'] = round(k.pop('on') / k.pop('bays'), 3)
        k.setdefault('bay', r[0]); k.setdefault('floor', r[1]); k.setdefault('x', (r[4], r[5])); k.setdefault('y', (r[6], r[7])); k.setdefault('shine', r[11]); k.setdefault('gloss', r[19]); k.setdefault('vary', r[20]); k.setdefault('deep', r[21]); k.setdefault('night', r[23]); k.setdefault('start', round(z0 % k['floor'], 2)); name = self.name()   # floors counted from the zone's foot; as a rest, so that zones on the same grid of floors share a row
        if 'group' in k:
            n = k.pop('group'); gap = k.pop('gap', .22); x = k.pop('x'); bay = k.pop('bay'); rhythm.grouped(name, bay * n, n, (x[1] - x[0]) * bay, gap, wall, glass=glass, sill=sill, **k)
        else:
            kit.style(name, wall, glass, sill, **k)
            if not STYLES[NAMES[name]][3]: STYLES[NAMES[name]][3] = -1   # as looked up: no pairs by chance, no made-up stone floors, no balconies (site/js/icons.js)
        return name

    def thing(self, t, z0, z1): return t if isinstance(t, str) else self.plain(t) if isinstance(t, P) else self.window(t, z0, z1)

    def columns(self, c, z0, z1):
        if isinstance(c, C): a, m = self.thing(c.ends, z0, z1), self.thing(c.middle, z0, z1); return lambda w: [(c.edge, a), (w - 2 * c.edge, m), (c.edge, a)] if w >= c.least else m
        if isinstance(c, U):
            first, unit, short = [(v, self.thing(t, z0, z1)) for v, t in c.first], [(v, self.thing(t, z0, z1)) for v, t in c.unit], self.thing(c.short, z0, z1) if c.short is not None else None; need = sum(v for v, _ in first) * 2 + sum(v for v, _ in unit)
            return lambda w: rhythm.spread(w, first, unit) if w >= .8 * need else short or unit[len(unit) // 2][1]
        if isinstance(c, list): cols = [(v, self.thing(t, z0, z1)) for v, t in c]; return lambda w: cols if w >= .7 * sum(v for v, _ in cols) else max(cols, key=lambda q: q[0])[1]   # columns written out from left to right, for a front one knows bay by bay
        return self.thing(c, z0, z1)


def upright(p): n = np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0); l = np.linalg.norm(n); return l > .2 and abs(n[2]) < .02 * l, n, l


def walls(b, base, foot=False, party=False):
    """{style: area} of the upright walls with windows that count as the building's fronts. The made-up ground floors (rows of `base`) stay unless `foot`."""
    first, last = (base['first'], base['first'] + len(base['kinds'])) if base else (1e9, 1e9); out = {}
    for s, p in b.faces:
        up, n, l = upright(p); r = STYLES[s]
        if s and up and r[2] != 3 and (foot or not first <= s < last) and (party or first <= s < last or (r[5] - r[4]) * (r[7] - r[6]) >= FEW): out[int(s)] = out.get(int(s), 0) + l / 2
    return out


def refront(b, base, rows, only=None, foot=False, party=False, main=None, rel=False, wall=None):
    """rows: [(up to this height, what), ...] from the ground up, the last one to the top; a height below 0 counts down from the top of the walls. wall: the colour of the wall as hex, where the building's own from before is wrong. rel: heights above 0 count from the foot of these walls (above the made-up ground floor) instead of from the ground. only: (from, to) degrees of the compass in which a wall looks, 0 east, 90 north."""
    sel = walls(b, base, foot, party)
    if not sel: raise ValueError('no walls with windows')
    first, last = (base['first'], base['first'] + len(base['kinds'])) if base else (1e9, 1e9); own = {s: a for s, a in sel.items() if not first <= s < last} or sel; z = np.concatenate([p[:, 2] for s, p in b.faces if s in sel and upright(p)[0]]); low, high = (0. if foot else float(z.min())), float(z.max())
    row = list(STYLES[main if main is not None else max(own, key=own.get)])
    if wall: row[8:11] = kit.rgb(wall)   # the wall's true colour where it was looked up
    m = Maker(b, row, low, high); tops = [(low + t if rel and t < 900 else t) if t > 0 else high + t for t, _ in rows]; assert all(a < c for a, c in zip(tops, tops[1:])), (b.name, tops)
    made = [(t, m.columns(c, z0, min(t, high))) for (t, (_, c)), z0 in zip(zip(tops, rows), [low] + tops[:-1])]
    a0, a1 = only or (0, 360); inside = lambda d: (d - a0) % 360 <= (a1 - a0) % 360 if only else True
    R = b.R; b.R = np.eye(2)
    try: rhythm.ruled(b, lambda deg, name: name is not None and name[:1] == '#' and int(name[1:]) in sel and inside(deg), made)
    finally:
        b.R = R
        if hasattr(b, 'lids'): del b.lids


def front(all_, base=None, rows=None):
    """The last step of build.py. Buildings that are not there, or whose walls don't take the rows, stay as they were, with a line that says so."""
    if rows is None: from fronts_south_rows import ROWS as rows
    held = dict(NAMES); NAMES.clear(); NAMES.update({f'#{i}': i for i in range(len(STYLES))}); start = len(STYLES); by, done = {b.name: b for b in all_}, []
    for name, *more in rows:
        b = by.get(name)
        if b is None: print('fronts_south: no building called', name); continue
        was, n = list(b.faces), len(STYLES)
        try:
            for r in more:
                if isinstance(r, dict): refront(b, base, **r)
            done.append(b)
        except Exception as e: b.faces = was; del STYLES[n:]; [NAMES.pop(k) for k in [k for k, v in NAMES.items() if v >= n]]; print('fronts_south: left as it was:', name, type(e).__name__, str(e)[:200])
    # equal rows become one, unused ones go, and the new rows move in front of the ground floors: only there do windows stand in groups (site/js/city-worker.js)
    used = sorted({int(s) for b in done for s, _ in b.faces if s >= start}); rows_, new = {}, {}
    for s in used: new[s] = rows_.setdefault(tuple(STYLES[s]), len(rows_))
    first = base['first'] if base else start; k = len(rows_); table = STYLES[:first] + [list(r) for r in rows_] + STYLES[first:start]; move = lambda s: s if s < first else s + k if s < start else first + new[int(s)]
    for b in all_: b.faces = [(move(s), p) for s, p in b.faces]
    STYLES[:] = table; NAMES.clear(); NAMES.update(held)
    if base: base['first'] = first + k
    print(f'fronts_south: {len(done)} buildings with their own fronts, {k} rows of wall patterns'); return all_


def measure(b, base=None):
    """Prints the walls of a building: where they look, how wide and high they are, and what they wear."""
    planes = {}
    for s, p in b.faces:
        up, n, l = upright(p)
        if not up or not s: continue
        n = n[:2] / np.hypot(*n[:2]); t = np.array([-n[1], n[0]]); k = (int(round(np.degrees(np.arctan2(n[1], n[0])) / 5) * 5) % 360, int(round(p[0, :2] @ n / 2)), int(s)); q = planes.setdefault(k, [1e9, -1e9, 1e9, -1e9, 0]); u = p[:, :2] @ t; q[0] = min(q[0], u.min()); q[1] = max(q[1], u.max()); q[2] = min(q[2], p[:, 2].min()); q[3] = max(q[3], p[:, 2].max()); q[4] += l / 2
    first = base['first'] if base else 1e9; print(b.name, [b.x, b.y], 'top', round(max(p[:, 2].max() for _, p in b.faces), 1))
    for (deg, off, s), q in sorted(planes.items(), key=lambda v: -v[1][4])[:14]:
        r = STYLES[s]; print(f'  looks {deg:3d}  wide {q[1] - q[0]:5.1f}  z {q[2]:5.1f}-{q[3]:5.1f}  area {q[4]:6.0f}  style {s}{"g" if s >= first else ""} kind {int(r[2])} bay {r[0]} floor {r[1]} x {r[4]}-{r[5]} y {r[6]}-{r[7]} wall {hexed(r[8:11])} sill {hexed(r[12:15])} glass {hexed(r[16:19])} every {r[3]} thick {r[15]}')


class Held:
    """A building as icons.json has it."""
    def __init__(self, name, x, y, faces): self.name, self.x, self.y, self.faces, self.R = name, x, y, faces, np.eye(2)


def read(path):
    import json
    from fold import unfolded
    d = json.load(open(path)); v = unfolded(d); at = 0; out = []
    for name, x, y, top, n in d['list']:
        faces = []
        for _ in range(n): c = int(v[at + 1]); faces.append((int(v[at]), v[at + 2:at + 2 + 3 * c].reshape(-1, 3) / 20.)); at += 2 + 3 * c
        out.append(Held(name, x, y, faces))
    STYLES[:] = [list(r) for r in d['styles']]; return out, d['base']


def main(a):
    if a[0] == '--measure': all_, base = read(a[1]); [measure(b, base) for b in all_ if any(n.lower() in b.name.lower() for n in a[2:])]; return
    all_, base = read(a[0]); from fronts_south_rows import ROWS
    rows = [r for r in ROWS if not a[2:] or any(n.lower() in r[0].lower() for n in a[2:])]; front(all_, base, rows); names = {r[0] for r in rows}; mine = [b for b in all_ if b.name in names]
    if a[2:]: near = float(os.environ.get('NEAR', 350)); all_ = [b for b in all_ if any(np.hypot(b.x - m.x, b.y - m.y) < near for m in mine)]   # with their neighbours, so that the picture is a street; NEAR=1 for the buildings alone
    kit.save(all_, a[1], base=base)


if __name__ == '__main__':
    import sys
    import fronts_south   # the rows import this module by its name: its classes must be the same ones
    fronts_south.main(sys.argv[1:])
