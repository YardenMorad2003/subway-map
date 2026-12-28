"""Midtown east of Fifth Avenue, 22nd to 59th Street: Murray Hill, Turtle Bay, the United Nations, Sutton Place.

Shapes are the city's or, for new towers, the ones volunteers drew for OpenStreetMap; the curves and crowns that are missing there were added by hand from published descriptions.
Colours and the rhythm of windows are by eye and from descriptions, never surveyed. What is no more than a guess says so.
"""
import numpy as np

import shapely

from kit import NAMES, Building, Model, circle, modelled, plain, rect, sliced, style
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
    """Glass, steel and stone after 1945. Closest to a guess: the colours of 600, 605, 777 and 800 Third Avenue, 330 Madison, 505 Fifth and the Alexandria towers."""
    w = wall; white = w('280 park', 'dad6cc', '2a3036', None, bay=1.75, floor=3.7, x=(.2, .8), y=(.22, .86), gloss=.7, vary=.4, deep=.55); granite = w('450 lex', 'b8a89b', '46555c', '9f9187', bay=1.6, floor=3.9, x=(.18, .82), y=(.26, .92), gloss=.85, vary=.4, deep=.2)
    return [
        tower('919 Third Avenue', 1038577, w('919 third', '232427', '2b3137', '1f2022', DARK, bay=1.45)),
        tower('One Dag Hammarskjold Plaza', 1037988, w('dag', '55493d', '2b2a29', '463c33', DARK, x=(.2, .85))),
        tower('Tower 49', 1035434, w('tower 49', '66877f', '4b7069', '5a7a72', GLASS)),
        tower('600 Third Avenue', 1019483, w('600 third', '5b5b5e', '2b3035', '4b4b4e', DARK, x=(.16, .86))),
        tower('520 Madison Avenue', 1035727, w('520 madison', '84605a', '2c3034', None, bay=1.55, floor=3.85, x=(.2, .8), y=(.26, .84), shine=.12, gloss=.8, vary=.4, deep=.15)),
        tower('41 Madison Avenue', 1016749, w('41 madison', '2e2b29', '33393e', '292725', DARK, x=(.05, .95))),
        tower('450 Lexington Avenue', 1085671, granite, (23, w('450 lex foot', 'd6ccb7', '30363b', None, bay=5.6, floor=17, x=(.26, .74), y=(.16, .86), gloss=.4, deep=.8)), (143, w('450 lex top', 'b8a89b', '7d95a0', None, bay=1.6, floor=5, x=(.1, .9), y=(.1, .95), gloss=.9, night=.16))),
        tower('Swiss Bank Tower', 1082746, w('swiss', 'd9ceb8', '3b434a', 'b3aa97', STONE, floor=3.9, bay=2.9)),
        tower('300 Madison Avenue', 1085972, w('300 madison', '9fb4b9', '547989', '8aa5ad', GLASS, floor=4.1, y=(.2, .98))),
        tower('280 Park Avenue West', 1035440, white), tower('280 Park Avenue', 1035441, white),
        tower('3 Park Avenue', 1087537, w('3 park', '805b4c', '2a2a2b', '66483e', bay=1.7, floor=3.75, x=(.32, .8), y=(.24, .94), gloss=.7, vary=.4, deep=.5), top=(153, w('3 park top', '805b4c', '5b5049', None, bay=1.7, floor=16, x=(.3, .7), y=(.06, .92), gloss=.2, deep=.5, night=.27))),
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
        tower('320 Park Avenue', 1035464, w('320 park', 'cbc3b3', '4b6b69', '718885', bay=1.6, floor=3.8, x=(.14, .86), y=(.2, .96), gloss=.9, vary=.3), top=(127, w('320 park top', '7f9d95', '6d8f88', None, bay=1.6, floor=3, x=(.06, .94), y=(.08, .92), shine=.3, gloss=.9, night=.23))),
        tower('535 Madison Avenue', 1035747, w('535 madison', '87918f', '4d625f', None, LINES, y=(.36, .97), shine=.25, gloss=.95)),
        tower('767 Third Avenue', 1037996, w('767 third', '664b43', '2c2b2b', None, LINES, y=(.4, .94))),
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
        tower('Grand Hyatt New York', 1035383, w('hyatt', '8a969b', '64757e', '78868d', GLASS, floor=3., x=(.05, .95), y=(.1, .96), shine=.6, gloss=1., vary=.12)),
        tower('Colgate-Palmolive Building', 1081146, w('colgate', '919d97', '465c59', '6f807a', GLASS, y=(.4, .97), shine=.25)),
        tower('99 Park Avenue', 1019460, w('99 park', '8f9797', '3c464b', None, bay=1.75, floor=3.7, x=(.2, .8), y=(.34, .84), shine=.3, gloss=.7, vary=.5)),
        tower('505 Fifth Avenue', 1035344, w('505 fifth', 'a3b7be', '5f7b89', '8fa6af', GLASS, floor=4.1)),
        tower('489 Fifth Avenue', 1076266, w('489 fifth', '302b28', '2f3336', '2a2623', DARK, shine=.25)),
        tower('461 Fifth Avenue', 1071438, w('461 fifth', 'd0c9bb', '3f4c54', 'bdb6a8', bay=1.6, floor=3.8, x=(.16, .84), y=(.26, .84), gloss=.85, vary=.4, deep=.15)),
        tower('Alexandria Center East Tower', 1091695, w('alexandria', '8fa3ae', '58717f', '7b909c', GLASS, floor=4.3)), tower('Alexandria Center West Tower', 1091697, 'east alexandria'),
        tower('Newman Vertical Campus', 1086514, w('baruch', '8b695a', '39434a', None, bay=3., floor=4.2, x=(.18, .82), y=(.3, .8), gloss=.7, vary=.5, deep=.15), crown=solid('baruch roof', 'a9afb3', shine=.35)),
    ]


def old():
    """Brick and stone before 1945. Closest to a guess: where the stone foot of each one ends, and the browns of 521 and 535 Fifth, 200 Madison and 125 Park."""
    w = wall; tudor = w('tudor', '7f6055', '32363a', None, BRICK, bay=2.35, floor=2.85); base = w('tudor foot', 'cfc2a9', '32363a', None, BRICK, floor=4.2, y=(.2, .78)); crown = w('tudor top', 'aa9784', '32363a', '927e6e', BRICK, floor=3.4, y=(.2, .8), night=.05); slate = solid('slate', '55585a'); lime = w('lime foot', 'd8cdb8', '2e3236', None, STONE, bay=3.2, floor=5., y=(.18, .8))
    return [
        tower('295 Madison Avenue (Lefcourt Colonial)', 1035321, w('lefcourt', '9e8d78', '2b2d30', '88755f', STONE, bay=2.1), crown=solid('lefcourt top', 'cab99e', night=.07)),
        tower('515 Madison Avenue (DuMont Building)', 1035728, w('dumont', 'b3a18a', '2f3336', '988772', STONE, bay=2.2, every=3, thick=.2), (15, lime)),
        tower('444 Madison Avenue (Newsweek Building)', 1035454, w('newsweek', 'b9ac96', '2f3336', '988974', STONE, bay=2., every=3, thick=.18)),
        tower('275 Madison Avenue (Johns-Manville Building)', 1017597, w('manville', 'cfcabe', '2d3135', '55504b', STONE, bay=2.2, x=(.27, .73), y=(.3, .88)), (14, w('black foot', '1f1f21', '2f353a', None, STONE, bay=4.4, floor=7, x=(.16, .84), y=(.06, .9), shine=.35))),
        tower('Daily News Building', 1037546, w('daily news', 'e8e4d9', '2a2d31', '614037', bay=1.95, floor=3.65, x=(.27, .73), y=(.32, .9), gloss=.6, vary=.6, deep=.35)),
        tower('Ritz Tower', 1036903, w('ritz', 'b4a591', '2f3337', None, BRICK, bay=2.6, floor=3.3), (30, lime)),
        tower('708 Third Avenue (Daily Commerce Building)', 1036177, w('708 third', 'b8aa94', '2d3034', '867762', STONE, bay=2.)),
        tower('Metropolitan Life North Building', 1088910, w('metlife north', 'dfd7c6', '30353a', 'bdb39f', STONE, bay=2.5, floor=4.05, x=(.3, .7)), (17, w('metlife north foot', 'dfd7c6', '272c30', None, STONE, bay=6.4, floor=17, x=(.28, .72), y=(.1, .82), deep=1.1, night=.09))),
        tower('Shelton Hotel', 1036232, w('shelton', 'a39580', '2d3033', None, BRICK, bay=2.3, floor=3.2), (14, lime), crown=solid('shelton roof', '7f695a')),
        tower('Graybar Building', 1035385, w('graybar', 'b0a38c', '2e3235', '978974', STONE), (20, lime)),
        tower('River House', 1040155, w('river house', 'b4a48f', '2e3236', None, BRICK, bay=2.8, floor=3.2), (12, lime)),
        tower('200 Madison Avenue', 1017122, w('200 madison', 'bdae97', '2f3337', None, STONE, bay=2.5), (24, lime)),
        tower('125 Park Avenue (Pershing Square Building)', 1036151, w('125 park', '968673', '2e3134', None, STONE, bay=2.7), (22, lime)),
        tower('Woodstock Tower', 1038656, tudor, (9, base), (88, crown), slate), tower('Windsor Tower', 1038647, tudor, (9, base), (74, crown), slate), tower('Tudor Tower', 1038655, tudor, (9, base), (71, crown), slate), tower('Prospect Tower', 1038660, tudor, (9, base), (69, crown), slate), tower('Hotel Tudor', 1038651, tudor, (9, base), crown=slate),
        tower('Lexington Hotel', 1036219, w('lexington', '998471', '2f3235', None, BRICK), (12, lime), crown=solid('lexington roof', '6f8577')),
        tower('Beekman Tower', 1040076, w('beekman', '876d5c', '2c2e31', '705749', BRICK, bay=2.1, x=(.32, .68), y=(.22, .86), deep=.4), top=(76, w('beekman top', '917b69', '2c2e31', '776050', bay=2.1, floor=8, x=(.3, .7), y=(.08, .86), gloss=.4, deep=.6, night=.16))),
        tower('1 Park Avenue', 1018472, w('1 park', 'd3c6ab', '30353a', None, STONE, bay=2.6)),
        tower('The Benjamin', 1036452, w('benjamin', 'a4937e', '2f3235', None, BRICK), (13, lime)),
        tower('St. Regis', 1035762, w('st regis', 'dad1bc', '30353a', None, STONE, bay=2.7, floor=3.7, x=(.3, .7)), crown=w('st regis roof', '748078', '2f3437', None, bay=3.4, floor=4., x=(.34, .66), y=(.2, .75), gloss=.3)),
        tower('521 Fifth Avenue', 1035355, w('521 fifth', 'b5a48b', '2e3235', '9a8a73', STONE)), tower('535 Fifth Avenue', 1035366, w('535 fifth', 'b9ab94', '2e3235', None, STONE, bay=2.5)),
        tower('745 Fifth Avenue (Squibb Building)', 1036079, w('squibb', 'e0dbcf', '2f3438', 'c0bbb0', STONE, bay=2.2), (11, w('black foot', '1f1f21', '2f353a', None, STONE, bay=4.4, floor=7, x=(.16, .84), y=(.06, .9), shine=.35))),
    ]


