"""New Jersey behind the waterfront, from Newark to Fort Lee: houses of 7 to 27 floors that stood there as one plain block over their whole lot, many of them too tall or too low.

jersey_more.json has the outlines (OpenStreetMap by way of Overture Maps) and, for two, the parts its volunteers drew. Wings, courts and steps are read by eye off New Jersey's own aerial photo of 2020, right to about two metres, because tall houses lean in it.
Heights are OpenStreetMap's where they fit the number of floors; else the floors times 2.9 m (the map had taken 3.67 m a floor for 23 towers that have no height on record). How high decks and lower wings are is a guess. Colours and windows after photographs, by eye. GUESS: no photograph was found, the wall is what is usual for such a house.
"""
import json
import os

from boroughs import W, bands, bare, brick, grid, panes, piers
from kit import Building, rect
from newark import ridge
from newer import raised
from ornament import spire

LIST = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'jersey_more.json')))


def make(name, *blocks): b = raised(name, name, *blocks, held=LIST); b.thrifty = True; return b


stone = grid('cfc4ae', '444e55', floor=4.4, bay=4.2, x=(.14, .86), y=(.12, .84), deep=.4); shed = bare('97999a'); red = brick('a5614a', '3b454c', floor=3., bay=3.2, x=(.22, .78), y=(.24, .82)); dark = grid('6d4a40', '3a4248', floor=3.6, bay=4., x=(.14, .86), y=(.14, .84), deep=.4)


def city():
    """Jersey City."""
    rust = grid('8d5342', '3e4950', floor=3.05, bay=3.4, x=(.14, .86), y=(.16, .88), deep=.4); lodge = grid('7c4a3e', '3e474d', floor=3.6, bay=3.4, x=(.12, .88), y=(.14, .88), deep=.45)
    pale, mid, grey = (grid(c, '3f4a50', floor=3.15, bay=2.9, x=(.14, .8), y=(.14, .88), deep=.45) for c in ('cbc7be', '98999a', '64696d')); mix = grid('b56e54', '6c8693', floor=3.2, bay=3.6, x=(.1, .9), y=(.14, .92), deep=.3); glass = panes('d5d6d2', '6d8a97', floor=3.2, bay=1.8, y=(.14, .95))
    dock = grid('c3bba9', '4a5358', floor=4.6, bay=6.4, x=(.1, .9), y=(.26, .88), deep=.4); office = bands('b9ab95', '444b50', floor=3.6, bay=3., y=(.34, .8)); buff = brick('b7936e', '3b444a', floor=3., bay=3., x=(.24, .76), y=(.24, .82)); slab = grid('b8b1a3', '414a50', floor=2.95, bay=3.6, x=(.1, .9), y=(.28, .9), deep=.6)
    out = [make('Cast Iron Lofts', (12.2, {3}, lodge), (21, (0, -30.5, 58.5, -23.5), lodge), (24.5, {2}, lodge), (82.3, {0}, [(16, lodge), rust]), (86, (-54, -24, -40, -10), shed), (61, {1}, [(16, lodge), rust]), (64.5, (26, 12, 46, 24), shed)),
           make('Pool deck of Trump Plaza', (21.5, 'lot', stone), (25.5, (17, -13, 28.5, 20), stone)),   # the map had a slab of 117 m here, the height of the towers on either side
           make('Lackawanna Center', (34.5, 'lot', dock), *((38, (x - 3.4, y - 3, x + 3.4, y + 3), dock) for x in range(-116, 120, 26) for y in (20.5, -20.5))),
           make('18 Park', (9, 'lot', stone), (37, (-65.5, -28.5, -48, 28.5), pale), (37, (-48, 11.5, 5, 28.5), pale), (37, (5, 11.5, 40, 28.5), mid), (37, (40, -28.5, 66, 28.5), grey), (40.5, (-28, 16, 14, 24), shed)),
           make('Gull’s Cove I', (13.5, 'lot', stone), (50, (-36.5, -21, -14, 23.5), mix), (54, (11, -21, 36.5, 23.5), [(44, mix), glass]), (47, (-14, 6, 11, 23.5), mix), (57.5, (16, -4, 26, 14), shed)),
           make('Gull’s Cove II', (8, 'lot', stone), (31, (-31, -21, -12, 22.5), mix), (31, (-12, -21, 28, -5), mix), (34, (-27, 2, -17, 16), shed)),
           make('460 Grand Street', (18.5, 'lot', mid), (52, (-29.5, -19.5, -10.5, 19.5), pale), (52, (-10.5, -4, -4, 14), pale), (55, (-22, -4, -12, 8), shed)),   # GUESS
           make('333 Grand Street', (42, 'lot', [(8.5, stone), (36, grid('a4604a', '4a5961', floor=3.1, bay=3.6, x=(.16, .84), y=(.18, .84), deep=.25)), grid('d2c6ae', '4a5961', floor=3.1, bay=3.6, x=(.16, .84), y=(.18, .84), deep=.25)])),
           make('House on Grand Street, Liberty Harbor', (14, 'lot', red), (29, (-41, -26, -22, 36), pale), (32.5, (-41, -26, -29, -13), pale)),   # GUESS
           make('House on Jersey Avenue, Liberty Harbor', (22, 'lot', red), (28.5, (-31.5, -28.5, 31.5, 2), red)),   # GUESS
           make('Hudson and Manhattan Railroad Powerhouse', (27, 'lot', W('87513f', '2f3335', bay=6.7, floor=13.5, x=(.27, .73), y=(.12, .84), deep=.7, gloss=.3)), (32, (-18.5, -32.5, -7, -23), bare('87513f'))),   # of 1908; its roof has been open for years
           make('The Park Hamilton', (27, 'lot', [(5, stone), red]), (33, (-20, -12.5, 17, 12.5), pale)), make('700 Summit Plaza', (32.5, 'lot', buff)),   # GUESS the second
           make('2 Journal Square Plaza', (9, 'lot', office), (36, [(-24.5, -36.5), (.4, -36.5), (.4, -27), (9, -27), (9, -18), (18, -18), (18, -10), (27, -10), (27, -1), (35.5, -1), (35.5, 26.5), (-24.5, 26.5)], office), (41, (-6, -4, 17, 19), shed)),
           make('Warehouse on Tenth Street, Jersey City', (33, 'lot', grid('cfcabd', '50585c', floor=4.2, bay=6.2, x=(.3, .7), y=(.4, .75), deep=.3)), (37, (18, -13, 26, -5), shed)),   # GUESS
           make('The Zenith', (28.5, 'lot', [(5, stone), grid('8f8c86', '46535a', floor=3.1, bay=3.2, x=(.14, .86), y=(.16, .88), deep=.35)]), (32, (-7, -3.5, 7, 6), shed)),   # GUESS
           make('Unico Towers', (38.5, 'lot', slab), (42.5, (-8, -3, 6, 8), shed)), make('Clermont Cove', (30, 'lot', buff), (33.5, (-9, -5, 14, 6), shed))]   # GUESS both
    return out


