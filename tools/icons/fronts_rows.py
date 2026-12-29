"""The buildings of fronts.py, one entry each. `seen`: what was read where (LP-nnnn is the city's landmark designation report of that number, text and photographs);
`guess`: what is by eye or made up. Sides: E looks towards the East River, N uptown, W towards the Hudson, S downtown; * all. Colours are true reflectance."""

# the colours many of them share
LIME, SOOT, WHITE, GRANITE, MARBLE = 'b9b2a2', 'a39b8c', 'c9c6bd', '9a9a98', 'cfcdc6'
RED, DARKRED, BROWN, BUFF, TAN, GREY = '8c5546', '7a4a3c', '7d5d48', 'a8946f', 'b09a78', '8f8d88'
CREAM, BROWNSTONE, STEEL, GREEN = 'c2bba8', '6b5446', 'a4a8ab', '4f6a5c'   # cream terra cotta, brownstone, stainless steel, weathered copper
BRONZE, BLACK, IRON = '3f3327', '2e2e2e', '4a4640'

FRONTS = []


def calm(h, most=2.4):
    """A brick no redder than bricks measured in a laboratory are (red to green at most 2.4 in linear light, see bricks.py); brightness stays."""
    c = [(int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)]
    if c[0] <= most * c[1]: return h
    l = .3 * c[0] + .59 * c[1] + .11 * c[2]; c = [1, 1 / most, 1 / most ** 1.5]; k = l / (.3 * c[0] + .59 * c[1] + .11 * c[2])
    return ''.join(f'{round(min(1, v * k) ** (1 / 2.2) * 255):02x}' for v in c)


def F(name, seen, guess, wall, fronts, **more):
    for _, zones in fronts:
        for z in zones:
            if len(z) > 2 and 'wall' in z[2]: z[2]['wall'] = calm(z[2]['wall'])
    FRONTS.append(dict(name=name, seen=seen, guess=guess, wall=calm(wall), fronts=fronts, **more))


F('Peninsula New York (Gotham Hotel)', 'LP-1697: limestone; five bays on Fifth Avenue, six on 55th Street, one window in each; floors 4 to 6 rusticated with heavy window frames; a two-storey arcade under the cornice',
  'width of windows, heights of the zones, shade of the stone', LIME, [('EN', [(27.5, '1/6.2*', dict(win=1.7, sill=SOOT, y=(.2, .84), deep=.5)), (-13, '1/6.2*', dict(win=1.5, y=(.24, .8), deep=.4)), (-4.5, '1/6.2*', dict(win=2.0, floor=8.5, y=(.08, .92), deep=.8)), (0, 'solid')])], floor=3.7)
F('Fred F. French Building', 'LP-1415: russet brick with limestone trim above a three-storey limestone base; single double-hung windows; the slab at the top carries large faience panels on its long north and south sides',
  'width of bays and windows; the panels are one flat colour here (in reality a rising sun between griffins, in orange, gold, green and red)', '855442', [('*', [(999, '1/2.3*', dict(win=1.15, y=(.26, .8)))])], floor=3.5, over=[('NS', 113, 'b98a3c'), ('EW', 113, LIME)])
F('Daily News Building', 'LP-1049: piers of white brick run from the base to the top without a cornice; between them windows above spandrels of patterned red-brown and black brick; the stripes are on all sides',
  'width of piers and windows (about half and half), shade of the spandrels', 'c6c2b6', [('*', [(999, '1/2.75*', dict(win=1.4, y=(.34, .97), sill='5a3a32', deep=.25, vary=.7))])], floor=3.6)
F('McGraw-Hill Building (330 West 42nd Street)', 'LP-1050: level bands of blue-green terra cotta and bands of windows between them, four windows to a bay, their metal posts painted dark so that the glass reads as one band; on all four sides',
  'height of the bands, the exact blue-green', '5c8f86', [('*', [(999, 'b1.5*', dict(sill='24332f', y=(.4, .97), deep=.15, vary=.6))])], floor=3.66)

F('Crown Building', 'LP-2678: nine-storey base, tower and eight-sided crown; limestone, buff brick and bands of cream terra cotta; six bays on Fifth Avenue',
  'three wide show windows to a bay in the base, two windows to a bay above; all widths', LIME, [('EN', [(32, '3/5.1*', dict(win=1.45, gap=.2, y=(.14, .88), deep=.4)), (999, '2/5.1*', dict(wall='ab9a78', sill=LIME, win=1.2, gap=.5, y=(.24, .8)))])], floor=3.8)
F('Bush Tower', 'LP-1561: buff brick and terra cotta; on 42nd and 41st Street upright ribs from the street to the twentieth storey, three openings wide; the long side walls have piers and panels painted on in lighter and darker brick',
  'width and number of the painted piers on the sides', 'a8946f', [('NS', [(999, '1/2.5*', dict(win=1.25, sill='8d7a5a', y=(.2, .9), deep=.5))]), ('EW', [(999, 'p1.9* P1.3*', dict(sill='8a7858'))])], floor=3.8)
F('St. Regis', 'LP-1552: limestone; five bays on Fifth Avenue, ten on 55th Street; a rusticated two-storey base with round-arched openings, three rusticated transition storeys, a shaft of seven storeys of single windows',
  'widths; the mansard above is as it was drawn before', LIME, [('WN', [(18.5, '1/5.0*', dict(win=2.5, floor=5.6, y=(.06, .84), deep=.7, sill=SOOT)), (30, '1/5.0*', dict(win=1.6, sill=SOOT, y=(.2, .84), deep=.5)), (999, '1/5.0*', dict(win=1.5, y=(.22, .84), deep=.4))])], floor=3.7)
F('Saks Fifth Avenue', 'LP-1523: ten storeys, Indiana limestone below, brick and cast stone above; small paired windows over the show windows; single windows between fluted pilasters on the fourth to seventh storey',
  'number of bays (13 on the avenue), widths, the grey-buff of the brick', 'a59a86', [('WNS', [(17, '2/4.7*', dict(wall=LIME, win=.9, gap=.3, y=(.5, .85))), (999, '1/4.7*', dict(win=1.7, sill=LIME, y=(.2, .86), deep=.4))])], floor=4.4)
F('B. Altman Building (365 Fifth Avenue)', 'LP-1274: limestone, eight storeys, nine bays on Fifth Avenue; a two-storey base of large openings, square-headed windows above, the seventh and eighth storey drawn together behind columns',
  'two windows to a bay in the middle storeys, all widths', LIME, [('*', [(11, 'g6.7*', dict(floor=11, y=(.04, .86), deep=.9)), (-9.5, '2/6.7*', dict(win=1.7, gap=.5, y=(.2, .86), deep=.4)), (-1.5, '2/6.7*', dict(win=1.9, gap=.9, floor=8, y=(.06, .94), deep=.9)), (0, 'solid')])], floor=4.8)
F('424 Fifth Avenue (Lord & Taylor)', 'LP-2271: grey brick with terra cotta above a two-storey base of granite and limestone; the ninth and tenth floors faced with terra cotta, with a deep copper cornice; photographs show pairs of windows',
  'widths; the height of the arcade under the cornice', '8f8a80', [('*', [(15, 'g5.75*', dict(wall='b3aa96', floor=7, y=(.08, .9), deep=.6)), (-11, '2/5.75*', dict(win=1.5, gap=.5, y=(.22, .84))), (-2.2, '1/5.75*', dict(wall='b8b09c', win=3.3, floor=8.8, y=(.06, .94), deep=.8)), (0, 'solid', dict(wall='4f6a5c'))])], floor=4.2)
F('275 Madison Avenue (Johns-Manville Building)', 'LP-2286: a three-storey base of black polished granite; above it piers of white brick with black terra-cotta tiles between the windows, single windows',
  'widths of piers and windows', WHITE, [('*', [(14, 'g4.4*', dict(wall='262628', sill='262628', floor=7, y=(.06, .9), shine=.3)), (999, '1/2.2*', dict(win=1.15, sill='2b2b2d', y=(.32, .97), deep=.2))])], floor=3.6)
