"""Town centres outside the city: Newark, Elizabeth, Paterson, Yonkers, White Plains, New Rochelle, Mineola, Garden City, Hempstead, Stamford. What one sees first from half a kilometre.

MEASURED: every outline (OpenStreetMap), and height and steps from the governments' laser scans, read by mass.py; mass-towns.json holds the result. The scans, all free to use: USGS 3DEP NJ_SdL5_2014, NJ_NW6Co_2017, NY_FEMAR2_Central_2018,
NY_LongIsland_2014 and CT_Statewide_2016; in Stamford also the State of Connecticut's surface of 2023 (CT ECO), for what was built since. The map had many of these far too low: a tower of 139 m stood there as a house of 7 m.
SEEN: kind of front and colour of about a third, in free street and air photos (KartaView, the states' photos from the air), for looking only. GUESS: kind and colour of the others, after age and use, all windows, and the number of floors
where OpenStreetMap doesn't say it. YOUNG: towers built after the scan, with their outline from OpenStreetMap, their upper part from the state's air photo and a height worked out from the number of floors.
"""
import json
import os

import mass
from midrise import house
from ornament import parapets
from stepped import KINDS   # its kinds of house too
import jersey_steps   # and those it adds   # noqa: F401

HERE = os.path.dirname(os.path.abspath(__file__))
KINDS['sky'] = dict(shaft=dict(bay=1.5, x=(.05, .95), y=(.14, .98), glass='46565f', gloss=1, vary=.25, shine=.3))   # glass from floor to floor
KINDS['egg'] = dict(shaft=dict(bay=3.2, x=(.14, .86), y=(.18, .86), glass='30363a', gloss=.7, vary=.4, deep=.55))   # a deep grid of concrete, 1970s
KINDS['slits'] = dict(shaft=dict(bay=3.6, x=(.36, .64), y=(.14, .88), glass='39434a', gloss=.6, vary=.4, deep=.4))   # narrow windows in much stone: courts and jails