def homes():
    """Apartment towers after 1945. The window sizes are a guess for all of them, and the colours for the Galleria, the Sovereign, the Excelsior, Plaza 400 and the Horizon."""
    w = wall; waterside = w('waterside', '856c5e', '32373b', None, HOMES, floor=2.8, x=(.2, .8)); kips = w('kips bay', 'c6baa1', '30363b', None, bay=1.75, floor=2.85, x=(.13, .87), y=(.14, .9), gloss=.7, vary=.9, deep=.7)
    return [
        tower('Sky House', 1087726, w('sky house', '664840', '3f4a51', None, HOMES, bay=2.9, floor=3.1, x=(.18, .82), y=(.2, .88))),
        tower('100 United Nations Plaza', 1039205, w('100 un', '948a80', '3b454c', '877d74', HOMES, bay=3.4)),
        tower('The Galleria', 1036926, w('galleria', '9b9083', '39393a', '857b70', bay=3.2, floor=3.05, x=(.12, .88), y=(.2, .9), gloss=.8, vary=.5, deep=.35)),
        tower('The Sovereign', 1040637, w('sovereign', 'c0b6a5', '3a4146', None, HOMES)),
        tower('The Excelsior', 1039997, w('excelsior', 'dcd6c8', '3a4248', None, HOMES)),
        tower('Dag Hammarskjold Tower', 1037607, w('dag tower', '765b52', '363b3f', None, HOMES, bay=2.9)),
        tower('Plaza 400', 1040460, w('plaza 400', 'd6cec0', '3a4248', None, HOMES)),
        tower('The Horizon', 1076168, w('horizon', 'ab947f', '39424a', None, HOMES, bay=2.8)),
        tower('10 Waterside Plaza', 1083706, waterside), tower('20 Waterside Plaza', 1083709, waterside), tower('30 Waterside Plaza', 1083710, waterside), tower('40 Waterside Plaza', 1083712, waterside),
        tower('325 Fifth Avenue', 1087309, w('325 fifth', '97a8b0', '58707e', '8597a0', GLASS, floor=3.15, shine=.3)),
        tower('425 Fifth Avenue', 1085975, w('425 fifth', 'e3dcc9', '46555f', 'c5b17f', bay=2.7, floor=3.15, x=(.22, .78), y=(.26, .9), gloss=.75, vary=.5, deep=.2)),
        tower('400 Park Avenue South', 1089699, w('400 pas', '94a8b2', '5a7483', '8399a4', GLASS, bay=1.4, floor=3.3, y=(.1, .98), shine=.5)),
        tower('50 United Nations Plaza', 1089803, w('50 un', 'aab6b9', '58737f', None, LINES, floor=3.6, y=(.24, .98), shine=.45, gloss=1.)),
        tower('Kips Bay Towers South', 1083120, kips), tower('Kips Bay Towers North', 1083119, kips),
    ]


# ---------------------------------------------------------------- shapes that need more than the city's model

GRID = -29.24   # own axes: x along the cross streets toward the river, y uptown. The faces of the city's model point inward, so in a look() for modelled() n[0] < 0 is an east wall and n[1] < 0 a north one
def block(x0, x1, y0, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def moved(outline, dx, dy): return [(x + dx, y + dy) for x, y in outline]
def grown(outline, k, x=0., y=0.): return [(x + (a - x) * k, y + (b - y) * k) for a, b in outline]


def trimmed(b, of, band, high, least=2.5):
    """Gives the upright walls in style `of` a strip of another style along their top, `high` metres tall."""
    out = []
    for s, p in b.faces:
        n = np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0); z = p[:, 2]
        if s == NAMES[of] and abs(n[2]) < .05 * np.linalg.norm(n) and np.ptp(z) > 1.8 * high and np.ptp(p[:, 0]) + np.ptp(p[:, 1]) > least and (np.abs(z - z.max()) < .1).sum() > 1: low, up = sliced(p, z.max() - high); out += [(s, low), (NAMES[band], up)]
        else: out.append((s, p))
    b.faces = out; return b


def tiers(name, bin_, steps, look, eps=.45):
    """The city's shape made simpler: for each (low, high) one outline round everything that reaches `high`."""
    faces, _, c = Model.read(bin_); b = Building(name, *c, GRID); flat = [(p[:, 2].mean(), shapely.make_valid(shapely.Polygon((p[:, :2] - c) @ b.R.T))) for p in faces if np.ptp(p[:, 2]) < .3 and p[:, 2].mean() > 3]
    for i, (low, high) in enumerate(steps):
        g = shapely.simplify(shapely.buffer(shapely.buffer(shapely.union_all([q for z, q in flat if z > high - 1]), .3), -.3), eps)
        for q in shapely.get_parts(g):
            if q.geom_type == 'Polygon' and q.area > 30: b.prism(np.array(q.exterior.coords)[:-1], low, high, look if isinstance(look, str) else look[i])
    return b


def park_425():
    """Foster's tower of 2022: three glass blocks, each narrower, on slanted columns, and a core whose three fins stand above the roof. Heights and widths from OpenStreetMap."""
    b = Building('425 Park Avenue', -1775.6, 3379.4, GRID); glass = wall('425 park', '7b8b91', '4b626d', '6d7e85', GLASS, floor=4.1); gap = wall('425 park gap', '39464d', '2f3a41', None, GLASS, floor=5., shine=.3, night=.23); core = solid('425 park core', 'd9dbdb', night=.05); roof = None
    for x0, y, low, high, look in ((-19, 28, 0, 45, glass), (-15.5, 18.5, 45, 55, gap), (-15.5, 23.5, 55, 110, glass), (-11.5, 13.5, 110, 120, gap), (-11.5, 19, 120, 219, glass)): b.prism(block(x0, 7, -y, y), low, high, look, roof)
    for y, low, high in ((26, 0, 45), (21, 45, 110), (17, 110, 219)): b.prism(block(7, 17.6, -y, y), low, high, lambda a: core, roof)
    for y in (-9, 0, 9): b.prism(block(7, 17.6, y - 3.4, y + 3.4), 219, 242, core, roof); b.prism(block(7.4, 17.2, y - 1, y + 1), 242, 262.2, core, roof)
    for y in (-4.5, 4.5): b.prism(block(17.6, 17.9, y - 1.1, y + 1.1), 12, 219, glass, roof)
    for (x0, y0), (x1, y1), low, high in (((-19, 28), (-15.5, 23.5), 45, 55), ((-15.5, 23.5), (-11.5, 19), 110, 120)):   # slanted columns
        n = 6; at = np.linspace(-1, 1, n + 1)
        for i in range(n):
            up = i % 2 == 0; b.beam((x0 + .6, at[i] * (y0 - 1) if up else at[i] * (y1 - .5), low if up else high), (x1 + .3 if up else x0 + .6, at[i + 1] * (y1 - .5) if up else at[i + 1] * (y0 - 1), high if up else low), .7, core) if up else b.beam((x1 + .3, at[i] * (y1 - .5), high), (x0 + .6, at[i + 1] * (y0 - 1), low), .7, core)
        for s in (-1, 1): m = (x0 + 6) / 2 - 2; b.beam((x0 + .8, s * (y0 - .6), low), (m, s * (y1 - .5), high), .7, core); b.beam((m, s * (y1 - .5), high), (5, s * (y0 - .6), low), .7, core)
    return b


