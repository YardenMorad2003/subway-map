"""Fronts one recognizes in the Bronx, on Staten Island and in Newark (job 138).

The buildings here were drawn before (uptown*.py, stepped.py, last.py, newark.py, jersey_steps.py and others): their shapes stay. This file only gives their walls
what was seen of the real front: the colour of the brick or concrete, windows alone or in bands, balconies in stacks or in level bands, a stone foot, a cornice.
build.py calls fronted() right after fronts_east.fronted(), whose recipes are used here.

Every entry says where its front was looked up:
  TAX     the city's tax photograph of the 1980s (https://80snyc.bdon.org, a small video still: enough for the colour, the foot and how windows and balconies are grouped)
  LOC     a photograph in the Library of Congress (https://www.loc.gov/pictures/, Camilo José Vergara's and Paul Rudolph's collections), with its number
  LIST    the materials in the Landmarks Preservation Commission's list of designated buildings
  MEM     memory alone, no photograph at hand that day: take those as a guess
In all of them widths of windows, heights of floors and the exact colours are by eye. No photograph is kept here or on the map.
"""
import numpy as np

import kit
from kit import NAMES, STYLES
from rhythm import ruled, spread
from fronts_east import S, solid, masonry, curtain, apartments, loft, front, now, top_of, windowed, ends, capped, GLASS, MINE

TAX = "the city's tax photograph of the 1980s"
LOC = 'a photograph in the Library of Congress, '
LIST = "the Landmarks Commission's list of designated buildings"
MEM = 'memory'

# What walls send back of the light (see map-true-wall-colors): never the colour of a photo in the sun
LIME, PALE, SOOT, BUFF, TAN, RED, BROWN, DARK, WHITE, GREY, CONCRETE = 'a39c8d', 'b5ae9f', '8f887a', 'a5957a', '9a8468', '8a5a47', '6f5443', '54443a', 'c6c2b6', '8e8b84', '938d82'
ORANGE, CREAM, YELLOW, UMBER, WINE = '9c6b4c', 'b9b19c', 'ad9c74', '5f4a3b', '74483d'


def stacks(wall, slab=None, bay=None, every=3, wide=3.8, glass=GLASS, base=None, cap=None, x=(.3, .7), y=(.26, .78), sill=None, **k):
    """A block of flats with balconies one above the other: after every `every` bays of windows a strip `wide` metres across with a balcony on each floor
    (a pale slab edge and parapet `slab` below a dark opening). Narrow walls stay plain."""
    def make(b):
        bay0, f = now(b); w = bay or bay0; shaft = S(wall, glass, sill, bay=round(w, 2), floor=round(f, 2), x=x, y=y, deep=.22, **k)
        balc = S(slab or wall, '1f2326', slab or wall, bay=wide, floor=round(f, 2), x=(.04, .96), y=(.38, .93), kind='bands', deep=.9, gloss=.5, vary=.6)
        unit = [(every * w, shaft), (wide, balc)]; cols = lambda width: spread(width, [(every * w / 2, shaft)], unit[::-1][:1] + unit[:1], [(every * w / 2, shaft)]) if width > 2 * every * w + wide else shaft
        rows = []
        if base: rows.append((base[0], S(base[1], '23272a', bay=round(2 * w, 2), floor=base[0] / max(1, round(base[0] / 4.2)), x=(.1, .9), y=(.08, .86), deep=.5)))
        rows.append((999, cols)); front(b, rows, cap=cap)
    return make


def banded(wall, glass=GLASS, y=(.4, .88), bay=1.6, base=None, cap=None, deep=.5, **k):
    """Level bands from end to end: balconies or ribbon windows between strips of concrete or brick."""
    def make(b):
        f = now(b)[1]; shaft = S(wall, glass, wall, bay=bay, floor=round(f, 2), x=(.03, .97), y=y, kind='bands', deep=deep, gloss=.6, **{**dict(vary=.6), **k}); rows = []
        if base: rows.append((base[0], S(base[1], '23272a', bay=4.2, floor=base[0] / max(1, round(base[0] / 4.5)), x=(.12, .88), y=(.06, .88), deep=.6)))
        rows.append((999, shaft)); front(b, rows, cap=cap)
    return make


def ribbed(wall, slot='6d6a63', bay=3.4, **k):
    """Walls of ribbed concrete block with narrow upright windows, one above the other like a slot."""
    return masonry(wall, bay, None, x=(.36, .64), y=(.12, .9), sill=slot, deep=.55, vary=.3, **k)