def hoboken():
    slate = grid('666f78', '47545c', floor=3.1, bay=3.2, x=(.2, .8), y=(.2, .86), deep=.3); gold = grid('ad9966', '4c5c63', floor=3.1, bay=4.4, x=(.34, .92), y=(.1, .94), deep=.35); lined = W('ae5f49', '3f484d', 'd0c8bb', gloss=.55, vary=.6, deep=.2, floor=3., bay=3.6, x=(.18, .82), y=(.26, .84)); green = bare('8aa79a')
    bay = panes('a3a9ab', '5f7c8a', floor=3.05, bay=1.7, y=(.12, .96)); rose = brick('b07f6c', '3e474c', floor=3., bay=3.2, x=(.2, .8), y=(.24, .82))
    return [make('700 Grove Street', (28.5, (-44.5, -2, -20.5, 34.5), red), (39.5, (-44.5, -16.5, 73.5, 7.5), red), (39.5, (-30, -17, -20, -8), bay), (43, (-24, -8, -12, 4), shed)),
            make('Harlow', (6, 'lot', stone), (28.5, (-30.5, -29.5, -12, 28), slate), (28.5, (12, -29.5, 31, 28), slate), (28.5, (-12, 11, 12, 30), slate), (36, [(-24, 15.5), (-15.5, 23.5), (-24, 31.5), (-32.5, 23.5)], bay), (36, [(22.5, 14), (32, 22.5), (22.5, 32), (13.5, 22.5)], bay)),
            make('VINE', (15.5, 'lot', dark), (36.5, (-30.5, -28.5, 28.5, 1.5), [(15.5, dark), gold]), (39.5, (-14, -14, 10, -6), shed)),
            make('Sky Club West', (52.5, 'lot', [(6, stone), lined]), (56, (-16, 3, -7, 9), shed), (56, (4, 3, 13, 9), shed)), make('Sky Club East', (52.5, 'lot', [(6, stone), lined]), (56, (-20, 3, -11, 9), shed), (56, (0, 3, 9, 9), shed)),
            make('The Skyline', (6.5, 'lot', stone), (46, (-29.5, -15.5, 21, 10), red), (49.5, (-22, -15.5, -12, 18), rose)), make('Observer Plaza', (6.5, 'lot', rose), (43, (-19, -20, 18, 9), rose), (46.5, (-8, -10, 8, 3), shed)),
            make('Zephyr Lofts', (30, 'lot', rose), (39, (-16.5, -10, 11, 12), rose), (42.5, (-8, -5, 7, 7), shed)),   # GUESS
            make('House at the end of 15th Street, Hoboken', (25, 'lot', red), (37.5, [(-36.5, 7), (-20, -7), (28.5, -7), (28.5, 15.5), (-36.5, 15.5)], red), (41, (-10, 1, 8, 10), shed)),
            make('Observer Park', (39, 'lot', [(34.5, rose), green]))]