# name, kind (midrise.py, stepped.py, above), wall, floors, height of the main roof, glass where it is known
ROWS = [
    # White Plains
    ('The Ritz-Carlton towers, White Plains', 'sky', 'a9bccb', 44, 138.2, 'a4c6df'),
    ('Westchester One', 'egg', 'b0a48f', 21, 91.0, '2f2c2a'),
    ('Westchester County Courthouse', 'slits', 'bdb4a3', 19, 79.7),
    ('The Tower at City Place', 'new', 'c0b5a4', 35, 116.2, '5a7288'),
    ('City Center tower, White Plains', 'new', 'c0b5a4', 35, 114.8, '5a7288'),
    ('Westchester Financial Center', 'bands', '94634f', 14, 57.4, '2f353a'),
    ('Office tower of 6 floors, White Plains', 'bands', 'b3ab9e', 6, 23.8),
    ('1 North Lexington Avenue, White Plains', 'bands', '94634f', 17, 70.9, '33383c'),
    ('Office tower of 16 floors, White Plains', 'bands', 'c3c6c5', 16, 64.4, '4d5f69'),
    ('1 North Broadway, White Plains', 'egg', 'a89d8d', 14, 57.4, '33373a'),
    ('360 Hamilton Avenue, White Plains', 'bands', 'bfc3c2', 15, 62.6, '4a5f6a'),
    ('400 Hamilton Avenue, White Plains', 'new', 'b59a80', 21, 74.0),
    ('Bank Street Commons', 'new', 'a4705a', 16, 48.9),
    ('Continuum White Plains', 'new', 'a0684f', 18, 55.6),
    ('1 South Broadway, White Plains', 'white', 'b5a48d', 6, 19.3),
    ('House of 21 floors, White Plains', 'new', 'b09a82', 21, 64.4),
    ('445 Hamilton Avenue, White Plains', 'bands', '9c8f80', 14, 54.5, '2f3437'),
    ('House of 21 floors, White Plains (2)', 'new', 'b09a82', 21, 63.2),
    ('House of 15 floors, White Plains', 'new', 'c4b8a0', 15, 45.9),
    ('440 Hamilton Avenue, White Plains', 'egg', 'c5bfb2', 12, 47.7),
    ('House of 6 floors, White Plains', 'white', 'a5806a', 6, 15.9),
    ('Sonesta White Plains Downtown', 'white', 'c9bfae', 14, 42.8),
    ('111 Main Street, White Plains', 'bands', 'c2c5c3', 10, 43.0),
    ('Michaelian Office Building', 'office', 'b7ab97', 9, 35.1),
    ('House of 14 floors, White Plains', 'towers', 'a5785f', 14, 43.0),
    ('House of 13 floors, White Plains', 'new', 'c4b08f', 13, 41.9),
    ('House of 13 floors, White Plains (2)', 'towers', 'a5705a', 13, 34.3),
    ('Cambria Hotel, White Plains', 'new', 'c9c2b4', 10, 35.4),
    ('Federal Courthouse, White Plains', 'school', 'c9b99f', 8, 40.4),
    ('House of 13 floors, White Plains (3)', 'towers', 'b8a68c', 13, 38.8),
    ('House of 13 floors, White Plains (4)', 'towers', 'b99a78', 13, 37.7),
    ('140 Grand Street, White Plains', 'bands', '7e4a3e', 11, 38.2, '2b2f33'),
    ('House of 13 floors, White Plains (5)', 'towers', 'c9b894', 13, 39.3),
    # New Rochelle
    ('175 Huguenot Street, New Rochelle', 'new', 'cfc6b6', 39, 131.6, '5b7488'),
    ('Skyline New Rochelle', 'new', 'bba596', 40, 117.0, '6a7c88'),
    ('House of 28 floors, New Rochelle', 'new', 'b9b6ae', 28, 88.0, '4c5b66'),
    ('Shearwood Station', 'new', 'bda595', 24, 69.3),
    ('The Kaufman Building', 'office', 'c9b894', 13, 49.3),
    ('145 Huguenot Street, New Rochelle', 'bands', 'b3ab9e', 9, 38.0),
    ('Radisson Hotel New Rochelle', 'white', 'c9c0ae', 11, 38.7),
    ('House of 13 floors, New Rochelle', 'towers', 'b99a78', 13, 35.5),
    ('House of 14 floors, New Rochelle', 'new', 'a9a49a', 14, 41.3),
    ('270 North Avenue, New Rochelle', 'bands', 'a59c8c', 9, 35.9),
    ('35 Maple Avenue, New Rochelle', 'towers', 'a5785f', 13, 36.3),
    ('33 Lincoln Avenue, New Rochelle', 'towers', 'a5785f', 10, 30.5),
    # Stamford
    ('Marriott and Stamford Plaza, Stamford', 'bands', 'd5d4ce', 15, 61.3, '2f3a42'),
    ('Stamford Hospital', 'bands', 'c4b49c', 14, 65.3, '4d5f69'),
    ('Charter Communications headquarters', 'sky', 'b4bfc4', 15, 69.0, '6f8896'),
    ('Park Tower Stamford', 'sky', '9fb6c9', 35, 110.1, '9cc0de'),
    ('Atlantic Station, Stamford', 'new', 'c9cbc8', 26, 84.1, '50626e'),
    ('677 Washington Boulevard, Stamford', 'bands', 'd5d2c8', 13, 57.8, '55707c'),
    ('Atlantic Station West, Stamford', 'new', 'b4b4ae', 26, 83.8, '50626e'),
    ('One Landmark Square', 'egg', 'd8d5cb', 21, 78.8, '39424a'),
    ('Stamford Town Center', 'works', 'b89c84', 7, 40.7),
    ('House of 5 floors, Stamford', 'new', 'b9a58c', 5, 14.1),
    ('Office tower of 13 floors, Stamford', 'bands', 'c8c3b8', 13, 53.5, '3f4e57'),
    ('600 Washington Boulevard, Stamford', 'bands', 'd8cfb8', 11, 55.2, '4f7480'),
    ('Infinity, Harbor Point', 'new', 'c9c3b6', 22, 68.5, '50626e'),
    ('House of 22 floors, Stamford', 'new', 'b98f72', 22, 67.7),
    ('House of 18 floors, Stamford', 'white', 'b3a088', 18, 56.6),
    ('House of 19 floors, Stamford', 'towers', 'b8a68c', 19, 58.6),
    ('Hall, Stamford', 'works', 'c2a58a', 7, 30.5),
    ('The Smyth', 'new', 'b9b3a7', 18, 58.1, '50626e'),
    ('NV, Harbor Point', 'new', 'c4c1b9', 16, 51.0, '50626e'),
    ('Office tower of 10 floors, Stamford', 'bands', 'a08a78', 10, 41.4),
    ('House of 16 floors, Stamford', 'new', 'b9a58c', 16, 52.5),
    ('Office tower of 11 floors, Stamford', 'bands', 'b9ada0', 11, 39.6),
    ('House of 16 floors, Stamford (2)', 'towers', 'b99a78', 16, 48.3),
    ('First Stamford Place', 'bands', 'c9b9a4', 10, 28.7, '43525c'),
    ('House of 19 floors, Stamford (2)', 'towers', 'c4b8a0', 19, 54.8),
    ('Vela on the Park', 'sky', 'cdd2d3', 20, 65.0, '74899a'),
    ('101 Park Place, Harbor Point', 'new', 'b08468', 15, 46.9),
    ('Park Square West', 'new', 'a5705a', 11, 31.5),
    ('111 Harbor Point', 'new', 'b4b0a6', 16, 47.3, '50626e'),
    ('Office tower of 10 floors, Stamford (2)', 'sky', 'aab7bd', 10, 35.8, '6f8694'),
    ('The Classic', 'new', 'c4b08f', 16, 47.9),
    ('House of 15 floors, Stamford', 'towers', 'a5785f', 15, 44.9),
    ('66 Summer Street, Stamford', 'new', 'a8a296', 17, 50.5, '50626e'),
    ('House of 14 floors, Stamford', 'new', 'b99a78', 14, 43.5),
    ('Office tower of 10 floors, Stamford (3)', 'bands', 'c2b8a8', 10, 39.3),
    ('Stamford Government Center', 'bands', 'c9b8a2', 10, 39.0),
    ('Life Time Living Stamford', 'new', 'b9bab6', 12, 36.8, '50626e'),
    ('Metro Center, Stamford', 'bands', 'cbb6a4', 9, 33.2),
    ('Hilton Stamford', 'white', 'c9bfae', 9, 28.9),
    ('House of 15 floors, Stamford (2)', 'towers', 'a5705a', 15, 41.3),
    ('Office tower of 10 floors, Stamford (4)', 'bands', 'b3ab9e', 10, 38.4),
    ('Hayes House, Stamford', 'towers', 'a5785f', 14, 38.9),
    ('House of 18 floors, Stamford (2)', 'towers', 'c9b894', 18, 51.7),
    ('House of 22 floors, Stamford (2)', 'new', 'b98f72', 22, 60.2),
    ('Office tower of 15 floors, Stamford', 'bands', 'c3c0b6', 15, 59.7, '4a5c68'),
    ('House of 13 floors, Stamford', 'new', 'a8785f', 13, 39.6),
    ('House of 10 floors, Stamford', 'new', 'b9b3a7', 10, 29.7),
    ('House of 9 floors, Stamford', 'new', 'b08468', 9, 26.0),
    # Yonkers
    ('House of 25 floors, Yonkers', 'new', 'c0b09a', 25, 78.2, '50626e'),
    ('Hudson Park North', 'new', 'b07c64', 24, 70.9),
    ('House of 22 floors, Yonkers', 'towers', 'c9c0ae', 22, 65.7),
    ('House of 19 floors, Yonkers', 'towers', 'a5785f', 19, 53.0),
    ('House of 27 floors, Yonkers', 'towers', 'c9b894', 27, 77.3),
    ('Sugar refinery, Yonkers', 'loft', 'a07a66', 9, 40.4),
    ('House of 18 floors, Yonkers', 'towers', 'b99a78', 18, 51.2),
    ('20 South Broadway, Yonkers', 'office', 'c9b99f', 12, 44.1),
    ('Sugar refinery, Yonkers (2)', 'works', 'a07a66', 9, 57.1),
    ("Saint Joseph's Medical Center, Yonkers", 'white', '9a604d', 9, 36.8),
    ('House of 15 floors, Yonkers', 'towers', 'a5785f', 15, 43.8),
    ('House of 15 floors, Yonkers (2)', 'towers', 'a5785f', 15, 43.3),
    ('House of 15 floors, Yonkers (3)', 'towers', 'a5785f', 15, 43.1),
    ('Sugar refinery, Yonkers (3)', 'works', '9d6956', 10, 41.0),
    ('House of 13 floors, Yonkers', 'white', 'c0a88c', 13, 38.7),
    ('Scrimshaw House', 'new', 'b07c64', 12, 36.9),
    ('House of 12 floors, Yonkers', 'towers', 'b08468', 12, 36.6),
    ('House of 12 floors, Yonkers (2)', 'towers', 'a5705a', 12, 37.6),
    ('Office building of 9 floors, Yonkers', 'office', 'c4b8a0', 9, 28.9),
    ('House of 13 floors, Yonkers (2)', 'towers', 'a5785f', 13, 39.1),
    ('House of 15 floors, Yonkers (4)', 'new', 'b99a80', 15, 44.1),
    # Elizabeth
    ('Union County Courthouse', 'office', 'c9c2b0', 17, 70.3),
    ('Hersh Tower', 'setback', 'b98f6f', 14, 39.1),
    ('Office tower of 10 floors, Elizabeth', 'bands', 'c9c0ae', 10, 39.4),
    ('Union County Jail', 'slits', 'd2cab9', 14, 43.7),
    ('Office tower of 10 floors, Elizabeth (2)', 'office', 'c4b08f', 10, 39.8),
    ('House of 15 floors, Elizabeth', 'towers', 'b98468', 15, 43.2),
    ('House of 11 floors, Elizabeth', 'towers', 'a97a62', 11, 32.2),
    ('House of 13 floors, Elizabeth', 'towers', 'a9a49a', 13, 38.7),
    ('House of 12 floors, Elizabeth', 'white', 'c9c0ae', 12, 36.5),
    ('House of 12 floors, Elizabeth (2)', 'towers', 'a5785f', 12, 36.4),
    # Paterson
    ('Alexander Hamilton Plaza', 'bands', '8a8c8a', 15, 58.2, '2f3437'),
    ('House of 16 floors, Paterson', 'towers', 'b98468', 16, 44.5),
    ('House of 16 floors, Paterson (2)', 'towers', 'b98468', 16, 44.4),
    ('House of 20 floors, Paterson', 'towers', 'b3a895', 20, 57.3),
    ('House of 16 floors, Paterson (3)', 'towers', 'b98468', 16, 44.7),
    ('House of 16 floors, Paterson (4)', 'towers', 'b98468', 16, 44.7),
    ('Passaic County Administration Building', 'bands', 'd8d3c6', 9, 33.9),
    ('House of 13 floors, Paterson', 'towers', 'd0c8b8', 13, 38.0),
    ('Fabian Building', 'office', 'c4a582', 9, 25.4),
    ('Passaic County Superior Court', 'white', 'c9c0ae', 7, 35.7),
    ('House of 13 floors, Paterson (2)', 'towers', 'a5785f', 13, 36.4),
    ('Passaic County Court House Annex', 'office', 'a5604c', 5, 23.4),
    # Newark
    ('Essex County Hall of Records', 'office', 'c9c0ae', 14, 61.6),
    ('520 Broad Street, Newark', 'bands', 'b0b2ae', 20, 74.0, '38444c'),
    ('Gibraltar Building', 'office', 'c4b8a0', 16, 70.5),
    ('Office tower of 14 floors, Newark', 'bands', 'b3a896', 14, 50.5),
    ('Office tower of 18 floors, Newark', 'bands', 'c2bcae', 18, 74.5, '3f4e57'),
    ('Office building beside 520 Broad Street, Newark', 'office', 'c4b8a0', 12, 79.4),
    ('House of 16 floors, Newark (3)', 'towers', 'a5785f', 16, 49.6),
    # Mineola
    ('Nassau County Supreme Court', 'slits', 'c9c0ae', 6, 19.0),
    ('240 Old Country Road, Mineola', 'bands', 'b3ab9e', 8, 24.4),
    ('The Benchmark, Mineola', 'bands', 'c2b8a8', 6, 21.5),
    # Garden City
    ('The Wyndham West', 'new', 'a5705a', 9, 27.3),
    ('The Garden City Hotel', 'flats', 'a05f4a', 9, 27.1),
    ('The Wyndham East', 'new', 'a5705a', 9, 28.0),
    # Hempstead
    ('Hempstead Executive Plaza', 'bands', 'a3a6a4', 8, 26.3, '33424c'),
    ('Verizon Building, Hempstead', 'office', 'b99a78', 9, 30.7),
    ('Axinn Library, Hofstra University', 'slits', 'd8d5cb', 11, 43.4),
    ('Office tower of 8 floors, Hempstead', 'bands', 'c2b8a8', 8, 25.1),
    ('Vander Poel Hall, Hofstra University', 'towers', 'c9b894', 14, 43.2),
    ('Enterprise Hall, Hofstra University', 'towers', 'c9b894', 14, 43.4),
    ('Estabrook Hall, Hofstra University', 'towers', 'c9b894', 14, 43.2),
    ('Constitution Hall, Hofstra University', 'towers', 'c9b894', 14, 43.1),
    ('House of 9 floors, Hempstead', 'towers', 'a5785f', 9, 24.5),
    ('Alliance Hall, Hofstra University', 'towers', 'c9b894', 13, 38.4),
    # Hackensack
    ('House of 18 floors, Hackensack (2)', 'towers', 'd0c9ba', 18, 51.5),
    # younger than the scans: height worked out from the floors, Hamilton Green's floors are a guess
    ('One Clinton Park', 'sky', 'c3c8ca', 28, 90.0, '56656f'),
    ('Two Clinton Park', 'sky', 'd2d4d3', 28, 90.0, '5a6871'),
    ('Tower at LeCount Place, New Rochelle', 'new', '8f9496', 27, 87.0, '46545e'),
    ('33 Centre Avenue, New Rochelle', 'new', 'cfc9be', 27, 84.0, '50606c'),
    ('House of 27 floors, New Rochelle', 'new', 'd3d1ca', 27, 84.0, '50606c'),
    ('Hamilton Green, east tower', 'new', 'cdcbc5', 25, 75.0, '50606c'),
    ('Hamilton Green, north tower', 'new', 'cdcbc5', 25, 75.0, '50606c'),
    ('Parq930, Newark', 'new', 'b9b6ae', 25, 78.0, '50606c'),
]


def buildings():
    mass.HELD.update(json.load(open(HERE + '/mass-towns.json'))); out = []
    for name, kind, wall, floors, high, *glass in ROWS:
        own = dict(glass=glass[0]) if glass else {}
        b = parapets(house(name, name, kind, wall, high / min((2.8, 3.05, 3.3, 3.6, 4., 4.4, 4.8), key=lambda f: abs(f - high / floors)), high, mass.HELD[name]['turn'], 'NESW', cornice=(), base=(), top=(), **own)); b.thrifty = True; out.append(b)
    return out