def grid(wall, bay=2.2, x=(.25, .75), y=(.2, .8), deep=.7, **k):
    """A frame of concrete with a deep window in each field."""
    return masonry(wall, bay, None, x=x, y=y, deep=deep, **k)


def flats(wall, base=PALE, cap=None, n=1, **k):
    """An apartment house of the 1920s and 30s: brick over a pale foot of one tall storey, a band under the roof."""
    return masonry(wall, k.pop('bay', None), None, n=n, win=k.pop('win', None), x=k.pop('x', (.3, .7)), y=k.pop('y', (.24, .78)), deep=.25, base=(4.6, base, dict(x=(.24, .76), y=(.18, .84), deep=.35)) if base else None, cap=cap or (PALE, .9), **k)


def halves(left, right):
    """Two fronts side by side on every wall wider than 14 m: a tower faced in two materials."""
    def make(b):
        f = now(b)[1]; a = S(left[0], left[1], left[0], bay=2.8, floor=round(f, 2), x=(.2, .8), y=(.24, .84), deep=.3); c = S(right[0], right[1], right[0], bay=1.5, floor=round(f, 2), x=(.03, .97), y=(.3, .95), kind='bands', deep=.2, shine=.3, gloss=.9)
        front(b, [(999, lambda w: [(w / 2, a), (w / 2, c)] if w > 14 else a)])
    return make


TINTS = {}


def tinted(colour, also=1.45, trim=None):
    """The building keeps the windows it was drawn with; its walls get the colour that was seen. Styles whose wall colour is near the one worn by most of the wall follow (each of red, green and blue
    within a factor `also`), ledges and sills go with them unless `trim` gives their colour; glass, roofs and trim of another colour stay."""
    def make(b):
        area = {}
        for s, p in b.faces:
            n = np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0); l = np.linalg.norm(n)
            if s and l and abs(n[2]) < .3 * l: area[s] = area.get(s, 0) + l
        if not area: return
        was = np.maximum(np.array(STYLES[max(area, key=area.get)][8:11]), 1e-3); to = np.array(kit.rgb(colour)); new = {}
        for s in area:
            r = STYLES[s]; c = np.maximum(np.array(r[8:11]), 1e-3)
            if np.abs(np.log(c / was)).max() > np.log(also): continue
            if (s, colour, trim) not in TINTS:
                q = list(r); q[8:11] = [round(float(v), 4) for v in np.clip(to * (c / was) ** .5, .004, 1)]; q[12:15] = kit.rgb(trim) if trim else [round(float(v), 4) for v in np.clip(np.array(q[8:11]) * (np.array(r[12:15]).sum() / c.sum()), .004, 1)]
                if not q[3] and q[2] != 3: q[3] = -1
                TINTS[s, colour, trim] = len(STYLES); NAMES[f'bronx tint {len(TINTS)}'] = len(STYLES); STYLES.append(q)
            new[s] = TINTS[s, colour, trim]
        b.faces = [(new.get(s, s), p) for s, p in b.faces]
    return make


# ---------------------------------------------------------------------------------------------------------------------------------
# name on the map: (where it was looked up, what was seen there, what is a guess, the front)
V = lambda n: LOC + f'Vergara collection, vrg {n}'

