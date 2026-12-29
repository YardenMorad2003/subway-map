"""Big buildings outside Manhattan that stood on the map as one block, their whole lot pulled up to the highest roof.

Those older than 2017 have the shape that the city's laser scan shows (mass.py; mass-stepped.json holds what was measured): outlines, steps and heights are real.
The younger ones, after the scan, are in stepped.json: the lot, and where OpenStreetMap's volunteers drew the parts of the house, those with their heights; else the plan is read by eye off the city's photo of 2024
and the lower heights are counted off photographs or guessed (GUESS). Colours and windows of all were read off photographs by eye or, marked GUESS, are what is usual for such a house. Never measured.
"""
import json
import os

import mass
from boroughs import W, bands, bare, brick, grid, panes, piers
from midrise import KINDS, house
from newer import raised
from ornament import parapets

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


# name, kind of windows, wall, floors, height of the main roof. The colour is the one the map already had for the house (from the materials in tools/photo), written as lower.py wants it
ROWS = [
    # Queens
    ('The Alexander (61-55 Junction Boulevard)', 'new', 'c9b394', 27, 84.0),   # GUESS: colour
    ('42-23 Union Street', 'new', 'c4bcae', 18, 74.6),   # GUESS: colour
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
KINDS['school'] = dict(shaft=dict(bay=3.2, x=(.12, .88), y=(.24, .84), glass='434d52', gloss=.6, vary=.5, deep=.3))


def older():
    mass.HELD.update(json.load(open(HERE + '/mass-stepped.json'))); out = []
    for name, kind, wall, floors, high in ROWS:
        b = parapets(house(name, name, kind, wall, high / min((2.8, 3.05, 3.3, 3.6, 4., 4.8), key=lambda f: abs(f - high / floors)), high, mass.HELD[name]['turn'], 'NESW', cornice=())); b.thrifty = True; out.append(b)
    return out


def buildings(): return younger() + older()
