"""Fronts one recognizes, east and west of Manhattan (job 114): Brooklyn, Queens, Jersey City, Hoboken and Newark.

The buildings here were drawn before (boroughs.py, brooklyn.py, civic.py, newark.py and others): their shapes stay. This file only gives their walls the real rhythm:
how many windows stand side by side and how they are grouped, piers, the stone floors at the foot, the floors under the roof, cornices and the true colours.
build.py calls fronted() right after all buildings are read.

Every entry says where its front was looked up. "report": a designation report of the city's Landmarks Preservation Commission
(https://s-media.nyc.gov/agencies/lpc/lp/NNNN.pdf), read and its photographs looked at. "photo": a free photograph was looked at. "memory": drawn from what is generally known
about the building, with no photograph at hand that day: take those as a guess. In all of them widths of windows, heights of floors and the exact colours are by eye.
No photograph is kept here or on the map.
"""
import numpy as np

import kit
from kit import NAMES, STYLES
from rhythm import grouped, ruled, spread

MINE = {}
GLASS = '2a2f33'

# What walls send back of the light (see map-true-wall-colors): never the colour of a photo in the sun
LIME, PALE, SOOT, BUFF, TAN, RED, BROWN, DARK, WHITE, GREY, GRANITE, CONCRETE, STONE, BRONZE, COPPER = 'a39c8d', 'b5ae9f', '8f887a', 'a5957a', '9a8468', '8a5a47', '6f5443', '54443a', 'c6c2b6', '8e8b84', '87827c', '938d82', '5e4a3c', '3a3128', '6f9484'


def S(wall, glass=GLASS, sill=None, n=1, window=None, gap=.3, **k):
    """A style by its looks, made once. n = 2 or 3 puts that many windows into each bay (`bay` is then the width of the whole group, `window` that of one of them)."""
    key = repr((wall, glass, sill, n, window, gap, sorted(k.items())))
    if key not in MINE:
        name = f'east {len(MINE)}'; k = {**dict(gloss=.6, vary=.5, deep=.3), **k}
        if n > 1: bay = k.pop('bay'); k.pop('x', 0); grouped(name, bay, n, window or .62 * bay / n, gap, wall, glass=glass, sill=sill, **k)
        else:
            kit.style(name, wall, glass, sill, **k)
            if not STYLES[-1][3]: STYLES[-1][3] = -1   # as looked up: build.py and the page leave these windows alone
        MINE[key] = name
    return MINE[key]


def solid(colour, **k): return S(colour, kind='solid', **k)


def windowed(d, n): return n is not None and STYLES[NAMES[n]][2] != 3


def top_of(b): return max(p[:, 2].max() for _, p in b.faces)


def sliced(p, z):
    """A wall cut level at height z: the part below and the part above."""
    out = []
    for keep in (lambda v: v <= z, lambda v: v >= z):
        q = []
        for a, c in zip(p, np.roll(p, -1, 0)):
            if keep(a[2]): q.append(a)
            if (a[2] - z) * (c[2] - z) < 0: q.append(a + (c - a) * (z - a[2]) / (c[2] - a[2]))
        out.append(np.array(q))
    return out


def capped(b, band, high, of=None, least=4.):
    """A cornice: the top `high` metres of every upright wall with windows (or in one of the styles `of`) in another style. Walls lower than three times that keep their top."""
    out = []; names = {v: k for k, v in NAMES.items()}
    for s, p in b.faces:
        n = np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0); z = p[:, 2]; mine = names.get(s) in of if of else windowed(0, names.get(s))
        if mine and abs(n[2]) < .05 * np.linalg.norm(n) and np.ptp(z) > 3 * high and np.ptp(p[:, 0]) + np.ptp(p[:, 1]) > least and (np.abs(z - z.max()) < .1).sum() > 1: low, up = sliced(p, z.max() - high); out += [(s, low), (NAMES[band], up)]
        else: out.append((s, p))
    b.faces = out; return b


def ends(corner, look, unit=None):
    """Columns for ruled(): plain corners `corner` metres wide in another style beside the windows; narrow walls stay as they are."""
    return lambda w: [(corner[0], corner[1]), (w - 2 * corner[0], look), (corner[0], corner[1])] if w > 4 * corner[0] + 6 else look


def now(b):
    """The row of the windows a building wears on most of its walls, as it was drawn before: its bays and floors are kept where an entry gives none (floors mostly come from the storeys in the tax records)."""
    area = {}
    for s, p in b.faces:
        n = np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0); l = np.linalg.norm(n)
        if s and STYLES[s][2] != 3 and l and abs(n[2]) < .3 * l: area[s] = area.get(s, 0) + l
    r = STYLES[max(area, key=area.get)] if area else [3., 3.6]; return (r[0] if 1.2 <= r[0] <= 9 else 3.), (r[1] if 2.6 <= r[1] <= 5.2 else 3.6)


def masonry(wall, bay=None, floor=None, n=1, win=None, gap=.3, x=(.27, .73), y=(.24, .8), sill=None, glass=GLASS, deep=.3, base=None, top=None, cap=None, corner=None, **k):
    """A front of brick or stone. base: (height, colour[, changes]) wide openings between piers at the foot; top: (height, colour[, changes]) the floors under the roof; cap: (colour, height) a cornice on every wall;
    corner: (width, colour) plain ends of each wall. bay and floor stay as the building was drawn if not given (two panes of a former ribbon of windows make one bay, or the windows would be slits)."""
    def make(b):
        bay0, floor0 = now(b); w, f = bay or bay0 * (n if n > 1 and not bay else 1), floor or floor0; w *= 2 if not bay and n == 1 and w * (x[1] - x[0]) < 1 and y[1] - y[0] < .6 else 1; shaft = S(wall, glass, sill, n=n, window=win, gap=gap, bay=round(w, 2), floor=round(f, 2), x=x, y=y, deep=deep, **k); rows = []; high = top_of(b)
        if base: h = base[0] or 2 * f; q = max(1, round(h / 5.2)); rows.append((h, S(base[1], **{**dict(glass='23272a', bay=round(w * (2 if n == 1 and w < 4 else 1), 2), floor=round(h / q, 2), x=(.14, .86), y=(.07, .88), deep=.6), **(base[2] if len(base) > 2 else {})})))
        rows.append((high - top[0] if top else 999, ends((corner[0], solid(corner[1])), shaft) if corner else shaft))
        if top: rows.append((999, S(top[1] or wall, **{**dict(glass=glass, sill=sill, bay=round(w / (n if n > 1 else 1), 2), floor=round(f, 2), x=(.25, .75), y=(.16, .86), deep=deep + .15), **(top[2] if len(top) > 2 else {})})))
        front(b, rows, cap=cap)
    return make


def curtain(glass, frame, bay=1.5, floor=None, x=(.04, .96), y=(.28, .98), spandrel=None, kind='strips', shine=.3, gloss=.9, base=None, top=None, cap=None, **k):
    """A wall of glass: `frame` is what stands between the panes (mullions or, with kind 'bands', the level strips), `spandrel` what lies between the windows of two floors."""
    def make(b):
        f = floor or now(b)[1]; shaft = S(frame, glass, spandrel, bay=bay, floor=round(f, 2), x=x, y=y, kind=kind, shine=shine, gloss=gloss, **{**dict(vary=.35, deep=.1), **k}); rows = []; high = top_of(b)
        if base: rows.append((base[0], S(base[1], **{**dict(glass='23272a', bay=2 * bay if bay < 3 else bay, floor=base[0] / max(1, round(base[0] / 5.5)), x=(.06, .94), y=(.04, .9), deep=.5), **(base[2] if len(base) > 2 else {})})))
        rows.append((high - top[0] if top else 999, shaft))
        if top: rows.append((999, S(top[1], **{**dict(glass=glass, bay=bay, floor=top[0], x=x, y=(.05, .95), gloss=gloss), **(top[2] if len(top) > 2 else {})})))
        front(b, rows, cap=cap)
    return make


def front(b, rows, cap=None, which=windowed):
    ruled(b, which, rows if isinstance(rows, list) else [(999, rows)])
    if cap: capped(b, solid(cap[0], night=.04) if isinstance(cap[0], str) and len(cap[0]) == 6 else cap[0], cap[1])
    return b


# ---------------------------------------------------------------------------------------------------------------------------------
# name on the map: (where it was looked up, what was seen there, what is a guess, the front)
R1 = 'report LP-2449 (Borough Hall Skyscraper Historic District), its text and its photograph of the building'
TAX = "the city's tax photograph of the 1980s"
MEM = 'memory'
DARKG = '23272a'

