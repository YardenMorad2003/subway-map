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

# Job 129: the next fronts. X: looked up on the city's tax photograph of the lot, taken between 1983 and 1988 (small video stills, looked at only); what was rebuilt since is left out
X = "the city's 1980s tax photograph of the lot: "
LOFT = dict(win=1.4, gap=.2, y=(.26, .9), deep=.3)


def soft(h, k=.6):
    """Buff and tan a good deal greyer: the picture adds warmth of its own, and these tones came out yellow."""
    c = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    if not (c[0] >= c[1] > c[2] * 1.12 and c[0] < 1.3 * c[1]): return h
    g = .3 * c[0] + .59 * c[1] + .11 * c[2]; return ''.join(f'{round(v + (g - v) * k):02x}' for v in c)


def T(name, seen, wall, layout, guess='widths; the photograph is small, steep and shows the lower storeys best', floor=3.7, sides='*', **o):
    if 'sill' in o: o['sill'] = soft(o['sill'])
    F(name, X + seen, guess, soft(wall), [(sides, [(999, layout, o)])], floor=floor, sparse=True)


T('875 Avenue of the Americas', 'buff brick above three pale stone storeys with large windows; windows in pairs', 'a89a80', '2/4.6*', win=1.3, gap=.3, y=(.26, .86), deep=.3)
T('680 Fifth Avenue', 'a white front with single windows in an even grid, not bands', WHITE, '1/2.2*', win=1.2, y=(.3, .84), deep=.2)
T('200 Central Park South', 'a round corner wrapped in continuous balconies, floor after floor; tan fronts, dark glass behind', 'a89478', 'b1.6*', sill='3a3a38', y=(.34, .97), deep=.5, vary=.4, floor=2.9)
for _n in ('World Tower (110 West 40th Street)', "World's Tower Building"):
    T(_n, 'pale terra cotta with strong upright ribs, three windows to a bay', CREAM, '3/5.4*', win=1.35, gap=.3, y=(.22, .9), deep=.5, floor=4.0)
T('519 Eighth Avenue', 'olive-buff brick lofts, windows in threes between piers', 'a08e6c', '3/5.6*', sill='8a7858', **LOFT)
T('505 Eighth Avenue', 'pale buff brick lofts with wide windows in threes, a darker base', 'b3a88e', '3/5.6*', **LOFT)
T('370 Lexington Avenue', 'pale brick, windows in pairs one above the other', 'b3aa98', '2/4.2*', win=1.2, gap=.35, y=(.26, .84))
T('315 Madison Avenue', 'four pale stone storeys with larger windows, reddish-tan brick above with single windows evenly spaced', 'a08872', '1/2.4*', win=1.2, y=(.26, .84))
T('201 West 39th Street', 'buff brick lofts above three pale storeys, windows in pairs', 'a39473', '2/4.4*', sill='8c7d5f', **LOFT)
T('525 Seventh Avenue', 'light buff lofts, windows in threes', 'ab9d7f', '3/5.6*', **LOFT)
T('1040 Avenue of the Americas', 'buff brick, pairs of windows, a pale base', 'a38a66', '2/4.4*', sill='8c7556', **LOFT)
T('494 Eighth Avenue', 'brown brick with strong upright piers', '8a7458', '1/2.4*', win=1.25, sill='6d5b45', y=(.28, .93), deep=.35)
T('1776 Broadway', 'tan brick, lighter than it was drawn, pairs of windows, a pale base', 'a39a80', '2/4.4*', **LOFT)
T('11 East 26th Street', 'a pale front with tall upright piers', 'b8b2a2', '3/5.6*', **LOFT)
T('212 Fifth Avenue', 'strong upright piers, windows in pairs (the stone is pale; the photograph is in shade)', 'b0aa9c', '2/4.4*', win=1.35, gap=.25, y=(.24, .9), deep=.45)
T('14 Penn Plaza', 'olive-buff brick, an even grid of paired windows, stone arches at the foot', 'a08f6e', '2/4.4*', **LOFT)
T('111 Eighth Avenue', 'brown brick with long rows of wide factory windows', '857565', '1/3.6*', win=2.6, sill='65504a', y=(.3, .88), deep=.25, floor=4.1)
T('902 Broadway', 'buff brick, wide windows in threes, a stone base', 'a8987a', '3/5.8*', **LOFT)
T('1150 Broadway (Victoria Building)', 'grey-buff brick, an even grid of paired windows', 'a59e8c', '2/4.4*', **LOFT)
T('80 Eighth Avenue', 'buff brick with strong upright piers, a stone base with tall openings', 'a8967a', '1/2.4*', win=1.25, sill='8d7c62', y=(.28, .93), deep=.35)
BAND = dict(sill='383b3e', y=(.36, .92), deep=.1, vary=.6)
PAIR = dict(win=1.35, gap=.25, y=(.26, .9), deep=.3)
T('1180 Avenue of the Americas', 'white bands and dark bands of windows, stepping back; it was drawn dark', WHITE, 'b1.5*', **BAND)
T('1430 Broadway', 'white level bands between bands of windows; it was drawn tan', WHITE, 'b1.5*', **BAND)
T('1285 Avenue of the Americas', 'strong level bands, pale stone and dark glass in turn', 'b0b0aa', 'b1.5*', **BAND)
T('979 Third Avenue (D&D Building)', 'pale level bands between bands of windows; it was drawn dark', 'b5b3ac', 'b1.5*', **BAND)
T('330 West 34th Street', 'olive-buff brick, an even grid of windows in threes, arches at the foot', 'a39473', '3/5.6*', sill='8c7d5f', **LOFT)
T('535 Eighth Avenue', 'a pale tower with upright piers; it was drawn dark brown', 'b5ad9a', '2/4.4*', **PAIR)
T('915 Broadway', 'pale stone and buff brick, an even grid of paired windows', 'aaa291', '2/4.4*', **PAIR)
T('315 West 36th Street', 'a pale loft front with wide factory windows', 'b9b4a6', '3/5.8*', **LOFT)
T('570 Seventh Avenue', 'brown brick, single windows in an even grid, columns at the foot', '8f7558', '1/2.5*', win=1.3, y=(.26, .86), deep=.3)
T('561 Seventh Avenue', 'brown-buff brick, paired windows, a white base with arches', '8a7458', '2/4.4*', **PAIR)
T('685 Fifth Avenue', 'pale stone, single windows evenly spaced', 'b8b2a4', '1/2.6*', win=1.3, y=(.24, .86), deep=.35)
T('15 West 47th Street', 'a pale front, windows in threes', 'b3ab9b', '3/5.4*', **LOFT)
T('441 Lexington Avenue', 'dark brown brick, paired windows, columns at the foot', '7d6552', '2/4.2*', **PAIR)
T('37 West 47th Street', 'pale buff, wide windows in threes', 'b0a794', '3/5.6*', **LOFT)
T('306 West 37th Street', 'pale buff brick; it was drawn dark brown', 'b3ab98', '2/4.4*', **PAIR)
T('711 Fifth Avenue', 'pale limestone, single windows evenly spaced, tall arched windows low down', 'bab4a6', '1/2.7*', win=1.3, y=(.24, .86), deep=.35)
T('119 West 31st Street', 'a slender grey-buff tower, windows in threes; it was drawn dark brown', 'a8a08e', '3/5.6*', **LOFT)
T('362 Seventh Avenue', 'buff brick with a dense grid of paired windows, columns at the foot; it was drawn dark', 'a39473', '2/4.4*', **PAIR)
T('29 West 47th Street', 'a pale front with wide windows in threes', 'b0a898', '3/5.6*', **LOFT)
for _n in ('58 West 40th Street', '66 West 40th Street'):
    T(_n, 'dark brown brick, paired windows, a pale stone base', '7a5f4c', '2/4.4*', **PAIR)
T('15 West 39th Street', 'buff-brown brick, an even grid of paired windows', '8f7a60', '2/4.4*', **PAIR)
T('920 Broadway', 'brown brick above a stone base, paired windows', '85705a', '2/4.4*', **PAIR)
T('1140 Broadway', 'grey-buff, a strong grid with windows in threes', 'aaa493', '3/5.6*', **LOFT)
T('155 East 50th Street', 'a white front with level bands of windows; it was drawn as red brick', WHITE, 'b1.5*', **BAND)
T('67 West 47th Street', 'a pale front with wide windows in threes', 'b0a898', '3/5.6*', **LOFT)
T('251 East 51st Street', 'pale buff brick flats with single windows; it was drawn red', 'b0a08c', '1/3.0*', win=1.4, y=(.26, .84), floor=3.1)
T('149 Fifth Avenue', 'olive-buff, a strong grid with windows in threes', 'a39a80', '3/5.4*', **LOFT)
T('39 West 32nd Street', 'pale grey brick and stone with upright piers', 'aaa596', '2/4.4*', **PAIR)
T('251 West 30th Street', 'buff brick with upright piers above a white base', 'a59a84', '2/4.4*', **PAIR)
T('44 West 28th Street', 'a light front with upright piers', 'a8a294', '2/4.4*', **PAIR)
T('39 West 31st Street', 'pale grey, wide windows in threes', 'b5b2a8', '3/5.6*', **LOFT)
T('240 West 35th Street', 'pale buff with rows of wide windows in threes, a white base', 'b0a790', '3/5.8*', **LOFT)
T('225 West 35th Street', 'a pale upper part with paired windows', 'b5b0a2', '2/4.4*', **PAIR)
T('253 West 35th Street', 'buff brick, pairs of windows with broad piers between, a white base', 'a3987f', '2/5.0*', **PAIR)
T('224 West 35th Street', 'buff brick, windows in threes', 'a59a80', '3/5.6*', **LOFT)
T('41 Union Square West', 'pale stone with a grid of large windows in threes', 'bcb8ac', '3/5.4*', **LOFT)
T('237 West 35th Street', 'olive-buff brick with upright piers, paired windows', 'a39a80', '2/4.4*', **PAIR)
T('259 West 30th Street', 'buff brick, paired windows; it was drawn dark brown', 'a3987f', '2/4.4*', **PAIR)
T('252 West 37th Street', 'a pale front, windows in threes', 'b0aa98', '3/5.6*', **LOFT)
T('245 West 29th Street', 'buff brick, rows of windows in threes above a white base', 'a59a80', '3/5.6*', **LOFT)
T('51 West 39th Street', 'grey-buff brick, paired windows', 'a09a8a', '2/4.4*', **PAIR)
T('Merchants Bank Building (141 Fifth Avenue)', 'cream stone and terra cotta, richly worked, a round corner, paired windows', CREAM, '2/4.2*', win=1.3, gap=.3, y=(.22, .88), deep=.5)
T('36 West 25th Street', 'a pale front with wide windows in threes', 'b0ac9e', '3/5.6*', **LOFT)
T('681 Fifth Avenue', 'pale stone, three bays of wide windows', 'b8b2a4', '3/5.4*', **LOFT)
T('247 West 30th Street', 'buff brick with piers, paired windows', 'a3987f', '2/4.4*', **PAIR)
T('Sohmer Building (170 Fifth Avenue)', 'a slender pale stone front, single windows', 'bab7af', '1/2.6*', win=1.3, y=(.24, .86), deep=.4)
T('20 West 22nd Street', 'a pale front, windows in threes', 'b8b4a8', '3/5.6*', **LOFT)
T('248 West 35th Street', 'grey-buff brick, windows in threes', 'a39d8c', '3/5.6*', **LOFT)
T('54 West 39th Street', 'buff brick, paired windows', 'a3987f', '2/4.4*', **PAIR)
T('551 Madison Avenue', 'brown brick with upright piers, paired windows', '85705a', '2/4.4*', **PAIR)
T('119 West 57th Street', 'a pale front with wide windows in threes', 'bcb8ac', '3/5.6*', **LOFT)
T('212 West 35th Street', 'a pale front, windows in threes', 'b8b4a8', '3/5.6*', **LOFT)
T('247 West 35th Street', 'pale grey-buff brick, paired windows', 'aaa596', '2/4.4*', **PAIR)
T('22 West 48th Street', 'pale buff, a strong grid with windows in threes', 'b0a898', '3/5.4*', **LOFT)
T('36 West 47th Street', 'buff brick, paired windows', 'a59a84', '2/4.4*', **PAIR)
T('1400 Broadway', 'buff brick with a dense even grid of paired windows, a darker base', 'a59a80', '2/4.4*', **PAIR)
T('261 West 35th Street', 'a pale front, paired windows', 'b0aa9c', '2/4.4*', **PAIR)
T('241 West 36th Street', 'a pale front with strong piers, windows in threes', 'b8b4a8', '3/5.6*', **LOFT)
T('708 Third Avenue (Daily Commerce Building)', 'light buff brick with upright piers, single windows', 'a9a08c', '1/2.4*', win=1.25, sill='8f8672', y=(.28, .93), deep=.35)
T('580 Fifth Avenue', 'pale stone with upright piers above an arcade', 'b3ad9e', '1/2.4*', win=1.25, sill='99937f', y=(.28, .93), deep=.35)
T('133 East 58th Street', 'pale buff brick, paired windows', 'b0a590', '2/4.4*', **PAIR)
T('249 West 29th Street', 'buff brick with upright piers, paired windows, a white base', 'a3987f', '2/4.4*', **PAIR)
T('Johnston Building (1170 Broadway)', 'grey stone with a round corner, single windows; it was drawn brown', 'a8a294', '1/2.6*', win=1.3, y=(.24, .86), deep=.4)
T('19 West 34th Street', 'grey-buff, a grid of paired windows', 'a39d8c', '2/4.4*', **PAIR)
T('36 West 44th Street', 'pale buff, paired windows', 'b0a590', '2/4.4*', **PAIR)
T('Townsend Building (1121 Broadway)', 'a pale front with a strong grid, windows in threes', 'b3ad9e', '3/5.4*', **LOFT)
T('The Brunswick Building (225 Fifth Avenue)', 'red brick with pale stone at the foot and in the trim, under a strong cornice', '87564a', '2/4.4*', sill=LIME, **{**PAIR, 'deep': .4})
T('48 West 48th Street', 'pale buff, windows in threes', 'b0a08c', '3/5.4*', **LOFT)
T('231 West 29th Street', 'buff brick with strong upright piers above three white storeys', 'a59a84', '2/4.4*', **PAIR)
T('475 Park Avenue', 'white brick flats with single windows; it was drawn red-brown', 'c0beb6', '1/3.2*', win=1.4, y=(.28, .82), floor=3.1)
T('11 West 30th Street', 'buff brick, paired windows', '948a74', '2/4.4*', **PAIR)
T('126 West 22nd Street', 'pale grey, windows in threes', 'b0ac9e', '3/5.6*', **LOFT)
T('42 West 48th Street', 'a pale front with large windows in threes', 'b5ab9c', '3/5.6*', **LOFT)
T('240 West 40th Street', 'pale grey with deep piers, windows in threes', 'aaa596', '3/5.6*', **LOFT)
T('202 West 40th Street', 'olive-buff brick, paired windows, a white base', 'a39a80', '2/4.4*', **PAIR)
T('33 West 34th Street', 'buff, three bays of wide windows', 'a8a08e', '3/5.8*', **LOFT)
T('345 West 35th Street', 'buff brick, wide windows in threes', '9a917c', '3/5.6*', **LOFT)
T('7 West 34th Street', 'a grid of wide windows in three parts', 'a09a8a', '3/5.8*', **LOFT)
T('230 Central Park South', 'tan brick flats with single windows; it was drawn dark red', 'a8927c', '1/3.0*', win=1.4, y=(.26, .84), floor=3.0)
T('260 West 35th Street', 'a pale front with large windows in threes', 'b0ac9e', '3/5.6*', **LOFT)
T('346 Madison Avenue (Brooks Brothers)', 'four pale stone storeys, tan brick above with single windows', 'a08872', '1/2.6*', win=1.25, y=(.26, .84))
T('255 West 36th Street', 'cream brick, paired windows, a white base', 'b5b0a0', '2/4.4*', **PAIR)
T('1701 Broadway', 'pale buff brick with single windows over a pale base; it was drawn dark brown', 'b0a08c', '1/2.8*', win=1.25, y=(.26, .84), floor=3.0)
T('229 West 36th Street', 'a pale front, windows in threes', 'b8b4a8', '3/5.6*', **LOFT)
T('PENN 11', 'buff-brown brick with a dense grid of paired windows', 'a3987f', '2/4.4*', **PAIR)
T('171 West 57th Street', 'dark brown brick over a pale base, paired windows; it was drawn pale', '7d6552', '2/4.2*', **PAIR)
T('145 West 55th Street', 'brown-buff brick flats, single windows, arches at the foot', '94806a', '1/2.8*', win=1.25, y=(.26, .84), floor=3.0)
T('315 West 35th Street', 'grey-buff brick, windows in threes', '9f9a8a', '3/5.6*', **LOFT)
T('35 Irving Place', 'cream brick with an even grid of paired windows; it was drawn red', 'c0b8a4', '2/4.0*', win=1.2, gap=.3, y=(.24, .86), deep=.3, floor=4.0)
T('260 West 36th Street', 'pale grey, windows in threes', 'aaa89c', '3/5.6*', **LOFT)
T('286 Fifth Avenue', 'a narrow brown front, windows in threes', '85705a', '3/5.4*', **LOFT)
T('215 West 40th Street', 'pale grey with upright piers, paired windows; it was drawn dark brown', 'b0ac9e', '2/4.4*', **PAIR)
T('218 West 40th Street', 'a pale front, windows in threes', 'b0ac9e', '3/5.6*', **LOFT)
T('1255 Broadway', 'white terra cotta with a round corner, single windows', 'c4c0b4', '1/2.4*', win=1.25, y=(.24, .88), deep=.4)
T('29 West 35th Street', 'a pale front, windows in threes', 'b3b0a4', '3/5.6*', **LOFT)
T('122 West 36th Street', 'brown brick with white bands above a white base', '87755f', '2/4.4*', sill=LIME, **PAIR)
T('Marbridge Building', 'pale grey, an even grid of large paired windows', 'aaa89c', '2/4.4*', **PAIR)
T('31 West 34th Street (rear)', 'a grid of wide windows in three parts', 'a8a08e', '3/5.8*', **LOFT)
T('1071 Avenue of the Americas', 'grey, a grid of large windows in threes', '9a968a', '3/5.8*', **LOFT)
T('33 Irving Place', 'buff brick, windows in threes, a dark base', 'a59a80', '3/5.6*', **LOFT)
T('37 West 22nd Street', 'a white front with strong upright piers', 'bcb8ac', '2/4.4*', **{**PAIR, 'deep': .5})
T('49 West 23rd Street', 'a pale front with a grid of windows in threes', 'b3b0a4', '3/5.6*', **LOFT)
T('40 West 25th Street', 'a white front with large windows in threes', 'bcb8ac', '3/5.8*', **LOFT)
SNG = dict(win=1.25, y=(.26, .86), deep=.3)
T('40 West 35th Street', 'a pale front with bay windows over a stone base', 'b0a898', '2/4.4*', **PAIR)
T('43 West 35th Street', 'a white front, windows in threes', 'bcb8ac', '3/5.6*', **LOFT)
T('54 West 40th Street', 'a white stone front with single windows between strong piers', 'c0bcb0', '1/2.6*', **SNG)
T('308 West 58th Street', 'red brick with white stone bands and corners, a white base', '875a4c', '1/2.6*', sill=LIME, **SNG)
T('200 Madison Avenue', 'orange-tan brick with single windows wide apart', 'a5805f', '1/3.2*', **SNG)
T('500 Eighth Avenue', 'buff brick over two white storeys, windows in threes', 'a59c86', '3/5.6*', **LOFT)
T('30 West 24th Street', 'a pale front, large windows in threes, a white base', 'b3b0a4', '3/5.8*', **LOFT)
T('43 West 24th Street', 'a white front, large windows in threes', 'bcb8ac', '3/5.8*', **LOFT)
T('222 Central Park South', 'pale stone and red brick with tall studio windows', 'a89a8c', 'g3.6*', win=2.6, y=(.2, .9), deep=.3, floor=4.2)
T('35 West 35th Street', 'a grey front, windows in threes', '9a968a', '3/5.6*', **LOFT)
T('43 West 36th Street', 'a grey-brown front, windows in threes', '8f8676', '3/5.6*', **LOFT)
T('236 Fifth Avenue', 'pale stone, an even grid of paired windows', 'b8b2a2', '2/4.2*', **PAIR)
T('133 West 21st Street', 'a brown-grey front with upright piers, windows in threes', '857a6a', '3/5.6*', **LOFT)
T('242 West 36th Street', 'grey-buff brick, windows in threes, a pale base', '9f9a8a', '3/5.6*', **LOFT)
T('43 West 32nd Street', 'a pale front, paired windows', 'aaa698', '2/4.4*', **PAIR)
T('Spero Building (19 West 21st Street)', 'strong upright piers with windows in threes between', '9a968a', '3/5.6*', **{**LOFT, 'deep': .5})
T('Hotel Breslin (1186 Broadway)', 'red-brown brick with a cut corner and single windows', '80584a', '1/2.6*', **SNG)
T('Union Exchange Bank (162 Fifth Avenue)', 'pale stone with a grid of large windows under a wide cornice', 'b5b0a2', '3/5.6*', **LOFT)
T('348 West 36th Street', 'bands of windows between pale bands', 'b0aa9a', 'b1.5*', **BAND)
T('148 West 23rd Street', 'a pale front, paired windows; the side wall is blank', 'b3ae9e', '2/4.4*', **PAIR)
T('29 West 30th Street', 'a buff front, windows in threes', 'a59c86', '3/5.6*', **LOFT)
T('30 West 26th Street', 'a buff front, windows in threes', 'a8a08c', '3/5.6*', **LOFT)
T('256 West 36th Street', 'a grey front, wide windows in three parts', '9a988e', '3/5.8*', **LOFT)
T('132 West 36th Street', 'tan brick with paired windows over a tall pale base', 'a3957c', '2/4.4*', **PAIR)
T('267 Fifth Avenue', 'a narrow grey front, windows in threes', '8f8c80', '3/5.4*', **LOFT)
T('34 West 27th Street', 'a buff front, windows in threes between piers', 'a39a84', '3/5.6*', **LOFT)
T('108 West 25th Street', 'a narrow pale front with one wide window bay', 'b3ae9e', '3/5.8*', **LOFT)
T('127 West 43rd Street', 'a pale front with single windows', 'b0a898', '1/2.6*', **SNG)
T('140 West 22nd Street', 'a white front, wide windows in three parts', 'bcb8ac', '3/5.8*', **LOFT)
T('130 West 25th Street', 'a white front, wide windows in three parts', 'bcb8ac', '3/5.8*', **LOFT)
T('138 West 25th Street', 'a white front, wide windows in three parts', 'c0bcb0', '3/5.8*', **LOFT)
T('305 West 57th Street', 'pale buff brick with a dense grid of single windows', 'b0a896', '1/2.8*', win=1.25, y=(.26, .84), floor=3.0)
T('Mercantile Building (48 West 21st Street)', 'a grey front, windows in threes between piers', '8f8c80', '3/5.6*', **LOFT)
T('19 West 24th Street', 'a white front, wide windows in three parts', 'bcb8ac', '3/5.8*', **LOFT)


