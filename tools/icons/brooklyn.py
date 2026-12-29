"""Brooklyn seen from the air: the buildings between Greenpoint and Coney Island that stand out but were still wrapped in the wall of their kind. Heights, Dumbo, downtown, Navy Yard, Williamsburg, Park Slope, Red Hook, Sunset Park, Coney Island.

Shapes and which wall faces what come from brooklyn.json (see brooklyn_shapes.py). In the table: building number, kind of wall, its colour as a photo in the sun shows it, name. Colours, kinds and bases were read by eye off photographs
(for those from before 1985 mostly the city's own tax photos), never measured; so were the additions further below. The height of a floor is the height of the main roof by the storeys of the tax records, where those fit.
Made up: the plain brick of side and back walls, and what the kinds of window have in common.
"""
import json
import os

import numpy as np
import shapely

import kit
from boroughs import true
from fold import unfolded
from kit import Building, circle, rect

HERE = os.path.dirname(os.path.abspath(__file__)); MINE, ROWS = {}, {}


def bricks(c):
    """Seen from close by, icons.js draws bricks on walls whose green is less than .55 of their red, and blocks of stone on others. Brown ones just above that are brick here: a touch redder, as bright as before."""
    r, g, b = c; k = (.3 * r + .6 * g) / (.3 * r + .6 * .54 * r); return [round(r * k, 4), round(.54 * r * k, 4), b] if .55 <= g / r < .66 else c