def ibm():
    """590 Madison Avenue: five sides of grey-green granite with level bands of glass, the corner at 57th Street cut away over the entrance, and the glass garden with its saw-tooth roof."""
    b = Building('590 Madison Avenue (IBM Building)', -1948.5, 3566.1, GRID); stone = wall('ibm', '5c6767', '26302f', None, LINES, floor=4.15, y=(.46, .84), shine=.12, gloss=.9, vary=.25); plain_ = solid('ibm stone', '5c6767', shine=.1); lobby = wall('ibm lobby', '4e5856', '56676c', None, GLASS, bay=3, floor=6.5, night=.23); green = wall('ibm garden', 'c9cfcd', '7f9896', None, bay=2.2, floor=2.2, x=(.06, .94), y=(.06, .94), shine=.2, gloss=1., vary=.15, night=.16)
    full = [(-20, 16), (15, -19), (29, -19), (28, 31), (-21, 30)]; cut = [(-20, 16), (15, -19), (29, -19), (28.4, 15), (12, 30.7), (-21, 30)]
    b.prism(cut, 0, 13, [stone, stone, stone, lobby, stone, stone], False); b.face([(28, 31, 13), (28.4, 15, 13), (12, 30.7, 13)], plain_); b.prism(full, 13, 177, stone, False); b.prism(full, 177, 184, plain_)
    edge = lambda y: min(15, -4 - y); ys = np.linspace(-30.5, 16, 7)
    for y0, y1 in zip(ys, ys[1:]):
        q = [(-21, y0, 0), (edge(y0), y0, 0), (edge(y1), y1, 0), (-21, y1, 0)]; up = lambda k, z: (*q[k][:2], z)
        b.face([up(0, 14), up(1, 14), up(2, 21), up(3, 21)], green); b.face([up(2, 14), up(3, 14), up(3, 21), up(2, 21)], green); b.face([up(3, 0), up(0, 0), up(0, 14), up(3, 21)], green)
        if y0 < -19: b.face([up(1, 0), up(2, 0), up(2, 21), up(1, 14)], green)
    b.wall((-21, -30.5), (15, -30.5), 0, 14, green); return b


def un_plaza():
    """Roche's two hotels: one skin of blue-green mirror panels, four to a floor, folded at 45 degrees where the towers step back."""
    skin = wall('un plaza', '7c989b', '557f88', None, bay=1.45, floor=.95, x=(.045, .955), y=(.07, .93), shine=.5, gloss=1., vary=.14); dark = wall('un plaza foot', '6d8a8d', '3d565c', None, bay=2.9, floor=4.4, x=(.04, .96), y=(.05, .92), shine=.4, gloss=.95, vary=.3, night=.18)
    a = Building('One United Nations Plaza', -1619, 2280.3, GRID); ring = lambda y, c: [(-26.5, -19), (26.5 - c, -19), (26.5, -19 + c), (26.5, y), (1.4 - y, y), (-8.4, 9.8), (-26.5, 9.8)]
    a.prism([(-26.5, -19), (17.5, -19), (26.5, -10), (26.5, 11.7), (-3.9, 11.7), (-3.9, 19), (-12, 19), (-12, 15), (-26.5, 15)], 0, 7, dark, skin); a.loft([(7, ring(7, 9)), (40, ring(7, 9)), (45.2, ring(7, 4.5)), (49.8, ring(2.4, .01)), (105.8, ring(2.4, .01)), (108.9, ring(-.7, .01)), (154.3, ring(-.7, .01))], skin, None)
    c = Building('Two United Nations Plaza', -1657.4, 2313.6, GRID); ring = lambda x, y: [(x, -29.5), (-4.8, -29.5), (13.2, -10.8), (13.2, y), (x, y)]
    c.prism([(-23, -29.5), (14, -29.5), (23.2, -20), (23.2, 29.5), (-23.2, 29.5)], 0, 9, dark, skin); c.loft([(9, ring(-14.5, 29.5)), (33.5, ring(-14.5, 29.5)), (42, ring(-14.5, 21)), (105.6, ring(-14.5, 21)), (115.1, ring(-5, 21)), (151.1, ring(-5, 21))], skin, None); return [a, c]


def lexington_425():
    """Jahn's eight-sided shaft of 1987 that opens at the top like a capital. How far the crown leans out is an estimate."""
    b = Building('425 Lexington Avenue', -2109.3, 2474., GRID); foot = [(-17.9, -28.8), (18.9, -28.6), (18.9, -20.3), (23.4, -15.3), (23.3, 28.8), (-18.1, 28.7), (-20.5, 26), (-20.5, 17.1), (-23.4, 17.1), (-23.3, -17.3), (-20.3, -17.3), (-20.3, -26.5)]; eight = [(-4.2, -25.7), (13, -25.7), (23.4, -15.3), (23.4, 15.3), (13.5, 25.2), (-4, 25.2), (-17.4, 11.6), (-17.4, -11.8)]
    glass = wall('425 lex', 'b39d95', '5d8286', '7f9593', bay=3.1, floor=3.9, x=(.13, .87), y=(.16, .97), shine=.2, gloss=1., vary=.2); base = wall('425 lex foot', 'bda89f', '4a6669', None, bay=3.1, floor=4.2, x=(.2, .8), y=(.2, .88), gloss=.9, vary=.3); top = wall('425 lex top', 'b39d95', '6f979b', None, bay=3.1, floor=5., x=(.1, .9), y=(.05, .95), shine=.25, gloss=1., vary=.15, night=.16)
    at = lambda k: grown(eight, k, 3, 0); b.prism(foot, 0, 29.5, base); b.loft([(29.5, at(.88)), (110, at(.88))], glass); b.loft([(110, at(.88)), (125, at(1.07)), (127.5, at(1.07))], top, None); b.prism(at(.62), 127.5, 134.2, top); return b


def copper():
    """The two American Copper towers bend toward each other at the bridge (floors 27 to 29). Copper on the north and south sides, glass on the east and west ones; four metres of bend is an estimate."""
    metal = wall('copper', '54483f', '3a4247', '4a4039', bay=3.1, floor=3.1, x=(.2, .78), y=(.14, .93), shine=.18, gloss=.9, vary=.7, deep=.12); glass = wall('copper glass', '8c989c', '55707c', '6b767a', GLASS, floor=3.1, y=(.14, .98), shine=.4); pool = wall('copper bridge', '8c989c', '6a8794', None, GLASS, floor=3.7, night=.23); out = []
    for name, x, y, (x0, x1, y0, y1), high, dx, dy, (r0, r1, r2, r3), top in (('American Copper Building West', -1872.9, 1621.7, (-36, 18, -4, 14), 154, 3.4, -2.4, (-16, 4, -3, 10), 164.7), ('American Copper Building East', -1849.2, 1579.9, (-23, 23, -10, 10), 132.5, -3.4, 2.4, (-12, 5, -2, 9), 143.1)):
        b = Building(name, x, y, GRID); o = block(x0, x1, y0, y1); b.loft([(0, o), (88, moved(o, dx, dy)), (high, o)], [metal, glass, metal, glass], None); b.prism(block(r0, r1, r2, r3), high, top, metal)
        if high == 154: b.prism([(20, -5), (24, -15), (36, -15), (29, 1), (21.4, 11)], 82, 93.6, pool, metal, metal)
        out.append(b)
    return out


def turkish_house():
    """Crescent and tulip: the glass sides sweep in and out again and open toward the top. The size of the curve is an estimate."""
    b = Building('Turkish House', -1563.8, 2374., GRID); glass = wall('turkish', 'a9b4b6', '587482', '8fa0a5', GLASS, bay=1.6, floor=4., shine=.4); foot = wall('turkish foot', 'c9c4b8', '4d6470', None, bay=3.2, floor=4.5, x=(.12, .88), y=(.2, .9), shine=.1, gloss=.9, vary=.3); rings = []
    for z in np.linspace(0, 171, 10): t = z / 171; s = -3.2 * np.sin(np.pi * min(t / .8, 1)) + (2.6 * ((t - .8) / .2) ** 1.4 if t > .8 else 0); w = 1.8 * max(0, (t - .72) / .28) ** 1.5; rings.append((z, [(-8, -6 - w), (19 + s, -6 - w), (20.2 + s, -.5), (18.4 + s, 5 + w), (-4, 5 + w), (-8, 3)]))
    b.loft(rings, glass, None); b.prism(block(-24, -7.5, -12, -3), 0, 80, foot); b.prism(block(-24, -5, -3, 5), 0, 48, foot); b.prism(block(-24, 23.5, 5, 12), 0, 30, foot); return b


def madison_house():
    """Many-cornered tower of white ribs; the crown breaks up into slanting planes. The crown's slopes are estimates."""
    b = Building('Madison House', -2953.5, 1745.6, GRID); ribs = wall('madison house', 'd8d8d4', '566a75', 'b9bcba', bay=3.3, floor=3.45, x=(.14, .86), y=(.1, .95), shine=.05, gloss=1., vary=.4, deep=.35); o = [(-2, -26), (-2, 4), (-10, 12), (-18, 12), (-18, 3), (-26, -3), (-26, -23), (-13, -23), (-13, -26)]
    top = [245, 236, 243, 234, 241, 233, 243, 235, 241]; b.prism(o, 0, 226, ribs)
    for (p, h), (q, k) in zip(zip(o, top), zip(o[1:] + o[:1], top[1:] + top[:1])): b.face([(*p, 226), (*q, 226), (*q, k), (*p, h)], ribs)
    return b


def centrale():
    """138 East 50th Street: cream and chocolate ribs in chevrons that fold back in steps near the top."""
    b = Building('The Centrale', -1844., 2893.5, GRID); ribs = wall('centrale', 'cabfa9', '4c5a62', '55433a', bay=1.6, floor=3.7, x=(.22, .78), y=(.3, .97), gloss=.95, vary=.4, deep=.35); foot = wall('centrale foot', '8f8474', '4b4238', None, bay=.8, floor=7.5, x=(.35, .65), y=(.04, .96), gloss=.3, vary=.1, deep=.4)
    o = lambda x, y, k=0.: [(-x, -y), (0, -y - k), (x, -y), (x + k, 0), (x, y), (0, y + k), (-x, y), (-x - k, 0)]
    b.prism(o(15, 11), 0, 30, foot); b.loft([(30, o(14.4, 10.4, .8)), (100, o(14.4, 10.4, 0)), (170, o(14.4, 10.4, .8)), (190, o(13.2, 9.6, .2)), (214, o(12.6, 9., .8)), (222, o(11., 7.6, .2)), (245, o(10.4, 7., .6))], ribs, None); return b