# ---- Job 200 (round six): the buildings one sees first from the opening view, the skyline buttons and the great squares, which still wore a front by type.
# Each gets its own foot, rhythm, material and crown band. Written from memory of the building and, where the lot has one, the city's 1980s tax photograph (looking only).
# Nothing here is measured: heights of feet and crowns, widths and tones are by eye. A building re-clad after the photograph is drawn as memory has it today.
def G(name, seen, wall, layout, foot=None, crown=None, guess='heights of foot and crown band, widths, tones', sides='*', floor=3.9, tax=False, **o):
    """A tower in three zones: foot (metres, or a whole zone), body, crown band (metres, colour) without windows where the machines are."""
    if 'sill' in o: o['sill'] = soft(o['sill'])
    zones = [foot if isinstance(foot, tuple) else (foot, 'keep')] if foot else []
    zones.append((-crown[0] if crown else 999, layout, o))
    if crown: zones.append((999, 'solid', dict(wall=soft(crown[1]))))
    F(name, (X if tax else M) + seen, guess, soft(wall), [(sides, zones)], floor=floor, sparse=True)


def lobby(h, pier=1.2, glass=5.0, colour=None, **o):
    """A tall glass foot between piers."""
    d = dict(floor=h, y=(.02, .94), deep=.8, glass='1c2226', **o)
    if colour: d['wall'] = d['sill'] = colour
    return (h, f'P{pier} g{glass}*', d)


DARK = dict(win=1.2, y=(.3, .97), deep=.15, vary=.4)
G('One Astor Plaza', 'dark glass between black metal uprights, pale stone shafts at the ends and a crown of pale stone fins; signs at the foot', '2e3134', '1/1.5*', foot=16, crown=(9, 'b3afa5'), sill='1e2023', **DARK)
G('1095 Avenue of the Americas (Salesforce Tower)', 'the glass skin it got in 2007: blue-green glass from edge to edge, a tall glass foot', '6f8a86', 'b1.5*', foot=lobby(12, .6, 4.5), sill='587370', glass='36524f', y=(.1, .98), deep=.05, shine=.5, floor=4.0)
G('41 Madison Avenue', 'a slab of dark bronze glass and metal, the same from the plaza to the top; a tall recessed foot on columns', '2a2623', '1/1.5*', foot=lobby(10, 1.0, 6.5), crown=(7, '262220'), sill='201c1a', tax=True, **DARK)
G('Equitable Building (120 Broadway)', 'pale grey stone and terra cotta, windows in pairs in an even grid; four storeys of giant pilasters at the foot, a colonnade under the cornice', 'a8a498', '2/5.2*', foot=16, win=1.3, gap=.5, y=(.24, .84), tax=True)
FRONTS[-1]['fronts'][0][1][-1:] = [(-14, '2/5.2*', dict(win=1.3, gap=.5, y=(.24, .84))), (999, '1/5.2*', dict(win=2.4, floor=10, y=(.1, .9), deep=.7))]
G('888 Seventh Avenue', 'a dark tower: black brick piers and bronze glass in upright strips', '25272a', '1/1.6*', foot=lobby(9, 1.2, 5.2), crown=(8, '222426'), sill='1a1c1f', **{**DARK, 'win': 1.0})
G('1166 Avenue of the Americas', 'black glass and black stone, thin uprights, a slab without steps', '26282a', '1/1.5*', foot=lobby(10, 1.0, 5.0), crown=(6, '202224'), sill='1c1e20', **DARK)
G('45 Broadway', 'tan stone with level bands of windows; a glass foot two storeys high', 'a08f7a', 'b1.5*', foot=lobby(9), crown=(5, 'a08f7a'), sill='2c3236', y=(.42, .92), deep=.1)
G('1185 Avenue of the Americas (Stevens Tower)', 'dark glass in a dark frame, heavy dark columns at the foot', '232425', '1/1.6*', foot=lobby(11, 1.4, 6.4), crown=(8, '1e1f20'), sill='1a1b1c', tax=True, **DARK)
G('1133 Avenue of the Americas', 'a close grid of pale concrete frames with a window deep in each, darker glass storeys at the foot', 'a7a39a', '1/1.6*', foot=lobby(12, 1.1, 4.8, '4a4c4e'), crown=(6, 'a7a39a'), win=1.1, y=(.3, .9), deep=.5, tax=True)
G('One Exchange Plaza', 'brown brick with level bands of windows, cut corners', '8a6a58', 'b1.6*', foot=lobby(8, 1.6, 4.8), crown=(5, '8a6a58'), sill='2c3236', y=(.42, .92), deep=.1)
G('1155 Avenue of the Americas', 'polished black stone with square windows in an even grid, corners cut off', '1c1c1e', '1/1.6*', foot=lobby(9, 1.2, 4.4), win=1.1, y=(.3, .86), deep=.2, tax=True)
G('622 Third Avenue (Grand Central Plaza)', 'level bands of dark glass and dark grey panels', '454a4e', 'b1.6*', foot=lobby(9), crown=(8, '3c4144'), sill='303438', y=(.38, .95), deep=.1, tax=True)
G('1500 Broadway', 'dark glass and dark metal, level lines stronger than upright ones; signs at the foot', '2c2b29', 'b1.5*', foot=15, crown=(7, '252422'), sill='1c1c1a', y=(.36, .96), deep=.1, tax=True)
G('120 Park Avenue', 'grey granite; at the foot a portico of massive square piers four storeys high with deep dark openings', '8a8983', 'keep', foot=(15, 'P3.0 g5.5*', dict(floor=15, y=(0, .93), deep=1.2, glass='14181a')), tax=True)
G('330 Madison Avenue', 'the blue glass skin it got in 2012, from edge to edge', '6f8088', 'b1.5*', foot=lobby(9, .6, 4.5), sill='5a6a72', glass='34444c', y=(.12, .98), deep=.05, shine=.5)
G('Two Grand Central Tower', 'level bands of silver metal and glass that run round a rounded corner; tall round columns at the foot', 'b4b6b6', 'b1.5*', foot=lobby(12, 1.4, 5.0), crown=(6, 'b4b6b6'), sill='8d9092', y=(.42, .9), deep=.1, tax=True)
G('40 Broad Street', 'pale tan stone with level bands of glass', '9c9080', 'b1.5*', foot=lobby(9), crown=(5, '9c9080'), sill='2e3438', y=(.4, .93), deep=.1, tax=True)
G('The Sheffield', 'a red-brown brick tower striped upright: brick piers and dark strips of windows from the base to the top', '7a4e3c', '1/3.4*', crown=(6, '7a4e3c'), win=1.7, sill='2a2c2e', y=(.2, .98), deep=.3, floor=2.9, tax=True)
G('1 Battery Park Plaza', 'dark green-grey glass between bronze uprights', '55524b', '1/1.5*', foot=lobby(10, 1.0, 5.0), crown=(7, '4a4741'), sill='3c3a36', tax=True, **{**DARK, 'win': 1.15})
G('45 Wall Street', 'white brick with single windows, plain', 'bdb9ae', '1/2.8*', foot=8, win=1.6, y=(.3, .82), deep=.2, floor=3.1, tax=True)
G('1250 Broadway', 'pale metal uprights close together with dark glass between, a lower block with a wider grid at the foot', 'a9aaa6', '1/1.5*', foot=lobby(9), crown=(7, '9c9d99'), win=.75, sill='2e3134', y=(.12, .98), deep=.3, tax=True)
G('11 Wall Street', 'pale stone, single windows; tall arched windows at the foot', 'b5b1a6', '1/2.6*', foot=(14, '1/5.2*', dict(win=2.6, floor=7, y=(.1, .9), deep=.6)), win=1.3, y=(.24, .84), tax=True)
G('Madison Green (5 East 22nd Street)', 'a tan-pink brick apartment tower, windows in pairs', '9a7f6c', '2/4.2*', win=1.3, gap=.15, y=(.3, .86), floor=2.9)
G('2 Broadway', 'the green glass skin of 1999 with level metal bands; the block steps back at the top', '6a7c76', 'b1.5*', foot=lobby(9), crown=(6, '8a9590'), sill='56665f', glass='324640', y=(.14, .97), deep=.05, shine=.4, floor=4.0)
G('55 Broad Street', 'a dark slab of grey-black glass and metal', '3a3d3e', '1/1.5*', foot=lobby(9), crown=(6, '303233'), sill='2a2c2d', tax=True, **DARK)
G('5 East 42nd Street (Emigrant Savings Bank)', 'a dark bronze grid of windows inside a pale frame, a banking hall at the foot', '3a3836', '1/1.5*', foot=10, win=1.1, y=(.25, .95), deep=.3, sill='2a2826', tax=True)
G('1754 Broadway', 'a dark brown brick apartment tower with wide windows in a grid', '5e4a3e', '1/3.0*', win=2.0, y=(.3, .9), floor=2.9, tax=True)
G('90 Washington Street', 'blue glass panels in upright fields framed by thin white lines', 'c8c8c4', '4/6.4*', foot=lobby(7), win=1.45, gap=.1, sill='3e4c56', glass='2c3a44', y=(.1, .98), deep=.1, floor=3.6, tax=True)
G('32 Broadway', 'grey stone and brick, single windows in an even grid above a rusticated foot', '8f8a80', '1/2.4*', foot=12, win=1.2, y=(.24, .84), tax=True)
G('50 Broad Street', 'pale limestone, windows in pairs', 'b0ab9e', '2/4.8*', foot=10, win=1.3, gap=.4, y=(.24, .84), tax=True)
G('79 Fifth Avenue', 'a white stone and brick loft building: five rusticated storeys, windows in threes between piers', 'bdb8ab', '3/6.0*', tax=True, **LOFT)
G('1560 Broadway', 'pale buff brick with single windows; signs at the foot', 'b0a590', '1/2.4*', foot=14, win=1.2, y=(.26, .84), tax=True)
G('150 Broadway (Westinghouse Building)', 'brown brick above three storeys of limestone, single windows', '7a6450', '1/2.6*', foot=(13, '1/2.6*', dict(wall=LIME, win=1.5, y=(.18, .88), deep=.4)), win=1.25, y=(.26, .84), tax=True)
G('5 Hanover Square', 'level white bands with dark glass between', 'c4c2ba', 'b1.5*', foot=lobby(8), crown=(5, 'c4c2ba'), sill='3a4044', y=(.4, .92), deep=.1, tax=True)
G('One Penn Plaza', 'a dark slab: close upright ribs of black metal and grey glass, dark bands without windows where it steps', '2c2d2f', '1/1.4*', foot=lobby(10, 1.2, 5.6), crown=(8, '242527'), sill='1e1f21', tax=True, **{**DARK, 'win': 1.05})
G('25 West 43rd Street', 'a tall narrow front of orange-buff brick above a limestone foot, single windows', 'b08a62', '1/2.4*', foot=(11, '1/2.4*', dict(wall=LIME, win=1.4, y=(.18, .88), deep=.4)), win=1.2, y=(.26, .84), tax=True)
G('One Western Union International Plaza', 'the Whitehall Building: a rusticated limestone foot six storeys high, red brick with stone stripes above, stone again for the top storeys', '8c5a48', '1/2.6*', foot=(22, '1/2.6*', dict(wall=LIME, win=1.3, y=(.2, .86), deep=.4)), win=1.25, y=(.26, .84), tax=True)
FRONTS[-1]['fronts'][0][1][-1:] = [(-14, '1/2.6*', dict(win=1.25, y=(.26, .84))), (999, '1/2.6*', dict(wall=LIME, win=1.4, y=(.2, .88), deep=.4))]
G('Paramount Plaza (1633 Broadway)', 'a broad dark slab of bronze-black glass and metal behind a sunken plaza', '2a2b2c', '1/1.6*', foot=lobby(12, 1.4, 6.6), crown=(9, '222324'), sill='1c1d1e', **DARK)
G('529 Fifth Avenue', 'a grid of grey metal with large dark panes', '8a8c8c', '1/1.5*', foot=lobby(8), win=1.2, y=(.3, .96), sill='3a3d40', deep=.15, tax=True)
G('386 Park Avenue South', 'buff brick with single windows in an even grid, a white foot two storeys high with large windows', 'a89678', '1/2.6*', foot=(8.5, '1/4.4*', dict(wall='c8c4b8', win=3.0, floor=4.25, y=(.12, .9), deep=.4)), win=1.3, y=(.26, .84), tax=True)
G('274 Madison Avenue', 'tan brick with strong piers, windows in pairs with dark spandrels', '9c8c74', '2/4.4*', sill='6a5e50', tax=True, **PAIR)
G('1345 Avenue of the Americas', 'a dark bronze glass slab, thin uprights, a tall glass foot behind the plaza', '2e2a28', '1/1.5*', foot=lobby(12, 1.2, 6.0), crown=(9, '262220'), sill='1c1a19', tax=True, **DARK)
G('77 Fifth Avenue', 'level white slabs with green glass between, floor after floor', 'c0c0ba', 'b1.6*', sill='3a4a48', glass='2c403c', y=(.25, .97), deep=.3, floor=3.0, tax=True)
G('919 Third Avenue', 'a slab of brown-black glass and dark metal', '2a2b2d', '1/1.4*', foot=lobby(10, 1.2, 5.6), crown=(8, '222325'), sill='1e1f20', **DARK)
G('The Roosevelt Hotel', 'brown brick above three limestone storeys with arched windows; single windows; stone again under the cornice', '9a8468', '1/2.4*', foot=(14, '1/4.8*', dict(wall=LIME, win=2.4, floor=7, y=(.1, .9), deep=.6)), win=1.15, y=(.26, .84), floor=3.2, tax=True)
FRONTS[-1]['fronts'][0][1][-1:] = [(-7, '1/2.4*', dict(win=1.15, y=(.26, .84))), (999, '1/2.4*', dict(wall=LIME, win=1.2, y=(.2, .86), deep=.4))]
G('Hotel Edison', 'buff brick with upright piers and darker spandrels, single windows', 'a89880', '1/2.8*', foot=10, win=1.2, sill='8a7a64', y=(.28, .92), floor=3.0)
G('6 East 45th Street', 'pale grey-white brick with single windows', 'bab6ac', '1/2.6*', win=1.2, y=(.26, .84), tax=True)
G('132 West 31st Street', 'a pale grey loft front, windows in threes with dark spandrels', 'b3ae9e', '3/5.6*', sill='6e6a62', tax=True, **LOFT)
G('210 Central Park South', 'tan brick with balconies running across the front floor after floor', 'a8987c', 'b1.6*', sill='3a3a38', y=(.34, .97), deep=.5, vary=.4, floor=2.9, tax=True)
G('1301 Avenue of the Americas', 'a dark grid of grey-black metal frames with glass deep in each', '3a3c3e', '1/1.8*', foot=lobby(11, 1.4, 5.8), crown=(9, '303234'), sill='26282a', tax=True, **{**DARK, 'deep': .4})
G('180 Maiden Lane', 'a tower of dark blue-green glass in level bands above a tall glass hall', '3e5250', 'b1.5*', foot=lobby(14, .8, 6.0), sill='34474a', glass='2a3f42', y=(.12, .98), deep=.05, shine=.5, tax=True)
G('600 Third Avenue', 'a dark grey slab with close uprights', '3c3c3e', '1/1.5*', foot=lobby(9), crown=(7, '323234'), sill='2a2a2c', tax=True, **DARK)
G('79 Madison Avenue', 'tan brick with single windows above three storeys of white terra cotta with arched show windows', 'a08e70', '1/2.3*', foot=(13, '1/4.6*', dict(wall='c8c2b2', win=2.6, floor=6.5, y=(.1, .9), deep=.5)), win=1.2, y=(.26, .84), tax=True)
G('48 West 37th Street', 'a grey loft front, windows in threes', 'a0988a', '3/5.6*', tax=True, **LOFT)
G('520 Madison Avenue', 'polished red-brown granite with square windows in a grid, a sloping glass foot', '6f4f42', '1/1.6*', foot=lobby(10), crown=(6, '6f4f42'), win=1.1, y=(.26, .84), deep=.2, tax=True)
G('22 West 32nd Street', 'a pale stone loft front, wide windows in three parts, dark spandrels', 'c0bcb0', '3/5.8*', sill='77736b', tax=True, **LOFT)
G('381 Park Avenue South', 'grey-buff brick with single windows above three rusticated limestone storeys with arches', '8f8678', '1/2.5*', foot=(13, '1/5.0*', dict(wall=LIME, win=2.6, floor=6.5, y=(.1, .9), deep=.5)), win=1.25, y=(.26, .84), tax=True)
G('Thurgood Marshall Courthouse', 'grey granite: a colonnade four storeys high at the foot, a square tower with single windows above', 'b0ada4', '1/2.7*', foot=(20, '1/4.6*', dict(win=2.2, floor=16, y=(.1, .9), deep=1.0)), win=1.2, y=(.24, .84), tax=True)
G('49 West 38th Street', 'a tan loft front with a white foot, windows in threes', 'a39a84', '3/5.6*', tax=True, **LOFT)
G('6 West 32nd Street', 'a pale grey loft front, windows in threes', 'a8a498', '3/5.6*', tax=True, **LOFT)
G('147 West 35th Street', 'a pale buff loft front with piers, windows in threes', 'b0a68e', '3/5.6*', tax=True, **LOFT)
G('13 West 37th Street', 'a grey-buff loft front, windows in threes', 'a09684', '3/5.6*', tax=True, **LOFT)
G('151 West 46th Street', 'grey-tan brick with windows in pairs', 'a09482', '2/4.4*', tax=True, **PAIR)
G('330 West 58th Street', 'a white brick apartment house with wide windows in an even grid', 'bdb9ae', '1/3.3*', win=2.0, y=(.34, .84), floor=2.8, tax=True)
G('860 Sixth Avenue', 'yellow-tan glazed brick with level bands of windows', 'a89c78', 'b1.6*', sill='33383b', y=(.4, .9), deep=.1, tax=True)
G('41 Broad Street', 'a curved limestone front with single windows, tall arched openings at the foot', 'b3aea2', '1/2.8*', foot=(10, '1/5.6*', dict(win=2.6, floor=10, y=(.1, .9), deep=.6)), win=1.2, y=(.24, .84), tax=True)
G('American Stock Exchange (86 Trinity Place)', 'smooth limestone: five tall windows of the trading floor at the foot, a plain grid of small windows above', 'b5b0a4', '1/2.6*', foot=(17, '1/3.4*', dict(win=1.6, floor=13, y=(.1, .92), deep=.7)), win=1.1, y=(.26, .82), tax=True)
G('286 Park Avenue South', 'pale grey brick with single windows above a stone foot with arches', 'b8b4a8', '1/2.2*', foot=(9, '1/4.4*', dict(wall=LIME, win=2.4, floor=9, y=(.1, .9), deep=.5)), win=1.2, y=(.26, .84), tax=True)
G('126 Fifth Avenue', 'tan brick with windows in pairs above a rusticated stone foot', 'a8987e', '2/4.4*', foot=11, tax=True, **PAIR)
G('29 West 38th Street', 'a pale loft front, windows in threes', 'c0bcb0', '3/5.6*', tax=True, **LOFT)
G('1 West 39th Street', 'a buff loft front, windows in threes', 'a89c84', '3/5.6*', tax=True, **LOFT)
G('145 West 45th Street', 'pale terra cotta, windows in pairs', 'b8b2a4', '2/4.4*', tax=True, **PAIR)
G('15 West 36th Street', 'a grey loft front, windows in threes', 'a09a8c', '3/5.6*', tax=True, **LOFT)
G('810 Seventh Avenue', 'pale concrete uprights close together with dark glass between', 'b8b4aa', '1/1.6*', foot=lobby(10), crown=(8, 'b8b4aa'), win=.75, sill='3a3d40', y=(.15, .98), deep=.4, tax=True)
G('125 West 45th Street', 'pale buff brick with single windows', 'b0a894', '1/2.4*', tax=True, **SNG)
G('326 Fifth Avenue', 'grey-tan brick, windows in pairs in an even grid', 'a09886', '2/4.2*', tax=True, **PAIR)
G('120 Fourth Avenue', 'a white brick apartment house with wide windows and balconies', 'c2beb4', '1/3.1*', win=1.9, y=(.34, .84), floor=2.8, tax=True)
G('49 West 37th Street', 'a tan loft front with strong piers, windows in threes', 'a8987c', '3/5.6*', tax=True, **LOFT)
G('358 Fifth Avenue', 'a pale front under a wide cornice, windows in threes', 'bcb8ac', '3/5.6*', tax=True, **LOFT)
G('399 Park Avenue', 'the silver metal and glass skin it got about 2018: close uprights, a block with a slab rising from it', '9a9f9c', '1/1.5*', foot=lobby(9), crown=(8, '8e9390'), win=.9, sill='6a7370', y=(.3, .95), deep=.2)
G('109 Fifth Avenue', 'a pale grey stone front, richly worked, windows in pairs', 'b8b6ac', '2/4.6*', tax=True, **PAIR)
G('825 Third Avenue', 'a dark grey grid of metal and glass', '4a5256', '1/1.6*', foot=lobby(9), crown=(7, '40474a'), sill='363c40', tax=True, **DARK)
G('90 Trinity Place', 'a white frame with dark square windows in an even grid, a blank shaft at the corner', 'c4c2ba', '1/2.2*', foot=lobby(8), win=1.4, y=(.3, .8), deep=.4, tax=True)
G('1411 Broadway', 'pale concrete fins close together from the plaza to the top, dark glass between', 'b0aa9c', '1/1.6*', foot=lobby(10), crown=(8, 'b0aa9c'), win=.75, sill='3a3a38', y=(.1, .98), deep=.5, tax=True)
G('366 Madison Avenue', 'dark brown brick with single windows above four storeys of limestone', '6e5e50', '1/2.4*', foot=(15, '1/2.4*', dict(wall=LIME, win=1.4, y=(.18, .88), deep=.4)), win=1.2, y=(.26, .84), tax=True)
G('76 Madison Avenue', 'tan brick above a pale foot, windows in pairs', 'a8987e', '2/4.4*', tax=True, **PAIR)
G('650 Fifth Avenue', 'level bands of brown granite and dark glass', '8c7868', 'b1.6*', foot=lobby(9), crown=(6, '8c7868'), sill='2c2c2c', y=(.42, .9), deep=.15)
G('The Sovereign', 'white uprights from the ground to the top with dark strips of windows and balconies between', 'c8c6be', '1/3.4*', win=1.7, sill='34383a', y=(.1, .98), deep=.4, floor=2.9, tax=True)
G('The Excelsior', 'pale uprights with dark strips of windows and balconies between', 'bcb9b2', '1/3.4*', win=1.7, sill='3a3634', y=(.1, .98), deep=.4, floor=2.9, tax=True)
G('1330 Avenue of the Americas', 'a dark glass tower with dark uprights', '2c2c2c', '1/1.5*', foot=lobby(9), crown=(7, '242424'), sill='1e1e1e', tax=True, **DARK)
G('92 Fifth Avenue', 'a white brick apartment house with wide windows', 'c4c0b6', '1/3.3*', win=1.9, y=(.32, .82), floor=3.0, tax=True)
G('Architects & Designers Building', 'pale concrete uprights with narrow windows between', 'b4b0a8', '1/1.6*', win=1.0, y=(.26, .9), deep=.4, tax=True)
G('900 Third Avenue', 'level bands of silver metal and dark glass, a slanted top', 'b0b2b2', 'b1.5*', foot=lobby(10), crown=(6, 'b0b2b2'), sill='8a8d8f', y=(.42, .94), deep=.1, tax=True)
G('29 West 36th Street', 'a grey loft front, windows in threes', 'a39d8f', '3/5.6*', tax=True, **LOFT)
G('137 Fourth Avenue', 'a cream brick apartment house with single wide windows', 'bdb294', '1/3.8*', win=1.6, y=(.32, .82), floor=2.8, tax=True)
G('421 Seventh Avenue', 'buff brick with piers, windows in threes', 'a8987a', '3/5.6*', tax=True, **LOFT)
G('304 Park Avenue South', 'a pale stone loft building under a wide cornice, windows in threes in an even grid', 'c2beb2', '3/5.6*', tax=True, **LOFT)
G('Park Lane Hotel', 'pale limestone uprights with narrow strips of windows between, arches at the top', 'c0b8a8', '1/2.6*', foot=9, win=1.3, sill='6a665e', y=(.2, .95), deep=.4, floor=3.1, tax=True)
G('Annin Building (85 Fifth Avenue)', 'a pale stone front with windows in pairs', 'b8b4a8', '2/4.4*', tax=True, **PAIR)
G('387 Park Avenue South', 'a pale grey loft front, windows in threes', 'b4b0a4', '3/5.6*', tax=True, **LOFT)
G('230 Park Avenue South', 'a white loft front, windows in threes', 'c0bcb0', '3/5.6*', tax=True, **LOFT)
G('1 West 34th Street', 'a curtain wall of green glass and metal in level bands', '5a6e68', 'b1.5*', sill='485a55', glass='2c3e3a', y=(.3, .95), deep=.1, tax=True)
G('3 West 35th Street', 'a buff loft front, windows in threes', 'a39a80', '3/5.6*', tax=True, **LOFT)
for _n in ('Manhattan Plaza, west tower', 'Manhattan Plaza, east tower'):
    G(_n, 'a red-brown brick slab with stacks of balconies and wide windows', '8a5e4e', '1/2.9*', crown=(5, '8a5e4e'), win=1.6, sill='5e4238', y=(.3, .9), floor=2.9, tax=True)