F('125 Park Avenue (Pershing Square Building)', 'LP-2556: textured brick of varied colours and terra cotta above a granite first storey; single square-headed windows; double-storey arches on the lower floors',
  'widths, the tone of the brick, how high the arches reach', '9a7a5a', [('*', [(22, '1/5.6*', dict(wall='a08a68', win=3.2, floor=8.5, y=(.06, .9), deep=.7)), (999, '1/2.8*', dict(win=1.3, y=(.24, .82), deep=.35))])], floor=3.6)
F('2 Park Avenue', 'LP-2186: 28 storeys, nine bays on Park Avenue; a stone base, brick piers above, and a top of coloured terra cotta (photographs: red, black, yellow and green on the upper floors)',
  'three windows to a bay, widths, and the top as two colours only', '86523d', [('ENS', [(-22, '3/6.6*', dict(win=1.3, gap=.35, sill='6f4636', y=(.24, .86), deep=.4)), (999, '3/6.6*', dict(win=1.3, gap=.35, wall='964a34', sill='b8923a', y=(.3, .84), deep=.4))])], floor=3.7)
F('Ritz Tower', 'LP-2118: tan brick above a rusticated limestone base, single windows; setbacks with stone balustrades and obelisks',
  'widths, height of the stone base', 'ab9b7f', [('*', [(18, '1/3.1*', dict(wall=LIME, win=1.3, y=(.2, .86), deep=.5)), (999, '1/3.1*', dict(win=1.25, y=(.24, .82)))])], floor=3.3)
F('500 Park Avenue (Pepsi-Cola Building)', 'LP-1920 and its photographs: eleven storeys of glass, panes about nine feet wide from sill to ceiling, with thin spandrels of aluminium; the taller tower behind is of 1984',
  'the tone of the glass; the tower keeps its earlier walls', 'a9adb0', [('EN', [(41, 'b2.75*', dict(sill='b4b7b9', glass='3a454b', y=(.2, 1.), shine=.4, gloss=1., deep=.05, vary=.3)), (999, 'keep')])], floor=3.9)

F('150 East 42nd Street (Socony-Mobil Building)', 'LP-2117: a base of dark blue structural glass framed in stainless steel, four storeys; above it stainless steel panels with single windows on all sides',
  'widths, and the panels are flat here (in reality pressed into a relief of pyramids)', STEEL, [('*', [(17, 'g3.2*', dict(wall='1d2a45', sill='1d2a45', glass='1b2740', floor=4.5, y=(.05, .95), shine=.4, gloss=1.)), (999, '1/1.65*', dict(win=.95, y=(.3, .84), shine=.45, deep=.1))])], floor=3.8)
F('488 Madison Avenue (Look Building)', 'LP-2376 and its photographs: white brick in level bands with continuous bands of windows between them, round corners, setbacks at every second floor above the twelfth',
  'height of the bands; the round corners are as the shape was drawn before', WHITE, [('*', [(999, 'b1.5*', dict(sill='383b3e', y=(.36, .92), deep=.1, vary=.6))])], floor=3.7)
F('400 Madison Avenue', 'LP-2576: cream terra cotta from the second storey to the crown, above pink granite; large openings on the second to fifth storey, about three times as wide as the paired windows above',
  'widths', CREAM, [('ENS', [(20, 'g5.5*', dict(floor=3.75, y=(.12, .9), deep=.4)), (999, '2/5.5*', dict(win=1.5, gap=.35, sill='a9a08a', y=(.26, .88), deep=.4))])], floor=3.75)
F('Knickerbocker Hotel', 'LP-1556: red brick with terra cotta and limestone trim under a large copper mansard; on Broadway a centre of seven bays between pavilions of four, nine bays on 42nd Street',
  'single windows of even width, the stone storey at the foot', RED, [('WN', [(18, '1/3.4*', dict(wall=LIME, win=1.5, y=(.18, .86), deep=.5)), (999, '1/3.4*', dict(win=1.35, sill=RED, y=(.22, .84), deep=.4))])], floor=3.8)
F('Brill Building', 'LP-2387: white brick from the fourth to the eleventh floor; windows in groups, the outer ones in pairs, the inner ones in threes',
  'widths', WHITE, [('ES', [(10, 'keep'), (999, '2/4.3 3/5.9* 2/4.3', dict(win=1.2, gap=.3, y=(.24, .84)))])], floor=3.7)
F('608 Fifth Avenue', 'LP-1810: deep green marble on the two lower storeys, white marble with green marble detail above; windows held together upright by metal spandrels between continuous piers',
  'three windows to a bay, widths', MARBLE, [('EN', [(10, 'keep'), (999, '3/5.3*', dict(win=1.35, gap=.2, sill='4a5f52', y=(.3, .96), deep=.3))])], floor=3.8)
F('597 Fifth Avenue', 'LP-1100: limestone, five bays wide, the three in the middle drawn together as one large opening with metal spandrels',
  'widths', LIME, [('W', [(7, 'keep'), (999, '1/3.0@1.2 3/10.6 1/3.0@1.2', dict(win=2.7, gap=.45, sill='3b3833', y=(.22, .92), deep=.5))])], floor=4.2)
F('Aeolian Building (689 Fifth Avenue)', 'LP-2125: Indiana limestone in the middle with marble panels under the windows, buff terra cotta above the thirteenth storey',
  'widths, single windows', LIME, [('WS', [(14, 'keep'), (47, '1/3.4*', dict(win=1.5, sill='9f9488', y=(.24, .86))), (999, '1/3.4*', dict(wall='b3a582', win=1.5, y=(.24, .86)))])], floor=3.7)
F('Bergdorf Goodman', 'LP-0735: white marble above a rusticated two-storey base, windows in the rhythm one, three, one from the second to the eighth storey, slate mansards',
  'widths', MARBLE, [('ENS', [(12, 'keep'), (999, '1/3.0@1.15* 3/5.6* 1/3.0@1.15*', dict(win=1.25, gap=.3, y=(.22, .84), deep=.4))])], floor=3.6)
F('New York Palace (Villard Houses)', 'LP-0268: the brownstone houses on Madison Avenue have arches on the ground floor and paired windows on the three floors above; the hotel tower of 1980 behind them keeps its dark walls',
  'widths', BROWNSTONE, [('WNS', [(24, '2/5.4*', dict(win=1.15, gap=.4, y=(.2, .84), deep=.5)), (999, 'keep')])], floor=4.6)
F('Martinique New York on Broadway', 'LP-1983: glazed brick, terra cotta and limestone, richly framed windows, a high mansard on all three street fronts',
  'single windows, widths, the cream tone', 'bdb49f', [('WSN', [(16, 'keep'), (51, '1/3.3*', dict(win=1.35, sill='a39a86', y=(.2, .86), deep=.5)), (999, 'keep')])], floor=3.5)
F('Consolidated Edison Building', 'LP-2313: eighteen storeys of painted limestone on three street fronts, a three-storey colonnade at the foot, a tower at the corner of Irving Place and 14th Street',
  'two windows to a bay, widths', LIME, [('*', [(14, 'keep'), (68, '2/5.6*', dict(win=1.4, gap=.45, sill=SOOT, y=(.24, .86), deep=.4)), (999, 'keep')])], floor=4.0)
F('W Union Square (Guardian Life)', 'LP-1541: a two-storey base with deep level scoring; on 17th Street three groups of three windows between pairs; a four-storey mansard',
  'the same rhythm on Park Avenue South, widths, the light granite tone', 'bfbcb2', [('WS', [(14, '1/4.6*', dict(win=2.1, floor=7, y=(.08, .86), deep=.6, wall=SOOT)), (73, '2/4.8 3/6.6* 2/4.8', dict(win=1.3, gap=.35, y=(.22, .86), deep=.4)), (999, 'keep')])], floor=3.9)

F('Shelton Hotel', 'LP-2557 and its photograph: limestone on the first and second storey, multi-hued greyish-brown brick above, single windows, heavy setbacks',
  'widths', '8a7560', [('*', [(14, 'g4.2*', dict(wall=LIME, floor=4.5, y=(.1, .88), deep=.5)), (999, '1/2.6*', dict(win=1.2, y=(.24, .82), deep=.4))])], floor=3.2)