def sutton():
    """Sutton Tower, 430 East 58th Street: a slim square frame of pale stone, open at the top."""
    b = Building('Sutton Tower', -953.1, 3140.7, GRID); frame = wall('sutton', 'cfc8ba', '4f5d66', '9b8c76', bay=3., floor=3.5, x=(.15, .85), y=(.1, .93), gloss=1., vary=.4, deep=.4); top = wall('sutton top', 'cfc8ba', '39424a', None, bay=6., floor=9., x=(.12, .88), y=(.04, .86), gloss=.6, vary=.2, deep=1.2, night=.23); o = block(-12, 12, -12, 12); b.prism(o, 0, 240, frame, False); b.prism(o, 240, 258, top); return b


def square_park():
    """Madison Square Park Tower (45 East 22nd Street) widens upward on a small granite base."""
    b = Building('Madison Square Park Tower', -3155.1, 1109.3, GRID); glass = wall('45 e 22', 'a7b6bd', '617d8b', '8b9ea7', GLASS, floor=3.6, y=(.13, .98), shine=.45); granite = wall('45 e 22 foot', 'a9a49b', '3c464c', None, STONE, bay=2.6, floor=4.6)
    b.prism([(-6, -14), (17, -14), (16, 14), (0, 14), (0, 11), (-7, 11)], 0, 15, granite); b.loft([(15, block(-7, 14, -11, 5)), (40, block(-8, 14, -11, 5)), (62, block(-14.5, 14, -11.3, 4.5)), (237, block(-17, 15.5, -13, 6.5))], glass, None); return b


def selene():
    """100 East 53rd Street: the long sides ripple in shallow upright waves."""
    b = Building('Selene (100 East 53rd Street)', -1810.3, 3142.5, GRID); glass = wall('selene', '948f88', '6b7a82', '7e7a75', GLASS, bay=1.7, floor=3.7, y=(.16, .98), shine=.45); y = np.linspace(-15, 15, 13); w = lambda x, s: [(x + s * (.75 if i % 2 else -.15), v) for i, v in enumerate(y)]
    b.prism(np.array([*w(2, 1), *w(-16, -1)[::-1]]), 0, 217, glass); b.prism(block(2.8, 16, -15, 15), 0, 45, glass); return b


def east_57th_252():
    """Curved like a glass vase: the long sides draw in at the waist, the corners swell. How much is an estimate."""
    b = Building('252 East 57th Street', -1342., 3229.8, GRID); glass = wall('252 e 57', 'b9c6ca', '5f7d8b', '94a6ad', LINES, bay=1.6, floor=3.6, y=(.2, .97), shine=.4, gloss=1.); t = np.arange(36) / 36 * 2 * np.pi; p = np.c_[np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .42 * 13.5, np.sign(np.sin(t)) * np.abs(np.sin(t)) ** .42 * 24]
    def at(k): q = p.copy(); q[:, 0] *= 1 - k * np.exp(-(p[:, 1] / 9) ** 2); q[:, 1] *= 1 - .45 * k * np.exp(-(p[:, 0] / 5) ** 2); return q + (-.5, 4)
    b.prism(block(-16.5, 16.5, -30.5, 30.5), 0, 20, glass); b.loft([(20, at(.22)), (120, at(.1)), (218, at(.26))], glass, None); return b


def rose_hill():
    """30 East 29th Street: a bronze-coloured net of ribs, shoulders at 155 m and a crown that glows at night. Heights from OpenStreetMap."""
    b = Building('Rose Hill', -2933.8, 1572.3, GRID); ribs = wall('rose hill', '5f554a', '3a4248', '4f463d', bay=3., floor=3.3, x=(.16, .84), y=(.12, .94), shine=.1, gloss=.9, vary=.6, deep=.3); peak = wall('rose hill top', '6f6250', '6f654f', None, bay=3., floor=12, x=(.18, .82), y=(.05, .92), shine=.1, gloss=.5, vary=.2, deep=.4, night=.41)
    b.prism(block(-14, 16, -15, 15), 0, 13, ribs); b.prism(block(-14, 16, -5, 9), 13, 146, ribs); b.prism(block(-14, 16, -5, 9), 146, 155, peak); b.prism(block(-11, 12, -4.8, 8.8), 155, 183, ribs); b.prism(block(-11, 12, -4.8, 8.8), 183, 195, peak); return b


def one_madison():
    """23 East 22nd Street: a slim dark shaft with six glass boxes hung on its corner."""
    b = Building('One Madison', -3222.5, 1163.7, GRID); shaft = wall('one madison', '4b4a4a', '39444d', '403f3f', GLASS, bay=1.7, floor=3.5, shine=.25); pod = wall('one madison box', 'a5b4ba', '6d8794', '8fa1a8', GLASS, bay=1.7, floor=3.5, y=(.12, .98), shine=.35); b.prism(block(-13, 2, 9, 25), 0, 188, shaft); b.prism(block(-13, 11, -1, 29), 0, 20, shaft); b.prism(block(3, 13, -29, -1), 0, 26, shaft)
    for low in (21.5, 46, 70.5, 95, 119.5, 144): b.prism([(2, 11), (5, 11), (4.6, 27.4), (-10, 27.4), (-10, 25), (2, 25)], low, low + 21, pod, pod, pod)
    return b


def first_685():
    """Meier's black glass slab with a gap cut through it two thirds of the way up."""
    b = Building('685 First Avenue', -1804.1, 1930.6, GRID); glass = wall('685 first', '26292d', '313a42', '202327', GLASS, bay=1.8, floor=3.2, y=(.1, .98), shine=.4); gap = wall('685 first gap', '14161a', '232a30', None, DARK, floor=3.2, night=.09); o = block(-16.5, 12, -30, 26); b.prism(block(-16.5, 17, -30, 30), 0, 7.2, glass); b.prism(o, 7.2, 88, glass); b.prism(block(-13, 9, -26, 22), 88, 95, gap, False); b.prism(o, 95, 140, glass, None, glass); return b


def east_31st_30():
    """Slim white piers that cross at the top like pointed arches."""
    b = Building('30 East 31st Street', -2869.6, 1716., GRID); piers = wall('30 e 31', 'ddd8cc', '49555e', '6e6a62', bay=1.85, floor=3.4, x=(.2, .8), y=(.12, .95), gloss=.95, vary=.4, deep=.4); arches = wall('30 e 31 top', 'ddd8cc', '49555e', None, bay=3.7, floor=8., kind='net', every=3.4, thick=.13, x=(0, 1), y=(.1, .96), gloss=.9, vary=.3, night=.16); o = block(-4, 7.5, -6, 11); b.prism(o, 0, 122, piers, False); b.prism(o, 122, 146, arches); b.prism(block(-4, 7.5, -15, 15), 0, 9, piers); return b


def park_500():
    """The Pepsi-Cola Building of 1960, aluminium and clear glass on set-back columns, and the granite and glass tower behind it (1984)."""
    b = Building('500 Park Avenue (Pepsi-Cola Building)', -1730.3, 3658.2, GRID); pepsi = wall('pepsi', 'b9bfc1', '5f7478', None, LINES, bay=3.95, floor=3.42, x=(.03, .97), y=(.2, .96), shine=.3, gloss=1., vary=.5); under = wall('pepsi foot', '3b4246', '37454b', None, GLASS, bay=3.9, floor=6, night=.23); granite = wall('500 tower', 'a08d7c', '2f373c', None, bay=2.9, floor=3.3, x=(.2, .8), y=(.2, .84), gloss=.8, vary=.4, deep=.35); glass = wall('500 tower glass', '9a938a', '4f6066', None, LINES, bay=1.5, floor=3.3, y=(.2, .95), shine=.2, gloss=1.)
    b.prism(block(-10, 27, -8, 6), 0, 6, under, False); b.prism(block(-10, 31, -11, 9), 6, 40, pepsi, None, pepsi); b.prism(block(-11, 24, -15, -11), 0, 40, granite); b.prism(block(-11, 19, -15, -6), 40, 52, granite)
    b.prism(block(-31, -9, -6, 14), 0, 135, lambda a: granite if a < 45 or 45 < a < 135 or a > 315 else glass); b.prism(block(-29, -12, -4, 12), 135, 142, granite); return b


def fuller():
    """Black granite below, pale stone above, black and white triangles along the top steps."""
    stone = wall('fuller', 'd2ccc0', '2c3136', '4b4b4b', bay=2.3, floor=3.7, x=(.26, .74), y=(.2, .86), gloss=.6, vary=.6, deep=.35); black = wall('fuller foot', '1d1d1f', '3b3a35', None, bay=4.6, floor=7.6, x=(.16, .84), y=(.05, .92), shine=.3, gloss=.7, deep=.4); art = wall('fuller art', '1d1d1f', 'e2ded4', None, bay=1.5, floor=3.0, kind='net', every=3., thick=.16, x=(0, 1), y=(0, 1), gloss=.1, vary=0., night=.05)
    b = modelled('Fuller Building', 1036061, plain((23, black), (999, stone)), cuts=[23]); trimmed(b, 'east fuller', 'east fuller art', 2.2, 6); band = [(NAMES['east fuller art'] if s == NAMES['east fuller'] and p[:, 2].min() > 143 else s, p) for s, p in b.faces]; b.faces = band; return b