BROOKLYN = {
    # Court Street's row of skyscrapers
    '16 Court Street (Montague-Court Building)': (R1, '35 storeys of tan brick over four storeys of limestone with pilasters, single windows evenly spaced, a cornice above every setback', 'widths, the lighter floors at the top',
        masonry(BUFF, 2.6, 3.55, sill='8f7f66', base=(15., PALE, dict(n=2, window=1.5, bay=5.4, floor=3.75, y=(.1, .9), sill='3b3730', deep=.5)), top=(20., 'ab9c82', dict(y=(.14, .84))), cap=('b3a892', 1.4))),
    'Court-Remsen Building (26 Court Street)': (R1, 'dark brown brick over a pale stone base three storeys high with large openings, taller arched windows under the setbacks, corbelled cornices', 'widths',
        masonry('4e453b', 2.75, 3.6, sill='463d35', base=(11.5, PALE, dict(bay=5.6, floor=11.5, x=(.18, .82), y=(.06, .86), deep=.7)), top=(9., '554a40', dict(floor=7.2, y=(.12, .86))), cap=('6a5d50', 1.6))),
    '32 Court Street': (R1, 'grey-buff brick over three storeys of white limestone, windows in pairs, a plain top', 'widths',
        masonry('8f867a', 4.9, 3.5, n=2, win=1.15, y=(.22, .8), base=(14.5, WHITE, dict(bay=4.9, floor=4.85, sill='4a4740')), top=(7., '9c9488', dict(bay=2.45, y=(.2, .84))), cap=('a69e92', 1.2))),
    '44 Court Street (Temple Bar Building)': (R1, 'limestone below, buff brick and terra cotta above, heavy cornices, three copper cupolas (the cupolas were drawn before)', 'widths',
        masonry('ada28e', 2.3, 3.9, sill='a09683', x=(.26, .74), y=(.2, .78), deep=.4, base=(13.5, SOOT, dict(bay=4.6, floor=4.5)), top=(12., 'b0a691', dict(floor=4., y=(.12, .86))), cap=('b9b09b', 1.8))),
    '50 Court Street': (R1, 'grey brick with windows in pairs, a white terra-cotta top of two storeys with arches and coloured ornament, a dark two-storey base', 'widths',
        masonry('958f84', 4.4, 3.6, n=2, win=1.1, y=(.22, .8), base=(9., '4b4c4b', dict(bay=5., floor=4.5, x=(.08, .92))), top=(8., 'cfcdc6', dict(glass='2a3038', sill='8a98b4', bay=2.2, floor=7.6, y=(.1, .9))), cap=('d4d2cb', 1.3))),
    '75 Livingston Street': (R1, 'orange-buff brick, a limestone base with openings three storeys high, white terra cotta round every setback, a green pyramid on top', 'widths',
        masonry('ae9270', 2.6, 3.5, sill='9d8262', base=(12.5, PALE, dict(bay=5.2, floor=12.5, x=(.16, .84), y=(.05, .9), sill='4a3f33', deep=.7)), top=(26., 'b8a184', dict(y=(.18, .84))), cap=('cdc5b3', 2.2))),
    'Brooklyn Municipal Building': (R1, 'all limestone, a colonnade along Joralemon Street, windows in pairs above, columns again under the cornice', 'widths',
        masonry('a8a192', 4.4, 3.9, n=2, win=1.2, gap=.35, y=(.22, .8), deep=.4, base=(12., LIME, dict(glass='202326', bay=4.4, floor=12., x=(.2, .8), y=(.04, .9), deep=1.2)), top=(9.5, 'aca596', dict(bay=4.4, floor=8., x=(.2, .8), y=(.08, .9), deep=.9)), cap=('b3ac9d', 1.6))),
    '191 Joralemon Street (Central Building)': (R1 + '; ' + TAX, 'dark brown brick, tall arches at the foot', 'everything else',
        masonry('54483e', None, None, sill='4a4038', base=(9.5, SOOT, dict(floor=9.5, y=(.05, .88))), top=(4., '5d5146'), cap=('7b6e60', 1.1))),
    '186 Joralemon Street': (R1 + '; ' + TAX, 'a pale front of stone and terra cotta, wide windows in threes', 'widths',
        masonry('b1ab9d', 5.4, None, n=3, win=1.25, gap=.22, y=(.2, .84), base=(8.5, 'a9a395'), cap=('bab4a6', 1.2))),
    '188 Montague Street': (R1, 'a narrow office building of 1906 in pale stone and brick with large windows', 'widths, colours',
        masonry('a69c8a', 4.6, None, n=3, win=1.1, gap=.2, y=(.2, .84), base=(8., LIME), cap=('b0a694', 1.2))),
    '185 Montague Street': ('the commission\'s list of historic buildings (Art Deco, limestone and buff brick); ' + MEM, 'limestone at the foot, buff brick above', 'upright piers between single windows, widths',
        masonry('a99a80', 2.5, None, x=(.24, .76), y=(.18, .84), sill='8c7e68', every=1, thick=.0, base=(11., PALE, dict(bay=5., floor=5.5)), top=(7., 'b0a48f'), cap=('b8ae9b', 1.))),
    # Brooklyn Heights and its hotels
    'St. George Hotel Tower': (MEM, '', 'brown-buff brick, single windows, a stone base, lighter trim at the setbacks: all from memory',
        masonry('8c7a62', 2.8, None, sill='7d6c57', base=(10., SOOT), top=(10., '96856d'), cap=('a89c88', 1.2))),
    'Leverich Towers Hotel (21 Clark Street)': (TAX + '; ' + MEM, 'tan brick, towers with open arches at the four corners', 'a limestone base of four storeys with arches, widths',
        masonry(TAN, 2.9, None, sill='8a765c', base=(14., PALE, dict(floor=7., y=(.06, .86))), top=(8., 'a8977b', dict(floor=8., y=(.1, .9), deep=.8)), cap=('b5a993', 1.3))),
    'Hotel Bossert (98 Montague Street)': (MEM, '', 'buff brick over two storeys of limestone, a heavy cornice: from memory',
        masonry('a8987c', 2.7, None, sill='97886e', base=(9., PALE), top=(7.5, 'b0a288', dict(y=(.12, .86))), cap=('b9ad96', 1.6))),
    'Hotel Pierrepont (55 Pierrepont Street)': (MEM, '', 'dark red-brown brick with pale stone trim: from memory',
        masonry('74503f', 2.7, None, base=(7.5, SOOT), top=(7., '7c5847'), cap=('a89e8c', 1.1))),
    'Brooklyn Trust Company Building (177 Montague Street)': ('report LP-1905', 'a limestone palace: a rusticated base with an arcade two storeys high, above it a colonnade two storeys high with windows in pairs between the columns', 'widths',
        masonry(LIME, 5.2, 9., n=2, win=1.4, gap=.5, y=(.08, .9), deep=.9, base=(10.5, SOOT, dict(bay=5.2, floor=10.5, x=(.22, .78), y=(.04, .86), deep=1.)), cap=('aba496', 1.5))),
    'Franklin Trust Company Building (166 Montague Street)': (MEM, '', 'a granite and limestone base, buff brick above, round arches on top under a steep roof: from memory',
        masonry('a7997f', 2.6, None, base=(8.5, GREY), top=(5.5, 'ad9f85', dict(floor=5.5, y=(.1, .9))), cap=('8d5f4a', 1.4))),
    '172 Remsen Street (Brooklyn Union Gas Company)': (TAX, 'eight storeys of pale stone, columns at the foot, windows in pairs', 'widths',
        masonry('aaa496', 4.6, None, n=2, win=1.2, base=(9., LIME, dict(floor=9., x=(.2, .8), y=(.05, .88), deep=1.)), cap=('b3ad9f', 1.3))),
    '130 Clinton Street (Insurance Building)': (TAX, 'dark red-brown brick, single windows close together', 'the stone base',
        masonry('6e4c3d', 2.5, None, base=(8., SOOT), cap=('8f8576', 1.))),
    '96 Schermerhorn Street': (TAX, 'dark brick', 'everything else', masonry('5f4a3e', 2.7, None, base=(7.5, SOOT), cap=('8a8072', 1.))),
    # courts, schools and offices of the city
    '110 Livingston Street': (TAX, 'cream stone and brick, a rusticated base with round arches, tall columns on the upper floors, a strong cornice', 'widths',
        masonry('b3ab97', 3., None, sill='a69e8a', base=(10., 'a9a18e', dict(bay=3.6, floor=10., x=(.22, .78), y=(.05, .86), deep=.8)), top=(11., 'b6ae9a', dict(bay=3., floor=11., x=(.22, .78), y=(.06, .92), deep=.9)), cap=('bdb5a1', 1.8))),
    '120 Schermerhorn Street (Criminal Court)': (TAX, 'limestone, round-arched windows two storeys high in a row, small arched windows under the cornice', 'widths',
        masonry(LIME, 4.4, 9.5, x=(.24, .76), y=(.08, .9), deep=.8, base=(9., SOOT, dict(bay=4.4, floor=4.5, x=(.3, .7))), top=(6., 'aaa394', dict(bay=2.2, floor=6., x=(.28, .72), y=(.2, .85))), cap=('b1aa9b', 1.6))),
    'Conrad B. Duberstein Courthouse and Post Office': (TAX, 'pale grey granite, round arches along the ground floor, windows in pairs and arches above, steep roofs', 'widths',
        masonry('9d9a93', 3.4, None, n=2, win=.95, y=(.2, .84), deep=.5, base=(8.5, '94918a', dict(bay=3.4, floor=8.5, x=(.2, .8), y=(.06, .86), deep=.9)), cap=('a8a59e', 1.2))),
    'Brooklyn Technical High School': (TAX + '; ' + MEM, 'buff brick, upright piers from the base to the roof with the windows in strips between them', 'a limestone base, widths',
        masonry('a08d70', 3.3, None, x=(.12, .88), y=(.3, .9), sill='8d7b62', glass='3a4246', deep=.45, base=(8., PALE), cap=('b0a48f', 1.2))),
    'Kings County Supreme Court': (TAX + '; ' + MEM, 'a long slab of limestone with windows one after the other', 'widths',
        masonry('aca698', 2.4, None, x=(.2, .8), y=(.26, .82), deep=.25, base=(9., 'a39d8f', dict(floor=9., x=(.2, .8), y=(.05, .9))))),
    '370 Jay Street': (TAX + '; ' + MEM, 'white limestone with square windows set flush in an even net', 'widths',
        masonry('b9b5a9', 2.1, None, x=(.19, .81), y=(.3, .78), deep=.05, glass='2c3338', vary=.3)),
    'Theodore Roosevelt Federal Courthouse': (TAX, 'a pale box with close upright fins from the second floor to the roof', 'widths',
        masonry('aeaa9e', 1.5, None, x=(.3, .7), y=(.04, .98), sill='3a3d3e', glass='2b3034', deep=.5, base=(6.5, 'a5a195', dict(bay=6., floor=6.5)))),
    '250 Joralemon Street (Brooklyn Law School)': (TAX, 'a white box on legs with narrow dark strips of glass from top to bottom', 'widths',
        masonry('c2bfb5', 4.2, None, x=(.38, .62), y=(0., 1.), sill='30343a', glass='262b30', deep=.4, base=(8., 'b5b2a8', dict(bay=8.4, floor=8., x=(.08, .92))))),
    # Dumbo and the waterfront
    'Clock Tower Building (1 Main Street)': ('report LP-2279 (Dumbo Historic District); ' + MEM, 'a frame of pale concrete filled with large factory windows, three to a bay', 'widths',
        masonry('b3aea1', 6.3, None, n=3, win=1.75, gap=.14, y=(.3, .93), glass='3a4448', deep=.25)),
    'Empire Stores (55 Water Street)': (MEM, '', 'red-brown brick warehouses with rows of round-arched openings: from memory',
        masonry('7a5242', 3.4, None, x=(.3, .7), y=(.18, .8), glass='22262a', deep=.5)),
    'Eagle Warehouse (28 Old Fulton Street)': (MEM, '', 'a fortress of red-brown brick with small windows in pairs and a heavy corbelled top: from memory',
        masonry('7c5443', 4.2, None, n=2, win=.95, y=(.26, .78), deep=.5, cap=('6d4a3c', 1.6))),
    'One Brooklyn Bridge Park': (MEM, '', 'a very long warehouse of pale concrete with wide windows in bands: from memory',
        masonry('b5b1a5', 6.4, None, n=3, win=1.85, gap=.12, y=(.34, .9), glass='3b464b', deep=.2)),
    '30 Columbia Heights': (TAX, 'cream concrete with wide windows between level bands (the tax photograph shows the sign of the Watchtower on its roof)', 'widths',
        masonry('b8b2a0', 4.8, None, n=3, win=1.4, gap=.1, y=(.32, .86), glass='3a4347', deep=.2)),
    # after 1945
    '75 Henry Street': (TAX, 'a grey concrete tower with balconies one above the other in strips', 'widths',
        masonry('9a968d', 3.6, None, x=(.12, .88), y=(.3, .9), glass='353d42', deep=.6, vary=.6)),
    'Cadman Towers': (TAX + '; ' + MEM, 'pale ribbed concrete with windows in upright strips', 'widths', masonry('a39c8c', 3.2, None, x=(.24, .76), y=(.2, .92), sill='8b8576', deep=.5)),
    '140 Cadman Plaza West': (TAX, 'white brick with balconies in upright lines', 'widths', masonry('bcb9b0', 3.4, None, x=(.14, .86), y=(.3, .88), glass='363e43', deep=.5, vary=.6)),
    '111 Livingston Street': (TAX, 'dark glass between pale upright piers from the ground to the roof', 'widths',
        curtain('2c3236', 'b4b0a4', 1.7, None, x=(.2, .8), y=(.0, 1.), spandrel='3a3f43', shine=.05, deep=.35)),
    '65 Court Street': (TAX, 'a curtain wall of dark glass with level bands', 'the colour of the bands', curtain('2f363b', '6b7074', 1.5, None, y=(.34, .97), spandrel='4d5559')),
    '32 Smith Street': (TAX, 'a curtain wall of pale green glass in level bands', 'widths', curtain('4d6a5f', '9aa39c', 1.4, None, y=(.36, .96), kind='bands', spandrel='6f8a7e')),
    '154 Pierrepont Street': (TAX, 'a dark blue curtain wall in a fine net', 'widths', curtain('2d3b4a', '7b8288', 1.3, None, y=(.32, .96), spandrel='3b4958')),
    '77 Livingston Street': (TAX, 'cream brick with windows one after the other', 'widths', masonry('b5aa8f', 2.6, None, x=(.2, .8), y=(.3, .8), deep=.15)),
    '240 Willoughby Street': (TAX, 'a tower of dark brown brick', 'windows', masonry('54483e', 2.8, None, x=(.25, .75), y=(.28, .8))),
    # since 1985: nothing of these is in the tax photographs or in a report
    '2 MetroTech Center (100 Myrtle Avenue)': (MEM, '', 'red-brown brick with square windows: from memory', masonry('7d5645', 3., None, x=(.2, .8), y=(.28, .84), glass='2c3338', deep=.2, base=(8., GRANITE))),
    '3 MetroTech Center': (MEM, '', 'red-brown brick with square windows: from memory', masonry('7d5645', 3., None, x=(.2, .8), y=(.28, .84), glass='2c3338', deep=.2, base=(8., GRANITE))),
    '90 Sands Street': (MEM, '', 'buff brick with single windows: from memory', masonry('a59478', 2.9, None, x=(.24, .76), y=(.28, .8), deep=.2)),
    '11 Hoyt': (MEM, '', 'white concrete frames that swell out round every window: from memory; the swelling is not drawn, only the white frame and the deep glass',
        masonry('c4c2bb', 3.4, None, x=(.1, .9), y=(.14, .9), glass='2e363b', deep=.7, vary=.4)),
    'One Willoughby Square': (MEM, '', 'a net of deep blue glazed brick round large factory windows: from memory',
        masonry('33426a', 4.6, None, n=3, win=1.35, gap=.08, y=(.12, .92), glass='56626a', deep=.35)),
    'Brooklyn Point': (MEM, '', 'white frames, each round two floors of glass: from memory', masonry('c2c0b8', 3.6, None, x=(.08, .92), y=(.06, .94), glass='303a41', deep=.5, gloss=.85)),
}

def apartments(wall, base=None, n=1, bay=None, cap=None, top=None, **k):
    """An apartment house of brick: windows alone or in pairs, a stone foot of two floors where one was seen."""
    return masonry(wall, bay, None, n=n, win=k.pop('win', None), x=k.pop('x', (.3, .7)), y=k.pop('y', (.26, .78)), deep=k.pop('deep', .22), base=(None, base, dict(x=(.24, .76), y=(.2, .82), deep=.3)) if base else None, top=top, cap=cap, **k)


def loft(wall, n=3, bay=6., win=1.6, cap=None, **k):
    """A factory or storehouse: a frame of concrete or brick piers filled with wide windows."""
    return masonry(wall, bay, None, n=n, win=win, gap=k.pop('gap', .14), y=k.pop('y', (.28, .9)), glass=k.pop('glass', '3a4347'), deep=k.pop('deep', .25), cap=cap, **k)