F('Lexington Hotel', 'LP-2559 and its photograph: red-brown brick with limestone and terra cotta trim above a stone base',
  'widths, single windows', '85584a', [('WN', [(18, '1/2.5*', dict(wall=LIME, win=1.3, y=(.2, .86))), (999, '1/2.5*', dict(win=1.15, y=(.24, .82)))])], floor=3.0)
F('The Benjamin', 'LP-2555: a two-storey base; brick above with stone trim, paired arcaded windows on the sixteenth storey',
  'widths, the tan of the brick', '9a7f62', [('WS', [(13, 'keep'), (999, '1/2.6*', dict(win=1.2, y=(.24, .82)))])], floor=3.0)
F('Yale Club (50 Vanderbilt Avenue)', 'LP-2579 and its photograph: granite and limestone at the foot, tan brick in the shaft, terra cotta and tall windows in the top storeys',
  'widths, heights of the zones', 'a8946f', [('ES', [(17, '1/3.4*', dict(wall=LIME, win=1.7, floor=5.8, y=(.1, .88), deep=.5)), (-13, '1/3.4*', dict(win=1.3, y=(.24, .84))), (999, '1/3.4*', dict(wall=LIME, win=1.6, floor=6.2, y=(.08, .9), deep=.6))])], floor=3.1)
F('Graybar Building', 'LP-2554 and its photograph: tan brick and limestone, upright piers between single windows, three limestone portals on Lexington Avenue',
  'widths, height of the stone base', TAN, [('*', [(20, '1/2.7*', dict(wall=LIME, win=1.5, y=(.18, .88))), (999, '1/2.7*', dict(win=1.4, sill='9a8666', y=(.26, .9), deep=.4))])], floor=3.6)
F('Allerton House (145 East 39th Street)', 'LP-2296: a granite base; above it brick, the front built around three bays of windows between piers',
  'two windows to a bay, widths, the red-brown of the brick', '8b5b47', [('S', [(8, 'keep'), (999, '2/5.0*', dict(win=1.1, gap=.45, y=(.24, .82), deep=.4))])], floor=3.0)
F('Beekman Tower', 'LP-1972 and photographs: orange-brown brick; unbroken piers with deeply set strips of windows and dark spandrels between them, on all sides',
  'widths', '94664a', [('*', [(999, '1/2.4*', dict(win=1.05, sill='553f30', y=(.26, .97), deep=.7, vary=.6))])], floor=3.0)
F('Ford Foundation Building', 'LP-1969: weathering steel, piers faced with mahogany-coloured granite, and glass walls eleven storeys high between them',
  'widths; the garden behind the glass is not shown', '5c4138', [('*', [(999, 'g3.6*', dict(sill='49342a', glass='2b3134', y=(.1, 1.), gloss=1., deep=.4, vary=.4))])], floor=3.9)
F('275 Seventh Avenue', 'LP-2691: brick fronts whose corners are held by slightly projecting bays with three windows on each storey; cast-iron frames at the foot',
  'three windows to every bay, widths, the buff of the brick', TAN, [('WSN', [(14, 'keep'), (999, '3/6.0*', dict(win=1.3, gap=.3, y=(.24, .86)))])], floor=3.6)
F('135 West 36th Street', 'LP-2688 and its photograph: ribbed piers rise from a three-storey base, which ends in a continuous arcade of windows, to shallow setbacks',
  'two windows between the ribs, widths, the tan of the brick', 'a08a68', [('SN', [(10, 'keep'), (999, '2/3.8*', dict(win=1.2, gap=.3, sill='8a7556', y=(.24, .9), deep=.4))])], floor=3.7)
F('104 West 40th Street (Springs Mills Building)', 'LP-2385 and its photograph: a slender slab with a curtain wall of green glass and aluminium on all sides',
  'the tones of glass and panels, height of the bands', '2f4a44', [('*', [(999, 'b1.4*', dict(sill='a9adb0', glass='35504c', y=(.34, 1.), shine=.4, gloss=1., deep=.05, vary=.3))])], floor=3.7)
F('1790 Broadway', 'LP-2078: faced in white marble like a thin skin with little depth, a rounded corner between the two fronts, a copper cornice',
  'two windows to a bay, widths', MARBLE, [('WN', [(14, 'keep'), (-2, '2/4.4*', dict(win=1.3, gap=.3, y=(.22, .86), deep=.1)), (999, 'solid', dict(wall=GREEN))])], floor=3.7)
F('240 Central Park South', 'LP-2116: orangish brick, wide steel windows, cantilevered balconies',
  'widths; the balconies are not drawn', '94593f', [('*', [(9, 'keep'), (999, '1/4.2*', dict(win=2.6, y=(.3, .86), deep=.2))])], floor=3.0)
F('200 West 57th Street', 'LP-1571 and its photograph: on 57th Street tall studio windows two storeys high between narrow bays, under iron canopies; buff brick and terra cotta',
  'widths; the avenue front as single windows', 'a8946f', [('N', [(7, 'keep'), (-7, '1/3.0@1.2 g6.0* 1/3.0@1.2', dict(floor=6.6, sill='4a4640', y=(.06, .92), deep=.5)), (999, '1/3.0*', dict(win=1.3))]), ('E', [(7, 'keep'), (999, '1/2.9*', dict(win=1.2, y=(.24, .84)))])], floor=3.3)

ROCK = dict(wall='a9a18f', sill='777165', glass='272b2e')   # Rockefeller Center: Indiana limestone piers, windows one above the other with grey cast spandrels between them (LP-1446, as 30 Rockefeller Plaza in midtown.py)
F('The Osborne', 'LP-1770: eleven storeys of rock-faced brownstone, bay windows, tall main storeys towards 57th Street',
  'widths, the reddish tone', '7a5346', [('SE', [(12, 'keep'), (999, '1/3.6*', dict(win=1.6, y=(.18, .84), deep=.5))])], floor=4.4)
F('128 West 57th Street', 'LP-2042: five bays, symmetrically arranged, metal-framed studio windows two storeys high, an iron cornice on brackets',
  'wide and narrow bays in turn, widths, tone', 'b0a892', [('N', [(8, 'keep'), (999, '1/2.9@1.2 g5.0 1/2.9@1.2 g5.0 1/2.9@1.2', dict(floor=6.6, sill=IRON, y=(.06, .92), deep=.4))])], floor=6.6)
F('140 West 57th Street', 'LP-2043: fourteen storeys, seven of them double, five bays wide; a two-storey base under a broad band of terra cotta',
  'wide and narrow bays in turn, widths, tone', 'b0a892', [('N', [(8, 'keep'), (999, '1/2.9@1.2 g5.0 1/2.9@1.2 g5.0 1/2.9@1.2', dict(floor=6.4, sill=IRON, y=(.06, .92), deep=.4))])], floor=6.4)
F('224 West 57th Street', 'LP-2082: clad entirely in white matt glazed terra cotta (now painted) on the two main fronts, with large showroom windows',
  'three wide windows to a bay, widths', 'c4c1b8', [('WN', [(7, 'keep'), (999, '3/6.0*', dict(win=1.75, gap=.2, y=(.2, .9), deep=.3))])], floor=4.0)
F('Starrett-Lehigh Building', 'LP-1295: bands of steel windows run round the whole building between bands of brick and concrete',
  'height of the bands, the tone of the brick', '8f6a52', [('*', [(999, 'b1.5*', dict(sill='2e3a3a', glass='2a3438', y=(.4, .97), deep=.1, vary=.7))])], floor=3.9)
F('Paramount Hotel', 'LP-2342: nineteen storeys and twelve bays wide on 46th Street, above a double-height colonnade faced with white marble',
  'widths, the tan-brown of the brick', '9c7d5f', [('S', [(14, 'g3.75*', dict(wall=MARBLE, floor=7, y=(.05, .9), deep=.6)), (999, '1/3.75*', dict(win=1.3, y=(.24, .84)))])], floor=3.0)
