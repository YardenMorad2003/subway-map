"""Big ordinary buildings below 22nd Street in the shape that the laser scan of 2017 shows (mass.py), and a few younger ones after the city's aerial photograph of 2024.

Measured: outlines, steps and heights; for those younger than the scan the steps are read off the photograph and their heights are by eye, up to the height in the city's footprints.
Walls: brick or stone and its colour from the city's list of historic buildings, OpenStreetMap or published descriptions where there is one, else by eye. Made up: which of the kinds of window in midrise.py a building gets.
"""
import numpy as np

import kit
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
    ('43 Exchange Place', 1078991, 'office', 'c6b99f', 25, 100, 'NS'),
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
    ('230 East 20th Street', 1090463, 'white', 'cfc8b8', 18, 69, 'NESW'),
    # houses of 12 floors and more; kind and colour from year, use, listed material and the measured colour of the walls
    ('8 Stone Street', 1087618, 'white', 'cdbb96', 43, 124, 'N'),
    ('151 Maiden Lane', 1082759, 'glass', '7d8a8c', 33, 91, 'NSW'),
    ('6 Water Street', 1090472, 'glass', '7d8a8c', 29, 94, 'ES'),
    ('4 Platt Street', 1089243, 'white', 'a5705a', 28, 85, 'NSW'),
    ('76 Beaver Street', 1000833, 'setback', 'a5705a', 26, 92, 'NSW'),
    ('160 Broadway', 1079040, 'office', 'c6b99f', 16, 68, 'W'),
    ('11 Stone Street', 1000041, 'glass', '7d8a8c', 27, 76, 'S'),
    ('84 William Street', 1001113, 'office', 'dcd7c9', 20, 71, 'SW'),
    ('55 John Street', 1079064, 'office', '8e8a83', 17, 62, 'SW'),
    ('849 Broadway', 1080133, 'office', '96624f', 21, 71, 'NE'),
    ('196 Park Row', 1077438, 'white', 'dcd7c9', 25, 68, 'NESW'),
    ('395 Broadway', 1002221, 'office', 'cdbb96', 15, 62, 'NE'),
    ('90 Franklin Street', 1001924, 'setback', 'b9b5aa', 17, 62, 'SW'),
    ('80 Gold Street', 1083348, 'towers', 'b99970', 26, 72, 'NSW'),
    ('205 Avenue C', 1082803, 'towers', '8a6a58', 23, 61, 'NESW'),
    ('371 Broadway', 1001937, 'loft', 'b99970', 19, 64, 'EW'),
    ('45 Christopher Street', 1010699, 'loft', '7f4a3b', 13, 50, 'NSW'),
    ('108 Third Avenue', 1087620, 'glass', '7d8a8c', 21, 64, 'NEW'),
    ('62 Essex Street', 1083428, 'towers', 'a5705a', 23, 62, 'NESW'),
    ('Morse Building (138 Nassau Street)', 1001354, 'office', '6a4236', 14, 59, 'ESW'),
    ('37 Washington Square W', 1008877, 'flats', 'a5705a', 16, 50, 'ES'),
    ('20 Fifth Avenue', 1009429, 'flats', 'cdbb96', 17, 50, 'NESW'),
    ('24 John Street', 1001105, 'bands', '7f4a3b', 21, 75, 'N'),
    ('15 Charles Street', 1010899, 'towers', '7f4a3b', 18, 50, 'SW'),
    ('100 Seventh Avenue', 1013813, 'flats', 'a5705a', 19, 58, 'ESW'),
    ('161 Front Street', 1089746, 'glass', '7d8a8c', 31, 86, 'SW'),
    ('250 South End Avenue', 1065089, 'white', '8e8a83', 12, 37, 'NEW'),
    ('44 Beaver Street', 1000850, 'office', '8e8a83', 12, 46, 'N'),
    ('9 Murray Street', 1001446, 'office', 'a5705a', 12, 51, 'S'),
    ('133 West 21st Street', 1014771, 'pier', 'd5c9b2', 12, 46, 'S'),
    ('116 Nassau Street', 1079094, 'office', 'a5705a', 12, 47, 'SW'),
    ('166 Duane Street', 1001531, 'office', '7f4a3b', 12, 50, 'NE'),
    ('170 Second Avenue', 1006435, 'flats', 'd5c9b2', 15, 47, 'NW'),
    ('Bingham Building (658 Broadway)', 1008455, 'office', '8e8a83', 13, 48, 'NEW'),
    ('Brittany Hall (787 Broadway)', 1009112, 'flats', 'b99970', 16, 46, 'ES'),
    ('151 West 17th Street', 1085965, 'white', 'd5c9b2', 8, 25, 'NS'),
    ('90 Trinity Place', 1001035, 'bands', '7f4a3b', 15, 63, 'NE'),
    ('350 Broadway', 1001838, 'loft', 'e0ddd3', 12, 50, 'ESW'),
    ('176 Avenue of the Americas', 1088982, 'white', '8e8a83', 14, 46, 'ESW'),
    ('1 Cooper Square', 1006580, 'towers', 'b99970', 14, 38, 'NESW'),
    ('82 Wall Street', 1000877, 'office', '8e8a83', 12, 46, 'ESW'),
    ('1 William Street (Banca Commerciale)', 1078995, 'office', 'c9bfac', 12, 45, 'NESW'),
    ('40 Fifth Avenue', 1009539, 'flats', '6a4236', 15, 50, 'NES'),
    ('Rubin Hall (35 Fifth Avenue)', 1009250, 'flats', 'a5705a', 15, 46, 'SW'),
    ('323 Second Avenue', 1019591, 'flats', '7f4a3b', 16, 50, 'NESW'),
    ('1 Christopher Street', 1010692, 'flats', '7f4a3b', 16, 47, 'NES'),
    ('50 Franklin Street', 1088222, 'glass', '7d8a8c', 18, 56, 'NS'),
    ('180 Ludlow Street', 1087953, 'white', '7f4a3b', 20, 68, 'EW'),
    ('335 Greenwich Street', 1001553, 'flats', 'd0bd99', 17, 52, 'NW'),
    ('30 Vesey Street', 1001237, 'office', '7f4a3b', 18, 66, 'SW'),
    ('Gouverneur Gardens (605 Water Street)', 1003141, 'towers', '96624f', 21, 58, 'NESW'),
    ('90 Morton Street', 1080188, 'pier', '7f4a3b', 12, 45, 'NEW'),
    ('2 Cooper Square', 1088207, 'white', '7f4a3b', 16, 47, 'ES'),
    ('627 Broadway', 1008237, 'office', 'cfc8b8', 10, 46, 'EW'),
    ('130 Fulton Street', 1087245, 'pier', 'a5705a', 12, 46, 'NE'),
    ('100 Greenwich Street', 1090417, 'white', 'c6b99f', 25, 68, 'EW'),
    ('72 Spring Street', 1007214, 'office', '96624f', 12, 46, 'NW'),
    ('Tisch Hall (44 West Fourth Street)', 1077346, 'white', 'cdbb96', 15, 45, 'NES'),
    ('201 West 17th Street', 1086067, 'white', '6a4236', 12, 40, 'NES'),
    ('85 West Broadway', 1088224, 'white', 'e0ddd3', 13, 42, 'NW'),
    ('120 Fourth Avenue', 1009212, 'towers', '96624f', 20, 54, 'ES'),
    ('52 East Fourth Street', 1006566, 'glass', '7d8a8c', 19, 65, 'W'),
    ('55 West 13th Street', 1009722, 'office', 'b99970', 9, 43, 'S'),
    ('261 Broadway', 1001473, 'pier', 'b99970', 12, 46, 'ES'),
    ('245 West 17th Street', 1013849, 'office', 'b99970', 12, 46, 'NS'),
    ('523 Greenwich Street', 1089705, 'glass', '7d8a8c', 20, 56, 'W'),
    ('117 East Second Street', 1005743, 'towers', '7f4a3b', 20, 53, 'NESW'),
    ('Gouverneur Gardens (604 Water Street)', 1003212, 'towers', '96624f', 21, 56, 'NESW'),
    ('Gouverneur Gardens (35 Montgomery Street)', 1003215, 'towers', '96624f', 21, 56, 'NESW'),
    ('2 West 13th Street', 1009617, 'office', '96624f', 12, 50, 'NE'),
    ('29 Third Avenue', 1006737, 'loft', '7f4a3b', 11, 44, 'NW'),
    ('Gouverneur Gardens (305 Madison Street)', 1083402, 'towers', '96624f', 21, 56, 'NESW'),
    ('24 Waverly Place', 1008822, 'pier', '7f4a3b', 11, 45, 'NE'),
    ('225 Eighth Avenue', 1087948, 'white', '96624f', 14, 37, 'E'),
    ('157 Varick Street', 1080160, 'setback', 'b08066', 16, 61, 'NS'),
    ('19 West 4th Street', 1080098, 'office', 'e0ddd3', 8, 33, 'NES'),
    ('220 West 19th Street', 1013884, 'office', 'dcd7c9', 12, 46, 'NS'),
    ('35 East Ninth Street', 1009101, 'flats', '8e8a83', 10, 31, 'NSW'),
    ('38 Warren Street', 1079156, 'pier', 'b99970', 10, 35, 'ES'),
    ('110 Greenwich Street', 1001051, 'flats', '7f4a3b', 13, 39, 'NE'),
    ('23 Fifth Avenue', 1009224, 'flats', '96624f', 15, 47, 'ESW'),
    ('24 Varick Street', 1002169, 'white', '8e8a83', 12, 37, 'NSW'),
    ('258 Broadway', 1077426, 'pier', 'a88468', 8, 40, 'NE'),
    ('125 Third Avenue', 1082118, 'white', 'cdbb96', 16, 48, 'NSW'),
    ('105 Third Avenue', 1066718, 'white', 'e0ddd3', 17, 47, 'EW'),
    ('11 Beach Street', 1002733, 'pier', 'a5705a', 10, 40, 'ESW'),
    ('160 Broadway, second house', 1079039, 'office', '6a4236', 12, 46, 'E'),
    ('130 Water Street', 1000884, 'white', 'c6b99f', 12, 41, 'NEW'),
    ('56 Cooper Square', 1008776, 'loft', 'b9b5aa', 12, 46, 'NE'),
    ('55 Hudson Street (Tribeca)', 1001544, 'pier', 'a5705a', 10, 37, 'NEW'),
    ('125 Walker Street', 1084583, 'white', '8a6a58', 13, 40, 'NESW'),
    ('123 Third Avenue', 1088500, 'glass', '7d8a8c', 17, 64, 'NW'),
    ('49 Fifth Avenue', 1009275, 'flats', '96624f', 16, 47, 'NW'),
    ('345 West 14th Street', 1013007, 'white', 'c6b99f', 11, 37, 'S'),
    ('39 Fifth Avenue', 1009251, 'flats', '96624f', 14, 49, 'EW'),
    ('40 Bond Street', 1008495, 'glass', '8a969a', 11, 37, 'NS'),
    ('520 West 19th Street', 1012282, 'white', 'b9b5aa', 11, 38, 'N'),
    ('71 Nassau Street', 1001215, 'office', 'e0ddd3', 16, 63, 'NES'),
    ('205 West 19th Street', 1013979, 'pier', '96624f', 12, 47, 'NS'),
    ('23 Greenwich Avenue', 1010852, 'white', 'e0ddd3', 15, 42, 'ESW'),
    ('72 Seventh Avenue', 1013735, 'flats', '96624f', 20, 57, 'NE'),
    ('129 Lafayette Street', 1002673, 'pier', 'cdbb96', 12, 46, 'NW'),
    ('14 Washington Place', 1008812, 'flats', '6a4236', 14, 44, 'NSW'),
    ('41 Fifth Avenue', 1009252, 'flats', '7f4a3b', 15, 50, 'NW'),
    ('74 Fifth Avenue', 1009719, 'pier', 'e0ddd3', 12, 46, 'ES'),
    ('26 Beaver Street', 1085816, 'office', 'b9b5aa', 19, 72, 'NS'),
    ('66 Charlton Street', 1088206, 'glass', '7d8a8c', 20, 57, 'N'),
    ('49 Ann Street', 1089326, 'white', 'c2b291', 18, 58, 'NES'),
    ('New York Evening Post Building (20 Vesey Street)', 1001235, 'office', 'e0ddd3', 12, 49, 'S'),
    ('529 West 20th Street', 1012294, 'office', 'd0bd99', 11, 43, 'S'),
    ('166 West 18th Street', 1087846, 'glass', '8a969a', 14, 45, 'NW'),
    ('40 First Avenue', 1005758, 'towers', '7f4a3b', 16, 43, 'NESW'),
    ('120 Greenwich Street', 1001050, 'office', 'cdbb96', 13, 49, 'NES'),
    ('70 Charlton Street, north tower', 1090546, 'white', '7f4a3b', 21, 64, 'NS'),
    ('257 West 17th Street', 1013847, 'pier', 'd5c9b2', 10, 36, 'NSW'),
    ('275 Greenwich Street', 1081076, 'towers', 'd5c9b2', 11, 31, 'NSW'),
    ('487 Broadway', 1007047, 'office', 'd0bd99', 13, 51, 'NEW'),
    ('45 Allen Street', 1075792, 'towers', 'b08066', 14, 38, 'NESW'),
    ('106 Fulton Street', 1001195, 'office', '7f4a3b', 15, 54, 'NW'),
    ('364 Broadway', 1001862, 'office', '8e8a83', 12, 48, 'ESW'),
    ('11 Waverly Place', 1008838, 'flats', 'e0ddd3', 12, 37, 'ES'),
    ('476 Broadway', 1007013, 'pier', '7f4a3b', 11, 47, 'EW'),
    ('330 Spring Street', 1087495, 'glass', '7d8a8c', 12, 41, 'NW'),
    ('2 Cooper Square, second house', 1088594, 'white', '7f4a3b', 16, 46, 'EW'),
    ('114 Liberty Street', 1001041, 'office', 'a88468', 11, 51, 'NS'),
    ('303 Elizabeth Street', 1084825, 'white', '7f4a3b', 12, 34, 'ESW'),
    ('133 Pitt Street', 1088482, 'white', '7f4a3b', 12, 34, 'NESW'),
    ('130 West 19th Street', 1087501, 'white', 'e0ddd3', 13, 45, 'NS'),
    ('9 Maiden Lane', 1001098, 'office', '8e8a83', 15, 65, 'NS'),
    ('696 Broadway', 1008789, 'pier', 'e0ddd3', 10, 41, 'SW'),
    ('54 Eighth Avenue', 1011066, 'towers', '7f4a3b', 17, 46, 'NEW'),
    ('6 Harrison Street', 1066447, 'pier', 'a5705a', 8, 32, 'ES'),
    ('127 Eighth Avenue', 1088116, 'white', 'b99970', 7, 25, 'ESW'),
    ('625 Broadway', 1008238, 'office', 'b9b5aa', 12, 47, 'EW'),
    ('377 Broadway', 1001940, 'loft', '96624f', 11, 50, 'NEW'),
    ('67 Third Avenue', 1084498, 'bands', '8e8a83', 11, 41, 'N'),
    ('350 West Broadway', 1088502, 'white', 'd0bd99', 14, 44, 'EW'),
    ('530 Broadway', 1007561, 'office', 'dcd7c9', 11, 46, 'SW'),
    ('255 Hudson Street', 1087494, 'glass', '7d8a8c', 12, 37, 'EW'),
    ('509 Avenue of the Americas', 1010653, 'white', 'd0bd99', 16, 46, 'ES'),
    ('52 Duane Street', 1001673, 'office', '7f4a3b', 10, 42, 'NW'),
    ('153 West 21st Street', 1089626, 'white', 'b99970', 14, 42, 'NS'),
    ('611 Washington Street', 1010398, 'office', 'e0ddd3', 9, 35, 'NEW'),
    ('139 West 19th Street', 1078655, 'pier', '6a4236', 8, 31, 'NS'),
    ('50 Norfolk Street', 1004154, 'towers', 'a5705a', 14, 38, 'NESW'),
    ('126 Water Street', 1000881, 'white', 'a5705a', 26, 77, 'E'),
    ('Scholastic Building (557 Broadway)', 1088114, 'white', 'cfc8b8', 13, 40, 'EW'),
    ('47 East Ninth Street', 1009100, 'towers', 'e0ddd3', 14, 37, 'NS'),
    ('363 West 20th Street', 1013243, 'flats', '6a4236', 16, 44, 'SW'),
    ('Tribeca Grand Hotel (2 Avenue of the Americas)', 1088221, 'white', 'a5705a', 8, 27, 'NESW'),
    ('113 Fourth Avenue', 1066890, 'pier', 'd0bd99', 8, 34, 'SW'),
    ('380 West 12th Street', 1012049, 'flats', 'a5705a', 7, 26, 'NESW'),
    ('295 First Avenue', 1020428, 'white', 'a5705a', 19, 51, 'NE'),
    ('165 Chambers Street', 1066317, 'towers', '96624f', 11, 31, 'NSW'),
    ('280 Rector Place', 1065199, 'towers', 'd0bd99', 9, 26, 'NSW'),
    ('598 Broadway', 1007945, 'office', 'e0ddd3', 12, 52, 'EW'),
    ('210 East 15th Street', 1019521, 'towers', 'cdbb96', 14, 38, 'NS'),
    ('122 West 12th Street', 1088864, 'flats', '8e8a83', 13, 37, 'NS'),
    ('486 Avenue of the Americas', 1009609, 'white', 'c6b99f', 16, 44, 'ESW'),
    ('33 Rector Street', 1000792, 'loft', 'dcd7c9', 15, 59, 'NEW'),
    ('52 Watts Street', 1087915, 'white', '8e8a83', 18, 50, 'NS'),
    ('375 Avenue of the Americas', 1010249, 'flats', 'dcd7c9', 16, 50, 'NEW'),
    ('124 Hudson Street', 1002166, 'white', 'b9b5aa', 11, 35, 'NW'),
    ('704 Broadway', 1008790, 'office', 'b9b5aa', 13, 53, 'W'),
    ('195 Hudson Street', 1002857, 'loft', '96624f', 7, 32, 'NEW'),
    ('200 Lafayette Street', 1007223, 'pier', '96624f', 7, 28, 'ES'),
    ('47 Hudson Street', 1001543, 'pier', 'a5705a', 10, 39, 'ESW'),
    ('684 Broadway', 1008506, 'pier', '8e8a83', 12, 46, 'ESW'),
    ('135 William Street', 1001192, 'office', 'dcd7c9', 16, 62, 'NE'),
    ('237 East 20th Street', 1019614, 'flats', '96624f', 10, 32, 'NS'),
    ('40 University Place', 1009238, 'flats', 'cdbb96', 12, 40, 'NESW'),
    ('713 Broadway', 1008817, 'bands', '8e8a83', 13, 50, 'NE'),
    ('530 Broadway, second house', 1007560, 'office', 'dcd7c9', 11, 43, 'SW'),
    ('148 Madison Street', 1084603, 'white', 'dcd7c9', 11, 38, 'NSW'),
    ('60 East 12th Street', 1009001, 'towers', 'a88468', 13, 36, 'NEW'),
    ('246 West 17th Street', 1087766, 'loft', 'b99970', 10, 37, 'NS'),
    ('1 East Second Street', 1086133, 'white', 'b99970', 6, 17, 'NW'),
    ('849 Broadway, second house', 1080132, 'office', 'cdbb96', 9, 35, 'ES'),
    ('600 Washington Street', 1086101, 'white', 'e0ddd3', 8, 24, 'NES'),
    ('311 West Broadway', 1002961, 'white', 'dcd7c9', 9, 28, 'EW'),
    ('354 Broadway', 1001839, 'office', '7f4a3b', 11, 52, 'EW'),
    ('91 Bowery', 1082490, 'white', 'a5705a', 18, 51, 'NW'),
    ('708 Broadway', 1080090, 'office', '8e8a83', 10, 33, 'NEW'),
    ('51 Avenue A', 1005761, 'flats', 'a5705a', 12, 38, 'NEW'),
    ('46 Water Street', 1000854, 'loft', '6a4236', 11, 42, 'ESW'),
    ('55 Third Avenue', 1006807, 'towers', 'dcd7c9', 12, 34, 'NEW'),
    ('112 Eleventh Avenue', 1012284, 'loft', '7f4a3b', 8, 28, 'NEW'),
    ('61 Chrystie Street', 1084615, 'white', '8e8a83', 11, 41, 'E'),
    ('313 East 17th Street', 1020430, 'bands', 'e0ddd3', 9, 35, 'NS'),
    ('206 West 17th Street', 1013814, 'pier', 'a5705a', 12, 47, 'NE'),
    ('11 East Broadway', 1003379, 'white', '6a4236', 15, 55, 'NE'),
    ('65 East Houston Street', 1007894, 'white', '7f4a3b', 10, 31, 'NEW'),
    ('71 Murray Street', 1001421, 'white', 'b09a7d', 17, 51, 'NS'),
    ('718 Broadway', 1008793, 'pier', 'b9b5aa', 11, 46, 'EW'),
    ('8 Union Square South', 1087833, 'white', 'b9b5aa', 15, 38, 'NE'),
    ('10 East 12th Street', 1009294, 'pier', '7f4a3b', 12, 47, 'NS'),
    ('65 Worth Street', 1079275, 'pier', 'b99970', 7, 30, 'SW'),
    ('179 Seventh Avenue', 1068187, 'towers', 'a88468', 15, 46, 'NW'),
    # the largest of those that were still plain, made the same way
    ('126 Avenue C', 1075834, 'white', 'b08066', 7, 20, 'NSW'),
    ('16 Clarkson Street', 1009757, 'pier', 'a5705a', 6, 26, 'NSW'),
    ('21 Spring Street', 1007484, 'white', '7f4a3b', 7, 20, 'NESW'),
    ('115 Pitt Street', 1004151, 'white', '8e8a83', 6, 18, 'NESW'),
    ('500 West 21st Street, second house', 1090199, 'white', '8e8a83', 8, 26, 'NESW'),
    ('652 Hudson Street', 1011690, 'pier', 'a5705a', 6, 23, 'ESW'),
    ('15 Waverly Place', 1008839, 'flats', 'b08066', 9, 27, 'SW'),
    ('48 Stanton Street', 1005626, 'loft', '8a6a58', 7, 26, 'ESW'),
    ('123 Mangin Street', 1004062, 'pier', 'dcd7c9', 5, 23, 'NES'),
    ('203 Rivington Street', 1004081, 'pier', 'b99970', 6, 26, 'NEW'),
    ('158 Hester Street', 1087278, 'white', '7f4a3b', 7, 26, 'NW'),
    ('546 Broadway', 1007564, 'pier', 'a5705a', 5, 24, 'EW'),
    ('504 Broadway', 1079922, 'pier', 'd0bd99', 6, 23, 'EW'),
    ('650 Washington Street', 1011980, 'white', 'b99970', 7, 20, 'NESW'),
    ('801 Broadway', 1009138, 'flats', 'd5c9b2', 7, 27, 'NES'),
    ('274 East Fourth Street', 1004617, 'white', '7f4a3b', 8, 22, 'NESW'),
    ('465 Greenwich Street', 1002929, 'pier', '96624f', 6, 25, 'NSW'),
    ('General Theological Seminary, Tenth Avenue wing', 1088996, 'pier', 'a5705a', 5, 20, 'NSW'),
    ('130 Barrow Street', 1010422, 'loft', 'dcd7c9', 6, 24, 'NES'),
    ('140 Thompson Street', 1008024, 'pier', 'a5705a', 6, 22, 'EW'),
    ('436 East Tenth Street', 1004551, 'loft', 'cdbb96', 7, 28, 'N'),
    ('85 Eighth Avenue', 1076128, 'towers', 'd5c9b2', 6, 19, 'NE'),
    ('The Ross Building (771 Greenwich Street)', 1011368, 'pier', 'cfc3ab', 7, 26, 'NESW'),
    ('137 Baxter Street', 1003086, 'loft', 'b08066', 5, 24, 'SW'),
    ('Peck Slip School (1 Peck Slip)', 1001363, 'bands', 'a5705a', 7, 23, 'ESW'),
    ('107 Suffolk Street', 1004301, 'pier', 'b99970', 5, 24, 'NE'),
    ('85 Fourth Avenue', 1008968, 'white', 'b08066', 7, 20, 'NSW'),
    ('479 Greenwich Street', 1010288, 'pier', 'dcd7c9', 6, 29, 'SW'),
    ('514 Broadway', 1007235, 'pier', 'a5705a', 6, 30, 'EW'),
    ('112 Ludlow Street', 1005326, 'bands', 'a5705a', 5, 17, 'EW'),
    ('22 East 14th Street', 1009394, 'pier', '7f4a3b', 6, 26, 'NS'),
    ('128 Mott Street', 1087662, 'pier', 'a5705a', 7, 27, 'W'),
    ('91 Chambers Street', 1001629, 'white', 'd0bd99', 8, 25, 'NS'),
    ('699 Broadway', 1008819, 'bands', '8e8a83', 5, 20, 'ESW'),
    ('132 Broome Street', 1004078, 'bands', '96624f', 4, 13, 'NESW'),
    ('100 Jane Street', 1084803, 'white', 'b99970', 9, 26, 'NES'),
    ('121 Reade Street', 1085521, 'white', 'dcd7c9', 12, 31, 'NS'),
    ('610 Broadway', 1008209, 'glass', '7d8a8c', 9, 31, 'ESW'),
    ('211 East 18th Street', 1019581, 'white', '96624f', 7, 20, 'NSW'),
    ('63 Downing Street', 1066793, 'towers', 'dcd7c9', 9, 31, 'ESW'),
    ('78 Ridge Street', 1075794, 'loft', '96624f', 6, 19, 'SW'),
    ('48 Beach Street', 1002125, 'pier', '7d8a8c', 7, 27, 'N'),
    ('239 Canal Street', 1002675, 'office', '96624f', 6, 24, 'NES'),
    ('137 Duane Street', 1001607, 'pier', 'd0bd99', 7, 29, 'NS'),
    ('157 Varick Street, second house', 1080159, 'loft', '96624f', 7, 28, 'ES'),
    ('409 Lafayette Street', 1008771, 'office', 'dcd7c9', 6, 25, 'EW'),
    ('295 Greenwich Street', 1066187, 'pier', 'b99970', 8, 31, 'NSW'),
    ('New Era Building (495 Broadway)', 1007252, 'office', 'cdbb96', 8, 36, 'EW'),
    ('333 Hudson Street', 1010374, 'office', 'dcd7c9', 10, 35, 'NE'),
    ('510 West 21st Street', 1012299, 'loft', 'cdbb96', 8, 26, 'NE'),
    ('644 Greenwich Street', 1010405, 'flats', 'c2b291', 11, 35, 'NE'),
    ('354 Broome Street', 1007129, 'pier', 'a5705a', 6, 28, 'NESW'),
    ('724 East Fifth Street', 1004415, 'pier', 'cdbb96', 6, 26, 'NSW'),
    ('87 Third Avenue', 1006851, 'flats', 'cdbb96', 8, 24, 'NSW'),
    ('117 Ninth Avenue', 1078418, 'white', '96624f', 7, 19, 'NESW'),
    ('740 Broadway, second house', 1088676, 'office', 'dcd7c9', 7, 29, 'EW'),
    ('311 Greenwich Street', 1075706, 'towers', 'd0bd99', 10, 31, 'NW'),
    ('79 Worth Street', 1001874, 'pier', 'a88468', 6, 26, 'NS'),
    ('Knickerbocker Village (100 Cherry Street), house 1', 1091021, 'flats', '7f4a3b', 12, 36, 'NES'),
    ('8 Ludlow Street', 1003806, 'loft', 'e0ddd3', 5, 21, 'NESW'),
    ('606 East 13th Street', 1079061, 'white', 'a5705a', 10, 27, 'NSW'),
    ('44 Orchard Street', 1003998, 'pier', '96624f', 5, 24, 'ESW'),
    ('2 Henry Street', 1003375, 'pier', 'b08066', 5, 25, 'NESW'),
    ('110 Horatio Street', 1012127, 'pier', '7f4a3b', 6, 25, 'NEW'),
    ('298 Mulberry Street', 1008180, 'towers', '7f4a3b', 8, 21, 'ESW'),
    ('230 East 15th Street', 1019519, 'white', '8e8a83', 14, 37, 'NS'),
    ('444 West 19th Street', 1012565, 'pier', '96624f', 9, 37, 'N'),
    ('222 Second Avenue', 1006510, 'pier', 'b99970', 6, 24, 'ESW'),
    ('806 Broadway', 1009006, 'white', '96624f', 9, 27, 'ESW'),
    ('84 Third Avenue', 1088780, 'white', '6a4236', 9, 28, 'NE'),
    ('150 East Fourth Street', 1005760, 'loft', 'b08066', 5, 20, 'NESW'),
    ('342 East 14th Street', 1006521, 'bands', 'd5c9b2', 4, 12, 'NS'),
    ('443 Broadway', 1003023, 'pier', 'd0bd99', 5, 24, 'EW'),
    ('43 Avenue A', 1005762, 'flats', 'b99970', 12, 38, 'ESW'),
    ('Knickerbocker Village (100 Cherry Street), house 2', 1091017, 'flats', '7f4a3b', 9, 29, 'EW'),
    ('604 East 14th Street, second house', 1077503, 'white', 'e0ddd3', 8, 25, 'NESW'),
    ('78 Seventh Avenue', 1013775, 'flats', 'a5705a', 6, 20, 'NES'),
    ('214 West Houston Street', 1088511, 'white', '7f4a3b', 8, 23, 'NS'),
    ('525 West 20th Street', 1012295, 'pier', '8a6a58', 9, 35, 'S'),
    ('636 Greenwich Street', 1010406, 'pier', 'd5c9b2', 8, 32, 'ES'),
    ('10 Downing Street', 1008350, 'flats', 'dcd7c9', 7, 20, 'NES'),
    ('303 Mercer Street', 1008836, 'pier', 'd5c9b2', 6, 24, 'NEW'),
    ('Knickerbocker Village (100 Cherry Street), house 3', 1091018, 'flats', '7f4a3b', 12, 38, 'NSW'),
    ('18 West 14th Street', 1009714, 'white', '96624f', 6, 19, 'NES'),
    ('Knickerbocker Village (100 Cherry Street), house 4', 1091016, 'flats', '7f4a3b', 12, 38, 'ESW'),
    ('183 Varick Street', 1009752, 'office', 'd0bd99', 6, 26, 'NE'),
    ('643 Greenwich Street', 1089890, 'white', '7f4a3b', 6, 18, 'ESW'),
    ('345 South End Avenue', 1083376, 'towers', '7d8a8c', 7, 20, 'NSW'),
    ('Knickerbocker Village (100 Cherry Street), house 5', 1091014, 'flats', '7f4a3b', 12, 38, 'EW'),
    ('18 Washington Place', 1008810, 'pier', 'b99970', 8, 36, 'NE'),
    ('439 West 14th Street', 1012530, 'pier', 'a5705a', 4, 16, 'NS'),
    ('25 Bond Street', 1087669, 'white', 'cdbb96', 10, 32, 'NS'),
    ('475 Avenue of the Americas', 1010577, 'towers', '7f4a3b', 6, 20, 'NE'),
    ('421 East 13th Street', 1087654, 'white', '8e8a83', 8, 25, 'NS'),
    ('184 Thompson Street', 1008266, 'towers', 'a5705a', 9, 28, 'NW'),
    ('38 East First Street', 1006110, 'flats', '6a4236', 5, 19, 'NS'),
    ('80 Rutgers Slip', 1084418, 'towers', '6a4236', 10, 29, 'NESW'),
    ('377 Greenwich Street', 1087575, 'white', '6a4236', 11, 35, 'NW'),
    ('Knickerbocker Village (100 Cherry Street), house 6', 1091015, 'flats', '7f4a3b', 12, 37, 'NESW'),
    ('39 East 12th Street', 1009204, 'pier', 'cdbb96', 8, 33, 'NS'),
    ('156 Front Street', 1001136, 'flats', 'cdbb96', 9, 27, 'NESW'),
    ('406 Broome Street', 1066733, 'pier', '7f4a3b', 7, 27, 'NESW'),
    ('Knickerbocker Village (100 Cherry Street), house 7', 1091020, 'flats', '7f4a3b', 12, 38, 'NW'),
    ('Knickerbocker Village (100 Cherry Street), house 8', 1091023, 'flats', '7f4a3b', 12, 38, 'ESW'),
    ('196 Stanton Street', 1088333, 'towers', '7f4a3b', 8, 23, 'NES'),
    ('115 Crosby Street', 1007930, 'pier', '7f4a3b', 6, 24, 'NEW'),
    ('St. George Academy (3 Taras Shevchenko Place)', 1006643, 'bands', 'cfc8b8', 6, 21, 'SW'),
    ('322 FDR Drive', 1003139, 'pier', 'a5705a', 8, 28, 'NESW'),
    ('31 North Moore Street', 1002161, 'pier', 'b9b5aa', 8, 26, 'NS'),
    ('132 Franklin Street', 1002128, 'pier', 'd5c9b2', 6, 26, 'ES'),
    ('144 West 14th Street', 1010637, 'pier', 'd5c9b2', 7, 26, 'NS'),
    ('Knickerbocker Village (100 Cherry Street), house 9', 1077591, 'flats', '7f4a3b', 12, 38, 'ESW'),
    ('591 Broadway', 1007950, 'office', 'b9b5aa', 8, 30, 'EW'),
    ('63 University Place', 1083156, 'flats', 'cdbb96', 12, 31, 'NW'),
    ('451 Broadway', 1003020, 'office', 'dcd7c9', 8, 32, 'EW'),
    ('Knickerbocker Village (100 Cherry Street), house 10', 1077585, 'flats', '7f4a3b', 12, 38, 'NE'),
    ('7 East 13th Street', 1009403, 'loft', '96624f', 5, 23, 'NS'),
    ('93 Prince Street', 1007983, 'pier', '7f4a3b', 6, 25, 'ES'),
    ('620 East 13th Street', 1004927, 'white', 'e0ddd3', 10, 28, 'NESW'),
    ('145 Avenue of the Americas', 1087061, 'pier', 'cdbb96', 8, 34, 'ESW'),
    ('600 Broadway', 1007946, 'office', 'b9b5aa', 8, 30, 'EW'),
    ('320 East 22nd Street', 1020564, 'white', 'b99970', 8, 27, 'N'),
    ('121 Avenue of the Americas', 1083493, 'loft', 'b99970', 6, 23, 'NE'),
    ('300 Albany Street', 1000436, 'white', 'dcd7c9', 9, 26, 'NE'),
    ('56 Crosby Street, back of 514 Broadway', 1007234, 'pier', 'a5705a', 9, 35, 'EW'),
    ('14 Reade Street', 1078613, 'office', 'd5c9b2', 7, 26, 'NES'),
    ('193 East Broadway', 1003704, 'pier', '96624f', 6, 29, 'NEW'),
    ('130 Prince Street', 1007712, 'office', 'e0ddd3', 5, 23, 'NE'),
    ('427 West Street', 1012044, 'flats', '96624f', 7, 21, 'SW'),
    ('125 East 12th Street', 1009014, 'towers', 'b99970', 11, 30, 'NS'),
    ('318 East 15th Street', 1020414, 'bands', 'c6b99f', 8, 32, 'NS'),
    ('350 Bleecker Street', 1011189, 'towers', 'a5705a', 7, 20, 'NES'),
    ('524 East 14th Street', 1090264, 'white', 'b99970', 7, 24, 'NS'),
    ('836 Broadway', 1009209, 'office', 'b99970', 8, 32, 'W'),
    ('73 Wooster Street', 1007311, 'loft', 'b99970', 5, 21, 'EW'),
    ('360 Avenue of the Americas', 1008904, 'towers', 'b09a7d', 7, 19, 'NSW'),
    ('113 East 13th Street', 1084305, 'white', '96624f', 12, 34, 'NS'),
    ('223 Second Avenue', 1006906, 'flats', 'b09a7d', 7, 26, 'NE'),
    ('534 Hudson Street', 1011185, 'loft', '7f4a3b', 7, 22, 'NW'),
    ('214 East 21st Street', 1019626, 'loft', 'dcd7c9', 7, 28, 'N'),
    ('460 West 20th Street', 1012607, 'white', 'dcd7c9', 9, 23, 'NW'),
    ('13 University Place', 1008833, 'office', 'e0ddd3', 6, 26, 'NW'),
    ('46 Henry Street', 1003345, 'white', '6a4236', 12, 37, 'N'),
    ('80 Warren Street', 1001488, 'flats', 'e0ddd3', 6, 21, 'S'),
    ('9 Barrow Street', 1076078, 'pier', 'd5c9b2', 8, 33, 'NW'),
    ('300 West 20th Street', 1013220, 'white', '7f4a3b', 6, 23, 'NE'),
    ('169 Hudson Street', 1002844, 'pier', 'a88468', 7, 30, 'E'),
    ('251 West 19th Street', 1013970, 'pier', 'dcd7c9', 11, 41, 'NS'),
    ('14 Leonard Street', 1001998, 'pier', 'dcd7c9', 8, 28, 'NS'),
    ('29 Ninth Avenue', 1012238, 'pier', 'cdbb96', 6, 27, 'ES'),
    ('531 West 21st Street', 1012309, 'loft', '7f4a3b', 7, 25, 'NS'),
    ('38 Laight Street', 1086557, 'pier', 'cfc3ab', 8, 26, 'S'),
    ('93 Greene Street', 1007673, 'pier', 'cfc3ab', 6, 26, 'ESW'),
    ('383 West Broadway', 1007310, 'pier', 'b99970', 6, 27, 'EW'),
    ('628 Broadway', 1008211, 'office', 'a5705a', 6, 29, 'EW'),
    ('70 Mulberry Street', 1066494, 'pier', '96624f', 6, 25, 'SW'),
    ('422 Avenue of the Americas', 1009504, 'towers', 'dcd7c9', 12, 35, 'ESW'),
    ('19 West Houston Street', 1086552, 'white', '6a4236', 9, 34, 'NEW'),
    ('474 West Broadway', 1008028, 'pier', 'b99970', 5, 22, 'EW'),
    ('50 East Eighth Street', 1008837, 'white', 'b08066', 6, 19, 'NESW'),
    ('670 Broadway', 1008467, 'office', 'a5705a', 6, 26, 'ESW'),
    ('181 Second Avenue', 1006836, 'loft', 'c2b291', 5, 17, 'NE'),
    ('516 West 20th Street', 1012290, 'loft', 'b09a7d', 6, 24, 'NSW'),
    ('52 Varick Street', 1002735, 'pier', 'c2b291', 8, 30, 'NEW'),
    ('Independence Plaza, low houses', 1086184, 'white', 'e0ddd3', 5, 15, 'NE'),
    ('292 Greenwich Street', 1086584, 'bands', '7d8a8c', 3, 14, 'NESW'),
    ('287 Henry Street', 1003736, 'bands', 'cfc8b8', 4, 15, 'NSW'),
    ('292 South Street', 1003143, 'bands', '8e8a83', 4, 15, 'NESW'),
    ('584 Washington Street', 1010388, 'bands', 'c6b99f', 4, 16, 'NESW'),
    ('86 Catherine Street', 1083357, 'bands', '8e8a83', 4, 15, 'NESW'),
    ('106 West Eleventh Street', 1010543, 'bands', '6a4236', 4, 15, 'NS'),
    ('570 Grand Street', 1084722, 'towers', '96624f', 3, 9, 'NEW'),
    ('311 West Broadway, second house', 1087488, 'white', 'c6b99f', 9, 32, 'NEW'),
    ('139 Wooster Street', 1087530, 'white', '96624f', 10, 26, 'EW'),
    ('71 Laight Street', 1090481, 'pier', 'e0ddd3', 7, 27, 'NE'),
    ('28 Vestry Street', 1002859, 'white', 'd5c9b2', 11, 33, 'ESW'),
    ('71 Laight Street, second house', 1002818, 'pier', '7f4a3b', 7, 27, 'NW'),
    ('Knickerbocker Village (100 Cherry Street), house 11', 1091019, 'flats', '7f4a3b', 12, 38, 'EW'),
    ('22 Battery Place', 1085492, 'pier', 'a5705a', 3, 11, 'NESW'),
    ('70 Reade Street', 1001640, 'pier', 'cfc3ab', 7, 31, 'NS'),
    ('91 Walker Street', 1002329, 'office', '96624f', 6, 24, 'NE'),
    ('195 Chrystie Street', 1005719, 'office', 'cdbb96', 9, 32, 'EW'),
    ('548 West 22nd Street', 1012318, 'glass', '7d8a8c', 5, 20, 'NS'),
    ('57 Greene Street', 1007297, 'pier', '7f4a3b', 6, 26, 'E'),
    ('391 West Broadway', 1007312, 'pier', 'a5705a', 6, 26, 'EW'),
    ('272 Cherry Street', 1003211, 'white', 'b99970', 16, 43, 'NESW'),
    ('154 West 18th Street', 1014671, 'pier', 'cdbb96', 8, 37, 'N'),
    ('21 Dey Street', 1001070, 'loft', 'e0ddd3', 6, 22, 'NSW'),
    ('447 West 18th Street', 1087721, 'white', '7f4a3b', 12, 37, 'NS'),
    ('483 Broadway', 1007048, 'office', 'cdbb96', 5, 22, 'EW'),
    ('198 Monroe Street', 1003214, 'pier', 'b99970', 6, 26, 'NESW'),
    ('140 Seventh Avenue', 1068033, 'white', '96624f', 7, 20, 'NESW'),
    ('621 Water Street', 1078940, 'pier', '7f4a3b', 5, 24, 'NESW'),
    ('456 West 19th Street', 1088185, 'white', 'a5705a', 12, 37, 'NW'),
    ('182 West Houston Street', 1008380, 'white', 'b9b5aa', 13, 36, 'NES'),
    ('140 Delancey Street', 1004305, 'pier', '96624f', 5, 20, 'NESW'),
    ('188 Seventh Avenue', 1014075, 'towers', 'a5705a', 14, 38, 'ES'),
    ('60 Pine Street', 1001008, 'pier', '8a6a58', 6, 24, 'NS'),
    ('107 Grand Street', 1003017, 'office', 'b9b5aa', 8, 34, 'NW'),
    ('50 Prince Street', 1007525, 'towers', '7f4a3b', 7, 23, 'NE'),
    ('434 Broadway', 1003025, 'office', 'd0bd99', 9, 39, 'SW'),
    ('161 Hudson Street', 1086556, 'pier', 'a88468', 9, 35, 'NE'),
    ('20 North Moore Street', 1002147, 'pier', '7d8a8c', 9, 36, 'NW'),
    ('110 Leroy Street', 1010394, 'office', 'a88468', 9, 35, 'NE'),
    ('379 West Broadway', 1007309, 'office', 'b99970', 5, 23, 'EW'),
    ('220 East 22nd Street', 1019647, 'flats', 'a5705a', 10, 30, 'NS'),
    ('503 Canal Street', 1088827, 'white', '7f4a3b', 10, 34, 'ESW'),
    ('490 Greenwich Street', 1076084, 'loft', '6a4236', 6, 24, 'EW'),
    ('71 Jackson Street', 1003140, 'bands', 'b99970', 6, 22, 'NESW'),
    ('100 Hudson Street', 1002012, 'pier', 'cdbb96', 10, 39, 'NSW'),
    ('105 Wooster Street', 1007713, 'pier', 'cdbb96', 6, 26, 'EW'),
    ('50 Clinton Street', 1090182, 'white', 'e0ddd3', 7, 24, 'EW'),
    ('285 Delancey Street', 1004066, 'pier', '96624f', 5, 25, 'NESW'),
    ('375 West Broadway', 1007308, 'office', 'd5c9b2', 5, 23, 'EW'),
    ('1 1/2 Fifth Avenue', 1078085, 'flats', 'cdbb96', 5, 18, 'NSW'),
    ('58 Avenue A', 1005010, 'flats', '96624f', 6, 20, 'NESW'),
    ('24 Avenue B', 1004976, 'white', 'b99970', 6, 22, 'NES'),
    ('88 University Place', 1009283, 'office', '8e8a83', 11, 41, 'NE'),
    ('217 West 19th Street', 1013977, 'white', 'd0bd99', 11, 36, 'S'),
    ('43 Fifth Avenue', 1009272, 'flats', 'b09a7d', 11, 42, 'ESW'),
    ('419 Lafayette Street', 1008773, 'office', 'e0ddd3', 8, 39, 'EW'),
    ('88 East Fourth Street', 1085556, 'white', 'a5705a', 9, 26, 'NS'),
    ('579 Broadway', 1007953, 'pier', 'dcd7c9', 5, 23, 'EW'),
    ('103 Waverly Place', 1080117, 'pier', 'd0bd99', 9, 32, 'ES'),
    ('30 Crosby Street', 1079134, 'pier', '7f4a3b', 7, 30, 'EW'),
    ('100 Vandam Street', 1010360, 'glass', '7d8a8c', 6, 24, 'NW'),
    ('408 Broadway', 1002338, 'office', '8a6a58', 5, 23, 'EW'),
    ('433 West Street', 1078335, 'flats', 'd5c9b2', 7, 24, 'NW'),
    ('177 Eighth Avenue', 1013219, 'loft', 'b99970', 6, 19, 'ESW'),
    ('42 Eighth Avenue', 1011064, 'towers', '96624f', 17, 46, 'SW'),
    ('157 Hudson Street', 1088445, 'pier', 'b08066', 5, 20, 'NESW'),
    ('145 Baxter Street', 1087044, 'white', 'b99970', 8, 23, 'NW'),
    ('478 Broadway', 1079887, 'pier', 'e0ddd3', 6, 26, 'EW'),
    ('27 Wooster Street', 1089842, 'white', 'b9b5aa', 8, 27, 'NE'),
    ('4 Washington Place', 1008816, 'pier', '8e8a83', 11, 46, 'NW'),
    ('35 East 12th Street', 1009206, 'pier', 'a5705a', 9, 36, 'NS'),
    ('491 Greenwich Street', 1010290, 'pier', 'd5c9b2', 10, 41, 'W'),
    ('80 Gold Street, second house', 1083356, 'white', '96624f', 6, 18, 'NESW'),
    ('433 Broadway', 1090587, 'white', 'b9b5aa', 7, 26, 'ES'),
    ('84 Wooster Street', 1007286, 'office', 'e0ddd3', 7, 27, 'NW'),
    ('15 Bialystoker Place', 1088884, 'white', '7f4a3b', 11, 30, 'NEW'),
    ('16 East 12th Street', 1009333, 'pier', '96624f', 8, 34, 'NS'),
    ('28 Stuyvesant Street', 1088854, 'loft', 'd5c9b2', 6, 27, 'NSW'),
    ('255 Lafayette Street', 1007524, 'loft', 'dcd7c9', 6, 20, 'NESW'),
    ('140 Baruch Place', 1077594, 'loft', 'cdbb96', 6, 20, 'NESW'),
    ('52 Thomas Street', 1001619, 'loft', 'dcd7c9', 7, 26, 'NES'),
    ('415 Washington Street', 1088611, 'white', 'd0bd99', 9, 27, 'NW'),
    ('375 Greenwich Street', 1002114, 'pier', 'e0ddd3', 8, 34, 'SW'),
    ('Independence Plaza, low houses, second house', 1083241, 'towers', '7f4a3b', 4, 12, 'E'),
    ('220 West Broadway', 1002154, 'pier', 'b9b5aa', 10, 36, 'ESW'),
    ('442 West 18th Street', 1080363, 'pier', 'b09a7d', 3, 14, 'NS'),
    ('77 Bleecker Street', 1077826, 'pier', 'd5c9b2', 7, 29, 'EW'),
    ('410 West 13th Street', 1082469, 'white', '7f4a3b', 8, 23, 'NS'),
    ('532 West 22nd Street', 1080300, 'loft', '96624f', 5, 23, 'N'),
    ('84 Hudson Street', 1001994, 'pier', 'a5705a', 7, 26, 'NSW'),
    ('2 York Street', 1002738, 'white', '96624f', 6, 22, 'NEW'),
    ('203 East 16th Street', 1019536, 'pier', 'cdbb96', 6, 28, 'S'),
    ('224 West 18th Street', 1086198, 'white', '96624f', 12, 37, 'NS'),
    ('176 West Broadway', 1002002, 'white', '7f4a3b', 10, 27, 'NES'),
    ('325 Broadway', 1079211, 'office', 'd5c9b2', 5, 24, 'NEW'),
    ('185 Avenue B', 1089953, 'white', 'd5c9b2', 7, 23, 'NSW'),
    ('88 Bleecker Street', 1008236, 'white', 'b9b5aa', 7, 20, 'NEW'),
    ('66 West 12th Street', 1083136, 'loft', 'b99970', 8, 32, 'NS'),
    ('138 William Street', 1001189, 'loft', '7f4a3b', 7, 28, 'NW'),
    ('188 Avenue C', 1083145, 'towers', 'e0ddd3', 10, 28, 'NESW'),
    ('229 Mulberry Street', 1007530, 'white', 'e0ddd3', 7, 25, 'E'),
    ('91 Seventh Avenue', 1014571, 'flats', 'd0bd99', 6, 23, 'NW'),
    ('10 Avenue D', 1078045, 'white', '96624f', 10, 30, 'NESW'),
    ('141 Wooster Street', 1008015, 'pier', '96624f', 8, 31, 'EW'),
    ('1 Bond Street', 1008423, 'pier', '7f4a3b', 6, 28, 'NSW'),
    ('222 East 19th Street', 1019596, 'white', 'a88468', 12, 33, 'NS'),
    ('114 East 13th Street', 1009030, 'white', 'e0ddd3', 16, 49, 'NES'),
    ('708 Greenwich Street', 1011760, 'pier', 'b08066', 6, 23, 'ES'),
    ('16 Hudson Street', 1077399, 'pier', '96624f', 6, 24, 'NESW'),
    ('305 West 13th Street', 1011714, 'white', '7f4a3b', 6, 19, 'S'),
    ('520 Broadway', 1007237, 'office', 'c2b291', 11, 46, 'W'),
    ('77 Bleecker Street, second house', 1077824, 'pier', 'b99970', 10, 39, 'EW'),
    ('147 West 15th Street', 1014546, 'flats', 'cdbb96', 12, 38, 'NS'),
    ('67 Franklin Street', 1001905, 'pier', 'b9b5aa', 9, 36, 'NE'),
    ('479 Broadway', 1007050, 'pier', 'e0ddd3', 5, 24, 'EW'),
    ('165 Grand Street', 1003065, 'office', 'b08066', 8, 30, 'NEW'),
    ('6 East Third Street', 1006546, 'pier', '6a4236', 7, 28, 'NES'),
    ('383 Lafayette Street', 1008512, 'office', '7f4a3b', 4, 16, 'NSW'),
    ('77 Bleecker Street, house 3', 1077825, 'white', 'b09a7d', 16, 49, 'E'),
    ('232 East 12th Street', 1006835, 'flats', '8e8a83', 13, 40, 'N'),
    ('247 Lafayette Street', 1007523, 'bands', '7f4a3b', 5, 16, 'ESW'),
    ('245 West 12th Street', 1011053, 'pier', 'b08066', 6, 24, 'NS'),
    ('622 Broadway', 1080049, 'office', 'b99970', 8, 31, 'EW'),
    ('67 Vestry Street', 1002831, 'pier', 'dcd7c9', 8, 33, 'NW'),
    ('42 Crosby Street', 1090398, 'white', 'e0ddd3', 7, 25, 'ES'),
    ('79 Washington Square East', 1076069, 'pier', 'a5705a', 7, 26, 'SW'),
    ('94 Thompson Street', 1007725, 'pier', 'a5705a', 6, 20, 'EW'),
    ('149 Wooster Street', 1008013, 'pier', 'b09a7d', 8, 35, 'EW'),
    ('79 Crosby Street', 1088952, 'white', '7f4a3b', 14, 42, 'EW'),
    ('139 MacDougal Street', 1008760, 'white', 'cdbb96', 6, 22, 'E'),
    ('57 East Eleventh Street', 1009141, 'office', 'd0bd99', 11, 43, 'S'),
    ('57 Worth Street', 1001957, 'loft', '7f4a3b', 9, 43, 'ES'),
    ('166 Perry Street', 1011994, 'pier', 'c6b99f', 8, 32, 'NS'),
    ('644 Broadway', 1008418, 'pier', 'cfc3ab', 8, 35, 'SW'),
    ('107 Second Avenue', 1006653, 'loft', 'd0bd99', 7, 26, 'E'),
    ('60 Thompson Street', 1087362, 'white', 'd0bd99', 14, 38, 'W'),
    ('10 Avenue D, second house', 1078046, 'white', '96624f', 10, 32, 'NESW'),
    ('223 East Sixth Street', 1084755, 'white', 'a88468', 6, 20, 'NS'),
    ('24 Leonard Street', 1085460, 'loft', '7f4a3b', 6, 22, 'NS'),
    ('196 Seventh Avenue', 1014076, 'flats', 'd5c9b2', 6, 19, 'NE'),
    ('709 East Sixth Street', 1075828, 'white', 'dcd7c9', 8, 22, 'NS'),
    ('150 First Avenue', 1005894, 'loft', '96624f', 6, 23, 'NSW'),
    ('772 Greenwich Street', 1011938, 'towers', '96624f', 6, 19, 'NES'),
    ('2 Cornelia Street', 1010086, 'pier', 'a88468', 12, 44, 'NESW'),
    ('513 West 20th Street', 1012296, 'office', '8e8a83', 7, 25, 'S'),
    ('419 Bleecker Street', 1011377, 'flats', 'a5705a', 6, 19, 'ESW'),
    ('473 Broadway', 1007052, 'pier', 'dcd7c9', 8, 38, 'EW'),
    ('60 Canal Street', 1003795, 'white', 'cdbb96', 14, 47, 'NE'),
    ('327 West 13th Street', 1011719, 'loft', 'b99970', 5, 23, 'S'),
    ('477 Broome Street', 1007077, 'pier', 'cfc3ab', 6, 28, 'N'),
    ('1 Chatham Square', 1001682, 'glass', '7d8a8c', 9, 33, 'SW'),
    ('280 East Second Street', 1086167, 'white', '7f4a3b', 11, 34, 'NES'),
    ('87 Greenwich Avenue', 1011018, 'flats', 'dcd7c9', 6, 20, 'ESW'),
    ('162 Avenue C', 1078022, 'towers', 'd0bd99', 10, 28, 'NESW'),
    ('116 West 14th Street', 1010640, 'pier', '96624f', 12, 45, 'N'),
    ('57 Beekman Street', 1001288, 'towers', '96624f', 17, 48, 'NES'),
    ('92 Greene Street', 1087557, 'white', 'a5705a', 11, 34, 'EW'),
    ('515 Greenwich Street', 1010358, 'office', 'd0bd99', 5, 19, 'SW'),
    ('113 University Place', 1009197, 'office', 'e0ddd3', 11, 47, 'NW'),
    ('99 East Third Street', 1006221, 'loft', 'a5705a', 6, 20, 'NES'),
    ('190 East Seventh Street', 1086499, 'white', 'c9bfac', 7, 22, 'NES'),
    ('80 Gold Street, house 3', 1083347, 'white', '96624f', 6, 17, 'NESW'),
    ('136 East Broadway', 1089025, 'white', '96624f', 13, 42, 'NS'),
    ('433 West 21st Street', 1012626, 'flats', '6a4236', 13, 34, 'NS'),
    ('85 Avenue A', 1005764, 'white', 'd5c9b2', 9, 26, 'EW'),
    ('102 Wooster Street', 1007638, 'pier', '7f4a3b', 7, 24, 'W'),
    ('160 Wooster Street', 1086553, 'white', '7f4a3b', 10, 31, 'NEW'),
    ('120 Eleventh Avenue', 1012292, 'pier', '96624f', 7, 27, 'NSW'),
    ('66 Third Avenue', 1008982, 'pier', 'c6b99f', 6, 30, 'ES'),
    ('371 Second Avenue', 1019644, 'flats', '7d8a8c', 16, 49, 'ES'),
    ('541 West 21st Street', 1012308, 'office', 'b99970', 8, 31, 'SW'),
    ('80 Ridge Street', 1086094, 'white', 'd5c9b2', 7, 19, 'EW'),
    ('10 Avenue D, house 3', 1078050, 'white', '96624f', 10, 30, 'NESW'),
    ('42 Wooster Street', 1079906, 'pier', 'a5705a', 6, 24, 'W'),
    ('185 West Houston Street', 1008125, 'white', 'e0ddd3', 7, 20, 'NE'),
    ('139 Franklin Street', 1002017, 'loft', 'd5c9b2', 10, 39, 'N'),
    ('221 Thompson Street', 1008677, 'loft', '7f4a3b', 3, 13, 'E'),
    ('116 Bowery', 1003125, 'glass', '7d8a8c', 8, 26, 'NE'),
    ('108 Wooster Street', 1007639, 'pier', '7f4a3b', 6, 23, 'EW'),
    ('291 East Tenth Street', 1005949, 'pier', 'e0ddd3', 7, 27, 'ES'),
    ('10 Avenue D, house 4', 1078053, 'white', '96624f', 10, 30, 'NESW'),
    ('120 Wooster Street', 1079963, 'office', '96624f', 6, 25, 'EW'),
    ('13 White Street', 1001990, 'pier', '8a6a58', 6, 29, 'NS'),
    ('19 St. Marks Place', 1006754, 'loft', '7f4a3b', 3, 13, 'S'),
    ('475 Broadway', 1007051, 'pier', 'd0bd99', 10, 41, 'EW'),
    ('235 East Eleventh Street', 1006849, 'loft', '96624f', 6, 25, 'NS'),
    ('525 East Eleventh Street', 1087059, 'white', '96624f', 8, 23, 'NSW'),
    ('396 Broadway', 1002323, 'pier', 'e0ddd3', 10, 39, 'NEW'),
    ('123 Baxter Street', 1086548, 'white', '7f4a3b', 7, 23, 'NW'),
    ('22 Howard Street', 1003052, 'office', 'e0ddd3', 6, 24, 'SW'),
    ('47 Ninth Avenue', 1012535, 'office', '96624f', 4, 16, 'ES'),
    ('254 East Second Street', 1079679, 'white', 'b99970', 7, 24, 'NS'),
    ('31 East 12th Street', 1009195, 'flats', 'd0bd99', 12, 38, 'SW'),
    ('15 Gold Street', 1085948, 'white', '6a4236', 18, 57, 'NES'),
    ('250 Bowery', 1088773, 'white', '7f4a3b', 9, 26, 'EW'),
    ('365 Broadway', 1001939, 'flats', 'cdbb96', 11, 35, 'ESW'),
    ('60 West 13th Street', 1009636, 'white', 'dcd7c9', 14, 36, 'NS'),
    ('155 Perry Street', 1012012, 'pier', '7f4a3b', 8, 32, 'ES'),
    ('214 Sullivan Street', 1008707, 'office', '96624f', 6, 23, 'EW'),
    ('475 Greenwich Street', 1087686, 'glass', '7d8a8c', 7, 27, 'NESW'),
    ('59 Liberty Street', 1001085, 'office', 'e0ddd3', 8, 32, 'ES'),
    ('88 West Washington Place', 1008869, 'white', 'e0ddd3', 6, 22, 'NW'),
    ('31 Monroe Street', 1088682, 'white', 'e0ddd3', 13, 38, 'NS'),
    ('565 Broadway', 1007573, 'pier', 'd0bd99', 9, 42, 'NE'),
    ('64 Fifth Avenue', 1009619, 'loft', '7f4a3b', 8, 38, 'E'),
    ('120 Liberty Street', 1001040, 'pier', '7f4a3b', 13, 47, 'NS'),
    ('384 Broadway', 1002318, 'office', 'b99970', 6, 29, 'EW'),
    ('104 Hudson Street', 1066469, 'pier', 'b09a7d', 10, 46, 'SW'),
    ('310 East Houston Street', 1087568, 'white', '96624f', 7, 19, 'ESW'),
    ('648 Broadway', 1008419, 'office', 'cfc3ab', 10, 39, 'W'),
    ('366 West Eleventh Street', 1067886, 'towers', 'e0ddd3', 13, 41, 'NS'),
    ('9 Dutch Street', 1001197, 'loft', 'a5705a', 4, 15, 'E'),
    ('636 Water Street', 1077523, 'flats', '7f4a3b', 6, 17, 'NESW'),
    ('542 East Fifth Street', 1005026, 'white', 'b08066', 6, 20, 'NES'),
    ('331 East 12th Street', 1006502, 'loft', 'a5705a', 8, 30, 'S'),
    ('44 East Second Street', 1066659, 'loft', 'a5705a', 5, 23, 'NESW'),
    ('15 West 12th Street', 1009622, 'towers', 'a5705a', 13, 36, 'NS'),
    ('349 Broadway', 1001910, 'flats', '8a6a58', 13, 40, 'ES'),
    ('214 West 14th Street', 1011106, 'office', '7f4a3b', 8, 30, 'NS'),
    ('21 West Fourth Street', 1008814, 'office', 'a5705a', 6, 25, 'NS'),
    ('43 West 13th Street', 1009721, 'pier', '7f4a3b', 9, 42, 'S'),
    ('428 West 14th Street', 1012229, 'office', 'd0bd99', 5, 19, 'NSW'),
    ('163 Front Street', 1001139, 'pier', 'b99970', 10, 32, 'NSW'),
    ('668 Water Street', 1083391, 'flats', '7f4a3b', 6, 17, 'NESW'),
    ('211 Thompson Street', 1008680, 'flats', 'b99970', 8, 26, 'EW'),
    ('481 Washington Street', 1010341, 'pier', 'b9b5aa', 7, 27, 'W'),
    ('132 Mulberry Street', 1066508, 'pier', 'a5705a', 6, 20, 'W'),
    ('237 Lafayette Street', 1007521, 'pier', 'b99970', 12, 46, 'W'),
    ('174 Hudson Street', 1002850, 'office', 'e0ddd3', 6, 22, 'NW'),
    ('33 Fifth Avenue', 1009226, 'flats', 'a5705a', 16, 49, 'NW'),
    ('55 West Eleventh Street', 1009599, 'flats', '8a6a58', 9, 31, 'NS'),
    ('7 Chatham Square', 1001726, 'loft', 'd0bd99', 8, 29, 'ES'),
    ('20 Greene Street', 1002990, 'pier', 'e0ddd3', 7, 31, 'EW'),
    ('607 Hudson Street', 1011370, 'pier', 'a5705a', 7, 28, 'NEW'),
    ('668 Water Street, second house', 1083393, 'flats', '7f4a3b', 6, 18, 'NESW'),
    ('100 Reade Street', 1083078, 'pier', 'b99970', 7, 27, 'S'),
    ('122 West Third Street', 1008743, 'pier', 'a5705a', 4, 17, 'NS'),
    ('90 West Broadway', 1001499, 'flats', 'b99970', 14, 52, 'NE'),
    ('96 Spring Street', 1007247, 'office', '96624f', 8, 34, 'NW'),
    ('202 Canal Street', 1082488, 'white', '96624f', 14, 43, 'NW'),
    ('45 West Tenth Street', 1009558, 'towers', '96624f', 11, 30, 'NS'),
    ('14 Vesey Street', 1001233, 'office', 'cdbb96', 7, 27, 'S'),
    ('10 Rutgers Street', 1086071, 'white', 'a5705a', 8, 24, 'NE'),
    ('235 Canal Street', 1002663, 'office', 'cdbb96', 5, 23, 'NSW'),
    ('324 East Fifth Street', 1006208, 'loft', 'e0ddd3', 6, 25, 'NSW'),
    ('8 Warren Street', 1079154, 'pier', 'e0ddd3', 10, 41, 'S'),
    ('450 Avenue of the Americas', 1009509, 'pier', '7f4a3b', 6, 25, 'W'),
    ('201 Mulberry Street', 1007201, 'pier', '7f4a3b', 6, 25, 'EW'),
    ('636 Water Street, second house', 1077524, 'flats', '7f4a3b', 6, 18, 'NESW'),
    ('831 Greenwich Street', 1011671, 'office', '6a4236', 5, 20, 'NSW'),
    ('636 Water Street, house 3', 1077526, 'flats', '7f4a3b', 6, 19, 'NESW'),
    ('304 East 15th Street', 1020416, 'pier', 'e0ddd3', 6, 28, 'NW'),
    ('64 West Third Street', 1008650, 'white', 'dcd7c9', 11, 39, 'NE'),
    ('222 East Broadway, second house', 1004054, 'white', 'e0ddd3', 11, 33, 'NSW'),
    ('132 West 14th Street', 1010638, 'office', 'd0bd99', 7, 26, 'N'),
    ('537 West 20th Street', 1012293, 'white', 'b99970', 8, 24, 'NS'),
    ('112 Ninth Avenue', 1013089, 'flats', 'b9b5aa', 6, 19, 'NW'),
    ('27 King Street', 1008142, 'pier', '7f4a3b', 5, 21, 'NS'),
    ('541 Broadway', 1007580, 'pier', 'e0ddd3', 6, 26, 'EW'),
    ('426 West Broadway', 1007740, 'pier', '96624f', 6, 24, 'EW'),
    ('491 Broadway', 1007253, 'office', '6a4236', 12, 51, 'ES'),
    ('262 Mott Street', 1007888, 'towers', '96624f', 6, 18, 'EW'),
    ('223 Bowery', 1089461, 'pier', 'cdbb96', 8, 34, 'W'),
    ('543 Broadway', 1007579, 'pier', 'dcd7c9', 10, 39, 'EW'),
    ('72 Mercer Street', 1087558, 'white', '7f4a3b', 10, 32, 'EW'),
    ('146 Bowery', 1006944, 'flats', 'a88468', 4, 15, 'NEW'),
    ('756 Washington Street', 1087474, 'white', 'a88468', 11, 33, 'NES'),
    ('30 Cooper Square', 1008779, 'office', '8e8a83', 10, 37, 'EW'),
    ('Knickerbocker Village (100 Cherry Street), house 12', 1091022, 'flats', '7f4a3b', 12, 37, 'EW'),
    ('155 West 15th Street', 1014545, 'flats', 'd5c9b2', 7, 24, 'S'),
    ('15 Washington Place', 1008828, 'loft', 'a5705a', 6, 20, 'NS'),
    ('466 Grand Street', 1004072, 'pier', '7f4a3b', 4, 15, 'ESW'),
    ('Holland Tunnel, land ventilation building', 1010355, 'pier', 'c2a27c', 6, 35, 'NESW'),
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
    # hotels and flats as slim as their lots: the outline is the city's, the steps are read off the photograph, their heights are by eye
    pale, brick, night = S('cfc8b8', '46525a', bay=3.4, floor=3.3, x=(.16, .84), y=(.14, .88), **f), S('a5705a', '46525a', bay=3.4, floor=3.3, x=(.2, .8), y=(.2, .86), **f), glazed('6f6f6b', '39464d', bay=3, floor=3.3)
    put('26 Ann Street', -4898.4, -2150.6, -37.1, [([(-7.1, -18), (2, -18), (2, -15), (7.1, -14.7), (7.1, 17.9), (1.9, 18), (1.9, 15.4), (-7.1, 15.2)], 0, 14, dark), ([(-7.1, -15), (6.2, -14.6), (6.2, -4.6), (-1.8, -4.6), (-1.8, 6), (6.2, 6), (6.2, 17), (1.9, 15.4), (-7.1, 15.2)], 14, 103, dark), ((-6, -3, -2.4, 14), 103, 110.3, mech)])
    put('111 Varick Street', -4757.1, -598.9, -7.1, [((-13.9, -10.1, 13.9, 10.1), 0, 38, pale), ((-13.9, -7.4, 13.9, 10.1), 38, 62, pale), ((-13.9, -4.6, 13.9, 10.1), 62, 78, pale), ((-7.6, -4.6, 11.4, 10.1), 78, 94, pale), ((-7, 1, 8.6, 9), 94, 100.3, mech)])
    put('222 East Broadway', -3087.5, -1707.9, 6.5, [((-7.3, -16.3, 7.3, 16.3), 0, 40, grey), ((-7.3, -13, 7.3, 12), 40, 62, grey), ((-7.3, -9.4, 7.3, 9), 62, 78, grey), ((-7.3, -4.6, 7.3, 7.6), 78, 88, grey), ((1.5, -3.6, 6.4, 7), 88, 91.1, mech)])
    put('102 Charlton Street', -4903.9, -309.6, -7.1, [((-7.7, -11.2, 7.7, 11.4), 0, 74, pale), ((-7.7, -10.6, -.4, 6.4), 74, 79.6, mech)])
    put('145 Bowery', -3728.4, -1209.8, -22.1, [((-17, -13.9, 17.2, 13.9), 0, 22, night), ([(-12.4, -13.9), (16.8, -13.9), (16.8, 7.6), (7.4, 7.6), (7.4, 0), (-12.4, 0)], 22, 53, night), ((-9, -12.4, 15, -2.4), 53, 59.1, mech)])
    put('19 Park Place', -4939.6, -1855.5, -30.9, [((-3.5, -23.3, 3.5, 23.3), 0, 21, pale), ([(-3.5, -16), (-1.4, -20), (1.4, -20), (3.5, -13), (3.5, 5), (1.8, 7), (-1.4, 6), (-3.5, 0)], 21, 84, pale), ([(-3, -14), (2.6, -11), (2.6, 3), (-2.6, 0)], 84, 87.5, mech)])
    put('189 Bowery', -3670.6, -1045.2, -21.4, [([(-12.1, -15.2), (8.2, -15.3), (8.2, .1), (12.2, .1), (12.2, 15.3), (-8, 15.3), (-8, 2.3), (-12.1, 2.3)], 0, 14, night), ([(-8, -14.8), (7, -14.8), (7, 14.8), (-8, 14.8)], 14, 61, night), ((-7, -13.4, 6, 1.6), 61, 68.3, dark)])
    put('100 East Broadway', -3652.3, -1766.5, 6.2, [((-11.4, -20.2, 11.3, 20), 0, 12, brick), ((-9.6, -19, 6.6, 10), 12, 50, brick), ((-9.6, -13, -4, 9), 50, 54.9, mech)])
    put('50 Trinity Place', -5349.1, -2470, -23.8, [((-10.6, -5.4, 10.6, 5.6), 0, 88, dark), ((-9.6, -4.4, 9.8, 4.6), 88, 94.5, mech)])
    put('120 Water Street', -4847.8, -2715, -38.5, [([(-14.9, -4.7), (13.8, -5.5), (15, 5.5), (-15, 5.5)], 0, 19, night), ((-7.4, -5, 11.6, 5.5), 19, 62, night), ((-6.4, -4.4, 9.4, 4.6), 62, 66.8, mech)])
    put('60 Norfolk Street', -3195.6, -1434.2, -21.2, [((-9.2, -14, 9.2, 14.1), 0, 44, pale), ((-5.6, -12.6, 7.4, 14.1), 44, 50, pale), ((-3, -10, 6, 12.6), 50, 54.8, mech)])
    put('200 East 20th Street', -2898.7, 743.9, -29.3, [([(-13.6, -8.8), (3.9, -8.8), (3.9, -3.1), (9.6, -2.3), (9.6, -.8), (13.7, -.8), (13.7, 8.8), (-13.6, 8.4)], 0, 24, brick), ([(-8, -8.6), (3.9, -8.6), (3.9, -1), (12.6, -1), (12.6, 4.6), (-8, 4.6)], 24, 56, brick), ((-7, -7.6, 3, -.4), 56, 61, mech)])
    # more of them, drawn the same way
    put('194 Orchard Street', -3187.6, -854.7, -21.2, [([(-21.7, -18.4), (-21.7, 18.4), (21.7, 18.4), (21.7, -5.1), (5.6, -5.1), (5.5, -18.4)], 0, 12, night), ((-16, 1.5, 21, 15), 12, 43, night), ((-12, -7, -5, 1.5), 12, 36, night), ((8, -5, 21, 1.5), 12, 30, night), ((-3, 3, 6, 9), 43, 48.2, mech)])
    put('21 East 12th Street', -3620, 479.9, -28.7, [([(6.3, 27), (18.3, 27), (14.3, -27), (-18.3, -27), (-18.3, 18.5), (-10.2, 20), (-10.2, 21.9), (6.3, 25.7)], 0, 16, pale), ((-12.7, -9.6, 8, 11.6), 16, 78, pale), ((-6, -4, 3, 5), 78, 82, mech)])
    put('200 East 21st Street', -2867.5, 804.8, -29.1, [([(-11.3, -15.5), (-11.3, 15.4), (11.3, 15.5), (11.2, -4.7), (3.1, -6.8), (3.1, -15.5)], 0, 44, pale), ([(-8.2, -12), (3.1, -12), (3.1, -6), (11, -4.7), (11, 11), (-8.2, 11)], 44, 66, pale), ((-3, -6, 6, 6), 66, 76.2, mech)])
    put('208 Delancey Street', -2811.7, -1391.3, -21.6, [([(7.6, -19.3), (-15.1, -19.3), (-15.1, 19.3), (15.1, 19.3), (15.1, 3.3), (7.6, 3.3)], 0, 24, grey), ((-5, 5, 13, 19), 24, 40, grey), ((-12, -18, 6.6, 1), 24, 40, grey), ((0, 8, 10, 14), 40, 45, mech), ((-10, -8, -1, 0), 40, 45.4, mech)])
    put('40 Bleecker Street', -3750, -499.6, -20.4, [([(-12.1, -26.1), (-12.2, 25.9), (12.2, 26.1), (12.2, 7.8), (3.1, 7.6), (3.6, -26.1)], 0, 26, dane), ([(-8, -24.7), (-8, 20), (12, 20), (12, 8), (3.1, 7.6), (3.4, -24.7)], 26, 36, dane), ([(-4.5, -24), (-4.5, 15), (11.5, 15), (11.5, 8.2), (3, 8), (3, -24)], 36, 42.5, dane), ((-3.6, -20, 1.6, 12), 42.5, 45.7, mech)])
    put('255 East Houston Street', -2965.4, -944.1, -22., [([(8.1, 18.9), (8.5, -6), (15.8, -5.8), (15.9, -19.1), (-15, -18.9), (-15.1, -5.9), (-15.9, -5.9), (-15.9, 19.1)], 0, 13, pale), ((-15.5, 0, 8, 18.6), 13, 38, pale), ((-4, -18.6, 15, -5.9), 13, 32, pale), ((3, -5.9, 7, 0), 13, 32, pale), ((-10, 4, -2, 12), 38, 42.7, mech)])
    put('300 Lafayette Street', -3874.8, -571.6, -31.8, [([(-12.5, -22.3), (-12.3, 16.9), (12.5, 23.9), (12.5, -23.9)], 0, 20, pale), ((-9, -22, 9, 16), 20, 28, pale), ((-6, -21, 6.3, 12), 28, 34, pale), ((-3, -14, 5, 4), 34, 37.5, mech)])
    put('112 East 11th Street', -3332.2, 156.2, -29., [([(-19.6, 14.3), (-8, 14.5), (-8.1, 8), (10.6, 8.4), (10.3, 13.2), (19.6, 13.5), (19.6, -14.4), (-19.6, -14.5)], 0, 8, grey), ((-19, -8, -9.6, 12), 8, 33, grey), ([(7, -10), (19.2, -10), (19.2, 13.3), (10.4, 13.2), (7, 8.3)], 8, 33, grey), ((-9.6, -6, 7, 7.5), 8, 29, night), ((8.5, -7, 17, 0), 33, 36.6, mech), ((-17.5, -6, -11, 3), 33, 36.6, mech)])
    put('454 Greenwich Street', -5060.7, -698.2, -9., [([(24.7, 0), (24.9, -14.9), (-23.3, -14.9), (-24.9, 14.4), (.1, 14.9), (.5, -.4)], 0, 22, brick), ([(-21, -12), (22, -12), (22, -1), (0, -1), (0, 12), (-21, 12)], 22, 29, brick), ([(-18, -9), (-4, -9), (-4, 8), (-18, 8)], 29, 33.2, mech)])
    put('167 Chrystie Street', -3618.5, -1014.5, -21., [([(17.5, 8.7), (16.7, -9.9), (-16.3, -9.9), (-17.5, 9.9)], 0, 14, grey), ((-4.4, -9.7, 16.4, 8.4), 14, 44, grey), ((3, -1, 10.6, 8), 44, 51.8, mech)])
    put('250 East 21st Street', -2727.5, 722.9, -29.2, [([(-1.8, 18.2), (12, 18.3), (12, -18.2), (-11.8, -18.3), (-12, -9.1), (-10.8, -9.1), (-10.8, 6.2), (-1.9, 6.2)], 0, 40, brick), ((-4, -2, 4, 6), 40, 44.2, mech)])
    put('140 Essex Street', -3134, -1096.4, -21.4, [([(-10.9, 33.1), (10.8, 33.1), (10.9, -13.1), (-7.7, -13.2), (-7.6, -33.1), (-10.9, -33.1)], 0, 10, grey), ((-10.6, -13, 4, 32.6), 10, 26, grey), ((-5, 14, 1.4, 28), 26, 29.3, mech)])
    put('601 Washington Street', -4950.1, 61.9, -7.6, [([(-27.5, -7.6), (-26.8, 7.6), (27.5, 7.6), (26.5, -7.6), (2.4, -7.6), (2.4, -4.4), (-5.2, -4.4), (-5.2, -7.6)], 0, 27, pale), ((-26, -4.4, 26, 6), 27, 34, pale), ((-22, -4, -10, 5), 34, 38.1, mech), ((8, -4, 22, 5), 34, 38.1, mech)])
    put('3 St. Marks Place', -3336.1, -46.7, -29.5, [([(-15.1, 10.4), (7.6, 10.4), (7.6, 12), (15.1, 12), (15.1, -12), (-15.1, -12)], 0, 21, night), ((-14, -6, 14, 10), 21, 40, night), ((-2, 2, 8, 9), 40, 43.7, mech)])
    put('64 University Place', -3705.5, 347.3, -29.5, [([(-6.1, 9.8), (16.3, 9.8), (16.3, -9.8), (-16.3, -9.8), (-16.3, .5), (-6.1, .5)], 0, 34, dane), ((-11, -9.5, 11, 0), 34, 46, dane), ((-3, 0, 11, 8), 34, 42, dane), ((-9, -8, 3, -2), 46, 50.3, mech)])
    put('425 West 18th Street', -4631.1, 1576.5, -29., [([(-18.2, 10.4), (18.2, 10.4), (18.2, -9.8), (-18.2, -10.4)], 0, 29, pale), ((-18, -7.6, 18, 10.2), 29, 32.6, pale), ((0, -6.6, 13, 3), 32.6, 36.6, mech)])
    put('24 Second Avenue', -3411.3, -631.3, -29., [([(-16.5, 12.3), (16.5, 5.9), (16.5, -12.3), (-16.5, -12.3)], 0, 28, pale), ([(-12, -11.6), (15.6, -11.6), (15.6, -2), (-2, -2), (-2, 8), (-12, 9)], 28, 33, pale), ((-9, -2, -2.4, 7), 33, 36.6, mech)])
    put('433 East 13th Street', -2641.4, 35.5, -31.1, [([(-10, 8), (18.4, 8), (18.3, 17.5), (20.3, 17.5), (20.3, 32), (-10.1, 31)], 0, 21, grey), ((-19.3, -31, 19, -10), 0, 21, grey), ((4, -10, 18, 8), 0, 8, grey), ((0, 20, 10, 27), 21, 24.4, mech), ((-12, -26, 0, -18), 21, 24.4, mech)])
    put('86 Warren Street', -5108.7, -1601.2, -30.5, [([(-11, 15.4), (11.1, 15.4), (11.1, -15.3), (-11.1, -15.4)], 0, 6, dark), ((-11, -15.2, 11, 2.5), 6, 24, dark), ((-11, -10.5, 11, 2.5), 24, 38, dark), ((-11, -4, 11, 2.5), 38, 50, dark), ((-6, -3, 9, 1.6), 50, 53.3, mech)])
    put('335 Canal Street', -4491.2, -1021.5, -32.6, [([(10.2, 26.5), (10.2, -26.5), (-9.1, -22.9), (-10.2, 26.3)], 0, 26, pale), ([(-9.2, -17), (3.4, -17), (3.4, 23), (-10, 23)], 26, 31, pale), ((-8, 0, 1, 16), 31, 34.1, mech)])
    # New towers all over Manhattan for which the scan of 2017 still shows the small house before them; steps from the photograph of 2024, those marked * were only being built then: outline and height are the city's, the rest is a guess
    row = lambda name, x, y, *blocks, turn=-29.: put(name, x, y, turn, blocks); q = 3.8
    row('11 West 37th Street', -2877.9, 2332.9, ((-q, -11.8, q, 11.8), 0, 12, night), ((-q, -11.8, q, 6), 12, 44, night), ((-3.4, -10, 3.4, -3), 44, 49.4, mech))
    row('1162 Broadway', -3256.4, 1632, ([(-15.9, 3.7), (15.9, 3.7), (15.9, -3.7), (-13.1, -3.7)], 0, 34, night), ([(-15.4, 3.7), (11, 3.7), (11, -3.7), (-12.8, -3.7)], 34, 40, night), ((-8, 0, 3, 3.4), 40, 45.1, mech))
    row('1230 Madison Avenue', -660.5, 5849.1, ([(-11.6, 12.3), (11.6, 12.3), (11.6, -12.3), (-2.6, -12.3), (-2.9, 1), (-11.6, 1)], 0, 24, lime), ((-2.8, -12.3, 11.6, 12), 24, 58, lime), ((-2.6, -7, 11, 11), 58, 68, lime), ((-1, 0, 7, 9), 68, 76.8, lime))
    row('1357 Second Avenue', -748.1, 4297.7, ([(15.3, 15.9), (15, -15.9), (-6.3, -15.9), (-5.9, -5.8), (-15.3, -5.9), (-15.3, 15.3)], 0, 44, pale), ((-14, -5, 14, 15), 44, 66, pale), ((-6, 0, 6, 9), 66, 71, mech))   # *
    row('1393 York Avenue', -253.6, 4277.1, ((-19.4, -16, 19.4, 16), 0, 20, pale), ((-11, -14, 19, 3), 20, 60, pale), ((0, 3, 19, 15.6), 20, 44, pale), ((-9, -5, 2, 2), 60, 64.6, mech))
    row('139A East 23rd Street', -2894.5, 1068.2, ((-4.2, -14.8, 4.2, 14.8), 0, 10, night), ((-4.2, -14.8, 4.2, 5.5), 10, 42, night), ((-3.4, -7, 0, 1), 42, 45.7, mech))
    row('143 Madison Avenue', -2856.2, 1790.6, ((-14.3, -7.5, 14, 6.6), 0, 20, night), ((-11.6, -7.4, 7, 7.5), 20, 64, night), ((-10, 1, 6, 7), 64, 68, mech))
    row('150 East 23rd Street', -2877.2, 989.2, ([(-11.3, 13.9), (-4, 13.8), (-3.8, 15.1), (11.3, 14.9), (11.3, -15), (-11.3, -14.9)], 0, 30, pale), ((-11.2, -12, 11.2, 10), 30, 46, pale), ((-11, -6, 11.2, 9.6), 46, 57, pale), ((-4, 1.6, 11, 9), 57, 64, mech))
    row('16 East 30th Street', -3001.8, 1700.2, ((-5.9, -15.1, 5.9, 15.1), 0, 14, night), ((-5.9, -13, 5.9, 10), 14, 56, night), ((-5, -8, 5, -2), 56, 62.5, mech))
    row('16 West 18th Street', -3647, 985.7, ((-4, -11.8, 4, 11.8), 0, 40, grey), ((-3, -10, 3, -4), 40, 45.1, mech))
    row('21 West 17th Street', -3663, 956.8, ((-3.9, -11.6, 3.9, 7.1), 0, 38, grey), ((0, 7.1, 3.9, 11.6), 0, 6, grey), ((-2, -3, 3, 4), 38, 41.8, mech))
    row('1622 York Avenue', 251.7, 5060.8, ([(10.6, -15.2), (-10.9, -15.2), (-11, 15.4), (11, 15.4), (10.7, -3.2), (2.1, -3), (2, -11), (10.6, -12.4)], 0, 20, pale), ([(-8.6, -14.8), (2, -14.8), (2, -3), (10, -3), (10, 13.5), (-8.6, 13.5)], 20, 47, pale), ((-4, -10, 0, 7), 47, 51.8, mech))
    row('181 East 28th Street', -2629.7, 1361.5, ([(16.6, .1), (16.6, -7.7), (-16.6, -7.7), (-16.1, 7.4), (.7, 7.7), (.6, .4)], 0, 18, grey), ((-12, -6.6, .6, 7.6), 18, 60, grey), ((.6, -7.6, 16.4, 0), 18, 52, grey), ((-6, 0, 0, 7), 60, 64, mech))
    row('1998 Second Avenue', 528.8, 6473, ([(-14.5, 25.9), (14.3, 26.1), (14.5, -10.1), (6.6, -10.4), (6.7, -26.1), (-14.5, -26)], 0, 24, brick), ([(-11.5, 22), (14.3, 22), (14.3, 6), (6.6, 6), (6.6, -26), (-11.5, -26)], 24, 34, brick), ((-8, 1, 3, 6), 34, 38.1, mech))
    row('201 East 23rd Street', -2760.1, 989.3, ([(-12.8, 11.7), (2.8, 11.7), (2.4, -1.2), (13.5, -1.4), (13.4, -11.7), (-13.5, -11.7)], 0, 36, pale), ((-12, -10, 10, -1.4), 36, 58, pale), ((-8, -8, 2, -2), 58, 64, mech))   # *
    row('207 West 79th Street', -2426.5, 5956.9, ((-10.2, -15.4, 10.2, 15.4), 0, 12, dane), ((-10.2, -15.4, 10.2, 6), 12, 38, dane), ((-5, -11, 9, 5), 38, 44, dane), ((-5, -1, 4, 3.6), 44, 47.9, mech))
    row('210 West 93rd Street', -1912.9, 6917, ((-11.5, -11.1, 11.3, 11.1), 0, 20, pale), ((-11.5, -11, 11.3, 3), 20, 44, pale), ((-11.4, -9, -4, 2.4), 44, 50.3, mech))
    row('253 East 62nd Street', -1112.3, 3632.3, ((-10.8, -3.9, 10.8, 3.9), 0, 26, brick), ((-10, -.5, -3, 3.4), 26, 30.5, mech))
    row('290 Fifth Avenue', -3077.4, 1826.7, ([(15.2, -10.5), (-15.1, -10.5), (-15.2, -2.9), (-7.6, -3), (-7.7, 10.4), (15.2, 10.5)], 0, 18, night), ([(-5.6, -10), (15, -10), (15, 10), (.6, 10), (.6, -3), (-5.6, -3)], 18, 62, night), ((2, -2, 11, 9), 62, 68, mech))
    row('Beckford House (301 East 81st Street)', -311.2, 4959.6, ([(15.4, 8.1), (15.4, -8.1), (-15.4, -7.5), (-14.9, 8.1)], 0, 44, lime), ((-12, -2, 15.2, 8), 44, 57, lime), ((-6, 2, 14, 7.6), 57, 65.5, lime))
    row('301 East 92nd Street', 120.6, 5737.7, ((-15.2, -q, 15.2, q), 0, 20, brick), ((-4, -q, 15.2, q), 20, 27, brick), ((0, -2, 12, 3), 27, 30.5, mech))
    row('34 West 38th Street', -2910.5, 2381.6, ((-10, -8.9, 10, 9), 0, 14, night), ((-9.9, -8.8, 9.8, 7), 14, 62, night), ((-9.6, -8.4, 3.6, 3.8), 62, 69.2, mech))
    row('397 Third Avenue', -2785.4, 945.7, ([(15.4, -5.5), (-1.2, -5.5), (-1.2, -8.7), (-12.3, -8.7), (-12.3, -5.5), (-15.4, -5.5), (-15.1, 8.7), (15.4, 8.7)], 0, 20, pale), ([(-12.3, -8.6), (-1.2, -8.6), (-1.2, -5.5), (15.2, -5.5), (15.2, 6), (-12.3, 6)], 20, 64, pale), ((-1, -5, 15, 0), 64, 71.6, mech))
    row('434 East 90th Street', 329.3, 5396.7, ((-21.9, -15.1, 21.9, 15), 0, 20, grey), ((-21.8, -5, 21.8, 15), 20, 34, grey), ((-21.8, -4, -2, 10), 34, 37, grey), ((-1, -4.8, 5, 1), 34, 40, mech))
    row('538 Third Avenue', -2332.4, 1882, ([(-12.2, 14.7), (12.2, 14.7), (12.2, -14.6), (-3.5, -14.7), (-3.5, -7.2), (-12, -7.3)], 0, 30, pale), ((-3.4, -14, 12, 14), 30, 80, pale), ((0, -8, 8, 6), 80, 87.2, mech))   # *
    row('The Chamberlain (269 West 87th Street)', -2246.7, 6606.1, ((-15, -14.5, 15, 14.5), 0, 30, lime), ((-15, -10, 15, 4), 30, 44, lime), ((-8.6, -7.6, 14, 0), 44, 52, lime), ((-8, -7, 8, -.4), 52, 56.4, mech))
    row('The Dahlia (212 West 95th Street)', -1824.6, 7049.8, ((-13.7, -8.5, 13.7, 8.5), 0, 44, dane), ((-7.6, -8.4, 13.6, 3), 44, 55, dane), ((-2.6, -8, 6.6, 3), 55, 59.1, mech))
    row('101 West 14th Street', -3965.7, 858.5, ((-12.2, -15.6, 12.2, 15.8), 0, 24, pale), ((2, -11, 9, 15.6), 24, 40, pale), ((-12, -10, 2, -3.6), 24, 40, pale), ((-11, -9, -2, -4), 40, 44.2, mech))
    row('250 Fifth Avenue, tower behind the bank', -3172.5, 1671.2, ((-22.6, -14.8, -7.8, 8.5), 0, 18, night), ((-22.5, -13.5, -8, 4), 18, 64, night), ((-19, -9, -10, 1), 64, 70.4, mech))
    for b in out: b.young = True   # what other files made of the house before gives way, see build.py
    return out


