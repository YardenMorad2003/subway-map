"""The last towers that still stood as one block with one roof: 68 in the shape of the laser scan of 2017 (mass.py), 25 younger ones with steps by eye from the city's photo of 2024.

The last 16 rows are tall blocks that came without a lot number: 13 towers, and three small houses (423 Madison Avenue, 156 West 28th Street, 1129 Broadway) that stood on the map up to 88 m high. Nine of the 13 are younger than the scan; their heights are those the map's data had, and only two of them (2330 Broadway, 532 Neptune Avenue) were checked against the filings with the city. 110 John Street, 644 East 14th Street and 31 Porte Plaza were building sites in the photo of 2024. The chimney's height is measured, its taper a guess.

Measured: outlines, and steps and heights of those the scan shows. From the city's list: heights of the younger ones. 80 Clarkson Street has the heights that its architects give, which tower stands where is a guess; TSX Broadway is
higher than the hotel on whose frame it stands by a guess. Material and colour: what is generally known of the house, else by eye from its roof and time, see `sure`. Made up: which kind of window of midrise.py a house gets, and
where balconies hang and how many.
"""
import numpy as np

import kit
import mass
from midrise import S, house
from ornament import parapets
from scanned import fewer
from industry import stack
from kit import circle
from uptown_kit import hung, solid