TOWERS = {
    'Tracey Towers, 20 West Mosholu Parkway South': (LOC + 'Paul Rudolph archive, pmru 13889; ' + TAX, 'pale grey ribbed concrete block on rounded shafts, curved balconies between them', 'the slots of windows, widths',
        ribbed('a39e93')),
    'Tracey Towers, 40 West Mosholu Parkway South': (LOC + 'Paul Rudolph archive, pmru 13889; ' + TAX, 'pale grey ribbed concrete block on rounded shafts, curved balconies between them', 'the slots of windows, widths',
        ribbed('a39e93')),
    'The Promenade (150 West 225th Street, Marble Hill)': (TAX, 'a slab of red-brown brick, balconies one above the other', 'widths', stacks('7c5445', 'a8a092')),
    '2600 Netherland Avenue': (TAX, 'a pale tower with balconies at the corners', 'widths, the tint', stacks('b4b0a4', 'bdb9ad', every=4)),
    'Keith Plaza, 2475 Southern Boulevard': (TAX, 'a pale concrete tower, every floor a level band of balconies and windows', 'widths', banded('b3aea2')),
    'Tilden Towers II (801 Tilden Street)': (TAX, 'tan brick with pale level bands of balconies', 'widths', stacks('9d8a6c', 'b6b0a0', every=2, wide=5.2)),
    'Twin Parks South East, 2111 Southern Boulevard': (TAX, 'a dark brown tower with level bands', 'widths', banded('5b4a3d', y=(.42, .86), bay=1.8)),
    'Highbridge House (1131 Ogden Avenue)': (TAX, 'a pale beige slab with windows in level bands', 'widths', banded('b0a792', y=(.45, .85), deep=.25)),
    'Russian Mission residence (355 West 255th Street)': (TAX, 'a white tower', 'single windows in white panels, widths', apartments('c0bcb0', x=(.28, .72), y=(.3, .8))),
    '3800 Waldo Avenue': (TAX, 'grey-brown brick with balconies one above the other', 'widths', stacks('75665a', '9d978b')),
    'North Central Bronx Hospital (3424 Kossuth Avenue)': (TAX, 'dark brown brick in strong blocks with few, level windows', 'widths', banded('58483c', y=(.5, .82), bay=2.4, deep=.4)),
    'Morrisania Air Rights, 3125 Park Avenue (29 floors)': (V('12764'), 'slabs of brown brick, a pale line of concrete at every floor, windows side by side between the lines', 'widths',
        masonry('50463d', 2.9, None, x=(.2, .8), y=(.3, .82), sill='9a9184', deep=.25)),
    'Morrisania Air Rights, 3073 Park Avenue (23 floors)': (V('12764'), 'slabs of brown brick, a pale line of concrete at every floor, windows side by side between the lines', 'widths',
        masonry('50463d', 2.9, None, x=(.2, .8), y=(.3, .82), sill='9a9184', deep=.25)),
    'Adee Tower (3000 Bronx Park East)': (TAX, 'brown brick, single windows, balconies at the corners', 'widths', stacks('6f5a49', '8f887a', every=5)),
    '801 Neill Avenue': (TAX, 'buff brick, balconies one above the other at the corners', 'widths', stacks('a8956f', 'b3ac9b', every=4)),
    'Castle Hill Houses, 625 Castle Hill Avenue': (TAX, 'towers of red-brown brick with single windows', 'widths', apartments('7b5647')),
    'The Whitehall (3333 Henry Hudson Parkway)': (TAX, 'a pale tower, balconies across its whole width', 'widths', stacks('b7b3a7', 'c0bcb0', every=2, wide=5.)),
    '680 Tinton Avenue': (TAX, 'towers of brown brick with single windows', 'widths', apartments('705446')),
    '2661 Heath Avenue': (TAX, 'a dark brown brick tower', 'widths', apartments('5e4a3e', x=(.26, .72), y=(.3, .76))),
    'Skyview-on-the-Hudson, 5800 Arlington Avenue': (TAX, 'grey-buff slabs seen behind trees', 'balconies, widths', stacks('9b9280', 'b0aa9b', every=4)),
    'Skyview-on-the-Hudson, 5700 Arlington Avenue': (TAX + ' of 5800 Arlington Avenue', 'grey-buff slabs seen behind trees', 'balconies, widths', stacks('9b9280', 'b0aa9b', every=4)),
    'Skyview-on-the-Hudson, 5900 Arlington Avenue': (TAX + ' of 5800 Arlington Avenue', 'grey-buff slabs seen behind trees', 'balconies, widths', stacks('9b9280', 'b0aa9b', every=4)),
    '550 Cauldwell Avenue (1)': (TAX, 'a slab of red-tan brick', 'widths', apartments('8a6450')),
    '550 Cauldwell Avenue (2)': (TAX, 'a slab of red-tan brick', 'widths', apartments('8a6450')),
    '3777 Independence Avenue': (TAX, 'a grey-brown slab with balconies one above the other', 'widths', stacks('7a6d60', 'a19b8f')),
    '120 Gale Place': (TAX, 'blocks of dark red-brown brick', 'widths', apartments('6b4a3e')),
    '3611 Henry Hudson Parkway West': (TAX, 'orange-buff brick with balconies one above the other', 'widths', stacks('a98a62', 'b5ae9e')),
    '1276 Fulton Avenue': (TAX, 'brown brick over a pale foot', 'widths', flats('6f5546')),
}
for n in ('775 Concourse Village East', '779 Concourse Village East', '773 Concourse Village East', '784 Concourse Village West', '800 Concourse Village West', '780 Concourse Village West'):
    TOWERS['Concourse Village, ' + n] = (TAX + (' of 775 Concourse Village East' if n[:3] != '775' else ''), 'towers of orange-red brick, white balconies one above the other', 'widths', stacks('86604e', 'bcb8ad'))

