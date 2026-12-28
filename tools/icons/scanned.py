"""Big ordinary buildings below 22nd Street in the shape that the laser scan of 2017 shows (mass.py), and a few younger ones after the city's aerial photograph of 2024.

Measured: outlines, steps and heights; for those younger than the scan the steps are read off the photograph and their heights are by eye, up to the height in the city's footprints.
Walls: brick or stone and its colour from the city's list of historic buildings, OpenStreetMap or published descriptions where there is one, else by eye. Made up: which of the kinds of window in midrise.py a building gets.
"""
import numpy as np

import mass
from kit import Building, ccw, circle, dressed
from lower import S, glazed, looks, solid
from midrise import KINDS, house, pile
from ornament import Front, parapets


def shape(name, bin_, tiers, slope=None, roof=None, least=1.2):
    """In the shape of the scan with walls of one's own; tiers as for lower.osm()."""
    f, _, mid = mass.read(bin_); return dressed(name, f, mid, looks(tiers, None, slope, roof), mass.HELD[str(bin_)]['turn'], least, [t for t, _ in tiers[:-1]] if isinstance(tiers, list) else ())


def drawn(name, bin_, kind, wall, floors, high, free, own=None): return parapets(house(name, bin_, kind, wall, high / min((2.8, 3.3, 4., 4.8, 6.), key=lambda f: abs(f - high / floors)), high, mass.HELD[str(bin_)]['turn'], free, **(own or {})))