R9 = 'report LP-0155 (four lines) and ' + TAX
BROOKLYN2 = {
    # Grand Army Plaza, Prospect Park West, Eastern Parkway
    'Brooklyn Museum': (R9, 'white limestone, tall pilasters all along with a high window and a small one above it between each two, a portico of six columns, a low dome', 'widths',
        masonry('b9b5a9', 5.2, 9.5, x=(.3, .7), y=(.1, .8), sill='aeaa9e', glass='2b3034', deep=.7, base=(9., 'b0ac9f', dict(bay=5.2, floor=4.5, x=(.34, .66), y=(.25, .75))), top=(5., 'b9b5a9', dict(bay=5.2, floor=5., x=(.36, .64), y=(.25, .7))), cap=('c0bcb0', 1.6))),
    'Central Library at Grand Army Plaza': ('report LP-1963', 'limestone slabs laid level, a front that follows the round of the plaza, tall narrow windows; the gilded entrance was drawn before', 'widths, floors',
        masonry('b6b0a1', 4.2, 12., x=(.36, .64), y=(.12, .88), sill='3b3a34', glass='2a2e31', deep=.6, cap=('bdb7a8', 1.2))),
    '1 Plaza Street West': (TAX, 'a tall house of buff brick over a stone foot', 'widths', apartments('a3916f', PALE, top=(7., 'ab9b7c'), cap=('b3a892', 1.2))),
    '39 Plaza Street West': (TAX + "; the commission's list (Medieval Revival, brick and limestone)", 'grey-buff brick over two white floors', 'widths', apartments('8f8779', WHITE, cap=('aaa498', 1.))),
    '47 Plaza Street West': ("the commission's list (Medieval Revival, brick and limestone); " + MEM, '', 'red-brown brick, a stone foot (the tax photograph is in the shade)', apartments('7b5544', PALE, cap=('a39a89', 1.))),
    '1 Prospect Park West': (TAX, 'a pale grey front with a rusticated foot and a cornice', 'widths', apartments('aba698', 'a39e90', cap=('b4afa1', 1.4))),
    'Turner Towers': (TAX, 'cream brick, very pale, single windows', 'the stone foot', apartments('b7af98', PALE, cap=('beb7a3', 1.))),
    '41 Eastern Parkway': (TAX, 'dark grey-brown brick over a white foot', 'widths', apartments('6c6359', WHITE, cap=('9a9488', 1.))),
    '90 Eighth Avenue': (TAX + "; the commission's list (limestone and buff brick)", 'buff brick over limestone', 'widths', apartments('a59474', PALE, cap=('b3a892', 1.))),
    '36 Plaza Street East': (TAX, 'buff brick', 'the stone foot', apartments('a39272', PALE)),
    '50 Plaza Street East': (TAX, 'buff brick', 'the stone foot', apartments('a59474', PALE)),
    '10 Plaza Street East': (TAX, 'beige brick of 1959 with balconies at the corners', 'widths', apartments('ab9f86', x=(.2, .8), y=(.3, .82))),
    '34 Plaza Street East': (TAX, 'grey-brown brick of 1956, wide windows, a wing with white balconies', 'widths', apartments('7d746a', x=(.2, .8), y=(.3, .82))),
    '118 Eighth Avenue': ("the commission's list (neo-Georgian, red brick and stone)", '', 'windows', apartments(RED, PALE, cap=('b0a898', 1.))),
    '17 Eastern Parkway (Union Temple House)': (TAX, 'a pale stone front', 'tall windows between pilasters', masonry('b0aa9b', 4.2, None, x=(.3, .7), y=(.18, .86), deep=.5, base=(9., 'a8a293'), cap=('b8b2a3', 1.4))),
    'Tivoli Towers (49 Crown Street)': (TAX, 'a dark brown tower of 1973 with balconies one above the other', 'widths', apartments('5a4a3f', x=(.16, .84), y=(.3, .86), deep=.5)),
    'Ebbets Field Apartments, 1720 Bedford Avenue': (TAX, 'buff brick towers with balconies', 'widths', apartments('a39474', x=(.2, .8), y=(.3, .84), deep=.4)),
    # Fort Greene and the east of downtown
    '67 Hanson Place': (TAX + "; the commission's list (neo-Romanesque, brick and stone)", 'red-brown brick with pale stone trim', 'widths', apartments('7c5646', PALE, top=(6., '84604f'), cap=('ab a290'.replace(' ', ''), 1.1))),
    '55 Hanson Place': (TAX, 'red brick between white stone: two white floors at the foot, white bands, a white top floor', 'widths',
        masonry('7f5545', None, None, x=(.28, .72), y=(.26, .78), sill='7f5545', base=(8.5, WHITE, dict(x=(.26, .74), y=(.2, .82), deep=.3)), top=(4., WHITE), cap=('c9c5b9', .9))),
    'The Griffin (101 Lafayette Avenue)': (TAX, 'a plain tower of brown-buff brick', 'widths', apartments('8a765f', cap=('a09581', .9))),
    '30 Third Avenue': (TAX, 'olive-tan brick over two white floors with round arches at the ground', 'widths', masonry('918667', None, None, x=(.28, .72), y=(.24, .8), base=(8., WHITE, dict(floor=8., x=(.22, .78), y=(.05, .8))), cap=('aaa28a', 1.))),
    '41 Flatbush Avenue': (TAX, 'a dark brown brick loft over a stone foot', 'widths', masonry('5c4a3e', None, None, n=2, x=(.2, .8), base=(8., SOOT), cap=('7d7264', 1.))),
    '240 Livingston Street': (TAX, 'tan brick piers from the foot to a strong cornice, windows in threes between them', 'widths', loft('9a8763', bay=5.4, win=1.4, cap=('a8996f', 1.4))),
    '475 Carlton Avenue': (TAX, 'dark brown brick of 1974 with square windows far apart', 'widths', apartments('54463d', x=(.3, .66), y=(.3, .72))),
    '173 South Elliott Place': (TAX, 'red brick slabs of 1974', 'widths', apartments('84584a')),
    'Cumberland Hospital (39 Auburn Place)': (TAX, 'brown brick with white stone bands at each setback', 'widths', apartments('7a6350', cap=('c2beb2', .9))),
    # Brooklyn Heights
    '1 Pierrepont Street': (TAX, 'grey-brown brick', 'widths', apartments('756a5f', PALE, cap=('958c7e', 1.))),
    '142 Joralemon Street': (TAX, 'pale cream brick', 'widths', apartments('b3ab96', PALE, cap=('bbb4a1', 1.))),
    '129 Pierrepont Street (Saint Ann\'s School)': (TAX, 'a pale stone front with balconies and heavy window frames', 'widths', masonry('b2ad9f', None, None, x=(.28, .72), y=(.2, .8), deep=.45, base=(8., 'a9a496'), cap=('bab5a7', 1.5))),
    '57 Montague Street (The Breukelen)': (TAX, 'white brick of 1949 with wide windows', 'widths', apartments('c0bdb3', x=(.2, .8), y=(.3, .78), deep=.12)),
    '2 Pierrepont Street': (TAX, 'white brick of 1948', 'widths', apartments('bdbab0', x=(.22, .78), y=(.3, .78), deep=.12)),
    '124 Columbia Heights': (TAX, 'dark brick, stepped', 'widths', apartments('62504a')),
    '25 Columbia Heights': (TAX, 'cream concrete with level bands of windows (the tax photograph shows the Watchtower sign)', 'widths', loft('b9b29c', bay=5.2, win=1.5, y=(.32, .86))),
    '22 Monroe Place': (TAX, 'dark red-brown brick', 'widths', apartments('6f4e40', PALE)),
    '35 Pierrepont Street': (TAX, 'buff brick', 'widths', apartments('a39272', PALE, cap=('b0a58f', 1.))),
    '80 Cranberry Street (The Cranlyn)': (TAX, 'tan brick with setbacks and lighter trim', 'widths', apartments('a08b6c', top=(6., 'a8957a'), cap=('b9ae98', 1.))),
    '153 Henry Street': (TAX, 'red brick with much pale stone and a mansard roof', 'widths', apartments('84594a', PALE, cap=('b5ad9d', 1.4))),
    'The Arlington (62 Montague Street)': (TAX, 'red-brown brick with a round corner tower and balconies', 'widths', apartments('7b5343', cap=('6c493c', 1.2))),
    '107 Columbia Heights': (TAX, 'brown brick of 1959 with windows in a strict net', 'widths', apartments('6a5445', x=(.24, .76), y=(.3, .74))),
    # Dumbo and Vinegar Hill: lofts of concrete
    '70 Washington Street': (TAX + '; report LP-2279', 'a white concrete frame with large windows', 'widths', loft('b9b5a8')),
    '20 Jay Street': (TAX, 'pale cream concrete, windows in threes', 'widths', loft('b8b2a0', bay=6.4, win=1.7)),
    '10 Jay Street': (TAX, 'a pale front with wide windows', 'everything else', loft('b5b0a2', bay=5.6, win=1.5)),
    '45 Washington Street': (TAX, 'white concrete with upright piers', 'widths', loft('bab6aa', bay=5.4, win=1.45)),
    '68 Jay Street (Grand Union Tea Company)': (TAX, 'brown-buff brick piers with arched openings at the ground', 'widths', loft('8a745c', n=2, bay=4.6, win=1.5, base=(5.5, '826d56', dict(floor=5.5, y=(.05, .85))), cap=('958067', 1.))),
    '117 Adams Street': (TAX, 'cream concrete with wide bands of windows (the tax photograph shows the Watchtower sign)', 'widths', loft('bab499', bay=6., win=1.7, y=(.3, .86))),
    '6 MetroTech Center (333 Jay Street)': (TAX, 'a loft with windows in level bands', 'colour', loft('a9a69c', bay=6., win=1.8, gap=.08, y=(.34, .88))),
    'Brooklyn Friends School (375 Pearl Street)': (TAX, 'pale concrete of 1970 with windows in level bands', 'widths', loft('b3afa3', bay=6., win=1.8, gap=.06, y=(.36, .86))),
    # Williamsburg
    'Domino Sugar Refinery': ('report LP-2268', 'red brick with tall round-arched openings one above the other (American round-arch style)', 'widths; the glass vault of 2023 was drawn before',
        masonry('7d5344', 3.6, None, x=(.28, .72), y=(.14, .86), glass='272c30', deep=.6, cap=('704a3d', 1.4))),
    'Gretsch Building (60 Broadway)': (TAX, 'a cream concrete frame with large windows', 'widths', loft('bbb6a6')),
    'The Esquire (330 Wythe Avenue)': (TAX, 'a dark concrete loft with large windows', 'the tone', loft('77726a', glass='2f363a')),
    '84 Humboldt Street': (TAX, 'orange-buff brick with balconies', 'widths', apartments('a98a62', x=(.2, .8), y=(.3, .82))),
    'Weylin (Williamsburgh Savings Bank, 175 Broadway)': ('report LP-0164', 'limestone, sandstone and marble; the dome was drawn before', 'tall arched windows between pilasters',
        masonry('aaa598', 4.4, 10., x=(.28, .72), y=(.1, .86), deep=.8, cap=('b3ae a1'.replace(' ', ''), 1.5))),
    'Austin, Nichols and Company Warehouse (184 Kent Avenue)': (MEM, '', 'white concrete with narrow windows in pairs and a flaring cornice: from memory',
        masonry('bdb9ad', 4.4, None, n=2, win=.95, gap=.35, y=(.26, .8), deep=.3, cap=('c4c0b4', 1.6))),
    'One South First (Ten Grand)': (MEM, '', 'white concrete with deep, slanted frames round every window: from memory', masonry('c8c6bf', 3.3, None, x=(.14, .86), y=(.1, .9), glass='2c343a', deep=.8, gloss=.85)),
}

QUEENS = {
    'Queens Plaza Clock Tower': ('report LP-2570 and its photographs', 'buff brick over two floors of limestone, upright piers with windows in pairs between them, a clock on each side under the stepped top', 'widths',
        masonry('a08c6c', 4.2, None, n=2, win=1.05, gap=.3, y=(.22, .82), sill='8c7a5f', deep=.35, base=(8.5, PALE), top=(7., 'a8967a'), cap=('b3a892', 1.2))),
    'Queens Supreme Court': ("the commission's list (Modern Classical, limestone and bronze)", '', 'tall windows between flat piers', masonry(LIME, 3.8, None, x=(.28, .72), y=(.12, .88), sill=BRONZE, deep=.5, cap=('aba495', 1.4))),
    '43-70 Kissena Boulevard': (TAX, 'an orange-red brick tower of 1965 with white balconies in strips', 'widths', apartments('8f5f4a', x=(.16, .84), y=(.3, .86), deep=.5)),
    '43-23 Colden Street': (TAX, 'an orange-red brick tower of 1965 with white balconies in strips', 'widths', apartments('8f5f4a', x=(.16, .84), y=(.3, .86), deep=.5)),
    '90-75 Sutphin Boulevard': (TAX, 'dark brown brick with windows in level bands', 'widths', masonry('54463c', 5., None, n=3, win=1.5, gap=.06, y=(.34, .84), deep=.15)),
    'Joseph P. Addabbo Federal Building': (MEM, '', 'red-brown brick with windows in level bands: from memory', masonry('7b5546', 4.8, None, n=3, win=1.45, gap=.06, y=(.34, .84), glass='2d3a44', deep=.15)),
}

