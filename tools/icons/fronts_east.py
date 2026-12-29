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
    corner: (width, colour) plain ends of each wall. bay and floor stay as the building was drawn if not given."""
    def make(b):
        bay0, floor0 = now(b); w, f = bay or bay0 * (n if n > 1 and not bay else 1), floor or floor0; shaft = S(wall, glass, sill, n=n, window=win, gap=gap, bay=round(w, 2), floor=round(f, 2), x=x, y=y, deep=deep, **k); rows = []; high = top_of(b)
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
    'One Pierrepont Plaza': (MEM, '', 'pale brick and granite with square windows of green glass and a green roof: from memory',
        masonry('a59d8f', 2.9, None, x=(.2, .8), y=(.26, .84), glass='34473f', deep=.2, base=(9., GRANITE), top=(8., '9b9486'), cap=('5d8676', 1.5))),
    '1 MetroTech Center (351 Jay Street)': (MEM, '', 'red-brown brick with pale stone bands and square windows: from memory',
        masonry('7d5645', 3., None, x=(.2, .8), y=(.28, .84), glass='2c3338', deep=.2, base=(9.5, GRANITE), cap=('a09a8e', 1.2))),
    '2 MetroTech Center (100 Myrtle Avenue)': (MEM, '', 'red-brown brick with square windows: from memory', masonry('7d5645', 3., None, x=(.2, .8), y=(.28, .84), glass='2c3338', deep=.2, base=(8., GRANITE))),
    '3 MetroTech Center': (MEM, '', 'red-brown brick with square windows: from memory', masonry('7d5645', 3., None, x=(.2, .8), y=(.28, .84), glass='2c3338', deep=.2, base=(8., GRANITE))),
    '4 MetroTech Center': (MEM, '', 'pale granite with bands of green glass: from memory', curtain('33463f', 'a8a49a', 1.5, None, y=(.34, .92), kind='bands', spandrel='a8a49a', shine=.1, base=(10., GRANITE))),
    'Brooklyn Renaissance Plaza': (MEM, '', 'red brick with pale bands and square windows: from memory', masonry('84584a', 2.9, None, x=(.2, .8), y=(.28, .84), sill='a39d90', deep=.2, base=(9., 'a39d90'))),
    '90 Sands Street': (MEM, '', 'buff brick with single windows: from memory', masonry('a59478', 2.9, None, x=(.24, .76), y=(.28, .8), deep=.2)),
    '11 Hoyt': (MEM, '', 'white concrete frames that swell out round every window: from memory; the swelling is not drawn, only the white frame and the deep glass',
        masonry('c4c2bb', 3.4, None, x=(.1, .9), y=(.14, .9), glass='2e363b', deep=.7, vary=.4)),
    'One Willoughby Square': (MEM, '', 'a net of deep blue glazed brick round large factory windows: from memory',
        masonry('33426a', 4.6, None, n=3, win=1.35, gap=.08, y=(.12, .92), glass='56626a', deep=.35)),
    'Brooklyn Point': (MEM, '', 'white frames, each round two floors of glass: from memory', masonry('c2c0b8', 3.6, None, x=(.08, .92), y=(.06, .94), glass='303a41', deep=.5, gloss=.85)),
}

TABLE = {**BROOKLYN}


def fronted(all_):
    """Called by build.py after single(): every building of the table gets its front. A name that is not there is told, not passed over."""
    by = {b.name: b for b in all_}; n = 0
    for name, (_, _, _, make) in TABLE.items():
        if name not in by: print('fronts_east: not found:', name); continue
        make(by[name]); by[name].thrifty = False; n += 1
    print(n, 'fronts east of Manhattan and in New Jersey,', len(MINE), 'styles')


def notes():
    """The list for the README of the team: python3 tools/icons/fronts_east.py"""
    return '\n'.join(f'- **{name}**. Looked up in: {a}.' + (f' Seen: {seen}.' if seen else '') + f' Guessed: {guess}.' for name, (a, seen, guess, _) in TABLE.items())


def buildings(): return []


if __name__ == '__main__': print(notes())