# as in midrise.py: name, building number, kind, wall, floors, height of the main roof, free sides, more
ROWS = [
    # Tribeca and the Financial District
    ('390 Greenwich Street', 1002813, 'glass', '97a3a5', 13, 54, 'NESW', dict(bay=3., x=(.06, .94), y=(.2, .96))),
    ('50 Murray Street', 1001410, 'white', 'c9bfac', 22, 80, 'NESW'),
    ('88 Leonard Street', 1087082, 'white', 'a88468', 21, 65, 'NES'),
    ('One Western Union International Plaza', 1087080, 'bands', 'c2b8a6', 19, 74, 'NES'),
    ('10 Hanover Square', 1000859, 'glass', '6f5c50', 21, 86, 'NESW', dict(glass='39424a', x=(.1, .9), y=(.28, .98))),   # brown metal over the first front of 1972
    ('74 Wall Street', 1001003, 'setback', 'b29b7a', 17, 57, 'NES'),
    ('50 Varick Street', 1002734, 'white', 'b9b5aa', 8, 38, 'NESW'),
    ('250 West Street', 1002814, 'pier', 'b67c5e', 11, 44, 'ESW'),
    ('102 Broad Street (telephone exchange)', 1000016, 'towers', 'a18b7b', 17, 84, 'NESW', dict(bay=4.8, x=(.4, .6), y=(.08, .92))),
    ('The Lara (113 Nassau Street)', 1089790, 'glass', '97a3a5', 30, 100, 'NESW'),
    ('111 Fulton Street', 1001263, 'bands', 'cfc8b8', 10, 39, 'NES'),
    ('161 William Street', 1001269, 'white', 'cfc8b8', 20, 75, 'ESW'),
    ('Tribeca Summit (415 Greenwich Street)', 1002807, 'loft', 'c2b291', 8, 36, 'NSW'),
    ('59 Leonard Street', 1001971, 'setback', 'd0c5af', 15, 56, 'NES', dict(base=())),
    ('Brookdale Battery Park (455 North End Avenue)', 1085815, 'bpc', 'c2b291', 14, 41, 'NESW'),
    ('The Regatta (21 South End Avenue)', 1075698, 'bpc', 'a88468', 9, 27, 'NESW'),
    ('The Cove Club (2 South End Avenue)', 1082813, 'bpc', 'b99970', 9, 26, 'NESW'),
    ('P.S. 276 (55 Battery Place)', 1087945, 'white', 'c2b291', 8, 37, 'NSW'),
    ('37 Wall Street', 1078991, 'office', 'c6b99f', 25, 100, 'NS'),
    ('117 Duane Street', 1001652, 'white', 'd8cdb8', 15, 57, 'NESW'),
    ('40 Leonard Street', 1001967, 'white', 'a88468', 9, 33, 'NSW'),
    ('Truffles Tribeca (34 Desbrosses Street)', 1087707, 'white', 'c9bfac', 14, 46, 'NESW'),
    ('443 Greenwich Street', 1002856, 'pier', '9c5a48', 7, 26, 'NESW'),
    # Hudson Square, SoHo and the Village
    ('One SoHo Square (161 Avenue of the Americas)', 1007824, 'loft', 'aa7259', 14, 58, 'NESW'),
    ('575 Broadway', 1080019, 'pier', 'a5624c', 6, 30, 'NESW'),
    ('585 Washington Street', 1080184, 'bands', 'c2b8a6', 5, 24, 'NESW'),
    ('One Morton Square', 1086104, 'bands', 'a9b0b0', 14, 47, 'NESW'),
    ('The Memphis Downtown (140 Charles Street)', 1011761, 'white', '97624f', 20, 60, 'NESW'),
    ('99 Jane Street', 1085734, 'flats', 'b99970', 12, 38, 'NESW'),
    ('The Greenwich Lane (155 West 11th Street)', 1089806, 'flats', 'a88468', 16, 54, 'NESW', dict(base=())),
    ('175 West 12th Street', 1067315, 'white', 'a5705a', 18, 52, 'NESW'),
    ('Kimmel Center', 1008662, 'white', 'c0a084', 11, 47, 'NESW'),
    ('Mercer Street Residence (240 Mercer Street)', 1066869, 'towers', '96624f', 20, 55, 'NESW'),
    ('40 East 9th Street', 1009091, 'white', 'e0ddd3', 13, 38, 'NESW'),
    ('83 University Place', 1009127, 'pier', 'd5c9b2', 11, 46, 'SW'),
    ('1 Astor Place (750 Broadway)', 1008806, 'pier', 'a06a54', 12, 50, 'NSW'),
    ('The St. Mark (115 East 9th Street)', 1008962, 'white', 'e0ddd3', 20, 54, 'NESW'),
    ('Founders Hall (120 East 12th Street)', 1087924, 'towers', 'c5b89f', 26, 74, 'NESW'),
    ('Third North (75 Third Avenue)', 1006826, 'towers', 'aa7259', 14, 40, 'NESW'),
    ('137 Fourth Avenue', 1077569, 'white', 'b99b7c', 17, 47, 'NESW'),
    ('University Hall (110 East 14th Street)', 1009072, 'towers', 'c5b89f', 20, 57, 'NESW'),
    ('44 East 14th Street', 1009216, 'white', 'c9bfac', 7, 32, 'NESW'),
    ('500 West 21st Street', 1090200, 'bands', 'cfc8b8', 10, 41, 'NESW'),
    ('London Towne House (360 West 22nd Street)', 1013332, 'white', 'e0ddd3', 16, 44, 'NESW'),
    ('Milk Studios (450 West 15th Street)', 1080355, 'loft', 'aa7259', 8, 34, 'NSW'),
    ('330 West 18th Street', 1079152, 'bands', '8a6a58', 4, 15, 'NESW'),
    # the East Side
    ('Red Square (250 East Houston Street)', 1004960, 'towers', 'a5523f', 13, 38, 'NESW'),
    ('The Ludlow (188 Ludlow Street)', 1087955, 'white', '97796a', 23, 70, 'NESW'),
    ('Avalon Bowery Place (11 East 1st Street)', 1087255, 'white', 'cfc8b8', 9, 30, 'NESW'),
    ('175 Delancey Street', 1089451, 'white', 'cfc8b8', 14, 47, 'NESW'),
    ('Amalgamated Dwellings (504 Grand Street)', 1004064, 'flats', 'a0604b', 7, 23, 'NESW', dict(base=())),
    ('New York Eye and Ear Infirmary', 1006511, 'white', 'd8cdb8', 9, 40, 'NESW'),
    ('244 First Avenue (Stuyvesant Town)', 1082871, 'towers', '995f4a', 13, 35, 'NESW'),
    ('331 East 15th Street (school)', 1020419, 'pier', 'cdbb96', 5, 27, 'NESW'),
    ('P.S. 188 (442 East Houston Street)', 1004349, 'pier', 'cdbb96', 5, 24, 'NESW'),
    ('55 Avenue B (school)', 1004627, 'white', 'b9b5aa', 4, 15, 'NESW'),
    ('116 Columbia Street (school)', 1004070, 'towers', 'a5624c', 3, 12, 'NESW'),
    ('259 Madison Street (school)', 1003223, 'white', 'b9b5aa', 4, 15, 'NESW'),
    ('78 Catherine Street (school)', 1083359, 'pier', 'cdbb96', 4, 21, 'NESW'),
    ('M.S. 131 (100 Hester Street)', 1082489, 'bands', 'b09a84', 4, 17, 'NESW'),
    # more lofts, offices, schools and apartment houses; brick or stone after the city's list of historic buildings where it has them, sides without windows where the next house stands as high
    ('418 East 12th Street (school)', 1005974, 'pier', 'd0bd99', 5, 27, 'NSW'),
    ('United States Court of International Trade', 1079223, 'glass', '7d8a8c', 8, 36, 'NES'),
    ('South Cove Plaza (50 Battery Place)', 1085938, 'bpc', 'c2b291', 9, 26, 'NESW'),
    ('75 Morton Street (school)', 1010407, 'loft', 'aa7259', 7, 34, 'NESW'),
    ('240 East 10th Street', 1006416, 'towers', 'c2b291', 15, 49, 'NE'),
    ('40 Mercer Street', 1087559, 'glass', '8a969a', 13, 54, 'NESW'),
    ('Silk Building (14 East 4th Street)', 1008529, 'pier', 'cdbb96', 12, 51, 'NEW'),
    ('Excelsior Steam Power Company (33 Gold Street)', 1077403, 'pier', '9c5a48', 8, 33, 'NE'),
    ('Gateway Plaza, low part (345 South End Avenue)', 1083373, 'white', 'd0bd99', 8, 20, 'EW'),
    ('Riverwatch (70 Battery Place)', 1085778, 'bpc', 'c2b291', 9, 26, 'NESW'),
    ('48 Seventh Avenue', 1011112, 'setback', 'b08066', 20, 58, 'E', dict(base=())),
    ('400 Broome Street', 1007193, 'pier', 'aa7259', 11, 29, 'NSW'),
    ('194 West 4th Street', 1010188, 'white', 'a5624c', 17, 46, 'NE'),
    ('715 Broadway', 1008831, 'office', 'cdbb96', 12, 51, 'ES'),
    ('344 Second Avenue (school)', 1081671, 'bands', 'a88468', 4, 16, 'NESW'),
    ('25 Murray Street', 1001451, 'loft', 'cdbb96', 10, 43, 'NS'),
    ('Alumni Hall (33 Third Avenue)', 1006764, 'towers', 'aa7259', 10, 32, 'NSW'),
    ('The Cezanne (61 Jane Street)', 1011645, 'white', 'a88468', 19, 51, 'NESW'),
    ('145 Stanton Street (school)', 1004323, 'bands', 'b9b5aa', 4, 16, 'NESW'),
    ('176 Broadway', 1001100, 'office', 'c9bfac', 14, 56, 'SW'),
    ('One York Street', 1002736, 'glass', '97a3a5', 7, 24, 'NESW'),
    ("One St. Andrew's Plaza", 1001680, 'bands', 'b09a84', 9, 38, 'ESW'),
    ('505 Greenwich Street', 1086554, 'white', 'c9bfac', 14, 47, 'NEW'),
    ('374 Second Avenue', 1020567, 'pier', 'a88468', 10, 39, 'NW'),
    ('45 Rivington Street', 1005601, 'pier', 'cdbb96', 6, 24, 'NEW'),
    ('320 West 13th Street', 1011689, 'pier', 'a88468', 9, 39, 'NESW'),
    ('333 East 14th Street', 1020402, 'white', 'e0ddd3', 17, 45, 'NS'),
    ('661 Broadway', 1083504, 'office', 'd5c9b2', 12, 46, 'EW'),
    ('214 East 14th Street', 1089710, 'white', 'c2b291', 8, 25, 'NS'),
    ('104 Greene Street', 1007605, 'pier', 'aa7259', 13, 47, 'EW'),
    ('Warren Weaver Hall (251 Mercer Street)', 1008627, 'bands', '96624f', 13, 51, 'NESW'),
    ('53 North Moore Street', 1002127, 'pier', 'c2b291', 6, 24, 'NES'),
    ('57 Reade Street', 1087951, 'glass', '97a3a5', 20, 64, 'NE'),
    ('139 Centre Street', 1002357, 'pier', 'a88468', 9, 32, 'NEW'),
    ('Hamilton House (60 East 9th Street)', 1009092, 'white', 'a5624c', 6, 19, 'NES'),
    ('111 Fourth Avenue', 1008977, 'office', 'aa7259', 13, 57, 'NEW'),
    ('63 Prince Street', 1007929, 'setback', 'aa7259', 15, 56, 'ESW'),
    ('34 West 14th Street', 1009713, 'loft', 'c9bfac', 5, 25, 'NS'),
    ('3 New York Plaza (39 Whitehall Street)', 1087700, 'glass', '7d8a8c', 22, 69, 'NESW'),
    ('133 Greenwich Street', 1089248, 'glass', '8a969a', 30, 102, 'SW'),
    ('604 East 14th Street', 1077502, 'towers', 'aa7259', 17, 46, 'NESW'),
    ('511 Broadway', 1007251, 'pier', 'd5c9b2', 5, 26, 'EW'),
    ('462 Broadway', 1079877, 'pier', 'd5c9b2', 6, 29, 'ESW'),
    ('75 Maiden Lane', 1001112, 'office', 'cdbb96', 12, 44, 'ES'),
    ('P.S. 64 (350 East 10th Street)', 1079685, 'pier', 'a5624c', 5, 27, 'NS'),
    ('The Public Theater (425 Lafayette Street)', 1008774, 'pier', 'a5624c', 4, 21, 'W'),
    ('30 East 9th Street', 1009090, 'white', 'a5624c', 6, 19, 'NSW'),
    ('P.S. 11 (320 West 21st Street)', 1013260, 'pier', 'aa7259', 5, 25, 'NSW'),
    ('182 Broadway', 1001102, 'white', 'b9b5aa', 23, 76, 'NW'),
    ('726 Greenwich Street', 1011843, 'pier', 'a5624c', 10, 26, 'NES'),
    ('60 Fulton Street', 1090416, 'glass', '8a969a', 23, 73, 'NE'),
    ('84 Mercer Street', 1083498, 'pier', 'c9bfac', 6, 30, 'EW'),
    ('137 Avenue of the Americas (school)', 1007378, 'pier', 'cdbb96', 5, 26, 'NES'),
    ('83 Maiden Lane', 1001111, 'bands', 'a88468', 13, 48, 'ES'),
    ('310 East 2nd Street', 1088845, 'white', 'c2b291', 12, 38, 'ES'),
    ('199 Bowery', 1087253, 'towers', 'a88468', 12, 38, 'W'),
    ('Weinstein Hall (5 University Place)', 1080105, 'white', 'a5624c', 9, 27, 'EW'),
    ('7 East 12th Street', 1009390, 'glass', '8a969a', 12, 44, 'S'),
    ('617 Washington Street', 1010404, 'loft', 'c9bfac', 8, 32, 'NSW'),
    ('371 Madison Street', 1003221, 'flats', 'a5624c', 6, 26, 'NESW', dict(base=())),
    ('General Theological Seminary (440 West 21st Street)', 1083575, 'flats', 'a5624c', 6, 17, 'NSW', dict(base=())),
    ('21 Astor Place', 1008807, 'office', 'c2b291', 11, 47, 'NES'),
    ('111 William Street', 1001193, 'office', 'c2b291', 13, 53, 'ES'),
    ('317 East 19th Street (school)', 1020513, 'pier', 'd0bd99', 5, 15, 'NS'),
    ('28 Fifth Avenue', 1009481, 'flats', '9c5a48', 15, 50, 'NEW'),
    ('90 William Street', 1087755, 'bands', '8a6a58', 17, 50, 'NW'),
    ('Butterfield House (37 West 12th Street)', 1077932, 'white', 'b9b5aa', 13, 38, 'NS'),
    ("D'Agostino Hall (110 West 3rd Street)", 1087045, 'white', 'a5624c', 14, 40, 'NW'),
    ('222 West 14th Street', 1067572, 'white', 'a5624c', 15, 47, 'N'),
    ('285 Lafayette Street', 1007931, 'loft', 'cdbb96', 9, 37, 'NESW'),
    ('21 Second Avenue', 1087698, 'white', 'c2b291', 7, 22, 'ESW'),
    ('860 Washington Street', 1089295, 'glass', '8a969a', 10, 52, 'ESW'),
    ('301 First Avenue', 1020438, 'white', 'cfc8b8', 24, 66, 'ESW'),
    ('2 Charlton Street', 1007832, 'white', 'c9bfac', 16, 42, 'NESW'),
    ('171 Varick Street', 1009754, 'loft', 'aa7259', 10, 39, 'ES'),
    ('101 Avenue D', 1089381, 'white', 'b9b5aa', 12, 37, 'NES'),
    ('P.S. 3 (490 Hudson Street)', 1009872, 'pier', 'aa7259', 5, 26, 'ESW'),
    ('336 Broadway', 1085786, 'towers', 'aa7259', 15, 50, 'NSW'),
    ('27 Grand Street (hotel)', 1088405, 'glass', '8a969a', 18, 76, 'NESW'),
    ('Devonshire House (28 East 10th Street)', 1009095, 'flats', '9c5a48', 14, 36, 'NW'),
    ('233 Third Avenue', 1019602, 'white', 'b99970', 16, 44, 'ESW'),
    ('79 Seventh Avenue', 1014544, 'loft', 'c9bfac', 7, 33, 'SW'),
    ('135 Third Avenue', 1019522, 'white', 'c2b291', 17, 46, 'NSW'),
    ('10 Sullivan Street', 1089762, 'white', 'b08066', 16, 62, 'ESW'),
    ('P.F. Collier Building (416 West 13th Street)', 1080266, 'pier', 'b99970', 3, 15, 'NS'),
    ('60 First Avenue', 1005759, 'towers', 'c2b291', 21, 56, 'NESW'),
    ('Mandarin Plaza (376 Broadway)', 1001866, 'towers', 'b99970', 24, 71, 'NEW'),
    ('25 Market Street', 1077812, 'towers', 'c2b291', 15, 42, 'NES'),
    ('560 Broadway', 1007567, 'pier', 'aa7259', 6, 27, 'NEW'),
    ('524 Broadway', 1007238, 'office', 'c9bfac', 11, 44, 'NEW'),
    ('35 West 4th Street', 1008811, 'loft', 'b99970', 13, 52, 'ES'),
    ('2 Elizabeth Street', 1002434, 'white', 'a5624c', 8, 25, 'ESW'),
    ('335 Broadway', 1001883, 'office', 'a88468', 17, 47, 'ES'),
    ('30 Wall Street', 1001019, 'office', 'c9bfac', 12, 50, 'S'),
    ('17 John Street', 1001216, 'office', 'b99970', 15, 53, 'NES'),
    ('28 Laight Street', 1066500, 'pier', '9c5a48', 7, 23, 'NES'),
    ('583 Broadway', 1007955, 'office', 'c9bfac', 12, 56, 'EW'),
    ('The Atalanta (25 North Moore Street)', 1002160, 'setback', 'b9b5aa', 17, 58, 'ES', dict(base=())),
    ('218 West 18th Street', 1082391, 'loft', 'aa7259', 12, 48, 'N'),
    ('58 Washington Square South', 1088844, 'white', 'b99970', 7, 26, 'NSW'),
    ('415 West 13th Street', 1086105, 'loft', 'c2b291', 8, 35, 'NS'),
    ('224 Eldridge Street', 1005537, 'towers', '96624f', 17, 45, 'NESW'),
    ('345 West 13th Street', 1011692, 'loft', 'c9bfac', 7, 23, 'SW'),
    ('96 Trinity Place (school)', 1001037, 'bands', 'a88468', 10, 40, 'NES'),
    ('362 Second Avenue', 1020543, 'flats', 'aa7259', 17, 50, 'ESW'),
    ('162 Second Avenue', 1006434, 'flats', 'aa7259', 16, 46, 'W'),
    ('138 Lafayette Street (hotel)', 1002687, 'white', 'cfc8b8', 14, 56, 'NES'),
    ('38 East 10th Street', 1009098, 'flats', 'b99970', 10, 32, 'NS'),
    ('70 Charlton Street', 1090545, 'white', 'c2b291', 21, 65, 'NS'),
    ('80 Varick Street', 1007118, 'loft', 'b99970', 10, 41, 'NSW'),
    ('80 Elizabeth Street', 1003115, 'loft', 'aa7259', 7, 29, 'SW'),
    ('55 Sullivan Street', 1088605, 'white', 'c9bfac', 9, 32, 'ESW'),
    ('330 Bleecker Street', 1011145, 'flats', 'aa7259', 16, 46, 'NESW', dict(base=())),
    ('210 Lafayette Street', 1087081, 'white', 'a5624c', 11, 41, 'EW'),
    ('Fulton Houses (430 West 17th Street)', 1078411, 'towers', '96624f', 25, 67, 'NESW'),
    ('Fulton Houses (117 Ninth Avenue)', 1078419, 'towers', '96624f', 25, 66, 'NESW'),
    ('Fulton Houses (401 West 18th Street)', 1078445, 'towers', '96624f', 25, 66, 'NESW'),
    ('460 Grand Street', 1004075, 'towers', 'c2b291', 26, 72, 'NESW'),
    ('10 Stanton Street', 1078062, 'towers', 'a5624c', 9, 26, 'ESW'),
    ('826 Broadway', 1009208, 'office', 'c2b291', 11, 46, 'ESW'),
    ('272 West 10th Street (school)', 1080228, 'pier', 'a5624c', 5, 22, 'NEW'),
    ('45 John Street', 1001199, 'office', 'c2b291', 14, 55, 'ES'),
    ('225 Lafayette Street', 1007197, 'office', 'c2b291', 12, 47, 'NW'),
    ('157 Third Avenue', 1019531, 'flats', 'a88468', 20, 58, 'NEW', dict(base=())),
    ('632 Broadway', 1008212, 'office', 'c2b291', 12, 53, 'EW'),
    ('Langdon Building (305 Broadway)', 1001659, 'office', 'c9bfac', 14, 58, 'ES'),
    ('79 Laight Street', 1002815, 'pier', 'a5624c', 9, 26, 'NEW'),
    ('744 Broadway', 1080094, 'pier', 'aa7259', 7, 31, 'NEW'),
    ('41 Broad Street', 1000823, 'office', 'c9bfac', 10, 46, 'SW'),
    ('157 Chambers Street', 1001505, 'flats', 'c2b291', 16, 67, 'S', dict(base=())),
    ('17 Pitt Street', 1077598, 'towers', 'a88468', 26, 72, 'NESW'),
    ('604 East 12th Street (school)', 1079053, 'white', 'a88468', 5, 26, 'NES'),
    ('148 Lafayette Street', 1003051, 'office', 'c2b291', 13, 53, 'ES'),
    ('249 West 17th Street', 1013848, 'pier', 'aa7259', 6, 27, 'NSW'),
    ('150 Broome Street', 1004158, 'towers', 'a88468', 23, 62, 'NESW'),
    ('22 West 14th Street', 1083516, 'white', 'c2b291', 7, 20, 'NS'),
    ('15 Cliff Street', 1085931, 'towers', 'c2b291', 30, 88, 'EW'),
    ('429 Greenwich Street', 1002836, 'pier', 'c2b291', 11, 34, 'SW'),
    ('387 Greenwich Street', 1002124, 'pier', 'a88468', 8, 27, 'NSW'),
    ('238 West 19th Street', 1013885, 'towers', 'b9b5aa', 12, 38, 'NSW'),
    ('71 Thomas Street', 1001621, 'pier', 'b99970', 7, 30, 'SW'),
    ('740 Broadway', 1080092, 'office', 'c9bfac', 12, 50, 'NEW'),
    ('36 Cooper Square', 1008780, 'pier', 'c2b291', 7, 28, 'ESW'),
    ('60 Fifth Avenue', 1009620, 'office', 'c9bfac', 8, 33, 'ES'),
    ('636 Broadway', 1008213, 'office', 'b99970', 12, 54, 'EW'),
    ('275 West 10th Street', 1011743, 'loft', 'a5624c', 12, 40, 'SW'),
    ('53 Park Place', 1001412, 'loft', 'c2b291', 12, 49, 'NSW'),
    ('Bennett Building (99 Nassau Street)', 1001242, 'pier', 'd5c9b2', 10, 46, 'NES'),
    ('580 Broadway', 1007943, 'office', 'c9bfac', 12, 52, 'EW'),
    ('599 Broadway', 1007956, 'loft', 'aa7259', 12, 50, 'NEW'),
    ('The Hubert (7 Hubert Street)', 1086551, 'white', 'b99970', 16, 59, 'NEW'),
    ('261 Canal Street', 1002692, 'pier', 'd5c9b2', 5, 26, 'NS'),
    ('370 Canal Street (hotel)', 1088921, 'white', 'b9b5aa', 21, 69, 'NS'),
    ('154 West 14th Street', 1010633, 'office', 'd0bd99', 12, 44, 'NEW'),
    ('120 Leroy Street', 1010393, 'loft', 'cdbb96', 9, 35, 'NW'),
    ('The Cambridge (175 West 13th Street)', 1010632, 'white', 'e0ddd3', 20, 54, 'ESW'),
    ('56 Pine Street', 1001009, 'pier', 'aa7259', 16, 62, 'NS'),
    ('160 Seventh Avenue', 1068149, 'flats', 'c2b291', 15, 43, 'NESW', dict(base=())),
    ('Battery Pointe (300 Rector Place)', 1065321, 'bpc', 'a5624c', 9, 26, 'NES'),
    ('817 Broadway', 1009134, 'office', 'b08066', 14, 60, 'NE'),
    ('59 West 12th Street', 1066992, 'flats', 'aa7259', 12, 39, 'NS', dict(base=())),
    ('177 Ninth Avenue', 1088184, 'white', 'b9b5aa', 7, 19, 'NESW'),
    ('500 East 14th Street', 1090249, 'white', 'b9b5aa', 7, 24, 'NSW'),
    ('261 Hudson Street', 1090602, 'white', 'b9b5aa', 12, 38, 'NEW'),
    ('242 Broome Street', 1089450, 'glass', '97a3a5', 14, 49, 'SW'),
    ('61 Ninth Avenue', 1090217, 'glass', '97a3a5', 9, 32, 'NE'),
    ('438 East 12th Street', 1090470, 'white', '8a6a58', 7, 28, 'NES'),
    ('163 West 21st Street', 1090668, 'white', 'aa7259', 15, 42, 'NS'),
    ('206 East 4th Street', 1004990, 'pier', 'cdbb96', 5, 24, 'NESW'),
    ('230 East 20th Street', 1090463, 'white', 'cfc8b8', 18, 69, 'NESW'),
]