LOC = 'a photograph in the Library of Congress (Camilo Vergara or Carol Highsmith collection)'
JERSEY = {
    # Newark
    'National Newark Building': (LOC, 'grey-buff brick in upright piers with single windows between them, several floors of limestone at the foot, a stepped top with columns', 'widths',
        masonry('948a78', 2.5, None, x=(.24, .76), y=(.2, .84), sill='7f7666', deep=.4, base=(17., PALE, dict(bay=5., floor=5.6)), top=(14., 'a59d8c', dict(bay=2.5, floor=7., y=(.08, .9), deep=.8)), cap=('aea695', 1.6))),
    'Eleven80': (LOC, 'yellow-buff brick with upright piers and darker spandrels, a limestone foot, lighter tops on the setbacks', 'widths',
        masonry('a8966f', 2.5, None, x=(.24, .76), y=(.18, .86), sill='877659', deep=.4, base=(12., PALE, dict(bay=5., floor=6.)), top=(10., 'b3a584'), cap=('bdb298', 1.4))),
    'Prudential Tower': (LOC, 'a curtain wall of blue mirror glass in a fine net, white frames at the edges', 'widths', curtain('3a5670', '6d7f8f', 1.5, None, y=(.2, .98), spandrel='34506a', shine=.4, base=(9., 'b5b5b0'))),
    'Prudential Plaza': (LOC + ', from afar; ' + MEM, 'a white slab with fine upright lines', 'white marble piers with dark glass between them', curtain('2d3236', 'c4c2bb', 1.6, None, x=(.24, .76), y=(.0, 1.), spandrel='55595c', shine=.05, deep=.3)),
    'Walker House (New Jersey Bell)': (MEM, '', 'buff brick in upright piers over a sandstone foot, in the manner of Ralph Walker: from memory',
        masonry('a08b6a', 2.6, None, x=(.24, .76), y=(.18, .86), sill='8a775b', deep=.4, base=(9., 'a89a80'), top=(8., 'a8957a'), cap=('b3a58c', 1.2))),
    'Firemen’s Insurance Building': (MEM, '', 'a pale classical front with columns at the foot and under the cornice: from memory', masonry('aca594', 2.6, None, base=(10., LIME, dict(floor=10., y=(.05, .88), deep=.9)), top=(8., 'b0a998', dict(floor=8., y=(.08, .9), deep=.8)), cap=('b8b1a0', 1.6))),
    'Kinney Building': (MEM, '', 'brick with pale terra cotta: from memory', masonry('94806a', 2.6, None, base=(8., PALE), top=(7., 'b3ab98'), cap=('bab29f', 1.3))),
    'Newark City Hall': (MEM, '', 'a limestone front with tall windows between columns (the dome was drawn before): from memory', masonry(LIME, 4.2, None, x=(.28, .72), y=(.12, .86), deep=.7, base=(6., SOOT), cap=('aea798', 1.6))),
    '165 Halsey Street (Bamberger’s)': (MEM, '', 'a store of buff brick and terra cotta with wide windows in threes: from memory', loft('a8997c', bay=6.6, win=1.7, y=(.24, .84), base=(6., PALE), cap=('b5ab94', 1.4))),
    # Jersey City
    'Goldman Sachs Tower (30 Hudson Street)': (LOC, 'blue-green glass from the ground to the stepped top with a fine level band at every floor', 'widths',
        curtain('3c5f66', '8fa3a5', 1.5, None, y=(.14, .98), spandrel='355860', kind='bands', shine=.4, gloss=.95)),
    '99 Hudson Street': (MEM, '', 'a pale stone-coloured net with upright windows, glass at the corners: from memory', masonry('b3ad9e', 3.2, None, x=(.2, .8), y=(.1, .92), glass='2f3a42', deep=.35, gloss=.85)),
    '101 Hudson Street': (MEM, '', 'tan stone with windows in upright strips and setbacks at the top: from memory', masonry('a89d8a', 3., None, x=(.22, .78), y=(.2, .96), sill='4a5258', glass='2f3940', deep=.25, base=(9., GRANITE))),
    '26 Journal Square': (MEM, '', 'the Labor Bank Building of 1928: pale stone and buff brick with a classical top: from memory', masonry('aa9f88', 2.6, None, base=(10., PALE), top=(8., 'b3ab98', dict(floor=8., y=(.1, .9))), cap=('bab29f', 1.5))),
    'Loew’s Jersey Theatre': (MEM, '', 'a cream terra-cotta front: from memory', masonry('c0b89e', 3.4, None, x=(.3, .7), y=(.16, .84), deep=.5, cap=('c7bfa6', 1.4))),
    # Hoboken
}

MORE = {
    'BellTel Lofts (101 Willoughby Street)': ('report LP-2144', 'orange iron-spot brick on a granite foot, a ground storey two floors high with large display windows, above every display window two plain windows, upright bands of patterned brick between them', 'widths, the tone of the orange',
        masonry('a67c56', 4.6, None, n=2, win=1.2, gap=.5, y=(.2, .84), sill='96704e', deep=.4, base=(8.5, '9a7350', dict(bay=4.6, floor=8.5, x=(.14, .86), y=(.08, .86), sill='3b3730', deep=.7)), top=(8., 'ae8660'), cap=('b08a66', 1.2))),
    'Kings County Savings Bank (135 Broadway)': ('report LP-0165', 'a front of pale stone in the French manner of 1868 with a mansard roof', 'tall windows between columns, widths', masonry('b0a894', 3.4, None, x=(.28, .72), y=(.14, .86), deep=.6, cap=('b8b09c', 1.3))),
    '130 St Edwards Street': (TAX, 'a red-brown brick slab of 1957', 'widths', apartments('7a5547')),
    '140 St Edwards Street': (TAX, 'brown brick of 1974', 'widths', apartments('6c5647', x=(.28, .7), y=(.3, .74))),
    '70 Clymer Street': (TAX, 'a tan brick tower of 1974', 'widths', apartments('a08f73', x=(.26, .72), y=(.3, .76))),
    '55 Ross Street': (TAX, 'a brown brick tower of 1974', 'widths', apartments('6f5a4b', x=(.26, .72), y=(.3, .76))),
    '55 Prospect Street': (TAX, 'cream panels with windows in level bands, 1967', 'widths', loft('b9b193', bay=5.6, win=1.7, gap=.06, y=(.36, .86))),
    '470 Vanderbilt Avenue': (TAX, 'a large tan loft with wide windows', 'widths', loft('9c8b6e', bay=6.2, win=1.7)),
    '25 Monroe Place': (TAX, 'a pale apartment house of 1938', 'widths', apartments('b2ab99', x=(.24, .76))),
    'Arris Lofts (27-28 Thomson Avenue)': (TAX, 'a dark brick factory with large windows', 'widths', loft('5d4c41', bay=5.6, win=1.5, glass='30373b')),
    '10 Clinton Street (Cadman Towers)': (TAX, 'pale concrete with balconies', 'widths', masonry('a39c8c', 3.4, None, x=(.16, .84), y=(.26, .9), sill='8b8576', deep=.6)),
    '175 Remsen Street': (TAX, 'a pale curtain wall of 1962', 'the tint', curtain('4a5b63', '9aa1a2', 1.4, None, y=(.34, .96), spandrel='7f8c90')),
}

# ---------------------------------------------------------------------------------------------------------------------------------
# Job 129: the tall slabs and estates one sees most from the air in Brooklyn and Queens. One entry stands for every house of an estate: "Name" also means "Name (1)", "Name (2)" ...
# Seen on the tax photograph: the colour of the brick, whether balconies run up the front, bands of windows. Guessed everywhere: widths, the exact tone, on which walls the balconies stand (here: all).
W_BRICK, CREAM, P_GREY, C_GREY, D_BROWN, R_BROWN, M_BROWN, T_BROWN, T_ORANGE, OLIVE, PINK = 'c2beb2', 'bbb39c', 'a8a295', '938d82', '5d4c41', '7a5547', '6c5647', '86705a', 'a5855f', '948a6c', 'ad9480'
GUESS = 'widths, the exact tone'


def plain(wall, **k): return apartments(wall, **{**dict(x=(.28, .72), y=(.3, .76)), **k})


def decks(wall, rail='b9b5a8', **k):
    """A slab whose fronts are lined with balconies: wide dark openings behind pale balcony fronts."""
    return masonry(wall, k.pop('bay', 4.4), None, x=(.12, .88), y=(.3, .9), sill=rail, deep=.6, **k)


def ribbons(wall, glass='3a4347', **k):
    """Windows in level bands from end to end."""
    return masonry(wall, k.pop('bay', 2.), None, x=(.03, .97), y=k.pop('y', (.36, .8)), glass=glass, deep=.15, kind='bands', **{**dict(vary=.2), **k})


def each(seen, make, *names, src=TAX, guess=GUESS): return {n: (src, seen, guess, make) for n in names}


NEXT = {
    **each('dark brown brick', plain(D_BROWN), 'North Shore Towers', '333 Lafayette Avenue', '21 St James Place', '1655 Flatbush Avenue', '2650 Cropsey Avenue', 'Albany Houses', 'Kingsborough Houses, 1733 Bergen Street', '710 East New York Avenue'),
    **each('dark brown brick with balconies up the front', decks(D_BROWN, 'a9a498'), 'Brighton Towers'),
    **each('a dark front with white balconies', decks('5a5048', 'c2beb2'), 'Roy Reuther House'),
    **each('red-brown brick', plain(R_BROWN), '70-25 Yellowstone Boulevard', 'Bushwick Houses', 'Fresh Meadows, 188-02 64th Avenue', '159 Marcus Garvey Boulevard', '2007 Surf Avenue', 'Concord Village', '2832 West 23rd Street', '2946 West 23rd Street', '229 Hoyt Street'),
    **each('brown brick', plain(M_BROWN), '309 Lafayette Avenue', 'Jonathan Williams Plaza', '2950 West 24th Street', '2945 West 23rd Street', 'Tilden Houses', '95 Marcus Garvey Boulevard'),
    **each('brown brick with stacks of pale balconies', decks(M_BROWN), 'Lindsay Park', 'Linden Plaza', 'LeFrak City'),
    **each('brown to tan brick with balconies', decks(T_BROWN), '2740 Cropsey Avenue', 'Patio Gardens (590 Flatbush Avenue)', '2659 West 36th Street', '1407 Linden Boulevard'),
    **each('tan-brown brick', plain(T_BROWN), 'Warbasse Houses', 'Spring Creek Towers', '112 Christopher Avenue'),
    **each('tan to orange brick', plain(T_ORANGE), 'Lafayette Gardens', 'Farragut Houses', '3202 Neptune Avenue'),
    **each('tan to orange brick with balconies', decks(T_ORANGE), 'Willoughby Walk (185 Hall Street)', 'Willoughby Walk (215 Willoughby Avenue)', 'Willoughby Walk (195 Willoughby Avenue)', '2949 West 28th Street'),
    **each('tan to orange brick, windows in pairs, balconies up the middle of the fronts (Forest Hills, job 201)', masonry(T_ORANGE, 4.4, None, n=2, win=1.25, gap=.4, y=(.28, .78), sill='b9b5a8', deep=.3), '110-20 71st Road', '110-50 71st Road'),
    **each('orange-tan brick in a frame of concrete', masonry(T_ORANGE, 4.2, None, n=2, win=1.3, gap=.5, y=(.3, .78), sill=C_GREY, deep=.3), 'Atlantic Terminal Houses, 487 Carlton Avenue'),
    **each('tan brick', plain('a08f73'), '28 Belmont Avenue', '7 Hegeman Avenue', 'Independence Towers', 'Van Dyke Houses'),
    **each('tan brick with balconies', decks('a08f73'), 'Kennedy House, 110-17 Queens Boulevard', '500 Brightwater Court', '341 10th Street'),
    **each('olive-tan brick', plain(OLIVE), 'Tompkins Houses', '365 Sackman Street'),
    **each('buff brick', plain(BUFF), 'Creedmoor Building 40', '393 Powell Street', 'Ebbets Field Apartments'),
    **each('buff to pink brick with balconies', decks(PINK), 'Trump Village', '2945 West 33rd Street', '2914 West 31st Street', '2650 Ocean Parkway', 'Luna Park Houses'),
    **each('buff and white with balconies', decks('b3a78f', 'c6c2b6'), '1 LeFrak City Plaza'),
    **each('white brick with balconies', decks(W_BRICK, 'cbc8be'), 'Brightwater Towers (3030 West 5th Street)', 'Brightwater Towers (601 Surf Avenue)', 'Brightwater Towers (501 Surf Avenue)', '35 Seacoast Terrace', '1169 Ocean Avenue', '370 Ocean Parkway', '1401 Ocean Avenue'),
    **each('white brick', plain(W_BRICK), '1311 Brightwater Avenue', '160 West End Avenue', '455 Ocean Parkway', 'Brookdale Hospital (1275 Linden Boulevard)'),
    **each('cream with balconies', decks(CREAM), '214 Thomas S. Boyland Street', 'Wyckoff Gardens', '2920 West 28th Street'),
    **each('pale concrete', plain(P_GREY, x=(.2, .8)), 'Towers of Bay Ridge East', 'Towers of Bay Ridge West', 'Birchwood Towers', 'Sea Park East'),
    **each('grey concrete with balconies', decks(C_GREY, 'a8a295'), 'Roy Reuther Houses, 7-11 Seagirt Avenue', 'Sea Rise', '2950 West 33rd Street'),
    **each('rust-brown steel and dark glass in long bands', ribbons('5a4636', '2b3033', bay=3., y=(.3, .9)), 'Woodhull Hospital'),
    **each('grey-tan brick, small windows', plain('968d7b'), 'VA Brooklyn hospital'),
    **each('red brick with pale stone', masonry('84594a', None, None, sill='a79f90', base=(None, 'a39c8d'), cap=('a79f90', 1.)), 'Kings County Hospital'),
    **each('pale buff brick on a stone foot', masonry('b0a58e', None, None, sill='b8b09c', base=(None, 'b5ae9f'), cap=('b8b09c', 1.)), 'Maimonides Medical Center (4801 Tenth Avenue)'),
    **each('a cream loft of concrete with wide windows', loft(CREAM, bay=6., win=1.7), '14 53rd Street', 'Metropolitan Detention Center (100 29th Street)'),
    **each('an orange brick frame filled with large windows', loft(T_ORANGE, bay=5.6, win=1.6), '341 39th Street'),
    **each('white with windows in level bands', ribbons(W_BRICK), 'Coney Island Hospital (2601 Ocean Parkway)', 'Forest Hills Hospital', '35 Ryerson Street'),
    **each('grey concrete with upright fins', masonry(C_GREY, 1.6, None, x=(.2, .8), y=(.2, .9), deep=.6), 'SUNY Downstate Medical Center'),
    **each('', loft(CREAM, bay=6.2, win=1.8), 'Industry City', 'Brooklyn Army Terminal', 'Gair Building', src=MEM, guess='pale concrete lofts with wide windows of many panes: from memory; widths'),
    **each('', loft('c9c6bb', bay=6., win=1.7, glass='343c40'), '29-10 Thomson Avenue', src=MEM, guess='the former bakery of white glazed brick with large windows: from memory; widths'),
    **each('a school of 1891 with round-arched windows, towers and gables (the photograph is grey)', masonry('7e5646', None, None, x=(.26, .74), y=(.14, .84), sill='8a6a58', deep=.45), "Boys' High School (832 Marcy Avenue)", guess='red brick with red stone, from memory; widths'),
}