F('Greenwich Savings Bank Building (1352 Broadway)', 'LP-1766: Indiana limestone above a pink granite base; a rusticated podium, colonnades of giant columns, a smooth attic',
  'the columns are flat stripes here; their number and width', LIME, [('*', [(4.5, 'solid', dict(wall=SOOT)), (21.5, 'p1.3* g2.3*', dict(floor=17, glass='262320', y=(.02, .98), deep=1.5, gloss=.1, vary=.1)), (999, 'solid')])], floor=17)
F('10 Rockefeller Plaza', 'LP-1446: part of Rockefeller Center, limestone piers and strips of windows with grey spandrels', 'widths', ROCK['wall'], [('*', [(999, '1/2.75*', dict(win=1.1, y=(.3, .95), deep=.4))])], floor=3.75, sill=ROCK['sill'], glass=ROCK['glass'])
F('50 Rockefeller Plaza (Associated Press Building)', 'LP-1446: part of Rockefeller Center, limestone piers and strips of windows with grey spandrels', 'widths', ROCK['wall'], [('*', [(999, '1/2.75*', dict(win=1.1, y=(.3, .95), deep=.4))])], floor=3.75, sill=ROCK['sill'], glass=ROCK['glass'])
F('One Rockefeller Plaza', 'LP-1446: part of Rockefeller Center, limestone piers and strips of windows with grey spandrels', 'widths', ROCK['wall'], [('*', [(999, '1/2.75*', dict(win=1.1, y=(.3, .95), deep=.4))])], floor=3.75, sill=ROCK['sill'], glass=ROCK['glass'])
F('75 Rockefeller Plaza', 'no report at hand: the Esso Building of 1947, limestone piers and window strips like the older buildings of Rockefeller Center', 'all of it but the shape', ROCK['wall'], [('*', [(999, '1/2.75*', dict(win=1.2, y=(.3, .95), deep=.3))])], floor=3.75, sill='858072', glass=ROCK['glass'])
F('Herald Towers (Hotel McAlpin)', 'no report at hand: red-brown brick between a limestone base and limestone top storeys, single windows', 'all of it but the shape', '86584a', [('*', [(21, '1/2.7*', dict(wall=LIME, win=1.3, y=(.2, .86))), (-8, '1/2.7*', dict(win=1.2, y=(.24, .82))), (999, '1/2.7*', dict(wall=LIME, win=1.2))])], floor=3.3)
F('New Yorker Hotel', 'no report at hand: grey-brown brick, upright piers with darker spandrels set back between them, stepped top', 'all of it but the shape', '8d8175', [('*', [(15, 'keep'), (999, '1/2.4*', dict(win=1.1, sill='665d55', y=(.28, .95), deep=.4))])], floor=3.0)
F('Metropolitan Life North Building', 'no report at hand: Alabama limestone on all sides, windows one above the other in shallow upright channels', 'all of it but the shape', 'b3ac9c', [('*', [(17, 'keep'), (999, '1/2.9*', dict(win=1.5, sill='a39c8c', y=(.26, .92), deep=.4))])], floor=3.9)
F('Hampshire House', 'no report at hand: white-painted brick with stone trim under a steep copper roof', 'all of it but the shape', 'c4c1b8', [('*', [(10, 'keep'), (999, '1/3.1*', dict(win=1.3, y=(.24, .84)))])], floor=3.1)
F('Candler Building', 'no report at hand: white terra cotta, a slender tower with windows in threes between piers', 'all of it but the shape', 'c6c3ba', [('NS', [(14, 'keep'), (999, '3/5.3*', dict(win=1.3, gap=.25, y=(.24, .9), deep=.4))])], floor=3.7)
F('Nelson Tower', 'no report at hand: brown brick with upright piers, white stone at the stepped top', 'all of it but the shape', '8a6a52', [('*', [(12, 'keep'), (150, '1/2.5*', dict(win=1.2, sill='705642', y=(.26, .92))), (999, '1/2.5*', dict(wall='c0bdb2', win=1.2))])], floor=3.4)

F('89 Madison Avenue', 'LP-2603 (Emmet Building): both fronts have heavy corner bays and three lighter bays between them; a three-storey limestone base, terra cotta above',
  'three windows in the inner bays, widths', CREAM, [('WN', [(11, 'keep'), (999, '1/4.4@1.5 3/6.6* 1/4.4@1.5', dict(win=1.5, gap=.3, y=(.22, .88), deep=.4))])], floor=3.8)
F('Gilsey House (1200 Broadway)', 'LP-1039: a cast-iron front in the French Second Empire manner with a mansard, the corner cut off at an angle',
  'widths; painted cream as today', 'cbc6b8', [('WS', [(8, 'keep'), (26.5, '1/2.6*', dict(win=1.5, y=(.12, .9), deep=.5)), (999, 'keep')])], floor=4.2)
F('Grand Hotel (1232 Broadway)', 'LP-1041: stone fronts in the manner of the new houses of Paris, end and centre bays slightly projecting, a mansard',
  'widths, the pale tone', 'bdb8ab', [('WN', [(9, 'keep'), (23.5, '1/2.7*', dict(win=1.3, y=(.16, .88), deep=.4)), (999, 'keep')])], floor=3.9)
F('Lincoln Building (1 Union Square West)', 'LP-1536: light Indiana limestone, light brick and granite; four bays on Union Square West, seven on 14th Street',
  'two windows to a bay on 14th Street, widths', 'b5ab98', [('S', [(8, 'keep'), (999, '2/5.1*', dict(win=1.5, gap=.4, y=(.18, .88), deep=.5))]), ('E', [(8, 'keep'), (999, '1/3.5*', dict(win=1.8, y=(.18, .88), deep=.5))])], floor=3.9)
F('Scribner Building (153 Fifth Avenue)', 'LP-0935: limestone; windows in threes between slender stone colonnettes, single ones in the end bays',
  'widths', LIME, [('W', [(9, 'keep'), (999, '1/3.2@1.3 3/5.6* 1/3.2@1.3', dict(win=1.45, gap=.25, y=(.16, .9), deep=.5))])], floor=4.0)
F('Gorham Manufacturing Building (889 Broadway)', 'LP-1227: brick with light stone; three-part windows in arched frames on the second floor',
  'two windows to a bay above, widths, the red of the brick', RED, [('ES', [(6, 'keep'), (30, '2/4.5*', dict(win=1.2, gap=.3, sill=LIME, y=(.2, .86), deep=.4)), (999, 'keep')])], floor=3.9)
F('Lord & Taylor Building (901 Broadway)', 'no text of LP-0970 at hand: a cast-iron front of 1870 with large windows between slender columns and a corner pavilion under a mansard',
  'all of it but the shape', 'c6c0ae', [('EN', [(8, 'keep'), (22, '1/2.1*', dict(win=1.5, y=(.1, .92), deep=.4)), (999, 'keep')])], floor=4.5)
F('Bank of the Metropolis (31 Union Square West)', 'LP-1537: sixteen storeys, limestone on Union Square West, where it is three bays wide, brick on 16th Street',
  'widths, the buff of the brick', LIME, [('E', [(12, 'keep'), (999, '1/3.6*', dict(win=1.7, y=(.2, .86), deep=.5))]), ('S', [(12, 'keep'), (999, '1/3.2*', dict(wall='a8946f', win=1.3, y=(.24, .84)))])], floor=3.9)
F('Decker Building', 'LP-1538: three bays in the rhythm A-B-A, a pair of windows in the middle, terra cotta ornament',
  'widths, the tone', 'bfb59e', [('E', [(8, 'keep'), (999, '1/2.6@1.1 2/3.8 1/2.6@1.1', dict(win=1.2, gap=.3, y=(.18, .88), deep=.5))])], floor=4.1)
F('The Dorilton (171 West 71st Street)', 'LP-0858: twelve storeys of brick and limestone in base, shaft and capital, under a high mansard',
  'widths, the orange-red of the brick', '905642', [('WS', [(12, 'keep'), (999, '1/3.2*', dict(win=1.35, sill=LIME, y=(.2, .86), deep=.4))])], floor=3.3)