G('116 East 27th Street', 'a grey-buff loft front, windows in threes', '9c9684', '3/5.6*', tax=True, **LOFT)
G('104 East 25th Street', 'a grey brick loft front, windows in threes', 'a09a8e', '3/5.6*', tax=True, **LOFT)
G('345 Park Avenue South', 'a pale grey loft building with a white foot, windows in threes', 'b4b0a4', '3/5.6*', tax=True, **LOFT)
G('16 West 36th Street', 'a pale grey loft front, windows in threes', 'bab6ac', '3/5.6*', tax=True, **LOFT)
G('44 Beaver Street', 'pale grey brick with single windows', 'b0ac9e', '1/2.6*', tax=True, **SNG)
G('31 East 28th Street', 'a tan loft front with strong piers, windows in threes', 'a8987c', '3/5.6*', tax=True, **LOFT)
G('134 West 37th Street', 'a buff loft front, windows in threes', 'a89c80', '3/5.6*', tax=True, **LOFT)
G('130 East 40th Street', 'pale buff brick with single windows above a stone foot', 'b8b0a0', '1/2.6*', foot=9, tax=True, **SNG)
G('268 Park Avenue South', 'buff brick above three white storeys, windows in pairs', 'a89a7c', '2/4.4*', foot=11, tax=True, **PAIR)
G('48 West 38th Street', 'a tan loft front, windows in threes', 'a09478', '3/5.6*', tax=True, **LOFT)
G('909 Third Avenue', 'a pale concrete tower of deep square coffers with a window in each, above a brick post office', 'b8b4a8', '1/1.6*', foot=14, win=1.0, y=(.25, .9), deep=.6)
G('450 Park Avenue', 'black stone and dark glass, wide windows with rounded corners', '26282a', '1/2.2*', foot=lobby(8), crown=(6, '202224'), win=1.7, y=(.15, .92), deep=.3, sill='1c1e20')
G('88 Pine Street (Wall Street Plaza)', 'a white metal frame, level and upright alike, with one great pane in each field', 'd0d0cc', '4/8.4*', foot=lobby(7, .6, 7.8), win=1.95, gap=.05, glass='303a40', y=(.28, .97), deep=.3)
G('860 & 866 United Nations Plaza', 'twin slabs of dark bronze glass on a common base', '3a332c', '1/1.5*', crown=(5, '302a24'), sill='2a2520', **DARK)
G('100 Wall Street', 'level bands of pale grey metal and dark glass', 'b8b8b4', 'b1.5*', foot=lobby(8), crown=(5, 'b8b8b4'), sill='3a4044', y=(.4, .92), deep=.1)
G('7 Hanover Square', 'red-brown brick with windows in pairs above a pale stone foot', '7a5446', '2/4.4*', foot=(12, '2/4.4*', dict(wall='b0a898', win=1.4, gap=.25, y=(.2, .88), deep=.4)), **PAIR)
G('77 Water Street', 'a smooth box of glass and pale metal in level bands, raised on columns', 'a8acac', 'b1.5*', foot=lobby(8, .8, 6.0), sill='7c8082', y=(.3, .96), deep=.05, shine=.3)
G('866 Third Avenue', 'level bands of silver metal and dark glass', 'a8aaaa', 'b1.5*', foot=lobby(8), crown=(6, 'a8aaaa'), sill='808486', y=(.42, .93), deep=.1)
G('1370 Avenue of the Americas', 'dark bronze-black glass, corners cut off', '2a2826', '1/1.5*', foot=lobby(9), crown=(7, '222020'), sill='1c1a19', **DARK)
G('475 Park Avenue South', 'a pale concrete tower, a close grid of frames with a window in each', 'b4b0a6', '1/1.7*', foot=lobby(8), crown=(6, 'b4b0a6'), win=1.15, y=(.28, .9), deep=.5)
# job 200, further groups (after 21:30 UTC): the next most seen, all from the tax photograph
G('169 West 48th Street', 'dark brick with single windows in an even grid', '6a5a4e', '1/2.4*', tax=True, **SNG)
G('222 Park Avenue South', 'a grey stone loft building, windows in threes', '8a877c', '3/5.6*', tax=True, **LOFT)
G('MacIntyre Building (874 Broadway)', 'a pale, richly worked front with windows in pairs', 'b0ac9e', '2/4.4*', tax=True, **PAIR)
G('437 Fifth Avenue', 'pale grey stone above a white foot, windows in pairs', 'a8a294', '2/4.4*', tax=True, **PAIR)
G('233 Park Avenue South', 'red-brown brick with single windows above four storeys of white stone with tall piers', '8a5c48', '1/2.6*', foot=(15, '1/3.0*', dict(wall='c4c0b4', win=1.8, floor=7.5, y=(.08, .9), deep=.5)), win=1.3, y=(.26, .84), tax=True)
G('120 East 23rd Street', 'a white loft front, wide windows in three parts', 'c2beb2', '3/5.8*', tax=True, **LOFT)
G('20 West 37th Street', 'a pale loft front with piers, windows in threes', 'b8b2a2', '3/5.6*', tax=True, **LOFT)
G('320 Fifth Avenue', 'pale buff stone and brick, windows in pairs', 'b0a890', '2/4.4*', tax=True, **PAIR)
G('12 West 32nd Street', 'a grey loft front over a great arch at the foot, windows in threes', 'a8a69c', '3/5.6*', tax=True, **LOFT)
G('5 West 37th Street', 'a buff loft front, windows in threes', 'a89c84', '3/5.6*', tax=True, **LOFT)
G('2 West 13th Street', 'buff brick with windows in pairs above a stone foot', 'a8987a', '2/4.4*', tax=True, **PAIR)
G('40 West 37th Street', 'a pale loft front, windows in threes', 'bab4a6', '3/5.6*', tax=True, **LOFT)
G('329 Park Avenue South', 'a grey loft front with large windows in threes', 'a09c90', '3/5.6*', tax=True, **LOFT)
G('66 Madison Avenue', 'grey-buff brick with single windows above a stone foot', 'a09684', '1/2.4*', foot=9, tax=True, **SNG)
G('115 West 45th Street', 'white terra cotta, windows in threes between piers', 'c4c0b4', '3/5.6*', tax=True, **LOFT)
G('114 Liberty Street', 'a grey front with windows in pairs above arches', 'a8a498', '2/4.4*', tax=True, **PAIR)
G('372 Fifth Avenue', 'pale grey-buff, wide windows in threes', 'b4ae9e', '3/5.6*', tax=True, **LOFT)
G('112 West 44th Street', 'a close grid of pale concrete frames with a window in each', 'a7a39a', '1/1.6*', foot=lobby(9, 1.1, 4.8, '4a4c4e'), win=1.1, y=(.3, .9), deep=.5, tax=True)
G('1350 Avenue of the Americas', 'dark glass between dark upright ribs', '2e3034', '1/1.5*', foot=lobby(9), crown=(7, '26282b'), sill='1e2023', tax=True, **DARK)
G('14 West 17th Street', 'a pale loft front, windows in threes', 'b8b4a8', '3/5.6*', tax=True, **LOFT)
G('28 West 38th Street', 'a grey-buff loft front, windows in threes', 'a8a290', '3/5.6*', tax=True, **LOFT)
G('84 Fifth Avenue', 'grey stone with windows in pairs, arches under the cornice', '9c9a90', '2/4.4*', tax=True, **PAIR)
G('15 West 38th Street', 'a buff loft front, windows in threes', 'a89c84', '3/5.6*', tax=True, **LOFT)
G('The Guilford (140 East 46th Street)', 'red-brown brick with single windows', '8a5e4c', '1/2.4*', tax=True, **{**SNG, 'floor': 3.0})
G('115 West 30th Street', 'a pale grey loft front above a white foot, windows in threes', 'b0ac9e', '3/5.6*', tax=True, **LOFT)
G('600 Lexington Avenue', 'blue-grey glass and metal in level bands', '7c8890', 'b1.5*', foot=lobby(9), sill='5c6870', glass='34444e', y=(.3, .96), deep=.05, shine=.3, tax=True)
G('1 West 37th Street', 'grey-buff, windows in pairs', 'a8a090', '2/4.4*', tax=True, **PAIR)
G('35 West 37th Street', 'a buff loft front, windows in threes', 'a89c82', '3/5.6*', tax=True, **LOFT)
G('5 East 38th Street', 'a white loft front, windows in threes', 'c2beb4', '3/5.6*', tax=True, **LOFT)
G('39 West 38th Street', 'a pale grey loft front, windows in threes', 'b4b0a4', '3/5.6*', tax=True, **LOFT)
G('14 West 33rd Street', 'tan brick, windows in pairs in an even grid', 'a08e6e', '2/4.4*', tax=True, **PAIR)
G('16 West 39th Street', 'a grey brick loft front, windows in threes', '9a968a', '3/5.6*', tax=True, **LOFT)
G('Tower 56', 'brown granite with level bands of dark glass, a slender tower', '6a5044', 'b1.5*', foot=lobby(8), sill='2a2a2a', y=(.4, .9), deep=.15)
G('36 West 37th Street', 'a pale grey loft front with piers, windows in threes', 'b0aca0', '3/5.6*', tax=True, **LOFT)
G('40 West 45th Street', 'red brick with single windows above three storeys of limestone', '8a4e3a', '1/2.6*', foot=(11, '1/2.6*', dict(wall=LIME, win=1.3, y=(.2, .86), deep=.4)), tax=True, **{**SNG, 'floor': 3.1})
G('15 West 44th Street', 'a pale loft front, windows in threes', 'b8b4a8', '3/5.6*', tax=True, **LOFT)
G('16 West 32nd Street', 'a white stone front, windows in threes', 'c4c2b8', '3/5.6*', tax=True, **LOFT)
G('200 Water Street', 'level bands of dark glass and black metal', '2c3034', 'b1.5*', foot=lobby(9), sill='1e2226', y=(.35, .96), deep=.1, tax=True)
G('35 West 36th Street', 'a grey loft front, windows in threes', 'a09c90', '3/5.6*', tax=True, **LOFT)
G('25 West 36th Street', 'a grey loft front, windows in threes', 'a8a498', '3/5.6*', tax=True, **LOFT)
G('19 West 36th Street', 'a grey-buff loft front, windows in threes', 'a8a08c', '3/5.6*', tax=True, **LOFT)
G('12 West 17th Street', 'a white loft front, windows in threes', 'c0bcb0', '3/5.6*', tax=True, **LOFT)
G('950 Third Avenue', 'a dark glass tower', '303236', '1/1.5*', foot=lobby(9), crown=(6, '28292c'), sill='202124', tax=True, **DARK)
G('132 East 45th Street', 'dark brick with single windows', '5e5048', '1/2.4*', tax=True, **SNG)
G('28 East 40th Street', 'dark brown brick with single windows above a white foot', '6a5244', '1/2.4*', foot=(9, '1/2.4*', dict(wall=LIME, win=1.3, y=(.2, .86), deep=.4)), tax=True, **SNG)
G('The Westin New York Grand Central', 'pale concrete with upright strips of windows from the base to the top', 'c0bab0', '1/3.2*', foot=lobby(9), win=1.6, sill='3a3c3e', y=(.15, .98), deep=.3, floor=2.9, tax=True)
G('Plaza 400', 'a white tower with balconies across the front floor after floor', 'c8c6c0', 'b1.6*', sill='4a4c4e', y=(.34, .95), deep=.5, vary=.4, floor=2.9, tax=True)
G('30 Irving Place', 'a dark brick loft building, windows in pairs', '6e6258', '2/4.4*', tax=True, **PAIR)
G('72 Madison Avenue', 'tan brick, windows in pairs', 'a8906c', '2/4.4*', tax=True, **PAIR)
G('Ely Building (37 East 18th Street)', 'a pale stone front, windows in pairs', 'b8b6aa', '2/4.4*', tax=True, **PAIR)
G('6 West 16th Street', 'a white brick apartment house with wide windows and balconies', 'c0bcb2', '1/3.3*', win=1.9, y=(.32, .84), floor=2.9, tax=True)
G('74 Fifth Avenue', 'pale buff, windows in pairs', 'b0a88e', '2/4.4*', tax=True, **PAIR)
G('25 West 31st Street', 'a white loft front, wide windows in three parts', 'c2beb4', '3/5.8*', tax=True, **LOFT)
G('115 East 23rd Street', 'a pale grey-buff loft front, windows in threes', 'b4b0a0', '3/5.6*', tax=True, **LOFT)
G('310 West 56th Street', 'a tan brick apartment house with balconies across the front', 'a8947a', 'b1.6*', sill='3a3a38', y=(.36, .95), deep=.5, vary=.4, floor=2.9, tax=True)
G('99 Fifth Avenue', 'a dark grey-green loft front above a white foot, windows in threes', '6e726a', '3/5.6*', tax=True, **LOFT)
G('113 University Place', 'white brick, windows in pairs', 'c4c2ba', '2/4.4*', tax=True, **PAIR)
G('15 East 40th Street', 'a pale buff front, windows in pairs', 'b8b0a0', '2/4.4*', tax=True, **PAIR)
G('12 West 37th Street', 'a grey loft front above a white foot, windows in threes', 'a09c90', '3/5.6*', tax=True, **LOFT)
G('35 West 31st Street', 'a pale grey loft front, windows in threes', 'b4b2a8', '3/5.6*', tax=True, **LOFT)
G('866th Avenue of the Americas', 'a dark brick loft front, windows in threes', '4e4a46', '3/5.6*', tax=True, **LOFT)
G('10 East 39th Street', 'a white loft front, windows in threes', 'c0bcb2', '3/5.6*', tax=True, **LOFT)
G('107 West 38th Street', 'a tan loft front with piers, windows in threes', 'a8987c', '3/5.6*', tax=True, **LOFT)
G('83 University Place', 'a grey front, windows in pairs', 'a09e96', '2/4.4*', tax=True, **PAIR)
G('122 Fifth Avenue', 'a pale buff front, windows in pairs', 'b4ac98', '2/4.4*', tax=True, **PAIR)
G('1265 Broadway', 'a pale grey loft front, windows in threes', 'b0aea4', '3/5.6*', tax=True, **LOFT)
G('87 Fifth Avenue', 'a white stone front, windows in pairs', 'c4c2b8', '2/4.4*', tax=True, **PAIR)
G('875 Third Avenue', 'level bands of brown-grey granite and glass, corners cut off', '7c7470', 'b1.5*', foot=lobby(9), sill='2c2e30', y=(.4, .94), deep=.1, tax=True)
G('15 West 43rd Street', 'pale cream brick with single windows', 'c0b8a4', '1/2.4*', tax=True, **SNG)
G('River Tower (420 East 54th Street)', 'a tan tower with wide windows in an even grid', 'b0a690', '1/3.0*', win=1.8, y=(.3, .88), floor=2.9, tax=True)
G('Pierrepont Building (103 Fifth Avenue)', 'a pale grey stone front around a great arch, windows in pairs', 'b0b0a6', '2/4.4*', tax=True, **PAIR)
for _n in ('10 Waterside Plaza', '20 Waterside Plaza', '30 Waterside Plaza'):
    G(_n, 'a dark brown brick tower with narrow upright strips of windows, wider at the top', '5a4638', '1/3.0*', win=1.3, sill='2a2a2a', y=(.2, .98), deep=.3, floor=2.8, tax=True)