COOP = ['Co-op City, Building 1 (chevron), 900 Baychester Ave', 'Co-op City, Building 10 (triple core), 120 Debs Pl', 'Co-op City, Building 11 (triple core), 120 Carver Loop', 'Co-op City, Building 12 (tower), 120 Casals Pl', 'Co-op City, Building 13 (tower), 100 Casals Pl', 'Co-op City, Building 14 (tower), 140 Casals Pl', 'Co-op City, Building 15 (chevron), 100 Aldrich St', 'Co-op City, Building 16 (chevron), 600 Baychester Ave', 'Co-op City, Building 17 (tower), 120 Alcott Pl', 'Co-op City, Building 18 (tower), 100 Alcott Pl', 'Co-op City, Building 19 (tower), 140 Alcott Pl', 'Co-op City, Building 2 (chevron), 900 Co-Op City Blvd', 'Co-op City, Building 20 (triple core), 120 Asch Loop', 'Co-op City, Building 21 (triple core), 120 Bellamy Loop', 'Co-op City, Building 22 (chevron), 120 Co-Op City Blvd', 'Co-op City, Building 23 (tower), 140 Benchley Pl', 'Co-op City, Building 24 (tower), 120 Benchley Pl', 'Co-op City, Building 25 (tower), 100 Benchley Pl', 'Co-op City, Building 26 (triple core), 2420 Hunter Ave', 'Co-op City, Building 27 (triple core), 120 Erdman Pl', 'Co-op City, Building 28 (triple core), 120 Einstein Loop N', 'Co-op City, Building 29 (triple core), 4220 Hutchinson River Pkwy E', 'Co-op City, Building 3 (chevron), 170 Dreiser Loop', 'Co-op City, Building 30 (chevron), 4100 Hutchinson River Pkwy E', 'Co-op City, Building 31 (chevron), 120 Erskine Pl', 'Co-op City, Building 32 (chevron), 4160 Hutchinson River Pkwy E', 'Co-op City, Building 33 (tower), 140 Elgar Pl', 'Co-op City, Building 34 (tower), 120 Elgar Pl', 'Co-op City, Building 35 (tower), 100 Elgar Pl', 'Co-op City, Building 4 (triple core), 120 Donizetti Pl', 'Co-op City, Building 5 (triple core), 120 Darrow Pl', 'Co-op City, Building 6 (tower), 140 De Kruif Pl', 'Co-op City, Building 7 (tower), 120 De Kruif Pl', 'Co-op City, Building 8 (tower), 100 De Kruif Pl', 'Co-op City, Building 9 (chevron), 120 Dreiser Loop']
for n in COOP:   # all 35 are of one design; the photographs show the towers of the north part
    TOWERS[n] = (TAX + 's of the garages at 100-16 and 99 Co-op City Boulevard, with the towers behind them', 'red-brown brick, paler upright strips from foot to roof', 'that the strips are balconies one above the other, widths', stacks('845a48', 'a79e90', every=3))

LISTED = {
    'Gould Memorial Library': (LIST + ' (limestone, Roman brick)', '', 'the yellow-buff of the Roman brick', tinted('a8976f')),
    'Philosophy Hall and the Hall of Fame, Bronx Community College': (LIST + ' (Roman brick, limestone)', '', 'the yellow-buff of the Roman brick', tinted('a8976f')),
    'Tremont Baptist Church': (LIST + ' (marble ashlar)', '', 'the pale grey of the marble', tinted('b0afaa')),
    'Kingsbridge Heights Community Center (old 50th Precinct)': (LIST + ' (granite, orange brick, limestone)', '', 'the tint of the orange brick', tinted('a0714f')),
}