# ---------------------------------------------------------------------------------------------------------------------------------
# Job 201: the buildings that fill the picture in downtown Brooklyn, on Williamsburg's and Greenpoint's shore, in Long Island City, Forest Hills, Flushing, Jersey City and Hoboken and still wore a front by type.
# Nearly all are newer than the free photographs reach, so their fronts are MADE UP BY RULE: the wall colour stays as it was (earlier jobs took it from the aerial photos); grouping of windows, foot, top floors,
# cornice and plain corners are chosen by the year and by chance from the name, so that each differs from its neighbours. The year is the city's record (None: unknown, the wall decides).
SEEN_YEARS = {
    # job 256: Hudson County, where no free photograph reaches: by rule as in job 201 (made up)
    '460 Grand Street': None, '333 Grand Street': None, 'House on Grand Street, Liberty Harbor': None, 'House on Jersey Avenue, Liberty Harbor': None, '700 Summit Plaza': None, '2 Journal Square Plaza': None, 'Warehouse on Tenth Street, Jersey City': None, 'The Zenith': None, 'Sky Club West': None, 'Sky Club East': None, 'The Skyline': None, 'RiversEdge at Port Imperial, north': None, 'RiversEdge at Port Imperial, south': None, 'The Estuary': None, 'Westview Towers': None, 'The Thread': None, 'Bella Vista': None, 'Summit House': None, '225 St. Pauls Avenue': None, '201 St. Pauls Avenue': None, '10 Huron Avenue': None, 'State Square': None, 'Hoboken Grande': None, '627 Summit Plaza': None, 'Parkview Towers South': None, 'Parkview Towers North': None, 'House above James Braddock Park': None, 'House on Park Avenue, Weehawken': None, 'House on Boulevard East, West New York': None, 'Row house on 60th Street, West New York': None, 'Gateway Plaza, North Bergen': None, 'RVR at Xchange': None, 'Harmon Cove Towers': None, 'House of 12 floors, North Bergen': None, 'Office building of 11 floors, Secaucus': None, 'Office building of 12 floors, Secaucus': None, 'House of 10 floors, West New York': None, 'Building of 8 floors, Secaucus': None, 'Jersey City Medical Center': None, 'Building of 10 floors, Jersey City': None, 'Loft building of 9 floors, Jersey City': None, 'Loft building of 6 floors, Jersey City': None, 'Loft building of 6 floors, Weehawken': None, 'House of 6 floors, North Bergen': None, 'House of 13 floors, West New York': None, 'House of 17 floors, Union City': None, 'Ventilation building, Weehawken': None, 'House of 12 floors, West New York': None, 'School of 6 floors, Jersey City': None, 'Office building of 6 floors, Secaucus': None, 'House of 9 floors, Weehawken': None, 'House of 15 floors, Union City': None, 'House of 14 floors, West New York': None, 'Office building of 14 floors, Jersey City': None, 'House of 12 floors, Union City': None, 'Building of 10 floors, West New York': None, 'Loft building of 10 floors, Jersey City': None, 'Office building of 8 floors, Guttenberg': None, 'Office building of 12 floors, North Bergen': None, 'Building of 11 floors, Jersey City': None, 'House of 13 floors, Secaucus': None, 'School of 5 floors, Union City': None, 'House of 6 floors, Weehawken': None, 'Loft building of 4 floors, Jersey City': None, 'Building of 12 floors, North Bergen': None, 'Office building of 8 floors, Secaucus': None, 'House of 10 floors, North Bergen': None, 'Loft building of 4 floors, Hoboken': None, 'House of 8 floors, Union City': None, 'Building of 9 floors, West New York': None, 'House of 10 floors, Union City': None, 'Office building of 8 floors, Jersey City': None, 'Office building of 7 floors, Jersey City': None, 'Building of 7 floors, Hoboken': None, 'House of 7 floors, West New York': None, 'Building of 8 floors, Jersey City': None, 'Office building of 7 floors, Union City': None, 'Loft building of 7 floors, Jersey City': None, 'House of 10 floors, Hoboken': None, 'House of 8 floors, West New York': None, 'Building of 8 floors, Union City': None, 'Office building of 7 floors, North Bergen': None, 'House of 11 floors, Weehawken': None, 'Office building of 6 floors, Hoboken': None, 'House of 11 floors, West New York': None, 'House of 7 floors, Secaucus': None, 'House of 8 floors, Secaucus': None, 'House of 9 floors, Secaucus': None, 'House of 9 floors, Guttenberg': None, 'House of 8 floors, North Bergen': None, 'Building of 6 floors, West New York': None, 'Office building of 5 floors, Union City': None, 'Office building of 6 floors, West New York': None, 'Building of 9 floors, Hoboken': None, 'House of 7 floors, Union City': None, 'Office building of 6 floors, Weehawken': None, 'Building of 6 floors, Hoboken': None, 'House of 7 floors, North Bergen': None, 'House of 6 floors, Union City': None, 'Office building of 5 floors, Jersey City': None, 'House of 6 floors, Jersey City': None, 'Building of 5 floors, Union City': None, 'House of 7 floors, Guttenberg': None, 'House of 8 floors, Weehawken': None, 'Office building of 5 floors, Secaucus': None,
    # second hundred (pushed later the same night)
    '489 State Street': None,
    '77 Sands Street': 1962,
    '67 Livingston Street': 1987,
    '241 Atlantic Avenue': None,
    'City Tech, Voorhees Hall (186 Jay Street)': None,
    'University Towers, 122 Ashland Place': 1958,
    '277 Flatbush Avenue Extension': 2026,
    '220 Water Street': None,
    'University Towers, 175 Willoughby Street': 1958,
    'University Towers, 191 Willoughby Street': 1958,
    '35 Jay Street': 2024,
    'Stonewall House (112 St Edwards Street)': 2021,
    '168 Montague Street': 1910,
    '190 Willoughby Street': 1929,
    '291 Livingston Street': 1920,
    '135 Plymouth Street': None,
    '216 Duffield Street': 2007,
    'Ingersoll Houses': 1939,
    'Brooklyn Academy of Music (30 Lafayette Avenue)': None,
    '163 Willoughby Street': 2026,
    '191 South 3rd Street': None,
    '331 South 3rd Street': None,
    'Astral Apartments (184 Franklin Street)': None,
    '200 Franklin Street': 1949,
    '390 Wythe Avenue': None,
    '185 South 4th Street': 2005,
    'Greenpoint Savings Bank (807 Manhattan Avenue)': None,
    '110 South 8th Street': 2007,
    '367 Wythe Avenue': 2012,
    'Russian Orthodox Cathedral of the Transfiguration': None,
    '25-34 Jackson Avenue': 2024,
    '45-19 Davis Street': 2024,
    'Tata Innovation Center, 11 East Loop Road': None,
    'Bloomberg Center, Cornell Tech, 2 West Loop Road': None,
    '45-18 Court Square': None,
    '42-15 Crescent Street': 1955,
    '25-19 43rd Avenue': None,
    'Verizon Executive Education Center, 2 East Loop Road': 2020,
    '136-21 Latimer Place': None,
    '41-42 College Point Boulevard': None,
    'The Lively': None,
    'Jersey City City Hall': None,
    'Residence Inn Jersey City': None,
    'Building of 9 floors, Jersey City': None,
    'Building of 12 floors, Jersey City': None,
    'House of 7 floors, Jersey City': None,
    'Lofts on Washington Street, Jersey City': None,
    'Building of 7 floors, Jersey City': None,
    'The Park Hamilton': None,
    'Garage, Jersey City': None,
    'House of 12 floors, Jersey City': None,
    'Holland Tunnel, New Jersey river ventilation building': None,
    'Building of 6 floors, Jersey City': None,
    'VINE': None,
    'Building of 10 floors, Weehawken': None,
    'Harlow': None,
    'Observer Plaza': None,
    'House of 7 floors, Hoboken': None,
    'House of 9 floors, Hoboken': None,
    'House of 12 floors, Hoboken': None,
    'Loft building of 5 floors, Hoboken': None,
    'House at the end of 15th Street, Hoboken': None,
    'Garage, Hoboken': None,
    'Observer Park': None,
    'Fox Hill Gardens, Hoboken': None,
    'Columbian Towers': None,
    'Office building of 8 floors, Hoboken': None,
    'Building of 10 floors, Hoboken': None,
    'Zephyr Lofts': None,
    'House of 11 floors, Hoboken': None,
    'Building of 8 floors, Hoboken': None,
    'House of 6 floors, Hoboken': None,
    'Office building of 5 floors, Hoboken': None,
    # first hundred
    'Tower on Tillary Street': 2026,
    'Be at Schermerhorn (189 Schermerhorn Street)': 1900,
    '205 State Street': 2003,
    'City Tech, Namm Hall (300 Jay Street)': 1920,
    'The Addison (225 Schermerhorn Street)': 2009,
    '399 Sands Street (Brooklyn Navy Yard)': 2016,
    '130 Livingston Street': 1989,
    '125 Court Street': 2005,
    'Bridgeview Tower (189 Bridge Street)': 2006,
    '47 Willoughby Street': 2024,
    '345 Adams Street (Brooklyn Edison)': 1960,
    '385 Flatbush Avenue Extension (LIU Paramount)': 1929,
    '85 Adams Street (Beacon Tower)': 2006,
    '395 Flatbush Avenue Extension': None,
    '101 Fleet Place': 2024,
    '5 River Park': 2021,
    '110 Court Street': 1999,
    '9 MetroTech Center': 1996,
    '40 Flatbush Avenue Extension': 1915,
    '257 Gold Street': 2009,
    '25 Elm Place': None,
    'Tower on Bridge Street': 2025,
    '38 Flatbush Avenue': None,
    '11 MetroTech Center': None,
    'Hudson Avenue Generating Station': None,
    '300 Schermerhorn Street': 2013,
    '85 St Edwards Street': None,
    '165 Willoughby Street': 2026,
    '222 Duffield Street': 2007,
    '65 Willoughby Street': None,
    '34 North 7th Street': 2008,
    '135 North 7th Street': 2009,
    '11 Broadway': 2010,
    'Williamsburg Wharf': 2026,
    '475 Kent Avenue': 1911,
    '31 Porte Plaza': None,
    '146 South 4th Street': 2011,
    'Bedford Gardens': 1974,
    '525 Bedford Avenue': None,
    'Tower on Union Avenue': 2020,
    'Brooklyn Navy Yard, Building 292': None,
    'Moxy Williamsburg (353 Bedford Avenue)': 2022,
    '30-25 Queens Boulevard': None,
    '25-17 Queens Plaza North': 2024,
    '41-42 24th Street': None,
    '24-01 44th Road': 2005,
    '44-41 Purves Street': 2016,
    '45-40 Vernon Boulevard': 2026,
    '46-30 Center Boulevard': 2008,
    '41-17 Crescent Street': 2007,
    '24-01 Queens Plaza North': None,
    '41-21 28th Street': 1923,
    '23-10 41st Avenue': 2015,
    '43-14 Queens Street': 2024,
    '8 North Loop Road': 2017,
    '43-12 Hunter Street': None,
    '112-09 Queens Boulevard': 1983,
    'The Pinnacle, 112-01 Queens Boulevard': 1991,
    '107-24 71st Road': 2005,
    '110-20 71st Road': 1956,
    '110-50 71st Road': 1957,
    'Sky View Parc': None,
    'The Grand at Sky View Parc': None,
    '42-23 Union Street': None,
    '133-25 37th Avenue': None,
    '133-38 Sanford Avenue': 2005,
    '33-71 Prince Street': 2025,
    '134-37 35th Avenue': 2021,
    '130-30 31st Avenue': None,
    '35-14 146th Street': None,
    '36-17 Parsons Boulevard': 1997,
    '18 Park': None,
    'House of 9 floors, Jersey City': None,
    'Loft building of 8 floors, Jersey City': None,
    'House of 16 floors, Jersey City': None,
    'Gull’s Cove I': None,
    'House of 14 floors, Jersey City': None,
    'House of 8 floors, Jersey City': None,
    'House of 13 floors, Jersey City': None,
    'Loft building of 5 floors, Jersey City': None,
    'Gull’s Cove II': None,
    'Canopy by Hilton Jersey City': None,
    'Clermont Cove': None,
    'Cast Iron Lofts': None,
    'Newport Centre, Jersey City': None,
    'Lackawanna Center': None,
    'House of 15 floors, Jersey City': None,
    'Unico Towers': None,
    'House of 11 floors, Jersey City': None,
    'Office building of 6 floors, Jersey City': None,
    'House of 10 floors, Jersey City': None,
    'Lincoln Harbor': None,
    'House of 15 floors, Hoboken': None,
    'House of 13 floors, Hoboken': None,
    'House of 7 floors, Weehawken': None,
    '700 Grove Street': None,
    'Hoboken University Medical Center': None,
    'House of 9 floors, Union City': None,
    'Building of 11 floors, Hoboken': None,
    'House of 8 floors, Hoboken': None,
}


