"""Fronts one recognizes: well-known Manhattan buildings whose shape was right but whose walls wore one even row of windows from end to end.

Each row of FRONTS (fronts_rows.py) says for one building how its street fronts are divided: level zones from the sidewalk up (base, shaft, crown), and in each zone
what stands side by side: solid piers, single windows, windows in pairs and threes, wide show windows. rhythm.ruled() cuts the walls accordingly; no new shapes are made.

build.py calls front(all_) as its last step before saving, when every other step has done its work: the building keeps the shape, roof, parapets, ground floor and
roof machines it had, only the windowed walls on the named sides are cut anew. buildings() draws those of the list that had no drawing at all, in the city's own shape.

What is real and what is not is written in every row: `seen` names the landmark report or photograph and what was read from it (how many windows side by side, how they
are grouped, what the base and the top storeys look like, the material), `guess` what is by eye or made up. Widths of windows and piers, heights of zones and all colours
are by eye everywhere, in true reflectance (see README, "True darkness").

A layout is a string of parts from left to right, seen from the street:
  p1.5      a solid pier 1.5 m wide in the colour of the wall (P1.5: in the colour of the trim)
  1/2.1     one window in a bay of 2.1 m          2/4.6, 3/6.2    two or three windows in a group that takes 4.6 or 6.2 m, with narrow piers between them
  4/7.5 ... more windows between two thick piers  g5.4            one wide pane (show window, glass wall)
  b1.5      a level band of windows from end to end with a post every 1.5 m (the posts have the colour of the trim)
  2/4.6@1.1  the same with windows 1.1 m wide, whatever the zone says
  a part ending in * is repeated as often as fits; *3 means three times. Parts before and after stand once (corner bays). 'solid' is a wall without windows, 'keep' leaves a zone as it was.
A zone is (top in metres, layout, options): top below zero counts down from the roof of the wall's building; options change what the building's row says for this zone:
floor, y (window from/to as shares of the floor), win (width of a window, m), gap (narrow pier in a group, m), wall, sill (what lies between the windows of one strip:
spandrels), glass, deep, shine, gloss, vary, night.
"""
import os
import re

import numpy as np

import kit
from kit import NAMES, STYLES, modelled, plain
from rhythm import ruled

MADE = {}   # rows of the table that this file added, so that equal ones are shared
GRID = np.radians(-29.24)


def own(row):
    """The number that icons.js makes of a pattern to decide, by chance, on a pale stone foot and ledges for old houses (styled(), `own`)."""
    f = np.float32; return float((f(row[8]) * f(917.3) + f(row[9]) * f(573.1) + f(row[10]) * f(331.7) + f(row[0]) * f(7.13) + f(row[4]) * f(31.7)) % f(1.))


def make(wall, sill, glass, bay, floor, kind, x, y, every=-1, thick=0., shine=0., gloss=.7, vary=.5, deep=.3, start=0., night=0.):
    """A row of the table, shared with every wall that asks for the same. Colours go in steps (kit.shared) and sizes are rounded for that."""
    c = lambda h: tuple(kit.shared(kit.rgb(h), 24)); bay, floor, start = round(bay * 8) / 8 if bay > 2.4 else round(bay * 20) / 20, round(floor * 10) / 10, round(start * 4) / 4
    key = (c(wall), c(sill), c(glass), bay, floor, kind, round(x[0], 2), round(x[1], 2), round(y[0], 2), round(y[1], 2), every, round(thick, 2), shine, gloss, vary, round(deep, 1), start, night)
    if key in MADE: return MADE[key]
    name = f'front {len(MADE)}'; kit.style(name, '000000', bay=bay, floor=floor, kind=kind, x=(round(x[0], 3), round(x[1], 3)), y=(round(y[0], 2), round(y[1], 2)), every=every, thick=round(thick, 3), shine=shine, gloss=gloss, vary=vary, deep=round(deep, 1), start=start, night=night)
    r = STYLES[NAMES[name]]; r[8:11], r[12:15], r[16:19] = c(wall), c(sill), c(glass)
    if kind == 'strips' and shine < .3:   # no made-up stone foot under these: the row says where the base ends; a ledge under the top floors stays
        for k in range(80):
            w = own(r)
            if .76 < w < .79 or .93 < w < .99: break
            r[4] = round(r[4] + .0007, 4); r[5] = round(r[5] + .0007, 4)
    MADE[key] = name; return name


