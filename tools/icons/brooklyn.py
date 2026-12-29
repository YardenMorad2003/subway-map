"""Brooklyn seen from the air: the buildings between Greenpoint and Coney Island that stand out but were still wrapped in the wall of their kind. Heights, Dumbo, downtown, Navy Yard, Williamsburg, Park Slope, Red Hook, Sunset Park, Coney Island.

Shapes and which wall faces what come from brooklyn.json (see brooklyn_shapes.py). In the table: building number, kind of wall, its colour as a photo in the sun shows it, name. Colours, kinds and bases were read by eye off photographs
(for those from before 1985 mostly the city's own tax photos), never measured; so were the additions further below. The height of a floor is the height of the main roof by the storeys of the tax records, where those fit.
Made up: the plain brick of side and back walls, and what the kinds of window have in common.
"""
import json
import os

import numpy as np

import kit
from boroughs import true
from fold import unfolded
from kit import Building, circle, rect

HERE = os.path.dirname(os.path.abspath(__file__)); MINE = {}


def wall(colour, glass='343b40', sill=None, **k):
    """A style by its looks. thrifty() in build.py lets most of them share a row with one that nobody could tell from it."""
    key = repr((colour, glass, sill, sorted(k.items())))
    if key not in MINE: MINE[key] = f'brooklyn {len(MINE)}'; kit.style(MINE[key], true(colour), true(glass, True), true(sill) if sill else None, **{**dict(gloss=.6, vary=.55), **k}); v = kit.STYLES[-1]; v[8:11] = kit.shared(v[8:11], 24); v[12:15] = kit.shared(v[12:15], 24)
    return MINE[key]


# How a kind of building is walled: its windows; `floor` where the tax records say nothing; base: (floors, colour or None for the wall's own, windows); top: (floors, colour, windows); back: another colour on yards and lot lines; cap: a cornice (how far out, how high)
FLAT, OPEN = dict(bay=3.2, x=(.3, .7), y=(.26, .78), deep=.22), dict(bay=5.2, x=(.14, .86), y=(.12, .86), deep=.4)
KINDS = {
    'flat': dict(look=FLAT, floor=3.1, base=(2, 'd6ccb6', dict(bay=3.2, x=(.28, .72), y=(.18, .8), deep=.3)), back=True),   # apartment houses of the 1920s
    'grand': dict(look=FLAT, floor=3.2, base=(3, 'd6ccb6', dict(bay=3.2, x=(.28, .72), y=(.18, .8), deep=.3)), top=(2, 'd6ccb6', dict(bay=3.2, x=(.28, .72), y=(.18, .8), deep=.3)), back=True, cap=(.8, 1.)),   # hotels and the best houses, with stone below and above
    'wide': dict(look=dict(bay=3.6, x=(.16, .82), y=(.32, .82), deep=.12, vary=.7), floor=2.85),   # 1948 to 1970
    'slab': dict(look=dict(bay=3.4, x=(.2, .8), y=(.26, .84), every=2, thick=.22, deep=.3, vary=.7), floor=2.8),   # towers of the seventies between ribs
    'balc': dict(look=dict(bay=3.4, x=(.04, .96), y=(.38, .96), kind='bands', glass='3a4248', deep=.7, vary=.7), floor=2.85),   # balconies all along
    'nycha': dict(look=dict(bay=3.1, x=(.24, .72), y=(.3, .8), deep=.2), floor=2.7),
    'egg': dict(look=dict(bay=3., x=(.1, .9), y=(.22, .88), glass='3c464d', deep=.55, gloss=.75), floor=3.4),   # a frame of concrete with a deep window in each field
    'loft': dict(look=dict(bay=6.2, x=(.08, .92), y=(.26, .86), glass='3f484c', deep=.4), floor=4.2),   # concrete storehouses
    'pairs': dict(look=dict(bay=3., x=(.12, .88), y=(.24, .86), every=2, thick=.22, glass='3c454a', deep=.35), floor=4.),   # lofts with two windows between piers
    'mill': dict(look=dict(bay=3.2, x=(.32, .68), y=(.24, .74), deep=.35), floor=4.),   # brick factories
    'office': dict(look=dict(bay=2.8, x=(.26, .74), y=(.2, .8), deep=.3), floor=3.7, base=(2, 'd2c8b2', OPEN), back=True, cap=(.8, 1.2)),
    'school': dict(look=dict(bay=5., x=(.12, .88), y=(.22, .84), glass='3f484d', deep=.35), floor=4.6, cap=(.5, .9)),
    'court': dict(look=dict(bay=4., x=(.28, .72), y=(.14, .84), deep=.5), floor=4.8, cap=(.9, 1.2)),
    'bands': dict(look=dict(bay=1.6, x=(.04, .96), y=(.36, .92), kind='bands', glass='3c474e', gloss=.8, deep=.2), floor=3.8),
    'strips': dict(look=dict(bay=2.8, x=(.34, .72), y=(.12, .96), deep=.35), floor=3.7),
    'slits': dict(look=dict(bay=5.4, x=(.4, .6), y=(0, 1.), glass='4a3c33', deep=.4, vary=.2), floor=3.9),
    'glass': dict(look=dict(bay=1.6, x=(.05, .95), y=(.16, .97), shine=.35, gloss=.95, vary=.35), floor=3.1),
    'frame': dict(look=dict(bay=3.2, x=(.12, .9), y=(.16, .9), glass='48555d', gloss=.85, deep=.3), floor=3.1),   # since 2000
    'few': dict(look=dict(bay=6., x=(.42, .58), y=(.34, .7), deep=.2), floor=4.2),
    'church': dict(look=dict(bay=5., x=(.34, .66), y=(.16, .8), glass='2c2f36', deep=.5, vary=.2), floor=11.),
}
BACKS = ('a08c72', '94705c', 'ab9a84')   # common brick towards yards and neighbours
PLAIN = ('a08c72', '94705c', 'c4b9a4', '7c5545', '8f8d88')   # lot lines, with few windows: only these, to save rows
FIXED = {'church', 'shed', 'power'}