def wall(colour, glass='343b40', sill=None, **k):
    """A style by its looks; one of the others here if that is half as close as what thrifty() in build.py takes for the same."""
    key = repr((colour, glass, sill, sorted(k.items())))
    if key in MINE: return MINE[key]
    name = f'brooklyn {len(MINE)}'; kit.style(name, true(colour), true(glass, True), true(sill) if sill else None, **{**dict(gloss=.6, vary=.55), **k}); v = kit.STYLES[-1]; v[8:11] = bricks(kit.shared(v[8:11], 24)); v[12:15] = kit.shared(v[12:15], 24)
    for m, r in ROWS.items():
        if all(abs(a - b) <= d / 2 for a, b, d in zip(r, v, kit.ALIKE)) and (r[9] < .55 * r[8]) == (v[9] < .55 * v[8]): kit.STYLES.pop(); del kit.NAMES[name]; name = m; break
    else: ROWS[name] = v
    MINE[key] = name; return name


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
FIXED = {'church', 'shed', 'power', 'lab'}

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
    3392395: 'frame 9b5f4b 85 Smith Street', 3000452: 'bands a9a69c 25 Elm Place', 3418152: 'wide a05f4b 180 Nassau Street', 3000404: 'office d7d3c8 485 Fulton Street', 3329441: 'bands d0c6ad 498 Fulton Street', 3332518: 'pairs d4ccb8 1 Hoyt Street', 3059160: 'office c3a692 55 Flatbush Avenue', 3000261: 'strips cdc2a8 Brooklyn Friends School (375 Pearl Street)',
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
    3245725: 'balc d4d1c7 35 Seacoast Terrace', 3245104: 'balc 9b6b50 500 Brightwater Court', 3320627: 'wide cdc0a6 Brightwater Towers (501 Surf Avenue)', 3320628: 'wide cdc0a6 Brightwater Towers (601 Surf Avenue)', 3394729: 'wide cdc0a6 Brightwater Towers (3030 West 5th Street)', 3321834: 'slab b59b82 2930 West 30th Street',
    3189510: 'slab a98a74 2911 West 36th Street', 3189540: 'slab a48b6c 2950 West 24th Street', 3336751: 'church d3c8b0 St. Mark Church (2601 East 19th Street)', 3326937: 'bands c2bba9 Kingsborough Community College (1)', 3348024: 'bands c2bba9 Kingsborough Community College (2)', 3321762: 'slab 8e5f4d 3601 Surf Avenue',
    3189556: 'nycha 9a6a4f 2007 Surf Avenue', 3337265: 'balc 8a5948 2475 West 16th Street', 3337264: 'balc 8a5948 2483 West 16th Street', 3189551: 'slab bcb6a8 2920 West 21st Street', 3187689: 'wide 8a5a49 2650 Cropsey Avenue', 3321110: 'wide a98c6c 2740 Cropsey Avenue (1)', 3321111: 'wide a98c6c 2740 Cropsey Avenue (2)',
    3336511: 'wide 935d4a 2630 Cropsey Avenue (1)', 3336512: 'wide 935d4a 2630 Cropsey Avenue (2)', 3189543: 'nycha 94604c 2945 West 23rd Street', 3321839: 'nycha 94604c 2946 West 23rd Street', 3188894: 'nycha 94604c 2832 West 23rd Street', 3245696: 'balc dedbd2 160 West End Avenue', 3196066: 'balc c5ab86 2650 Ocean Parkway',
    3321629: 'balc c4bfb2 2850 West 24th Street', 3322028: 'balc c4bfb2 2920 West 28th Street', 3328935: 'balc c4bfb2 2730 West 33rd Street', 3189511: 'slab 94705a 3531 Surf Avenue', 3245130: 'slab 9d6f58 3161 Brighton 6th Street', 3189607: 'grand d0c6b1 Shore Theater (1301 Surf Avenue)', 3321771: 'slab b38c70 2914 West 31st Street',
    3321766: 'slab b38c70 2945 West 33rd Street (1)', 3321768: 'slab b38c70 2945 West 33rd Street (2)', 3321767: 'slab b38c70 2945 West 33rd Street (3)', 3321765: 'slab b38c70 2950 West 33rd Street (1)', 3321763: 'slab b38c70 2950 West 33rd Street (2)', 3321764: 'slab b38c70 2950 West 33rd Street (3)',
    3326901: 'wide a8755c 34 West End Avenue', 3322050: 'nycha a06a52 3021 West 25th Street', 3322042: 'nycha a87157 Coney Island Houses (1)', 3322043: 'nycha a87157 Coney Island Houses (2)', 3322044: 'nycha a87157 Coney Island Houses (3)', 3322045: 'nycha a87157 Coney Island Houses (4)', 3322046: 'nycha a87157 Coney Island Houses (5)',
    3321616: 'slab 9e7259 3202 Neptune Avenue', 3340264: 'wide 9f6a50 2659 West 36th Street', 3187407: 'school a0705a 87 Bay 49th Street', 3196293: 'school c9c0aa Abraham Lincoln High School (2800 Ocean Parkway)', 3245498: 'school b9b2a4 1075 Ocean View Avenue', 3196595: 'school d2bfa5 2929 West 2nd Street',
    # newer than the model, or with another outline there: today's outline drawn up
    3335094: 'loft c8c2b4 470 Vanderbilt Avenue', 3421807: 'bands b9bcbb 399 Sands Street (Brooklyn Navy Yard)', 3430552: 'frame b7ab9a Tower on Tillary Street', 3330787: 'frame c2b096 54 Crown Street',
    3385303: 'slab b38c70 2949 West 28th Street', 3429924: 'frame a58d78 Williamsburg Wharf (1)', 3429921: 'frame a58d78 Williamsburg Wharf (2)', 3429922: 'frame a58d78 Williamsburg Wharf (3)',
    3429925: 'frame a58d78 Williamsburg Wharf (4)', 3430297: 'frame 8f6a55 251 Douglass Street', 3429813: 'frame b9b0a2 870 Atlantic Avenue', 3335934: 'office cdc6b6 172 Remsen Street (Brooklyn Union Gas Company)',
    3429307: 'frame a48a74 101 Fleet Place', 3398092: 'wide c2b39a 2954 West 29th Street', 3426616: 'frame d2c8b6 5 River Park', 3429971: 'frame 9a9b98 125 Third Street', 3430308: 'glass a9b2b6 47 Willoughby Street',
    3427523: 'glass a9b2b6 Tower on Bridge Street', 3029709: 'frame b59f86 931 Carroll Street', 3430040: 'frame 8a6656 35 Jay Street', 3245026: 'wide c0ab8c Brighton Towers',
    3396771: 'frame b28a6c 467 Keap Street', 3398246: 'balc cfc4ae 2968 Brighton 6th Street', 3341975: 'nycha a8886a Jonathan Williams Plaza (5)', 3426146: 'balc c9c6bc Sea Rise (4)', 3420391: 'bands b7b2a8 300 Schermerhorn Street',
    3429095: 'frame 66635f Moxy Williamsburg (353 Bedford Avenue)', 3424494: 'frame a98a6a Stonewall House (112 St Edwards Street)', 3001482: 'wide a2674e 124 Columbia Heights', 3425870: 'frame b9b2a6 Tower on Union Avenue',
    3413894: 'frame 8b5e4b 177 Front Street', 3397135: 'frame 6a6a69 Caesura (280 Ashland Place)', 3058411: 'wide a3735c 240 Willoughby Street', 3413929: 'frame 85837d One John Street', 3425984: 'frame b3aca0 157 Remsen Street',
    3424473: 'bands 8d9092 46 Nevins Street', 3002104: 'glass c5cbca 172 Montague Street', 3430061: 'frame b0a493 104 Fleet Place', 3429997: 'frame b0a493 165 Willoughby Street', 3429999: 'frame b0a493 106 Fleet Place',
    3430016: 'frame b0a493 277 Flatbush Avenue Extension', 3429996: 'frame b0a493 163 Willoughby Street',
    # more houses
    3059236: 'office a9785c 55 Hanson Place', 3396901: 'frame b5977a 257 Gold Street', 3424124: 'frame b5977a 257 Gold Street, west wing', 3403907: 'frame b5977a 277 Gold Street',
    3389367: 'frame c4b08e Bridgeview Tower (189 Bridge Street)', 3395077: 'flat b58a66 545 Prospect Place', 3388320: 'flat b58a66 565 Prospect Place', 3396392: 'frame 94705c Navy Green (45 Clermont Avenue)',
    3387624: 'frame dcc7a4 Oceana (1)', 3392377: 'frame dcc7a4 Oceana (2)', 3389349: 'frame dcc7a4 Oceana (3)', 3350130: 'frame dcc7a4 Oceana (4)', 3350131: 'frame dcc7a4 Oceana (5)', 3348644: 'frame dcc7a4 Oceana (6)',
    3350132: 'frame dcc7a4 Oceana (7)', 3426047: 'frame b59a7c 1133 Banner Avenue', 3423923: 'frame b59a7c 1115 Banner Avenue', 3000244: 'wide b89c80 101 Tech Place', 3336073: 'nycha 9c5d49 229 Hoyt Street (2)',
    3259642: 'slab 9a6b55 2830 West 28th Street', 3059262: 'grand a97a5c 67 Hanson Place', 3058921: 'grand b08562 The Griffin (101 Lafayette Avenue)', 3321974: 'slab b27f60 173 South Elliott Place',
    3321979: 'wide 7d4a3b 475 Carlton Avenue (2)', 3392416: 'frame a2654f The Novo (343 Fourth Avenue)', 3397513: 'frame b9a78e The Crest (302 2nd Street)', 3001734: 'grand b39070 1 Pierrepont Street',
    3024765: 'flat c7ab88 118 Eighth Avenue', 3001927: 'flat a9775a 22 Monroe Place', 3002093: 'office 8e5b47 Franklin Trust Company Building (166 Montague Street)', 3002538: 'office d0c5ae 142 Joralemon Street',
    3001779: 'flat c6b091 35 Pierrepont Street', 3322034: 'wide b5896c 130 St Edwards Street (2)', 3322035: 'wide b5896c 130 St Edwards Street (3)', 3322036: 'wide b5896c 130 St Edwards Street (4)',
    3322038: 'wide b5896c 130 St Edwards Street (5)', 3000324: 'office 8a4a38 Brooklyn Fire Headquarters (365 Jay Street)', 3001945: 'wide b98a6a 2 Pierrepont Street', 3393140: 'frame 9b9a97 100 Luquer Street',
    3002547: 'office c8b795 184 Joralemon Street', 3002644: 'frame c7b79d 61 Schermerhorn Street', 3000090: 'mill 9b5a47 68 Jay Street (Grand Union Tea Company)', 3337105: 'loft c9bda3 Industry City, Building 19',
    3337106: 'loft c9bda3 Industry City, Building 20',
    # churches, courts, halls
    3006938: 'church 8d887e St. Agnes Church (433 Sackett Street)', 3027661: 'church cfc3ab Co-Cathedral of St. Joseph (856 Pacific Street)', 3019017: 'church 93705a St. Augustine Church (116 Sixth Avenue)',
    3001867: 'church 7a5c49 First Presbyterian Church (124 Henry Street)', 3071205: 'church a59c8c Most Holy Trinity Church (138 Montrose Avenue)', 3002076: 'church 7d7468 Our Lady of Lebanon Cathedral (113 Remsen Street)',
    3057525: 'church 9a9185 Church of St. Luke and St. Matthew (520 Clinton Avenue)', 3329460: 'church 7a5c49 Grace Church (254 Hicks Street)', 3001642: 'church 93523f Plymouth Church (57 Orange Street)',
    3065138: 'church 9c4f3b St. Anthony of Padua Church (862 Manhattan Avenue)', 3056640: 'church 8a5a49 Brown Memorial Baptist Church (484 Washington Avenue)', 3022079: 'church 96604b St. Thomas Aquinas Church (249 9th Street)',
    3029253: 'church a99078 St. Teresa of Avila Church (563 Sterling Place)', 3250645: 'church 8e897f Visitation Church (98 Richards Street)', 3337809: 'church a49d90 St. Saviour Church (611 Eighth Avenue)',
    3003275: "church 8b6049 St. Paul's Church (190 Court Street)", 3337818: 'church c8beac Holy Name Church (245 Prospect Park West)', 3135425: 'church b89d7c St. Catherine of Alexandria Church (4001 Fort Hamilton Parkway)',
    3000575: 'church a4583f Baptist Temple (360 Schermerhorn Street)', 3001596: 'church b39a7a Assumption Church (55 Cranberry Street)', 3025309: 'church 9a9185 Park Slope Church (218 Eighth Avenue)',
    3025118: 'office cfc4ae Beth Elohim, school house', 3024990: 'church d2c8b2 Congregation Beth Elohim (274 Garfield Place)', 3067574: 'church bba586 St. Stanislaus Kostka Church (607 Humboldt Street)',
    3001917: 'church 84685a First Unitarian Church (116 Pierrepont Street)', 3335929: 'church 7a5c4a St. Ann and the Holy Trinity Church (157 Montague Street)',
    3002006: 'court 9a5540 Center for Brooklyn History (128 Pierrepont Street)', 3061568: 'church c9b183 Russian Orthodox Cathedral of the Transfiguration', 3255641: 'church 7d6250 Christ Church (326 Clinton Street)',
    3001941: 'mill 8f5542 Heights Casino (75 Montague Street)', 3059187: 'church 96513f Hanson Place Central United Methodist Church', 3059635: 'church 806152 New England Congregational Church (179 South 9th Street)',
    3057491: 'church 9a6a58 Hanson Place Seventh-day Adventist Church', 3019490: 'church 7e5f4c Memorial Presbyterian Church (48 Seventh Avenue)', 3064583: 'church 9a5a46 Church of St. Elias (149 Kent Street)',
    3339260: 'court c2a684 Litchfield Villa', 3026610: 'few d5c8ae Pavilion Theater (188 Prospect Park West)', 3001881: 'court d6cfbd Appellate Division Courthouse (45 Monroe Place)',
    3010833: 'court cfc6b0 Sunset Park Court House (4201 Fourth Avenue)', 3027810: 'court d0c5ae 78th Precinct (65 Sixth Avenue)', 3059185: 'court d2bf9b Brooklyn Academy of Music (30 Lafayette Avenue)',
    3058612: 'court d4cabb Harvey Theater (651 Fulton Street)',
    # sheds
    3335134: 'shed b7b2a5 Brooklyn Navy Yard, Building 293', 3424313: 'lab a8765c New Lab (Brooklyn Navy Yard, Building 128)', 3335126: 'mill a77a62 Brooklyn Navy Yard, Building 268',
    3335178: 'mill a77a62 Brooklyn Navy Yard, Building 131', 3057470: 'few bd9d7c Atlantic Center (625 Atlantic Avenue)', 3394734: 'shed c9ccca Warehouse, 640 Columbia Street', 3421829: 'shed c9ccca Warehouse, 280 Richards Street',
    3430137: 'shed b9bdbd Warehouse, 730 Court Street', 3189656: 'shed c7c4ba Abe Stark Skating Rink',
    # and more churches, schools, armories and other landmarks, also further east
    3423914: 'frame dcc7a4 Oceana (8)', 3347773: 'frame dcc7a4 Oceana (9)', 3348704: 'frame dcc7a4 Oceana (10)', 3348705: 'frame dcc7a4 Oceana (11)', 3337157: "church c2a27c St. Michael's Church (352 42nd Street)",
    3335288: 'church 8e887c Our Lady of Victory Church (583 Throop Avenue)', 3051641: "court 94543c Boys' High School (832 Marcy Avenue)", 3330102: 'church 9b5a45 St. John the Evangelist Lutheran Church (195 Maujer Street)',
    3064840: "church 96513d St. John's Lutheran Church (155 Milton Street)", 3029748: 'mill 8a4f3f 23rd Regiment Armory (1322 Bedford Avenue)', 3251084: 'church c2a985 St. Gregory the Great Church (224 Brooklyn Avenue)',
    3045367: 'mill bfae94 13th Regiment Armory (357 Marcus Garvey Boulevard)', 3059118: 'court d9d2c3 Brooklyn Masonic Temple (317 Clermont Avenue)', 3059154: 'church d2c9b6 Queen of All Saints Church (300 Vanderbilt Avenue)',
    3062271: 'church b98f6d Our Lady of Mount Carmel Church (275 North 8th Street)', 3055532: 'school 95523f Higgins Hall, Pratt Institute', 3053020: "court 8e4f3d Girls' High School (475 Nostrand Avenue)",
    3001185: 'church 9a5a45 Bethlehem Lutheran Church (Third Avenue and Pacific Street)', 3004582: 'church 8f4f3d South Congregational Church (360 Court Street)', 3030357: 'church 8a4c3c Church at 605 Nostrand Avenue',
    3075643: "church d8c79f St. Barbara's Church (Central Avenue and Bleecker Street)", 3055373: 'church b39a76 Emmanuel Baptist Church (279 Lafayette Avenue)',
    3059350: 'church 7c5a48 Lafayette Avenue Presbyterian Church (85 South Oxford Street)', 3335988: "church 8c4e3e St. Peter's Church (Hicks and Warren Streets)",
    3058571: 'church 96503d Simpson Methodist Church (209 Clermont Avenue)', 3341956: 'grand b5654c The Mohawk (379 Washington Avenue)', 3064408: 'flat 9a4f3b Astral Apartments (184 Franklin Street)',
    3030397: 'church 8b4a3c New York Avenue Methodist Church (121 New York Avenue)', 3030380: 'church c9bda6 First Church of Christ, Scientist (New York Avenue)', 3044038: 'church 8f4f3c Antioch Baptist Church (828 Greene Avenue)',
    3335976: "church 9a513d St. Paul's Lutheran Church (306 Rodney Street)", 3255616: "mill 9a5a44 57 Poplar Street (Children's Aid Society)", 3336006: 'church c3b497 Kane Street Synagogue (236 Kane Street)',
    3338996: 'court 94503c Flatbush Town Hall (35 Snyder Avenue)', 3117881: 'few cfc9bb Sears Roebuck (2307 Beverley Road)', 3065317: 'court d3ccbc Greenpoint Savings Bank (807 Manhattan Avenue)',
    3026297: 'mill 94503d Ansonia warehouse (445 12th Street)', 3059492: 'school cbb48c Bishop Loughlin High School (357 Clermont Avenue)', 3259250: "school 8a5c4a St. Augustine's School (48 Park Place)",
    3055092: "church b8b09f St. Luke's Lutheran Church (259 Washington Avenue)", 3338890: 'church 8c867b Church of the Good Shepherd (334 MacDonough Street)', 3053009: 'flat 8f523f Alhambra Apartments (500 Nostrand Avenue)',
    3066698: 'court a8654c McCarren Park bathhouse (776 Lorimer Street)', 3003875: 'church 7d5f4d Strong Place Baptist Church (56 Strong Place)', 3002246: 'church 7c5c4a Spencer Memorial Church (99 Clinton Street)',
    3071774: 'mill 99523e Ulmer Brewery (81 Beaver Street)', 3053328: 'church 97553f First A.M.E. Zion Church (54 MacDonough Street)', 3000533: 'court 97604c Friends Meeting House (110 Schermerhorn Street)',
    3001540: 'school a0644d Public School 8 (37 Hicks Street)', 3060997: 'court 90503f Public School 71K (119 Heyward Street)', 3055458: 'church a79c8a Cadman Memorial Church (210 Lafayette Avenue)',
    3002983: 'court d8d0c0 South Brooklyn Savings Bank (130 Court Street)', 3047406: 'church b5683f Embury Methodist Church (230 Decatur Street)', 3045802: 'church 965848 Grace Presbyterian Church (Stuyvesant Avenue)',
    3029757: "church 9a6a55 St. Bartholomew's Church (1227 Pacific Street)", 3330528: 'mill 96503c Old American Can Factory (232 Third Street)', 3024356: 'church 8a6f5e Grace United Methodist Church (33 Seventh Avenue)',
    3001859: 'flat a76f55 Clark Lane (52 Clark Street)', 3326025: 'flat 96543f 60 Pineapple Street', 3391484: 'court a05f4c Packer Collegiate Institute (170 Joralemon Street)',
    3335936: 'court a05f4c Packer Collegiate Institute, east wing', 3002010: 'court d0c6b2 Brooklyn Trust Company Building (177 Montague Street)', 3000166: 'loft c5bda9 110 Bridge Street',
    3398754: 'few b9bcb8 Hamilton Avenue marine transfer station', 3327878: 'wide c4a67c Williamsburg Houses (1)', 3327879: 'wide c4a67c Williamsburg Houses (2)', 3327881: 'wide c4a67c Williamsburg Houses (3)',
    3327882: 'wide c4a67c Williamsburg Houses (4)', 3327883: 'wide c4a67c Williamsburg Houses (5)', 3327884: 'wide c4a67c Williamsburg Houses (6)', 3327887: 'wide c4a67c Williamsburg Houses (7)',
    3327888: 'wide c4a67c Williamsburg Houses (8)', 3327889: 'wide c4a67c Williamsburg Houses (9)', 3338398: 'wide c4a67c Williamsburg Houses (10)', 3338402: 'wide c4a67c Williamsburg Houses (11)',
    3344259: 'wide c4a67c Williamsburg Houses (12)', 3344926: 'wide c4a67c Williamsburg Houses (13)', 3344948: 'wide c4a67c Williamsburg Houses (14)', 3344971: 'wide c4a67c Williamsburg Houses (15)',
    3344974: 'wide c4a67c Williamsburg Houses (16)', 3344982: 'wide c4a67c Williamsburg Houses (17)', 3344992: 'wide c4a67c Williamsburg Houses (18)', 3344998: 'wide c4a67c Williamsburg Houses (19)',
    3345008: 'wide c4a67c Williamsburg Houses (20)', 3020760: 'power 9c5a45 Powerhouse Arts (322 Third Avenue)', 3336215: 'school bfa783 Erasmus Hall High School (911 Flatbush Avenue)',
    3024467: 'court a77f5c Montauk Club (25 Eighth Avenue)', 3381924: 'church 8b8578 Flatbush Reformed Church (890 Flatbush Avenue)', 3217044: 'church dedbd0 Flatlands Reformed Church (3931 Kings Highway)',
    3063566: 'court b8ab92 Kings County Savings Bank (135 Broadway)', 3251753: 'court d5ccb8 Dime Savings Bank of Williamsburgh (209 Havemeyer Street)', 3395903: 'court d0c7b4 Green-Wood Cemetery Chapel',
    3324462: 'flat b08a5f Imperial Apartments (1198 Pacific Street)', 3324461: 'flat b08a5f Imperial Apartments, west wing', 3055110: 'court 96543f Pratt Institute Library',
    3003212: "office 914f3d St. Peter's Hospital (274 Henry Street)",
    # towers further out, and the older apartment houses of the Heights
    3328133: 'nycha 9a6450 393 Powell Street', 3035751: 'nycha 9b6751 Kingsborough Houses, 1733 Bergen Street', 3042881: 'nycha a06a54 95 Marcus Garvey Boulevard', 3326948: 'nycha 96614d 112 Christopher Avenue (1)',
    3326947: 'nycha 96614d 112 Christopher Avenue (2)', 3326949: 'nycha 96614d 112 Christopher Avenue (3)', 3327013: 'nycha 96614d 163 Christopher Avenue (1)', 3327014: 'nycha 96614d 163 Christopher Avenue (2)',
    3327015: 'nycha 96614d 163 Christopher Avenue (3)', 3084013: 'nycha 96614d 365 Sackman Street', 3333397: 'nycha 9c6850 28 Belmont Avenue (1)', 3333398: 'nycha 9c6850 28 Belmont Avenue (2)',
    3348344: 'nycha 9c6850 28 Belmont Avenue (3)', 3055374: 'wide b8a58c 21 St James Place', 3055375: 'wide b8a58c 309 Lafayette Avenue', 3055377: 'wide b8a58c 333 Lafayette Avenue',
    3054410: 'frame b89a80 Tower at Myrtle and Washington Avenues', 3054897: 'wide 8f5f4c Willoughby Walk (215 Willoughby Avenue)', 3054896: 'wide 8f5f4c Willoughby Walk (195 Willoughby Avenue)',
    3054892: 'wide 8f5f4c Willoughby Walk (185 Hall Street)', 3324661: 'slab a8876c 214 Thomas S. Boyland Street (1)', 3324663: 'slab a8876c 214 Thomas S. Boyland Street (2)', 3343250: 'slab 8a5d4a Linden Plaza (1)',
    3343253: 'slab 8a5d4a Linden Plaza (2)', 3343256: 'slab 8a5d4a Linden Plaza (3)', 3343259: 'slab 8a5d4a Linden Plaza (4)', 3095889: 'slab 8a5d4a Linden Plaza (5)', 3103615: 'bands b9a284 Brookdale Hospital (1275 Linden Boulevard)',
    3071469: 'nycha a87860 84 Humboldt Street', 3206459: 'wide b89f80 1655 Flatbush Avenue', 3106612: 'nycha a06a54 710 East New York Avenue', 3082700: 'nycha a06a54 7 Hegeman Avenue', 3326602: 'wide b29376 1371 Linden Boulevard (1)',
    3326603: 'wide b29376 1371 Linden Boulevard (2)', 3326604: 'wide b29376 1407 Linden Boulevard (1)', 3342488: 'wide b29376 1407 Linden Boulevard (2)', 3074262: 'office a98468 Wyckoff Heights Medical Center Hospital',
    3251969: 'slab a27b62 1380 East New York Avenue (1)', 3333363: 'slab a27b62 1380 East New York Avenue (2)', 3121396: 'wide b79c80 1169 Ocean Avenue', 3206621: 'wide c0a888 1401 Ocean Avenue',
    3126839: 'wide b59b7e 455 Ocean Parkway', 3124349: 'wide b8a284 135 Ocean Parkway', 3126159: 'wide a5745c 370 Ocean Parkway', 3324970: 'nycha 9c6850 159 Marcus Garvey Boulevard',
    3322532: 'balc b08c70 Shore Towers (9000 Shore Road, 1)', 3322534: 'balc b08c70 Shore Towers (9000 Shore Road, 2)', 3114604: 'wide b69a7c Patio Gardens (590 Flatbush Avenue)', 3000250: 'frame 9aa0a2 156 Tillary Street',
    3000479: 'frame 9aa0a2 291 Livingston Street', 3327710: 'office a08670 Kings County Hospital (451 Clarkson Avenue, 1)', 3327712: 'office a08670 Kings County Hospital (451 Clarkson Avenue, 2)',
    3327713: 'office a08670 Kings County Hospital (451 Clarkson Avenue, 3)', 3327558: 'office a5806a Kingsbrook Hospital (585 Schenectady Avenue)', 3048072: 'office b0886c 480 Albany Avenue',
    3329626: 'mill a5705a 475 Marcy Avenue (1)', 3338520: 'mill a5705a 475 Marcy Avenue (2)', 3001882: 'flat 9a5c48 161 Henry Street', 3001909: 'flat b08c6c 25 Monroe Place', 3002033: 'grand 8e5a48 The Arlington (62 Montague Street)',
    3001968: 'flat 96543f The Montague (103 Montague Street)', 3001940: 'flat a9775c 200 Hicks Street', 3001510: 'flat c7b294 160 Columbia Heights', 3002201: 'flat a5745c 68 Remsen Street', 3001725: 'flat a56a52 41 Clark Street',
    3001883: 'flat a56f58 153 Henry Street', 3000163: 'loft c9c0ae 81 Prospect Street', 3335874: 'frame a5694f 65 Washington Street', 3332462: 'mill c9c2b3 325 Gold Street', 3000286: 'office c7b392 397 Bridge Street',
    3006392: 'frame c0a98c 110 Fourth Avenue', 3006476: 'frame b08a6e 126 Fourth Avenue', 3397206: 'frame b9b0a2 438 Fourth Avenue', 3021814: 'frame b9b0a2 426 Fourth Avenue', 3321769: 'slab b38c70 2914 West 31st Street (2)',
    3321770: 'slab b38c70 2914 West 31st Street (3)', 3322051: 'nycha a06a52 3021 West 25th Street (2)', 3322052: 'nycha a06a52 3021 West 25th Street (3)', 3336071: 'nycha 9c5d49 229 Hoyt Street (3)',
    3321978: 'wide 7d4a3b 475 Carlton Avenue (3)', 3321975: 'slab b27f60 173 South Elliott Place (2)', 3321615: 'slab 9e7259 3202 Neptune Avenue (2)', 3033791: 'bands b5876a Medgar Evers College (115 Crown Street)',
    3000249: 'frame 9aa0a2 125 Flatbush Avenue Extension', 3063291: 'frame b59a7c 185 South 4th Street', 3063406: 'frame 8f8b84 367 Wythe Avenue', 3059903: 'wide a08268 55 Ross Street',
    # large low storehouses and stores by the water
    3336715: 'few b8a27c 568 Hamilton Avenue', 3337075: 'few c9c2b2 Costco (976 Third Avenue)', 3194998: 'school a89a86 John Dewey High School (50 Avenue X)',
    3196378: 'school c0b8a8 William E. Grady High School (25 Brighton 4th Road)', 3009123: 'mill b5a486 80 21st Street', 3013459: 'mill 96704f 5112 Second Avenue', 3258482: 'few 9a5f4c 4564 Second Avenue',
    3337139: 'mill b9b0a0 Bush Terminal, 4201 First Avenue', 3014133: 'mill b09c7c 5301 First Avenue', 3008886: 'few b09c7c 744 Clinton Street', 3008887: 'few b8a98c 784 Henry Street',
    3397192: 'few 8f5a46 Whole Foods Market (214 Third Street)', 3013145: 'few b8a98c 129 51st Street', 3009633: 'few 9a5f4c 112 26th Street', 3350246: 'few 9a5f4c 4902 Second Avenue', 3014853: 'mill 9a8d7c 5706 First Avenue',
    3000080: 'few b09c80 11 Front Street', 3345583: 'few 9a5f4c 4802 Second Avenue', 3063635: 'few 9a5f4c 390 Kent Avenue', 3323423: 'few a08a70 4422 Second Avenue', 3339489: 'few 9a5f4c 142 44th Street',
    3320131: 'few b09c7c 149 47th Street', 3021556: 'few a89a86 415 Third Avenue', 3320135: 'few 9a5f4c 4473 First Avenue', 3338794: 'mill 9c7f62 235 Park Avenue', 3337111: 'mill 9a5f4c 3913 Second Avenue',
    3350248: 'few 9a8d7c 102 49th Street', 3189655: 'court dcd6c8 Childs Restaurant building (3052 West 21st Street)', 3008840: 'few a0664f 61 Otsego Street',
}
KINDS |= {
    'stores': dict(look=dict(bay=4.6, x=(.3, .7), y=(.3, .74), glass='34393b', deep=.4), floor=4.4),   # warehouses by the water, small openings in thick walls
    'slots': dict(look=dict(bay=1.7, x=(.3, .72), y=(.16, .82), every=3, thick=.34, deep=.5), floor=4.3),   # Cass Gilbert's white warehouse: narrow windows in threes
    'shed': dict(look=dict(bay=7., x=(.08, .92), y=(.72, .9), glass='5a666b', deep=.1), floor=11.),
    'power': dict(look=dict(bay=7., x=(.24, .76), y=(.12, .8), glass='3a4145', deep=.6), floor=16.),
    'lab': dict(look=dict(bay=5., x=(.14, .86), y=(.14, .86), glass='46545a', deep=.35), floor=7.), 'silo': dict(look=dict(kind='solid'), floor=9.), 'blue': dict(look=dict(kind='solid'), floor=9.),
}
SETBACK = {3002008: '33465a', 3392981: '5d7485', 3002557: '3f5258', 3002095: '2f3b44', 3058594: '26303a', 3394335: '9fb2b0', 3397391: '5f7d92', 3391875: '44586a', 3391337: '3f5262'}   # glass of a colour of its own