F('Hotel Belleclaire (250 West 77th Street)', 'LP-1507: a two-storey base of smooth rusticated limestone; brick above with stone trim',
  'widths, the red of the brick', '8a5045', [('EN', [(12, '1/3.3*', dict(wall=LIME, win=1.4, y=(.2, .86))), (999, '1/3.3*', dict(win=1.3, y=(.22, .84), deep=.4))])], floor=3.2)
F('Hotel Marseilles (230 West 103rd Street)', 'LP-1660: stone and brick; coursed and rusticated stone on the first three storeys towards Broadway, a mansard',
  'widths', RED, [('EN', [(12, '1/3.2*', dict(wall=LIME, win=1.4, y=(.2, .86))), (34, '1/3.2*', dict(win=1.3, sill=LIME, y=(.22, .84), deep=.4)), (999, 'keep')])], floor=3.3)
F('998 Fifth Avenue', 'LP-0429: a limestone palazzo; a rusticated lower part, smooth-faced upper sections',
  'widths, where the rustication ends', LIME, [('WS', [(13, '1/4.0*', dict(wall=SOOT, win=1.6, y=(.2, .86), deep=.5)), (999, '1/4.0*', dict(win=1.6, y=(.2, .86), deep=.4))])], floor=4.1)
F("Engineers' Club (32 West 40th Street)", 'LP-2429: a three-storey base faced with marble; brick above with marble ornament',
  'widths', RED, [('N', [(15, '1/3.6*', dict(wall=MARBLE, win=1.7, floor=5, y=(.14, .88), deep=.5)), (999, '1/3.6*', dict(win=1.5, sill=MARBLE, y=(.2, .86), deep=.4))])], floor=3.9)
F('Church Missions House (281 Park Avenue South)', 'LP-1044: rock-faced granite on the ground floor, fine Indiana limestone above; a steel frame that shows in many slender bays',
  'three windows to a bay, widths', LIME, [('WN', [(26, '3/4.2*', dict(win=1.0, gap=.2, y=(.14, .9), deep=.5)), (999, 'keep')])], floor=4.3)
F('Madison Belmont Building (181 Madison Avenue)', 'LP-2425: a three-storey base faced with granite; paired rectangular windows with red metal sash above',
  'widths, the tan of the brick', 'a08666', [('WN', [(13, 'keep'), (999, '2/4.4*', dict(win=1.3, gap=.3, sill='8a6a4a', y=(.24, .88)))])], floor=3.7)

F('600 Fifth Avenue', 'LP-1447: limestone like the rest of Rockefeller Center; a tower set back from a seven-storey base; the stone spandrels under the windows lie slightly behind the upright piers',
  'widths of piers and windows', LIME, [('*', [(999, '1/2.7*', dict(win=1.35, sill='a8a190', y=(.3, .94), deep=.3))])], floor=3.6)
F('229 West 43rd Street', 'LP-2091: a limestone base and a shaft of light brick under a terra cotta top; groups of three double-hung windows with deep reveals',
  'widths, the tone of the brick, single height of the stone base', 'b3a892', [('NSE', [(14, '3/5.6*', dict(wall=LIME, win=1.3, gap=.3, y=(.16, .88), deep=.5)), (999, '3/5.6*', dict(win=1.25, gap=.3, y=(.24, .84), deep=.5))])], floor=3.9)
F('130 West 30th Street', 'LP-2101: on the street a middle of eight bays, a grid of large metal windows, terra cotta spandrels and thin bronze piers; one bay of brick with a single window on either side',
  'widths, the buff of the brick', 'a58f6c', [('N', [(14, 'keep'), (999, '1/3.2 g2.3* 1/3.2', dict(win=1.3, sill='8c8068', y=(.3, .96), deep=.25))])], floor=3.7)
F('200 Park Avenue South (Everett Building)', 'LP-1540: white terra cotta with a little green and orange ornament; a two-storey base; eight bays on Park Avenue South',
  'three windows to a bay as in other lofts of its kind, widths', 'c4c0b4', [('ES', [(12, 'keep'), (999, '3/5.4*', dict(win=1.5, gap=.15, y=(.26, .9), deep=.35))])], floor=4.0)
F('214 West 29th Street', 'LP-2689: wide brick piers run up the front to the setbacks; three windows in each bay, with sills of mottled terra cotta',
  'widths, the tan of the brick', '9c8062', [('N', [(999, '3/5.0*', dict(win=1.15, gap=.2, sill='8a7458', y=(.28, .9), deep=.35))])], floor=3.6)
F('224 West 29th Street', 'LP-2689 (the lower, western tower of the pair): the same piers and bays of three windows',
  'widths, the tan of the brick', '9c8062', [('N', [(999, '3/5.0*', dict(win=1.15, gap=.2, sill='8a7458', y=(.28, .9), deep=.35))])], floor=3.6)
F('242 West 30th Street', 'LP-2690: light brick; the third to seventh storeys twelve bays wide, one window each',
  'width of the windows, the shade of the brick', 'b3a78f', [('N', [(999, '1/1.92*', dict(win=1.15, y=(.26, .86)))])], floor=3.6)
F('Summit Hotel (569 Lexington Avenue)', 'LP-2176: the curving north and south walls are of light green glazed brick with dark green mosaic tile; the west wall has no windows',
  'the tile is drawn as dark strips between the windows of each floor; heights and both greens', '9db3a2', [('NS', [(999, 'b1.6*', dict(sill='2f4a40', y=(.36, .9), deep=.1, vary=.5))])], floor=2.9)
F('Beaux-Arts Apartments (307 East 44th Street)', 'LP-1668: above a two-storey limestone base level bands of brick; the usual window is a wide casement in three parts, so that windows and dark brick read as one band',
  'heights of the bands, both tones of brick', 'b7aa90', [('*', [(999, 'b1.5*', dict(sill='4d3f39', y=(.34, .9), deep=.15, vary=.5))])], floor=3.1)
F('Beaux-Arts Apartments (310 East 44th Street)', 'LP-1669, the twin across the street: the same bands',
  'heights of the bands, both tones of brick', 'b7aa90', [('*', [(999, 'b1.5*', dict(sill='4d3f39', y=(.34, .9), deep=.15, vary=.5))])], floor=3.1)
F('30 West 44th Street', 'LP-2379: brick and limestone, three bays wide, with a large window group in the middle of the second storey',
  'widths; the red of the brick', RED, [('N', [(13, '1/5.0*', dict(wall=LIME, win=2.4, floor=6.5, y=(.1, .88), deep=.6)), (999, '1/5.0*', dict(win=1.9, sill=LIME, y=(.2, .86), deep=.45))])], floor=3.9)
F('Bryant Park Studios (80 West 40th Street)', 'LP-1542: a two-storey base of grooved terra cotta with three double-height arches; the front on 40th Street five bays wide, with very large studio windows towards the park',
  'the studio windows as one pane two floors high, widths, the pink of the brick', '9d6f5c', [('N', [(12, '1/4.2*', dict(wall=LIME, win=2.7, floor=12, y=(.1, .86), deep=.8)), (999, '1/4.2*', dict(win=2.7, floor=7.4, y=(.12, .88), sill=LIME, deep=.5))]), ('W', [(12, 'keep'), (999, '1/3.6*', dict(win=1.5, sill=LIME, y=(.22, .86)))])], floor=3.7)
F('180 West 58th Street', 'LP-0254 (Alwyn Court): terra cotta ornament all over; pilasters divide the Seventh Avenue side into four bays and 58th Street into five; windows in three parts',
  'widths; the ornament itself is not drawn', 'b6b0a0', [('NW', [(999, '3/4.75*', dict(win=1.2, gap=.25, sill='a39c8b', y=(.2, .88), deep=.55))])], floor=3.5)