G('Murray Hill Mews (160 East 38th Street)', 'pale tan uprights with strips of windows between, from the base to the top', 'b0a898', '1/2.9*', win=1.6, sill='4a4a48', y=(.2, .98), deep=.3, floor=2.9, tax=True)
G('62 West 45th Street', 'tan brick with single windows', 'a8946f', '1/2.4*', tax=True, **SNG)
G('38 East 19th Street', 'a pale buff loft front with large windows in threes', 'b8b09a', '3/5.6*', tax=True, **LOFT)
for _n in ('Independence Plaza III', 'Independence Plaza North'):
    G(_n, 'tan-brown brick with wide windows and stacks of balconies', '9a8460', '1/3.2*', win=1.7, y=(.3, .86), floor=2.8, tax=True)
G('675 Third Avenue', 'level bands of dark grey metal and glass', '4a4a4c', 'b1.5*', foot=lobby(9), sill='303234', y=(.38, .95), deep=.1, tax=True)
G('Clinton Towers', 'a pale concrete tower with balconies across the front floor after floor', 'c0bcb4', 'b1.6*', sill='4a4c4e', y=(.34, .95), deep=.5, vary=.4, floor=2.8, tax=True)
G('Connaught Tower (300 East 54th Street)', 'a dark brown brick tower with wide windows in an even grid', '4e3c32', '1/3.0*', win=1.7, y=(.3, .88), floor=2.9, tax=True)
G('New York Tower (330 East 39th Street)', 'a dark brown brick tower with wide windows in an even grid', '5a483c', '1/3.0*', win=1.7, y=(.3, .88), floor=2.9, tax=True)
G('31 West 34th Street', 'a grey loft front with large windows in threes', '8c8a80', '3/5.6*', tax=True, **LOFT)
G('31 West 31st Street', 'a pale grey, richly worked loft front, windows in threes', 'b0b0a8', '3/5.6*', tax=True, **LOFT)
G('United Charities Building (287 Park Avenue South)', 'grey-brown stone, windows in pairs under arches', '7c7468', '2/4.4*', tax=True, **PAIR)
G('5 West 31st Street', 'a grey loft front, windows in threes', 'a09e94', '3/5.6*', tax=True, **LOFT)
G('61 Irving Place', 'pale buff brick with single windows above a stone foot', 'b8ae98', '1/2.4*', foot=8, tax=True, **SNG)
G('5 West 15th Street', 'a white brick apartment house with wide windows and balconies', 'c0bcb2', '1/3.3*', win=1.9, y=(.32, .84), floor=2.9, tax=True)
G('21 East 27th Street', 'buff brick and stone with single windows', 'b0a488', '1/2.4*', tax=True, **SNG)
G('8 West 37th Street', 'a white front with dark upright strips of windows in threes', 'c4c2b8', '3/5.6*', sill='4a4a48', tax=True, **LOFT)
G('110 East 23rd Street', 'a buff loft front, windows in threes', 'b0a68c', '3/5.6*', tax=True, **LOFT)
G('165 West 47th Street', 'a pale front with single windows', 'bab6aa', '1/2.4*', tax=True, **SNG)
G('124 East 40th Street', 'tan-grey brick, windows in pairs', '9c9482', '2/4.4*', tax=True, **PAIR)
G('123 East 15th Street', 'a cream brick apartment house with small single windows', 'c0b49c', '1/3.0*', win=1.2, y=(.3, .84), floor=2.8, tax=True)
G('37 East 28th Street', 'a pale buff front, windows in pairs', 'b4ac96', '2/4.4*', tax=True, **PAIR)
G('16 East 18th Street', 'a grey front with a great glazed bay, windows in threes', '9a9a92', '3/5.6*', tax=True, **LOFT)


# ---- Job 253 (round six, night): the next real fronts in Manhattan, from the avenues between 59th and 125th Street on. All from the 1980s tax photograph of the lot
# (looking only) unless a row says memory. Read from it: material and tone, whether windows stand in a grid, in upright strips or behind balconies. By eye: all sizes.
APT = dict(win=1.8, y=(.3, .86), deep=.25, floor=2.9)                               # an apartment tower's wide windows in an even grid
BALC = dict(y=(.45, .92), deep=.5, vary=.4, floor=2.9)                               # balconies across the front, floor after floor (layout b1.6*)
STRIPE = dict(win=1.5, y=(.2, .98), deep=.3, floor=2.9)                              # upright strips of windows between piers
G('60 East End Avenue', 'a pale grey brick tower with wide windows in an even grid', 'b8b4aa', '1/3.2*', tax=True, **APT)
G('Ruppert Towers, 1779 Second Avenue', 'a dark brown brick tower with cut corners, windows in an even grid', '6a4e40', '1/3.2*', tax=True, **APT)
G('Ruppert Towers, 1601 Third Avenue', 'a dark brown brick tower with cut corners, windows in an even grid', '5e463a', '1/3.2*', tax=True, **APT)
G('The Stratford, 1385 York Avenue', 'brown-tan brick with stacks of balconies', '8a7460', '1/3.2*', tax=True, **APT)
G('Normandie Court, 1703 Third Avenue', 'yellow-brown brick with wide windows in an even grid', '9a8058', '1/3.2*', tax=True, **APT)
G('1659 Second Avenue', 'pale buff brick with stacks of balconies', 'b8ac98', '1/3.2*', tax=True, **APT)
G('Gracie Plaza (East River Tower), 1725 York Avenue', 'white balconies across the stepped front floor after floor, brown brick behind', 'c0bcb0', 'b1.6*', sill='5a5048', tax=True, **BALC)
for _n in ('Schomburg Plaza (The Heritage), 1295 Fifth Avenue', 'Schomburg Plaza (The Heritage), 1309 Fifth Avenue'):
    G(_n, 'a dark brown eight-sided tower ringed by balconies', '5a463c', 'b1.6*', sill='2a2624', tax=True, **BALC)
for _n in ('Taino Towers, 2383 Second Avenue', 'Taino Towers, 2253 Third Avenue'):
    G(_n, 'a white concrete tower with balconies across the front, above a glass base several storeys high', 'c4c2ba', 'b1.6*', foot=lobby(12, 1.0, 5.0), sill='4a4c4e', tax=True, **BALC)
G('733 Park Avenue', 'dark brown brick with balconies and wide windows', '5e5448', '1/3.2*', tax=True, **APT)
G('The Andover, 1675 York Avenue', 'tan brick with wide windows in an even grid', '9c8a70', '1/3.2*', tax=True, **APT)
G('Carlton Park, 1065 Park Avenue', 'a white brick tower with wide windows in an even grid', 'c4c2ba', '1/3.2*', tax=True, **APT)
G('The Caldwell, 1520 York Avenue', 'pale buff brick with wide windows in an even grid', 'b8b0a0', '1/3.2*', tax=True, **APT)
G('800 Fifth Avenue', 'pale buff brick and limestone with single windows', 'b8b09c', '1/3.0*', tax=True, **{**APT, 'win': 1.5, 'floor': 3.0})
G('Maison East, 1438 Third Avenue', 'a dark brown brick tower with balconies', '5a4a40', '1/3.2*', tax=True, **APT)
for _n in ('140', '150', '160', '165', '180', '185', '205'):
    G(f'Lincoln Towers, {_n} West End Avenue', 'a long buff brick slab with windows in an even grid', 'b0a48c', '1/3.2*', **APT)
G('Park Avenue Court, 120 East 87th Street', 'white upright ribs close together from the base to the top, dark between', 'c8c8c4', '1/1.6*', win=.9, sill='3a3c3e', y=(.1, .98), deep=.4, floor=2.9, tax=True)
G('645 Madison Avenue', 'a dark grey-black tower of glass and metal', '34363a', '1/1.5*', foot=lobby(8), crown=(6, '2c2e31'), sill='242629', tax=True, **DARK)
G('1251 Third Avenue', 'a white brick apartment tower with balconies', 'c4c2ba', '1/3.2*', tax=True, **APT)
G('980 Fifth Avenue', 'a dark grey-brown tower with wide windows in a pale grid', '6a5c52', '1/3.2*', tax=True, **APT)
G('Riverside Towers (263 West End Avenue)', 'dark red-brown brick with single windows above three white stone storeys with columns', '6e4a3e', '1/2.6*', foot=(11, '1/3.0*', dict(wall='c8c4ba', win=1.4, y=(.15, .88), deep=.5)), tax=True, **{**SNG, 'floor': 3.0})
G('The Opera (2166 Broadway)', 'buff-pink brick with single windows, stepping back at the top', 'b09880', '1/2.6*', foot=9, tax=True, **{**SNG, 'floor': 3.0})
G('265 East 66th Street', 'a rounded tower of dark glass in level bands', '2c3438', 'b1.5*', sill='20282c', y=(.2, .97), deep=.05, shine=.4, tax=True)
G('499 Park Avenue', 'a smooth box of black glass', '1e2022', 'b1.5*', sill='181a1c', y=(.1, .98), deep=.05, shine=.5, tax=True)
for _n in ('2070', '2090', '2116'):
    G(f'1199 Plaza, {_n} First Avenue', 'a red-brown brick tower that steps down towards the river, windows in an even grid', '7a4c3c', '1/3.2*', **APT)
G('One Lincoln Plaza', 'a pale concrete tower with balconies', 'b8b0a0', '1/3.2*', **APT)
G('Nevada Towers (2025 Broadway)', 'a tan-brown brick tower on a pointed lot', '8a6e58', '1/3.2*', **APT)
G('45 East 89th Street', 'a red-brown brick tower with pale saw-tooth stacks of balconies', '7a5646', 'b1.6*', sill='c0bcb0', tax=True, **BALC)
G('Phipps Plaza (444 Second Avenue)', 'a dark red-brown brick tower, windows in an even grid', '6a4038', '1/3.2*', tax=True, **APT)
G('560 Lexington Avenue', 'brown brick with level bands of dark glass', '5e4c42', 'b1.5*', foot=lobby(7), tax=True, **BAND)
G('1049 Fifth Avenue', 'grey-buff brick with single windows above a pale stone base', 'a8a294', '1/2.6*', foot=(8, '1/2.8*', dict(wall='c4c0b4', win=1.3, y=(.2, .86), deep=.4)), tax=True, **{**SNG, 'floor': 3.0})
G('600 Madison Avenue', 'level bands of glass between dark grey bands', '4a4c50', 'b1.5*', foot=lobby(7), tax=True, **BAND)
G('711 Amsterdam Avenue (Goddard Riverside tower)', 'a red brick tower in steps, windows in an even grid', '8a4a38', '1/3.2*', tax=True, **APT)
G('80 Central Park West', 'white brick with balconies at the corners', 'c8c4bc', '1/3.2*', tax=True, **APT)
G('Memorial Hospital (MSK), 1275 York Avenue', 'pale buff brick with single windows in an even grid', 'b8ae98', '1/2.6*', tax=True, **{**SNG, 'floor': 3.3})
G('The Windermere (666 West End Avenue)', 'red-brown brick with single windows above a stone base', '7a4a3a', '1/2.6*', foot=8, tax=True, **{**SNG, 'floor': 3.0})
G('The Carlyle', 'yellow-buff brick with single windows, stepping back to the tower', 'a89878', '1/2.6*', foot=8, tax=True, **{**SNG, 'floor': 3.0})
G('The Paris (752 West End Avenue)', 'dark brown brick with single windows close together', '5e463a', '1/2.4*', tax=True, **{**SNG, 'floor': 3.0})
G('Ruppert Towers, 235 East 92nd Street', 'a dark brown brick tower with cut corners, windows in an even grid', '5e463a', '1/3.2*', tax=True, **APT)
G('Ruppert Towers, 230 East 93rd Street', 'a dark brown brick tower with cut corners, windows in an even grid', '6a4e40', '1/3.2*', tax=True, **APT)
G('1105 Second Avenue', 'grey-brown brick with balconies across the front', '7a7068', 'b1.6*', sill='4a4642', tax=True, **BALC)
G('895 Park Avenue', 'tan brick with single windows above a stone base', 'a89a84', '1/2.6*', foot=7, tax=True, **{**SNG, 'floor': 3.0})
G('Holmes Towers, 1780 First Avenue', 'a red-brown brick slab, windows in an even grid', '7e5444', '1/3.0*', tax=True, **APT)
G('985 Fifth Avenue', 'grey-brown brick with stacks of balconies', '8a7e70', 'b1.6*', sill='4a443e', tax=True, **BALC)
G('Hunter College West Building, Lexington Avenue', 'pale concrete frame with wide level bands of blue-green glass', 'c4c6c2', 'b1.5*', sill='4a5a5c', y=(.25, .95), deep=.2, floor=3.9, tax=True)
G('921 Lexington Avenue', 'a dark bronze-glass box with thin uprights', '2e2c28', '1/1.5*', sill='22201e', tax=True, **DARK)
G('110 West End Avenue', 'red-brown brick with stacks of balconies, a lower block of the same brick in front', '8a5848', '1/3.2*', tax=True, **APT)
G('1810 First Avenue', 'a dark brown brick tower in a zigzag, windows in an even grid', '5a4a40', '1/3.2*', tax=True, **APT)
G('180 East End Avenue', 'pale buff brick with balconies at the corners', 'b8b09c', '1/3.2*', tax=True, **APT)
G('Trump Plaza', 'a dark tower with rounded balconies ringing every floor', '6a5a4c', 'b1.6*', sill='22201e', tax=True, **BALC)
G('Knickerbocker Plaza', 'a pale grey-white tower, windows in upright rows', 'b4b4ae', '1/3.0*', tax=True, **APT)
G('770 Lexington Avenue', 'white bands and level bands of glass, stepping back like a staircase', 'c8c6be', 'b1.5*', tax=True, **{**BAND, 'sill': '4a4e50'})
G('Lakeview Apartments (1250 Fifth Avenue)', 'a pale grey concrete slab tower with upright rows of windows', 'b0b0aa', '1/3.0*', tax=True, **APT)
G('One Sherman Square', 'a dark brown brick tower with balconies up the corners', '5a4438', '1/3.2*', tax=True, **APT)
G('Faculty House, 500 East 63rd Street', 'tan brick with balconies across the front', '9a8468', 'b1.6*', sill='5a4c3e', tax=True, **BALC)
G('Scholars Residence, 504 East 63rd Street', 'tan brick with balconies across the front', '9a8468', 'b1.6*', sill='5a4c3e', tax=True, **BALC)
G('1220 Park Avenue', 'buff-brown brick with single windows above three white stone storeys', '9a8670', '1/2.6*', foot=(10, '1/2.8*', dict(wall='c8c6be', win=1.3, y=(.2, .86), deep=.4)), tax=True, **{**SNG, 'floor': 3.0})
G('737 Park Avenue', 'yellow-buff brick with single windows above a pale stone base', 'a89470', '1/2.6*', foot=(7, '1/2.8*', dict(wall='c4c0b4', win=1.3, y=(.2, .86), deep=.4)), tax=True, **{**SNG, 'floor': 3.0})
G('1780 First Avenue', 'a red-brown brick slab, windows in an even grid', '7e5444', '1/3.0*', tax=True, **APT)
G('650 Park Avenue', 'white brick with wide windows in level rows, stepping back at the top', 'c8c8c4', '2/4.4*', tax=True, **{**PAIR, 'floor': 2.9})
G('976 Lexington Avenue', 'cream brick with wide windows, stepping back at the top', 'c4b89a', '1/3.2*', tax=True, **APT)
G('875 Columbus Avenue', 'a cream brick slab with wide windows in an even grid', 'c0b8a4', '1/3.2*', tax=True, **APT)
G('1306 First Avenue', 'a dark grey-green tower in steps, windows in level rows', '4e5048', '2/4.4*', tax=True, **{**PAIR, 'floor': 2.9})
G('230 Riverside Drive', 'dark brown brick with single windows', '5e4a40', '1/2.6*', tax=True, **{**SNG, 'floor': 3.0})
G('285 Lexington Avenue', 'pale buff brick with windows in upright rows', 'b4a892', '1/3.0*', tax=True, **APT)
for _n in ('480', '510'):
    G(f'{_n} Second Avenue', 'red-brown brick in steps with balconies at every corner', '7e4e44', '1/3.2*', tax=True, **APT)