def french():
    """Russet brick, bands of coloured tile along every step, and the rising sun on the north and south of the water tower."""
    brick, trim = wall('french', '8a614f', '2d2f32', '6f4d40', STONE, bay=2.2, floor=3.55), wall('french trim', 'b3956a', '2a2422', '80463a', bay=1.1, floor=1.5, x=(.24, .76), y=(.3, .75), gloss=.2, vary=0., night=.05); green, gold, red = solid('french green', '5f7f68', night=.11), solid('french gold', 'cfa75c', night=.16), solid('french red', 'a04f3a', night=.14)
    b = modelled('Fred F. French Building', 1035389, plain((14, wall('french foot', 'cbbb9d', '2d2f32', None, STONE, bay=3.4, floor=7., x=(.2, .8), y=(.1, .85))), (116, brick), (999, solid('french slab', 'ad8468'))), cuts=[14, 116]); trimmed(b, 'east french', 'east french trim', 1.5, 3)
    for s, y in ((1, 2.95), (-1, -5.35)):
        m, low, w, h = -5.1, 117.6, 8.4, 9.8; at = lambda u, z, out: (m - s * u, y + s * out, z); b.face([at(-w, low, 0), at(w, low, 0), at(w, low + h, 0), at(-w, low + h, 0)], green); ray = np.radians(np.linspace(0, 180, 15)); far = [min(w * .97 / max(abs(np.cos(r)), 1e-6), h * .95 / max(np.sin(r), 1e-6)) for r in ray]
        for i in range(0, 14, 2): b.face([at(0, low, .12), at(far[i] * np.cos(ray[i]), low + far[i] * np.sin(ray[i]), .12), at(far[i + 1] * np.cos(ray[i + 1]), low + far[i + 1] * np.sin(ray[i + 1]), .12)], red if i % 4 else gold)
        b.face([at(3.1 * np.cos(r), low + 3.1 * np.sin(r), .24) for r in np.linspace(0, np.pi, 9)], gold)
    return b


def sherry():
    """The Sherry-Netherland's steep roof with its lantern and spire, 171 m in all; the city's model ends in a flat top. The roof's slopes are estimates."""
    brick, slate, lime = wall('sherry', 'bba58b', '2f3337', None, BRICK, bay=2.6, floor=3.2), wall('sherry roof', '6b7770', '2f3437', None, bay=3.4, floor=7., x=(.36, .64), y=(.12, .5), gloss=.3, night=.05), wall('lime foot', 'd8cdb8', '2e3236', None, STONE, bay=3.2, floor=5., y=(.18, .8))
    b = modelled('The Sherry-Netherland', 1040751, lambda z, n, c, lo, hi, a: False if lo > 127 else None if abs(n[2]) > .5 else lime if hi < 16 else brick, cuts=[15, 128]); o = [(-14.3, -5.2), (-10.5, -8.7), (1, -8.7), (7, -2.6), (7, 2.6), (1, 8.7), (-10.5, 8.7), (-14.3, 5.2)]; at = lambda k: grown(o, k, -3.7, 0)
    b.flat(at(1), 128); b.prism(at(.93), 128, 133, brick, False); b.loft([(133, at(.98)), (150, at(.42)), (154, at(.34))], slate, None); b.prism(at(.2), 154, 159, slate); b.loft([(159, at(.24)), (171, at(.01))], slate); return b


def lvmh():
    """Portzamparc's folded glass on 57th Street: green on the left, milky white on the right, bent along a slanting line. The fold's corners are estimates."""
    b = Building('LVMH Tower', -1906.8, 3630.3, GRID); green = wall('lvmh green', '8aa398', '6d8f86', '7d968c', GLASS, bay=1.55, floor=4., shine=.35); milk = wall('lvmh milk', 'd3dbd9', 'a9bcbd', 'dfe5e3', GLASS, bay=1.55, floor=4., x=(.05, .95), y=(.3, .97), shine=.3, night=.11)
    b.prism([(-9.2, -13.9), (-4.4, -13.1), (-3.5, -10.2), (-3.5, 14.3), (-9.2, 14.3)], 0, 44, green); b.prism([(-3.5, -10.2), (4.4, -14.3), (9.2, -14.3), (9.2, 9.8), (-3.5, 9.8)], 0, 47, milk); knee = (.6, -11.8, 71); a, c, d, e, f = (-9.2, -9.4, 44), (-3.5, -9.4, 44), (9.2, -12.6, 47), (9.2, -6.6, 99), (5.2, -6.6, 99); g = (-9.2, -6.6, 99)
    for p, s in (((a, c, knee), green), ((a, knee, g), green), ((knee, f, g), green), ((c, d, knee), milk), ((d, e, knee), milk), ((knee, e, f), milk)): b.face(p, s)
    b.face([d, (9.2, 9.8, 47), (9.2, 9.8, 99), e], milk); b.wall((9.2, 9.8), (-9.2, 9.8), 40, 99, green); b.face([(-9.2, 9.8, 44), a, g, (-9.2, 9.8, 99)], green); b.flat([(-9.2, -6.6), (9.2, -6.6), (9.2, 9.8), (-9.2, 9.8)], 99); return b


def east_57th_135():
    """Its corner is one great hollow quarter circle, with a little round temple of columns standing in it. Colours are a guess."""
    skin = wall('135 e 57', 'b7aea3', '4a5a62', None, LINES, bay=1.6, floor=3.9, y=(.4, .92), shine=.1, gloss=.95, vary=.3); marble = solid('135 e 57 temple', '6f8073', shine=.15); b = modelled('135 East 57th Street', 1036904, plain(skin)); x, y = 25.6, -12.8
    for i in range(8): b.prism(circle(x + 4.4 * np.cos(i * np.pi / 4), y + 4.4 * np.sin(i * np.pi / 4), .55, 6), 0, 8, marble, False)
    b.prism(circle(x, y, 5.2, 16), 8, 9.6, marble, marble, marble); return b


def corinthian():
    """330 East 38th Street: a bundle of half-round bays. The city's outline with its small steps left out."""
    skin = wall('corinthian', 'aba08a', '3a454c', None, LINES, bay=1.5, floor=2.95, y=(.36, .92), gloss=.9, vary=.5); return tiers('The Corinthian', 1076166, [(0, 9.5), (9.5, 139), (139, 154.7), (154.7, 162.3)], skin, .55)


def us_mission():
    """799 United Nations Plaza: pale concrete, almost shut below, with windows that grow toward the top."""
    c = 'c6c0b4'; low = solid('us mission', c); looks = [(26, low), (60, wall('us mission 1', c, '30383e', None, bay=3., floor=4.1, x=(.4, .6), y=(.35, .65), gloss=.7, deep=.6)), (90, wall('us mission 2', c, '30383e', None, bay=3., floor=4.1, x=(.3, .7), y=(.28, .74), gloss=.8, deep=.6)), (999, wall('us mission 3', c, '30383e', None, bay=3., floor=4.1, x=(.2, .8), y=(.2, .82), gloss=.8, deep=.6))]
    look = plain(*looks); return modelled('United States Mission to the United Nations', 1087640, lambda z, n, p, lo, hi, a: low if abs(n[2]) < .5 and hi > 112 else look(z, n, p, lo, hi, a), cuts=[26, 60, 90])


def two_park():
    """Kahn's loft building of 1927: buff brick that ends in bands of ochre, red, green and blue tile."""
    brick, tile = wall('2 park', 'b3a48c', '2e3236', '8d7a62', STONE, bay=2.6, floor=3.7, x=(.2, .8)), wall('2 park tile', 'b0906a', '4f7476', '8d5847', bay=1.3, floor=1.9, x=(.24, .76), y=(.28, .74), gloss=.2, vary=0., night=.05)
    return trimmed(modelled('2 Park Avenue', 1017019, plain((12, wall('2 park foot', 'cdbfa4', '2e3236', None, STONE, bay=5.2, floor=11, x=(.16, .84), y=(.08, .86))), (999, brick)), cuts=[12]), 'east 2 park', 'east 2 park tile', 3.8, 6)


def ford():
    """The garden behind glass opens to 42nd Street and to the east; offices wrap the other two sides."""
    garden = wall('ford garden', '5c473d', '55676b', None, bay=2.75, floor=3.6, x=(.05, .95), y=(.06, .96), gloss=1., vary=.25, shine=.05, night=.14); office = wall('ford', '9f918a', '42525a', '5c473d', bay=9., floor=3.6, x=(.14, .86), y=(.08, .94), gloss=.95, vary=.3, deep=.8); rust = wall('ford top', '5c473d', '3b484e', None, LINES, bay=2.75, floor=4.4, y=(.3, .84))
    return modelled('Ford Foundation Building', 1038659, lambda z, n, c, lo, hi, a: None if abs(n[2]) > .5 else rust if lo > 40 else garden if (n[1] > .7 or n[0] < -.7) and a > 20 else office, cuts=[41])


def palace():
    """The Villard Houses in brownstone, and the hotel's bronze slab behind them."""
    brown = wall('villard', '725a4d', '2c2d2f', '645045', bay=3.1, floor=5.2, x=(.32, .68), y=(.22, .74), gloss=.6, vary=.6, deep=.35); slab = wall('palace', '574c43', '2f3133', '4a4139', DARK, bay=1.55, floor=3.05, x=(.2, .84), y=(.18, .96)); return modelled('New York Palace (Villard Houses)', 1035462, lambda z, n, c, lo, hi, a: None if abs(n[2]) > .5 else brown if hi < 28 and c[0] < 1 else slab)