F('161 West 36th Street', 'LP-2424 (Mills Hotel No. 3): a three-storey limestone base, nine storeys of cream brick, four of terra cotta; small windows in groups',
  'pairs of windows, widths', 'b9ae96', [('WS', [(12, 'keep'), (-13, '2/3.5*', dict(win=.95, gap=.4, y=(.28, .82))), (999, '2/3.5*', dict(wall=CREAM, win=.95, gap=.4, y=(.26, .84), deep=.4))])], floor=2.9)
F('Union League Club', 'LP-2389: red brick with limestone trim; arched windows in shallow arches, quoins and a large pediment',
  'widths and heights; the arches are square here', '80503f', [('EN', [(9, 'keep'), (19, '1/3.7*', dict(win=1.7, floor=10, sill=LIME, y=(.1, .88), deep=.5)), (999, '1/3.7*', dict(win=1.4, sill=LIME, y=(.22, .84), deep=.35))])], floor=3.7)
F('Hotel Chelsea', 'LP-0215 says little; from memory of the building: dark red brick, single windows, brownstone bands at the floors, iron balconies across the front',
  'everything but the brick; the balconies are not drawn', '7c493d', [('N', [(999, '1/2.8*', dict(win=1.25, sill=BROWNSTONE, y=(.2, .86), deep=.35))])], floor=4.0)

F('University Club', 'LP-0263 says little; from memory of the building: pink granite, three very tall storeys with arched windows, a row of small square windows above each of them',
  'everything but the stone: widths, heights, and the arches are square here', '9d9089', [('ES', [(9.5, '1/4.7*', dict(win=2.2, floor=9.5, y=(.16, .9), deep=.8, sill='8d807a')), (13.5, '1/4.7*', dict(win=1.2, floor=4, y=(.25, .7), deep=.5)), (23, '1/4.7*', dict(win=2.2, floor=9.5, y=(.12, .9), deep=.8, sill='8d807a')), (27, '1/4.7*', dict(win=1.2, floor=4, y=(.25, .7), deep=.5)), (36, '1/4.7*', dict(win=2.2, floor=9, y=(.12, .9), deep=.8, sill='8d807a')), (39.5, '1/4.7*', dict(win=1.2, floor=3.5, y=(.25, .7), deep=.5)), (999, 'solid')])], floor=4)
F('30 East 30th Street', 'LP-2428 (Martha Washington Hotel): twelve storeys of red brick with limestone trim, fronts on 29th and on 30th Street',
  'single windows, widths, the stone foot', '86503f', [('NS', [(12, '1/2.8*', dict(wall=LIME, win=1.4, y=(.18, .86), deep=.4)), (999, '1/2.8*', dict(win=1.2, sill=LIME, y=(.24, .82), deep=.3))])], floor=3.4)
F('123 West 44th Street', 'LP-1242 (Hotel Gerard): a two-storey limestone base, eleven storeys of tawny brown Roman brick, the front six bays wide; plain brick side walls',
  'widths; the bowed bays and gables are not drawn', '8d694b', [('S', [(999, '1/2.65*', dict(win=1.3, sill=LIME, y=(.22, .84), deep=.4))])], floor=3.4)
F('Hotel Wolcott (4 West 31st Street)', 'LP-2423: pink brick and limestone under a copper-covered mansard',
  'widths; the heavy stone frames are only a pale edge', 'a67868', [('N', [(999, '1/3.6*', dict(win=1.6, sill=LIME, y=(.2, .86), deep=.55))])], floor=3.6)
F('Stewart and Company (402 Fifth Avenue)', 'LP-2185 and memory of the building: terra cotta in pale cream with blue panels, wide windows in three parts',
  'widths, the blue', 'c2c0b6', [('EN', [(999, '3/6.3*', dict(win=1.75, gap=.12, sill='5d7896', y=(.26, .9), deep=.3))])], floor=4.0)
F('386 Fifth Avenue', 'LP-2027 (Gorham Building): limestone in the manner of a Florentine palace; from memory: plain middle storeys and a two-storey loggia of columns under a deep cornice',
  'widths, heights of the zones', LIME, [('EN', [(-9, '1/3.4*', dict(win=1.5, y=(.2, .84), deep=.4)), (-1.5, '1/3.4*', dict(win=2.2, floor=7.5, y=(.06, .94), deep=.9)), (0, 'solid', dict(wall='5a4a3a'))])], floor=4.0)
F('4 Lexington Avenue', 'LP-2065 (Russell Sage Foundation): rock-faced sandstone of a light brown colour with a pinkish cast, rectangular windows',
  'widths, height of the tall first storeys', 'a48a76', [('EN', [(16, '1/3.6*', dict(win=1.9, floor=10, y=(.1, .9), deep=.7)), (999, '1/3.6*', dict(win=1.4, y=(.22, .84), deep=.45))])], floor=3.8)
F('128 West 44th Street', 'LP-0859 (Lambs Club): a marble ground floor, red Flemish-bond brick above between stone quoins, tall French windows with columns on the second floor',
  'widths', '8a5243', [('N', [(999, '1/4.0*', dict(win=1.7, sill=MARBLE, y=(.18, .86), deep=.45))])], floor=3.8)
F('284 Fifth Avenue', 'LP-2153 (The Wilbraham): eight storeys of Philadelphia brick, brownstone and cast iron under a mansard',
  'widths, single windows', '7f4f40', [('ES', [(999, '1/2.9*', dict(win=1.35, sill=BROWNSTONE, y=(.2, .86), deep=.45))])], floor=3.6)
F('Century Building', 'LP-1539: red brick with pale stone trim, fronts on 17th and 18th Street',
  'widths, two windows to a bay', '87503f', [('NS', [(5, 'keep'), (999, '2/4.2*', dict(win=1.3, gap=.35, sill='b4ad9c', y=(.2, .86), deep=.4))])], floor=4.3)

# From here on mostly buildings without a landmark report: what is under `seen` is remembered, not looked up, and no photograph was open
M = 'no report and no photograph; from memory of the building: '
F('Tiffany & Co.', M + 'a plain front of pale limestone and marble with a grid of single upright windows, seven storeys; the glass storeys on top are of 2023',
  'widths and heights', 'bdb7a8', [('WN', [(39, '1/3.9*', dict(win=1.6, floor=4.85, y=(.22, .74), deep=.4)), (999, 'keep')])], floor=4.85)
F('745 Fifth Avenue (Squibb Building)', M + 'white marble at the foot, white brick above, plain, single windows in upright rows',
  'widths', WHITE, [('*', [(999, '1/2.6*', dict(win=1.3, sill='b5b2a8', y=(.28, .88), deep=.25))])], floor=3.6)
F('200 Fifth Avenue', M + 'a wide loft front of limestone and pale brick, windows in threes between piers',
  'widths', 'b5ad9b', [('ENS', [(999, '3/6.0*', dict(win=1.45, gap=.2, y=(.24, .88), deep=.35))])], floor=4.0)
F('Masonic Hall (71 West 23rd Street)', M + 'limestone below, grey-buff brick above, windows in pairs',
  'all of it but the materials', 'aa9f8c', [('SW', [(14, '2/5.0*', dict(wall=LIME, win=1.5, gap=.4, y=(.16, .88), deep=.4)), (999, '2/5.0*', dict(win=1.3, gap=.45, y=(.24, .84)))])], floor=4.0)
F('10 Times Square (Bricken Textile Building)', M + 'buff brick, piers running up to the setbacks, single windows with darker spandrels',
  'widths, the tones', 'a8946f', [('*', [(999, '1/2.6*', dict(win=1.35, sill='8f7c5c', y=(.28, .92), deep=.3))])], floor=3.6)
F('Fisk Building', M + 'a limestone base, orange-tan brick above, windows in pairs',
  'widths', 'a07a58', [('*', [(13, 'keep'), (999, '2/4.6*', dict(win=1.25, gap=.4, y=(.24, .84)))])], floor=3.6)
F('Trump Parc (Barbizon-Plaza)', M + 'tan brick, single windows, a stone base',
  'widths', 'b09c7c', [('*', [(13, 'keep'), (999, '1/2.9*', dict(win=1.25, y=(.24, .82)))])], floor=3.1)