SPIRE = {3337157: 'd5cfc0', 3381924: 'dddacf', 3217044: 'dddacf', 3062271: '8a5442', 3003275: '7fa08c', 3067574: '7d9d8b', 3061568: '6f9a86', 3020373: 'c2b9a6', 3019017: '93705a', 3335929: '7a5c4a', 3002006: '8a5a48', 3002242: '7fa891', 3024990: 'c9bfa9'}   # steep slopes: copper gone green, stone; slate if it is not here

STEEPLES = {3065138: .3, 3071205: .35, 3006938: .4, 3067574: .4, 3003275: .35, 3020373: .3, 3020355: .5, 3019490: .3, 3004886: .4, 3002531: .3, 3330121: .85, 3057525: .75, 3027661: .7, 3029253: .7, 3019017: .85, 3336751: .8, 3335288: .5, 3330102: .6, 3064840: .4, 3251084: .85, 3062271: .85, 3001185: .5, 3381924: .45, 3217044: .5, 3053328: .85, 3337157: .7, 3335976: .6}   # where the spire starts, from the roof (0) to its tip (1), by eye
LEVEL = {3030380, 3336006, 3024990, 3059187, 3002546, 3061568}   # halls without a pitched roof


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


def river(p, turn, low, high): i = np.lexsort((p[:, 1], p[:, 0])); d = p[i[-1], :2] - p[i[0], :2]; n = np.array([d[1], -d[0]]); n = n if n @ p[:, :2].mean(0) > 0 else -n; return low < (np.degrees(np.arctan2(n[1], n[0])) + turn) % 360 < high