def bowery():
    """The Bowery Savings Bank, 110 East 42nd Street, with its great arch (8 m wide, 14 m high) in the middle of the front."""
    b = tower('110 East 42nd Street (Bowery Savings Bank)', 1083181, wall('bowery', 'bbb099', '2e3236', None, STONE, bay=2.9), (17.5, solid('bowery foot', 'c6bba4'))); ring, dark = solid('bowery arch', 'a5987f'), wall('bowery door', '6a5a42', '39393a', None, bay=1.6, floor=2.2, x=(.1, .9), y=(.08, .92), gloss=.9, night=.12)
    for x, w, h in ((-.5, 4.1, 14), (-11.4, 1.7, 7.5), (10.4, 1.7, 7.5)):
        for k, out, look in ((1.25, .1, ring), (1, .2, dark)): b.face([(x + w * k, 29.9 + out, 0), *[(x + w * k * np.cos(t), 29.9 + out, h - w + w * k * np.sin(t)) for t in np.linspace(0, np.pi, 11)], (x - w * k, 29.9 + out, 0)], look)
    return b


def synagogue():
    """Central Synagogue: banded sandstone, a gable with a rose window toward Lexington Avenue between two eight-sided towers with green copper globes. The outline is OpenStreetMap's, the heights of the parts are estimates below the known 37 m of the towers."""
    b = Building('Central Synagogue', -1737.4, 3285.1, GRID); stone = wall('synagogue', '8f7a68', '3a3533', '6a564a', bay=4.3, floor=9.5, x=(.34, .66), y=(.2, .78), gloss=.5, deep=.5, every=1, thick=0.); plain_ = solid('synagogue stone', '8f7a68'); copper = solid('synagogue copper', '7fa08f', shine=.05); slate = solid('slate', '55585a'); rose = solid('synagogue rose', '39485c', shine=.3, night=.2)
    def gable(x0, x1, w, low, eaves, top, look): b.wall((x0, -w), (x1, -w), low, eaves, look); b.wall((x1, w), (x0, w), low, eaves, look); [b.face([(x, s * w, low), (x, -s * w, low), (x, -s * w, eaves), (x, 0, top), (x, s * w, eaves)], look) for x, s in ((x1, -1), (x0, 1))]; b.face([(x0, -w, eaves), (x1, -w, eaves), (x1, 0, top), (x0, 0, top)], slate); b.face([(x1, w, eaves), (x0, w, eaves), (x0, 0, top), (x1, 0, top)], slate)
    b.prism(block(-20, 14, -13, 13), 0, 11.5, stone); gable(-20, 15, 8, 11.5, 18, 22.5, stone); gable(15, 20.6, 8.2, 0, 18.5, 25, stone); b.prism(block(14, 20, -14.5, 14.5), 0, 14, stone)
    b.face([(20.75, 2.9 * np.cos(t), 14.5 + 2.9 * np.sin(t)) for t in np.arange(12) * np.pi / 6], rose)
    for s in (-1, 1): y = 11.2 * s; b.prism(circle(18, y, 3.3, 8, 22.5), 0, 27, stone, plain_); b.prism(circle(18, y, 2.5, 8, 22.5), 27, 30, plain_); b.loft([(30 + h, circle(18, y, r, 10)) for h, r in ((0, 1.7), (.8, 2.9), (2., 3.1), (3.4, 2.2), (4.6, .8), (7, .05))], copper, copper)
    return b


def chrysler_east():
    """666 Third Avenue in Johnson's dark-blue glass, and his three slanting glass trylons (17, 21 and 22 m) beside it on 42nd Street. How the trylons lean is an estimate."""
    blue = wall('chrysler east', '3c4a5a', '2c3b4c', '34414f', GLASS, bay=1.55, floor=3.9, shine=.4); a = tower('666 Third Avenue (Chrysler East)', 1036161, blue)
    b = Building('Chrysler Trylons', -2103.6, 2362.2, GRID); pane = wall('trylons', '8b949a', '5f707b', None, bay=1.3, floor=1.3, x=(.07, .93), y=(.07, .93), shine=.4, gloss=1., vary=.2, night=.14); shop = wall('trylon shops', '6f7579', '4a5a63', None, GLASS, bay=2.6, floor=5, night=.2); b.prism([(-15, -2), (9, -2), (9, 15), (-15, 15)], 0, 11, shop); b.prism([(-8, -13), (14.8, -13), (14.8, -2), (-8, -2)], 0, 7.5, shop)
    for foot, tip in (([(-14.8, -14.8), (-3, -14.8), (-9, 2)], (-12.5, -9.5, 21)), ([(-4.5, -14.8), (7.5, -14.8), (1.5, 4)], (2.5, -4, 22.3)), ([(5.5, -14.8), (15, -14.8), (14, 0)], (13.2, -11, 17.4))):
        for i in range(3): b.face([(*foot[i], 0), (*foot[(i + 1) % 3], 0), tip], pane)
    return [a, b]


def armory():
    """69th Regiment Armory: the brick headquarters on Lexington Avenue and the great vault of the drill hall behind it, its ribs showing outside. Sizes from OpenStreetMap."""
    b = Building('69th Regiment Armory', -2892.4, 1262.7, GRID); brick = wall('armory', '82685c', '30343a', '6f574c', bay=4.2, floor=6.2, x=(.3, .7), y=(.2, .76), gloss=.6, vary=.5, deep=.6); rib = solid('armory rib', '82685c'); vault = solid('armory vault', '6d7275', shine=.12); sky = wall('armory light', '6d7275', '56656c', None, bay=1.6, floor=3.4, x=(.08, .92), y=(.1, .9), shine=.1)
    arc = lambda r: [(r * np.cos(t), 5 + r * np.sin(t)) for t in np.linspace(0, np.pi, 13)]
    def shell(x0, x1, r, look):
        for (y, z), (v, w) in zip(arc(r), arc(r)[1:]): b.face([(x1, y, z), (x1, v, w), (x0, v, w), (x0, y, z)], look)
    shell(-41.5, 21, 28.3, vault); b.face([(-41.5, y, z) for y, z in [(28.3, 0), *arc(28.3), (-28.3, 0)]], brick); b.prism(block(-41.5, 21, -29.4, 29.4), 0, 6, brick)
    for x in (-41.6, -30, -18, -6, 6, 17.5):
        shell(x, x + 3, 29.4, rib)
        for e, turned in ((x, 1), (x + 3, -1)):
            for (p, q), (g, h) in zip(zip(arc(28.2), arc(29.4)), zip(arc(28.2)[1:], arc(29.4)[1:])): b.face([(e, *p), (e, *q), (e, *h), (e, *g)][::turned], rib)
    b.prism(block(-40, 20, -9, 9), 31, 35, sky, vault); b.prism(block(21, 51, -29.5, 29.5), 0, 30, brick); return b


def park_120():
    """The former Philip Morris headquarters: grey granite over an open arcade. That the upright piers face 42nd Street and the level bands Park Avenue is from memory, not checked."""
    b = Building('120 Park Avenue', -2388.4, 2435.5, GRID); c = '8f8c80'; tall_ = wall('120 park', c, '3b4a4c', None, bay=2.6, floor=3.75, x=(.26, .74), y=(.12, .97), gloss=.9, vary=.3, deep=.6); level = wall('120 park side', c, '3b4a4c', None, LINES, bay=1.6, floor=3.75, y=(.42, .9)); stone = solid('120 park stone', c); lobby = wall('120 park lobby', '4c5654', '55686a', None, GLASS, bay=3, floor=15, night=.2); side = lambda a: tall_ if 45 < a < 135 or 225 < a < 315 else level
    b.prism(block(-16, 11, -24, 24.5), 0, 15, lobby, False); b.prism(block(-16, 16, -31, 31), 15, 100, side, None, stone); b.prism(block(-16, 1, -15, 15), 100, 110, stone)
    for x in (-15.2, -7.8, -.4, 7, 15.2): [b.box(x, y, 1.5, 1.5, 0, 15, stone, False) for y in (-30.2, 30.2)]
    for y in (-23.6, -14, -4.6, 4.8, 14.2, 23.8): b.box(15.1, y, 1.6, 1.2, 0, 15, stone, False)
    return b


def kimmel():
    """NYU Langone's Kimmel Pavilion on First Avenue, in glass. Blocks from OpenStreetMap."""
    glass = wall('kimmel', '9aacb3', '5b7683', '82969e', GLASS, bay=1.5, floor=4.6); return parted('Kimmel Pavilion', lambda z, n, c, lo, hi, a, tag, roof: glass if roof or abs(n[2]) < .5 else None, AREA)


def rest():
    """The city's shape with walls that change from bottom to top."""
    w = wall; lime = w('lime foot', 'd8cdb8', '2e3236', None, STONE, bay=3.2, floor=5., y=(.18, .8)); w('roosevelt trim', 'd2c6ae', '2e3235', None, BRICK, bay=1.2, floor=2.2, x=(.3, .7), y=(.3, .7))
    return [
        tower('Park Avenue Tower', 1035771, w('park ave tower', 'a5a39e', '4b5d66', '6f7c80', bay=1.6, floor=3.95, x=(.16, .84), y=(.2, .94), gloss=1., vary=.3, shine=.1), top=(154.7, w('park ave tower top', 'a5a39e', '6b808a', None, bay=1.6, floor=4., x=(.08, .92), y=(.06, .94), gloss=1., night=.2))),
        trimmed(tower('The Roosevelt Hotel', 1035393, w('roosevelt', 'a58f79', '2e3235', None, BRICK, bay=2.4, floor=3.4), (14, lime)), 'east roosevelt', 'east roosevelt trim', 2.2, 6),
        tower('Saks Fifth Avenue', 1081145, w('saks', 'd3cab6', '30363a', None, STONE, bay=3.2, floor=4.6, x=(.24, .76), y=(.18, .78)), (17, w('saks foot', 'd3cab6', '3a3e40', None, bay=6.4, floor=17, x=(.14, .86), y=(.03, .8), gloss=.7, deep=.7, night=.16))),
        tower('Tiffany & Co.', 1035792, w('tiffany', 'cbc3b3', '30363a', None, STONE, bay=4.2, floor=4.6, x=(.36, .64), y=(.24, .78)), top=(39.3, w('tiffany top', 'b3bfc3', '7f99a3', None, GLASS, bay=1.5, floor=8., shine=.35, night=.2))),
    ]