TABLE = {
    # Brooklyn Heights
    3326019: 'slab ab9a84 75 Henry Street', 3001548: 'egg dcd6c9 140 Cadman Plaza West', 3319420: 'slab a07a64 10 Clinton Street (Cadman Towers)', 3001717: 'grand a86c52 Leverich Towers Hotel (21 Clark Street)', 3002054: 'grand a8785c Hotel Bossert (98 Montague Street)',
    3001825: 'flat 9b7a62 Hotel Pierrepont (55 Pierrepont Street)', 3001742: 'grand a9735a The Standish (171 Columbia Heights)', 3001519: 'flat a1644e 2 Montague Terrace', 3001944: 'wide cdae90 57 Montague Street (The Breukelen)', 3001646: 'flat c6a785 80 Cranberry Street (The Cranlyn)',
    3001656: 'wide b98d6f 107 Columbia Heights', 3002539: 'flat 7d4b3d 130 Clinton Street (Insurance Building)', 3395709: 'grand a5674f 51 Clark Street (Hotel St. George)', 3002546: "church 8d6f5e St. Ann's Church, Packer Institute", 3002531: 'church 8a4e3e St. Charles Borromeo Church',
    3001915: "grand d2c8b4 129 Pierrepont Street (Saint Ann's School)", 3002009: 'strips d3c9b4 185 Montague Street', 3329459: 'office a77f66 188 Montague Street', 3002103: 'office 9a6a52 168 Montague Street', 3002549: 'office c8ad8b 50 Court Street', 3002548: 'office a17a5e 186 Joralemon Street',
    3002244: 'office a07a60 191 Joralemon Street (Central Building)', 3002242: 'office 8b6650 44 Court Street (Temple Bar Building)', 3002095: 'bands 44474a 175 Remsen Street', 3002008: 'egg cdd1d2 154 Pierrepont Street', 3003099: 'office 9e5b47 350 Henry Street (Polhemus Building)', 3001479: 'loft e3ddcb 25 Columbia Heights',
    3001475: 'mill a4634b Eagle Warehouse (28 Old Fulton Street)',
    # Dumbo
    3388734: 'pairs d6cfc0 70 Washington Street', 3000010: 'pairs d0c8b6 20 Jay Street', 3000088: 'pairs d6d0c2 45 Washington Street', 3000161: 'bands d5bb80 55 Prospect Street', 3000171: 'bands cbb58c 77 Sands Street', 3000170: 'pairs d8caa6 117 Adams Street', 3000178: 'pairs d8d3c7 175 Pearl Street',
    3000002: 'mill cdc6b6 10 Jay Street', 3329396: 'mill a06a54 135 Plymouth Street', 3335864: 'mill 9c6650 220 Water Street', 3000019: 'mill 9a5a46 Empire Stores (55 Water Street)', 3391222: 'flat b5694f 85 Adams Street (Beacon Tower)', 3000018: 'mill cfc8ba 160 John Street', 3000116: 'few cbc7ba 78 Hudson Avenue',
    3395539: 'power a06a55 Hudson Avenue Generating Station',
    # downtown
    3002555: 'egg cdc6b8 111 Livingston Street', 3392981: 'bands cbd0d2 Be at Schermerhorn (189 Schermerhorn Street)', 3397443: 'frame a26a52 The Addison (225 Schermerhorn Street)', 3255603: 'wide b07f68 2 MetroTech Center (100 Myrtle Avenue)', 3058223: 'wide bf9f83 3 MetroTech Center', 3058187: 'bands cbb9a0 9 MetroTech Center',
    3000265: 'pairs c5bda9 6 MetroTech Center (333 Jay Street)', 3000246: 'bands cdbfa6 11 MetroTech Center', 3335892: 'pairs cdbd9e City Tech, Namm Hall (300 Jay Street)', 3000182: 'bands b5b9ba City Tech, Voorhees Hall (186 Jay Street)', 3346512: 'wide b98f6e 205 State Street', 3392969: 'office d0c7b5 345 Adams Street (Brooklyn Edison)',
    3319419: 'bands b9a18c 130 Livingston Street', 3424452: 'frame c3b49c 222 Duffield Street', 3396736: 'frame 8e9598 216 Duffield Street', 3421373: 'frame b9b2a4 229 Duffield Street', 3329443: 'pairs d3bd8a 240 Livingston Street', 3002557: 'bands b9c0c2 65 Court Street', 3338887: 'office c4ab88 385 Flatbush Avenue Extension (LIU Paramount)',
    3388736: 'wide a05c48 125 Court Street', 3378157: 'few b7ada0 110 Court Street', 3002559: 'slits dedbd4 250 Joralemon Street (Brooklyn Law School)', 3000534: 'court cfc5ae 120 Schermerhorn Street (Criminal Court)', 3000428: 'bands c0bca4 32 Smith Street', 3335884: 'loft c9bda3 40 Flatbush Avenue Extension', 3000349: 'office 86654f 65 Willoughby Street',
    3000350: 'office cdbd9d 81 Willoughby Street (New York and New Jersey Telephone)', 3058594: 'bands 3a3b3c 395 Flatbush Avenue Extension', 3002556: 'wide d2b77f 77 Livingston Street', 3002544: 'flat d2c7ae 67 Livingston Street', 3002707: 'flat bda283 96 Schermerhorn Street', 3058255: 'wide b5896c University Towers, 122 Ashland Place',
    3058256: 'wide b5896c University Towers, 191 Willoughby Street', 3058257: 'wide b5896c University Towers, 175 Willoughby Street', 3322037: 'wide b5896c 130 St Edwards Street', 3000753: 'grand c3a57b 30 Third Avenue', 3334963: 'office b08a68 190 Willoughby Street', 3350165: 'office c2a684 75 DeKalb Avenue, east wing',
    3338884: 'office c2a684 75 DeKalb Avenue, west wing', 3329431: 'mill cfc8b6 265 Gold Street', 3059161: 'office c7ab8a 41 Flatbush Avenue', 3394335: 'glass b9c6c4 160 Schermerhorn Street', 3000216: 'pairs d7d2c4 49 Flatbush Avenue Extension', 3000483: 'bands b58f63 38 Flatbush Avenue', 3000519: 'grand a5714f 285 Schermerhorn Street',
    3392395: 'frame 9b5f4b 85 Smith Street', 3000452: 'bands a9a69c 25 Elm Place', 3418152: 'wide a05f4b 180 Nassau Street', 3000404: 'office d7d3c8 485 Fulton Street', 3329441: 'bands d0c6ad 498 Fulton Street', 3332518: 'pairs d4ccb8 1 Hoyt Street', 3059160: 'office c3a692 55 Flatbush Avenue', 3000261: 'strips cdc2a8 375 Pearl Street, Brooklyn',
    3000168: 'mill c9bda4 165 Sands Street', 3002695: 'frame c2ab88 199 State Street', 3058407: 'bands a06c55 426 DeKalb Avenue', 3058264: 'wide 8f5f4c 140 St Edwards Street', 3335231: 'nycha a0634c Ingersoll Houses (1)', 3335232: 'nycha a0634c Ingersoll Houses (2)', 3057921: 'nycha 9b745c 37 North Elliott Place',
    3251647: 'flat 9b6c54 Cumberland Hospital (39 Auburn Place)', 3001190: 'school c9c0a9 508 Pacific Street', 3332507: 'school 9a664f 85 St Edwards Street', 3323300: 'nycha 9c5d49 179 Hoyt Street', 3336072: 'nycha 9c5d49 229 Hoyt Street',
    # Navy Yard and the south side of Williamsburg
    3335153: 'loft c2b89f Brooklyn Navy Yard, Building 5', 3335122: 'loft b5ad9c Brooklyn Navy Yard, Building 292', 3335182: 'shed b7ae9c Steiner Studios', 3348094: 'shed c9bd9f Steiner Studios, Building 1', 3348095: 'shed b5ab95 Steiner Studios, Building 2', 3054158: 'bands dcd8cc 35 Ryerson Street',
    3329765: 'loft b9b2a2 39 Hall Street', 3329764: 'pairs cfc8b8 47 Hall Street', 3054155: 'pairs c3b9a2 29 Ryerson Street', 3059905: 'nycha c9aa7e Independence Towers (1)', 3341987: 'nycha c9aa7e Independence Towers (2)', 3341986: 'nycha c9aa7e Independence Towers (3)', 3334989: 'nycha b99a74 Independence Towers (4)',
    3334990: 'nycha 9a7256 Independence Towers (5)', 3334991: 'nycha 9a7256 Independence Towers (6)', 3323171: 'slab cbb08c Bedford Gardens (1)', 3323169: 'slab cbb08c Bedford Gardens (2)', 3251702: 'wide a08268 70 Clymer Street', 3059901: 'wide a08268 626 Wythe Avenue', 3059906: 'school a8764f 525 Bedford Avenue',
    3399844: 'strips 7d4a3c 540 Bedford Avenue', 3341977: 'nycha c7a67c Jonathan Williams Plaza (1)', 3341976: 'nycha a8886a Jonathan Williams Plaza (2)', 3251681: 'nycha a8886a Jonathan Williams Plaza (3)', 3251682: 'nycha a8886a Jonathan Williams Plaza (4)',
    # Williamsburg and Greenpoint
    3397391: 'glass c9d0d3 34 North 7th Street', 3397614: 'frame cdbfa6 135 North 7th Street', 3059506: 'pairs dcd4c1 Gretsch Building (60 Broadway)', 3397615: 'frame 8d7160 11 Broadway', 3062888: 'pairs 8f5a47 The Esquire (330 Wythe Avenue)', 3059801: 'pairs c7b995 475 Kent Avenue', 3414037: 'frame 7e5f52 146 South 4th Street',
    3391875: 'glass 5e6b75 20 Bayard Street', 3391337: 'glass 55626b 30 Bayard Street', 3062358: 'slots e6e1d3 Austin, Nichols and Company Warehouse (184 Kent Avenue)', 3394368: 'bands 4a525a 110 South 8th Street', 3393895: 'mill 99634d 14 Bayard Street', 3064253: 'wide c3b59d 200 Franklin Street',
    3071024: 'school a0735c 205 Bushwick Avenue', 3063128: 'school 8e5f49 191 South 3rd Street', 3063399: 'mill a5593f 390 Wythe Avenue', 3063188: 'school 8f5a48 331 South 3rd Street', 3330121: 'church c8c2b2 St. Cecilia Church (70 Herbert Street)',
    # Park Slope, Prospect Heights, Grand Army Plaza
    3029715: 'balc 86634f Tivoli Towers (49 Crown Street)', 3057520: 'slab b27f60 Atlantic Terminal Houses, 487 Carlton Avenue', 3321981: 'wide 7d4a3b 475 Carlton Avenue', 3020373: 'church d0c8b6 Old First Reformed Church', 3020355: 'church b9b5aa St. Francis Xavier Church', 3026581: 'mill a05943 14th Regiment Armory (1402 Eighth Avenue)',
    3392865: 'wide b39072 880 Bergen Street', 3332418: 'school d0c9b8 883 Classon Avenue', 3024704: 'grand c8b698 1 Prospect Park West', 3024627: 'flat b08a6c 47 Plaza Street West', 3024821: 'grand c2a985 9 Prospect Park West', 3025510: 'school b98e62 John Jay High School (227 Seventh Avenue)', 3029306: 'balc b98a66 10 Plaza Street East',
    3022261: 'wide d0b784 341 10th Street', 3024655: 'flat d2c7b0 90 Eighth Avenue', 3029702: 'school d0c6b0 925 Carroll Street', 3024471: 'flat b3916f 1 Plaza Street West', 3420412: 'frame c4b396 385 Fourth Avenue', 3413788: 'frame d6d2c8 363 Fourth Avenue', 3029670: 'court d5cdbb 859 Classon Avenue', 3029636: 'grand d0c4ab 41 Eastern Parkway',
    3024968: 'flat c3ac8a 27 Prospect Park West', 3397905: 'frame b4946f 150 Fourth Avenue', 3259310: 'grand cdbfa5 17 Eastern Parkway (Union Temple House)', 3029312: 'flat c5b08f 50 Plaza Street East', 3029313: 'flat 9f7157 36 Plaza Street East', 3024625: 'grand cbbda2 39 Plaza Street West', 3029314: 'wide a5765f 34 Plaza Street East',
    3022136: 'flat 9d6f55 307 9th Street', 3025610: 'wide bf9c74 501 6th Street',
    # Red Hook
    3008877: 'silo b3ada0 Red Hook Grain Terminal', 3336460: 'stores d0c9b8 160 Imlay Street (New York Dock Building)', 3008286: 'stores c0b9a9 100 Imlay Street (New York Dock Building)', 3397571: 'frame d5d1c6 505 Court Street', 3323704: 'nycha a87a62 Red Hook Houses', 3336703: 'blue 3d67a3 IKEA Brooklyn (1 Beard Street)',
    3008338: 'pairs c6c2b6 80 Richards Street', 3336036: 'school c7a983 610 Henry Street', 3336622: 'few c9c4b6 183 Lorraine Street', 3003593: 'mill 94745f 23 Tiffany Place', 3336479: 'mill 9d5e48 5 Delavan Street', 3004886: "church 8d4c3b St. Stephen's Church (Hicks Street)", 3008084: 'mill a05a45 467 Court Street',
    3008872: 'stores 9a5a45 Red Hook Stores, north', 3008873: 'stores 9a5a45 Red Hook Stores (480 Van Brunt Street)',
    # Sunset Park
    3009828: 'mill cdbd9f Metropolitan Detention Center (100 29th Street)', 3009889: 'pairs d6c8a6 Liberty View Industrial Plaza (850 Third Avenue)', 3337687: 'flat a9795f Maimonides Medical Center (4801 Tenth Avenue)', 3137601: 'strips 7d4b3d 4915 Tenth Avenue', 3010890: 'pairs d1cab9 4312 Second Avenue', 3014856: 'loft d9cba0 5501 First Avenue',
    3337343: 'church c2bcae Our Lady of Perpetual Help', 3336897: 'loft cec7b6 Industry City, Building 2', 3336900: 'loft cec7b6 Industry City, Building 3', 3336903: 'loft cec7b6 Industry City, Building 4', 3345565: 'loft cec7b6 Industry City, Building 5', 3336906: 'loft cec7b6 Industry City, Building 6', 3398687: 'loft cec7b6 Industry City, Building 7',
    3332010: 'loft b9ae98 52 39th Street', 3010580: 'school b07a52 340 40th Street', 3144482: 'school c7b394 350 67th Street', 3011002: 'school a4765c 4305 Seventh Avenue', 3140612: 'school 8a6a58 5801 Fort Hamilton Parkway', 3146491: 'school d0c6b1 7119 Ridge Boulevard', 3136085: 'school cbbd9e 4301 Fort Hamilton Parkway',
    3396870: 'frame 7f5b4c 574 Fourth Avenue', 3137105: 'bands b5b2a9 4723 Tenth Avenue', 3336793: 'loft b9b2a3 62 18th Street', 3328791: 'loft b5b4af 6301 Second Avenue', 3010432: 'pairs 9b7458 341 39th Street', 3346114: 'mill b9b096 Bush Terminal, 41st Street', 3378188: 'mill b9b096 Bush Terminal, 42nd Street',
    3378184: 'mill 97765f 5102 First Avenue', 3336293: 'flat a3765c Maimonides Medical Center (4802 Tenth Avenue)', 3015916: 'mill 83503f 5801 Second Avenue',
    # Coney Island and Brighton Beach
    3188416: 'wide b5ae9f Sea Rise (1)', 3426147: 'wide b5ae9f Sea Rise (2)', 3347686: 'wide b5ae9f Sea Rise (3)', 3430086: 'bands c9bfa6 Coney Island Hospital (2601 Ocean Parkway)', 3339183: 'wide b8ab96 Sea Park East (1)', 3336547: 'wide b8ab96 Sea Park East (2)', 3245726: 'balc dad7ce 1311 Brightwater Avenue',
    3245725: 'balc d4d1c7 35 Seacoast Terrace', 3245104: 'balc 9b6b50 500 Brightwater Court', 3320627: 'balc d5cbb9 Brightwater Towers (501 Surf Avenue)', 3320628: 'balc d5cbb9 Brightwater Towers (601 Surf Avenue)', 3394729: 'balc d5cbb9 Brightwater Towers (3030 West 5th Street)', 3321834: 'slab b59b82 2930 West 30th Street',
    3189510: 'slab a98a74 2911 West 36th Street', 3189540: 'slab a48b6c 2950 West 24th Street', 3336751: 'church d3c8b0 St. Mark Church (2601 East 19th Street)', 3326937: 'bands c2bba9 Kingsborough Community College (1)', 3348024: 'bands c2bba9 Kingsborough Community College (2)', 3321762: 'slab 8e5f4d 3601 Surf Avenue',
    3189556: 'nycha 9a6a4f 2007 Surf Avenue', 3337265: 'balc 8a5948 2475 West 16th Street', 3337264: 'balc 8a5948 2483 West 16th Street', 3189551: 'slab bcb6a8 2920 West 21st Street', 3187689: 'wide 8a5a49 2650 Cropsey Avenue', 3321110: 'wide a98c6c 2740 Cropsey Avenue (1)', 3321111: 'wide a98c6c 2740 Cropsey Avenue (2)',
    3336511: 'wide 935d4a 2630 Cropsey Avenue (1)', 3336512: 'wide 935d4a 2630 Cropsey Avenue (2)', 3189543: 'nycha 94604c 2945 West 23rd Street', 3321839: 'nycha 94604c 2946 West 23rd Street', 3188894: 'nycha 94604c 2832 West 23rd Street', 3245696: 'balc dedbd2 160 West End Avenue', 3196066: 'balc c5ab86 2650 Ocean Parkway',
    3321629: 'balc c4bfb2 2850 West 24th Street', 3322028: 'balc c4bfb2 2920 West 28th Street', 3328935: 'balc c4bfb2 2730 West 33rd Street', 3189511: 'slab 94705a 3531 Surf Avenue', 3245130: 'slab 9d6f58 3161 Brighton 6th Street', 3189607: 'grand d0c6b1 Shore Theater (1301 Surf Avenue)', 3321771: 'slab b38c70 2914 West 31st Street',
    3321766: 'slab b38c70 2945 West 33rd Street (1)', 3321768: 'slab b38c70 2945 West 33rd Street (2)', 3321767: 'slab b38c70 2945 West 33rd Street (3)', 3321765: 'slab b38c70 2950 West 33rd Street (1)', 3321763: 'slab b38c70 2950 West 33rd Street (2)', 3321764: 'slab b38c70 2950 West 33rd Street (3)',
    3326901: 'wide a8755c 34 West End Avenue', 3322050: 'nycha a06a52 3021 West 25th Street', 3322042: 'nycha a87157 Coney Island Houses (1)', 3322043: 'nycha a87157 Coney Island Houses (2)', 3322044: 'nycha a87157 Coney Island Houses (3)', 3322045: 'nycha a87157 Coney Island Houses (4)', 3322046: 'nycha a87157 Coney Island Houses (5)',
    3321616: 'slab 9e7259 3202 Neptune Avenue', 3340264: 'wide 9f6a50 2659 West 36th Street', 3187407: 'school a0705a 87 Bay 49th Street', 3196293: 'school c9c0aa Abraham Lincoln High School (2800 Ocean Parkway)', 3245498: 'school b9b2a4 1075 Ocean View Avenue', 3196595: 'school d2bfa5 2929 West 2nd Street',
}
KINDS |= {
    'stores': dict(look=dict(bay=4.6, x=(.3, .7), y=(.3, .74), glass='34393b', deep=.4), floor=4.4),   # warehouses by the water, small openings in thick walls
    'slots': dict(look=dict(bay=1.7, x=(.3, .72), y=(.16, .82), every=3, thick=.34, deep=.5), floor=4.3),   # Cass Gilbert's white warehouse: narrow windows in threes
    'shed': dict(look=dict(bay=7., x=(.08, .92), y=(.72, .9), glass='5a666b', deep=.1), floor=11.),
    'power': dict(look=dict(bay=7., x=(.24, .76), y=(.12, .8), glass='3a4145', deep=.6), floor=16.),
    'silo': dict(look=dict(kind='solid'), floor=9.), 'blue': dict(look=dict(kind='solid'), floor=9.),
}
SETBACK = {3002008: '33465a', 3392981: '5d7485', 3002557: '3f5258', 3002095: '2f3b44', 3058594: '26303a', 3394335: '9fb2b0', 3397391: '5f7d92', 3391875: '44586a', 3391337: '3f5262'}   # glass of a colour of its own