CIVIC = {
    'Bronx Family and Criminal Court (215 East 161st Street)': (V('02345') + '; ' + TAX, 'white concrete, a deep upright window in every field of an even grid, the walls slope outward at the foot, a taller band of openings under the roof', 'widths',
        masonry('bdb9ad', 2.6, None, x=(.2, .8), y=(.3, .76), deep=.8, vary=.3, base=(5., 'b3afa3', dict(bay=4.8, floor=5., x=(.15, .85), y=(.1, .9), deep=1.)))),
    'Lewis Morris Apartments': (V('19116'), 'thirteen storeys of buff brick over two of limestone, single windows and pairs, stone bands, a lighter top with a cornice', 'widths',
        masonry('a8997c', 2.7, None, sill='97896e', base=(8.5, PALE, dict(bay=5.4, floor=4.25)), top=(7., 'b0a38a', dict(y=(.14, .84))), cap=('b9af9a', 1.3))),
    'Urban Horizons, the old Morrisania Hospital': (TAX, 'buff brick over a stone foot, round arches on the top floor, a cornice', 'widths',
        masonry('a69678', 3., None, sill='95876c', base=(5., PALE), top=(4.6, 'ac9d80', dict(floor=4.6, y=(.1, .88))), cap=('b5ab95', 1.1))),
    'Theodore Roosevelt High School (500 East Fordham Road)': (TAX, 'a long school of grey-buff brick with stone trim', 'windows in threes, widths',
        masonry('a09581', 7.2, None, n=3, win=1.5, gap=.25, y=(.2, .84), base=(4.8, PALE), cap=('b0a998', 1.1))),
    'Home of the Daughters of Jacob (Triboro Center)': (TAX, 'wings of tan brick round a middle tower', 'widths', masonry('a08c6c', 2.8, None, sill='8f7c60', base=(4.6, PALE), cap=('b3a993', 1.))),
}

SEEN = {   # walls corrected to the colour seen; the windows stay as they were drawn
    "St. Peter's Church, Westchester Square": (TAX, 'grey stone', 'the tint', tinted('777978')),
    'Church at 1343 Fulton Avenue': (TAX, 'a Gothic front of buff stone', 'the tint', tinted('a39780')),
    '2064 Mapes Avenue': (TAX, 'blocks of dark brown brick with level windows', 'widths', banded('4e453b', y=(.45, .82), bay=2.2, deep=.3)),
    'Evander Childs High School': (TAX, 'buff brick with stone trim', 'the tint', tinted('a39378')),
    'Woodycrest (American Female Guardian Society home)': (LIST + ' (grey brick, stone, terra cotta); ' + TAX, 'a pale grey-buff front', 'the tint', tinted('a09a8b')),
    'Walton High School': (TAX, 'a pale buff front with columns', 'the tint', tinted('a69b85')),
    'Saint Thomas Aquinas Church, Crotona Parkway': (TAX, 'grey-tan stone, two towers', 'the tint', tinted('938a7a')),
    "Saint Joseph's School for the Deaf": (TAX, 'dark red brick', 'the tint', tinted('7a4f42')),
    'Saint Theresa Church, Pelham Bay': (TAX, 'buff brick', 'the tint', tinted('a8966f')),
    'Third Baptist Church, Alexander Avenue': (TAX, 'buff brick with a tower', 'the tint', tinted('a4926f')),
    'Church at 746 Elton Avenue': (TAX, 'buff brick', 'the tint', tinted('a8966f')),
    'Corpus Christi Monastery, Hunts Point': (TAX, 'grey fieldstone', 'the tint', tinted('747674')),
    'Church at 3049 East Tremont Avenue': (TAX, 'a red front', 'the tint', tinted('8a4d40')),
    'Church at 596 City Island Avenue': (TAX, 'red brick, a white steeple', 'the tint', tinted('84564a')),
    'Church at 1801 Holland Avenue': (TAX, 'dark grey-brown stone', 'the tint', tinted('69675f')),
    'Church at 1885 University Avenue': (TAX, 'dark grey stone', 'the tint', tinted('666869')),
    'Church at 1201 Washington Avenue': (TAX, 'a pale, plastered front with a tower', 'the tint', tinted('b9b3a2')),
    'Public School 11, Highbridge': (LIST + ' (rough stone, red and buff brick); ' + TAX, 'an orange-buff front', 'the tint', tinted('a5855f')),
    'Highbridge Community Church': (LIST + ' (rock-faced gneiss, red sandstone); ' + TAX, 'dark grey stone', 'the tint', tinted('707271')),
    'Church at 1711 Haight Avenue': (TAX, 'orange-buff brick', 'the tint', tinted('a68862')),
    'Church at 3920 Paulding Avenue': (TAX, 'tan brick, a white cupola', 'the tint', tinted('97846a')),
    'Church at 1856 Hunt Avenue': (TAX, 'grey-green stone', 'the tint', tinted('747670')),
    'Lincoln Hospital': (V('15330') + ' (its entrance); ' + MEM, 'walls of red-brown brick', 'long level windows set deep, widths', banded('7b5445', y=(.42, .8), bay=2.6, deep=.5)),
}

