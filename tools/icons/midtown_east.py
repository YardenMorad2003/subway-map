"""Midtown east of Fifth Avenue, 22nd to 59th Street: Murray Hill, Turtle Bay, the United Nations, Sutton Place.

Shapes are the city's or, for new towers, the ones volunteers drew for OpenStreetMap; the curves and crowns that are missing there were added by hand from published descriptions.
Colours and the rhythm of windows are by eye and from descriptions, never surveyed. What is no more than a guess says so.
"""
import numpy as np

from kit import Building, bevelled, circle, modelled, plain, rect, style
from parts import parted

AREA, SEEN = 'midtown-east', {}
BRICK = dict(bay=2.5, floor=3.05, x=(.3, .7), y=(.27, .8), gloss=.5, vary=.7, deep=.2)   # old apartment houses and hotels
STONE = dict(bay=2.3, floor=3.6, x=(.28, .72), y=(.25, .82), gloss=.6, vary=.6, deep=.3)   # offices of the twenties
HOMES = dict(bay=3.2, floor=2.9, x=(.16, .84), y=(.26, .86), gloss=.6, vary=.8, deep=.2)   # towers with wide windows
GLASS = dict(bay=1.5, floor=3.9, x=(.04, .96), y=(.24, .98), shine=.35, gloss=1., vary=.25)
DARK = dict(bay=1.5, floor=3.85, x=(.1, .9), y=(.3, .98), shine=.15, gloss=.85, vary=.35)
LINES = dict(kind='bands', bay=1.5, floor=3.9, x=(.05, .95), y=(.42, .96), gloss=.8, vary=.4)


def wall(name, colour, glass='2c3034', sill=None, *more, **own):
    """A style, or the one that looks the same already."""
    k = {}
    for m in more: k.update(m)
    k.update(own); key = (colour, glass, sill, *sorted(k.items()))
    if key not in SEEN: SEEN[key] = style('east ' + name, colour, glass, sill, **k)
    return SEEN[key]


def solid(name, colour, **own): return wall(name, colour, '2c3034', None, kind='solid', **own)


def tower(name, bin_, main, foot=None, top=None, crown=None, roof=None, cuts=()):
    """The city's shape with `main` walls, others below foot = (height, style) and above top = (height, style), and `crown` on slopes."""
    tiers = ([foot] if foot else []) + ([(top[0], main), (999, top[1])] if top else [(999, main)]); return modelled(name, bin_, plain(*tiers, slope=crown, roof=roof), cuts=[*([foot[0]] if foot else []), *([top[0]] if top else []), *cuts])