def cornice(b, faces, z, out, high, look):
    """A ledge along the street fronts that end at the main roof."""
    for k, p in faces:
        if k != 1 or abs(p[:, 2].max() - z) > 1.2 or np.ptp(p[:, 2]) < 6: continue
        i = np.lexsort((p[:, 1], p[:, 0])); a, c = p[i[0], :2], p[i[-1], :2]; L = np.hypot(*(c - a))
        if L < 6 or np.abs((p[:, :2] - a) @ np.array([a[1] - c[1], c[0] - a[0]]) / L).max() > .3: continue
        d = (c - a) / L; n = np.array([d[1], -d[0]]); n = n if n @ (a + c) > 0 else -n; top = p[:, 2].max(); a, c = a - d * out * .5, c + d * out * .5; o = n * out
        b.face([(*(a + o), top - high), (*(c + o), top - high), (*(c + o), top + .1), (*(a + o), top + .1)], look); b.face([(*a, top + .1), (*(a + o), top + .1), (*(c + o), top + .1), (*c, top + .1)], look); b.face([(*a, top - high), (*(a + o), top - high), (*(c + o), top - high), (*c, top - high)], look)


def under(p, n, c):
    """The part of a face where n . x is at most c, or None."""
    d = p @ n - c; out = []
    for a, b, da, db in zip(p, np.roll(p, -1, 0), d, np.roll(d, -1)):
        if da <= 0: out.append(a)
        if da * db < 0: out.append(a + (b - a) * da / (da - db))
    return np.array(out) if len(out) > 2 else None