F('250 Park Avenue (Postum Building)', M + 'a limestone base and buff brick above, single windows evenly spaced',
  'widths', 'ae9e80', [('*', [(18.5, '1/2.9*', dict(wall=LIME, win=1.5, y=(.18, .88), deep=.4)), (999, '1/2.9*', dict(win=1.35, y=(.24, .84)))])], floor=3.6)
F('295 Madison Avenue (Lefcourt Colonial)', M + 'tan brick with piers running up the slender tower, pale stone at the foot',
  'widths, the tones', 'a88a66', [('*', [(999, '1/2.35*', dict(win=1.2, sill='8e7454', y=(.28, .92), deep=.3))])], floor=3.5)
F('15 East 26th Street (Madison Square Building)', M + 'a pale loft front, stone below and light brick above, windows in threes',
  'widths', 'b3ab99', [('*', [(999, '3/5.8*', dict(win=1.4, gap=.2, y=(.24, .88), deep=.3))])], floor=3.9)
F('498 Seventh Avenue (Garment Center Capitol)', M + 'buff brick lofts, windows in threes between piers',
  'widths', 'a8946f', [('*', [(999, '3/5.8*', dict(win=1.4, gap=.2, sill='937f5e', y=(.26, .9), deep=.3))])], floor=3.7)
F('Lefcourt Manhattan Building', M + 'buff brick, windows in pairs between piers',
  'widths', 'ab9773', [('*', [(999, '2/4.4*', dict(win=1.35, gap=.25, sill='947f5e', y=(.26, .9), deep=.3))])], floor=3.7)
F('1350 Broadway (Herald Square Building)', M + 'tan brick with upright piers, single windows',
  'widths', 'a48c6a', [('*', [(999, '1/2.5*', dict(win=1.3, sill='8c7656', y=(.28, .92), deep=.3))])], floor=3.6)
F('Times Square Hotel', M + 'brown brick over a limestone base, single windows',
  'widths', '94765b', [('*', [(12, 'keep'), (999, '1/2.6*', dict(win=1.15, y=(.24, .82)))])], floor=3.0)
F('Navarre Building (512 Seventh Avenue)', M + 'tan brick, piers running up the tower, darker spandrels',
  'widths, the tones', 'a58a68', [('*', [(999, '1/2.5*', dict(win=1.3, sill='8a7252', y=(.28, .93), deep=.3))])], floor=3.6)
for _n in ('London Terrace, Tenth Avenue tower', 'London Terrace, Ninth Avenue tower', 'London Terrace 425', 'London Terrace 435', 'London Terrace 445', 'London Terrace 455', 'London Terrace 420', 'London Terrace 430', 'London Terrace 440',
           'London Terrace 450', 'London Terrace 460', 'London Terrace 415'):
    F(_n, M + 'red-brown brick, small windows single and in pairs, pale stone trim low down', 'the order of singles and pairs, widths', '7f5647',
      [('*', [(999, '2/4.6* 1/2.4*', dict(win=1.1, gap=.4, y=(.26, .82)))])], floor=2.95)
for _n in ('Woodstock Tower', 'Windsor Tower', 'Tudor Tower', 'Prospect Tower'):
    F(_n, 'LP-1579 (Tudor City Historic District) and memory: red-brown brick with stone and terra cotta in Tudor forms at the foot and the top, small casement windows', 'windows in pairs, widths', '80574a',
      [('*', [(999, '2/3.8*', dict(win=.95, gap=.35, y=(.28, .82)))])], floor=2.9)

F('1270 Avenue of the Americas', 'LP-1446 (Rockefeller Center) and memory: limestone piers from the street to the top, single windows, spandrels a little darker', 'widths', LIME, [('*', [(999, '1/2.7*', dict(win=1.35, sill='a8a190', y=(.3, .94), deep=.3))])], floor=3.6)
F('1407 Broadway', M + 'level bands of windows right around the block, with glazed brick of a blue-green between them', 'the tone of the brick, heights', '6d8c84', [('*', [(999, 'b1.5*', dict(sill='30403c', y=(.38, .94), deep=.1, vary=.5))])], floor=3.6)
F('717 Fifth Avenue (Corning Glass Building)', M + 'a slab of green-tinted glass from top to bottom, thin metal lines, dark green glass between the floors', 'tones, the size of the panes', '3d5a50', [('*', [(999, 'b1.5*', dict(sill='7d8a86', glass='2f4a42', y=(.3, 1.), shine=.5, gloss=1., deep=.04, vary=.3))])], floor=3.7)
F('Colgate-Palmolive Building', M + 'level bands of windows and pale bands between them, stepping back at the top', 'tones, heights', 'bfc0bc', [('*', [(999, 'b1.5*', dict(sill='383b3e', y=(.36, .92), deep=.1, vary=.6))])], floor=3.7)
F('99 Park Avenue', M + 'panels of pressed aluminium with single windows, as on the Socony-Mobil Building', 'widths', STEEL, [('*', [(999, '1/1.65*', dict(win=.95, y=(.3, .84), shine=.45, deep=.1))])], floor=3.8)
for _n in ('261 Madison Avenue', '477 Madison Avenue', '112 West 34th Street'):
    F(_n, M + 'white brick in level bands with bands of windows between them, stepping back like a wedding cake', 'heights of the bands', WHITE, [('*', [(999, 'b1.5*', dict(sill='383b3e', y=(.36, .92), deep=.1, vary=.6))])], floor=3.7)
F('640 Fifth Avenue', M + 'limestone with level bands of windows', 'heights of the bands', LIME, [('*', [(999, 'b1.5*', dict(sill='383b3e', y=(.38, .9), deep=.15, vary=.6))])], floor=3.7)
for _n, _c in (('Warwick Hotel', 'a08565'), ('Ritz-Carlton Central Park (St. Moritz)', 'b09c7c'), ('Park Central Hotel', '9a7f62'), ('Stewart Hotel', '9c7d5e')):
    F(_n, M + 'a hotel of tan to brown brick over a stone base, single windows evenly spaced', 'widths, the tone', _c, [('*', [(13, 'keep'), (999, '1/2.9*', dict(win=1.25, y=(.24, .82)))])], floor=3.1)
F('New York Athletic Club', M + 'limestone below and pale brick above, some club floors with very tall windows', 'which floors are the tall ones (here the lowest above the base), widths', 'b0a58f', [('NW', [(13, 'keep'), (29, '1/4.4*', dict(wall=LIME, win=2.2, floor=8, y=(.1, .9), deep=.7)), (999, '1/2.9*', dict(win=1.3, y=(.24, .84)))])], floor=3.6)
for _n in ('521 Fifth Avenue', '535 Fifth Avenue', '515 Madison Avenue (DuMont Building)', '444 Madison Avenue (Newsweek Building)', '261 Fifth Avenue', '245 Fifth Avenue'):
    F(_n, M + 'a brick tower of the late 1920s in buff, piers running up to the setbacks, single windows with darker spandrels', 'widths, the tones', 'a8946f', [('*', [(999, '1/2.6*', dict(win=1.35, sill='8f7c5c', y=(.28, .92), deep=.3))])], floor=3.6)
for _n in ('1450 Broadway (Continental Building)', 'Bricken Casino Building (1410 Broadway)', '530 Seventh Avenue', '1440 Broadway'):
    F(_n, M + 'Garment District lofts in buff brick, windows in pairs between piers', 'widths', 'ab9773', [('*', [(999, '2/4.4*', dict(win=1.35, gap=.25, sill='947f5e', y=(.26, .9), deep=.3))])], floor=3.7)
F('10 Park Avenue', M + 'orange-tan brick, upright rows of windows, some in shallow bays', 'widths; the bays are flat here', 'a8845f', [('*', [(999, '1/2.7*', dict(win=1.4, sill='8f6f50', y=(.26, .9), deep=.35))])], floor=3.1)