def offices():
    """Glass, steel and stone after 1945."""
    w = wall; white = w('280 park', 'dad6cc', '2a3036', None, bay=1.75, floor=3.7, x=(.2, .8), y=(.22, .86), gloss=.7, vary=.4, deep=.55); granite = w('450 lex', 'b8a89b', '46555c', '9f9187', bay=1.6, floor=3.9, x=(.18, .82), y=(.26, .92), gloss=.85, vary=.4, deep=.2)
    return [
        tower('919 Third Avenue', 1038577, w('919 third', '232427', '2b3137', '1f2022', DARK, bay=1.45)),
        tower('One Dag Hammarskjold Plaza', 1037988, w('dag', '55493d', '2b2a29', '463c33', DARK, x=(.2, .85))),
        tower('Tower 49', 1035434, w('tower 49', '66877f', '4b7069', '5a7a72', GLASS)),
        tower('600 Third Avenue', 1019483, w('600 third', '5b5b5e', '2b3035', '4b4b4e', DARK, x=(.16, .86))),
        tower('520 Madison Avenue', 1035727, w('520 madison', '84605a', '2c3034', None, bay=1.55, floor=3.85, x=(.2, .8), y=(.26, .84), shine=.12, gloss=.8, vary=.4, deep=.15)),
        tower('41 Madison Avenue', 1016749, w('41 madison', '2e2b29', '33393e', '292725', DARK, x=(.05, .95))),
        tower('450 Lexington Avenue', 1085671, granite, (23, w('450 lex foot', 'd6ccb7', '30363b', None, bay=5.6, floor=17, x=(.26, .74), y=(.16, .86), gloss=.4, deep=.8)), (143, w('450 lex top', 'b8a89b', '7d95a0', None, bay=1.6, floor=5, x=(.1, .9), y=(.1, .95), gloss=.9, night=.35))),
        tower('Swiss Bank Tower', 1082746, w('swiss', 'd9ceb8', '3b434a', 'b3aa97', STONE, floor=3.9, bay=2.9)),
        tower('300 Madison Avenue', 1085972, w('300 madison', '9fb4b9', '547989', '8aa5ad', GLASS, floor=4.1, y=(.2, .98))),
        tower('280 Park Avenue West', 1035440, white), tower('280 Park Avenue', 1035441, white),
        tower('3 Park Avenue', 1087537, w('3 park', '8c5c49', '2a2a2b', '70493b', bay=1.7, floor=3.75, x=(.32, .8), y=(.24, .94), gloss=.7, vary=.4, deep=.5), top=(153, w('3 park top', '8c5c49', '5b5049', None, bay=1.7, floor=16, x=(.3, .7), y=(.06, .92), gloss=.2, deep=.5, night=.6))),
        tower('800 Third Avenue', 1036446, w('800 third', '4a4a4b', '2c3135', '3d3d3f', DARK)),
        tower('605 Third Avenue', 1082153, w('605 third', '3a3e42', '23292e', '30343a', DARK, x=(.08, .92), y=(.34, .97))),
        tower('330 Madison Avenue', 1035348, w('330 madison', '8da5b0', '52707f', '7f98a4', GLASS)),
        tower('399 Park Avenue', 1071457, w('399 park', '9da19b', '4a5f60', '7f8b86', GLASS, x=(.07, .93), y=(.36, .98), shine=.25)),
        tower('633 Third Avenue', 1037174, w('633 third', '8b7e6f', '3a3b3a', '7b6f62', GLASS, x=(.12, .88), y=(.4, .97), shine=.25, gloss=.85)),
        tower('Architects & Designers Building', 1036915, w('a&d', '968d7b', '33383b', None, bay=1.6, floor=3.7, x=(.24, .8), y=(.26, .84), gloss=.7, vary=.4, deep=.3)),
        tower('Two Grand Central Tower', 1036176, w('2 gct', '676461', '3f474d', '5c5a57', GLASS, y=(.34, .98), shine=.4)),
        tower('437 Madison Avenue', 1035455, w('437 madison', 'b0a994', '2f3335', '8a8473', bay=1.55, floor=3.8, x=(.26, .8), y=(.27, .96), gloss=.75, vary=.4, deep=.4)),
        tower('10 East 53rd Street', 1035709, w('10e53', '1b1d20', '252b30', '191b1d', DARK, x=(.04, .96), shine=.35)),
        tower('90 Park Avenue', 1017595, w('90 park', '8f9998', '4a5b61', '7a8683', GLASS, x=(.08, .92), y=(.36, .97), shine=.3)),
        tower('900 Third Avenue', 1081162, w('900 third', 'bcc0c1', '4d5c64', None, LINES, shine=.3, gloss=.95)),
        tower('540 Madison Avenue', 1035759, w('540 madison', '4b3e32', '3b332b', '43382d', DARK, shine=.3)),
        tower('100 Park Avenue', 1035319, w('100 park', 'cbc7bd', '4d5b63', None, LINES, floor=3.6, y=(.4, .9), gloss=.7)),
        tower('777 Third Avenue', 1038000, w('777 third', 'a7aeb0', '404c53', '8e9698', GLASS, x=(.1, .9), y=(.34, .97), shine=.25)),
        tower('320 Park Avenue', 1035464, w('320 park', 'cbc3b3', '4b6b69', '718885', bay=1.6, floor=3.8, x=(.14, .86), y=(.2, .96), gloss=.9, vary=.3), top=(127, w('320 park top', '7f9d95', '6d8f88', None, bay=1.6, floor=3, x=(.06, .94), y=(.08, .92), shine=.3, gloss=.9, night=.5))),
        tower('535 Madison Avenue', 1035747, w('535 madison', '87918f', '4d625f', None, LINES, y=(.36, .97), shine=.25, gloss=.95)),
        tower('767 Third Avenue', 1037996, w('767 third', '6f4c42', '2c2b2b', None, LINES, y=(.4, .94))),
        tower('510 Madison Avenue', 1088582, w('510 madison', '82949d', '4e6673', '6f838e', GLASS, floor=4.)),
        tower('909 Third Avenue', 1038570, w('909 third', 'e3dfd5', '20262b', None, bay=2.45, floor=3.9, x=(.17, .83), y=(.17, .83), gloss=.7, vary=.3, deep=1.1), (31, w('909 third foot', 'd8d4ca', '2a2f33', None, bay=9.8, floor=10.3, x=(.12, .88), y=(.62, .9), gloss=.5, deep=1.))),
        tower('450 Park Avenue', 1035780, w('450 park', '242427', '2b3036', '1f1f21', DARK, x=(.12, .92), shine=.3)),
        tower('641 Lexington Avenue', 1036482, w('641 lex', 'd4cfc3', '39424a', None, LINES, y=(.42, .88), floor=3.6, gloss=.7)),
        tower('860 & 866 United Nations Plaza', 1040072, w('860 un', '7c8888', '3a474d', '465154', GLASS, bay=1.85, floor=3.2, y=(.18, .98), shine=.25)),
        tower('499 Park Avenue', 1037164, w('499 park', '2a2d31', '2f363c', '26292d', GLASS, y=(.3, .98), shine=.5)),
        tower('805 Third Avenue (Crystal Pavilion)', 1038243, w('805 third', '6d7478', '3d4852', '5d6468', GLASS, shine=.45)),
        tower('685 Third Avenue', 1037555, w('685 third', '8fa5ae', '56717e', '7d949e', GLASS)),
        tower('717 Fifth Avenue (Corning Glass Building)', 1035776, w('corning', '6f8d84', '48716a', '5d7f77', GLASS, y=(.3, .98), shine=.45)),
        tower('Heron Tower', 1035753, w('heron', '9c9892', '39434a', '827e79', STONE, bay=2.4, floor=3.8, every=3, thick=.2), (26, w('heron foot', '7e7a75', '2f363b', None, bay=4.8, floor=8, x=(.16, .84), y=(.1, .9), gloss=.6, deep=.5))),
        tower('871 United Nations Plaza (German House)', 1038921, w('german house', 'b3a99c', '6a8794', 'a0978b', bay=1.7, floor=3.8, x=(.14, .86), y=(.2, .94), gloss=.95, vary=.3, shine=.1)),
        tower('Grand Hyatt New York', 1035383, w('hyatt', '5d6d76', '5f727d', '54646d', GLASS, floor=3., y=(.08, .99), shine=.95, gloss=1., vary=.1)),
        tower('Colgate-Palmolive Building', 1081146, w('colgate', '919d97', '465c59', '6f807a', GLASS, y=(.4, .97), shine=.25)),
        tower('99 Park Avenue', 1019460, w('99 park', '8f9797', '3c464b', None, bay=1.75, floor=3.7, x=(.2, .8), y=(.34, .84), shine=.3, gloss=.7, vary=.5)),
        tower('505 Fifth Avenue', 1035344, w('505 fifth', 'a3b7be', '5f7b89', '8fa6af', GLASS, floor=4.1)),
        tower('489 Fifth Avenue', 1076266, w('489 fifth', '302b28', '2f3336', '2a2623', DARK, shine=.25)),
        tower('461 Fifth Avenue', 1071438, w('461 fifth', 'd0c9bb', '3f4c54', 'bdb6a8', bay=1.6, floor=3.8, x=(.16, .84), y=(.26, .84), gloss=.85, vary=.4, deep=.15)),
        tower('Alexandria Center East Tower', 1091695, w('alexandria', '8fa3ae', '58717f', '7b909c', GLASS, floor=4.3)), tower('Alexandria Center West Tower', 1091697, 'east alexandria'),
        tower('Newman Vertical Campus', 1086514, w('baruch', '976b57', '39434a', None, bay=3., floor=4.2, x=(.18, .82), y=(.3, .8), gloss=.7, vary=.5, deep=.15), crown=solid('baruch roof', 'a9afb3', shine=.35)),
    ]