def cliff():
    """Weehawken, Union City, West New York and North Bergen, along the river and on the cliff."""
    office = bands('b7a288', '3d464d', floor=3.05, bay=1.8, y=(.34, .86)); sand = grid('b3a08a', '465058', floor=3.1, bay=3.4, x=(.16, .84), y=(.16, .88), deep=.45); ash = grid('a59f95', '465158', floor=3.1, bay=3.2, x=(.18, .84), y=(.18, .88), deep=.4); tan = W('ab926a', '4b4d49', '8c897f', gloss=.8, floor=2.95, bay=6., x=(.2, .8), y=(.32, .86), deep=.7)
    pale = grid('c9c2b3', '4a5257', floor=2.95, bay=4.2, x=(.12, .88), y=(.3, .9), deep=.7); brown = brick('80614f', '3c4144', floor=2.85, bay=3.2, x=(.2, .8), y=(.28, .82))
    ring = lambda name, x0, y0, x1, y1, w, n, s, high, wall: make(name, (7, 'lot', stone), (high, (x0, y0, w, y1), wall), (high, (w, n, x1, y1), wall), (high, (w, y0, x1, s), wall))
    return [make('Lincoln Harbor', (6.1, {2}, stone), (31.5, {0}, office), (31.5, {1}, office), (36, (-57, -48, -31, 44), shed), (36, (20, -6, 41, 27), shed)),
            ring('RiversEdge at Port Imperial, north', -46.5, -33.5, 46.5, 33.5, -28, 15, -17, 33.5, sand), ring('RiversEdge at Port Imperial, south', -42.5, -31.5, 42.5, 31.5, -22, 13, -9, 30, sand), ring('The Estuary', -38.5, -32.5, 37.5, 32.5, -21, 11, -10, 23.5, ash),
            make('Westview Towers', (60, 'lot', tan), (65, (-9, -8, 7, 8), tan)), make('The Thread', (42, 'lot', [(5, stone), ash]), (46.5, (10, -1, 24, 11), shed)),   # GUESS the second
            make('Bella Vista', (67.5, 'lot', brown), (71, (-3, -9, 7, 2), brown)),   # GUESS
            make('Summit House', (9, 'lot', bare('aaa79f')), (38.5, (-59.5, -12.5, 3, 12.5), pale), (42, (-34, -4, -20, 6), shed))]   # GUESS


def slab(name, floors, wall, *boxes, foot=None, each=2.9):
    """A plain house: its lot up to the floors it has, and machine houses 3.5 m high on its roof."""
    top = round(floors * each + 2, 1); return make(name, (top, 'lot', [(4.5, foot), wall] if foot else wall), *((top + 3.5, box, shed) for box in boxes))