def flat_parts(faces, low, high):
    """The level roofs between two heights, joined where they touch: [(height, outline)]."""
    l = [p for k, p in faces if k == 0 and low < p[:, 2].mean() < high and np.ptp(p[:, 2]) < .3]
    return [(max(p[:, 2].max() for p in l if shapely.Polygon(p[:, :2]).buffer(0).distance(q) < .1), q) for q in shapely.get_parts(shapely.union_all([shapely.buffer(shapely.make_valid(shapely.Polygon(p[:, :2])), .05, join_style='mitre') for p in l])) if q.geom_type == 'Polygon'] if l else []


def beside(p, q, reach=.6): return q.distance(shapely.Point(*p[:, :2].mean(0))) < reach and q.exterior.distance(shapely.Point(*p[:, :2].mean(0))) < reach


def pointed(faces, main, start):
    """Steeples: the city's model draws a tower up to the tip of its spire. From `start` on, a share of the way from the roof to the tip, a spire stands there instead."""
    for top, q in flat_parts(faces, main + 5, 99):
        if q.area > 160: continue
        z = main + (top - main) * start; out = []
        for k, p in faces:
            if k == 0 and abs(p[:, 2].mean() - top) < .6 and q.distance(shapely.Point(*p[:, :2].mean(0))) < .3: continue
            if k != 0 and abs(p[:, 2].max() - top) < .6 and beside(p, q): p = under(p, np.array([0, 0, 1.]), z)
            if p is not None: out.append((k, p))
        ring = np.array(shapely.simplify(q, .6).exterior.coords)[:-1]; m = np.array(q.centroid.coords[0]); faces = out + [(6, np.array([(*a, z), (*b, z), (*m, top)])) for a, b in zip(ring, np.roll(ring, -1, 0))]
    return faces