def hipped(b, low, eaves, high, ridge, look):
    """A pitched roof between two outlines with as many corners."""
    b.loft([(eaves, low), (high, ridge)], look)


def vanderbilt():
    """NYU's law school, 1951: red brick in the manner of 1800 under roofs of green copper; two wings along the streets and a hall between them. Heights are cuts through the laser scan."""
    b = Building('Vanderbilt Hall (40 Washington Square South)', -4180.7, 61.7, -32.8); green, trim, grey = solid('8fb8a2'), solid('d8cdb8'), solid('a9a49a'); brick = S('a5624c', '3f464a', 'd8cdb8', bay=3.1, floor=4.3, x=(.32, .68), y=(.2, .78), every=0, gloss=.6, vary=.5, deep=.35)
    hall = S('a5624c', '3f464a', 'd8cdb8', bay=5.2, floor=9.4, x=(.3, .7), y=(.12, .86), gloss=.6, vary=.3, deep=.4)
    for s in (1, -1):
        p = lambda *q: [(s * x, y, z) for x, y, z in q]; o = [(11.6, -29.6), (15.7, -29.6), (15.7, -31.4), (29.3, -31.4), (29.3, 31.2), (15.7, 31.2), (15.7, 29.6), (11.6, 29.6)]; b.prism([(s * x, y) for x, y in o], 0, 18.9, brick, False)
        for q in (((29.3, -31.4, 18.9), (29.3, 31.2, 18.9), (22, 31.2, 21.9), (22, -31.4, 21.9)), ((22, -31.4, 21.9), (22, 31.2, 21.9), (19.5, 23, 21.9), (19.5, -23, 21.9)), ((11.6, -29.6, 18.9), (11.6, 29.6, 18.9), (19.5, 23, 21.9), (19.5, -23, 21.9))): b.face(p(*q), green if q[0][2] < 20 else grey)
        for t in (31.2, -31.4): u = np.sign(t); b.face(p((29.3, t, 18.9), (22, t, 21.9), (15.7, t, 18.9)), brick); b.face(p((22, t, 21.9), (19.5, 23 * u, 21.9), (15.7, 29.6 * u, 18.9), (15.7, t, 18.9)), green); b.face(p((15.7, 29.6 * u, 18.9), (19.5, 23 * u, 21.9), (11.6, 29.6 * u, 18.9)), green)
        for y in (18, -18): b.box(s * 22, y, 2.6, 1.2, 20.5, 26, brick)
        for y in (-1, -7): b.box(s * 16.3, y, 1.2, 3, 22, 29.3, trim)
        f = Front(b, (s * 29.3, -31.4 * s), (s * 29.3, 31.3 * s)); f.box(0, f.width, 18.1, 18.95, trim, .5); f.box(0, f.width, 5.0, 5.4, trim, .15)
    b.prism([(18.2, -18), (22.9, -18), (22.9, 17), (18.2, 17)], 20.5, 25.7, S('a5624c', '3f464a', bay=2.6, floor=4.6, x=(.3, .7), y=(.35, .8)), grey); b.prism([(-23.4, -8.4), (-18.4, -8.4), (-18.4, 4), (-23.4, 4)], 20.5, 25.7, S('a5624c', '3f464a', bay=2.6, floor=4.6, x=(.3, .7), y=(.35, .8)), grey)
    b.prism([(-15, -13.4), (15, -13.4), (15, 5.6), (-15, 5.6)], 0, 20.1, [hall, None, hall, None], False); [b.face([(-18.2, y, 20.1 + (y < 0) * 1.2), (18.2, y, 20.1 + (y < 0) * 1.2), (18.2, -4.5, 25.3), (-18.2, -4.5, 25.3)], green) for y in (5.6, -13.4)]
    b.prism([(-11.6, -31), (11.6, -31), (11.6, -13.4), (-11.6, -13.4)], 0, 10.8, brick, False); b.flat(ccw([(-11.6, -31), (11.6, -31), (11.6, -13.4), (-11.6, -13.4)]), 10.8, None, [[(-4.6, -30), (3.6, -30), (3.6, -25), (-4.6, -25)]]); b.prism([(-4.6, -30), (3.6, -30), (3.6, -25), (-4.6, -25)], 6.8, 10.8, brick, False); b.flat([(-4.6, -30), (3.6, -30), (3.6, -25), (-4.6, -25)], 6.8, grey)
    b.prism([(-11.6, 27.4), (11.6, 27.4), (11.6, 30.2), (-11.6, 30.2)], 0, 6, brick, grey); return b