def more_city():
    """More of Jersey City and Hoboken."""
    buff = brick('b39a7a', '3f464b', floor=2.9, bay=3.3, x=(.2, .8), y=(.28, .82)); grey = grid('8e8d89', '465157', floor=3.1, bay=3.2, x=(.16, .84), y=(.18, .88), deep=.35); night = grid('55514e', '46525a', floor=3.2, bay=3.2, x=(.14, .86), y=(.16, .9), deep=.35); white = grid('cdc9bf', '49545b', floor=3., bay=3.2, x=(.16, .84), y=(.18, .88), deep=.35)
    terra = W('bfae90', '40464a', bay=9., floor=8., x=(.36, .64), y=(.3, .7), deep=.4)
    return [make('House on First Street, Powerhouse District, west', (40, 'lot', grey), (46, (-12, -9, 6, 12.5), white)), make('House on First Street, Powerhouse District, east', (41, 'lot', night), (44.5, (-6, -8, 8, 6), shed)),   # GUESS both
            slab('225 St. Pauls Avenue', 16, buff, (6, -6, 14, 4)), slab('201 St. Pauls Avenue', 16, buff, (6, -6, 16, 3)), slab('10 Huron Avenue', 15, buff, (4, -4, 14, 5)),
            make('Loew’s Jersey Theatre', (23, 'lot', terra)), slab('Columbian Towers', 16, grey, (-12, -5, -4, 5)), slab('Canopy by Hilton Jersey City', 9, night, (-9, -8, 9, 7), foot=stone, each=3.2),
            slab('Fox Hill Gardens, Hoboken', 11, red, (-5, -4, 5, 6)), slab('State Square', 12, white, (5, -3, 17, 5), foot=stone), make('The Beacon, link between two towers', (22, 'lot', red)),   # GUESS the link's height
            slab('Hoboken Grande', 11, red, (-6, -5, 8, 5)), slab('10 Church Towers', 10, red, (-16, -5, -6, 5)), slab('15 Church Towers', 10, red, (-4, -5, 6, 5)), slab('627 Summit Plaza', 18, buff, (10, -5, 18, 5)), slab('Jones Hall', 14, grey, (-4, -6, 6, 4)),
            make('The Lively', (21, 'lot', night), (32.5, (-18.5, -21.5, 3, 18), night), (36, (-12, -8, -2, 6), shed)), make('Lofts on Washington Street, Jersey City', (17, 'lot', red), (25, (-8, -15.5, 19.5, 15.5), red)), slab('Residence Inn Jersey City', 14, white, each=3.1, foot=stone)]   # GUESS the last three


def city_hall():
    """Jersey City's City Hall of 1896: a square of white stone with green copper roofs and a small tower at each corner. Its four wings stand round a court, which the photo shows from above."""
    b = make('Jersey City City Hall', (15.5, 'lot', W('cfcabb', '3c4448', bay=4.4, floor=4.9, x=(.3, .7), y=(.18, .82), deep=.6))); green, wall = bare('86a695'), bare('cfcabb')
    ridge(b, -20, 17, -23, -13, 15.5, 21.5, wall, green); ridge(b, -20, 17, 13, 23, 15.5, 21.5, wall, green); ridge(b, 17, 27, -18, 18, 15.5, 21.5, wall, green, along=False); ridge(b, -26, -18, -18, 18, 15.5, 21.5, wall, green, along=False)
    for x, y, w in ((-22, -20, 8), (-22, 21, 8), (13, -20, 7), (13, 21, 7), (23, 0, 13)): q = rect(x, y, w, w); b.prism(q, 15.5, 22, wall, False); spire(b, q, 22, 27.4, green)
    return b