def old():
    """Brick and stone before 1945."""
    w = wall; tudor = w('tudor', '8a6253', '32363a', None, BRICK, bay=2.35, floor=2.85); base = w('tudor foot', 'cfc2a9', '32363a', None, BRICK, floor=4.2, y=(.2, .78)); crown = w('tudor top', 'b59c84', '32363a', '9c826d', BRICK, floor=3.4, y=(.2, .8), night=.12); slate = solid('slate', '55585a'); lime = w('lime foot', 'd8cdb8', '2e3236', None, STONE, bay=3.2, floor=5., y=(.18, .8))
    french = w('french', '9b6248', '2d2f32', '82533e', STONE, bay=2.2, floor=3.55); sherry = w('sherry', 'bba58b', '2f3337', None, BRICK, bay=2.6, floor=3.2)
    return [
        tower('295 Madison Avenue (Lefcourt Colonial)', 1035321, w('lefcourt', 'a89277', '2b2d30', '88755f', STONE, bay=2.1), crown=solid('lefcourt top', 'cab99e', night=.15)),
        tower('515 Madison Avenue (DuMont Building)', 1035728, w('dumont', 'b3a18a', '2f3336', '988772', STONE, bay=2.2, every=3, thick=.2), (15, lime)),
        tower('444 Madison Avenue (Newsweek Building)', 1035454, w('newsweek', 'b9ac96', '2f3336', '988974', STONE, bay=2., every=3, thick=.18)),
        tower('275 Madison Avenue (Johns-Manville Building)', 1017597, w('manville', 'cfcabe', '2d3135', '55504b', STONE, bay=2.2, x=(.27, .73), y=(.3, .88)), (14, w('black foot', '1f1f21', '2f353a', None, STONE, bay=4.4, floor=7, x=(.16, .84), y=(.06, .9), shine=.35))),
        tower('Daily News Building', 1037546, w('daily news', 'e8e4d9', '2a2d31', '6b4034', bay=1.95, floor=3.65, x=(.27, .73), y=(.32, .9), gloss=.6, vary=.6, deep=.35)),
        tower('Ritz Tower', 1036903, w('ritz', 'bfab91', '2f3337', None, BRICK, bay=2.6, floor=3.3), (30, lime)),
        tower('708 Third Avenue (Daily Commerce Building)', 1036177, w('708 third', 'b8aa94', '2d3034', '867762', STONE, bay=2.)),
        tower('Metropolitan Life North Building', 1088910, w('metlife north', 'dfd7c6', '30353a', 'bdb39f', STONE, bay=2.5, floor=4.05, x=(.3, .7)), (17, w('metlife north foot', 'dfd7c6', '272c30', None, STONE, bay=6.4, floor=17, x=(.28, .72), y=(.1, .82), deep=1.1, night=.2))),
        tower('Shelton Hotel', 1036232, w('shelton', 'ad9b80', '2d3033', None, BRICK, bay=2.3, floor=3.2), (14, lime), crown=solid('shelton roof', '7f695a')),
        tower('Graybar Building', 1035385, w('graybar', 'b0a38c', '2e3235', '978974', STONE), (20, lime)),
        tower('River House', 1040155, w('river house', 'b4a48f', '2e3236', None, BRICK, bay=2.8, floor=3.2), (12, lime)),
        tower('200 Madison Avenue', 1017122, w('200 madison', 'bdae97', '2f3337', None, STONE, bay=2.5), (24, lime)),
        tower('125 Park Avenue (Pershing Square Building)', 1036151, w('125 park', 'a08b72', '2e3134', None, STONE, bay=2.7), (22, lime)),
        tower('Woodstock Tower', 1038656, tudor, (9, base), (88, crown), slate), tower('Windsor Tower', 1038647, tudor, (9, base), (74, crown), slate), tower('Tudor Tower', 1038655, tudor, (9, base), (71, crown), slate), tower('Prospect Tower', 1038660, tudor, (9, base), (69, crown), slate), tower('Hotel Tudor', 1038651, tudor, (9, base), crown=slate),
        tower('Lexington Hotel', 1036219, w('lexington', 'a4886f', '2f3235', None, BRICK), (12, lime), crown=solid('lexington roof', '6f8577')),
        tower('Beekman Tower', 1040076, w('beekman', '92705a', '2c2e31', '7a5946', BRICK, bay=2.1, x=(.32, .68), y=(.22, .86), deep=.4), top=(76, w('beekman top', '9c7f67', '2c2e31', '81634d', bay=2.1, floor=8, x=(.3, .7), y=(.08, .86), gloss=.4, deep=.6, night=.35))),
        tower('110 East 42nd Street (Bowery Savings Bank)', 1083181, w('bowery', 'c6b799', '2e3236', None, STONE, bay=2.9)),
        tower('1 Park Avenue', 1018472, w('1 park', 'd3c6ab', '30353a', None, STONE, bay=2.6)),
        tower('The Benjamin', 1036452, w('benjamin', 'ae987d', '2f3235', None, BRICK), (13, lime)),
        tower('St. Regis', 1035762, w('st regis', 'dad1bc', '30353a', None, STONE, bay=2.7, floor=3.7, x=(.3, .7)), crown=w('st regis roof', '748078', '2f3437', None, bay=3.4, floor=4., x=(.34, .66), y=(.2, .75), gloss=.3)),
        tower('521 Fifth Avenue', 1035355, w('521 fifth', 'b5a48b', '2e3235', '9a8a73', STONE)), tower('535 Fifth Avenue', 1035366, w('535 fifth', 'b9ab94', '2e3235', None, STONE, bay=2.5)),
        tower('745 Fifth Avenue (Squibb Building)', 1036079, w('squibb', 'e0dbcf', '2f3438', 'c0bbb0', STONE, bay=2.2), (11, w('black foot', '1f1f21', '2f353a', None, STONE, bay=4.4, floor=7, x=(.16, .84), y=(.06, .9), shine=.35))),
    ]


