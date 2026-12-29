"""Big buildings outside Manhattan that stood on the map as one block, their whole lot pulled up to the highest roof.

Those older than 2017 have the shape that the city's laser scan shows (mass.py; mass-stepped.json holds what was measured): outlines, steps and heights are real.
The younger ones, after the scan, are in stepped.json: the lot, and where OpenStreetMap's volunteers drew the parts of the house, those with their heights; else the plan is read by eye off the city's photo of 2024
and the lower heights are counted off photographs or guessed (GUESS). Colours and windows of all were read off photographs by eye or, marked GUESS, are what is usual for such a house. Never measured.
"""
import json
import os

import mass
from boroughs import W, bands, bare, brick, grid, panes, piers
from kit import Building
from midrise import KINDS, house
from newark import ridge
from newer import raised
from ornament import circle, dome, parapets

HERE = os.path.dirname(os.path.abspath(__file__)); LIST = json.load(open(HERE + '/stepped.json'))


def younger():
    draw = lambda name, *blocks: raised(name, name, *blocks, held=LIST); shed = bare('8d8c87'); out = []
    parts = lambda name, wall, up, floor=9: draw(name, *((h, {i}, shed if h > up else wall) for i, (h, _) in reversed(list(enumerate(LIST[name][4])))))
    tan, buff, red = (W(c, '3d464c', s, bay=3.4, floor=3.1, x=(.26, .74), y=(.12, .88), deep=.35) for c, s in (('a58a70', '55504b'), ('cdb48c', '6d6456'), ('a06a50', '564c47')))
    out += [parts('Rockaway Village, east house', tan, 38), parts('Rockaway Village, middle house', buff, 39)]
    out.append(draw('Rockaway Village, west house', (5, 'lot', tan), (32, (-44, -13, 45, -1), red), (32, (-17.5, -1, -.5, 12), red), (32, (17, -1, 36, 13), red), (35, (-14, -3, -3, 8), shed), (35, (26, -8, 34, 0), shed)))
    # East New York, just across the line in Brooklyn: brown brick with two pale floors on top, after the architects' pictures; the second house was still being built when the photo was taken
    brown = W('8f5f4a', '3b444b', '4c4643', bay=3.6, floor=3., x=(.24, .76), y=(.14, .88), deep=.3); pale = W('b9b4ab', '3f4950', '8a867f', bay=3.6, floor=3., x=(.22, .78), y=(.14, .88), deep=.3); two = lambda z: [(z, brown), pale]
    out.append(draw('Atlantic Chestnut, north house', (39.6, [(-36, 8), (-34.5, 23.5), (39, 32), (39, 12), (25, 11.5), (-28, 8.7)], two(30)), (21, [(-28, 1), (-28, 8.7), (25, 16), (25, 10.4)], pale), (36, (25, -26, 39.5, 12), two(27)), (42.4, (-35, 11, -20, 22), shed), (42.4, (27, 18, 38, 29), shed), (39, (29, -25, 39, -16), shed)))
    out.append(draw('Atlantic Chestnut, south house', (32, (-46, 24, 41.5, 35.5), two(23)), (32, (-46, -30.5, -26, 24), two(23)), (32, (24, -10, 41.5, 24), two(23)), (32, (-26, -30.5, 41.5, -10), two(23)), (6, (24.5, -51, 42, -30.5), brown), (35, (-14, -22, 0, -14), shed), (35, (18, 28, 30, 34), shed)))
    # Flushing. GUESS: walls, and how high the wings are
    sand = grid('c9bfae', '4a565e', floor=3., bay=3.3, x=(.12, .88), y=(.18, .88), deep=.3); clear = panes('9fb0b8', '56707e', floor=3.1, bay=1.7, y=(.12, .97))
    out.append(draw('33-71 Prince Street', (6, 'lot', sand), (48.8, (-41, -11.5, 17, 5.5), sand), (42.6, (15.8, -30, 33.6, 23.5), sand), (51.8, (-24, -4, -17, 5), shed), (51.8, (-14, 0, 0, 5), shed), (45.6, (18, -8, 28, 2), shed)))
    out.append(draw('134-37 35th Avenue', (6, 'lot', clear), (43, (-33.5, -17, 32.5, 11.5), sand), (46.9, (-33.5, 4, 32.5, 11.5), sand), (46.9, (15.5, -24.5, 32.5, 4), sand), (49.5, (-32, -5, -21, 2), shed), (49.5, (-10, -4, 6, 3), shed)))
    for b in out: b.thrifty = True
    return out