def held():
    """Every building of brooklyn.json: its place, turn, main height, storeys and faces with what they are."""
    d = json.load(open(HERE + '/brooklyn.json')); v, at = unfolded(d).astype(int), 0
    for bin_, x, y, (turn, main, storeys), count in d['list']:
        faces = []
        for _ in range(count): k, n = v[at], v[at + 1]; faces.append((int(k), v[at + 2:at + 2 + 3 * n].reshape(-1, 3) / 20)); at += 2 + 3 * n
        yield int(bin_), x, y, turn, main, storeys, faces


def raised(z0, z1, cuts):
    """The heights at which a wall is cut."""
    zs = [z0, *(c for c in cuts if z0 + .5 < c < z1 - .5), z1]; return list(zip(zs, zs[1:]))


def cornice(b, faces, z, out, high, look):
    """A ledge along the street fronts that end at the main roof."""
    for k, p in faces:
        if k != 1 or abs(p[:, 2].max() - z) > 1.2 or np.ptp(p[:, 2]) < 6: continue
        i = np.lexsort((p[:, 1], p[:, 0])); a, c = p[i[0], :2], p[i[-1], :2]; L = np.hypot(*(c - a))
        if L < 6 or np.abs((p[:, :2] - a) @ np.array([a[1] - c[1], c[0] - a[0]]) / L).max() > .3: continue
        d = (c - a) / L; n = np.array([d[1], -d[0]]); n = n if n @ (a + c) > 0 else -n; top = p[:, 2].max(); a, c = a - d * out * .5, c + d * out * .5; o = n * out
        b.face([(*(a + o), top - high), (*(c + o), top - high), (*(c + o), top + .1), (*(a + o), top + .1)], look); b.face([(*a, top + .1), (*(a + o), top + .1), (*(c + o), top + .1), (*c, top + .1)], look); b.face([(*a, top - high), (*(a + o), top - high), (*(c + o), top - high), (*c, top - high)], look)