def hexed(c): return ''.join(f'{min(255, max(0, round(255 * float(v) ** (1 / 2.2)))):02x}' for v in c)


def toned(h, f): return ''.join(f'{min(255, max(0, round(int(h[i:i + 2], 16) * f))):02x}' for i in (0, 2, 4))


def own(name, year):
    """A front of its own by rule (made up): see the note above."""
    import zlib
    def make(b):
        area = {}
        for s, p in b.faces:
            n = np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0); l = np.linalg.norm(n)
            if s and STYLES[s][2] != 3 and l and abs(n[2]) < .3 * l: area[s] = area.get(s, 0) + l
        if not area: return
        r = STYLES[max(area, key=area.get)]; wall, glass = hexed(r[8:11]), hexed(r[16:19]); glassy = (r[5] - r[4]) * (r[7] - r[6]) > .55; state = [zlib.crc32(name.encode())]
        def pick(*o): state[0] = state[0] // 7 + 3; return o[state[0] % len(o)]
        high = top_of(b); y = year or (2012 if glassy else 1960); foot = pick(5.2, 5.2, 9.6) if high > 40 else pick(4.6, 5.2)
        if glassy:
            base = (foot, pick('3b3f42', '8f887a', toned(wall, .7), '6f5a4b')) if pick(1, 1, 0) else None; top = (pick(6., 7.5), toned(wall, .8), dict(kind='solid')) if high > 60 and pick(1, 0) else None
            curtain(glass, wall, pick(1.2, 1.5, 1.8, 2.4), None, y=pick((.18, .98), (.28, .98), (.36, .96)), spandrel=pick(None, toned(wall, .8), toned(glass, 1.5)), kind=pick('strips', 'strips', 'bands'), base=base, top=top)(b)
        else:
            old = y < 1945; n = pick(1, 2, 2, 3) if old else pick(1, 1, 2, 3); bay0 = now(b)[0]; bay = None if n == 1 else round(min(max(bay0 * n * .8, 3.2 if n == 2 else 4.6), 7.), 1)
            sill = pick('a79f90', toned(wall, 1.15), toned(wall, .8), None); base = (None if old else foot, pick('a39c8d', '8f887a', toned(wall, .75), '3b3f42' if not old else 'b5ae9f')) if pick(1, 1, 1, 0) else None
            top = (pick(7., 8.), pick(None, toned(wall, 1.12), 'a79f90')) if old and high > 30 and pick(1, 0) else None; cap = (pick('b5ae9f', toned(wall, 1.2), 'a39c8d'), pick(1., 1.3)) if old else ((pick('4a4d50', toned(wall, .7)), .7) if pick(1, 0) else None)
            corner = (pick(1.2, 1.6, 2.), wall) if pick(1, 0, 0) else None
            gap = pick(.14, .3, .45); win = None if n == 1 else min(pick(1.1, 1.25, 1.4), round((.86 * bay - (n - 1) * gap) / n, 2))
            more = dict(n=n, win=win, gap=gap, x=pick((.27, .73), (.22, .78), (.3, .7)), y=pick((.24, .8), (.3, .78), (.2, .84)) if old else pick((.28, .84), (.2, .9), (.32, .8)),
                        sill=sill, glass=glass, deep=pick(.2, .3, .4), base=base, top=top, cap=cap); kept = list(b.faces)
            try: masonry(wall, bay, None, corner=corner, **more)(b)
            except AssertionError: b.faces = kept; masonry(wall, bay, None, **more)(b)   # a wall too low for plain corners
    return make


SEEN = {n: ('nothing: made up by rule (job 201)', '', 'everything but the wall colour and the shape: grouping of windows, foot, top, cornice', own(n, y)) for n, y in SEEN_YEARS.items()}