NEWARK = {
    'Pavilion Apartments North': (V('15505'), 'a slab by Mies van der Rohe: a fine grid of pale aluminium, grey glass over pale panels below the sills', 'widths',
        curtain('4d585d', 'b3b2ab', 1.55, None, y=(.36, .95), spandrel='a4a59f', shine=.25, gloss=.85)),
    'Pavilion Apartments South': (V('15505'), 'a slab by Mies van der Rohe: a fine grid of pale aluminium, grey glass over pale panels below the sills', 'widths',
        curtain('4d585d', 'b3b2ab', 1.55, None, y=(.36, .95), spandrel='a4a59f', shine=.25, gloss=.85)),
    'Colonnade Apartments': (V('15505') + ' of its sister buildings; ' + MEM, 'the same grid of pale aluminium and grey glass', 'that it matches the Pavilion slabs in every part',
        curtain('4d585d', 'b3b2ab', 1.55, None, y=(.36, .95), spandrel='a4a59f', shine=.25, gloss=.85)),
    'One Washington Park': (V('15185'), 'a dark brown tower, narrow windows between upright piers from foot to roof', 'widths',
        masonry('54473d', 1.7, None, x=(.3, .7), y=(.08, .92), sill='3f3832', glass='2a2c2e', deep=.5, vary=.3)),
    'Iconiq 777': (V('20116'), 'one half faced in salmon-red panels with a grid of windows, the other half white floor bands and blue-green glass', 'which half faces where, widths', halves(('a06a55', '2d3338'), ('c3c2bb', '4f6a70'))),
}

KNOWN = {   # well-known enough to draw without a photograph at hand; still a guess
    'River Park Towers, 10 Richman Plaza': (MEM, '', 'towers of dark red-brown brick of large size with long upright runs of windows (Davis, Brody, 1975): from memory', masonry('6d4a3f', 3.2, None, x=(.22, .78), y=(.2, .86), sill='5c4037', deep=.35)),
    'River Park Towers, 20 Richman Plaza': (MEM, '', 'towers of dark red-brown brick of large size with long upright runs of windows (Davis, Brody, 1975): from memory', masonry('6d4a3f', 3.2, None, x=(.22, .78), y=(.2, .86), sill='5c4037', deep=.35)),
    'River Park Towers, 40 Richman Plaza': (MEM, '', 'towers of dark red-brown brick of large size with long upright runs of windows (Davis, Brody, 1975): from memory', masonry('6d4a3f', 3.2, None, x=(.22, .78), y=(.2, .86), sill='5c4037', deep=.35)),
    'River Park Towers, 16 to 30 Richman Plaza': (MEM, '', 'dark red-brown brick of large size: from memory', masonry('6d4a3f', 3.2, None, x=(.22, .78), y=(.2, .86), sill='5c4037', deep=.35)),
    'Bayley Seton Hospital': (TAX + ' (half hidden by trees); ' + MEM, 'a pale front behind trees', 'buff brick with upright piers, as hospitals of the 1930s have: from memory', masonry('a69879', 2.9, None, sill='96886c', base=(4.8, PALE), cap=('b4aa95', 1.))),
}

TABLE = {**TOWERS, **CIVIC, **SEEN, **LISTED, **NEWARK, **KNOWN}


def fronted(all_):
    """Called by build.py after fronts_east.fronted(): every building of the table gets its front. A name that is not there is told, not passed over."""
    by = {b.name: b for b in all_}; n = 0
    for name, (_, _, _, make) in TABLE.items():
        if name not in by: print('fronts_bronx: not found:', name); continue
        make(by[name]); by[name].thrifty = False; n += 1
    print(n, 'fronts in the Bronx, on Staten Island and in Newark,', len(MINE), 'styles with those of fronts_east')


def notes():
    """The list for the README of the team: python3 tools/icons/fronts_bronx.py"""
    return '\n'.join(f'- **{name}**. Looked up in: {a}.' + (f' Seen: {seen}.' if seen else '') + f' Guessed: {guess}.' for name, (a, seen, guess, _) in TABLE.items())


def buildings(): return []


if __name__ == '__main__': print(notes())