def mills():
    """Mills House No. 1, a hotel for poor men of 1896 by Ernest Flagg: two square blocks of pale brick, each around a court under a glass pyramid, wide eaves and roofs of tiles. Heights from the scan."""
    b = Building('Mills House No. 1 (160 Bleecker Street)', -4241, -172.9, -32.4); tile, rim, glass, trim = solid('b48f6c'), solid('dccfa6'), solid('6a7277', shine=.25), solid('d8cdb8'); wall = S('d0bd99', '3b4246', 'dccfa6', bay=1.9, floor=3.2, x=(.3, .7), y=(.22, .76), gloss=.55, vary=.6, deep=.3)
    side = S('b99b7c', '3b4246', bay=1.9, floor=3.2, x=(.3, .7), y=(.22, .76), gloss=.55, vary=.6, deep=.3)
    for x0, x1 in ((-31.2, -1.6), (1.6, 31.2)):
        o = lambda e: [(x0 - e, -14.4 - e), (x1 + e, -14.4 - e), (x1 + e, 14.5 + e), (x0 - e, 14.5 + e)]; b.prism(o(0), 0, 33.6, [wall, side if x1 < 0 else wall, wall, wall if x0 < 0 else side], False)
        b.prism(o(1.1), 33.2, 33.9, rim, False); b.flat(ccw(o(1.1)), 33.2, trim); b.loft([(33.9, o(1.1)), (34.6, o(-2.2))], rim); b.loft([(34.6, o(-2.2)), (35.8, o(-6.6))], tile); c = o(-6.6); b.flat(c, 35.8, tile)
        a = lambda e: [(x0 + 6.6 + e, -7 + e), (x1 - 8 - e, -7 + e), (x1 - 8 - e, 8.4 - e), (x0 + 6.6 + e, 8.4 - e)]; b.prism(a(0), 35.8, 37.3, trim, False); b.loft([(37.3, a(0)), (39.6, a(6.2))], glass, glass)
    b.prism([(-6, -5), (4.5, -5), (4.5, 6), (-6, 6)], 0, 37, side, tile); b.prism([(-9.6, -.6), (-5.4, -.6), (-5.4, 4.2), (-9.6, 4.2)], 35.8, 42.2, solid('8f8272')); return b