def cliff_towers():
    """The towers on the cliff from Weehawken to Fort Lee, and three in the meadows."""
    tan = W('ab9a80', '474a49', '8f8b82', gloss=.8, floor=2.9, bay=5.6, x=(.18, .82), y=(.3, .88), deep=.7); pale = W('c4bdaf', '4a5257', gloss=.8, floor=2.9, bay=4.4, x=(.14, .86), y=(.3, .9), deep=.7); brown = W('86705d', '3f4346', gloss=.7, floor=2.9, bay=4., x=(.18, .82), y=(.28, .86), deep=.5); fins = piers('b3aea4', '3f484d', floor=2.9, bay=5.4, x=(.2, .94), y=(.16, .9), deep=.6)
    clay = brick('b58a66', '40474b', floor=2.9, bay=3.4, x=(.2, .8), y=(.28, .82)); dark = panes('5b5f61', '4a5a63', floor=2.9, bay=2.2, y=(.18, .94)); white = grid('c7c0b2', '49545b', floor=2.95, bay=3.4, x=(.14, .86), y=(.26, .88), deep=.5); glass = panes('8c9aa2', '577382', floor=3., bay=1.6, y=(.1, .97))
    out = [slab('Parkview Towers South', 24, tan, (-10, -4, 8, 5)), slab('Parkview Towers North', 24, tan, (-9, -4, 9, 5)), slab('House above James Braddock Park', 14, brown, (-4, -3, 6, 7)), slab('House on Park Avenue, Weehawken', 12, clay, (2, -4, 12, 5)),
           make('House on Boulevard East, West New York', (12, 'lot', white), (35, (-30.5, -18.5, 28.5, -4.5), white), (38.5, (-2, -15, 10, -7), shed)),
           slab('Cullum Tower', 17, pale, (-6, 4, 2, 12)), slab('One Hudson Park', 18, clay, (-16, -5, 8, 5)), slab('House of 13 floors, Guttenberg', 13, clay, (-7, 0, 1, 7)), slab('House of 21 floors, Edgewater cliff', 21, fins, (-18, -4, 14, 6)),
           slab('Mediterranean Towers West', 26, pale, (-20, -4, -14, 8)), slab('House of 17 floors, Fort Lee', 17, dark, (0, -6, 12, 2)), slab('House of 22 floors, Fort Lee, south', 22, brown, (-6, -4, 4, 6)),
           make('House of 22 floors, Fort Lee, north', (12, 'lot', stone), (66, (-28.5, -18.5, -3, 19.5), dark), (52, (-3, -10, 24.5, 19.5), dark)),   # GUESS how the two halves step
           make('Row house on 60th Street, West New York', (9.5, 'lot', clay)), slab('House of 15 floors, Hackensack', 15, dark, (-5, -3, 7, 3)), make('Gateway Plaza, North Bergen', (33, 'lot', bands('cbc7bc', '49545b', floor=3.6, bay=3., y=(.36, .82))), (37, (-6, 2, 6, 10), shed)),
           make('RVR at Xchange', (17, 'lot', white), (62, (4, -4, 32, 31), glass), (75, (12, -30, 44.5, -4), glass))]   # after pictures from the river; where on its lot the tower stands is a guess
    x, y, turn, lot, parts = LIST['Harmon Cove Towers']; low = bare('a59c8d')
    return out + [make('Harmon Cove Towers', (5.5, 'lot', low), *((h, {i}, brown if h > 12 else low) for i, (h, _) in enumerate(parts)))]


def water_tower():
    """The red water tower of 1883 in Weehawken: a brick shaft that widens above a row of small arches, where the tank stood, with a slim round tower at one corner. Height 53 m; the rest by eye."""
    x, y, turn, lot, _ = LIST['Weehawken Water Tower']; b = Building('Weehawken Water Tower', x, y, turn); b.thrifty = True; wall, plain, arches, green = W('a0563f', '2f3335', bay=5.2, floor=6.4, x=(.38, .62), y=(.3, .72), deep=.4, gloss=.4), bare('a0563f'), W('a0563f', '3d2a24', bay=1.1, floor=3., x=(.28, .72), y=(.05, .9), deep=.4, gloss=.1), bare('5d7a6c')
    b.prism(rect(0, 0, 10.4, 9.4), 0, 32, wall, False); b.loft([(32, rect(0, 0, 10.4, 9.4)), (33, rect(0, 0, 11.8, 10.8))], plain); b.prism(rect(0, 0, 11.8, 10.8), 33, 36, arches, False); b.prism(rect(0, 0, 11.8, 10.8), 36, 47, plain, False); b.prism(rect(0, 0, 12.5, 11.5), 47, 48.4, plain, bare('6d625a'))
    q = [(5.2 + 1.5 * c, 4.7 + 1.5 * s) for c, s in ((1, .4), (.4, 1), (-.4, 1), (-1, .4), (-1, -.4), (-.4, -1), (.4, -1), (1, -.4))]; b.prism(q, 30, 49.5, plain, False); spire(b, q, 49.5, 53, green); return b