def risen():
    """Houses built since the scan. The plan is read by eye off the photo of 2024, the height of the high parts is the map's or, marked FLOORS, the city's number of floors times 3.05 m. GUESS: walls, windows and the height of the low parts."""
    draw = lambda name, *blocks: raised(name, name, *blocks, held=LIST); out = []
    new = lambda c, glass='46525a', **k: grid(c, glass, **{**dict(floor=3.05, bay=3.4, x=(.2, .8), y=(.18, .88), deep=.25), **k}); base = grid('a9a59b', '46525a', floor=4.6, bay=5, x=(.1, .9), y=(.12, .82), deep=.3); shed = bare('8d8c87')
    row = lambda name, low, high, wall, *bars, foot=None: out.append(draw(name, *(((low, 'lot', foot or base),) if low else ()), *((high, w, wall) for w in bars)))
    # Queens
    row('88-31 55th Avenue', 18, 58.5, new('d8d2c1'), (-38, -6, 0, 11), (-12, -31, 3, -6))
    row('11-28 30th Drive', 5, 24.4, new('a78860'), (-47, 8, 38, 30), (17, -37, 37, 8))
    row('11-37 31st Avenue', 5, 24.4, new('8f7a63'), (-29, -28, 30, -5), (-29, -28, -7, 24))
    row('89-46 164th Street', 6, 38.1, new('8d5d4d'), [(-42, -42), (42, -42), (42, 8), (-28, 8), (-28, 42), (-42, 42)], (14, 8, 42, 42), (-42, 20, 42, 42))
    row('19-15 Nameoke Avenue', 5, 29, new('704b42'), (-30, -4, 29, 20), (-30, -23, -12, -4))
    row('583 Emerald Street', 4.5, 30.5, new('ad8c68'), (-30, -19, 26, -2))
    row('131-11 Fowler Avenue', 5, 29.9, panes('304b5b', '4c6675', floor=3.3), (-33, -17, 33, 3))
    out.append(draw('166-20 90th Avenue', (5, 'lot', base), (30.5, (-36.5, -10, -29, 36), new('d2cab6')), *((37.5, w, new('d2cab6')) for w in ((-44, 36, 38, 50.5), (-29, -12, -9, 36), (22, -28, 36, 17.5), (-37.5, -42.5, 36, -26)))))   # FLOORS
    row('133-25 37th Avenue', 12.7, 52, new('afa99b', floor=3.1), [(-7.7, 14.8), (11.9, 19.7), (23, -20.4), (4, -26.7)])   # FLOORS
    lot = LIST['51-19 Beach Channel Drive'][4]; out.append(draw('51-19 Beach Channel Drive', *((h, {i}, new('debe8a')) for i, (h, _) in reversed(list(enumerate(lot))))))
    # Brooklyn
    row('6 Vital Avenue', 6, 48.2, new('d7b782'), (-60, -25, 40, -8), (-60, -8, -43, 16), (22, -8, 42, 16))
    row('498 Sackett Street', 20, 68.6, new('b7976b'), (4, -16, 22, 33), foot=new('b7976b'))
    row('2840 Atlantic Avenue', 6, 44.2, new('704b42'), (-14, -27, 38, -9), (-1, -9, 14, 28), (14, -9, 38, 2))
    lot = LIST['504 8th Avenue'][4]; out.append(draw('504 8th Avenue', *((h, {i}, shed if h > 32.5 else grid('c9c4b8', '56707e', floor=4.4, bay=2.6, x=(.08, .92), y=(.14, .92), deep=.3)) for i, (h, _) in reversed(list(enumerate(lot))))))
    row('2932 West 16th Street', 5, 33.5, new('70777c'), (-46, 19, 30, 36), (12, -20, 30, 19), (-46, -36, 30, -20))
    row('971 Dean Street', 5, 29, new('a78860'), (-40, -28, 28, -7), (-12, 19, 22, 38))
    row('1325 Broadway', 0, 61, new('b6866c'), 'lot')   # FLOORS
    row('1702 East 9th Street', 0, 58, new('b8b2a5'), 'lot')   # FLOORS; still being built in the photo
    out.append(draw('1515 Surf Avenue', (6, 'lot', base), (49, [(-5, 60), (13, 60), (20.5, -9), (3.7, -11)], new('d5d2c8')), (79.5, [(-1, -14), (18.5, -11.5), (21.5, -37), (2, -39)], new('d5d2c8')), (82.5, (4, -33, 14, -20), shed)))   # FLOORS: 16 and 26
    # the Bronx
    row('4511 Third Avenue', 6, 35.7, new('c1b9ab'), (-34, 22, 20, 41), (-34, -34, 31, -14))
    row('1755 Watson Avenue', 5, 27.4, new('9b9587'), [(-60, -60), (60, -60), (60, -8), (-60, -8)], (-60, 10, 60, 60), (-60, -8, -27, 10), (20, -8, 60, 10))
    row('2044 Westchester Avenue', 5, 34.4, new('775146'), (-30, -17, 30, 0))
    row('2519 Creston Avenue', 5, 35.1, new('afa99b'), (-27, -21, 26, -3), (8, -3, 27, 22))
    row('1769 Jerome Avenue', 5, 54.6, new('70777c'), (-23, -16, 23, 8))
    # Smaller ones, the same way
    row('51-35 Reeder Street', 5, 27.7, new('775146'), (-31, -26, 31, -4), (9, -5, 31, 27))
    row('62-11 108th Street', 38, 50.3, new('70777c'), (-26, -19, 20, -1), (2, -1, 20, 15), foot=new('70777c'))
    row('Tower on Archer Avenue, Jamaica', 44, 51.5, new('bd9c73'), (-28, -4, 28, 15), foot=new('bd9c73'))
    row('House on Beach 116th Street', 5, 29, new('d7b782'), (-37, 0, 27, 22), (2, -35, 27, -20))
    row('House on Beach 20th Street', 4, 32, new('9b9587'), [(-28, 32), (-8, 32), (4, -2), (32, -2), (32, -21), (-14, -21)])
    row('975 Nostrand Avenue', 6, 29, new('8f5b4a'), [(-27, -28), (52, -28), (18, 34), (-8, 38), (-17, 38), (-17, 14), (0, 14), (0, -3), (-27, -6)])
    row('House at the Bedford Union Armory', 14, 54.9, new('a49e92'), (-38, -10, 38, 9), (-39, -17, -28, 21), (24, -17, 37, 21))
    row('House near 197 Vernon Avenue', 5, 35.1, new('caa879'), (-26, -33, -2, 25), (-3, 14, 36, 25), (15, -5, 36, 15))
    row('489 State Street', 6, 36.6, new('afa99b'), [(-23, -29), (20, -29), (25, -9), (-11, -7), (-11, -12), (-23, -12)], (-11, -8, 0, 12), (-33, 8, -10, 31))
    row('585 Union Street', 5, 29, new('bb9a71'), (-31, -21, 33, 0), (18, -21, 33, 31), (-4, 16, 19, 31))
    row('62 Pennsylvania Avenue', 5, 30.5, new('8d5d4d'), [(-26, -33), (-2, -33), (-9, 9), (40, 9), (40, 24), (-26, 24)])
    row('House near 282 Hinsdale Street', 4, 28, new('bd9c73'), (-32, -23, -9, 14), (-10, 2, 10, 14), (9, -23, 32, 25))
    row('963 Atlantic Avenue', 5, 34.1, new('5e4138'), (-29, -21, 28, 9))
    row('1134 Fulton Street', 5, 25.6, new('d7b782'), [(-33, 23), (-33, 17), (-7, -32), (7, -26), (-3, 2), (25, 2), (25, 23)])
    row('57 Caton Place', 5, 29, new('ad8c68'), (-27, -16, -9, 17), (9, -16, 28, 17), (-10, -16, 10, -11))
    row('150 Van Cortlandt Avenue East', 5, 38.7, new('644239'), (-26, -2, 24, 15))
    row('2720 Jerome Avenue', 8, 25.9, new('865045'), (-26, -4, 28, 22))
    for name, c, up in (('Warehouse on Cooper Avenue, Glendale', 'd2cab6', 99), ('House near 584 4th Avenue', 'd8d2c1', 37), ('House near 230 Clarkson Avenue', 'b7976b', 27), ('House near 325 Herkimer Street', '604138', 40), ('204 4th Avenue', 'd7b782', 48.5), ('230 Huntington Street', 'ad8c68', 29), ('House near 184 4th Avenue', 'a78860', 56), ('House near 484 President Street', '775146', 28), ('325 Lafayette Avenue', '735f48', 26), ('555 Waverly Avenue', 'caa879', 26), ('605 4th Avenue', 'e8e2d6', 38.5), ('House near 1119 Foster Avenue', '9b6d5a', 21)):
        w = grid(c, '5a666c', floor=4.5, bay=6, x=(.3, .7), y=(.3, .7)) if up == 99 else new(c); out.append(draw(name, *((h, {i}, shed if h > up else w) for i, (h, _) in reversed(list(enumerate(LIST[name][4]))))))
    # Liggett Hall on Governors Island, 1930: red brick, the slate as the photo shows it. The outline is the city's; GUESS: 11 m to the eaves, 16 to the ridge, windows
    old = brick('9b6d5a', '3a4146', floor=3.6, bay=3.2, x=(.32, .68), y=(.22, .78), deep=.25); b = draw('Liggett Hall', (11, 'lot', old))
    ridge(b, -163, 146, 12, 28, 11, 16.5, old, None)
    for x0, x1, y1 in ((-161.5, -145, 20), (67, 84, 20), (128, 145, 20)): ridge(b, x0, x1, -66, y1, 11, 16.3, old, None, along=False)
    b.prism([(-18, 1), (1, 1), (1, 33), (-18, 33)], 11, 17, old); ridge(b, -18, 1, 1, 33, 17, 24, old, None, along=False); out.append(b)
    # The white dome of the cement works by the Whitestone Expressway. The circle is read off the photo; GUESS: height of the wall below it
    b = Building('Cement dome, Whitestone Expressway', 9094.8, 4053, -2.1); white = bare('dcdad2'); b.prism(circle(-.5, -3, 17.6, 24), 0, 7, white); dome(b, -.5, -3, 17.6, 7, 14.5, None, 24, 5); out.append(b)
    for b in out: b.thrifty = True
    return out