G('1050 Third Avenue', 'white brick with wide windows in a grid of pale lines', 'c8c6be', '2/4.4*', tax=True, **{**PAIR, 'floor': 2.9})
G('The Somerset', 'a brown brick tower with upright rows of windows and balconies', '6e5646', '1/3.0*', tax=True, **APT)
G('1562 York Avenue', 'grey-white brick with wide windows in level rows, stepping back at the top', 'aeb0aa', '2/4.4*', tax=True, **{**PAIR, 'floor': 2.9})
G('898 Madison Avenue', 'grey-buff brick with single windows, stepping back at the top, stone at the foot', '9a9484', '1/2.6*', foot=7, tax=True, **{**SNG, 'floor': 3.0})
G('1250 Third Avenue', 'orange-buff brick with wide windows in level rows', 'b08a60', '2/4.4*', tax=True, **{**PAIR, 'floor': 2.9})
G('Two Lincoln Square', 'pale grey concrete with square windows set deep, on tall piers', 'b8b8b2', '1/3.4*', foot=lobby(9, 1.4, 4.0), win=1.9, y=(.25, .8), deep=.6, floor=3.0, tax=True)
G('303 Fifth Avenue', 'grey stone and brick with windows in threes between piers, a banded stone base', '8a8a80', '3/5.6*', foot=(9, 'P1.4 g4.2*', dict(wall='a09e94', floor=4.5, y=(.1, .9), deep=.6)), tax=True, **LOFT)
G('120 East End Avenue', 'pale limestone-coloured walls with single windows and level courses', 'c4c0b4', '1/2.8*', tax=True, **{**SNG, 'floor': 3.3})
G('540 Park Avenue', 'dark grey-brown walls with wide windows in level rows, corners rounded', '5a5852', '2/4.4*', tax=True, **{**PAIR, 'floor': 2.9})
G('1150 Third Avenue', 'white brick with wide windows, stepping back at the top', 'c8c6c0', '2/4.4*', tax=True, **{**PAIR, 'floor': 2.9})
G('480 Park Avenue', 'buff-pink brick with single windows above a stone base with arches', 'b09a88', '1/2.6*', foot=(9, '1/3.6*', dict(wall='b8b0a0', win=2.2, y=(.1, .85), deep=.6, floor=4.5)), tax=True, **{**SNG, 'floor': 3.0})
G('1020 Park Avenue', 'white brick with wide windows and balconies, stepping back at the top', 'c8c6c0', '2/4.4*', tax=True, **{**PAIR, 'floor': 2.9})
G('1199 First Avenue', 'brown brick with long level rows of windows', '6a5444', 'b1.5*', tax=True, **{**BAND, 'sill': '5a463a', 'floor': 2.9})
ROWS2 = {**PAIR, 'floor': 2.9}                                                            # postwar apartment house: wide windows in level rows
OLD = {**SNG, 'floor': 3.0}                                                               # prewar apartment house: single windows
G('444 East 86th Street', 'a grey-buff tower with balconies up the corners', 'a8a294', '1/3.2*', tax=True, **APT)
G('1347 First Avenue', 'white brick with wide windows in level rows', 'c8c6c0', '2/4.4*', tax=True, **ROWS2)
G('1810 First Avenue (2)', 'a dark brown brick tower in a zigzag, windows in an even grid', '5a4a40', '1/3.2*', tax=True, **APT)
G('1810 First Avenue (3)', 'a dark brown brick tower in a zigzag, windows in an even grid', '5a4a40', '1/3.2*', tax=True, **APT)
G('1498 York Avenue', 'white-grey brick with single windows, stepping back at the top', 'c0c0ba', '1/3.0*', tax=True, **APT)
G('1339 York Avenue', 'dark red-brown brick with wide windows in an even grid', '6a4034', '1/3.4*', tax=True, **APT)
G('460 Park Avenue', 'level bands of glass between pale grey bands, stepping back at the top', '8a8a88', 'b1.5*', foot=lobby(6), tax=True, **BAND)
G('1270 Third Avenue', 'dark brown brick with wide windows in level rows', '4e4038', '2/4.4*', tax=True, **ROWS2)
G('80 East End Avenue', 'grey-brown brick with wide windows, stepping back at the top', '8e867a', '2/4.4*', tax=True, **ROWS2)
G('1131 Third Avenue', 'white brick with wide windows in level rows', 'c8c6c0', '2/4.4*', tax=True, **ROWS2)
G('554 Eighth Avenue', 'grey-green brick loft with windows in threes between piers above a glassy two-storey base', '7e8478', '3/5.6*', foot=lobby(8, 1.2, 4.6), tax=True, **LOFT)
G('300 East 74th Street', 'a grey-buff tower with rounded balconies up the corners', '9e988c', '1/3.2*', tax=True, **APT)
G('920 Park Avenue', 'white brick with single windows above a pale stone base', 'c4c2bc', '1/2.8*', foot=7, tax=True, **OLD)
G('Gracie Mews, 401 East 80th Street', 'white concrete bands with wide windows and balconies in level rows', 'c8c8c2', 'b1.5*', tax=True, **{**BAND, 'sill': 'b0b0aa', 'floor': 2.9})
G('1359 Third Avenue', 'white brick with windows in an even grid', 'c8c6c0', '1/3.0*', tax=True, **APT)
G('1562 First Avenue', 'white brick with windows in an even grid and a stack of balconies', 'c8c6c0', '1/3.0*', tax=True, **APT)
G('444 Central Park West', 'yellow-buff brick with single windows, stepping back at the top', 'a89674', '1/2.6*', tax=True, **OLD)
G('30 Lincoln Plaza', 'a dark brown brick tower with upright rows of dark windows', '4a3c34', '1/3.0*', tax=True, **APT)
G('Park Lane Tower, 185 East 85th Street', 'tan brick with rounded balconies up the corners', '9a8a6e', '1/3.2*', tax=True, **APT)
G('1285 Third Avenue', 'grey-white brick with wide windows in level rows', 'b4b4ae', '2/4.4*', tax=True, **ROWS2)
G('1658 York Avenue', 'white brick with stacks of balconies', 'c8c6c0', '1/3.2*', tax=True, **APT)
G('The Ascot (407 Park Avenue South)', 'a red-brown brick tower with balconies up the corners', '7a5444', '1/3.0*', tax=True, **APT)
G('The Wellesley, 200 East 72nd Street', 'a dark brown brick tower, windows in an even grid', '54443a', '1/3.2*', tax=True, **APT)
G('1191 Second Avenue', 'white brick with wide windows in level rows, stepping back at the top', 'c4c2bc', '2/4.4*', tax=True, **ROWS2)
G('Taino Towers, 240 East 123rd Street', 'a white concrete tower with balconies across the front, above a glass base several storeys high', 'c4c2ba', 'b1.6*', foot=lobby(12, 1.0, 5.0), sill='4a4c4e', tax=True, **BALC)
G('45 East End Avenue', 'red-brown brick with wide windows and balconies up the corners', '8a5a4a', '2/4.4*', tax=True, **ROWS2)
G('93 East End Avenue', 'dark brown brick with single windows far apart, a steep roof on top', '4e3e36', '1/3.0*', tax=True, **OLD)
G('60 Riverside Drive', 'white brick with balconies up the rounded corner', 'c8c6c0', '1/3.2*', tax=True, **APT)
G('215 East 68th Street', 'white brick with wide windows in level rows, stepping back at the top', 'cacac6', '2/4.4*', tax=True, **ROWS2)
G('1210 Third Avenue', 'cream-white brick with wide windows in level rows', 'c8c2b2', '2/4.4*', tax=True, **ROWS2)
G('1511 York Avenue', 'cream brick with level rows of wide windows', 'bcb4a0', '2/4.4*', tax=True, **ROWS2)
G('The Regent', 'a pale grey-white tower with small windows in an even grid', 'c0c0bc', '1/3.0*', tax=True, **{**APT, 'win': 1.5})
G('10 East End Avenue', 'white-grey brick with wide windows, stepping back at the top', 'bebeb8', '2/4.4*', tax=True, **ROWS2)
G('211 East 70th Street', 'a tan tower with level bands of windows floor after floor', 'b09c78', 'b1.5*', tax=True, **{**BAND, 'sill': '9a8866', 'floor': 2.9})
G('830 Amsterdam Avenue', 'dark red-brown brick with windows in an even grid', '6a443a', '1/3.0*', tax=True, **APT)
G('1071 Third Avenue', 'white brick with windows in an even grid', 'c8c6c0', '1/3.0*', tax=True, **APT)
G('1482 Third Avenue', 'grey-white brick with wide windows in level rows, stepping back at the top', 'b8b8b2', '2/4.4*', tax=True, **ROWS2)
G('The Fairmont, 300 East 75th Street', 'a pale grey tower with dark upright rows of windows and balconies', 'b0b0aa', '1/3.0*', tax=True, **APT)
G('350 Seventh Avenue', 'buff brick loft with windows in pairs between piers, above a white two-storey base', 'a89a80', '2/4.4*', foot=(9, 'P1.2 g4.6*', dict(wall='c4c2ba', floor=4.5, y=(.1, .9), deep=.6)), tax=True, **PAIR)
G('322 Eighth Avenue', 'dark brown brick loft with windows in threes between piers, stepping back at the top, above a white two-storey base', '54463a', '3/5.6*', foot=(9, 'P1.2 g4.6*', dict(wall='c0beb6', floor=4.5, y=(.1, .9), deep=.6)), tax=True, **LOFT)
G('2644 Broadway', 'grey-buff brick with single windows above a white two-storey base', '9c968a', '1/2.6*', foot=(8, '1/2.8*', dict(wall='c8c6be', win=1.4, y=(.2, .86), deep=.4)), tax=True, **OLD)
G('1401 York Avenue', 'orange-brown brick with wide windows, stepping back at the top', '8e6244', '2/4.4*', tax=True, **ROWS2)
G('635 Madison Avenue', 'level bands of glass between grey bands, thin uprights', '5c5e5e', 'b1.5*', foot=lobby(6), tax=True, **BAND)
G('419 Park Avenue South', 'dark brown brick with windows in pairs between piers', '4a3a32', '2/4.4*', tax=True, **PAIR)
G('425 Park Avenue South', 'grey-green brick with windows in pairs between piers, stepping back at the top', '6e746c', '2/4.4*', foot=lobby(6, 1.2, 4.4), tax=True, **PAIR)
G('75 East End Avenue', 'dark brown brick with level rows of windows and balconies', '5a4638', '2/4.4*', tax=True, **ROWS2)
G('Tower East, 190 East 72nd Street', 'a slim cream-white tower, windows in an even grid between thin uprights', 'c8c2b0', '1/2.8*', foot=lobby(7, 1.0, 4.0), tax=True, **APT)
G('Taino Towers, 221 East 122nd Street', 'a white concrete tower with balconies across the front, above a glass base several storeys high', 'c4c2ba', 'b1.6*', foot=lobby(12, 1.0, 5.0), sill='4a4c4e', tax=True, **BALC)
G('1344 First Avenue', 'grey-brown brick with wide windows and balconies at the corners', '7a7066', '2/4.4*', tax=True, **ROWS2)
G('630 Third Avenue', 'pale grey bands and level bands of glass', 'aeaaa2', 'b1.5*', foot=lobby(6), tax=True, **{**BAND, 'sill': '5a5c5e'})
G('1213 Third Avenue', 'white brick with wide windows in level rows', 'c8c6c0', '2/4.4*', tax=True, **ROWS2)
G('500 Seventh Avenue', 'grey-buff brick loft with windows in threes between piers, above a pale stone base three storeys high', '8e8a7a', '3/5.6*', foot=(12, 'P1.4 g4.4*', dict(wall='c0beb4', floor=4.0, y=(.1, .9), deep=.6)), tax=True, **LOFT)
G('The Fontaine, 353 East 72nd Street', 'a pale grey tower with upright rows of dark windows', 'b0b0ac', '1/3.0*', tax=True, **APT)
G('1186 Third Avenue', 'cream-white brick with wide windows in level rows, stepping back at the top', 'c8c4b6', '2/4.4*', tax=True, **ROWS2)
G('The Park Ten', 'tan brick with stacks of balconies', 'a08a6a', '1/3.2*', tax=True, **APT)
G('1296 Second Avenue', 'white brick with wide windows, stepping back at the top', 'c8c6c0', '2/4.4*', tax=True, **ROWS2)
G('88 Lexington Avenue', 'grey-buff brick with single windows above a pale stone base with arches, a wide cornice', '9a9484', '1/2.6*', foot=(9, '1/3.6*', dict(wall='c4c2b8', win=2.2, y=(.1, .85), deep=.6, floor=4.5)), crown=(2, 'b0aca0'), tax=True, **OLD)
G('1305 First Avenue', 'a tan brick slab, windows in an even grid', '9a8a70', '1/3.0*', tax=True, **APT)
G('1393 Second Avenue', 'dark grey-brown brick with wide windows, stepping back at the top', '4e4a44', '2/4.4*', tax=True, **ROWS2)
G('The Pavilion, 500 East 77th Street', 'a long white brick slab with balconies and windows in an even grid', 'c8c8c4', '1/3.0*', tax=True, **APT)
G('1540 York Avenue', 'cream brick with level rows of wide windows and balconies, stepping back at the top', 'beb49e', '2/4.4*', tax=True, **ROWS2)
G('1681 Second Avenue', 'grey-buff brick with stacks of balconies', '9e988a', '1/3.2*', tax=True, **APT)
G('580 Eighth Avenue', 'grey stone-coloured loft with windows in threes between strong piers, glassy at the foot', '9a9a90', '3/5.6*', foot=lobby(8, 1.4, 4.2), tax=True, **LOFT)
G('475 Tenth Avenue', 'a white concrete loft with wide windows in threes between piers', 'c8c8c0', '3/5.8*', tax=True, **{**LOFT, 'floor': 4.2})
G('Regency Towers, 245 East 63rd Street', 'white brick with windows in an even grid and stacks of balconies', 'c8c6c0', '1/3.0*', tax=True, **APT)
G('301 First Avenue', 'a red-brown brick tower with upright piers and balconies', '8a5a50', '1/3.0*', tax=True, **APT)
G('1218 Third Avenue', 'dark grey-brown brick with wide windows, stepping back at the top', '56504a', '2/4.4*', tax=True, **ROWS2)
G('22 Riverside Drive', 'brown brick with single windows, stepping back at the top', '6e5a4e', '1/2.6*', tax=True, **OLD)
G('1250 Third Avenue (2)', 'orange-buff brick with wide windows in level rows', 'b08a60', '2/4.4*', tax=True, **ROWS2)
G('1652 First Avenue', 'white brick with wide windows in level rows', 'c8c8c4', '2/4.4*', tax=True, **ROWS2)
G('Payson House, 435 East 70th Street', 'a grey-green slab tower with windows in upright rows close together', '7e8276', '1/2.6*', tax=True, **{**APT, 'win': 1.5})
G('1178 Madison Avenue', 'grey-buff brick with single windows above a white stone base', '9a9282', '1/2.6*', foot=(7, '1/2.8*', dict(wall='c8c6be', win=1.3, y=(.2, .86), deep=.4)), tax=True, **OLD)
G('Claridge House, 201 East 87th Street', 'a dark brown brick tower with windows in an even grid of pale lines', '4a3c34', '1/3.0*', sill='8a8680', tax=True, **APT)
G('850 Amsterdam Avenue', 'tan-brown brick with single windows, stepping back at the top', '8a7658', '1/2.6*', tax=True, **OLD)
G('1440 Second Avenue', 'white brick with wide windows in level rows', 'c8c8c4', '2/4.4*', tax=True, **ROWS2)
G('East Winds, 345 East 80th Street', 'a tan brick tower with stacks of rounded balconies', 'b09c74', '1/3.2*', tax=True, **APT)
G('162 Avenue C 1', 'a grey-buff brick tower with balconies up both ends', '9c988a', '1/3.2*', tax=True, **APT)
G('700 Columbus Avenue', 'buff-pink brick with balconies in staggered stacks', 'b0947c', '1/3.2*', tax=True, **APT)
G('800 Second Avenue', 'grey brick with windows in an even grid, stepping back at the top', '80827e', '1/3.0*', foot=lobby(6), tax=True, **{**APT, 'floor': 3.6})
G('Adams Tower, 351 East 84th Street', 'a dark brown tower with pale upright lines and balconies', '4e4238', '1/3.0*', sill='8a867c', tax=True, **APT)
G('400 Central Park West', 'dark brown brick with windows in an even grid, a paler block behind', '5a4a40', '1/3.0*', tax=True, **APT)
G('372 Central Park West', 'dark brown brick with windows in an even grid', '5a4a40', '1/3.0*', **APT)
G('1880 Second Avenue', 'a slim grey-buff tower with glazed balconies up one side', '9a9486', '1/3.2*', tax=True, **APT)
G('1461 First Avenue', 'white brick with long balconies across the front', 'c8c8c4', 'b1.6*', sill='6a6a68', tax=True, **BALC)
G('2620 Broadway', 'buff brick with single windows, stone at the foot and a crown that steps back', 'a09478', '1/2.6*', foot=8, tax=True, **OLD)
G('1280 Third Avenue', 'grey-buff brick with wide windows in level rows', '928c7c', '2/4.4*', tax=True, **ROWS2)
G('Carlton Towers, 200 East 64th Street', 'a grey tower with stacks of rounded balconies', '8e8e88', '1/3.2*', tax=True, **APT)
G('440 Ninth Avenue', 'a cream brick loft with wide windows in threes between piers, stepping back at the top', 'c0b89e', '3/5.6*', tax=True, **LOFT)
G('1190 Lexington Avenue', 'a slim dark brown brick tower in steps', '54463c', '1/3.0*', tax=True, **APT)
G('Schwab House (11 Riverside Drive)', 'a broad red brick apartment house with wide windows in level rows', '8a5444', '2/4.4*', **ROWS2)
G('653 Eleventh Avenue', 'a pale concrete loft with very wide windows between piers', 'bcb8a8', 'p1.0 g5.4*', floor=4.2, y=(.25, .9), deep=.4, tax=True)
G('Glenn Gardens', 'a grey-white tower with dark upright rows of windows', 'b4b4b0', '1/3.0*', tax=True, **APT)
G('1445 First Avenue', 'white brick with long balconies, stepping back at the top', 'c8c8c4', '2/4.4*', tax=True, **ROWS2)
G('Clermont Tower, 444 East 82nd Street', 'a pale grey slab with level bands of windows and balconies', 'b8b8b2', 'b1.5*', tax=True, **{**BAND, 'sill': 'a0a09a', 'floor': 2.9})
G('Columbus House', 'a red-brown brick tower with upright piers and corner balconies', '7e5448', '1/3.0*', tax=True, **APT)
G('Schwarzenbach Building (470 Park Avenue South)', 'buff brick loft with windows in pairs between piers and a dark cornice', 'a8987a', '2/4.4*', foot=lobby(7, 1.4, 4.2), crown=(2, '4a443c'), tax=True, **PAIR)
G('392 Central Park West', 'dark brown brick with windows in an even grid and balconies at the ends', '5a4a40', '1/3.0*', tax=True, **APT)
G('Park Regis, 50 East 89th Street', 'grey-brown brick with balconies in a zigzag up the front', '7e766a', 'b1.6*', sill='3a3836', tax=True, **BALC)
G('579 Fifth Avenue', 'pale stone bands and level bands of glass, stepping back at the top', 'c0bcb2', 'b1.5*', foot=lobby(7), tax=True, **{**BAND, 'sill': '4e5052'})
G('1471 Third Avenue', 'dark brown brick with windows in an even grid, a white side with balconies', '5a4c42', '1/3.0*', tax=True, **APT)
G('1150 Madison Avenue', 'white-painted brick with single windows', 'c8c8c2', '1/2.8*', tax=True, **OLD)
G('1220 Madison Avenue', 'dark brick with wide windows wrapping the corners, stepping back at the top', '4a4640', '2/4.4*', tax=True, **ROWS2)
G('430 Park Avenue', 'level bands of green-grey glass between pale bands', '9aa29c', 'b1.5*', foot=lobby(6), tax=True, **{**BAND, 'sill': '4a5450'})
G('1481 Park Avenue', 'tan-brown brick towers with single windows in an even grid', '8a7860', '1/3.0*', tax=True, **{**APT, 'win': 1.4})
G('1296 Third Avenue', 'grey-white brick with wide windows, stepping back at the top', 'b4b4ae', '2/4.4*', tax=True, **ROWS2)
G('360 East 72nd Street', 'grey-buff brick with wide windows and balconies, a tower stepping back above', 'a09a8c', '2/4.4*', tax=True, **ROWS2)
G('711 Third Avenue', 'white bands and level bands of glass above a low base of blue-grey brick', 'c4c4be', 'b1.5*', foot=lobby(7), tax=True, **{**BAND, 'sill': '50545a'})
G('587 Amsterdam Avenue', 'dark red-brown brick with windows in an even grid', '5e3e34', '1/3.0*', tax=True, **APT)
G('1222 Second Avenue', 'tan brick with long white balconies across the front', 'a08c6c', 'b1.6*', sill='c4c2ba', tax=True, **BALC)
for _n in ('855 Park Avenue', '855 Park Avenue (2)'):
    G(_n, 'pale buff-pink walls with level bands of wide windows', 'c0ac98', 'b1.5*', tax=True, **{**BAND, 'sill': 'a89684', 'floor': 2.9})