def fulton_market():
    """The market hall of 1983 at the Seaport: brick, a canopy all around and one large hipped roof of grey metal with gables, a well for machines in its middle. Heights from the scan."""
    b = Building('Fulton Market Building', -4471.7, -2581.5, -56.3); roof, rim, mech = solid('a7afb1', shine=.15), solid('c7cbca', shine=.15), solid('a9aaa6'); wall = S('a5624c', '3b4549', 'c9beab', bay=5.2, floor=6.4, x=(.14, .86), y=(.1, .82), gloss=.7, vary=.4, deep=.5)
    low, up, top = [(-26, -31), (25, -31.8), (22.8, 31.2), (-26.2, 32)], [(-21.6, -27.6), (25, -28.2), (22.8, 31.2), (-21.8, 32)], [(-8.8, -12.8), (12.4, -12.8), (11.2, 18.6), (-9, 18.6)]
    b.prism(low, 0, 12.8, wall, rim); b.prism(up, 12.8, 16.3, wall, False); b.loft([(16.3, up), (22.4, top)], roof); b.loft([(5.4, [(-30.2, -35.6), (31.2, -37.4), (27.1, 34.8), (-31.4, 37.3)]), (7.1, low)], rim); b.prism(top, 20.9, 22.4, rim, False); b.flat(top, 20.9, solid('8d8f8c'))
    for q in ((-1.4, 8.6, 4.6, 13, 26), (-5, -1.4, 5, 3.4, 23.4), (-3, -10.6, 8, -5.6, 23)): b.prism([(q[0], q[1]), (q[2], q[1]), (q[2], q[3]), (q[0], q[3])], 20.9, q[4], mech)
    for x, y, u, v in ((-7.4, 31.6, 0, -1), (8, 31.4, 0, -1), (-7.2, -27.8, 0, 1), (12, -28, 0, 1), (-21.8, 17, 1, 0), (-21.7, -12, 1, 0), (23.4, 15.4, -1, 0), (24.4, -13, -1, 0)):
        p, q = (x - 4.4 * v, y - 4.4 * u), (x + 4.4 * v, y + 4.4 * u); r = (x + u * .05, y + v * .05); m = (x + u * 5.8, y + v * 5.8); b.face([(*p, 16.2), (*q, 16.2), (*r, 19)], wall); b.face([(*p, 16.2), (*r, 19), (*m, 19)], rim); b.face([(*q, 16.2), (*m, 19), (*r, 19)], rim)
    return b