# name, kind of windows, wall, floors, height of the main roof. The colour is the one the map already had for the house (from the materials in tools/photo), written as lower.py wants it
ROWS = [
    # Far taller than the map had them, found by laying the scan over all bigger low houses. GUESS: colours
    ('3900 Bailey Avenue', 'towers', '8f5d4e', 19, 52.0),
    ('614 Sheepshead Bay Road', 'bands', 'b3ada0', 7, 32.0),
    ('Steinway Street works', 'works', 'b4b1a8', 6, 31.0),
    ('House on Beach 54th Street', 'towers', '9a6b5a', 8, 25.0),
    ('42-15 Crescent Street', 'towers', 'cfc9b8', 12, 38.0),
    ('Mount Sinai Queens (25-10 30th Avenue)', 'white', 'cdbb98', 7, 30.0),
    ('36-17 Parsons Boulevard', 'towers', 'b99a78', 10, 29.0),
    ('509 Pacific Street', 'new', 'a78860', 8, 25.0),
    ('902 Quentin Road', 'new', 'd8d0bc', 10, 35.0),
    ('344 Bay 41st Street', 'works', '98a2a6', 6, 25.0),
    ('355 Kingsland Avenue', 'white', 'a5785f', 7, 25.0),
    ('200 Baychester Avenue', 'works', 'b7a78c', 4, 17.0),
    ('41-42 College Point Boulevard', 'new', 'b9b2a4', 8, 26.0),
    ('139-01 Archer Avenue', 'new', 'cbbfa6', 6, 20.0),
    ('50-51 98th Street', 'school', 'c9ab84', 5, 19.0),
    # Queens
    ('The Alexander (61-55 Junction Boulevard)', 'new', 'c9b394', 27, 84.0),   # GUESS: colour
    ('42-23 Union Street', 'new', 'c4bcae', 18, 74.6),   # GUESS: colour
    ('1776 Eastchester Road', 'white', 'afa99b', 7, 30.0),
    ('1809 East 19th Street', 'new', 'c4bcae', 9, 30.0),   # GUESS: colour
    ('3556 Webster Avenue', 'new', 'c4bcae', 8, 31.0),   # GUESS: colour
    ('Roy Reuther House', 'towers', '7b4b40', 26, 73.6),
    ('The Moda', 'new', 'cab68c', 12, 39.4),
    ('Kiely Hall, Queens College', 'white', 'bd9c73', 13, 50.8),
    ('Rosenthal Library, Queens College', 'white', 'afa99b', 6, 23.0),
    ('Aviation High School', 'white', 'caa879', 6, 27.0),
    ('Joseph P. Addabbo Federal Building', 'bands', 'b08a74', 12, 49.0),
    ('Franklin K. Lane High School', 'school', '7d4c3f', 5, 24.0),
    ('Queens Hospital, main building', 'white', 'afa99b', 8, 33.6),
    ('Queens Hospital, N building', 'white', '7d4c3f', 9, 35.6),
    ('Forest Hills Hospital', 'white', 'e9d3a0', 8, 25.0),
    ('41-21 28th Street', 'new', '825f4b', 16, 57.5),
    ('131-10 Guy R. Brewer Boulevard', 'towers', 'd7b782', 12, 34.8),
    ('124-30 Queens Boulevard', 'new', '9d6956', 12, 35.7),
    ('30-40 21st Street', 'new', 'e2ded0', 7, 23.9),
    ('211-32 46th Avenue', 'school', 'caa879', 5, 20.0),
    ('41-42 24th Street', 'new', 'd8d2c1', 21, 64.6),
    ('30-02 39th Avenue', 'new', 'bfb8a8', 10, 35.4),
    ('130-30 31st Avenue', 'white', 'e4e0d0', 9, 27.3),
    ('24-01 44th Road', 'glass', '425964', 16, 74.1),
    ('34-11 Beach Channel Drive', 'new', 'e3cb90', 7, 21.3),
    ('45-18 Court Square', 'pier', 'ad8c68', 6, 24.8),
    ('110-20 71st Road', 'towers', '7e4f44', 10, 28.3),
    ('81-10 135th Street', 'towers', 'ab8267', 7, 25.5),
    ('37-14 36th Street', 'new', 'debe8a', 10, 37.6),
    ('35-14 146th Street', 'new', 'e3cb90', 15, 51.9),
    ('110-50 71st Road', 'towers', 'ab8267', 10, 27.5),
    ('25-19 43rd Avenue', 'new', '775146', 9, 30.2),
    ('136-21 Latimer Place', 'new', 'caa879', 6, 21.8),
    ('93-06 Shore Front Parkway', 'new', 'caa879', 6, 21.3),
    ('177-30 Wexford Terrace', 'new', '644239', 6, 19.6),
    # Brooklyn
    ('470 Vanderbilt Avenue', 'pier', 'e3cb90', 10, 42.1),
    ('240 Willoughby Street', 'towers', 'debe8a', 20, 60),
    ('Newswalk (535 Dean Street)', 'new', 'dac087', 9, 41.0),
    ('House near 674 Lincoln Place', 'flats', 'b9a892', 12, 36.0),
    ('Kingsbrook Jewish Medical Center', 'white', '704b42', 8, 24.8),
    ('House near 505 Lincoln Place', 'flats', '604138', 8, 25.1),
    ('504 Myrtle Avenue', 'new', 'bb9e70', 8, 27.3),
    ('House near 445 Lenox Road', 'school', 'a49e92', 13, 38.5),
    ('House near 4 Trucklemans Lane', 'white', 'd7b782', 9, 27.5),
    ('House near 538 Fourth Avenue', 'flats', 'bb9a71', 7, 22.4),
    ('1040 Dean Street', 'new', 'd8d2c1', 8, 24.8),
    ('House near 331 Court Street', 'white', 'bd9c73', 7, 22.0),
    ('25 Woodruff Avenue', 'flats', 'bd9c73', 8, 24.4),
    ('241 Atlantic Avenue', 'new', 'bbbbb3', 11, 42.0),
    ('House near 687 Lincoln Place', 'flats', 'f0ece3', 10, 31.5),
    ('House near 8720 24th Avenue', 'white', 'caa879', 7, 21.7),
    ('House near 1339 Fulton Street', 'white', 'caa778', 12, 35.8),
    ('699 92nd Street', 'white', '875546', 7, 23.1),
    ('South Elliot Street', 'new', '70777c', 9, 28.0),
    ('31 Lincoln Road', 'new', 'f3dca7', 8, 29.6),
    ('58 Whipple Street', 'white', 'd5c099', 9, 27.3),
    ('14 Vanderbilt Avenue', 'white', '8e857c', 14, 43.3),
    ('House near 1362 50th Street', 'school', '70777c', 9, 27.4),
    ('House near 191 Park Avenue', 'white', 'd7b782', 8, 24.8),
    ('1577 Fulton Street', 'new', '60686d', 10, 30.7),
    ('468 5th Street', 'new', '5e4138', 4, 17.5),
    ('62 Brighton 10th Street', 'white', '604138', 7, 21.7),
    ('House near 2660 East 21st Street', 'white', '9b6d5a', 9, 26.2),
    ('474 Dean Street', 'white', 'bb9e70', 8, 25.9),
    ('500 Waverly Avenue', 'new', 'caa879', 7, 23.9),
    ('510 Flatbush Avenue', 'new', 'e2ded0', 9, 28.8),
    ('House near 19 Humboldt Street', 'flats', 'caa879', 7, 21.9),
    # the Bronx
    ('120 Gale Place', 'towers', '8f5d4e', 13, 48.3),
    ('1276 Fulton Avenue', 'white', 'cab68c', 12, 36.0),
    ('2064 Mapes Avenue', 'towers', 'e3cb90', 8, 26.4),
    ('1241 Manor Avenue', 'white', 'caa879', 9, 26.6),
    ('650 Waring Avenue', 'school', 'afa99b', 8, 25.9),
    ('1493 West Farms Road', 'new', '9d6956', 14, 49.9),
    ('3611 Henry Hudson Parkway West', 'towers', 'dccca7', 11, 33.3),
    ('2727 Palisade Avenue', 'towers', 'be9173', 10, 45.7),
    ('House near 1962 Boston Road', 'white', 'bd9c73', 11, 34.9),
    ('House near 740 St Anns Avenue', 'flats', 'f3dca7', 11, 33.8),
    ('233 Landing Road', 'new', '5e4138', 9, 32.8),
    ('4381 Post Road', 'school', '704b42', 11, 39.5),
    ('815 Eagle Avenue', 'white', 'f3dca7', 13, 38.2),
    ('House near 2900 Goulden Avenue', 'school', 'a89e90', 6, 19.2),
    ('881 East 162nd Street', 'new', 'bb9a71', 8, 24.5),
    ('759 Eagle Avenue', 'new', '704b42', 8, 28.9),
    ('323 East 198th Street', 'white', 'e9d3a0', 6, 21.7),
    ('2835 Webb Avenue', 'towers', 'a49e92', 8, 27.6),
    ('361 East 161st Street', 'new', 'cac2b1', 10, 30.2),
    ('2763 Morris Avenue', 'new', 'caa778', 11, 32.6),
    ('3160 Webster Avenue', 'new', 'dac087', 10, 35.0),
    ('4481 Manhattan College Parkway', 'school', '8f5e4b', 9, 26.9),
    ('House near 2277 Andrews Avenue North', 'flats', 'caa879', 9, 28.1),
    ('1250 Southern Boulevard', 'white', '9b9587', 10, 29.2),
    ('3816 Waldo Avenue', 'new', '644239', 5, 15.1),
    # Staten Island
    ('Bayley Seton Hospital', 'white', 'dac087', 6, 30.3),
    ('Fort Hamilton High School', 'school', 'e3cb90', 6, 17.6),
    ('140 Meisner Avenue', 'white', 'a49e92', 8, 30.8),
    ('224 Richmond Terrace', 'new', 'e4e0d0', 11, 35.7),
]
KINDS['new'] = dict(shaft=dict(bay=3.4, x=(.18, .82), y=(.2, .86), glass='46525a', gloss=.75, vary=.55, deep=.22))   # apartment houses since 1990
KINDS['works'] = dict(shaft=dict(bay=6.4, x=(.42, .58), y=(.5, .72), glass='434d52', gloss=.5, vary=.6, deep=.2))   # halls and stores with hardly a window
KINDS['school'] = dict(shaft=dict(bay=3.2, x=(.12, .88), y=(.24, .84), glass='434d52', gloss=.6, vary=.5, deep=.3))


def older():
    mass.HELD.update(json.load(open(HERE + '/mass-stepped.json'))); out = []
    for name, kind, wall, floors, high in ROWS:
        b = parapets(house(name, name, kind, wall, high / min((2.8, 3.05, 3.3, 3.6, 4., 4.8), key=lambda f: abs(f - high / floors)), high, mass.HELD[name]['turn'], 'NESW', cornice=())); b.thrifty = True; out.append(b)
    return out


def buildings(): return younger() + risen() + older()