def built(bin_, x, y, turn, main, storeys, faces):
    kind, colour, name = TABLE[bin_].split(' ', 2); K = KINDS[kind]; f = main / storeys if storeys else 0; f = f if .72 * K['floor'] < f < 1.45 * K['floor'] else main / max(1, round(main / K['floor'])); f = K['floor'] if kind in FIXED else round(f / .3) * .3
    look = dict(K['look']); glass = SETBACK.get(bin_, look.pop('glass', '343b40')); look.pop('glass', None); front = wall(colour, glass, floor=f, **look) if look.get('kind') != 'solid' else wall(colour, kind='solid'); solid = wall(colour, kind='solid'); b = Building(name, x, y, turn); b.thrifty = True; own = BACKS[bin_ % 3]
    back = wall(own, glass, floor=f, **look) if K.get('back') else front; lot = wall(own if K.get('back') else min(PLAIN, key=lambda c: np.abs(np.subtract(kit.rgb(true(c)), kit.rgb(true(colour)))).sum()), bay=6., floor=3. if f < 3.6 else 4.2, x=(.42, .58), y=(.32, .72), deep=.2) if kind not in ('silo', 'blue', 'shed', 'glass') else front; tiers, cuts = {}, []
    if 'base' in K and main > 7 * f: n, c, w = K['base']; cuts.append(n * f); tiers['base'] = n * f, wall(c or colour, floor=3.2 if f < 3.6 else 4.2, **w)
    if 'top' in K and main > 9 * f: n, c, w = K['top']; cuts.append(main - n * f); tiers['top'] = main - n * f, wall(c or colour, floor=f, **w)
    for k, p in faces:
        if k in (0, 4): b.face(p, None); continue
        if k == 5: b.face(p, solid); continue
        s = {1: front, 2: back, 3: lot}[k]; z0, z1 = p[:, 2].min(), p[:, 2].max(); parts = [p]
        if k == 1:
            for z in cuts: parts = [q for r in parts for q in (kit.sliced(r, z) if r[:, 2].min() < z - .3 and r[:, 2].max() > z + .3 else [r])]
        for q in parts: z = q[:, 2].mean(); b.face(q, tiers['base'][1] if k == 1 and 'base' in tiers and z < tiers['base'][0] else tiers['top'][1] if k == 1 and 'top' in tiers and tiers['top'][0] < z <= main + 1 else s)
    if 'cap' in K: cornice(b, faces, main, *K['cap'], wall(K['base'][1] if 'base' in K else colour, kind='solid'))
    if bin_ in MORE: MORE[bin_](b, faces, main)
    return b


MORE = {}


def buildings():
    return [built(*r) for r in held() if r[0] in TABLE]