def gabled(faces, main, steep=.95):
    """A pitched roof in the place of the level one that the city's model gives a nave: its ridge is at the measured height, how steep it is a guess."""
    parts = [q for _, q in flat_parts(faces, main - 1.5, main + 1.5)]
    if not parts: return faces
    q = max(parts, key=shapely.area); r = np.array(shapely.minimum_rotated_rectangle(q).exterior.coords)[:4]; a, b = r[1] - r[0], r[2] - r[1]; v = min(a, b, key=lambda w: np.hypot(*w)); H = np.hypot(*v) / 2; v = v / (2 * H); m = r.mean(0); steep = min(steep, .5 * main / H); out = []
    planes = [(np.array([*(v * w * steep), 1.]), main + steep * w * float(v @ m)) for w in (1, -1)]
    for k, p in faces:
        z = p[:, 2]; near = q.distance(shapely.Point(*p[:, :2].mean(0))) < .8
        if near and k == 0 and abs(z.mean() - main) < 1.5: continue
        if near and k and abs(z.max() - main) < 1.6:
            for n, c in planes: p = p if p is None else under(p, n, c)
        elif near and k in (1, 2, 3, 5) and z.max() > main + 1.6 and abs(z.min() - main) < 1.6: p = np.c_[p[:, :2], np.where(z < z.min() + .5, .45 * main, z)]   # a tower's wall behind the roof goes further down now
        if p is not None: out.append((k, p))
    u = np.array([-v[1], v[0]]) * 200
    for w in (1, -1):
        half = shapely.Polygon([m - u, m + u, m + u + v * w * 200, m - u + v * w * 200])
        for t in shapely.get_parts(shapely.constrained_delaunay_triangles(shapely.make_valid(shapely.intersection(q, half)))): c = np.array(t.exterior.coords)[:3]; out.append((4, np.c_[c, main - steep * np.abs((c - m) @ v)]))
    return out