def furman():
    """NYU's Furman Hall, 2004: brick above a base of stone, and a long vaulted roof of metal. Heights from the scan."""
    b = Building('Furman Hall (245 Sullivan Street)', -4121.4, 5.1, -32.8); wall, low = S('aa7259', '46525a', 'cfc8b8', bay=3.0, floor=4.4, x=(.24, .76), y=(.18, .84), gloss=.7, vary=.45, deep=.35), S('cfc8b8', '46525a', bay=4.6, floor=4.6, x=(.14, .86), y=(.12, .86), gloss=.7, vary=.4, deep=.4); metal, mech = solid('b9bdbb', shine=.3), solid('a9aaa6')
    b.prism([(-26.4, -16.4), (13, -16.4), (13, -10.8), (-26.4, -10.8)], 0, 18, low); b.prism([(13, -16.4), (26.4, -16.4), (26.4, 16.3), (22.6, 16.3), (22.6, -10.8), (13, -10.8)], 0, 14, low); o = [(-26.4, -10.8), (22.6, -10.8), (22.6, 16.3), (-26.4, 16.3)]; b.prism(o, 0, 14, low, False); b.prism(o, 14, 35.6, wall)
    s = [(15.2, 35.6), (15, 39), (12, 42), (9, 43.8), (6, 44.7), (3, 45), (0, 44.5), (-3, 43.4), (-6, 41.3), (-8, 39.2), (-8.2, 35.6)]
    for (y0, z0), (y1, z1) in zip(s, s[1:]): b.face([(-25.4, y0, z0), (11.4, y0, z0), (11.4, y1, z1), (-25.4, y1, z1)], metal)
    for x in (-25.4, 11.4): b.face([(x, y, z) for y, z in s], S('8f9a9d', '46525a', bay=2.3, floor=4.6, x=(.08, .92), y=(.1, .95), gloss=.9))
    b.prism([(11.4, -7.6), (19.6, -7.6), (19.6, 13.4), (11.4, 13.4)], 35.6, 40.4, mech); return b