MAST = -1.3, -10.5; W, T, Q = 'white', 'towers', 'bpc'
# name, building number, kind, wall, floors, height of the main roof, free sides in its own axes, more; b: balconies on its long sides, so many in a row
ROWS = [
    # Midtown
    ('718 Fifth Avenue', 1034830, 'office', 'c0b39c', 5, 21, 'NESW', dict(base=(), top=(), cornice=())),
    ('TSX Broadway', 1085493, 'glass', '6d7a82', 47, 174, 'NESW'),
    ('Broadway Theatre', 1080865, 'office', '6f6a64', 5, 28, 'NESW', dict(base=(), top=(), cornice=())),
    ('One Times Square', 1022581, 'glass', '5d6468', 25, 104, 'NESW'),
    ('34 East 51st Street', 1090748, 'glass', '7c8a90', 21, 88, 'NS', dict(side='8b8d8c')),
    ('Renaissance Hotel, Two Times Square', 1024757, 'glass', '33383b', 26, 78, 'NESW', dict(glass='2b3236')),
    ('Museum of Modern Art, west wing', 1087646, 'glass', '4b5053', 16, 70, 'NESW', dict(glass='3f4a50')),
    ('1 East 42nd Street', 1035346, 'setback', 'b3a78f', 15, 62, 'NS'),
    ('215 East 23rd Street', 1019771, Q, '9c6a55', 22, 62, 'NS'),
    ('656 Lexington Avenue', 1091783, Q, 'b5a993', 19, 71, 'NESW'),
    ('300 East 50th Street', 1091935, Q, 'c3b8a4', 23, 80, 'NESW', dict(base=(), glass='4a6170')),
    ('15 East 57th Street', 1036056, 'glass', '6c7573', 16, 69, 'NS'),
    ('115 East 55th Street', 1091653, 'glass', 'a49c8d', 18, 70, 'NS'),
    ('231 East 43rd Street', 1037560, Q, '85807a', 20, 58, 'NS', dict(base=())),
    ('319 East 44th Street', 1038756, 'office', 'a78d7d', 15, 53, 'NS', dict(base=(), top=(), cornice=())),
    ('926 Second Avenue', 1039577, W, '9c8069', 20, 63, 'NESW'),
    ('729 Second Avenue', 1091788, Q, '9b7461', 20, 67, 'NESW'),
    ('Tower on Second Avenue near 34th Street', 1091649, 'glass', '8b9497', 28, 93, 'NESW'),
    ('300 East 41st Street', 1090732, Q, '7e7a75', 21, 63, 'NESW', dict(base=())),
    ('326 East 48th Street', 1038912, 'office', 'a1897a', 16, 51, 'NS', dict(base=(), top=(), cornice=())),
    ('865 First Avenue', 1038920, 'flats', 'a08064', 18, 51, 'NESW'),
    ('4 Sutton Place South', 1040543, 'flats', '95604c', 17, 51, 'NESW'),
    ('234 East 23rd Street', 1089843, 'glass', '80898c', 18, 60, 'NESW'),
    ('181 Varick Street', 1088514, 'glass', '808889', 19, 61, 'EW'),
    ('80 Clarkson Street', 1091745, Q, 'c0b49f', 45, 140, 'NESW', dict(base=(), x=(.16, .84), y=(.16, .88))),
    ('570 Washington Street', 1091654, Q, '96705c', 19, 70, 'NESW'),
    # further up Manhattan
    ('Yorkville Towers', 1086172, T, '8f5342', 42, 120, 'NESW', dict(x=(.3, .7), y=(.18, .92))),
    ('Carnegie Park, 200 East 94th Street', 1048916, T, 'a3604a', 31, 91, 'NESW', dict(x=(.12, .82), y=(.34, .82))),
    ('40 Haven Avenue', 1063401, 'bands', '7b6354', 20, 80, 'NESW'),
    ('1080 Amsterdam Avenue', 1057031, 'flats', '9b7a5e', 20, 58, 'NESW'),
    ('East Campus, Columbia University', 1059498, W, 'a98f79', 23, 65, 'NESW'),
    ('520 West 112th Street', 1056982, Q, '9c6b54', 21, 64, 'NS'),
    ('1850 Park Avenue', 1091567, Q, '8c7c70', 20, 68, 'NESW'),
    ('2005 Third Avenue', 1091791, Q, '9a705b', 20, 64, 'NESW'),
    ('1255 Amsterdam Avenue', 1087901, Q, 'a98d75', 15, 53, 'NESW'),
    ('1901 Amsterdam Avenue', 1061681, T, '94604d', 20, 59, 'NESW'),
    ('515 Audubon Avenue, low house', 1089926, 'bands', '9c8268', 5, 17, 'NESW'),
    ('River Terrace, 156-20 Riverside Drive West', 1063278, W, 'b3a893', 20, 60, 'NESW'),
    ('General Grant Houses, 450 West 123rd Street (1)', 1084095, T, '96604d', 21, 59, 'NESW'),
    ('General Grant Houses, 450 West 123rd Street (2)', 1084096, T, '96604d', 21, 58, 'NESW'),
    # Queens
    ('46-08 5th Street', 4542629, 'glass', '7b878c', 40, 124, 'NESW'),
    ('45-40 Vernon Boulevard', 4439038, Q, '8f7a6b', 22, 73, 'NESW'),
    ('43-14 Queens Street', 4625490, Q, '7d7874', 21, 71, 'NESW'),
    ('41-17 Crescent Street', 4540104, Q, 'a28a74', 18, 58, 'NESW'),
    ('23-10 41st Avenue', 4596253, 'glass', '858d8f', 18, 55, 'NESW'),
    ('46-30 Center Boulevard', 4536823, 'glass', '87908f', 18, 55, 'NESW'),
    ('11-24 31st Avenue', 4540105, Q, 'a5907b', 20, 64, 'NESW'),
    ('Kennedy House, 110-17 Queens Boulevard', 4052585, W, 'b7ac9a', 32, 90, 'NESW', dict(b=3)),
    ('82-37 Kew Gardens Road', 4533202, Q, 'a08066', 29, 88, 'NESW'),
    ('The Pinnacle, 112-01 Queens Boulevard', 4312034, W, 'a37c68', 28, 76, 'NESW', dict(b=5)),
    ('Birchwood Towers (1)', 4432047, W, 'aa937a', 27, 76, 'NESW', dict(b=2)),
    ('Birchwood Towers (2)', 4432046, W, 'aa937a', 28, 80, 'NESW', dict(b=2)),
    ('Birchwood Towers (3)', 4051254, W, 'aa937a', 27, 76, 'NESW', dict(b=2)),
    ('107-24 71st Road', 4533735, Q, '9c7864', 23, 66, 'NESW'),
    ('70-25 Yellowstone Boulevard', 4433878, W, 'a3745f', 24, 66, 'NESW', dict(b=5)),
    ('112-09 Queens Boulevard', 4052811, 'bands', '7f7168', 16, 65, 'NESW'),
    ('94-15 Sutphin Boulevard', 4624116, Q, '98806f', 24, 73, 'NESW'),
    ('125-20 Queens Boulevard', 4080169, W, 'a79d8e', 25, 75, 'NESW'),
    ('61-15 160th Street (1)', 4440185, W, 'ab8d74', 24, 64, 'NESW', dict(b=2)),
    ('61-15 160th Street (2)', 4440184, W, 'ab8d74', 24, 64, 'NESW', dict(b=2)),
    ('43-70 Kissena Boulevard', 4115906, W, 'a79a86', 24, 71, 'NESW', dict(b=5)),
    ('43-23 Colden Street', 4115898, W, 'a79a86', 24, 70, 'NESW', dict(b=5)),
    ('133-38 Sanford Avenue', 4115369, 'glass', '848d8f', 18, 56, 'NESW'),
    ('Shore Towers, 25-40 Shore Boulevard', 4438544, W, 'ab8d78', 19, 55, 'NESW', dict(b=5)),
    ('Fresh Meadows, 188-02 64th Avenue', 4444025, T, '92604c', 20, 55, 'NESW'),
    ('Roy Reuther Houses, 7-11 Seagirt Avenue', 4298968, T, 'a37c63', 25, 69, 'NESW'),
    # the Bronx and Brooklyn
    ('River Point Towers, 555 Kappock Street', 2083246, W, 'b9ae9b', 27, 75, 'NESW', dict(b=6)),
    ('3800 Waldo Avenue', 2084027, W, '98705b', 24, 69, 'NESW', dict(b=3)),
    ('1600 Sedgwick Avenue', 2092067, T, '8a6552', 24, 67, 'NESW'),
    ('2280 Olinville Avenue', 2093350, W, '9a705a', 19, 54, 'NESW', dict(b=4)),
    ('801 Neill Avenue', 2048807, T, '9b614c', 24, 64, 'NESW', dict(b=3)),
    ('2661 Heath Avenue', 2092440, T, '8b6650', 20, 57, 'NESW'),
    ('680 Tinton Avenue', 2091988, T, '96604d', 21, 56, 'NESW'),
    ('550 Cauldwell Avenue (1)', 2091317, T, '96604d', 22, 60, 'NESW'),
    ('550 Cauldwell Avenue (2)', 2091318, T, '96604d', 22, 59, 'NESW'),
    ('Lafayette Estates, 1850 Lafayette Avenue (1)', 2092708, T, '8c6853', 24, 65, 'NESW'),
    ('Lafayette Estates, 1850 Lafayette Avenue (2)', 2092711, T, '8c6853', 24, 65, 'NESW'),
    ('Lafayette Estates, 1850 Lafayette Avenue (3)', 2092718, T, '8c6853', 24, 65, 'NESW'),
    ('16 East 204th Street', 2129282, Q, '8f7565', 21, 72, 'NESW'),
    ('Ebbets Field Apartments, 1720 Bedford Avenue', 3388702, T, '8f5a48', 25, 64, 'NESW'),
    ('Johnson Avenue, new tower', 3425699, 'glass', '7f8688', 19, 65, 'NESW'),
    # tall blocks of the city's list that carry no lot
    ('222 East 40th Street', 1082154, 'bands', 'a48f7c', 37, 116, 'NESW'),
    ('301 East 50th Street', 1085119, 'glass', '87908f', 29, 99, 'NESW'),
    ('237 East 34th Street', 1020151, Q, 'a58a74', 22, 65, 'NS'),
    ('140 Washington Street', 1001063, Q, 'ab9680', 21, 70, 'NESW'),
    ('110 John Street, new tower', 1091784, 'glass', '6f7f88', 38, 131.5, 'NESW'),
    ('111 West 28th Street', 1015112, 'glass', '7f898d', 34, 111.5, 'NESW', dict(side='8d8f8f')),
    ('1 Park Row', 1085949, 'glass', '857668', 23, 74, 'NESW'),
    ('644 East 14th Street', 1004945, Q, 'a39a8c', 24, 71.3, 'NESW'),
    ('2330 Broadway', 1033121, 'setback', 'b8ad99', 19, 70.1, 'NESW'),
    ('2505 Broadway', 1033645, 'setback', 'b5a994', 18, 64, 'NESW'),
    ('Henry Street, tower between Market and Catherine Street', 64001, 'glass', '8b8f8f', 21, 69.2, 'NESW'),
    ('532 Neptune Avenue', 3426198, Q, 'a9a294', 22, 71, 'NESW'),
    ('31 Porte Plaza', 3429716, Q, '97705c', 20, 67.7, 'NESW'),
    ('423 Madison Avenue', 1035451, 'office', 'a99c88', 5, 21, 'NS', dict(base=(), top=(), cornice=())),
    ('156 West 28th Street', 1086712, 'office', '94735f', 4, 16, 'NS', dict(base=(), top=(), cornice=())),
    ('1129 Broadway', 1086728, 'office', 'a89c8a', 2, 8, 'NESW', dict(base=(), top=(), cornice=())),
]
# what the houses are known for; the colours of all others are a guess
sure = {'718 Fifth Avenue', 'TSX Broadway', 'Renaissance Hotel, Two Times Square', 'Museum of Modern Art, west wing', '300 East 50th Street', 'Yorkville Towers', 'Carnegie Park, 200 East 94th Street', 'General Grant Houses, 450 West 123rd Street (1)',
        'General Grant Houses, 450 West 123rd Street (2)', 'River Point Towers, 555 Kappock Street', 'Ebbets Field Apartments, 1720 Bedford Avenue', 'Fresh Meadows, 188-02 64th Avenue', 'The Pinnacle, 112-01 Queens Boulevard'}


def tower(name, bin_, kind, wall, floors, high, free, own=None):
    own = dict(own or {}); n = own.pop('b', 0); b = house(name, bin_, kind, wall, floors, high, mass.HELD[str(bin_)]['turn'], free, **own)
    if n:
        q = np.concatenate([p[:, :2] for _, p in b.faces]) @ b.R.T; long = 'ns' if np.ptp(q[:, 0]) > np.ptp(q[:, 1]) else 'ew'
        hung(b, long, n, 5.4, 1.5, wall, 'solid', 8, high / floors)
    if name == 'One Times Square': mast = solid('b9bcbd', .3); b.prism(circle(*MAST, .5, 8), 121, 143, mast); b.prism(circle(*MAST, 1.8, 10), 123, 126.6, mast)   # the pole for the New Year's ball, height by a guess
    return parapets(b)


def buildings():
    first = len(kit.STYLES); chimney = kit.Building('Chimney at 501 East 59th Street', -784.9, 3179.1); stack(chimney, -784.9, 3179.1, 92, 5.6, 4.4, solid('8f6250'), ((0, 5, solid('6b5148')),))   # height from the scan, brick by a guess
    return [*fewer([tower(*r) for r in ROWS], first), chimney]