def fewer(all_, first, near=.17):
    """Walls that hardly differ from the air become one: the table of walls has room for 8,192 in the whole city. Walls that other files made before (up to `first`) count too."""
    known = [np.array(r) for r in kit.STYLES[:first]]; new = {}
    colour = np.r_[8:11, 12:15]; bay = np.r_[0:2]; share = np.r_[4:8]; rest = np.r_[11, 15, 19:22]; same = np.r_[2, 3, 22, 23]
    index = list(range(first)); area = {}
    for b in all_:
        for s, p in b.faces: area[s] = area.get(s, 0) + np.linalg.norm(np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0))
    for s in sorted((s for s in area if s >= first), key=lambda s: -area[s]):
        r = np.array(kit.STYLES[s]); T = np.array(known); d = lambda k: np.abs(T[:, k] / np.maximum(r[k], .004) - 1).max(1) / near
        far = np.maximum.reduce([d(colour), d(bay), np.abs(T[:, share] - r[share]).max(1) / .06, np.abs(T[:, 16:19] - r[16:19]).max(1) / .03, np.abs(T[:, rest] - r[rest]).max(1) / .16, 9. * (T[:, same] != r[same]).any(1)])
        k = int(far.argmin())
        if far[k] < 1: new[s] = index[k]
        else: known.append(r); index.append(s)
    for b in all_: b.faces, b.thrifty = [(new.get(s, s), p) for s, p in b.faces], True   # see build.py: their ground floors and parapets share as well
    return all_


def buildings():
    first = len(kit.STYLES); return fewer([drawn(*r) for r in ROWS] + own() + young(), first)