def un_assembly():
    """The General Assembly: long hollow sides of blank Portland stone, a sagging roof with its dome, and panes of milky glass between piers at the north end. The city's shape."""
    stone = solid('assembly', 'd5cfc2'); panes = wall('assembly north', 'd9d4c8', '8fa3a5', None, bay=2.6, floor=24, x=(.2, .8), y=(.06, .94), gloss=.8, vary=.2, deep=.7, night=.25); hall = wall('assembly hall', '9fb0ae', '55716f', None, GLASS, bay=1.7, floor=4.6); metal = solid('assembly roof', '8d9a92', shine=.1)
    return modelled('United Nations General Assembly', 1083872, lambda z, n, c, lo, hi, a: (metal if np.hypot(c[0] + 38, c[1] - 22) < 20 and abs(n[2]) < .995 else None) if abs(n[2]) > .3 else metal if np.hypot(c[0] + 38, c[1] - 22) < 20 else hall if c[0] > -10 else panes if n[1] < -.8 and 60 < c[1] < 95 else hall if n[1] > .8 else stone)


def st_bartholomew():
    """Salmon brick with bands of limestone, the stone porch on Park Avenue, and the tiled dome over the crossing that the city's model leaves out."""
    brick = wall('st barts', 'a88d7b', '39393a', 'beb09a', bay=5.2, floor=11, x=(.38, .62), y=(.24, .78), gloss=.5, deep=.5, every=3, thick=.1, night=.05); lime = wall('st barts porch', 'cdc1ac', '3a3a39', None, bay=7.5, floor=11.5, x=(.2, .8), y=(0, .66), gloss=.2, deep=1.5, night=.11); drum = wall('st barts drum', 'b19c88', '39393a', None, bay=3.2, floor=9, x=(.3, .7), y=(.2, .74), gloss=.4, deep=.6, night=.14); tile = wall('st barts dome', 'a1805f', '6f8577', None, bay=1.6, floor=1.5, x=(.28, .72), y=(.28, .72), gloss=.1, vary=0.); roof = solid('st barts roof', '7a6f66')
    b = modelled("St. Bartholomew's Church", 1036450, lambda z, n, c, lo, hi, a: (False if hi > 42 else roof if abs(n[2]) < .98 else None) if abs(n[2]) > .3 else False if hi > 42 and lo > 36.5 else drum if hi > 31 and lo > 26 else lime if hi < 12 and c[0] < -24 and n[0] > .5 else brick, cuts=[37]); x, y, r = 6.55, 12, 8.2
    b.loft([(37 + 6.2 * np.sin(t), circle(x, y, r * np.cos(t) + .02, 16)) for t in np.linspace(0, 1.4, 5)], tile, tile); b.prism(circle(x, y, 1.1, 8), 43, 45.2, drum, tile); return b


def special(): return [park_425(), ibm(), *un_plaza(), lexington_425(), *copper(), turkish_house(), madison_house(), centrale(), sutton(), square_park(), selene(), east_57th_252(), rose_hill(), one_madison(), first_685(), east_31st_30(), park_500(), fuller(), french(), sherry(), lvmh(), east_57th_135(), corinthian(), us_mission(), two_park(), ford(), palace(), un_assembly(), st_bartholomew(), bowery(), synagogue(), *chrysler_east(), armory(), park_120(), kimmel(), *rest()]


# ---------------------------------------------------------------- the second batch: towers from 520 Park Avenue down to about 120 m

def park_520():
    """Stern's limestone tower of 2018: a three-storey base on 60th Street, the shaft set back from it with a bay window up three of its sides, a copper-roofed pavilion on the terrace of the 48th floor and four chimneys round the top. Outline and full height from OpenStreetMap; the heights of the steps, the bays and the crown are estimates."""
    b = Building('520 Park Avenue', -1689., 3782.5, GRID); lime = wall('520 park', 'd2c9b7', '3a4248', None, HOMES, bay=2.9, floor=3.7, x=(.27, .73), y=(.2, .84), deep=.35); bay = wall('520 park bays', 'cdc4b2', '45525a', 'c2b8a4', HOMES, bay=1.55, floor=3.7, x=(.1, .9), y=(.16, .88)); stone = solid('520 park stone', 'd2c9b7'); copper = solid('520 park copper', '7f9a8b'); foot = 'east lime foot'; crown = wall('520 park crown', 'd2c9b7', '3a4248', None, bay=2.6, floor=11, x=(.24, .76), y=(.1, .86), gloss=.6, deep=.7, night=.14)
    notched = lambda x, y0, y1, c: [(-x + c, y0), (x - c, y0), (x - c, y0 + c), (x, y0 + c), (x, y1 - c), (x - c, y1 - c), (x - c, y1), (-x + c, y1), (-x + c, y1 - c), (-x, y1 - c), (-x, y0 + c), (-x + c, y0 + c)]
    b.prism(block(-9, 9, -16, 16), 0, 15.5, foot); b.prism(notched(9, -11.4, 11.4, 1.2), 15.5, 166, lime); b.prism(notched(8.2, -10.4, 10.4, 1.4), 166, 200, lime); b.prism(notched(6.6, -6, 8.6, 1.), 200, 224, crown)
    b.prism(block(-3.4, 3.4, -12.7, -11.4), 22, 158, bay); b.prism(block(-3.4, 3.4, 11.4, 12.7), 22, 158, bay); b.prism(block(9, 10.2, -4, 4), 22, 158, bay)
    b.prism(block(-3.2, 3.2, -10.2, -6), 200, 206.5, crown); b.loft([(206.5, block(-3.6, 3.6, -10.5, -6)), (211, block(-1.4, 1.4, -8.6, -6))], copper, copper)
    for x, y, top in ((-5.6, -5, 233), (5.6, -5, 237.7), (-5.6, 7.6, 235), (5.6, 7.6, 233)): b.box(x, y, 2.3, 2.6, 200, top, stone)
    b.prism(block(-4.6, 4.6, -4, 6.6), 224, 229.5, stone, copper); [b.face([(-3.4 * k, y, 224), (3.4 * k, y, 224), (3.4 * k, y, 229), (0, y, 232.5), (-3.4 * k, y, 229)], stone) for y, k in ((-6.05, 1), (8.65, -1))]; return b


def park_515():
    """Beige brick with limestone below each step."""
    lime = wall('515 park lime', 'd2c9b7', '343b40', None, bay=2.5, floor=7.4, x=(.26, .74), y=(.08, .9), gloss=.6, deep=.5, night=.09); return trimmed(tower('515 Park Avenue', 1041908, 'east 535 fifth', (14, 'east lime foot'), (147, lime)), 'east 535 fifth', 'east 515 park lime', 7.4, 6)


def trump_palace():
    """200 East 69th Street: amber brick that steps in on all sides, with corner windows and a pale top. The city's shape, a little simpler."""
    amber = wall('trump palace', 'a08a6a', '3b4247', 'b3a081', HOMES, bay=2.9, floor=3.05, x=(.14, .86), y=(.24, .88)); pale = wall('trump palace top', 'c3b99f', '3b4247', None, bay=2.9, floor=5, x=(.24, .76), y=(.12, .86), gloss=.6, deep=.4, night=.12)
    return tiers('Trump Palace', 1043902, [(0, 8.8), (8.8, 24.7), (24.7, 110), (110, 148), (148, 174.5), (174.5, 179), (179, 186.8), (186.8, 190.7)], [amber] * 4 + [amber, pale, pale, pale], .5)


def fifth_277():
    """277 Fifth Avenue: indigo concrete piers and glass in upright stripes, open loggias cut into the corners, and no crown. Outline and height from OpenStreetMap; which floors have the loggias is a guess."""
    b = Building('277 Fifth Avenue', -3058.6, 1733.9, GRID); skin = wall('277 fifth', '434c5e', '6c808e', None, bay=2.9, floor=3.5, x=(.24, .86), y=(.05, .97), gloss=1., vary=.4, deep=.35); foot = solid('277 fifth foot', '4a4a4c'); o = block(-12, 11, -12, 8); void = wall('277 fifth loggia', '30363f', '56656f', None, GLASS, bay=2.9, floor=3.5, night=.1)
    b.prism(block(-15, 15, -10, 12), 0, 16, foot); low = 16
    for z, (x, y) in ((58, (-12, -12)), (94, (11, -12)), (130, (-12, 8)), (166, (11, 8))):
        cut = shapely.Polygon(o) - shapely.box(x - 5, y - 4, x + 5, y + 4); b.prism(o, low, z, skin, void); b.prism(np.array(cut.exterior.coords)[:-1], z, z + 10.5, skin, False); low = z + 10.5
    b.prism(o, low, 201, skin); return b