G('1036 Park Avenue', 'grey-white brick with wide windows, stepping back at the top', 'b8b8b4', '2/4.4*', tax=True, **ROWS2)
G('130 East End Avenue', 'grey-brown brick with single windows above a pale stone base', '7e766c', '1/2.6*', foot=(7, '1/2.8*', dict(wall='c0beb4', win=1.3, y=(.2, .86), deep=.4)), tax=True, **OLD)
G('254 East 68th Street', 'a dark grey-green tower, windows in an even grid', '4a5048', '1/3.0*', tax=True, **APT)
G('609 Columbus Avenue', 'a pale buff slab with windows in an even grid', 'b8ae9c', '1/3.0*', tax=True, **APT)
G('25 East End Avenue', 'dark brown brick with single windows above a pale stone base, a steep roof on top', '4e4036', '1/2.6*', foot=(8, '1/2.8*', dict(wall='b8b09a', win=1.3, y=(.2, .86), deep=.4)), tax=True, **OLD)
G('Asten House, 515 East 79th Street', 'a pale grey tower with stacks of balconies', 'b4b4b0', '1/3.2*', tax=True, **APT)
G('555 Fifth Avenue', 'pale bands and level bands of glass, stepping back like a staircase', 'c0bcb6', 'b1.5*', foot=lobby(7), tax=True, **{**BAND, 'sill': '4e5052'})
G('1380 Avenue of the Americas', 'white brick with wide windows in level rows and corner balconies', 'c8c4bc', '2/4.4*', tax=True, **ROWS2)
G('1595 Madison Avenue', 'dark brown brick slabs with small windows in an even grid', '54463c', '1/3.0*', tax=True, **{**APT, 'win': 1.4})
G('1641 Madison Avenue', 'dark brown brick slabs with small windows in an even grid', '54463c', '1/3.0*', tax=True, **{**APT, 'win': 1.4})
for _n in ('865', '835'):
    G(f'{_n} Columbus Avenue', 'a cream brick slab with wide windows in an even grid, the end walls dark', 'c0b8a4', '1/3.2*', tax=True, **APT)
G('852 Columbus Avenue', 'red-brown brick with single windows in an even grid', '7a5444', '1/3.0*', tax=True, **{**APT, 'win': 1.4})
G('48 Seventh Avenue', 'buff brick with single windows, stepping back to a pale crown', 'a8946e', '1/2.6*', tax=True, **OLD)
G('20 Park Avenue', 'red-brown brick with single windows, stepping back at the top', '7e5646', '1/2.6*', tax=True, **OLD)
G('1 East End Avenue', 'grey-brown brick with single windows above a pale stone base, on a pointed lot', '6e6658', '1/2.6*', foot=(7, '1/2.8*', dict(wall='c4c2b8', win=1.3, y=(.2, .86), deep=.4)), tax=True, **OLD)
G('The Phoenix, 160 East 65th Street', 'a white grid of thin lines with wide glass in every field', 'c8c8c2', '1/3.0*', win=2.3, y=(.15, .92), deep=.3, floor=2.9, tax=True)
G('The Savoy, 111 East 85th Street', 'brown brick with wide windows and a stack of balconies', '6e5240', '1/3.2*', tax=True, **APT)
G('2760 Broadway', 'grey-buff brick with single windows above a pale stone base', '8e8a7c', '1/2.6*', foot=(8, '1/2.8*', dict(wall='c4c2b8', win=1.3, y=(.2, .86), deep=.4)), tax=True, **OLD)
G('1646 First Avenue', 'dark grey-brown brick with white balconies up the corner', '5e5a52', '1/3.2*', tax=True, **APT)
G('855 Park Avenue (3)', 'pale buff-pink walls with level bands of wide windows', 'c0ac98', 'b1.5*', tax=True, **{**BAND, 'sill': 'a89684', 'floor': 2.9})
G('2086 Second Avenue', 'dark brown brick tower with single windows in an even grid', '5a4a3e', '1/3.0*', tax=True, **{**APT, 'win': 1.4})
G('1115 Madison Avenue', 'white brick with wide windows, stepping back at the top', 'c4c4be', '2/4.4*', tax=True, **ROWS2)
G('1405 Park Avenue', 'tan-brown brick tower with single windows in an even grid', '7e6e58', '1/3.0*', tax=True, **{**APT, 'win': 1.4})
G('432 Park Avenue South', 'a pale stone-coloured loft with windows in threes between piers, a banded base and a cornice', 'b8b4a6', '3/5.6*', foot=(9, 'P1.4 g4.4*', dict(wall='c0bcb0', floor=4.5, y=(.1, .9), deep=.6)), crown=(2, 'a8a498'), tax=True, **LOFT)
G('The Camargue, 303 East 83rd Street', 'a slim white tower with rounded balconies up the side', 'c8c8c4', '1/3.0*', tax=True, **APT)
for _n in ('1641 Madison Avenue (2)', '1595 Madison Avenue (2)'):
    G(_n, 'dark brown brick slabs with small windows in an even grid', '54463c', '1/3.0*', tax=True, **{**APT, 'win': 1.4})
G('1334 Third Avenue', 'tan brick with wide windows wrapping the corners', '9a805e', '2/4.4*', tax=True, **ROWS2)
G('Plymouth Tower, 340 East 93rd Street', 'grey-white walls with wide dark windows in a chequered rhythm', 'b8b8b4', '1/3.2*', tax=True, **APT)
G('589 Fifth Avenue', 'white bands and level bands of dark glass', 'c4c2bc', 'b1.5*', foot=lobby(7), tax=True, **{**BAND, 'sill': '444648'})
G('840 Columbus Avenue', 'red-brown brick with single windows in an even grid', '7a5444', '1/3.0*', tax=True, **{**APT, 'win': 1.4})
G('Lincoln Plaza Towers', 'a dark brown brick tower with rounded balconies up every corner', '4e4038', '1/3.2*', tax=True, **APT)
G('820 Second Avenue', 'a dark grey-blue glass box with level bands, stepping back at the top', '50585c', 'b1.5*', foot=lobby(6), tax=True, **{**BAND, 'sill': '3a4246'})
for _n in ('(2)', '(3)', '(4)', '(5)', '(6)'):
    G(f'2086 Second Avenue {_n}', 'dark brown brick tower with single windows in an even grid', '5a4a3e', '1/3.0*', tax=True, **{**APT, 'win': 1.4})
G('300 East 64th Street', 'a dark brown brick tower with balconies, above a low dark glass block', '54423a', '1/3.2*', tax=True, **APT)
G('251 Park Avenue South', 'dark red-brown brick loft with windows in pairs between piers, arches at the foot', '5e4238', '2/4.4*', foot=(9, 'P1.4 g3.8*', dict(wall='6a5046', floor=4.5, y=(.1, .88), deep=.6)), tax=True, **PAIR)
G('1478 First Avenue', 'grey brick with wide windows and balconies, stepping back at the top', '8a8a84', '2/4.4*', tax=True, **ROWS2)
G('40 Central Park South', 'white brick with wide windows and balconies in level rows', 'c8c6c0', '2/4.4*', tax=True, **ROWS2)
G('992 Madison Avenue', 'brown brick with single windows above a pale stone base, a dark roof', '6e5a48', '1/2.6*', foot=(7, '1/2.8*', dict(wall='b8b4a8', win=1.3, y=(.2, .86), deep=.4)), tax=True, **OLD)
G('681 Madison Avenue', 'buff brick with single windows in slanting bays', 'a89c84', '1/3.0*', tax=True, **OLD)
G('1217 Madison Avenue', 'grey brick with single windows, stepping back at the top', '8e8e88', '1/2.6*', tax=True, **OLD)
G('1211 Madison Avenue', 'white brick with wide windows, stepping back at the top', 'c8c8c4', '2/4.4*', tax=True, **ROWS2)
G('The Monterey (30 Park Avenue)', 'red-buff brick with wide windows in level rows, stepping back at the top', '9a6c54', '2/4.4*', tax=True, **ROWS2)
G('295 Fifth Avenue (Textile Building)', 'grey-green brick loft with windows in threes between piers, a tall stone base and a cornice', '6e7268', '3/5.6*', foot=(10, 'P1.4 g4.4*', dict(wall='8a8a7e', floor=5.0, y=(.1, .9), deep=.6)), crown=(2, '5a5c54'), tax=True, **LOFT)
G('157 Third Avenue', 'grey-buff brick with single windows in an even grid', '8e8a80', '1/2.8*', tax=True, **OLD)
for _n in ('(7)', '(8)'):
    G(f'2086 Second Avenue {_n}', 'dark brown brick tower with single windows in an even grid', '5a4a3e', '1/3.0*', tax=True, **{**APT, 'win': 1.4})