def south210():
    """210 South Street, printing works of a newspaper from 1927 on: pale concrete, wide bays between piers and closed ends towards the river, a small tower under a copper roof. Heights from the scan, bays by eye."""
    b = Building('210 South Street', -3808.9, -2259.7, 11.6); pale, mech, cap = solid('cbc6b9'), solid('a9aaa6'), solid('8fb8a2'); bays = S('cbc6b9', '3a4347', 'b5afa2', bay=5.6, floor=5.1, x=(.12, .88), y=(.16, .82), every=0, gloss=.6, vary=.5, deep=.5, start=3.6); slots = S('cbc6b9', '3a4347', bay=2.6, floor=17, x=(.36, .64), y=(.2, .85), gloss=.6, vary=.3, deep=.5)
    b.prism([(-71.7, -11.8), (-56, -11.8), (-56, 22.1), (-71.7, 22.1)], 0, 8.7, bays); b.prism([(-56, -22), (71.6, -22), (71.6, -8.4), (16, -8.4), (16, -.1), (10.2, -.1), (10.2, 22.1), (-56, 22.1)], 0, 24.2, bays)
    for x0, x1 in ((-56.2, -47.4), (2.4, 11.6), (62.8, 71.8)): b.prism([(x0, -22.6), (x1, -22.6), (x1, -20), (x0, -20)], 0, 26, slots, pale)
    b.prism([(2.4, -15.2), (11.6, -15.2), (11.6, -6.2), (2.4, -6.2)], 24.2, 38.4, S('cbc6b9', '3a4347', bay=2.3, floor=14, x=(.34, .66), y=(.14, .82), gloss=.6, vary=.3, deep=.6), False); b.prism([(2.1, -15.5), (11.9, -15.5), (11.9, -5.9), (2.1, -5.9)], 38.4, 39.2, pale, False); hipped(b, [(2.1, -15.5), (11.9, -15.5), (11.9, -5.9), (2.1, -5.9)], 39.2, 41.4, [(5.6, -12), (8.4, -12), (8.4, -9.4), (5.6, -9.4)], cap); b.flat([(5.6, -12), (8.4, -12), (8.4, -9.4), (5.6, -9.4)], 41.4, cap)
    for q in ((-29.6, 5.6, -14, 14, 28.3), (-49, -2, -43, 6, 29), (-49, -21, -43, -14, 27.5), (17, -21, 22, -15, 27.4)): b.prism([(q[0], q[1]), (q[2], q[1]), (q[2], q[3]), (q[0], q[3])], 24.2, q[4], mech)
    return b


def meyer():
    """NYU's Meyer Hall, 1971: slabs of dark red sandstone, glass only in tall slots between them."""
    return shape('Meyer Hall (707 Broadway)', 1008818, S('a0584a', '2f3436', bay=6.4, floor=10.8, x=(.42, .58), y=(.04, .97), gloss=.7, vary=.3, deep=.6))


def high_line():
    """450 West 14th Street: the brick stump of 1932 that the High Line runs through, and the glass offices put on it in 2013."""
    return shape('High Line Building (450 West 14th Street)', 1012223, [(20, S('b99970', '3b4246', bay=4.4, floor=4.4, x=(.14, .86), y=(.2, .84), gloss=.6, vary=.5, deep=.3)), (999, glazed('97a3a5', '46565f', bay=1.5, floor=4))])


def own():
    mcc = S('a18b7b', '2f3436', bay=2.2, floor=3.35, x=(.4, .6), y=(.08, .92), gloss=.6, vary=.3, deep=.5)   # slits as high as a floor in ribbed concrete
    brown = S('b09a84', '3b4246', 'a08a74', bay=6, floor=4.6, kind='bands', x=(.02, .98), y=(.42, .84), gloss=.7, vary=.4, deep=.4); from lower import city
    return [parapets(b) for b in (vanderbilt(), south210(), city('Metropolitan Correctional Center', 1001678, mcc, turn=-70.7, least=1.5), meyer(), high_line(), shape('Borough of Manhattan Community College', 1066406, brown))] + [mills(), fulton_market(), furman()]