def lexington_750():
    """International Plaza by Jahn: a drum of cobalt glass between slanting wings, stepping up to a small round top, on a blue-green base. Shape simplified from the city's."""
    b = Building('750 Lexington Avenue (International Plaza)', -1544.3, 3629.8, GRID); blue = wall('750 lex', '4c6885', '34567a', '5f7a94', GLASS, bay=1.55, floor=3.9, y=(.3, .98), shine=.45); wing = wall('750 lex wing', '70848f', '466070', None, LINES, floor=3.9, y=(.36, .94), shine=.2, gloss=1.); foot = wall('750 lex foot', '596d78', '3e5663', '4b5f6a', GLASS, bay=3, floor=4.2, x=(.1, .9), y=(.16, .92), shine=.2)
    b.prism(block(-16.1, 16.1, -21, 20.5), 0, 38.7, foot); b.prism(block(.7, 7.2, 20.5, 28.5), 0, 15, foot); b.prism(block(-16, -6.8, -28.6, -21), 0, 11, foot); b.prism([(-16.2, 20.4), (-16.1, -7.5), (-12.4, -11.3), (-12.2, -21), (11.3, -21), (11.2, 20.5)], 38.7, 50.5, foot)
    b.prism([(-16.1, 6.6), (-2.9, 20.4), (1.8, 20.4), (11.2, 11.5), (11.3, -12.1), (2.3, -21), (-2.8, -21), (-16.1, -7.5)], 50.5, 105, wing); b.prism(circle(-.8, -.2, 13.6, 24), 50.5, 117.9, blue)
    b.prism(circle(-.8, -.2, 10.8, 20), 117.9, 124, blue); b.loft([(124, circle(-.8, -.3, 9.4, 20)), (127, circle(-.8, -.3, 7.9, 20)), (140.6, circle(-.8, -.3, 7.9, 20))], blue); return b


def east_59th_200():
    """35 floors of glass, each with a terrace running all the way round. Outline from OpenStreetMap; how deep the terraces are is an estimate."""
    b = Building('200 East 59th Street', -1382.8, 3472.1, GRID); skin = wall('200 e 59', 'd3d4d1', '4f606a', None, LINES, bay=1.6, floor=4.1, y=(.12, .9), gloss=1., vary=.4, deep=1.4); col = solid('200 e 59 columns', 'd3d4d1'); b.prism(block(-15.4, 15.4, -9.4, 9.4), 0, 143.5, skin); b.prism(block(-9, 9, -5, 5), 143.5, 149, skin)
    for x in (-15.4, -5.2, 5.2, 15.4): [b.wall((x - .5 * s, y * 1.045), (x + .5 * s, y * 1.045), 0, 143.5, col) for y, s in ((-9.4, 1), (9.4, -1))]
    return b


def summit():
    """222 East 44th Street: a glass tower turned away from the street grid. Blocks from OpenStreetMap."""
    b = Building('Summit (222 East 44th Street)', -1917.3, 2365., GRID); glass = 'east 325 fifth'; foot = 'east kimmel'; b.prism(block(-23, 23, -26, 7), 0, 6, foot); b.prism([(-23, -28), (6, -28), (3, -23), (-14, 5), (-14, 7), (-23, 7)], 6, 18, foot); b.prism(block(14, 23, -24, -1), 0, 12, foot)
    b.prism([(-14, 28), (-14, 5), (3, -23), (4.5, -24), (14, -24), (14, -1), (-3, 26), (-5, 28)], 0, 161, glass, False); b.prism([(-14, 28), (-14, 5), (4.5, -24), (14, -24), (14, -1), (-5, 28)], 161, 167, glass); b.prism([(-8, 10), (-5, 3), (5, -5), (8, -3), (-2, 13)], 167, 169.5, solid('slate', '55585a')); return b


def plain_shapes():
    """Towers newer than the city's model, as plain prisms in OpenStreetMap's outlines. The walls are the closest style already here; of 172 Madison (dark frames round mirror glass) and the Dylan (glass on all sides) there are descriptions, of the others none."""
    w = wall; onyx = w('onyx', '2d2f32', '5b717d', '27292b', GLASS, bay=3.3, floor=3.5, x=(.07, .93), y=(.1, .93), shine=.35); grey = 'east grey homes'; slate = 'east slate glass'; out = []
    for name, x, y, blocks in (
        ('172 Madison Avenue', -2834.9, 1929.3, [(block(-11, 11, -13, 12.5), 0, 127.7, onyx)]),
        ('The Dylan (309 Fifth Avenue)', -2981.9, 1856.8, [([(-17, 8), (-15.8, 1), (-17.6, -8), (12, -8), (10.5, 8)], 0, 137.5, 'east 400 pas'), (block(-23, -16, -8, 8), 0, 6, slate)]),
        ('219 East 44th Street (EVEN Hotel)', -1888.7, 2425., [(block(-11, 11, -15, 15), 0, 126.2, slate)]),
        ('VU New York (368 Third Avenue)', -2688.1, 1248.1, [([(-16, -7.5), (16, -7.5), (16.5, 8), (-16.5, 8)], 0, 126.7, grey)]),
        ('The Murray (509 Third Avenue)', -2327.7, 1754., [(block(-23, 23, -15, 0), 0, 26, grey), (block(4, 23, 0, 15), 0, 5, grey), (block(8, 21, -12, 0), 26, 71.4, grey), ([(-20, -3), (-15, -3), (-15, -6), (-5, -6), (-5, -9), (8, -9), (8, 0), (5, 0), (5, 8), (-20, 8)], 0, 114, grey), (block(-14, -2, 0, 8), 114, 121, grey)])):
        b = Building(name, x, y, GRID); [b.prism(o, low, high, look) for o, low, high, look in blocks]; out.append(b)
    return out


def second():
    """The city's shape. The walls come from descriptions for the Grolier Building (bronze glass in a wide aluminium grid) and 825 Third (renewed about 2021 with clear glass and metal panels), and from the colours volunteers noted for most of the others.
    No more than the closest style already here: Tower 31, Metropolis, 418 East 59th, 580 Fifth, 501 Madison, 485 Lexington, 875 Third, and 750 Third, which is being turned into homes like the Pfizer Building.
    14 East 47th is a low house of 1913 that the city's list of heights gives the 140 m of its neighbour, 575 Fifth; the city's model has it at 20 m."""
    w = wall; slate = w('slate glass', '6b7a80', '4d6470', '5c6a70', GLASS, bay=1.55, floor=3.9, y=(.3, .97), shine=.3); buff = w('buff homes', 'b7a288', '39424a', None, HOMES, bay=2.7); rose = w('rose homes', '937a6b', '363d42', None, HOMES, bay=2.8, x=(.18, .82)); grey = w('grey homes', 'aeaba3', '3c464d', None, HOMES, bay=3., floor=3.1); cream = 'east excelsior'; black = 'east 919 third'; stone = 'east 521 fifth'
    return [
        tower('Paramount Tower', 1087340, rose), tower('Anagram NoMad (10 East 29th Street)', 1087326, buff), tower('622 Third Avenue (Grand Central Plaza)', 1089024, slate), tower('Metropolis (150 East 44th Street)', 1087190, buff),
        modelled('825 Third Avenue', 1081185, lambda z, n, c, lo, hi, a: None if abs(n[2]) > .5 else 'east 125 park' if c[1] > .5 and -6 < c[0] < 18 else slate),
        modelled('Highpoint (250 East 40th Street)', 1076162, plain((131, rose), (143.5, cream), (999, rose)), cuts=[131]), tower('575 Fifth Avenue', 1035407, 'east 437 madison'), tower('The Capri', 1038578, buff),
        modelled('The Mondrian', 1038562, lambda z, n, c, lo, hi, a: None if abs(n[2]) > .5 else 'east 520 madison' if lo > 123 else slate if c[1] > 1 and hi > 60 else grey, cuts=[124]),
        modelled('150 East 52nd Street', 1036463, lambda z, n, c, lo, hi, a: None if abs(n[2]) > .5 else 'east 767 third' if c[1] < -4.5 else black),
        tower('Tower 31', 1087290, buff), tower('The Savoy', 1043547, slate, top=(118, grey)), tower('580 Fifth Avenue', 1034484, stone), tower('747 Third Avenue', 1081179, 'east 641 lex'), tower('750 Third Avenue', 1036207, 'east 99 park'),
        tower('Tower 56', 1081163, 'east park ave tower'), tower('The Vanderbilt (235 East 40th Street)', 1037178, 'east horizon'),
        tower('575 Lexington Avenue (Grolier Building)', 1036461, w('grolier', '6d665c', '443a30', None, GLASS, bay=3.1, floor=3.75, x=(.05, .95), y=(.07, .95), shine=.3)), tower('One Sutton Place North', 1087436, 'east 805 third'),
        modelled('950 Third Avenue', 1036882, lambda z, n, c, lo, hi, a: None if abs(n[2]) > .5 else 'east 437 madison' if hi > 119 and c[0] < -4 else black),
        tower('The Westin New York Grand Central', 1037547, 'east 605 third'), tower('420 Fifth Avenue', 1081017, 'east 450 lex'), tower('Pfizer Building', 1037552, 'east 600 third'), tower('49 East 34th Street', 1017101, rose), tower('The Future', 1077352, cream),
        tower('475 Park Avenue South', 1018471, 'east 535 madison'), tower('The Aurora', 1018967, 'east plaza 400'), tower('866 Third Avenue', 1036469, black), tower('418 East 59th Street', 1072003, buff),
        tower('875 Third Avenue', 1038517, 'east 805 third'), tower('501 Madison Avenue', 1035711, stone), tower('485 Lexington Avenue', 1036206, 'east 99 park'), tower('14 East 47th Street', 1035406, stone),
        park_520(), park_515(), trump_palace(), fifth_277(), lexington_750(), east_59th_200(), summit(), *plain_shapes()]


def buildings(): return offices() + old() + homes() + special() + second()