G('1498 Second Avenue', 'grey-white brick with wide windows in level rows', 'b8b8b4', '2/4.4*', tax=True, **ROWS2)
G('2290 Broadway', 'red-brown brick with single windows above a two-storey shop base, a pale band near the top', '7e5040', '1/2.6*', foot=8, tax=True, **OLD)
G('1523 Second Avenue', 'tan brick with wide windows, stepping back at the top, above a white shop floor', '9a8a6c', '2/4.4*', tax=True, **ROWS2)
G('1026 First Avenue', 'white brick with windows wrapping the corners', 'c8c8c4', '2/4.4*', tax=True, **ROWS2)
G('855 Park Avenue (4)', 'pale buff-pink walls with level bands of wide windows', 'c0ac98', 'b1.5*', tax=True, **{**BAND, 'sill': 'a89684', 'floor': 2.9})
G('1474 Third Avenue', 'grey brick with single windows in an even grid', '8a8a84', '1/3.0*', tax=True, **{**APT, 'win': 1.4})
G('1412 Avenue of the Americas', 'pale buff brick with single windows above a white stone base', 'b8a894', '1/2.6*', foot=(8, '1/2.8*', dict(wall='c8c6be', win=1.3, y=(.2, .86), deep=.4)), tax=True, **OLD)
G('99 Madison Avenue', 'a cream terracotta loft with windows in threes between piers, tall piers at the foot', 'c4bca4', '3/5.6*', foot=lobby(9, 1.4, 4.2, colour='b8b09a'), tax=True, **LOFT)
G('The Vermeer (77 Seventh Avenue)', 'white brick with wide windows in level rows', 'c8c8c4', '2/4.4*', tax=True, **ROWS2)
G('955 Madison Avenue', 'white brick with wide windows and balconies in level rows', 'c8c8c4', '2/4.4*', tax=True, **ROWS2)
STONE = dict(wall='c8c6be', win=1.3, y=(.2, .86), deep=.4)                                 # a pale stone base under a brick house
G('242 Madison Avenue', 'red-brown brick with single windows, tall columns of dark stone at the foot', '7a5444', '1/2.8*', foot=lobby(9, 1.2, 3.6, colour='5a5650'), tax=True, **OLD)
G('1227 Madison Avenue', 'grey brick with wide windows wrapping the rounded corners', '8c8e8a', '2/4.4*', tax=True, **ROWS2)
G('70 West 93rd Street', 'a slim red-buff brick tower with stacks of balconies and blank pale end walls', 'a8846e', '1/3.2*', tax=True, **APT)
G('155 Avenue of the Americas', 'pale grey walls with level bands of windows', 'b4b6b4', 'b1.5*', tax=True, **{**BAND, 'sill': '9a9c9a'})
G('1656 Broadway', 'a dark slab with level bands of glass above a low dark base', '4a4440', 'b1.5*', foot=lobby(7), tax=True, **BAND)
G('1285 First Avenue', 'cream-white brick with wide windows, stepping back at the top', 'c4c0b2', '2/4.4*', tax=True, **ROWS2)
G('50 Riverside Drive', 'pale buff-pink brick with single windows', 'b8a494', '1/2.6*', tax=True, **OLD)
G('100 Seventh Avenue', 'olive-buff brick with single windows above a white two-storey base, stepping back at the top', '8a8468', '1/2.6*', foot=(8, '1/2.8*', STONE), tax=True, **OLD)
G('987 Madison Avenue', 'grey-buff brick with single windows above a stone base', '9a9482', '1/2.6*', foot=7, tax=True, **OLD)
G('1760 Third Avenue', 'buff concrete with level bands of windows and deep balconies', 'a89c84', 'b1.5*', tax=True, **{**BAND, 'sill': '8e826c', 'floor': 2.9})
G('Leader House (100 West 93rd Street)', 'a red-orange brick tower with stacks of balconies', '9a5c48', '1/3.2*', tax=True, **APT)
G('1254 Madison Avenue', 'grey-buff brick with single windows above a white stone base', '9a968a', '1/2.6*', foot=(7, '1/2.8*', STONE), tax=True, **OLD)
G('1091 Lexington Avenue', 'white brick with rounded bays of windows floor after floor', 'c8c8c4', '2/4.4*', tax=True, **ROWS2)
G('The Richmond, 201 East 80th Street', 'tan-brown brick with single windows and a cornice', '8a7658', '1/2.6*', crown=(1.5, '6a5c46'), tax=True, **OLD)
G('434 Park Avenue South', 'a dark brick loft with windows in threes between piers, tall piers at the foot and a strong cornice', '4e4640', '3/5.6*', foot=lobby(9, 1.4, 4.2, colour='5a544c'), crown=(2, '3e3832'), tax=True, **LOFT)
G('1700 First Avenue', 'white brick with wide windows in level rows', 'c8c8c4', '2/4.4*', tax=True, **ROWS2)
G('1058 Madison Avenue', 'grey-buff brick with stacks of balconies', '9a9484', '1/3.2*', tax=True, **APT)
G('The Harmony, One Harkness Plaza (61 West 62nd Street)', 'a pale grey tower with level bands of windows, on tall piers', 'b8babc', 'b1.5*', foot=lobby(9, 1.2, 4.4), tax=True, **{**BAND, 'sill': '9a9c9e', 'floor': 2.9})
G('2492 Broadway', 'red-brown brick with single windows above a white shop base, a wide cornice', '7a5240', '1/2.6*', foot=(7, '1/2.8*', STONE), crown=(1.5, '5e4034'), tax=True, **OLD)
G('33 Riverside Drive', 'pale buff-pink brick with single windows above a white stone base', 'b8a696', '1/2.6*', foot=(8, '1/2.8*', STONE), tax=True, **OLD)
G('840 Eighth Avenue', 'grey brick with single windows above a tall stone base with arches, a wide cornice', '8a8880', '1/2.6*', foot=(10, '1/4.0*', dict(wall='9a988e', win=2.4, y=(.1, .88), deep=.7, floor=5.0)), crown=(2, '7a786e'), tax=True, **OLD)
G('355 Fifth Avenue', 'buff stone-coloured walls with windows in pairs between piers, arches near the top', 'a09680', '2/4.4*', foot=lobby(8, 1.4, 4.0, colour='8e8672'), tax=True, **PAIR)
G('609 Fifth Avenue', 'pale stone with single windows far apart above two storeys of glass', 'c4beb4', '1/3.2*', foot=lobby(9, 1.0, 5.0), tax=True, **{**SNG, 'floor': 3.6})
G('185 Madison Avenue', 'dark brown brick loft with windows in pairs between piers and a cornice', '4e4038', '2/4.4*', crown=(1.5, '3a302a'), tax=True, **PAIR)
G('136 Madison Avenue', 'grey-green brick loft with windows in threes between piers, glassy at the foot', '6a7064', '3/5.6*', foot=lobby(8, 1.2, 4.6), tax=True, **LOFT)
G('148 Madison Avenue', 'grey brick loft with windows in pairs between piers above a pale stone base', '6e6e66', '2/4.4*', foot=(9, 'P1.4 g4.2*', dict(wall='b0aea4', floor=4.5, y=(.1, .9), deep=.6)), tax=True, **PAIR)
G('Tower West (65 West 96th Street)', 'a dark brown brick tower with stacks of balconies and blank white end walls', '54443a', '1/3.2*', tax=True, **APT)
G('1033 Madison Avenue', 'grey-brown brick with single windows above a white stone base', '7e7a70', '1/2.8*', foot=(8, '1/2.8*', STONE), tax=True, **OLD)
G('The Miles at Lexington Heights', 'a dark brown brick tower with upright piers', '4e3e34', '1/2.8*', tax=True, **{**APT, 'win': 1.4})
G('660 Park Avenue', 'white limestone-coloured walls with single windows above a banded stone base', 'c8c8c2', '1/2.8*', foot=(11, '1/2.8*', dict(wall='bcbab2', win=1.3, y=(.2, .86), deep=.5)), tax=True, **{**SNG, 'floor': 3.3})
G('175 Riverside Drive', 'grey-buff brick with single windows above a pale stone base', '9a9488', '1/2.6*', foot=(7, '1/2.8*', STONE), tax=True, **OLD)
G('24 Central Park South', 'white brick with wide windows in level rows', 'c8c6c2', '2/4.4*', tax=True, **ROWS2)
G('1202 Second Avenue', 'tan brick with wide windows in level rows', '9a886a', '2/4.4*', tax=True, **ROWS2)
G('510 Park Avenue', 'buff brick with single windows above a stone base', 'a09674', '1/2.6*', foot=7, tax=True, **OLD)
G('The Landmark (300 East 59th Street)', 'a dark brown tower with thin pale uprights and glass between', '3e3630', '1/1.6*', sill='2a2622', tax=True, **{**DARK, 'floor': 2.9})
G('118 Riverside Drive', 'pale buff-pink brick with single windows above a stone base', 'b0a090', '1/2.6*', foot=6, tax=True, **OLD)
G('201 Lexington Avenue', 'olive-brown walls with level bands of windows', '7a7258', 'b1.5*', tax=True, **{**BAND, 'sill': '5e5844', 'floor': 2.9})
G('60 First Avenue', 'a dark brown brick tower with single windows in an even grid', '54463c', '1/3.0*', tax=True, **{**APT, 'win': 1.4})
G('Biltmore Plaza (155 East 29th Street)', 'a pale buff-pink tower with windows in an even grid', 'c0b0a0', '1/3.0*', tax=True, **APT)
G('211 East 46th Street', 'a brown brick tower with balconies up the corners', '6a5448', '1/3.2*', tax=True, **APT)
G('The Marlborough House (245 East 40th Street)', 'a red-brown brick tower with balconies up the side', '7e5446', '1/3.2*', tax=True, **APT)
G('1003 Lexington Avenue', 'dark grey-brown brick with single windows above a white two-storey base, a dark cornice', '5e5a50', '1/2.6*', foot=(8, '1/2.8*', STONE), crown=(1.5, '3a3832'), tax=True, **OLD)
G('1855 Broadway (New York Institute of Technology)', 'a box of pale glass in a thin metal grid above an open white base', '9aa4a6', '1/1.6*', foot=lobby(7, 1.0, 4.6), win=1.3, sill='7e8a8c', y=(.08, .98), deep=.1, floor=3.6, shine=.4, tax=True)
G('The Highgate, 182 East 95th Street', 'a dark olive-brown slab with small windows in a tight grid', '5a5440', '1/2.6*', tax=True, **{**APT, 'win': 1.4})
G('2420 Broadway', 'red-brown brick with single windows and a wide dark cornice', '7a4e40', '1/2.6*', crown=(1.5, '3a2e28'), tax=True, **OLD)
G('2407 Broadway', 'grey brick with single windows above a stone base, a cornice', '7e7c76', '1/2.6*', foot=7, crown=(1.5, '5e5c56'), tax=True, **OLD)
G('40 Park Avenue', 'buff brick with balconies in level rows, stepping back to a pale crown', 'b09c7c', '2/4.4*', tax=True, **ROWS2)
G('San Jose (500 West End Avenue)', 'red-brown brick with single windows and a pale band near the top', '7a5046', '1/2.6*', tax=True, **OLD)
G('1147 First Avenue', 'a slim grey-buff brick tower with single windows', '8e8a7c', '1/2.8*', tax=True, **OLD)
G('2511 Broadway', 'pale buff-pink brick with single windows', 'b8a698', '1/2.6*', tax=True, **OLD)
G('Rivergate (401 East 34th Street)', 'a dark brown brick tower with rounded balconies floor after floor', '54463c', 'b1.6*', sill='2e2a26', tax=True, **BALC)
G('1434 York Avenue', 'white brick with wide windows and balconies', 'c8c8c4', '2/4.4*', tax=True, **ROWS2)
G('Hilary Gardens', 'tan-brown brick with wide windows above a white base with arches', '8a7458', '2/4.4*', foot=(7, 'P1.6 g4.0*', dict(wall='c8c6be', floor=3.5, y=(.1, .9), deep=.7)), tax=True, **ROWS2)
G('2721 Broadway', 'olive-brown brick with single windows above a stone base', '6e6850', '1/2.6*', foot=7, tax=True, **OLD)
G('792 Columbus Avenue', 'grey-brown brick with single windows and stacks of glazed balconies', '7e7a6e', '1/3.0*', tax=True, **{**APT, 'win': 1.4})
G('926 Madison Avenue', 'tan brick with balconies wrapping the corner in level rows', '9a8868', 'b1.6*', sill='5a5040', tax=True, **BALC)
G('River Court (429 East 52nd Street)', 'a pale grey tower with dark windows in an even grid', 'b0b2ae', '1/3.0*', tax=True, **APT)
G('Brevoort Apartments (11 Fifth Avenue)', 'grey-white brick with balconies and wide windows, stepping back at the top', 'b8b8b2', '2/4.4*', tax=True, **ROWS2)
G('598 Madison Avenue', 'pale buff-pink brick with windows in pairs above a stone base with tall piers', 'b8a898', '2/4.4*', foot=lobby(9, 1.4, 3.6, colour='c0b8ac'), crown=(1.5, '9a8e80'), tax=True, **PAIR)
G('Gramercy Park Towers (205 Third Avenue)', 'cream-white brick with windows in an even grid and a dark stack of balconies', 'c4c0b4', '1/3.0*', tax=True, **APT)
# Job 253, second part (for the version after the morning one): on through the list, side streets, Chelsea and the Village
G('Trinity House (100 West 92nd Street)', 'a dark tower with pale concrete uprights and balconies, on a pale base', '4a4440', '1/3.0*', sill='b0aca4', tax=True, **APT)
G('The Colorado (2161 Broadway)', 'red-brown brick with single windows and a pale panel near the top', '7a5444', '1/2.6*', tax=True, **OLD)
G('37 Riverside Drive', 'red-brown brick with single windows above a pale stone base, pale corners', '7e4e44', '1/2.6*', foot=(8, '1/2.8*', STONE), tax=True, **OLD)
G('307 Fifth Avenue', 'olive-buff brick with windows in pairs between piers, stepping back at the top', '80785e', '2/4.4*', tax=True, **PAIR)
G('156 Third Avenue', 'cream brick with single windows in an even grid, dark balconies down the side', 'c0b89e', '1/3.0*', tax=True, **{**APT, 'win': 1.4})
G('1190 Madison Avenue', 'grey-buff brick with single windows', '8e8a7a', '1/2.6*', tax=True, **OLD)
G('1225 Madison Avenue', 'dark grey brick with single windows above a pale stone base', '5a5a54', '1/2.6*', foot=(8, '1/2.8*', STONE), tax=True, **OLD)
G('1056 Lexington Avenue', 'brown brick with wide windows and balconies, stepping back at the top', '6e5a44', '2/4.4*', tax=True, **ROWS2)
G('150 Riverside Drive', 'red-brown brick with single windows above a white stone base, a cornice', '7a5244', '1/2.6*', foot=(9, '1/2.8*', STONE), crown=(1.5, '5e4034'), tax=True, **OLD)
G('85 East End Avenue', 'dark brown brick with white balconies in level rows', '54463a', '2/4.4*', tax=True, **ROWS2)
G('2589 Broadway', 'cream-white brick with single windows far apart', 'c4c0b0', '1/3.0*', tax=True, **OLD)
G('99 Seventh Avenue (Barneys)', 'olive-brown brick with single windows, stepping back at the top', '6a6248', '1/2.6*', tax=True, **OLD)
G('385 Fifth Avenue', 'brown-buff brick with windows in pairs between piers, stepping back at the top', '7e6e56', '2/4.4*', tax=True, **PAIR)
G('520 Twelfth Avenue', 'a dark slab with level bands of windows above a pale block with few windows', '4e4a44', 'b1.5*', foot=(14, '1/5.0*', dict(wall='b8b4a4', win=1.2, y=(.4, .7), deep=.3, floor=4.5)), tax=True, **BAND)
G('54 Riverside Drive', 'dark brown brick with single windows above a stone base', '54443c', '1/2.6*', foot=6, tax=True, **OLD)
G('1505 Park Avenue', 'dark brown brick towers with single windows in an even grid', '54483c', '1/3.0*', tax=True, **{**APT, 'win': 1.4})
G('1481 Park Avenue (2)', 'tan-brown brick towers with single windows in an even grid', '8a7860', '1/3.0*', tax=True, **{**APT, 'win': 1.4})
G('2450 Broadway', 'grey-brown brick with single windows close together, a dark base', '6a625c', '1/2.4*', tax=True, **OLD)
G('The Whitney, 200 East 90th Street', 'a dark brown brick tower with windows in an even grid', '50443a', '1/3.0*', tax=True, **APT)
G('300 East 34th Street', 'a dark brown brick tower with balconies in level rows', '54463c', 'b1.6*', sill='2e2a26', tax=True, **BALC)
G('788 Columbus Avenue', 'grey-brown brick with single windows and stacks of glazed balconies', '7e7a6e', '1/3.0*', tax=True, **{**APT, 'win': 1.4})
G('George Washington Hotel (23 Lexington Avenue)', 'brown brick with single windows above a base of red-brown arches', '6a5644', '1/2.6*', foot=(9, '1/3.8*', dict(wall='8a5a44', win=2.4, y=(.1, .88), deep=.7, floor=4.5)), tax=True, **OLD)
G('Imperial House, 150 East 69th Street', 'white brick with windows in an even grid and stacks of glazed balconies', 'c8c8c2', '1/3.0*', tax=True, **APT)
G('90 Seventh Avenue', 'olive-buff brick with single windows above a white shop floor, stepping back at the top', '8a8262', '1/2.6*', foot=(5, 'P1.0 g4.0*', dict(wall='c8c8c2', floor=5, y=(.05, .85), deep=.6)), tax=True, **OLD)
G('52 Riverside Drive', 'dark red-brown brick with single windows', '5e4238', '1/2.6*', tax=True, **OLD)
G('The Clarendon (137 Riverside Drive)', 'red brick with single windows above a white stone base, a white band and cornice at the top', '7e4638', '1/2.6*', foot=(9, '1/2.8*', STONE), crown=(3, 'c0beb6'), tax=True, **OLD)
G('750 Park Avenue', 'dark brick with white balconies in level rows, stepping back at the top', '4e4842', '2/4.4*', tax=True, **ROWS2)
G('1040 Madison Avenue', 'dark brown brick with single windows above a white stone base', '4e4038', '1/2.6*', foot=(9, '1/2.8*', STONE), tax=True, **OLD)
G('2440 Broadway', 'grey-brown brick with single windows, a cornice', '6e6660', '1/2.6*', crown=(1.5, '524c46'), tax=True, **OLD)
G('1128 Park Avenue', 'olive-brown brick with single windows', '6e6850', '1/2.6*', tax=True, **OLD)
G('868 Amsterdam Avenue', 'tan brick with single windows in an even grid', '8e8060', '1/3.0*', tax=True, **{**APT, 'win': 1.4})
G('1230 Park Avenue', 'grey-buff brick with single windows', '8a8676', '1/2.6*', tax=True, **OLD)
G('355 Fifth Avenue (rear)', 'buff stone-coloured walls with windows in pairs between piers, arches near the top', 'a09680', '2/4.4*', tax=True, **PAIR)
G('636 Eleventh Avenue', 'a grey-green concrete loft with wide windows between piers', '7a8274', 'p1.0 g5.0*', floor=4.2, y=(.25, .9), deep=.4, tax=True)
G('765 Amsterdam Avenue', 'tan-brown brick with single windows and balconies down one side', '8a7450', '1/3.0*', tax=True, **{**APT, 'win': 1.4})
G('1505 Park Avenue (2)', 'dark brown brick towers with single windows in an even grid', '54483c', '1/3.0*', tax=True, **{**APT, 'win': 1.4})
G('2441 Broadway', 'red brick with single windows, white stone at the base and in a rich white top', '8a4638', '1/2.6*', foot=(9, '1/2.8*', STONE), crown=(4, 'c8c6be'), tax=True, **OLD)
G('1393 Lexington Avenue', 'dark brown brick with single windows above a dark base with wide openings', '4a3c34', '1/2.6*', tax=True, **OLD)
G('470 Third Avenue', 'grey-white brick with wide windows, stepping back at the top', 'b4b4ae', '2/4.4*', tax=True, **ROWS2)
G('192 Lexington Avenue', 'buff brick with windows in pairs between piers above a white shop base', 'a08e70', '2/4.4*', foot=(8, 'P1.2 g4.2*', dict(wall='c8c8c2', floor=4, y=(.1, .9), deep=.6)), tax=True, **PAIR)
G('The Belmont (320 East 46th Street)', 'a pale buff-pink tower with windows in an even grid', 'c0b0a4', '1/3.0*', tax=True, **APT)
G('The Bristol (300 East 56th Street)', 'a grey-buff tower with upright rows of dark windows and balconies', 'a09c8e', '1/3.0*', tax=True, **APT)
G('773 Lexington Avenue', 'cream-white brick with wide windows in level rows, stepping back at the top', 'c8c4b4', '2/4.4*', tax=True, **ROWS2)
G('1206 First Avenue', 'grey-white brick with wide windows in level rows', 'b8b8b4', '2/4.4*', tax=True, **ROWS2)
G('2482 Broadway', 'orange-brown brick with single windows above a stone base, a dark cornice', '8a5a3c', '1/2.6*', foot=6, crown=(1.5, '4a3a2e'), tax=True, **OLD)
G('820 Columbus Avenue', 'grey-brown brick with single windows in an even grid', '7a766a', '1/3.0*', tax=True, **{**APT, 'win': 1.4})
G('751 Park Avenue', 'dark grey-green brick with single windows, a wide dark cornice', '525850', '1/2.6*', crown=(1.5, '363a34'), tax=True, **OLD)
G('840 Park Avenue', 'pale buff brick with single windows above a banded stone base', 'b8ae98', '1/2.6*', foot=(10, '1/2.8*', dict(wall='a8a292', win=1.3, y=(.2, .86), deep=.5)), crown=(1.5, '9a9482'), tax=True, **OLD)
G('Lincoln-Amsterdam House (240 West 65th Street)', 'a dark brown brick tower with level rows of windows', '4a3e38', '2/4.4*', tax=True, **ROWS2)
G('169 Madison Avenue', 'olive-buff brick with windows in pairs between piers, a two-storey base and a cornice', '80785c', '2/4.4*', foot=lobby(8, 1.4, 4.0, colour='6e6850'), crown=(1.5, '5a5440'), tax=True, **PAIR)
G('2635 Broadway', 'dark grey-brown brick with single windows above a white stone base, a pale top', '5a544c', '1/2.6*', foot=(9, '1/2.8*', STONE), crown=(3, 'b8b6ac'), tax=True, **OLD)
G('170 Second Avenue', 'white-painted brick with single windows in an even grid', 'c8c8c4', '1/2.8*', tax=True, **OLD)
G('55 East End Avenue', 'dark grey-brown brick with white balconies in level rows', '5a564e', '2/4.4*', tax=True, **ROWS2)
G('330 Third Avenue', 'brown brick with wide windows, stepping back at the top', '6e5648', '2/4.4*', tax=True, **ROWS2)
G('166 Third Avenue', 'grey-white brick with wide windows in level rows, stepping back at the top', 'b8bab4', '2/4.4*', tax=True, **ROWS2)
G('The Concorde, 220 East 65th Street', 'a white tower with stacks of rounded balconies', 'c8c8c4', '1/3.2*', tax=True, **APT)
G('417 East 57th Street', 'a slim pale grey tower with level bands of blue-grey glass', 'b0b4b4', 'b1.5*', tax=True, **{**BAND, 'sill': '6a767c', 'floor': 2.9})
G('1166 Second Avenue', 'dark grey-brown brick with single windows above a white stone base', '56524a', '1/2.6*', foot=(9, '1/2.8*', STONE), tax=True, **OLD)
G('160 Riverside Drive', 'red-brown brick with single windows, pale stone at the top', '7e5244', '1/2.6*', crown=(3, 'c0b8a8'), tax=True, **OLD)
G('110 East End Avenue', 'grey-brown brick with wide windows and a stack of balconies', '6e6a62', '2/4.4*', tax=True, **ROWS2)
G('1045 Fifth Avenue', 'a narrow front of dark glass in level bands between pale side piers', '3e4244', 'b1.5*', sill='2a2e30', y=(.15, .97), deep=.2, floor=3.0, shine=.4, tax=True)
G('80 Riverside Drive', 'dark red-brown brick with single windows above a white stone base', '5e3e36', '1/2.6*', foot=(10, '1/2.8*', STONE), tax=True, **OLD)
G('1192 Park Avenue', 'dark grey-green brick with single windows', '4a4e46', '1/2.6*', tax=True, **OLD)
G("St. Martin's Tower (65 West 90th Street)", 'a slim red-buff brick tower with stacks of balconies and blank pale end walls', 'a8846e', '1/3.2*', tax=True, **APT)
G('327 Central Park West', 'pale buff-pink brick with single windows above a stone base', 'b8a898', '1/2.6*', foot=7, tax=True, **OLD)
G('588 West End Avenue', 'dark grey brick with single windows above a white two-storey base', '4a4a48', '1/2.6*', foot=(8, '1/2.8*', STONE), tax=True, **OLD)
G('470 Second Avenue', 'red-brown brick in steps with balconies at every corner', '7e4e44', '1/3.2*', tax=True, **APT)
G('950 Madison Avenue', 'orange-buff brick with single windows', 'a08458', '1/2.6*', tax=True, **OLD)
G('Brittany Hall (787 Broadway)', 'grey brick with single windows above a pale two-storey base, stepping back at the top', '7e7c74', '1/2.6*', foot=(8, '1/2.8*', STONE), tax=True, **OLD)
G('900 Madison Avenue', 'grey-buff brick with wide windows above a pale stone shop floor', '9a9684', '2/4.4*', foot=(5, 'P1.2 g4.0*', dict(wall='b8b4a6', floor=5, y=(.05, .85), deep=.6)), tax=True, **ROWS2)
G('The Churchill (300 East 40th Street)', 'a grey tower with windows in an even grid and a dark stack of balconies', '8a8c8a', '1/3.0*', tax=True, **APT)
G('Interchurch Center', 'a broad block of pale limestone with small single windows in an even grid', 'c8c6bc', '1/2.8*', win=1.1, y=(.3, .8), deep=.4, floor=3.7, tax=True)
G('50 Park Avenue', 'red brick with wide windows above a white stone base', '8a4e3c', '2/4.4*', foot=(8, '1/3.0*', STONE), tax=True, **ROWS2)
G('825 Columbus Avenue', 'a cream brick slab with wide windows in an even grid, the end walls dark', 'c0b8a4', '1/3.2*', tax=True, **APT)
G('607 West End Avenue', 'grey-brown brick with single windows, stepping back at the top', '6a625a', '1/2.6*', tax=True, **OLD)
G('515 West 59th Street', 'a dark brown brick slab with small windows in level rows', '4e3e36', '1/3.0*', tax=True, **{**APT, 'win': 1.4})
G('855 Park Avenue (5)', 'pale buff-pink walls with level bands of wide windows', 'c0ac98', 'b1.5*', tax=True, **{**BAND, 'sill': 'a89684', 'floor': 2.9})
G('1785 Third Avenue', 'grey-brown brick slabs with single windows in an even grid', '6e6a60', '1/3.0*', tax=True, **{**APT, 'win': 1.4})
G('162 Second Avenue', 'grey-buff brick with single windows in upright rows', '9a9686', '1/2.6*', tax=True, **OLD)
G('35 Park Avenue', 'grey-white brick with wide windows, stepping back at the top', 'b4b4ae', '2/4.4*', tax=True, **ROWS2)
G('260 Park Avenue South', 'olive-buff brick loft with windows in pairs between piers, tall stone piers at the foot', '7e765a', '2/4.4*', foot=lobby(9, 1.6, 4.0, colour='8a8468'), crown=(1.5, '5e5842'), tax=True, **PAIR)
G('428 York Avenue', 'a long olive-grey block with level bands of windows', '6e6c5c', 'b1.5*', tax=True, **{**BAND, 'sill': '56544a'})
G('173 Riverside Drive', 'pale grey-buff brick with single windows above a white stone base', 'a8a498', '1/2.6*', foot=(8, '1/2.8*', STONE), tax=True, **OLD)
G('484 Second Avenue', 'red-brown brick in steps with balconies at every corner', '7e4e44', '1/3.2*', tax=True, **APT)
G('1223 Lexington Avenue', 'white brick with wide windows, stepping back at the top', 'c8c8c4', '2/4.4*', tax=True, **ROWS2)
G('2791 Broadway', 'olive-buff brick with single windows above a white shop base', '86805e', '1/2.6*', foot=(6, '1/2.8*', STONE), tax=True, **OLD)
G('39 Fifth Avenue', 'dark grey-brown brick with single windows above a pale stone base', '56524a', '1/2.6*', foot=(6, '1/2.8*', STONE), tax=True, **OLD)
G('West Side Marquis (70 West 95th Street)', 'a pale red-buff brick slab with level rows of windows and balconies', 'b08e78', '2/4.4*', tax=True, **ROWS2)
G('116 Central Park South', 'white brick with wide windows in level rows', 'c8c8c4', '2/4.4*', tax=True, **ROWS2)
G('1404 Second Avenue', 'white brick with windows in an even grid', 'c8c8c4', '1/3.0*', tax=True, **APT)
G('295 First Avenue', 'red-buff brick with stacks of balconies', 'a8806c', '1/3.2*', tax=True, **APT)
G('865 Amsterdam Avenue', 'red-brown brick with single windows in an even grid', '7a5444', '1/3.0*', tax=True, **{**APT, 'win': 1.4})
G('New York Design Center (200 Lexington Avenue)', 'tan-brown brick with windows in pairs between piers, stepping back at the top', '8a7256', '2/4.4*', tax=True, **PAIR)
G('162 Avenue C 2', 'a grey-buff brick tower with balconies up both ends', '9c988a', '1/3.2*', tax=True, **APT)
G('232 Madison Avenue', 'buff-pink brick with narrow windows between tall close piers, a rich crown', 'a8846c', '1/2.2*', foot=lobby(8, 1.2, 3.4, colour='b89880'), tax=True, **{**SNG, 'win': 1.1, 'floor': 3.4})
G('570 Park Avenue', 'dark grey brick with single windows above a white stone base, a cornice', '4e4e4a', '1/2.6*', foot=(8, '1/2.8*', STONE), crown=(1.5, '3a3a36'), tax=True, **OLD)
G('1493 York Avenue', 'buff brick with wide windows in level rows', 'a89a7e', '2/4.4*', tax=True, **ROWS2)
G('Park Towers', 'a grey tower with windows in an even grid and balconies up the corner', '8a8c88', '1/3.0*', tax=True, **APT)
G('555 West 57th Street', 'a pale glass and metal box in upright strips with dark bands at the machine floors', 'b0b6ba', '1/1.6*', foot=lobby(8, 1.0, 4.6), win=1.3, sill='8a9296', y=(.08, .98), deep=.1, floor=3.8, shine=.4, tax=True)
G('Columbus Park Towers (100 West 94th Street)', 'a pale red-buff brick slab with level rows of windows and balconies', 'b08e78', '2/4.4*', tax=True, **ROWS2)
G('501 Lexington Avenue', 'pale buff brick with single windows above a stone base', 'b0a694', '1/2.6*', foot=7, tax=True, **OLD)
G('303 Lexington Avenue', 'buff-pink brick with single windows above a white stone base', 'b09a84', '1/2.6*', foot=(8, '1/2.8*', STONE), tax=True, **OLD)
G('70 Park Avenue', 'white-painted brick with single windows above a banded stone base', 'c8c8c4', '1/2.6*', foot=(8, '1/2.8*', dict(wall='b8b6ae', win=1.3, y=(.2, .86), deep=.5)), tax=True, **OLD)
G('135 Third Avenue', 'red-brown brick with wide windows, stepping back at the top', '6e4a40', '2/4.4*', tax=True, **ROWS2)
G('2400 Broadway', 'dark grey-brown brick with single windows above a shop base, a cornice', '4e4842', '1/2.6*', crown=(1.5, '3a3530'), tax=True, **OLD)
G('375 Riverside Drive', 'grey-buff brick with single windows above a banded base', '8a8878', '1/2.6*', foot=(8, '1/2.8*', dict(wall='7a786a', win=1.3, y=(.2, .86), deep=.5)), tax=True, **OLD)
G('64 Park Avenue', 'red brick with single windows above a pale shop floor', '8a4a3c', '1/2.6*', foot=(5, '1/3.0*', STONE), tax=True, **OLD)
G('2586 Broadway', 'grey-buff brick with single windows', '9a9686', '1/2.8*', tax=True, **OLD)
G('242 Park Avenue South', 'a pale grey-green loft with windows in threes between piers and a cornice', 'a8aea0', '3/5.6*', foot=lobby(8, 1.4, 4.4, colour='8e9488'), crown=(1.5, '7e8478'), tax=True, **LOFT)
G('The Montana (247 West 87th Street)', 'pale buff-pink brick with windows in an even grid, two towers on a broad base', 'b8a89c', '1/3.0*', tax=True, **APT)
G('329 Second Avenue', 'cream-pink brick with wide windows and balconies in level rows', 'c0ae98', '2/4.4*', tax=True, **ROWS2)
G('2460 Broadway', 'pale grey-buff brick with single windows, a dark shop base', 'a8a094', '1/2.6*', tax=True, **OLD)
G('1539 Lexington Avenue', 'dark brown brick with single windows in an even grid', '4e423a', '1/3.0*', tax=True, **{**APT, 'win': 1.4})
G('794 Madison Avenue', 'grey-buff brick with single windows above a white two-storey base', '8a8676', '1/2.6*', foot=(8, '1/2.8*', STONE), tax=True, **OLD)
G('130 West 67th Street', 'a tan brick tower with small windows in an even grid', 'a08c70', '1/2.8*', tax=True, **{**APT, 'win': 1.4})
G('85 Tenth Avenue', 'a broad buff brick warehouse with wide windows in threes between piers', '9a8a68', '3/5.8*', tax=True, **{**LOFT, 'floor': 4.2})
G('1180 Second Avenue', 'grey brick with single windows in an even grid', '8a8a86', '1/3.0*', tax=True, **{**APT, 'win': 1.4})
G('West River House (278 West 81st Street)', 'a dark brown brick tower with level rows of windows', '54463c', '2/4.4*', tax=True, **ROWS2)
G('LaGuardia High School (100 Amsterdam Avenue)', 'pale concrete with level bands of windows, standing on tall piers', 'c4c0b6', 'b1.5*', foot=lobby(8, 1.6, 5.0), tax=True, **{**BAND, 'sill': 'a8a49a', 'floor': 4.0})
G('455 First Avenue', 'white end walls and a front of dark red-brown bands with level windows', '6e4a44', 'b1.5*', tax=True, **{**BAND, 'sill': '4e3632', 'floor': 3.6})
G('33 East End Avenue', 'dark brown brick with wide windows wrapping the corners', '4e443c', '2/4.4*', tax=True, **ROWS2)
for _n in ('2210 Broadway', '2200 Broadway'):
    G(_n, 'grey-buff brick with single windows above a banded base, a wide cornice', '8a867a', '1/2.6*', foot=(9, '1/2.8*', dict(wall='7a766a', win=1.3, y=(.2, .86), deep=.5)), crown=(1.5, '6a665a'), tax=True, **OLD)