def young():
    """Younger than the scan: outlines and steps from the aerial photograph of 2024, heights of the steps by eye."""
    out = []; put = lambda name, x, y, turn, blocks: out.append(parapets(pile(name, x, y, turn, blocks))); mech = solid('a9aaa6'); f = dict(gloss=.75, vary=.45, deep=.3)
    cream = S('d5c9b2', '46525a', 'cfc8b8', bay=3.0, floor=4.2, x=(.14, .86), y=(.14, .88), **f)
    put('555 Greenwich Street', -4941, -243.2, -7., [((-15, -29.5, 15, 30), 0, 50, cream), ((-10, -22, 15, 23), 50, 71, cream), ((0, -12, 14, 20), 71, 84, cream), ((3, -6, 11, 14), 84, 88.4, mech)])
    dark = glazed('55595b', '33414a', floor=3.7); o = [(-23.6, 14), (-7, 14), (-7, 12), (-2, 12), (-2, 5), (9, 4), (23.5, .5), (23.5, -13.8), (-23.6, -13.8)]
    put('185 Broadway', -5066.4, -2174.4, -30.8, [(o, 0, 38, dark), ([(-15, 9), (-3, 9), (-3, 4.8), (9, 3.8), (23, .4), (23, -13.4), (-15, -13.4)], 38, 98, dark), ((-13, -13, 12, 3), 98, 114, dark), ((-4.4, -12.6, 3.4, -3), 114, 123.4, mech)])
    grey = S('8b8b88', '39434a', bay=3, floor=3.2, x=(.14, .86), y=(.14, .88), **f)
    put('91 Leonard Street', -4581.6, -1410.8, -27.1, [([(-27, 18), (27.5, 14.4), (24.6, -12.4), (-26, -8)], 0, 9, grey), ([(5, 15.4), (27, 14), (24.4, -12), (5, -10.6)], 9, 56, grey), ((-20, 2, 5, 16), 9, 50, grey), ((8, -9.6, 16, 10), 56, 63.8, mech)])
    bronze = glazed('6f6f6b', '39464d', bay=3, floor=4.5); put('412 West 15th Street', -4734.1, 1318.9, -29.2, [((-15.5, -16, 15.5, 16), 0, 24, bronze), ((-15.4, -8.2, 15.4, 10), 24, 56, bronze), ((-15.4, -8.2, 5.6, 8), 56, 78, bronze), ((-8, -5, 2, 5), 78, 82.6, mech)])
    glass = glazed('97a3a5', '46565f', bay=1.5, floor=3.3); put('215 Pearl Street', -4757.5, -2529, -55.4, [([(-10.2, 14.4), (10.3, 18), (7, -17.2), (-10.2, -17.8)], 0, 108, glass), ([(-10, 14), (1, 15.8), (1, -17), (-10, -17.4)], 108, 122, glass), ((-9, -16, -1.4, 12), 122, 128.6, mech)])
    lime = S('d3c6ab', '3b4246', 'cfc8b8', bay=3.4, floor=3.3, x=(.26, .74), y=(.16, .84), gloss=.65, vary=.5, deep=.4); u = [(-22.5, 27), (20.5, 28), (20.5, 10), (12, 10.5), (12, 15), (3, 15), (3, 9.5), (-8, 9.5), (-8, -7), (2.5, -7), (2.5, -12), (14, -12), (14, -9), (20, -8.5), (20, -27), (-22.5, -28)]
    put('70 Vestry Street', -5155.5, -748.9, -9., [(u, 0, 34, lime), ([(-18.8, 23.4), (12, 24), (12, 15), (3, 15), (3, 9.5), (-8, 9.5), (-8, -7), (2.5, -7), (2.5, -12), (14, -12), (14, -23), (-18.8, -24)], 34, 41.4, lime), ([(-15.6, 20), (0, 20), (0, 9.8), (-8, 9.8), (-8, -7.2), (0, -7.2), (0, -20.4), (-15.6, -20.4)], 41.4, 45.4, lime)])
    clear = glazed('b4c0c2', '5b6c74', bay=3, floor=4.5, y=(.1, .98), vary=.35); put('799 Broadway', -3531.4, 267.8, -29.7, [([(-31.5, 14), (24, 14), (31, -5.5), (5, -14), (2, -9), (-14, -9), (-14, -11.5), (-31.5, -11.5)], 0, 28, clear), ([(-30, 9), (25, 9), (29, -4.4), (5.4, -12), (3, -8), (-30, -8)], 28, 42, clear), ([(-22, 5), (22, 5), (26, -4), (6, -10), (4, -6), (-22, -6)], 42, 55, clear), ((-18, -4, 14, 3), 55, 59, mech)])
    dane = S('b0a596', '46525a', bay=3.6, floor=3.6, x=(.16, .84), y=(.16, .88), **f); put('77 Charlton Street', -4763.2, -265.4, -7., [((-15, -30, 15, 30), 0, 8, dane), *(((-15, a, 15, b_), 8, 40, dane) for a, b_ in ((9.4, 30), (-30, -9))), *(((-12, a, 12, b_), 40, 50.4, dane) for a, b_ in ((9.4, 26), (-26, -9))), ((-9, 12, 8, 22), 50.4, 55.8, mech), ((-9, -22, 8, -12), 50.4, 55.8, mech)])
    put('165 Broome Street', -3033.5, -1499.6, -21.6, [([(-31, 22), (16.5, 21.5), (16.5, 16), (30, 16), (30, -11), (7, -11), (7, -21.5), (-31, -21.5)], 0, 6, grey), ([(-24, 16.4), (30, 16), (30, 0), (-6, 0), (-6, -19.6), (-24, -19.6)], 6, 43, S('b9b0a2', '46525a', bay=3, floor=3.2, x=(.18, .82), y=(.18, .84), **f)), ((-15, -1, 4, 8), 43, 46.3, mech)])
    return out


def buildings(): return [drawn(*r) for r in ROWS] + own() + young()