def built(bin_, x, y, turn, main, storeys, faces):
    kind, colour, name = TABLE[bin_].split(' ', 2); K = KINDS[kind]; f = main / storeys if storeys else 0; f = f if .72 * K['floor'] < f < 1.45 * K['floor'] else main / max(1, round(main / K['floor'])); f = K['floor'] if kind in FIXED else round(f / .3) * .3
    look = dict(K['look']); glass = SETBACK.get(bin_, look.pop('glass', '343b40')); look.pop('glass', None); front = wall(colour, glass, floor=f, **look) if look.get('kind') != 'solid' else wall(colour, kind='solid'); solid = wall(colour, kind='solid'); b = Building(name, x, y, turn); b.thrifty = True; own = BACKS[bin_ % 3]
    back = wall(own, glass, floor=f, **look) if K.get('back') else front; lot = wall(own if K.get('back') else min(PLAIN, key=lambda c: np.abs(np.subtract(kit.rgb(true(c)), kit.rgb(true(colour)))).sum()), bay=6., floor=3. if f < 3.6 else 4.2, x=(.42, .58), y=(.32, .72), deep=.2) if kind not in ('silo', 'blue', 'shed', 'glass') else front; tiers, cuts = {}, []
    if 'base' in K and main > 7 * f: n, c, w = K['base']; cuts.append(n * f); tiers['base'] = n * f, wall(c or colour, floor=3.2 if f < 3.6 else 4.2, **w)
    if 'top' in K and main > 9 * f: n, c, w = K['top']; cuts.append(main - n * f); tiers['top'] = main - n * f, wall(c or colour, floor=f, **w)
    if kind == 'church' and bin_ not in LEVEL: faces = gabled(faces, main)
    if bin_ in STEEPLES: faces = pointed(faces, main, STEEPLES[bin_])
    whole = faces
    if bin_ == 3061568: faces = [(k, p) for k, p in faces if p[:, 2].max() < main + 1.5]
    for k, p in faces:
        if k in (0, 4): b.face(p, None); continue
        if k == 5: b.face(p, solid); continue
        if k == 6: b.face(p, wall(SPIRE.get(bin_, '5f6266'), kind='solid') if bin_ in SPIRE or kind == 'church' else None); continue
        s = {1: front, 2: back, 3: lot}[k]; s = s if bin_ not in RIVER or not river(p, turn, *RIVER[bin_]) else wall('a9bcc4', '7f99a6', bay=1.8, floor=f, x=(.05, .95), y=(.08, .96), gloss=.95, shine=.4); z0, z1 = p[:, 2].min(), p[:, 2].max(); parts = [p]
        if k == 1:
            for z in cuts: parts = [q for r in parts for q in (kit.sliced(r, z) if r[:, 2].min() < z - .3 and r[:, 2].max() > z + .3 else [r])]
        for q in parts: z = q[:, 2].mean(); b.face(q, tiers['base'][1] if k == 1 and 'base' in tiers and z < tiers['base'][0] else tiers['top'][1] if k == 1 and 'top' in tiers and tiers['top'][0] < z <= main + 1 else s)
    if 'cap' in K: cornice(b, faces, main, *K['cap'], wall(K['base'][1] if 'base' in K else colour, kind='solid'))
    if bin_ in MORE: MORE[bin_](b, whole, main)
    return b