def part(token, o, z0):
    """One part of a layout: (width in metres, name of a style)."""
    m = re.fullmatch(r'([pPgb]|\d+/)([\d.]+)', token); assert m, token; what, w = m[1], float(m[2]); look = dict(wall=o['wall'], sill=o['sill'], glass=o['glass'], floor=o['floor'], shine=o['shine'], night=o['night'])
    if what in 'pP': return w, make(o['wall'] if what == 'p' else o['sill'], o['sill'], o['glass'], 1, 1, 'solid', (0, 0), (0, 0), every=0, shine=o['shine'], gloss=0, vary=0, deep=0)
    more = dict(y=o['y'], gloss=o['gloss'], vary=o['vary'], deep=o['deep'], start=z0 % o['floor'])
    if what == 'b': return 6., make(**look, bay=w, kind='bands', x=(.04, .96), **more)
    if what == 'g': e = min(.3 / w, .2); return w, make(**look, bay=w, kind='strips', x=(e, 1 - e), **more)
    n = int(what[:-1]); bay = w / n; win = min(o['win'], bay - .25)
    if n == 1: return w, make(**look, bay=bay, kind='strips', x=(.5 - .5 * win / bay, .5 + .5 * win / bay), **more)
    assert n < 4, token; gap = min(o['gap'], (w - n * win) / n); assert gap > .05, token; return w, make(**look, bay=bay, kind='strips', x=(.5 - .5 * win / bay, .5 + .5 * win / bay), every=-1 - n, thick=gap, **more)


def columns(layout, o, z0, least=.8):
    """What ruled() wants for a zone: a style, or a function of a wall's width that gives its strips."""
    if layout == 'keep': return [(1., None)]   # ruled() leaves the wall's own style there
    if layout == 'solid': return make(o['wall'], o['wall'], o['glass'], 1, 1, 'solid', (0, 0), (0, 0), every=0, shine=o['shine'], gloss=0, vary=0, deep=0)
    first, unit, last, times = [], [], [], None
    for t in layout.split():
        m = re.fullmatch(r'(.+?)\*(\d*)', t)
        if m: unit.append(expand(m[1], o, z0)); times = int(m[2]) if m[2] else times
        else: (last if unit else first).append(expand(t, o, z0))
    first, unit, last = [q for l in first for q in l], [q for l in unit for q in l], [q for l in last for q in l]; fill = unit or first; solid = make(o['wall'], o['wall'], o['glass'], 1, 1, 'solid', (0, 0), (0, 0), every=0, shine=o['shine'], gloss=0, vary=0, deep=0)
    def run(width):
        if width < 2.2: return solid
        ends = sum(w for w, _ in first + last); u = sum(w for w, _ in unit)
        if not unit: l = first if width > .72 * ends else [max(first, key=lambda q: q[0])]
        elif width < ends + .6 * u: l = unit if width > .6 * u else [max(unit, key=lambda q: q[0])]
        else: l = first + unit * (times or max(1, round((width - ends) / u))) + last
        out = []
        for w, s in l:   # neighbours of one kind become one strip
            if out and out[-1][1] == s: out[-1] = (out[-1][0] + w, s)
            else: out.append((w, s))
        k = width / sum(w for w, _ in out); out = [(w, s) for w, s in out if w * k >= least] or [max(out, key=lambda q: q[0])]; return out[0][1] if len(out) == 1 else out
    return run


def expand(token, o, z0):
    """A part as strips: a group of four or more windows between thick piers is windows with half a pier on each side. 1/3.0@1.2: windows 1.2 m wide in this part."""
    if '@' in token: token, win = token.split('@'); o = {**o, 'win': float(win)}
    m = re.fullmatch(r'(\d+)/([\d.]+)', token)
    if m and int(m[1]) >= 4:
        n, w = int(m[1]), float(m[2]); pier = w - n * o['win'] - (n - 1) * o['gap']
        if pier >= 1.6: return [(pier / 2, columns('solid', o, z0)), (w - pier, tight(n, w - pier, o, z0)), (pier / 2, columns('solid', o, z0))]
        return [(w, tight(n, w, o, z0))]
    return [part(token, o, z0)]


def tight(n, w, o, z0):
    """n windows side by side with only the narrow pier between them."""
    bay = w / n; win = min(o['win'], bay - .12); return make(o['wall'], o['sill'], o['glass'], bay, o['floor'], 'strips', (.5 - .5 * win / bay, .5 + .5 * win / bay), o['y'], shine=o['shine'], gloss=o['gloss'], vary=o['vary'], deep=o['deep'], start=z0 % o['floor'], night=o['night'])