G('870 Eighth Avenue', 'dark brick with small windows in an even grid', '4a4642', '1/2.8*', tax=True, **{**APT, 'win': 1.3})
G('200 East 33rd Street', 'a grey-buff tower with balconies floor after floor', '9a9488', 'b1.6*', sill='4e4a44', tax=True, **BALC)
G('42 Eighth Avenue', 'tan brick with wide windows wrapping a rounded corner, stepping back at the top', 'a8906a', '2/4.4*', tax=True, **ROWS2)
G('Tisch School of the Arts (715 Broadway)', 'olive-buff brick loft with windows in threes between piers, a banded base and cornice', '8a8462', '3/5.6*', foot=lobby(9, 1.6, 4.0, colour='7a7456'), crown=(1.5, '5e5a42'), tax=True, **LOFT)
G('28 Fifth Avenue', 'brown brick with single windows above a pale base of tall arches, a pale band at the top', '7a5e44', '1/2.6*', foot=(8, '1/3.6*', dict(wall='b8b2a2', win=2.0, y=(.1, .88), deep=.6, floor=4.0)), crown=(2, 'b0aa9c'), tax=True, **OLD)
G('2477 Broadway', 'tan brick with tall single windows between piers, curved gables at the top', 'a08460', '1/2.4*', foot=7, tax=True, **OLD)
G('2260 Broadway', 'pale cream brick with single windows above a stone base', 'c0b8a4', '1/2.6*', foot=7, tax=True, **OLD)
G('The Brevard (245 East 54th Street)', 'a brown brick tower with windows in a tight even grid, on a white base', '6a5448', '1/2.8*', foot=(5, '1/3.0*', STONE), tax=True, **APT)
G('10 Gracie Square', 'dark brown brick with single windows, a broken skyline of gables', '463a32', '1/2.8*', tax=True, **OLD)
G('1650 Broadway', 'dark grey-brown brick with windows in pairs between piers', '4e4a44', '2/4.4*', tax=True, **PAIR)
G('509 Avenue of the Americas', 'orange-buff brick with wide windows and balconies in level rows', 'a88454', '2/4.4*', tax=True, **ROWS2)
G('1067 Madison Avenue', 'dark grey brick with wide windows wrapping a rounded corner', '4e4e4c', '2/4.4*', tax=True, **ROWS2)
G('Rubin Hall (35 Fifth Avenue)', 'olive-buff brick with single windows above a white stone base', '8a8262', '1/2.6*', foot=(8, '1/2.8*', STONE), tax=True, **OLD)
G('190 Riverside Drive', 'red-brown brick with single windows in rounded bays, a wide dark cornice', '7a4a3e', '1/2.6*', crown=(1.5, '3e2e28'), tax=True, **OLD)
G('1281 Park Avenue', 'grey-brown brick tower with single windows in an even grid', '6e6a5e', '1/3.0*', tax=True, **{**APT, 'win': 1.4})
G('235 Park Avenue South', 'buff brick loft with windows in pairs between piers, tall stone piers at the foot', 'a09478', '2/4.4*', foot=lobby(9, 1.6, 4.0, colour='b0a890'), tax=True, **PAIR)
G('530 East 72nd Street', 'grey-brown brick with wide windows and balconies, stepping back at the top', '7e7468', '2/4.4*', tax=True, **ROWS2)
G('54 Eighth Avenue', 'tan brick with wide windows wrapping rounded corners, stepping back at the top', 'a08e6c', '2/4.4*', tax=True, **ROWS2)
G('809 Madison Avenue', 'dark brown brick with single windows above a pale stone base', '463a34', '1/2.8*', foot=(8, '1/2.8*', STONE), tax=True, **OLD)
G('5 Park Avenue', 'grey-buff brick with wide windows, stepping back at the top', '9a9484', '2/4.4*', tax=True, **ROWS2)
G('640 West End Avenue', 'pale grey brick with single windows above a dark stone base, a wide cornice', 'a8a8a2', '1/2.6*', foot=(9, '1/2.8*', dict(wall='5e5a54', win=1.3, y=(.2, .86), deep=.5)), crown=(1.5, '8a8a84'), tax=True, **OLD)
G('Bentley Hotel building, 500 East 62nd Street', 'a dark glass tower with pale level bands floor after floor', '3a3836', 'b1.5*', sill='b0aca0', y=(.3, .95), deep=.2, floor=3.2, tax=True)
G('221 Lexington Avenue', 'dark grey-brown brick with wide windows in level rows', '4e4a44', '2/4.4*', tax=True, **ROWS2)
G('1588 Third Avenue', 'tan brick with single windows and stacks of dark balconies', '9a8a6e', '1/3.0*', tax=True, **{**APT, 'win': 1.4})
G('1545 Madison Avenue', 'tan-brown brick slabs with single windows in an even grid', '8a7a62', '1/3.0*', tax=True, **{**APT, 'win': 1.4})
G('1349 Lexington Avenue', 'dark red-brown brick with single windows above a cream two-storey base', '5e4238', '1/2.6*', foot=(8, '1/2.8*', dict(wall='c4bca4', win=1.3, y=(.2, .86), deep=.4)), tax=True, **OLD)
G('715 Broadway', 'olive-buff brick loft with windows in threes between piers, a banded base and cornice', '8a8462', '3/5.6*', foot=lobby(9, 1.6, 4.0, colour='7a7456'), crown=(1.5, '5e5a42'), tax=True, **LOFT)
G('The Dorchester (131 Riverside Drive)', 'red brick with single windows above a white stone base three storeys high', '7e4a3c', '1/2.6*', foot=(11, '1/2.8*', STONE), tax=True, **OLD)
G('New Hendrik Hudson (2841 Broadway)', 'dark grey brick with single windows above a white stone base, a rich white top', '4e4e4a', '1/2.6*', foot=(10, '1/2.8*', STONE), crown=(4, 'c4c2b8'), tax=True, **OLD)
G('443 Third Avenue', 'a dark brown brick slab with single windows far apart', '463c36', '1/3.4*', tax=True, **{**APT, 'win': 1.4})
G('237 Madison Avenue', 'brown brick with single windows above a pale stone base with arches', '6a5644', '1/2.6*', foot=(9, '1/3.6*', dict(wall='c0b8a8', win=2.0, y=(.1, .88), deep=.6, floor=4.5)), tax=True, **OLD)
G('41 Park Avenue', 'dark brown brick with wide windows and balconies, stepping back at the top', '4e4038', '2/4.4*', tax=True, **ROWS2)
G('315 Lexington Avenue', 'dark brown brick with single windows, stepping back at the top', '4a3e36', '1/2.6*', tax=True, **OLD)
G('1095 Madison Avenue', 'dark grey-brown brick with single windows and a cornice', '4e4a44', '1/2.6*', crown=(1.5, '3a3632'), tax=True, **OLD)
G('726 Broadway', 'buff brick loft with wide windows in threes between piers', 'a09470', '3/5.6*', foot=lobby(8, 1.4, 4.2, colour='8e8464'), tax=True, **LOFT)
G('1545 Madison Avenue (2)', 'tan-brown brick slabs with single windows in an even grid', '8a7a62', '1/3.0*', tax=True, **{**APT, 'win': 1.4})
G('2632 Broadway', 'dark grey-brown brick with single windows above a pale base, a wide dark cornice', '4e4842', '1/2.6*', foot=(6, '1/2.8*', STONE), crown=(1.5, '2e2a26'), tax=True, **OLD)
G('592 Fifth Avenue', 'pale stone with tall narrow windows between close piers', 'c4bcb4', '1/1.8*', foot=lobby(8, 1.2, 3.6), win=1.0, y=(.15, .9), deep=.5, floor=3.8, tax=True)
G('119 Madison Avenue', 'dark red-brown brick with single windows, a pale crown that steps back', '5a4238', '1/2.6*', crown=(4, 'a8aca4'), tax=True, **OLD)
G('323 Second Avenue', 'red-brown brick with single windows', '7a4a3c', '1/2.6*', tax=True, **OLD)
G('2410 Broadway', 'dark grey-brown brick with single windows above a white shop base', '463f3a', '1/2.6*', foot=(6, '1/2.8*', STONE), tax=True, **OLD)
G('102 Madison Avenue', 'olive-brown brick loft with windows in pairs between piers, a pale top', '6a6248', '2/4.4*', foot=lobby(8, 1.4, 4.0, colour='8a8468'), crown=(3, 'a8a288'), tax=True, **PAIR)
G('444 Park Avenue South', 'a cream loft with wide windows in threes between piers', 'c4bea8', '3/5.6*', foot=lobby(8, 1.4, 4.2, colour='a8a28e'), tax=True, **LOFT)
G('135 Madison Avenue', 'dark brick loft with pale stone bands at every floor, windows in pairs', '4a4640', '2/4.4*', sill='a8a498', foot=lobby(8, 1.4, 4.0, colour='8a867a'), tax=True, **{k: v for k, v in PAIR.items()})
G('2508 Broadway', 'grey stone-coloured front with single windows in strong frames, banded at the base', '8a8a8c', '1/2.8*', foot=(7, '1/2.8*', dict(wall='a4a4a2', win=1.3, y=(.2, .86), deep=.5)), tax=True, **OLD)
G('1133 Madison Avenue', 'pale buff brick with single windows above a banded stone base', 'b0a890', '1/2.6*', foot=(8, '1/2.8*', dict(wall='a09880', win=1.3, y=(.2, .86), deep=.5)), tax=True, **OLD)
G('Franklin Towers (333 West 86th Street)', 'dark brown brick with single windows, stepping back at the top', '4e3e36', '1/2.6*', tax=True, **OLD)
G('2240 Broadway', 'pale buff-pink brick with single windows above a shop base, a dark cornice', 'c0b0a4', '1/2.8*', crown=(1.5, '4a4a44'), tax=True, **OLD)
G('450 Park Avenue South', 'a cream loft with windows in pairs between piers, a cornice', 'c0b8a0', '2/4.4*', crown=(1.5, 'a09a84'), tax=True, **PAIR)
G('15 Park Avenue', 'dark brown brick with single windows above a white stone base with a row of arches', '54463c', '1/2.6*', foot=(8, '1/2.8*', STONE), tax=True, **OLD)
G('353 East 83rd Street', 'white brick with wide windows in level rows', 'c8c8c4', '2/4.4*', tax=True, **ROWS2)
G('200 West 86th Street', 'pale buff-pink brick with single windows, stepping back at the top', 'c0b0a4', '1/2.6*', tax=True, **OLD)
G('147 Madison Avenue', 'dark grey-green brick loft with windows in threes between piers above a pale stone base', '4e544c', '3/5.6*', foot=(9, 'P1.4 g4.2*', dict(wall='a8a698', floor=4.5, y=(.1, .9), deep=.6)), tax=True, **LOFT)
G('227 Third Avenue', 'red-orange brick with wide windows in level rows, stepping back at the top', '9a563c', '2/4.4*', tax=True, **ROWS2)
G('220 Madison Avenue', 'buff-pink brick with single windows in an even grid', 'b09880', '1/2.8*', tax=True, **OLD)
G('1435 Lexington Avenue', 'olive-buff brick with single windows', '8a8060', '1/2.6*', tax=True, **OLD)
G('1429 Lexington Avenue', 'dark grey brick with single windows', '4e4e4a', '1/2.6*', tax=True, **OLD)
G('1543 Second Avenue', 'tan brick with wide windows in level rows', 'a09478', '2/4.4*', tax=True, **ROWS2)
G('302 West 80th Street', 'white-pink brick with wide windows wrapping the corners, stepping back at the top', 'c8c0bc', '2/4.4*', tax=True, **ROWS2)
G('1415 Lexington Avenue', 'dark grey-brown brick with single windows', '46423e', '1/2.6*', tax=True, **OLD)
G('389 Fifth Avenue', 'tan-brown brick with windows in pairs between piers, stepping back at the top', '8a7658', '2/4.4*', tax=True, **PAIR)
G('254 Park Avenue South', 'a white loft with wide windows in threes between piers, tall piers at the foot', 'c8c8c2', '3/5.6*', foot=lobby(9, 1.6, 4.0, colour='b0b0aa'), tax=True, **LOFT)
G('975 Lexington Avenue', 'dark brown brick with single windows', '463c34', '1/2.6*', tax=True, **OLD)
G('16 Park Avenue', 'red-brown brick with single windows above a white base', '7e5646', '1/2.6*', foot=(6, '1/2.8*', STONE), tax=True, **OLD)
G('De Hostos Apartments (201 West 93rd Street)', 'a pale buff-pink slab with few narrow windows in upright rows', 'c0aca0', '1/3.4*', tax=True, **{**APT, 'win': 1.2})
G('Yorkshire Towers, 305 East 86th Street', 'white-grey brick with single windows in an even grid and balconies', 'bcbcb6', '1/3.0*', tax=True, **{**APT, 'win': 1.4})
G('993 Lexington Avenue', 'grey brick with single windows', '7a7c78', '1/2.6*', tax=True, **OLD)
G('51 Park Avenue', 'brown brick with single windows above a white stone base', '6e5648', '1/2.6*', foot=(8, '1/2.8*', STONE), tax=True, **OLD)
G('17 Park Avenue', 'dark brown brick with single windows above a white stone base', '54463c', '1/2.6*', foot=(8, '1/2.8*', STONE), tax=True, **OLD)
G('50 East 79th Street', 'dark brick with wide windows in level rows, the top stepping back in terraces', '4a4640', '2/4.4*', tax=True, **ROWS2)
G('1697 Broadway', 'tan-orange brick with single windows in upright rows', 'a08050', '1/2.6*', tax=True, **OLD)
G('362 Second Avenue', 'dark red-brown brick with single windows', '5a4038', '1/2.6*', tax=True, **OLD)
G('1470 First Avenue', 'grey-white brick with single windows in an even grid', 'b4b4b0', '1/3.0*', tax=True, **{**APT, 'win': 1.4})
G('110 West 104th Street', 'grey-brown brick with single windows in an even grid', '7a766a', '1/3.0*', tax=True, **{**APT, 'win': 1.4})
G('Manhattan House, 200 East 66th Street', 'a long white-grey brick slab with wide windows and white balconies at the corners of each wing', 'c4c4c0', '2/4.4*', tax=True, **ROWS2)
G('23 Greenwich Avenue', 'white brick with long balconies in level rows on a pointed lot', 'c8c8c4', 'b1.6*', sill='5a5a58', tax=True, **BALC)
G('The Episcopal Church Center (815 Second Avenue)', 'pale buff walls with narrow windows between close uprights, arches at the foot', 'c0b4a0', '1/1.8*', foot=(8, 'P1.6 g4.0*', dict(wall='c0b4a0', floor=7, y=(.05, .85), deep=.8)), win=1.0, y=(.2, .9), deep=.4, floor=3.7, tax=True)
G('371 Second Avenue', 'red-brown brick with single windows', '6e4a3a', '1/2.6*', tax=True, **OLD)
G('184 Lexington Avenue', 'cream brick with stacks of dark balconies', 'c0b894', '1/3.2*', tax=True, **APT)
G('443 Park Avenue South', 'olive-brown brick loft with windows in pairs between piers, a pale stone base with arches and a dark cornice', '5e5a48', '2/4.4*', foot=(9, 'P1.4 g4.0*', dict(wall='a8a694', floor=4.5, y=(.1, .88), deep=.6)), crown=(1.5, '3a3830'), tax=True, **PAIR)
G('301 West 87th Street', 'white-pink brick with wide windows wrapping the corners, stepping back at the top', 'c8c0bc', '2/4.4*', tax=True, **ROWS2)