def control_tower():
    """Newark Airport's control tower of 2003, 99 m high: a slim square shaft of sand-coloured concrete, an eight-sided deck and the glass cab on it. Plan off the aerial photo of 2020; at which height the shaft widens is by eye."""
    b = Building('Newark Airport control tower', -19662, -4155.5, 64.6); b.thrifty = True; sand, glass, rim = W('c3b498', '4a5358', bay=9.6, floor=6, x=(.42, .58), y=(.2, .7)), W('6d7a80', '3e5562', bay=2, floor=4.4, x=(.05, .95), y=(.05, .95), gloss=1), bare('c3b498')
    ring = lambda r: [(r * u, r * v) for u, v in ((1, .414), (.414, 1), (-.414, 1), (-1, .414), (-1, -.414), (-.414, -1), (.414, -1), (1, -.414))]
    b.prism(rect(0, 0, 9.6, 9.6), 0, 80, sand, False); b.loft([(74, ring(5)), (83, ring(9.4)), (88, ring(9.4))], rim); b.flat(ring(9.4), 88, None); b.loft([(88, ring(4.6)), (92.5, ring(5.6))], glass); b.prism(ring(5.4), 92.5, 95, rim, rim); b.beam((0, 0, 95), (0, 0, 99), .5, bare('e2e4e4')); return b


def newark():
    """Newark, East Orange and the airport's hotel."""
    tan = W('b7a68c', '43494b', gloss=.7, floor=2.9, bay=4.6, x=(.18, .82), y=(.28, .86), deep=.4); red = brick('a0583f', '3b4246', floor=3., bay=3.2, x=(.22, .78), y=(.26, .82)); orange = brick('b37351', '3f4548', floor=2.9, bay=3.2, x=(.2, .8), y=(.26, .82)); cream = grid('c3b8a4', '454e52', floor=2.9, bay=3.4, x=(.18, .82), y=(.28, .84), deep=.35)
    fins = piers('a8a49a', '3c4449', floor=3.5, bay=2.6, x=(.3, .9), y=(.1, .94), deep=.7); works = grid('d1cdc2', '505a5e', floor=4., bay=6., x=(.08, .92), y=(.24, .86), deep=.35); banded = W('8e6a52', '40474a', 'c5bcab', gloss=.7, floor=2.9, bay=3.8, x=(.12, .88), y=(.3, .86), deep=.5); hotel = grid('b9ad99', '434c51', floor=3.1, bay=3.8, x=(.22, .78), y=(.24, .8), deep=.35)
    low = bare('b3aa9b'); return [make('Newark Airport Marriott', (7, 'lot', low), (33, {0}, hotel), (33, {2}, hotel), (36, {1}, hotel)), make('Office block south of City Hall, Newark', (54, 'lot', [(6, stone), fins]), (58.5, (-30, -10, 30, 6), shed)),
        slab('University Square, Newark', 10, red, (8, 2, 18, 18)), slab('Forest Hill Towers South', 16, banded, (4, -5, 16, 5)), slab('Forest Hill Towers North', 16, banded, (-4, -4, 8, 8)), slab('St. James Tower', 21, cream, (-8, -4, 8, 4)), slab('Nevada Street Apartments', 19, cream, (-8, -5, 4, 3)),
        slab('Norman Towers', 16, tan, (-7, -4, 7, 10)), make('Parkway Lofts', (32, 'lot', works), (36, (-58, -14, -42, 6), works), (36, (32, -12, 43, 6), works)), slab('House of 15 floors, Branch Brook', 15, red, (-5, 0, 5, 14)), slab('House on First Avenue, Newark, north', 12, orange, (-8, -4, 6, 4)),
        slab('House on First Avenue, Newark, south', 12, orange, (-8, -4, 6, 4)), slab('Cosmo 440', 25, tan, (0, -5, 14, 5)), slab('Wesley Towers', 17, banded, (0, -5, 9, 4)), slab('Country Club Towers 1', 12, tan, (-6, -5, 6, 5)), slab('Country Club Towers 2', 19, tan, (-6, -6, 8, 4))]


def buildings(): return city() + hoboken() + cliff() + more_city() + [city_hall(), water_tower(), control_tower()] + cliff_towers() + newark()