def side(n):
    """Which way a wall looks in Manhattan's grid: E towards the East River, N uptown, W, S."""
    a = np.degrees(np.arctan2(n @ (np.sin(-GRID), np.cos(GRID)), n @ (np.cos(GRID), np.sin(GRID)))) % 360; return 'ENWS'[int((a + 45) // 90) % 4]


def dress(b, f, base):
    """Cuts the windowed walls of one building as its row says. Returns how many walls changed. `sparse` in a row: walls with only a few windows, such as those on a lot line, stay as they are."""
    low, high = base['first'], base['first'] + len(base['kinds']); area = {}; top = max(p[:, 2].max() for _, p in b.faces)
    for s, p in b.faces:
        n = np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0); l = np.linalg.norm(n)
        if s and STYLES[s][2] < 2 and l > 1 and abs(n[2]) < .02 * l and not low <= s < high and f'#{s}' in NAMES and not (f.get('sparse') and STYLES[s][5] - STYLES[s][4] < .3): area[s] = area.get(s, 0) + l
    if not area: return 0
    most = max(area.values()); mine = {f'#{s}' for s, a in area.items() if a > f.get('least', .12) * most}; default = dict(wall=f['wall'], sill=f.get('sill', f['wall']), glass=f.get('glass', '20262c'), floor=f.get('floor', 3.6), y=f.get('y', (.22, .82)), win=f.get('win', 1.2), gap=f.get('gap', .4), deep=f.get('deep', .3), shine=f.get('shine', 0.), gloss=f.get('gloss', .7), vary=f.get('vary', .5), night=0.)
    done = 0
    for sides, zones in f['fronts']:
        before = len(b.faces); inv = b.R.T; which = lambda way, name: name in mine and (sides == '*' or side(inv @ (np.cos(np.radians(way)), np.sin(np.radians(way)))) in sides)
        for least in (.8, 2.5):   # a strip under 2.5 m must be 16 square metres large (rhythm.py); where a low piece of wall has smaller ones, the building goes without narrow strips
            rows, z0 = [], 0.
            for z in zones:
                t, layout, o = (*z, {})[:3]; t = top + t if t <= 0 else t; rows.append((t, columns(layout, {**default, **o}, z0, 2.5 if t - z0 < 9.5 else least))); z0 = t
            try: was = [s for s, _ in b.faces]; ruled(b, which, rows, least=0.); break
            except AssertionError:
                if least > 1: raise
        done += [s for s, _ in b.faces] != was
    for sides, least, colour in f.get('over', ()):   # walls without windows above a height, in another colour: crowns, signs, tiled tops
        s = NAMES[make(colour, colour, colour, 1, 1, 'solid', (0, 0), (0, 0), every=0, gloss=0, vary=0, deep=0)]
        for k, (old, p) in enumerate(b.faces):
            n = np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0); l = np.linalg.norm(n)
            if old and l > 4 and abs(n[2]) < .02 * l and p[:, 2].min() >= least - .05 and STYLES[old][2] == 3 and (sides == '*' or side(n[:2] / np.hypot(*n[:2])) in sides): b.faces[k] = (s, p); done += 1
    return done


def front(all_, base, rows=None):
    """build.py's last step. Styles of all other files keep their rows; ours come after them."""
    from fronts_rows import FRONTS
    used = sorted({0} | {int(s) for b in all_ for s, _ in b.faces}); row = {s: i for i, s in enumerate(used)}; first = base['first']   # first the rows that no wall wears any more go, as save() would do it later: the table has a limit, and kit.style() checks it at every new row
    base['kinds'] = ''.join(base['kinds'][s - first] for s in used if first <= s < first + len(base['kinds'])); base['first'] = sum(s < first for s in used); STYLES[:] = [STYLES[s] for s in used]
    for b in all_: b.faces = [(row[int(s)], p) for s, p in b.faces]
    start = len(STYLES); NAMES.clear(); NAMES.update({f'#{i}': i for i in range(start)}); by = {b.name: b for b in all_}; n = 0; faces = sum(len(b.faces) for b in all_)
    for f in rows or FRONTS:
        b = by.get(f['name'])
        if b is None: print('fronts: no building called', f['name']); continue
        if dress(b, f, base): n += 1; b.thrifty = False
        else: print('fronts: nothing to cut on', f['name'])
    first, more = base['first'], len(STYLES) - start; to = lambda s: s if s < first else s + more if s < start else first + s - start   # windows stand in groups only in rows before those of the ground floors (city-worker.js), so ours move there
    STYLES[:] = STYLES[:first] + STYLES[start:] + STYLES[first:start]; base['first'] = first + more; assert len(STYLES) < 16384
    for b in all_: b.faces = [(to(int(s)), p) for s, p in b.faces]
    NAMES.clear(); print(n, 'buildings got their own fronts,', more, 'styles,', sum(len(b.faces) for b in all_) - faces, 'faces more')


def buildings():
    """Those of the list that had no drawing: the city's shape with one plain wall, which front() then cuts like the others."""
    from fronts_rows import FRONTS
    out = []
    for f in FRONTS:
        if 'bin' not in f: continue
        s = kit.style(f"front of {f['name']}", f['wall'], f.get('glass', '20262c'), f.get('sill'), bay=2., floor=f.get('floor', 3.6), deep=.3); out.append(modelled(f['name'], f['bin'], plain(s)))
    return out