# job 256: older buildings in Brooklyn and Queens that still had a stock front; each from its tax photograph of the 1980s (colour, how windows stand, foot and cornice; widths and tones by eye)
AFTER = {
    'Kiely Hall, Queens College': (TAX, 'cream concrete with level rows of windows, four floors', GUESS, loft('b5ae98', bay=5.6, win=1.5, y=(.32, .82))),
    'Hotel St. George tower': (TAX, 'a pale painted front with large windows in threes', GUESS, loft('b4b0a4', bay=5.4, win=1.45)),
    '51 Clark Street (Hotel St. George)': (TAX, 'a pale painted front with large windows in threes', GUESS, loft('b4b0a4', bay=5.4, win=1.45)),
    '60 Pineapple Street': (TAX, 'a pale painted front with large windows in threes', GUESS, loft('b4b0a4', bay=5.4, win=1.45)),
    'Academic Complex, City Tech': (TAX, 'white panels between upright ribs and hardly a window on the long side', GUESS, masonry('bcbab2', 4.2, None, x=(.44, .56), y=(.2, .8), deep=.2)),
    '480 Albany Avenue': (TAX, 'grey-brown brick with single windows, five floors', GUESS, masonry('7d7262', 3., None, x=(.3, .7), y=(.3, .78))),
    '2475 West 16th Street': (TAX, 'red-brown brick with balconies one above the other', GUESS, decks('7d5645')),
    '2483 West 16th Street': (TAX, 'red-brown brick with balconies one above the other', GUESS, decks('7d5645')),
    'HERO (24-16 Queens Plaza South)': (TAX, 'buff brick over shops, windows in threes between piers, a strong cornice', GUESS, loft('a08e6c', bay=5.2, win=1.3, base=(4.5, '8d7d62', dict(floor=4.5, y=(.08, .84))), cap=('ab9a78', 1.3))),
    '135 Ocean Parkway': (TAX, 'a grey slab with balconies in level bands', GUESS, decks('8f8d86')),
    '2920 West 21st Street': (TAX, 'grey concrete with narrow upright windows', GUESS, masonry('97948b', 3.4, None, x=(.36, .64), y=(.2, .82), deep=.3)),
    '29 Ryerson Street': (TAX, 'white concrete with level bands of windows', GUESS, loft('b9b5a8', bay=6., win=1.7, y=(.3, .84))),
    'Whitman Houses': (TAX, 'dark red-brown brick with single windows', GUESS, plain('6f4d40')),
    'Gowanus Houses': (TAX, 'red-brown brick with single windows', GUESS, plain('7a5546')),
    '61-15 160th Street': (TAX, 'a slim grey tower with balconies at the corners', GUESS, decks('8d8a82')),
    '37 North Elliott Place': (TAX, 'dark brown brick with single windows, thirteen floors', GUESS, plain('5e4a3d')),
    '265 Gold Street': (TAX, 'a white loft with large windows', GUESS, loft('bbb7ab', bay=5.6, win=1.6)),
    'Ravenswood Houses': (TAX, 'buff brick on some houses and brown on others; drawn buff, single windows', GUESS, plain('a48d68')),
    "St. Augustine's School (48 Park Place)": (TAX, 'grey stone with large windows in groups and pointed doorways', GUESS, masonry('8d8778', 5.4, None, n=3, win=1.3, gap=.2, y=(.2, .84), deep=.4, base=(4.5, '8a8475'))),
    '160 Columbia Heights': (TAX, 'orange-buff brick over a white stone foot', GUESS, masonry('b08f58', 3.2, None, x=(.28, .72), y=(.28, .78), base=(4., 'b9b5a8'))),
    '161 Henry Street': (TAX, 'red-brown brick with pale stone bands at the foot and under a heavy cornice', GUESS, masonry('7a5142', 3., None, x=(.28, .72), y=(.24, .8), sill='a89f8c', base=(7.5, 'a89f8c'), top=(4., 'a89f8c'), cap=('5e5347', 1.5))),
    '285 Schermerhorn Street': (TAX, 'tan brick with single windows under pale lintels, nine floors', GUESS, masonry('9a8562', 3., None, x=(.3, .7), y=(.26, .8), sill='b3ab98', cap=('a39472', 1.))),
    'Liberty View Industrial Plaza (850 Third Avenue)': (TAX, 'a white concrete frame filled with large workshop windows', GUESS, loft('b9b4a4', bay=6.4, win=1.8, y=(.26, .88))),
    '4312 Second Avenue': (TAX, 'a white concrete frame with tall windows in groups', GUESS, loft('bab6aa', bay=6., win=1.6, y=(.22, .88), cap=('c0bcb0', 1.2))),
    '14th Regiment Armory (1402 Eighth Avenue)': (TAX, 'red-brown brick with round-arched windows over a stone foot', GUESS, masonry('6b5144', 3.6, None, x=(.32, .68), y=(.24, .82), deep=.4, base=(3., '8a7c6a'), cap=('5f483c', 1.))),
    '23rd Regiment Armory (1322 Bedford Avenue)': (TAX, 'dark red brick and brownstone with narrow windows', GUESS, masonry('6b473b', 3.8, None, x=(.34, .66), y=(.24, .8), deep=.4, base=(4., '6a5a4c'), cap=('5f4034', 1.))),
    '13th Regiment Armory (357 Marcus Garvey Boulevard)': (TAX, 'grey-brown brick with narrow windows in groups, battlements', GUESS, masonry('7a6c59', 4.4, None, n=2, win=.7, gap=.4, y=(.24, .82), deep=.4, cap=('857762', 1.2))),
    '100 Imlay Street (New York Dock Building)': (TAX, 'pale grey concrete with square windows in a net', GUESS, masonry('aaa79d', 4.4, None, x=(.2, .8), y=(.3, .8), deep=.3)),
    'Kingsbrook Hospital (585 Schenectady Avenue)': (TAX, 'brown brick in level bands between white bands of windows', GUESS, ribbons('7d6450')),
    '883 Classon Avenue': (TAX, 'pale stone with large windows in groups and a cornice', GUESS, loft('b4b0a2', bay=5.6, win=1.5, cap=('bcb8aa', 1.3))),
    '5112 Second Avenue': (TAX, 'buff concrete with wide workshop windows, four floors', GUESS, loft('a89c7c', bay=6.2, win=1.8, y=(.28, .86))),
    'John Jay High School (227 Seventh Avenue)': (TAX, 'tan-brown brick with white stone bands and corners over a white stone foot', GUESS, masonry('85705a', 4.6, None, n=2, win=1.3, gap=.3, y=(.22, .84), base=(4.5, 'b9b5a6'), cap=('b9b5a6', 1.3))),
    'Kings County Hospital (451 Clarkson Avenue, 2)': (TAX, 'brown brick with windows in upright strips', GUESS, masonry('75604e', 3.2, None, x=(.24, .76), y=(.16, .88), sill='645243', deep=.3)),
    '340 40th Street': (TAX, 'orange-red brick with white stone trim and large windows in groups, a white foot', GUESS, masonry('9a6040', 5., None, n=3, win=1.25, gap=.15, y=(.22, .84), base=(4., 'c0bcb0'), cap=('c0bcb0', 1.3))),
    '475 Marcy Avenue': (TAX, 'buff concrete with large workshop windows', GUESS, loft('ada283', bay=6., win=1.7)),
    '4915 Tenth Avenue': (TAX, 'a dark grey slab with narrow windows beside a white end wall', GUESS, masonry('4e4c4b', 3., None, x=(.34, .66), y=(.2, .82), deep=.3)),
    '610 Henry Street': (TAX, 'tan brick with large many-paned windows', GUESS, loft('99855f', bay=5., win=1.4, y=(.26, .84))),
    '62 18th Street': (TAX, 'a white painted loft with large many-paned windows', GUESS, loft('bdbab0', bay=5.6, win=1.65)),
    'Abraham Lincoln High School (2800 Ocean Parkway)': (TAX, 'buff brick, long and low, windows in groups', GUESS, masonry('a08c68', 5., None, n=3, win=1.3, gap=.15, y=(.24, .82))),
    '859 Classon Avenue': (TAX, 'pale limestone with tall windows between piers, dark panels between the floors', GUESS, curtain('2c3236', 'b5b1a4', 3.6, None, x=(.3, .7), y=(.3, .98), spandrel='3d4a44', shine=.05, base=(4.5, 'b5b1a4'), cap=('bdb9ac', 1.4))),
    '508 Pacific Street': (TAX, 'a white painted loft, four floors', GUESS, loft('bfbdb4', bay=5.4, win=1.5)),
    '925 Carroll Street': (TAX, 'pale grey-buff brick with windows in threes, five floors', GUESS, masonry('aaa28e', 5., None, n=3, win=1.25, gap=.15, y=(.24, .82))),
    'William E. Grady High School (25 Brighton 4th Road)': (TAX, 'white panels above level bands of windows', GUESS, ribbons('bdbbb3')),
    'Bush Terminal, 42nd Street': (TAX, 'buff concrete with level bands of windows', GUESS, loft('a89d80', bay=6., win=1.75, y=(.3, .86))),
    '5801 Fort Hamilton Parkway': (TAX, 'grey-brown brick with single windows, six floors', GUESS, masonry('76695a', 3.4, None, x=(.28, .72), y=(.26, .8))),
    '4301 Fort Hamilton Parkway': (TAX, 'grey-buff brick with windows in groups and a white stone doorway', GUESS, masonry('9a917c', 5., None, n=3, win=1.2, gap=.18, y=(.24, .82), base=(4., 'b3ae9f'))),
    '498 Fulton Street': (TAX, 'a cream stone front with level rows of small windows', GUESS, masonry('b3aa90', 3.4, None, x=(.2, .8), y=(.36, .72), base=(5., 'a89f86', dict(bay=5., floor=5., x=(.06, .94), y=(.06, .88))))),
    'Higgins Hall, Pratt Institute': (TAX, 'dark red brick with round-arched windows at the ground and gables', GUESS, masonry('6f463a', 3.4, None, x=(.3, .7), y=(.24, .8), deep=.4, base=(4.5, '6a4338', dict(floor=4.5, y=(.1, .84))))),
    '49 Flatbush Avenue Extension': (TAX, 'a white concrete frame with level bands of greenish windows, nine floors', GUESS, loft('bab7ab', bay=6.4, win=1.85, y=(.3, .88), glass='34423e')),
    '540 Bedford Avenue': (TAX, 'dark brown brick with tall windows in white frames', GUESS, masonry('54443a', 4.2, None, n=3, win=.9, gap=.12, y=(.1, .9), sill='c0beb6', deep=.2)),
    '3913 Second Avenue': (TAX, 'a brown concrete frame with workshop windows', GUESS, loft('8a7860', bay=6., win=1.7)),
    '87 Bay 49th Street': (TAX, 'dark brown brick with single windows', GUESS, plain('5c493d')),
    '467 Court Street': (TAX, 'orange-red brick with single windows and a pointed doorway', GUESS, masonry('955a42', 3.2, None, x=(.32, .68), y=(.24, .8), deep=.3)),
    '1075 Ocean View Avenue': (TAX, 'grey-buff brick with windows in groups, five floors', GUESS, masonry('9c9480', 5., None, n=3, win=1.25, gap=.15, y=(.24, .84), base=(4., 'aaa493'))),
    '205 Bushwick Avenue': (TAX, 'dark brown brick with large windows in groups, pale stone trim and battlements', GUESS, masonry('5a473b', 5.2, None, n=3, win=1.3, gap=.15, y=(.22, .84), sill='a39a86', cap=('a39a86', 1.))),
    '2929 West 2nd Street': (TAX, 'a pale cream front with single windows', GUESS, masonry('b8ad9a', 3.2, None, x=(.28, .72), y=(.26, .8))),
    '34 West End Avenue': (TAX, 'brown brick with level bands of windows in the middle and a blank tower at the end', GUESS, ribbons('7a6450', y=(.34, .78))),
    'Shore Theater (1301 Surf Avenue)': (TAX, 'cream stone with round-arched windows on the second floor, single windows above and a cornice', GUESS, masonry('b5ad98', 3., None, x=(.3, .7), y=(.24, .8), base=(8., 'b0a893', dict(bay=3.6, floor=4., x=(.2, .8), y=(.1, .86))), cap=('bcb4a0', 1.4))),
    '5 Delavan Street': (TAX, 'red-brown brick, four floors of windows close together over arches at the ground', GUESS, masonry('7a5444', 2.6, None, x=(.24, .76), y=(.24, .82), base=(4., '74503f', dict(floor=4., y=(.1, .82))))),
    '47 Hall Street': (TAX, 'white concrete with level bands of windows from end to end', GUESS, ribbons('bcbab1')),
    'Clark Lane (52 Clark Street)': (TAX, 'tan-brown brick with single windows', GUESS, masonry('8a7355', 3., None, x=(.3, .7), y=(.26, .8), base=(4.5, 'a39a86'))),
    'Red Hook Stores, north': (TAX, 'dark brown brick with rows of arched openings behind iron shutters', GUESS, masonry('5e4a3c', 3.6, None, x=(.3, .7), y=(.2, .84), glass='1f2022', deep=.5)),
    'Red Hook Stores (480 Van Brunt Street)': (TAX, 'dark brown brick with rows of arched openings behind iron shutters', GUESS, masonry('5e4a3c', 3.6, None, x=(.3, .7), y=(.2, .84), glass='1f2022', deep=.5)),
    '129 51st Street': (TAX, 'brown brick with a few small windows high up', GUESS, masonry('7c6249', 5., None, x=(.4, .6), y=(.5, .8))),
    '81 Prospect Street': (TAX, 'cream concrete with windows in bands between piers', GUESS, loft('b8b09a', bay=5.6, win=1.55, y=(.28, .84))),
    '78 Hudson Avenue': (TAX, 'a pale painted front with single windows', GUESS, masonry('b5b6b4', 3., None, x=(.32, .68), y=(.26, .78))),
    'Sunset Park Court House (4201 Fourth Avenue)': (TAX, 'grey limestone with columns before tall windows', GUESS, masonry('8e8a7e', 3.8, None, x=(.3, .7), y=(.14, .86), deep=.7, base=(3., '8a867a'), cap=('97938a', 1.5))),
    'Packer Collegiate Institute, east wing': (TAX, 'red-brown brick with windows in pairs', GUESS, masonry('7a5142', 4.4, None, n=2, win=1.1, gap=.3, y=(.24, .82))),
    '110 Bridge Street': (TAX, 'cream terra cotta with wide windows in threes and great arches under the cornice', GUESS, loft('b9b39f', bay=6., win=1.6, y=(.2, .88), cap=('c0baa6', 1.4))),
    '200 Hicks Street': (TAX, 'dark brown brick over two floors of white stone, white corners', GUESS, masonry('54433a', 3., None, x=(.3, .7), y=(.24, .8), sill='b9b5a8', base=(7., 'b9b5a8'), cap=('5e4d43', 1.2))),
    '325 Gold Street': (TAX, 'a white concrete frame with large windows', GUESS, loft('bcb9ad', bay=5.6, win=1.6, y=(.22, .88))),
    'Alhambra Apartments (500 Nostrand Avenue)': (TAX, 'brown-buff brick and stone with bay windows and gables', GUESS, masonry('84705a', 3.4, None, n=2, win=.95, gap=.3, y=(.22, .82), sill='a09480', deep=.4, base=(4.5, '7c6b58'))),
    'Williamsburg Houses': (TAX, 'buff brick with a pale concrete band at every floor, windows in pairs', GUESS, masonry('938970', 4.2, None, n=2, win=1.15, gap=.2, y=(.3, .78), sill='b5b0a0', top=(1., 'b5b0a0'))),
    '390 Kent Avenue': (TAX, 'orange-red brick, low, with one long band of windows', GUESS, ribbons('9a5f42', y=(.3, .72))),
    'Center for Brooklyn History (128 Pierrepont Street)': (TAX, 'red brick and terra cotta with tall round-arched windows', GUESS, masonry('8a4f3c', 3.6, None, x=(.28, .72), y=(.14, .86), deep=.5, cap=('7c4635', 1.5))),
    'Beth Elohim, school house': (TAX, 'pale limestone, five floors, round-arched windows on the fourth', GUESS, masonry('b3ad9c', 3.4, None, x=(.3, .7), y=(.24, .82), base=(4.5, 'aaa493'), cap=('bab4a3', 1.3))),
    'The Montague (103 Montague Street)': (TAX, 'red-buff brick over white stone floors with bay windows', GUESS, masonry('96684e', 3.6, None, n=3, win=.8, gap=.12, y=(.2, .84), base=(8., 'bdbab0', dict(n=3, bay=3.6)))),
    'Heights Casino (75 Montague Street)': (TAX, 'buff brick with a stepped gable and round-arched windows', GUESS, masonry('a48c62', 3.6, None, x=(.32, .68), y=(.22, .82), deep=.4, base=(4., '9c855d'))),
    '78th Precinct (65 Sixth Avenue)': (TAX, 'pale limestone over a ground floor of arches, a broad cornice', GUESS, masonry('aaa594', 3., None, x=(.3, .7), y=(.24, .82), base=(5., 'a49f8e', dict(floor=5., x=(.24, .76), y=(.1, .86))), cap=('b3ae9d', 1.5))),
    'Ansonia warehouse (445 12th Street)': (TAX, 'tan brick, five floors, windows in pairs', GUESS, masonry('917c58', 4.2, None, n=2, win=1.15, gap=.3, y=(.24, .82))),
    'Childs Restaurant building (3052 West 21st Street)': (TAX, 'white stucco with an arcade of round arches', GUESS, masonry('c4c0b4', 5., None, x=(.16, .84), y=(.08, .78), glass='3a3632', deep=.8)),
    'South Brooklyn Savings Bank (130 Court Street)': (TAX, 'pale limestone in rusticated courses with tall round-arched windows and a cornice', GUESS, masonry('aba695', 4.6, None, x=(.3, .7), y=(.16, .82), deep=.6, cap=('b5b0a0', 1.6))),
    '235 Park Avenue': (TAX, 'a white painted loft with rows of windows', GUESS, loft('bebcb4', bay=4.8, win=1.3)),
    '784 Henry Street': (TAX, 'buff brick sheds with hardly a window', GUESS, masonry('9c8a62', 6., None, x=(.42, .58), y=(.45, .75))),
    'Congregation Beth Elohim (274 Garfield Place)': (TAX, 'pale limestone with columns and a dome', GUESS, masonry('b5b0a0', 4., None, x=(.3, .7), y=(.14, .84), deep=.7, cap=('bdb8a8', 1.4))),
    'Public School 71K (119 Heyward Street)': (TAX, 'red brick with white stone bands and tall windows in threes', GUESS, masonry('95503c', 4.6, None, n=3, win=.9, gap=.2, y=(.2, .86), sill='c0bcb0', base=(3.5, '6e6a62'), cap=('7a4333', 1.2))),
    '744 Clinton Street': (TAX, 'buff brick sheds with hardly a window', GUESS, masonry('a08d63', 6., None, x=(.42, .58), y=(.45, .75))),
    '112 26th Street': (TAX, 'buff brick, low, with dark bands and few windows', GUESS, masonry('a08a5e', 5., None, x=(.36, .64), y=(.4, .8))),
    'Imperial Apartments (1198 Pacific Street)': (TAX, 'buff brick and pale stone with round towers and arched windows', GUESS, masonry('8f7d5e', 3.4, None, n=2, win=.9, gap=.3, y=(.22, .82), sill='a59c88', deep=.4, base=(4.5, '8a7a62'))),
    'Imperial Apartments, west wing': (TAX, 'buff brick and pale stone with round towers and arched windows', GUESS, masonry('8f7d5e', 3.4, None, n=2, win=.9, gap=.3, y=(.22, .82), sill='a59c88', deep=.4, base=(4.5, '8a7a62'))),
}