def homes():
    """Apartment towers after 1945."""
    w = wall; waterside = w('waterside', '8f6f5c', '32373b', None, HOMES, floor=2.8, x=(.2, .8)); kips = w('kips bay', 'c6baa1', '30363b', None, bay=1.75, floor=2.85, x=(.13, .87), y=(.14, .9), gloss=.7, vary=.9, deep=.7)
    return [
        tower('Sky House', 1087726, w('sky house', '70493e', '3f4a51', None, HOMES, bay=2.9, floor=3.1, x=(.18, .82), y=(.2, .88))),
        tower('100 United Nations Plaza', 1039205, w('100 un', '948a80', '3b454c', '877d74', HOMES, bay=3.4)),
        tower('The Galleria', 1036926, w('galleria', '9b9083', '39393a', '857b70', bay=3.2, floor=3.05, x=(.12, .88), y=(.2, .9), gloss=.8, vary=.5, deep=.35)),
        tower('The Sovereign', 1040637, w('sovereign', 'c0b6a5', '3a4146', None, HOMES)),
        tower('The Excelsior', 1039997, w('excelsior', 'dcd6c8', '3a4248', None, HOMES)),
        tower('Dag Hammarskjold Tower', 1037607, w('dag tower', '805d51', '363b3f', None, HOMES, bay=2.9)),
        tower('Plaza 400', 1040460, w('plaza 400', 'd6cec0', '3a4248', None, HOMES)),
        tower('The Horizon', 1076168, w('horizon', 'ab947f', '39424a', None, HOMES, bay=2.8)),
        tower('10 Waterside Plaza', 1083706, waterside), tower('20 Waterside Plaza', 1083709, waterside), tower('30 Waterside Plaza', 1083710, waterside), tower('40 Waterside Plaza', 1083712, waterside),
        tower('325 Fifth Avenue', 1087309, w('325 fifth', '97a8b0', '58707e', '8597a0', GLASS, floor=3.15, shine=.3)),
        tower('425 Fifth Avenue', 1085975, w('425 fifth', 'e3dcc9', '46555f', 'd2b878', bay=2.7, floor=3.15, x=(.22, .78), y=(.26, .9), gloss=.75, vary=.5, deep=.2)),
        tower('400 Park Avenue South', 1089699, w('400 pas', '94a8b2', '5a7483', '8399a4', GLASS, bay=1.4, floor=3.3, y=(.1, .98), shine=.5)),
        tower('50 United Nations Plaza', 1089803, w('50 un', 'aab6b9', '58737f', None, LINES, floor=3.6, y=(.24, .98), shine=.45, gloss=1.)),
        tower('Kips Bay Towers', 1083120, kips),
    ]


def buildings(): return offices() + old() + homes()