def onion(b, x, y, z, r, high, look, sides=10):
    b.loft([(z + high * t, circle(x, y, max(r * w, .05), sides)) for t, w in ((0, .72), (.14, .98), (.32, 1.05), (.5, .84), (.66, .46), (.8, .18), (1, .02))], look)


def russian(b, faces, main):
    """Five onion domes: the drum and its height are the city's, the small towers at the corners and how the domes swell are by eye."""
    top, drum = max(flat_parts(faces, main + 5, 99), key=lambda q: q[1].area); x, y = drum.centroid.coords[0]; body, copper = wall('c9b183', bay=2.4, floor=8., x=(.3, .7), y=(.15, .85), deep=.4), wall('6f9a86', kind='solid'); r = np.sqrt(drum.area / np.pi)
    b.prism(circle(x, y, r, 8, 22.5), main - .5, main + 6, body, False); onion(b, x, y, main + 6, r, top - main - 6, copper, 12); q = max(flat_parts(faces, main - 1.5, main + 1.5), key=lambda v: v[1].area)[1]; x0, y0, x1, y1 = q.bounds
    for u in (x0 + 2.4, x1 - 2.4):
        for v in (y0 + 2.4, y1 - 2.4): b.prism(circle(u, v, 2.1, 8, 22.5), main - 2, main + 3.4, body, False); onion(b, u, v, main + 3.4, 2.1, 5.4, copper, 8)


def cupolas(b, faces, main):
    """Temple Bar's three copper cupolas, on the tower houses that the city's model has."""
    for z, q in sorted(flat_parts(faces, main + 4, 99), key=lambda v: -v[1].area)[:3]: x, y = q.centroid.coords[0]; r = min(np.sqrt(q.area) * .4, 5.); copper = wall('7fa891', kind='solid'); b.loft([(z + r * h, circle(x, y, max(r * w, .1), 8, 22.5)) for h, w in ((0, 1), (.45, .93), (.8, .7), (1., .4), (1.05, .28), (1.5, .26), (1.75, .02))], copper)


def sign(b, faces, main):
    """The yellow fields that carry the name, one on each of the two longest street fronts."""
    yellow = wall('f2c81e', kind='solid')
    for p in sorted((p for k, p in faces if k == 1 and np.ptp(p[:, 2]) > 8), key=lambda p: -np.hypot(*np.ptp(p[:, :2], 0)))[:2]:
        i = np.lexsort((p[:, 1], p[:, 0])); a, c = p[i[0], :2], p[i[-1], :2]; d = (c - a) / np.hypot(*(c - a)); n = np.array([d[1], -d[0]]); m = (a + c) / 2; n = n if n @ m > 0 else -n; m = m + n * .4; b.wall(m - d * 11, m + d * 11, p[:, 2].max() - 7.5, p[:, 2].max() - 1.5, yellow)


MORE = {3061568: russian, 3002242: cupolas, 3336703: sign}
RIVER = {3000002: (60, 120)}   # 10 Jay Street: its side towards the river, cut open for the sugar works next to it, was closed with folded glass in 2019; which way it looks, in degrees from east


def buildings():
    return [built(*r) for r in held() if r[0] in TABLE]