# job 256, second part: from the city's list of landmark buildings (lpc.csv: style, materials, years), from the tax photograph of a twin, or from memory and marked so
LPCLIST = 'the city list of landmark buildings (style, materials, years)'
SISTER = 'the tax photograph of a sister building beside it'
AFTER2 = {
    'The Standish (171 Columbia Heights)': (LPCLIST, 'a brick hotel of 1903', 'red-brown brick over a pale stone foot with a cornice: from memory', masonry('7d5645', 3., None, x=(.3, .7), y=(.24, .8), sill='a89f8c', base=(7., 'b3ad9c'), cap=('a89f8c', 1.4))),
    '2 Montague Terrace': (LPCLIST, 'a classical brick apartment house of 1927', 'red-brown brick, a limestone foot, windows alone and in pairs: by eye', masonry('7a5546', 4.2, None, n=2, win=1.05, gap=.4, y=(.26, .8), base=(6.5, 'b3ad9c'), cap=('a89f8c', 1.2))),
    '68 Remsen Street': (LPCLIST, 'a brick apartment house of 1929', 'brown-red brick over a stone foot: by eye', masonry('76574a', 4., None, n=2, win=1.05, gap=.4, y=(.26, .8), base=(4.5, 'aaa493'))),
    '184 Joralemon Street': (LPCLIST, 'Beaux-Arts offices of 1909 to 1911, brick and limestone', 'buff brick between a limestone foot and top: by eye', masonry('a08e6e', 3., None, x=(.28, .72), y=(.24, .82), base=(8., 'b3ad9c'), top=(4., 'b3ad9c'), cap=('bab4a3', 1.4))),
    '41 Clark Street': (LPCLIST, 'a brick hotel of 1899, part of the Hotel St. George', 'red brick with pale stone bands: by eye', masonry('84584a', 3., None, x=(.3, .7), y=(.24, .8), sill='a89f8c', base=(4.5, 'a89f8c'), cap=('a89f8c', 1.2))),
    'Sears Roebuck (2307 Beverley Road)': (LPCLIST, 'Art Deco, 1932, concrete faced with limestone and cast stone', 'pale stone piers with few upright windows and a tower: from memory', masonry('b5af9e', 5., None, x=(.38, .62), y=(.16, .86), deep=.4, base=(5., 'aca696', dict(bay=5., floor=5., x=(.1, .9), y=(.08, .84))))),
    "Girls' High School (475 Nostrand Avenue)": (LPCLIST, 'Victorian Gothic, 1885 to 1886, brick and brownstone', 'tall windows in pairs, the tone', masonry('7a4f40', 4.2, None, n=2, win=.95, gap=.3, y=(.18, .86), sill='6a5142', deep=.4, base=(3.5, '6a5142'), cap=('5f483c', 1.3))),
    '1 Hoyt Street': (LPCLIST, 'Art Deco, 1924 to 1925, Indiana limestone over a steel frame (A. I. Namm & Son)', 'wide windows between stone piers', loft('b3ad9c', bay=5.6, win=1.5, y=(.26, .86), cap=('bab4a3', 1.3))),
    'Ulmer Brewery (81 Beaver Street)': (LPCLIST, 'American round-arch style, 1885, brick with a brick cornice', 'red brick with round-arched windows: tone by eye', masonry('7d5142', 3.4, None, x=(.3, .7), y=(.2, .84), deep=.4, cap=('6f4638', 1.2))),
    'Flatbush Town Hall (35 Snyder Avenue)': (LPCLIST, 'Victorian Gothic, 1875, red brick with buff stone over rusticated granite', 'pointed windows in pairs', masonry('844e3c', 3.8, None, n=2, win=.9, gap=.3, y=(.2, .86), sill='b0a078', deep=.4, base=(2.5, '8a8780'), cap=('b0a078', 1.))),
    'The Mohawk (379 Washington Avenue)': (LPCLIST, 'Beaux-Arts, 1903 to 1904, rusticated limestone and brick', 'red brick over two limestone floors, bay windows: by eye', masonry('7d5645', 3.6, None, n=2, win=1., gap=.3, y=(.22, .82), sill='b3ad9c', base=(7., 'b3ad9c'), cap=('b3ad9c', 1.5))),
    'Pavilion Theater (188 Prospect Park West)': (LPCLIST, 'neo-Renaissance, 1928, brick with cast stone', 'buff brick with few arched windows: by eye', masonry('9c8a68', 4.6, None, x=(.36, .64), y=(.3, .84), deep=.4, base=(4.5, 'b0aa98', dict(floor=4.5, x=(.12, .88), y=(.06, .82))))),
    'Friends Meeting House (110 Schermerhorn Street)': (LPCLIST, 'Greek Revival, 1857, red brick with a wooden cornice', 'tall windows, white cornice', masonry('84503e', 3.2, None, x=(.3, .7), y=(.14, .86), deep=.3, cap=('c0bcb0', 1.))),
    'Montauk Club (25 Eighth Avenue)': (LPCLIST, 'Venetian Gothic, 1889 to 1891, brownstone, brick and terra cotta', 'orange-brown brick over a brownstone floor, arched windows in groups', masonry('8f6a4a', 4.4, None, n=3, win=.8, gap=.2, y=(.2, .86), sill='a0805c', deep=.5, base=(4., '6a5142'), cap=('a0805c', 1.4))),
    'Old American Can Factory (232 Third Street)': (LPCLIST, 'American round-arch style, 1884, brick in several colours', 'red brick with round-arched windows close together', masonry('7d5142', 2.8, None, x=(.26, .74), y=(.2, .84), sill='4a403a', deep=.4)),
    'Pratt Institute Library': (LPCLIST, 'Renaissance Revival, 1896, red brick and brownstone', 'tall round-arched windows', masonry('84503e', 3.8, None, x=(.28, .72), y=(.14, .86), sill='6a5142', deep=.5, base=(3., '6a5142'), cap=('6a5142', 1.2))),
    "St. Peter's Hospital (274 Henry Street)": (TAX, 'red-brown brick with round-arched windows (the photograph of 380 Henry Street, the same group)', 'widths', masonry('7a5142', 3.2, None, x=(.3, .7), y=(.2, .84), deep=.4)),
    'Industry City, Building 2': (SISTER, "a cream concrete frame with rows of workshop windows, as on Bush Terminal's other lofts", 'widths, the tone', loft('b3ab94', bay=6., win=1.75, y=(.28, .86))),
    'Industry City, Building 3': (SISTER, "a cream concrete frame with rows of workshop windows, as on Bush Terminal's other lofts", 'widths, the tone', loft('b3ab94', bay=6., win=1.75, y=(.28, .86))),
    'Industry City, Building 4': (SISTER, "a cream concrete frame with rows of workshop windows, as on Bush Terminal's other lofts", 'widths, the tone', loft('b3ab94', bay=6., win=1.75, y=(.28, .86))),
    'Industry City, Building 5': (SISTER, "a cream concrete frame with rows of workshop windows, as on Bush Terminal's other lofts", 'widths, the tone', loft('b3ab94', bay=6., win=1.75, y=(.28, .86))),
    'Industry City, Building 6': (SISTER, "a cream concrete frame with rows of workshop windows, as on Bush Terminal's other lofts", 'widths, the tone', loft('b3ab94', bay=6., win=1.75, y=(.28, .86))),
    'Industry City, Building 7': (SISTER, "a cream concrete frame with rows of workshop windows, as on Bush Terminal's other lofts", 'widths, the tone', loft('b3ab94', bay=6., win=1.75, y=(.28, .86))),
    'Industry City, Building 19': (SISTER, "a cream concrete frame with rows of workshop windows, as on Bush Terminal's other lofts", 'widths, the tone', loft('b3ab94', bay=6., win=1.75, y=(.28, .86))),
    'Industry City, Building 20': (SISTER, "a cream concrete frame with rows of workshop windows, as on Bush Terminal's other lofts", 'widths, the tone', loft('b3ab94', bay=6., win=1.75, y=(.28, .86))),
    'Bush Terminal, 41st Street': (SISTER, 'a pale concrete frame with rows of windows, as on its twin', 'widths, the tone', loft('aba695', bay=6., win=1.7, y=(.3, .84))),
    'Bush Terminal, 4201 First Avenue': (SISTER, 'a pale concrete frame with rows of windows, as on its twin', 'widths, the tone', loft('aba695', bay=6., win=1.7, y=(.3, .84))),
    '160 Imlay Street (New York Dock Building)': (SISTER, 'a pale concrete frame with rows of windows, as on its twin', 'widths, the tone', loft('aba695', bay=6., win=1.7, y=(.3, .84))),
    'Red Hook Houses': (MEM, '', 'red-brown brick with single windows: from memory', plain('7a5546')),
    'Coney Island Houses': (MEM, '', 'red-brown brick with single windows: from memory', plain('7a5546')),
    'Rochdale Village': (MEM, '', 'red-brown brick with single windows: from memory', plain('7a5546')),
    '9 Prospect Park West': (MEM, '', 'a prewar apartment house of buff brick over a limestone foot, windows alone and in pairs: from memory', masonry('a08e6e', 4.2, None, n=2, win=1.05, gap=.4, y=(.26, .8), base=(6.5, 'b3ad9c'), cap=('b3ad9c', 1.2))),
    '27 Prospect Park West': (MEM, '', 'a prewar apartment house of buff brick over a limestone foot, windows alone and in pairs: from memory', masonry('a08e6e', 4.2, None, n=2, win=1.05, gap=.4, y=(.26, .8), base=(6.5, 'b3ad9c'), cap=('b3ad9c', 1.2))),
    '35 Prospect Park West': (MEM, '', 'a prewar apartment house of buff brick over a limestone foot, windows alone and in pairs: from memory', masonry('a08e6e', 4.2, None, n=2, win=1.05, gap=.4, y=(.26, .8), base=(6.5, 'b3ad9c'), cap=('b3ad9c', 1.2))),
    '545 Prospect Place': (MEM, '', 'a prewar apartment house of buff brick over a limestone foot, windows alone and in pairs: from memory', masonry('a08e6e', 4.2, None, n=2, win=1.05, gap=.4, y=(.26, .8), base=(6.5, 'b3ad9c'), cap=('b3ad9c', 1.2))),
    '565 Prospect Place': (MEM, '', 'a prewar apartment house of buff brick over a limestone foot, windows alone and in pairs: from memory', masonry('a08e6e', 4.2, None, n=2, win=1.05, gap=.4, y=(.26, .8), base=(6.5, 'b3ad9c'), cap=('b3ad9c', 1.2))),
}

TABLE = {**BROOKLYN, **BROOKLYN2, **QUEENS, **JERSEY, **MORE, **NEXT, **AFTER, **AFTER2, **{n: v for n, v in SEEN.items() if n not in NEXT and n not in MORE and n not in BROOKLYN and n not in BROOKLYN2 and n not in QUEENS and n not in JERSEY}}


GLASSED = {'10 Jay Street'}   # a side of these was rebuilt in glass and drawn so before: it stays (job 187)


def fronted(all_):
    """Called by build.py after single(): every building of the table gets its front. A name that is not there is told, not passed over."""
    import re
    by = {}; n = 0
    for b in all_: by.setdefault(b.name, []).append(b); by.setdefault(re.sub(r' \(\d+\)$', '', b.name), []).append(b)
    for name, (_, _, _, make) in TABLE.items():
        if name not in by: print('fronts_east: not found:', name); continue
        for b in {id(b): b for b in by[name]}.values():
            glass = [(s, p) for s, p in b.faces if name in GLASSED and STYLES[NAMES[s] if isinstance(s, str) else s][11] > .3]
            if glass: b.faces = [q for q in b.faces if not any(q[1] is p for _, p in glass)]
            make(b); b.faces += glass; b.thrifty = False; n += 1
    print(n, 'fronts east of Manhattan and in New Jersey,', len(MINE), 'styles')


def notes():
    """The list for the README of the team: python3 tools/icons/fronts_east.py"""
    return '\n'.join(f'- **{name}**. Looked up in: {a}.' + (f' Seen: {seen}.' if seen else '') + f' Guessed: {guess}.' for name, (a, seen, guess, _) in TABLE.items())


def buildings(): return []


if __name__ == '__main__': print(notes())