# The old department stores of Sixth Avenue, Broadway and Fifth Avenue between 14th and 24th Street. D: the city's report on the Ladies' Mile Historic District gives material, storeys and style; the rhythm is remembered, no photograph was open
D = 'LP-1609 (Ladies\' Mile Historic District): '
for _n in ('Siegel-Cooper Store', 'Siegel-Cooper Store, east part'):
    F(_n, D + 'six storeys of white brick and terra cotta, richly detailed above the first storey', 'large windows in pairs between piers, widths', 'c4c0b4', [('*', [(999, '2/6.8*', dict(win=2.3, gap=.5, y=(.14, .88), deep=.5))])], floor=5.0)
for _n, _s in (('Hugh O\'Neill Building', 'five storeys with a front of cast iron, round corner bays'), ('B. Altman Building (615 Avenue of the Americas)', 'four storeys, neo-Grec, a front of cast iron'),
               ('Stern Brothers Store (32 West 23rd Street)', 'a front of cast iron'), ('Ehrich Brothers Building (695 Avenue of the Americas)', 'five storeys, stone or stuccoed brick and cast iron with much glass')):
    F(_n, D + _s, 'slim columns and wide windows as cast iron fronts have them, widths, the pale paint', 'cac6ba', [('*', [(999, '1/2.3*', dict(win=1.55, y=(.14, .9), deep=.35))])], floor=4.4)
F('Adams Dry Goods (675 Avenue of the Americas)', D + 'a Beaux-Arts department store of 1900 filling its block front', 'pale stone and brick, three windows to a bay between large piers, widths', 'bfb8a6', [('*', [(999, '3/7.3*', dict(win=2.0, gap=.2, y=(.14, .9), deep=.5))])], floor=5.0)
for _n in ('Simpson Crawford Building', 'Simpson, Crawford and Simpson (635 Avenue of the Americas)'):
    F(_n, D + 'limestone and brick above a granite base, Beaux-Arts', 'three windows to a bay, widths', LIME, [('*', [(999, '3/7.0*', dict(win=1.9, gap=.2, y=(.16, .9), deep=.5))])], floor=4.6)
F('Western Union Building (186 Fifth Avenue)', D + 'seven storeys of red brick (painted) with white stone and red terra cotta, 27 feet on Fifth Avenue and 100 on 23rd Street', 'single windows, widths; the white bands are only the sills', '8a5a4a', [('EN', [(999, '1/2.5*', dict(win=1.2, sill='c9c6bd', y=(.22, .84), deep=.35))])], floor=3.7)
F('Presbyterian Building (154 Fifth Avenue)', D + 'Indiana limestone, bays in arcades, a hipped roof with gabled dormers', 'widths; the arches are square here', LIME, [('*', [(13, 'keep'), (999, '1/3.7*', dict(win=2.0, y=(.14, .9), deep=.65))])], floor=4.0)
F('Mohawk Building (160 Fifth Avenue)', D + 'nine storeys, neo-Renaissance, 92 feet on Fifth Avenue and 142 on 21st Street', 'buff brick over a stone base, single windows, widths', '9f8469', [('*', [(14, 'keep'), (999, '1/3.3*', dict(win=1.5, y=(.2, .86), deep=.45))])], floor=4.0)
F('110 Fifth Avenue', D + '(Judge Building) granite, brick and terra cotta; an arcaded office building of eight storeys, three more added in 1903', 'red brick, tall windows for the arcades, widths', '8a5646', [('*', [(13, 'keep'), (999, '1/3.6*', dict(win=2.0, y=(.14, .9), deep=.65))])], floor=4.0)
F('Goelet Building (894 Broadway)', 'no report at hand; from memory of the building: brick in two tones with arcades and a round corner', 'everything but the brick', '966a52', [('*', [(999, '1/3.6*', dict(win=2.0, y=(.14, .9), deep=.6))])], floor=4.2)
F('Arnold Constable (881 Broadway)', 'no report at hand; from memory of the building: a marble front on Broadway, cast iron towards Fifth Avenue, a mansard two storeys high', 'single windows evenly spaced, widths; the mansard is as it was drawn before', 'c6c3ba', [('*', [(999, '1/2.4*', dict(win=1.4, y=(.16, .88), deep=.4))])], floor=4.2)
F('Sloane Building (884 Broadway)', 'no report at hand; from memory of the building: six storeys of red brick with stone bands', 'everything but the brick', '875647', [('*', [(999, '1/3.4*', dict(win=1.8, sill=LIME, y=(.16, .88), deep=.5))])], floor=4.4)

# Job 121: fronts from memory, looked at afterwards in the city's tax photograph of the 1980s (a small video still of each lot). It shows the colour, light or dark, a stone base, piers or level bands;
# not the number of bays or the size of windows. Entries from memory that are not here had no photograph, one in deep shade, or are younger than 1985.
TAX = {
 "75 Rockefeller Plaza": "limestone piers and window strips: as drawn",
 "Herald Towers (Hotel McAlpin)": "dark red-brown brick over a limestone base: as drawn",
 "New Yorker Hotel": "grey-brown piers over a white base: as drawn",
 "Hampshire House": "white: as drawn",
 "Candler Building": "white, slender: as drawn",
 "Nelson Tower": "brown brick over a white stone base of four storeys with large windows: as drawn",
 "Tiffany & Co.": "pale stone with a grid of windows: as drawn",
 "745 Fifth Avenue (Squibb Building)": "pale from top to bottom: as drawn",
 "200 Fifth Avenue": "pale stone and brick: as drawn",
 "Masonic Hall (71 West 23rd Street)": "brown brick over a white limestone base: as drawn",
 "10 Times Square (Bricken Textile Building)": "brown-buff piers, white trim at the setbacks: as drawn",
 "Fisk Building": "warm orange-tan brick, not grey-buff; colour corrected",
 "250 Park Avenue (Postum Building)": "buff brick over a stone base: as drawn",
 "Lefcourt Manhattan Building": "buff-tan brick with an even grid of windows: as drawn",
 "1350 Broadway (Herald Square Building)": "tan with upright piers: as drawn",
 "Times Square Hotel": "brown brick over a limestone base: as drawn",
 "London Terrace 425": "red-brown brick, arches at the ground: as drawn",
 "1407 Broadway": "dark level bands: as drawn",
 "717 Fifth Avenue (Corning Glass Building)": "a dark glass slab: as drawn",
 "Colgate-Palmolive Building": "pale level bands: as drawn",
 "261 Madison Avenue": "level bands, pale and dark: as drawn",
 "640 Fifth Avenue": "pale stone with level bands: as drawn",
 "Warwick Hotel": "tan-brown brick over a stone base: as drawn",
 "Stewart Hotel": "dark brown brick: as drawn",
 "New York Athletic Club": "pale stone below, pale brick above: as drawn",
 "444 Madison Avenue (Newsweek Building)": "pale upright piers: as drawn",
 "261 Fifth Avenue": "brownish upright piers: as drawn",
 "1440 Broadway": "grey-buff with an even grid of windows: as drawn",
 "10 Park Avenue": "orange-tan brick with upright rows: as drawn",
 "Goelet Building (894 Broadway)": "brick with arcades and a round corner: as drawn",
 "Arnold Constable (881 Broadway)": "white marble under a mansard roof: as drawn",
 "London Terrace 435": "red-brown brick, arches at the ground: as drawn",
 "London Terrace 445": "red-brown brick, arches at the ground: as drawn",
 "London Terrace 455": "red-brown brick, arches at the ground: as drawn",
 "London Terrace 420": "red-brown brick, arches at the ground: as drawn",
 "London Terrace 430": "red-brown brick, arches at the ground: as drawn",
 "London Terrace 440": "red-brown brick, arches at the ground: as drawn",
 "London Terrace 450": "red-brown brick, arches at the ground: as drawn",
 "London Terrace 460": "red-brown brick, arches at the ground: as drawn",
 "London Terrace 415": "red-brown brick, arches at the ground: as drawn"
}
for f in FRONTS:
    if f['name'] in TAX: f['seen'] += '; tax photograph of the 1980s: ' + TAX[f['name']]
assert not set(TAX) - {f['name'] for f in FRONTS}
