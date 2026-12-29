"""The buildings of fronts_south.py, each with what is known about its front and from where. LP-nnnn is the designation report of the city's Landmarks Preservation Commission
(https://s-media.nyc.gov/agencies/lpc/lp/nnnn.pdf). Everything a line does not name is by eye or a guess: the sizes of windows, how light a band is, how deep windows lie.

A row: name as in icons.json, then one dict for each group of walls: rows=[(up to this height in metres, what), ...] from the ground up (below 0: down from the top of the walls),
and only=(from, to) degrees if it is for walls that look one way (0 east, 90 north). S, P, C and U are explained in fronts_south.py.
"""
from fronts_south import C, P, S, U



def tri(base, crown, shaft, foot, cap, band=1.08, high=1., top=1.2, more=(), cornice=None):
    """The three parts of an old office tower: `foot` up to `base` metres, a band, `shaft`, a band, `cap` on the top `crown` metres, a cornice. more: [(height, what)] bands and zones within the shaft."""
    return [(base, foot), (base + high, P(band)), *[(z, w) for z, w in more], (-crown, shaft), (-crown + high, P(band)), (-top, cap), (999, P(cornice or band + .04))]


def old(base, crown, shaft, foot, cap, band=1.07):
    """As tri, cheaper (four rows) and measured from the foot of the walls: for the towers drawn from memory."""
    return dict(rel=True, rows=[(base, foot), (base + .9, P(band)), (-crown, shaft), (-crown + .9, P(band)), (999, cap)])



def classic(base=11., crown=8., pair=False, own=False):
    """By type: an office building of 1895 to 1925, on the building's own bays and storeys. A base with wide windows, a shaft (windows in pairs if `pair`), a top under a cornice."""
    g = dict(group=2, gap=.3, x=(.2, .8)) if pair else {} if own else dict(x=(.27, .73))   # own: the wide windows the building had
    return old(base, crown, S(y=(.22, .8), deep=.4, **g), S(wide=2, n=max(2, round(base / 3.8)), x=(.18, .82), y=(.12, .86), wall=.95, deep=.6), S(n=2, x=(.26, .74), y=(.1, .92), deep=.8))


def deco(base=8., crown=7.):
    """By type: an office building of 1926 to 1933. A base with wide windows, then windows in upright rows between unbroken piers, the top a little lighter."""
    return dict(rel=True, rows=[(base, S(wide=2, n=max(2, round(base / 3.8)), x=(.16, .84), y=(.1, .88), wall=.93, deep=.6)), (base + .9, P(1.06)), (-crown, S(x=(.27, .73), y=(.14, .94), sill=.85, deep=.5)), (999, S(x=(.3, .7), y=(.1, .96), wall=1.06, deep=.6))])


def flats(base=7.4, crown=6.4):
    """By type: an apartment house of the 1920s. Two storeys of pale stone, brick above with the windows as they were, the top two storeys set off by a band."""
    return dict(rel=True, rows=[(base, S(n=2, x=(.26, .74), y=(.2, .84), wall='a59e92', deep=.4)), (base + .6, P('a59e92')), (-crown, S(y=(.24, .8))), (-crown + .6, P('a59e92')), (999, S(n=2, x=(.28, .72), y=(.2, .86), deep=.5))])


def ribbon(): return dict(rows=[(999, S(x=(.02, .98), y=(.3, .8), deep=.2))])   # by type: an office building of 1955 to 1965 with windows in unbroken bands


ROWS = [
    # LP-1512: marble; long sides in bays of paired square-headed windows between pilasters, 9 + 3 + 7 bays; a three-storey base under a heavy cornice; more cornices up the shaft;
    # the two top storeys held together by arches under a rich cornice, round-arched windows at the top storey. By eye: all sizes.
    ('346 Broadway (New York Life)', dict(rows=[
        (12.9, S(bay=3.21, n=2, group=2, gap=.5, x=(.2, .8), y=(.12, .84), wall=1.06, deep=.5)), (13.9, P(1.12)),
        (-10.6, S(bay=3.21, floor=4.4, group=2, gap=.45, x=(.22, .78), y=(.2, .8), deep=.4)), (-9.6, P(1.1)),
        (-1.2, S(bay=3.21, n=2, group=2, gap=.45, x=(.2, .8), y=(.16, .9), deep=.6)), (999, P(1.14))])),
    # LP-2024 (Park Row front): two end piers of rusticated stone with three windows a storey, a recessed middle of five bays between pilasters, cornices above the 5th, 10th and further storeys.
    # By eye: which storeys the upper cornices sit on, all sizes. Sides and back stay as they were.
    ('Park Row Building', dict(only=(95, 125), rows=[
        (18.4, U([(7.2, S(bay=3.6, floor=3.7, x=(.2, .8), y=(.14, .86), wall=.93))], [(3.72, S(bay=3.72, floor=3.7, x=(.1, .9), y=(.1, .9), deep=.7))])), (19.5, P(1.1)),
        (40.6, U([(7.2, S(bay=2.4, floor=3.7, x=(.3, .7), y=(.22, .8), wall=.93))], [(3.72, S(bay=3.72, floor=3.7, x=(.14, .86), y=(.16, .86), deep=.7))])), (41.6, P(1.1)),
        (62.8, U([(7.2, S(bay=2.4, floor=3.7, x=(.3, .7), y=(.22, .8), wall=.93))], [(3.72, S(bay=3.72, floor=3.7, x=(.14, .86), y=(.16, .86), deep=.7))])), (63.8, P(1.1)),
        (-9.5, U([(7.2, S(bay=2.4, floor=3.7, x=(.3, .7), y=(.22, .8), wall=.93))], [(3.72, S(bay=3.72, floor=3.7, x=(.14, .86), y=(.16, .86), deep=.7))])), (-8.3, P(1.12)),
        (-1.3, U([(7.2, S(bay=2.4, floor=3.7, x=(.3, .7), y=(.2, .84), wall=.93))], [(3.72, S(bay=3.72, n=1, x=(.2, .8), y=(.06, .9), deep=.9))])), (999, P(1.14))])),
    # LP-1948: red brick and brownstone-coloured terra cotta over two storeys of cast iron; continuous piers alternating with paired windows on all three fronts; seven storeys of midsection, a bracketed cornice over the ninth storey.
    # By eye: the colour of the iron and of the terra cotta, all sizes.
    ('Potter Building', dict(rows=[
        (9.2, S(bay=2.1, n=2, group=2, gap=.2, x=(.1, .9), y=(.08, .88), wall='5b4a43', deep=.5)), (10., P('6a4a3c')),
        (40.8, S(bay=2.1, floor=4.4, group=2, gap=.3, x=(.2, .8), y=(.2, .82), sill='6a4a3c', deep=.45)), (41.9, P('6a4a3c')),
        (-1.4, S(bay=2.1, n=2, group=2, gap=.3, x=(.2, .8), y=(.18, .86), sill='6a4a3c', deep=.45)), (999, P('6a4a3c'))])),
    # LP-2038: five storeys of rusticated grey granite (a large round arch in each bay below, colossal paired arches above), then grey Roman brick and buff terra cotta in three sections of four storeys:
    # paired windows in each of the five bays, the first storey of a section plain between band courses, the three above it in a colossal surround. By eye: the top, all sizes and colours.
    ('150 Nassau Street (American Tract Society)', dict(rows=[
        (9.8, S(bay=5.8, n=1, x=(.2, .8), y=(.05, .86), wall='86868a', deep=.9)), (10.6, P('8f8f92')),
        (17.6, S(bay=2.9, n=1, group=2, gap=.45, x=(.2, .8), y=(.06, .9), wall='86868a', deep=.7)), (18.4, P('99958c')),
        (22.3, S(bay=2.9, floor=3.9, group=2, gap=.3, x=(.24, .76), y=(.2, .8))), (34.2, S(bay=2.9, n=1, group=2, gap=.3, x=(.2, .8), y=(.03, .95), deep=.6)), (35., P('99958c')),
        (38.9, S(bay=2.9, floor=3.9, group=2, gap=.3, x=(.24, .76), y=(.2, .8))), (50.8, S(bay=2.9, n=1, group=2, gap=.3, x=(.2, .8), y=(.03, .95), deep=.6)), (51.6, P('99958c')),
        (55.5, S(bay=2.9, floor=3.9, group=2, gap=.3, x=(.24, .76), y=(.2, .8))), (67.4, S(bay=2.9, n=1, group=2, gap=.3, x=(.2, .8), y=(.03, .95), deep=.6)), (68.4, P('99958c')),
        (999, S(bay=2.9, floor=3.9, group=2, gap=.3, x=(.22, .78), y=(.16, .86)))])),
    # LP-2031: two storeys of grey granite, Indiana limestone from the 3rd to the 14th storey, terra cotta on the top two; arcades several storeys high between prominent piers:
    # four-storey arches from the 6th to the 9th storey, two-storey ones at the 10th-11th and 12th-13th, two or three arches in the wide bays. By eye: heights of the storeys, all sizes.
    ('41 Park Row (New York Times)', dict(rows=[
        (14., S(bay=3.6, n=1, x=(.12, .88), y=(.06, .88), wall='84847f', deep=.8)), (26.4, S(bay=3.1, n=1, group=2, gap=.4, x=(.2, .8), y=(.05, .93), deep=.8)), (27.3, P(1.08)),
        (43.6, S(bay=3.1, n=1, group=2, gap=.4, x=(.2, .8), y=(.02, .95), deep=.9)), (44.4, P(1.08)),
        (52.4, S(bay=2.07, n=1, group=3, gap=.3, x=(.2, .8), y=(.03, .93), deep=.8)), (60.2, S(bay=2.07, n=1, group=3, gap=.3, x=(.2, .8), y=(.03, .93), deep=.8)), (61., P(1.08)),
        (-1.2, S(bay=2.07, floor=4.1, group=3, gap=.3, x=(.24, .76), y=(.2, .82), wall='a39a86')), (999, P('a39a86'))])),
    # LP-1967 names red brick with tan stone over a granite base and the two pyramid towers (drawn by wallst.py). By eye: bands of stone on every storey, all sizes.
    ('Temple Court (5 Beekman Street)', dict(rows=[
        (8.4, S(bay=3.6, n=2, x=(.16, .84), y=(.1, .84), wall='8b867b', deep=.6)), (9.2, P('9a8f7c')),
        (-8.6, S(bay=2.7, floor=4.2, x=(.26, .74), y=(.2, .8), sill='9a8f7c', deep=.45)), (-7.8, P('9a8f7c')),
        (-1., S(bay=2.7, n=2, x=(.22, .78), y=(.16, .88), sill='9a8f7c', deep=.5)), (999, P('9a8f7c'))])),
    # LP-1753: three parts in three colours: a base of pale red granite, a shaft of red and dark brick, a top of beige terra cotta with coloured glazes and an arcade under a copper cornice.
    # By eye: where the parts change, all sizes, the green of the cornice.
    ('Broadway-Chambers Building', dict(rows=[
        (13., S(bay=4.2, n=1, x=(.2, .8), y=(.05, .84), wall='9a857c', deep=.7)), (14., P('a08c82')),
        (-16.4, S(bay=2.1, floor=3.8, group=2, gap=.5, x=(.24, .76), y=(.22, .8))), (-15.4, P('a59a80')),
        (-5., S(bay=2.1, n=2, group=2, gap=.5, x=(.22, .78), y=(.16, .84), wall='a59a80')), (-1.6, S(bay=2.1, n=1, group=2, gap=.4, x=(.18, .82), y=(.1, .92), wall='a59a80', deep=.9)), (999, P('5f8b79'))])),
    # LP-1243 gives the size and the white terra cotta; from memory of the building, not checked on a photo: tall arched windows at the foot, windows in pairs between piers that run to the top, a rich top under the green roof.
    ('Liberty Tower', dict(rows=tri(14.5, 19.5, S(bay=2.35, floor=3.75, group=2, gap=.3, x=(.2, .8), y=(.2, .82), deep=.4), S(bay=4.7, n=2, x=(.16, .84), y=(.08, .88), deep=.6), S(bay=2.35, n=5, group=2, gap=.3, x=(.18, .82), y=(.1, .9), deep=.7)))),
    # LP-0054 is one page. From memory, not checked: a palace of rough stone with small square windows in rows and an arcade under the roof.
    ('Federal Reserve Bank of New York', dict(rows=[(-14.4, S(bay=4.3, floor=4.7, x=(.36, .64), y=(.26, .7), deep=.6)), (-13.4, P(.9)), (-5.2, S(bay=4.3, n=2, x=(.32, .68), y=(.18, .78), deep=.5)), (-1., S(bay=2.15, n=1, x=(.2, .8), y=(.08, .94), deep=1.2)), (999, P(.88))])),
    # LP-1949: grey granite; a three-storey colonnade over a rusticated first storey; the newer wings in buff limestone with grey aluminium spandrels between narrow piers. From memory: plain shaft, a second colonnade under the stepped pyramid.
    ('14 Wall Street (Bankers Trust)', dict(rows=tri(24., 13., S(bay=2.4, floor=3.75, x=(.3, .7), y=(.2, .78), sill='7f8284', deep=.4), S(bay=4.4, n=1, x=(.26, .74), y=(.04, .9), wall=.95, deep=1.), S(bay=2.4, n=1, x=(.3, .7), y=(.05, .95), deep=1.)))),
    # LP-1934: banded piers and rectangular windows in the shaft, arched windows on the 15th storey, a two-storey colonnade of pilasters at the top between plain storeys, a massive cornice, two set-back storeys.
    # From memory: the colonnade of the base. By eye: all heights.
    ('100 Broadway (American Surety)', dict(rows=[(16., S(bay=4.6, n=1, x=(.24, .76), y=(.04, .9), deep=1.2)), (20., S(bay=2.5, n=1, x=(.3, .7), y=(.2, .8))), (21., P(1.08)), (70., S(bay=2.5, floor=3.9, x=(.3, .7), y=(.22, .8), deep=.4)), (71., P(1.08)),
        (75., S(bay=2.5, n=1, x=(.3, .7), y=(.2, .85))), (83., S(bay=2.5, n=1, x=(.26, .74), y=(.05, .95), deep=.9)), (87., S(bay=2.5, n=1, x=(.3, .7), y=(.2, .8))), (89.5, P(1.1)), (999, S(bay=2.5, floor=3.9, x=(.28, .72), y=(.2, .82)))])),
    # LP-1557 (and the twin, LP-1558): Gothic in limestone; at the top an arcade of double-height arched windows between buttresses. From memory: tall arched windows in the base. By eye: all sizes.
    ('111 Broadway (Trinity Building)', dict(rows=tri(17., 9.5, S(bay=2.4, floor=3.85, group=2, gap=.3, x=(.22, .78), y=(.2, .82), deep=.4), S(bay=3.6, n=2, x=(.18, .82), y=(.08, .88), deep=.6), S(bay=2.4, n=1, group=2, gap=.3, x=(.2, .8), y=(.05, .92), deep=.8)))),
    ('115 Broadway (U.S. Realty Building)', dict(rows=tri(18., 9.5, S(bay=2.2, floor=3.8, group=2, gap=.3, x=(.22, .78), y=(.2, .82), deep=.4), S(bay=4.2, n=2, x=(.18, .82), y=(.08, .88), deep=.6), S(bay=2.2, n=1, group=2, gap=.3, x=(.2, .8), y=(.05, .92), deep=.8)))),
    # LP-1933: a four-storey base with a cornice over the first storey and one on top, a triumphal arch as entrance. From memory: a plain shaft of white granite, loggias with columns near the top.
    ('71 Broadway (Empire Building)', dict(rows=tri(18., 13., S(bay=2.6, floor=4., x=(.3, .7), y=(.22, .8), deep=.4), S(bay=4.4, n=2, x=(.2, .8), y=(.08, .86), deep=.7), S(bay=2.6, n=1, x=(.28, .72), y=(.05, .94), deep=1.)))),
    # LP-1932: a three-storey granite base with a two-storey colonnade and large arched windows, white brick above. From memory: a colonnade at the top as well.
    ('65 Broadway (American Express)', dict(rows=tri(18., 12., S(bay=2.6, floor=3.9, x=(.28, .72), y=(.22, .8), deep=.35), S(bay=5.2, n=1, x=(.22, .78), y=(.05, .86), wall=.9, deep=1.), S(bay=2.6, n=1, x=(.28, .72), y=(.05, .94), deep=.9)))),
    # LP-1930: a formal base with large arched windows and pilasters on the second and third storeys. From memory: a plain limestone shaft, a colonnade under the stepped top.
    ('26 Broadway (Standard Oil Building)', dict(rows=tri(23., 12., S(bay=2.5, floor=3.9, x=(.3, .7), y=(.22, .8), deep=.4), S(bay=4.4, n=1, x=(.22, .78), y=(.05, .86), deep=.9), S(bay=2.5, n=1, x=(.28, .72), y=(.05, .94), deep=1.)))),
    # LP-1928: limestone; a four-storey rusticated base with double-height arched entrances; at the crown a loggia with paired columns as at the base. By eye: all sizes.
    ('25 Broadway (Cunard Building)', dict(rows=tri(18., 11., S(bay=2.6, floor=3.9, x=(.28, .72), y=(.22, .8), deep=.4), S(bay=6.4, n=1, x=(.26, .74), y=(.04, .8), wall=.95, deep=1.), S(bay=2.6, n=1, group=2, gap=.5, x=(.2, .8), y=(.05, .94), deep=1.1)))),
    # LP-2056: two storeys of rusticated limestone, four of tan brick, yellow brick with narrow red bands above; each bay has paired windows between broad brick piers. By eye: the top, all sizes and colours.
    ('17 Battery Place (Whitehall Building)', dict(rows=[(7.3, S(bay=5., n=2, group=2, gap=.5, x=(.2, .8), y=(.1, .86), wall='a39d90', deep=.6)), (8.2, P('a39d90')), (22.8, S(bay=2.5, floor=3.65, group=2, gap=.4, x=(.22, .78), y=(.22, .8), wall='a08a70')), (23.7, P('a39d90')),
        (-12., S(bay=2.5, floor=3.65, group=2, gap=.4, x=(.22, .78), y=(.22, .8), wall='a8925f', sill='8b5a48')), (-11.1, P('a39d90')), (-1.2, S(bay=2.5, n=3, group=2, gap=.4, x=(.2, .8), y=(.14, .9), wall='a8925f', deep=.7)), (999, P('a39d90'))])),
    # LP-1984: nine bays on West Street, single end bays and seven double ones; a two-storey arcade and a third storey as the base; storeys 17 to 19 a very ornate three-storey arcade of windows. From memory: granite below, white terra cotta, copper roof.
    ('90 West Street', dict(rows=[(16., S(bay=5.75, n=1, x=(.18, .82), y=(.05, .85), wall='8c8377', deep=.8)), (17., P(1.06)), (-16.2, C(2.9, S(bay=2.9, floor=3.8, x=(.3, .7), y=(.2, .82)), S(bay=2.875, floor=3.8, group=2, gap=.3, x=(.22, .78), y=(.2, .82)))), (-15.2, P(1.06)),
        (-3.8, S(bay=2.875, n=1, group=2, gap=.3, x=(.2, .8), y=(.03, .95), wall=1.05, deep=.9)), (-.9, S(bay=2.875, n=1, group=2, gap=.3, x=(.24, .76), y=(.15, .85), wall=1.05)), (999, P('5f8b79'))])),
    # LP-2194: a three-storey base, then the storeys in groups of three, each with wide stone spandrels capped by a cornice, all with giant orders of columns. By eye: all sizes.
    ('195 Broadway', dict(rows=[(19.6, S(bay=4.5, n=1, x=(.26, .74), y=(.03, .92), deep=1.2)), (20.8, P(1.06)), *[z for k in range(1, 8) for z in ((7 + 12.6 * k + 12.4, S(bay=4.5, n=3, x=(.26, .74), y=(.14, .9), deep=1.)), (7 + 12.6 * k + 13.8, P(1.06)))], (999, S(bay=4.5, floor=4.2, x=(.26, .74), y=(.14, .9), deep=1.))])),
    # LP-2025: a three-storey base, nine storeys between, a two-storey cap; ten bays above the second storey on Wall Street. From memory: tall arched windows in the base.
    ('48 Wall Street (Bank of New York)', dict(rows=tri(17., 9., S(bay=2.5, floor=3.65, x=(.3, .7), y=(.24, .78), deep=.4), S(bay=7.6, n=1, x=(.24, .76), y=(.06, .86), deep=.9), S(bay=2.5, n=2, x=(.28, .72), y=(.12, .9), deep=.7)))),
    # LP-0040 is one page. Known to everybody: two colonnades of twelve granite columns, one on the other. By eye: all sizes.
    ('55 Wall Street', dict(rows=[(23.2, S(n=1, x=(.2, .8), y=(.03, .96), deep=2.)), (24.6, P(1.06)), (-1.6, S(n=1, x=(.2, .8), y=(.03, .96), deep=2.)), (999, P(1.06))])),
    # From memory, not checked (LP-1927 has no description that the search found): piers of white brick, a base and a top with columns.
    ('11 Broadway (Bowling Green Offices)', dict(rows=tri(16., 12., S(bay=2.2, floor=3.8, x=(.26, .74), y=(.2, .82), deep=.4), S(bay=4.4, n=2, x=(.18, .82), y=(.08, .88), wall=.93, deep=.6), S(bay=2.2, n=3, x=(.24, .76), y=(.1, .9), deep=.8)))),
    # LP-2074: a three-storey base of rusticated granite, fourteen storeys of buff brick with terra cotta, a three-storey attic of granite and terra cotta with two-storey columns beside paired windows, a copper cornice.
    ('Broad Exchange Building (25 Broad Street)', dict(rows=tri(16., 12.5, S(bay=2.5, floor=3.9, group=2, gap=.4, x=(.24, .76), y=(.22, .8), wall='a3906f'), S(bay=5., n=3, x=(.2, .8), y=(.12, .84), wall='8c8880', deep=.6), S(bay=2.5, n=3, group=2, gap=.5, x=(.2, .8), y=(.1, .9), wall='a39c8c', deep=.9), band='9a968c', cornice='5f8b79'))),
    # LP-1926: thirteen storeys of Indiana limestone with marble spandrels over a granite base with double-storey arched windows.
    ('1 Broadway (International Mercantile Marine)', dict(rows=[(9.5, S(bay=4.4, n=1, x=(.22, .78), y=(.08, .88), wall='8f8d88', deep=.8)), (10.4, P(1.04)), (-8.6, S(bay=2.9, floor=4., x=(.26, .74), y=(.2, .82), sill='b9b5ac')), (-7.7, P(1.04)), (-1.2, S(bay=2.9, n=2, x=(.26, .74), y=(.16, .88))), (999, P(1.06))])),
    # LP-1438: double-storey window bays light the banking hall; wings three bays wide. By eye: metal between the windows of the shaft, all sizes.
    ('Emigrant Savings Bank (51 Chambers Street)', dict(rows=[(18., S(bay=5.6, n=1, x=(.2, .8), y=(.06, .9), deep=.8)), (19.2, P(1.06)), (-9.5, S(bay=2.8, floor=4., x=(.2, .8), y=(.16, .84), sill='4f5a55', deep=.5)), (-8.5, P(1.06)), (-1.4, S(bay=2.8, n=2, x=(.2, .8), y=(.1, .9), deep=.7)), (999, P(1.1))])),
    # LP-1751 (Home Life, Broadway front): a three-storey base; in the shaft single windows at both ends and five windows between; a loggia under the steep roof. By eye: all sizes.
    ('Home Life Insurance Building', dict(only=(135, 165), rows=[(20.5, S(bay=3.3, n=3, x=(.18, .82), y=(.1, .88), deep=.7)), (21.5, P(1.05)), (-9., [(2.9, S(bay=2.9, floor=4.1, x=(.3, .7), y=(.2, .82))), (11., S(bay=2.2, floor=4.1, x=(.2, .8), y=(.2, .82))), (2.9, S(bay=2.9, floor=4.1, x=(.3, .7), y=(.2, .82)))]), (-8., P(1.05)),
        (999, S(bay=2.2, n=2, x=(.2, .8), y=(.08, .94), deep=1.2))])),
    # LP-1751 (Postal Telegraph): a four-storey base of limestone, seven storeys and two crowning ones of light grey brick with terra cotta.
    ('253 Broadway (Postal Telegraph Building)', dict(rows=[(-9.5, S(wall='a09d97')), (-8.5, P('aaa69c')), (-1.2, S(n=2, x=(.22, .78), y=(.1, .9), wall='a09d97', deep=.7)), (999, P('aaa69c'))])),
    # LP-1439: marble; tall openings between columns on the ground floor, the storeys above with plain windows. By eye: all sizes.
    ('280 Broadway (Sun Building)', dict(rows=[(-1.6, S(deep=.5)), (999, P(1.08))])),
    # From memory, not checked (LP-0082 is one page): a rusticated base of two storeys, a colonnade three storeys high, an attic under the mansard roof.
    ("Surrogate's Courthouse", dict(rows=[(12.5, S(bay=3.6, n=2, x=(.26, .74), y=(.14, .84), wall=.93, deep=.6)), (13.5, P(1.05)), (30.5, S(bay=3.6, n=1, x=(.28, .72), y=(.04, .94), deep=1.1)), (31.6, P(1.06)), (999, S(bay=3.6, n=1, x=(.3, .7), y=(.2, .8)))])),
    # From memory, not checked: tall windows between pilasters on three storeys, over a rusticated base, an attic above.
    ('New York County Courthouse', dict(rows=[(9.5, S(bay=4.4, n=1, x=(.3, .7), y=(.2, .8), wall=.93)), (10.5, P(1.04)), (31., S(bay=4.4, n=1, x=(.3, .7), y=(.05, .92), deep=.9)), (32.2, P(1.05)), (999, S(bay=4.4, n=1, x=(.32, .68), y=(.25, .75)))])),
    # LP-1419 (East Broadway front): a base with an arcade, a seven-storey shaft whose four middle bays stand in a wide frame of white terra cotta, an attic with the clock. By eye: all sizes.
    ('Forward Building', dict(only=(265, 295), rows=[(9.5, S(bay=4.25, n=1, x=(.14, .86), y=(.06, .86), wall='a9a59c', deep=.8)), (10.5, P('b3afa5')), (-6.5, [(1.6, P('b3afa5')), (13.8, S(bay=3.45, floor=3.9, x=(.14, .86), y=(.18, .84), wall='9a8a6c', deep=.5)), (1.6, P('b3afa5'))]), (-5.6, P('b3afa5')),
        (999, S(bay=4.25, n=1, x=(.2, .8), y=(.15, .8), wall='b3afa5'))])),
    # LP-2128: a two-storey rusticated base with five massive piers, seven storeys between, one arcaded storey on top; tan brick and terra cotta. By eye: windows in pairs, all sizes.
    ('Brown Building (Triangle Shirtwaist)', dict(rows=[(9.5, S(bay=5.2, n=1, x=(.1, .9), y=(.06, .9), wall=.93, deep=.7)), (10.3, P(1.08)), (-5.6, S(bay=2.6, n=7, group=2, gap=.3, x=(.18, .82), y=(.2, .82))), (-4.8, P(1.08)), (-1., S(bay=2.6, n=1, x=(.2, .8), y=(.1, .92), deep=.8)), (999, P(1.1))])),
    # LP-0211: windows carried up for five storeys and arched at their tops; at the top paired windows two storeys high, arched again. Red brick. By eye: all sizes.
    ('The Archive (666 Greenwich Street)', dict(rows=[(-10.6, S(bay=3.8, n=1, x=(.2, .8), y=(.02, .96), deep=1.)), (-9.7, P(.9)), (-1., S(bay=1.9, n=1, group=2, gap=.35, x=(.2, .8), y=(.04, .94), deep=.8)), (999, P(.9))])),
    # LP-1942: a three-storey base of granite and limestone. From memory: brick above and a top of glazed terra cotta in green, cream and russet.
    ('1 Wall Street Court (Cocoa Exchange)', dict(rows=[(11.4, S(bay=4.4, n=3, x=(.2, .8), y=(.14, .84), wall='9f9b91')), (12.3, P('9f9b91')), (-12.4, S(bay=2.2, floor=3.8, x=(.28, .72), y=(.22, .8), wall='9a8774')), (-11.4, P('6f8468')), (-1.2, S(bay=2.2, n=3, x=(.26, .74), y=(.16, .86), wall='a69a89', sill='6f8468')), (999, P('6f8468'))])),
    # LP-1951 (Pine Street front): a large round arch in each of four bays at the ground; four brick piers up to the twelfth storey make three bays, one window in the middle and three at each side.
    ('56 Pine Street', dict(only=(35, 65), rows=[(5.5, S(bay=4., n=1, x=(.15, .85), y=(.05, .9), wall='8a6f5c', deep=.8)), (6.3, P('7a5a4a')),
        (-8.6, [(1.1, P('8a6f5c')), (4.5, S(bay=1.5, floor=3.9, x=(.14, .86), y=(.2, .84), wall='8a6f5c', sill='7a5a4a')), (1.1, P('8a6f5c')), (2.6, S(bay=2.6, floor=3.9, x=(.2, .8), y=(.2, .84), wall='8a6f5c', sill='7a5a4a')), (1.1, P('8a6f5c')), (4.5, S(bay=1.5, floor=3.9, x=(.14, .86), y=(.2, .84), wall='8a6f5c', sill='7a5a4a')), (1.1, P('8a6f5c'))]),
        (-7.8, P('7a5a4a')), (999, S(bay=2., n=2, x=(.2, .8), y=(.15, .88), wall='8a6f5c'))])),
    # From memory, not checked: buff brick and limestone, a colonnade on the top storeys.
    ('Silver Center (32 Waverly Place)', dict(rows=[(9.5, S(bay=6., n=2, x=(.12, .88), y=(.1, .86), wall='a8a294')), (10.4, P('a8a294')), (-13.5, S(bay=3., n=6, x=(.16, .84), y=(.22, .84))), (-12.6, P('a8a294')), (-1.2, S(bay=3., n=1, x=(.2, .8), y=(.04, .95), deep=1.)), (999, P('a8a294'))])),
    # From memory, not checked: limestone, the windows in upright strips with dark metal between the storeys.
    ('90 Church Street (Federal Office Building)', dict(rows=[(9., S(bay=3.6, n=2, x=(.24, .76), y=(.14, .84), wall=.92)), (10., P(1.04)), (999, S(bay=3.1, floor=4.05, x=(.26, .74), y=(.04, .98), deep=.5))])),
    ('Manhattan Criminal Courthouse', dict(rows=[(10., S(bay=4., n=1, x=(.3, .7), y=(.1, .8), wall=.9)), (999, S(bay=2.7, floor=3.9, x=(.3, .72), y=(.04, .98), deep=.5))])),
    # LP-0077 names the Art Nouveau front and the copper roof with its statues. From memory: limestone, three bays of windows in upright strips. By eye: all sizes.
    ('New York Evening Post Building (20 Vesey Street)', dict(only=(225, 255), rows=[(-7.5, [(1.9, P('b3afa7')), (5.1, S(bay=1.7, floor=3.75, group=3, gap=.2, x=(.1, .9), y=(.06, .97), wall='b3afa7', deep=.7)), (1.9, P('b3afa7')), (5.1, S(bay=1.7, floor=3.75, group=3, gap=.2, x=(.1, .9), y=(.06, .97), wall='b3afa7', deep=.7)),
        (1.9, P('b3afa7')), (5.1, S(bay=1.7, floor=3.75, group=3, gap=.2, x=(.1, .9), y=(.06, .97), wall='b3afa7', deep=.7)), (1.9, P('b3afa7'))]), (999, S(bay=1.7, n=2, group=3, gap=.2, x=(.14, .86), y=(.2, .8), wall='5f8b79'))])),
    # From memory, not checked (LP-0039 is the low Morgan bank beside it): limestone, tall windows between pilasters at the base, a plain shaft, a colonnade under the top.
    ('15 Broad Street and the House of Morgan', dict(rows=tri(27., 12., S(bay=2.5, floor=3.85, x=(.28, .72), y=(.22, .8), deep=.4), S(bay=5., n=1, x=(.24, .76), y=(.04, .9), wall=.95, deep=.9), S(bay=2.5, n=1, x=(.28, .72), y=(.05, .94), deep=1.)))),
    # LP-1747 describes the older part on Walker Street: a four-storey base with brick piers united by arches. From memory: brown brick, windows in upright strips between unbroken piers. By eye: all sizes.
    ('32 Avenue of the Americas (AT&T Long Lines)', dict(rows=[(16., S(bay=4.2, n=1, x=(.2, .8), y=(.05, .9), deep=.8)), (16.9, P(1.1)), (999, S(bay=2.1, floor=3.95, x=(.26, .74), y=(.1, .98), sill=.8, deep=.5))])),
    # LP-2075: a four-storey base; above it bays of windows slightly inset in the brick and joined upright by ornamental spandrels, five bays on West Street, four higher up; limestone sills. By eye: all sizes.
    ('Downtown Athletic Club', dict(party=True, rows=[(15., S(bay=4., n=2, x=(.24, .76), y=(.1, .9), deep=.6)), (15.8, P(1.1)), (999, S(bay=4., floor=3.6, x=(.29, .71), y=(.2, .9), sill=.82, deep=.5))])),
    # LP-1745: a ground-storey arcade of twelve bays, sixteen feet wide, on Vesey Street; brick piers on granite. From memory: unbroken brick piers and windows in upright strips above. By eye: all sizes.
    ('Verizon Building (Barclay-Vesey)', dict(rows=[(-12., S(bay=2.44, floor=4., x=(.25, .75), y=(.12, .98), sill=.85, deep=.5)), (-11., P('9b9081')), (999, S(bay=2.44, n=2, x=(.25, .75), y=(.08, .95), deep=.8))])),
    # LP-1749 names the brick that grows lighter storey by storey. From memory: windows in upright strips between piers. By eye: the three shades, where they change, all sizes.
    ('60 Hudson Street (Western Union)', dict(rows=[(30., S(bay=2.35, floor=3.95, x=(.26, .74), y=(.1, .98), wall='855a4a', sill=.85, deep=.5)), (62., S(bay=2.35, floor=3.95, x=(.26, .74), y=(.1, .98), wall='916857', sill=.85, deep=.5)),
        (999, S(bay=2.35, floor=3.95, x=(.26, .74), y=(.1, .98), wall='9b7461', sill=.85, deep=.5))])),
    # LP-1999: above the third storey ten bays between large unbroken piers of pale tan brick, two windows a bay at the third storey; bands of bricks in other colours between the storeys. By eye: two windows a bay all the way up, all sizes.
    ('21 West Street', dict(rows=[(999, S(bay=2.7, floor=3.6, group=2, gap=.25, x=(.12, .88), y=(.14, .92), sill='7a5244', deep=.5))])),
    # LP-2191: a base of two storeys under a cornice; six storeys of deep red and black brick, round arches on one storey and two storeys of paired windows under them, twice; two rebuilt storeys under a balcony on huge brackets;
    # four more storeys of cream brick, 14 in all. By eye: the storey heights, all sizes.
    ('Morse Building (138 Nassau Street)', dict(rows=[(12.2, S(bay=2.6, n=1, x=(.16, .84), y=(.1, .88), deep=.5)), (12.9, P(.9)), (38.5, S(bay=2.6, n=6, group=2, gap=.5, x=(.18, .82), y=(.16, .86), sill='2f2a28', deep=.6)),
        (46.4, S(bay=2.6, n=2, group=2, gap=.5, x=(.18, .82), y=(.16, .86), deep=.6)), (47.6, P(.8)), (999, S(bay=2.6, floor=3.8, group=2, gap=.5, x=(.2, .8), y=(.2, .8), wall='b3a88f'))])),
    # LP-2614: a four-storey base between limestone piers with two cornices, a seven-storey shaft of slanted brick piers that end in deep round arches at the 11th storey, a three-storey crown with columns. By eye: three windows a bay, all sizes.
    ('817 Broadway', dict(rows=[(23., S(bay=2.17, n=4, group=3, gap=.5, x=(.12, .88), y=(.14, .86), wall='a59e92', deep=.5)), (23.9, P('a59e92')), (-13.6, S(bay=2.17, floor=3.95, group=3, gap=.55, x=(.12, .88), y=(.16, .86), deep=.7)),
        (-9.6, S(bay=2.17, n=1, group=3, gap=.55, x=(.12, .88), y=(.06, .9), deep=.9)), (-1.2, S(bay=2.17, n=2, group=3, gap=.5, x=(.14, .86), y=(.14, .88), deep=.9)), (999, P(1.1))])),
    # LP-2431: granite and limestone, rusticated piers, an arcaded base and arcaded upper storeys. By eye: where they change, all sizes.
    ('Langdon Building (305 Broadway)', dict(rows=tri(17., 9.5, S(bay=2.6, floor=4., x=(.24, .76), y=(.2, .82), deep=.45), S(bay=5.2, n=1, x=(.16, .84), y=(.05, .9), wall=.93, deep=.8), S(bay=2.6, n=1, x=(.2, .8), y=(.04, .94), deep=.9)))),
    # LP-0999: a rusticated arcade carries two main storeys linked by giant Corinthian pilasters; an attic of two storeys set back above the cornice. By eye: all sizes.
    ('240 Centre Street (old Police Headquarters)', dict(rows=[(7.4, S(bay=3.3, n=1, x=(.22, .78), y=(.06, .88), wall=.93, deep=.8)), (8.2, P(1.04)), (18.6, S(bay=3.3, n=2, x=(.28, .72), y=(.14, .86), deep=.7)), (19.8, P(1.06)), (999, S(bay=3.3, n=2, x=(.3, .7), y=(.18, .84)))])),
    # LP-0882 (Bleecker Street front): white terra cotta; five narrow bays between slender unbroken piers that rise from a two-storey base and end in arches under the cornice; two windows a bay, with a thin post between them.
    ('Bayard-Condict Building', dict(only=(225, 255), rows=[(8.4, S(bay=5., n=2, x=(.1, .9), y=(.1, .88), wall='bcb8af', deep=.6)), (9.2, P('bcb8af')), (-6.2, S(bay=2.5, floor=3.85, group=2, gap=.7, x=(.14, .86), y=(.2, .84), wall='bcb8af', deep=.7)),
        (-1.6, S(bay=2.5, n=1, group=2, gap=.7, x=(.14, .86), y=(.05, .9), wall='bcb8af', deep=.9)), (999, P('c2beb5'))])),
    # LP-2615: three storeys of limestone, five of brick whose piers stand like a giant order, three storeys of rich crown under a heavy metal cornice.
    ('826 Broadway', dict(rows=tri(19.5, 12., S(bay=2.6, floor=4., x=(.22, .78), y=(.18, .84), deep=.6), S(bay=2.6, n=3, x=(.2, .8), y=(.14, .86), wall='a8a195', deep=.5), S(bay=2.6, n=3, x=(.2, .8), y=(.12, .88), deep=.7), band='a8a195', cornice='5a5348'))),
    # LP-1226: red brick; a two-storey arch in each bay below, pairs of two-storey arches half as wide on the third and fourth storeys, three arches a bay in the two-storey bays on top. By eye: the bay is 7.8 m, all sizes.
    ('Puck Building', dict(rows=[(17., S(bay=7.8, n=1, x=(.12, .88), y=(.05, .92), deep=.9)), (17.7, P(.92)), (26.4, S(bay=3.9, n=1, x=(.14, .86), y=(.05, .92), deep=.9)), (27.1, P(.92)), (36.2, S(bay=2.6, n=2, x=(.16, .84), y=(.16, .86), deep=.6)), (41.4, S(bay=2.6, n=1, x=(.16, .84), y=(.06, .9), deep=.8)), (999, P(.9))])),
    # The next ones are from memory, not checked against a photo or a report: a base, a shaft and a top as the building has them, with all sizes by eye.
    # Limestone base with tall windows, buff brick above.
    ('Continental Bank Building (30 Broad Street)', old(13., 11., S(bay=2.6, floor=3.9, x=(.28, .72), y=(.22, .8), deep=.4), S(bay=5.2, n=1, x=(.22, .78), y=(.05, .88), wall='a6a195', deep=.8), S(bay=2.6, floor=3.9, x=(.3, .7), y=(.14, .9), deep=.6))),
    ('225 Broadway (Transportation Building)', old(11., 11., S(bay=2.7, floor=3.6, group=2, gap=.35, x=(.2, .8), y=(.22, .8), deep=.4), S(bay=5.4, n=3, x=(.16, .84), y=(.12, .86), wall='a8a297', deep=.6), S(bay=2.7, floor=3.6, x=(.26, .74), y=(.1, .92), deep=.8))),
    ('20 Pine Street', old(15., 8., S(bay=2.4, floor=3.7, x=(.28, .72), y=(.2, .84), deep=.5), S(bay=4.8, n=1, x=(.24, .76), y=(.05, .88), deep=.9), S(bay=2.4, floor=3.7, x=(.3, .7), y=(.1, .94), deep=.7))),
    ('39 Broadway (Harriman Building)', old(11., 8., S(bay=2.5, floor=3.6, x=(.28, .72), y=(.22, .8), deep=.4), S(bay=5., n=3, x=(.18, .82), y=(.12, .86), deep=.6), S(bay=2.5, floor=3.6, x=(.3, .7), y=(.1, .92), deep=.7))),
    # White brick and terra cotta; tall arches at the base and under the top.
    ('61 Broadway', old(12., 12., S(bay=2.5, floor=3.8, group=2, gap=.35, x=(.2, .8), y=(.22, .8), deep=.4), S(bay=5., n=1, x=(.2, .8), y=(.05, .9), deep=.9), S(bay=2.5, n=1, group=2, gap=.35, x=(.2, .8), y=(.04, .94), deep=.9))),
    ('50 Broadway', old(11., 8., S(bay=2.5, floor=3.6, x=(.28, .72), y=(.22, .8), deep=.4), S(bay=5., n=3, x=(.18, .82), y=(.12, .86), deep=.6), S(bay=2.5, floor=3.6, x=(.3, .7), y=(.1, .92), deep=.7))),
    # Limestone below, buff brick above, the windows in upright rows between piers.
    ('75 Broad Street (ITT Building)', old(12., 8., S(bay=2.5, floor=3.7, x=(.27, .73), y=(.16, .9), sill=.86, deep=.5), S(bay=5., n=1, x=(.22, .78), y=(.05, .88), wall='a8a297', deep=.8), S(bay=2.5, floor=3.7, x=(.3, .7), y=(.1, .94), deep=.7))),
    ('63 Wall Street', old(15., 8., S(bay=2.3, floor=3.6, x=(.27, .73), y=(.16, .9), sill=.86, deep=.5), S(bay=4.6, n=1, x=(.22, .78), y=(.05, .88), deep=.8), S(bay=2.3, floor=3.6, x=(.3, .7), y=(.1, .94), deep=.7))),
    ('120 Wall Street', old(11., 7.5, S(bay=2.3, floor=3.6, x=(.24, .76), y=(.2, .82), deep=.4), S(bay=4.6, n=3, x=(.16, .84), y=(.1, .88), wall='9a948a', deep=.6), S(bay=2.3, floor=3.6, x=(.26, .74), y=(.2, .82)))),
    ('116 John Street', old(8., 7.5, S(bay=2.3, floor=3.6, x=(.26, .74), y=(.12, .96), sill=.84, deep=.5), S(bay=4.6, n=2, x=(.16, .84), y=(.1, .88), wall=.9, deep=.6), S(bay=2.3, floor=3.6, x=(.28, .72), y=(.1, .96), deep=.6))),
    ('80 Broad Street', old(11., 7.5, S(bay=2.3, floor=3.6, x=(.26, .74), y=(.12, .96), sill=.84, deep=.5), S(bay=4.6, n=3, x=(.18, .82), y=(.1, .88), wall=.95, deep=.6), S(bay=2.3, floor=3.6, x=(.28, .72), y=(.1, .96), deep=.6))),
    # Pale brick with dark bands along the windows, storey after storey.
    ('29 Broadway', dict(rows=[(999, S(bay=2.1, floor=3.6, x=(.1, .9), y=(.26, .8), sill='3c3c3c', thick=.2, deep=.3))])),
    ('2 Rector Street', old(11.5, 11.5, S(bay=2.6, floor=3.7, x=(.27, .73), y=(.22, .8), deep=.4), S(bay=5.2, n=3, x=(.18, .82), y=(.12, .86), deep=.6), S(bay=2.6, n=3, x=(.26, .74), y=(.12, .9), deep=.8))),
    ('270 Broadway', old(11.5, 8., S(bay=2.6, floor=3.7, x=(.27, .73), y=(.16, .9), sill=.86, deep=.5), S(bay=5.2, n=3, x=(.18, .82), y=(.12, .86), deep=.6), S(bay=2.6, floor=3.7, x=(.3, .7), y=(.1, .94), deep=.7))),
    ('90 John Street', deco(base=8.)),
    ('111 John Street', old(11., 7.5, S(bay=2.4, floor=3.6, x=(.26, .74), y=(.22, .8), deep=.4), S(bay=4.8, n=3, x=(.16, .84), y=(.12, .86), wall='a8a297', deep=.6), S(bay=2.4, floor=3.6, x=(.28, .72), y=(.14, .88)))),
    # White terra cotta, narrow piers.
    ('123 William Street', old(11., 11., S(bay=2., floor=3.6, x=(.22, .78), y=(.18, .86), deep=.6), S(bay=4., n=3, x=(.14, .86), y=(.1, .88), deep=.7), S(bay=2., n=3, x=(.22, .78), y=(.1, .92), deep=.8))),
    ('37 Wall Street', old(15., 11.5, S(bay=2.6, floor=3.7, x=(.26, .74), y=(.22, .8), deep=.4), S(bay=5.2, n=1, x=(.2, .8), y=(.05, .9), wall='a09c94', deep=1.), S(bay=2.6, n=3, x=(.24, .76), y=(.1, .9), wall='a09c94', deep=.8))),
    ('44 Wall Street', old(12., 8., S(bay=2.6, floor=4., x=(.26, .74), y=(.22, .8), deep=.4), S(bay=5.2, n=3, x=(.18, .82), y=(.12, .86), wall='a59f93', deep=.6), S(bay=2.6, n=2, x=(.24, .76), y=(.1, .9), deep=.8))),
    # Brown brick, with piers of lighter and darker brick drawn on the flat wall.
    ('One Fifth Avenue', dict(rows=[(-16., S(bay=2.7, floor=3.2, x=(.27, .73), y=(.24, .8), every=2, thick=.14)), (999, S(bay=2.7, floor=3.2, x=(.3, .7), y=(.2, .86), wall=1.12))])),
    ('88 Greenwich Street', old(11., 7., S(bay=2.4, floor=3.5, x=(.26, .74), y=(.14, .94), sill=.86, deep=.5), S(bay=4.8, n=3, x=(.16, .84), y=(.1, .88), wall='a39f96', deep=.6), S(bay=2.4, floor=3.5, x=(.28, .72), y=(.1, .96), deep=.6))),
    # Every window in a deep metal frame of its own, row on row.
    ('One New York Plaza', dict(rows=[(999, S(bay=1.8, floor=3.9, x=(.2, .8), y=(.26, .82), deep=1.1))])),
    # Narrow windows between upright ribs of concrete.
    ('55 Water Street', dict(rows=[(999, S(bay=1.6, floor=3.9, x=(.3, .7), y=(.03, .99), sill=.7, deep=.7))])),
    # From memory, not checked: a grid of raw concrete with one large window deep in each field, four fields to a front. By eye: 6 m fields; the windowless end walls are not told apart.
    *[(n, dict(rows=[(999, S(bay=6., x=(.1, .9), y=(.16, .9), wall='9c9486', deep=1.3))])) for n in ('Silver Tower, 100 Bleecker', 'Silver Tower, 110 Bleecker', '505 LaGuardia Place')],
    # By type and decade, from memory, not looked up one by one: only that the building is of this kind is known. Bays, storeys and colours are the building's own from before.
    ('67 Wall Street', classic(pair=True)),
    ('80 Maiden Lane', classic(base=15.)),
    ('3 Hanover Square', classic()),
    ('40 Exchange Place', classic()),
    ('52 William Street', classic(base=8.)),
    ('42 Broadway', classic(pair=True, base=14.)),
    ('55 Fifth Avenue', old(12., 8., S(x=(.27, .73), y=(.22, .8), deep=.4), S(wide=2, n=3, x=(.18, .82), y=(.12, .86), wall='b3ab9c', deep=.6), S(n=2, x=(.26, .74), y=(.1, .92), wall='b3ab9c', deep=.8), band='b3ab9c')),   # base and top storeys pale, as the still shows them (job 187)
    ('291 Broadway', classic(pair=True)),
    ('15 Maiden Lane', classic(base=8.)),
    ('170 Broadway', classic()),
    ('84 William Street', classic(base=8.)),
    ('71 West Street', classic()),
    ('40 Rector Street', classic(pair=True)),
    ('26 Beaver Street', classic()),
    ('299 Broadway', classic(base=8.)),
    ('80 Fifth Avenue', classic(pair=True)),
    ('43 Exchange Place', classic(base=14.)),
    ('76 Beaver Street', classic(base=8.)),
    ('99 John Street', deco()),
    ('2 Wall Street', deco(base=11.)),
    ('90 Broad Street', deco()),
    ('100 Maiden Lane', classic(base=8.)),
    ('80 John Street', deco()),
    ('11 Park Place', deco()),
    ('40 Worth Street', deco(base=11.)),
    ('2 Lafayette Street (Court Square Building)', classic(base=11.)),
    ('99 Wall Street', deco()),
    ('60 Walker Street', deco(base=11.)),
    ('80 Pine Street', ribbon()),
    ('110 William Street', ribbon()),
    ('100 Church Street', ribbon()),
    ('20 Broad Street', dict(rows=[(999, S(x=(.22, .78), y=(.04, .98), deep=.4))])),
    ('250 Broadway', ribbon()),
    ('222 Broadway', ribbon()),
    ('135 William Street', classic()),
    ('85 John Street', classic(base=8., crown=4.5)),
    ('74 Wall Street', classic()),
    ('17 John Street', classic(base=8., crown=4.5)),
    ('45 John Street', classic()),
    ('111 Fourth Avenue', classic(base=8., crown=4.5, pair=True)),
    ('63 Prince Street', classic(base=8., crown=4.5)),
    ('225 Lafayette Street', classic(base=15., crown=4.5)),
    ('59 Leonard Street', ribbon()),
    ('71 Nassau Street', classic()),
    ('395 Broadway', classic(base=8., crown=4.5)),
    ('176 Broadway', classic()),
    ('148 Lafayette Street', classic(base=8., crown=4.5)),
    ('583 Broadway', classic(base=8., crown=4.5, pair=True)),
    ('111 William Street', classic()),
    ('30 Wall Street', classic()),
    ('120 Greenwich Street', classic()),
    ('636 Broadway', classic(base=8., crown=4.5)),
    ('9 Maiden Lane', classic()),
    ('364 Broadway', classic(base=8., crown=4.5)),
    ('335 Broadway', classic(base=8., crown=4.5)),
    ('55 John Street', classic()),
    ('Christodora House', classic()),
    ('770 Broadway (Wanamaker Annex)', classic(base=14., crown=9., own=True)),
    ('568 Broadway', classic(base=8.5, crown=4.5, own=True)),
    ('Salvation Army Headquarters (120 West 14th Street)', deco()),
    ('157 Varick Street', dict(rows=[(999, S(wide=2, x=(.08, .92), y=(.2, .86), deep=.3))])),
    # Apartment houses of the 1920s in Greenwich Village, by type, not looked up one by one.
    ('29 Washington Square West', flats()),
    ('24 Fifth Avenue', flats()),
    ('40 Fifth Avenue', flats()),
    ('302 West 12th Street', flats()),
    ('299 West 12th Street', flats()),
    ('37 Washington Square W', flats()),
    ('2 Horatio Street', flats()),
    ('20 Fifth Avenue', flats()),
    ('45 Christopher Street', flats()),
    # Job 129: after the city's tax photograph of the 1980s (TAX below says what each still showed): the kind of front and the colour are from the still, bays and sizes are the building's own from before.
    ('60 Broad Street', dict(ribbon(), wall='a9aaa6')),
    ('59 Maiden Lane (Home Insurance)', dict(dict(rows=[(999, S(x=(.28, .72), y=(.03, .99), deep=.5))]), wall='b0aea8')),
    ('125 Broad Street', dict(dict(rows=[(999, S(x=(.28, .72), y=(.03, .99), deep=.5))]), wall='4a4642')),
    ('101 Barclay Street', dict(ribbon(), wall='aeb0ae')),
    ('85 Broad Street', dict(ribbon(), wall='a69c8c')),
    ('One Police Plaza', dict(rows=[(999, S(x=(.2, .8), y=(.2, .8), deep=1.))])),
    ('1 State Street Plaza', dict(ribbon(), wall='a9b0ae')),
    ('Seward Park Cooperative 4', dict(dict(rows=[(999, S())]), wall='a08a6a')),
    ('Seward Park Cooperative 3', dict(dict(rows=[(999, S())]), wall='a08a6a')),
    ('Seward Park Cooperative 2', dict(dict(rows=[(999, S())]), wall='a08a6a')),
    ('Seward Park Cooperative 1', dict(dict(rows=[(999, S())]), wall='a08a6a')),
    ('East River Houses 1', dict(dict(rows=[(999, S())]), wall='a08a6a')),
    ('East River Houses 4', dict(dict(rows=[(999, S())]), wall='a08a6a')),
    ('East River Houses 3', dict(dict(rows=[(999, S())]), wall='a08a6a')),
    ('East River Houses 2', dict(dict(rows=[(999, S())]), wall='a08a6a')),
    ('201 Varick Street (Federal Building)', dict(dict(rows=[(999, S())]), wall='b3aea2')),
    ('Southbridge Towers 1', dict(dict(rows=[(999, S(sill='b0aa9c'))]), wall='6f5142')),
    ('One SoHo Square (161 Avenue of the Americas)', dict(dict(rows=[(999, S())]), wall='b5b0a3')),
    ('10 Hanover Square', dict(dict(rows=[(999, S(x=(.28, .72), y=(.03, .99), deep=.5))]), wall='b5b3ac')),
    ('Masaryk Towers 2', dict(dict(rows=[(999, S())]), wall='b0a894')),
    ('Masaryk Towers 4', dict(dict(rows=[(999, S())]), wall='b0a894')),
    ('175 Water Street', dict(ribbon(), wall='55524e')),
    ('Gouverneur Hospital', dict(dict(rows=[(999, S(x=(.28, .72), y=(.03, .99), deep=.5))]), wall='a8906a')),
    ('Southbridge Towers 4', dict(dict(rows=[(999, S(sill='b0aa9c'))]), wall='6f5142')),
    ('150 William Street', dict(classic(base=11.), wall='a8946f')),
    ('Southbridge Towers 3', dict(dict(rows=[(999, S(sill='b0aa9c'))]), wall='6f5142')),
    ('Hillman Houses 1', dict(dict(rows=[(999, S())]), wall='7a6558')),
    ('John Adams (101 West 12th Street)', dict(dict(rows=[(999, S())]), wall='b5b09f')),
    ('Hillman Houses 2', dict(dict(rows=[(999, S())]), wall='7a6558')),
    ('Hillman Houses 3', dict(dict(rows=[(999, S())]), wall='7a6558')),
    ('Louis J. Lefkowitz State Office Building', dict(rel=True, rows=[(9., S(n=2, x=(.26, .74), y=(.16, .84), wall=.95)), (9.9, P(1.04)), (-7., S(x=(.26, .74), y=(.03, .98), sill='3a3a38', deep=.8)), (-6.1, P(1.04)), (999, S(n=1, x=(.3, .7), y=(.25, .75)))])),
    ('Masaryk Towers 3', dict(dict(rows=[(999, S())]), wall='b0a894')),
    ('100 Avenue of the Americas', dict(dict(rows=[(999, S())]), wall='b3aea2')),
    ('Southbridge Towers 2', dict(dict(rows=[(999, S(sill='b0aa9c'))]), wall='6f5142')),
    ('Masaryk Towers 1', dict(dict(rows=[(999, S())]), wall='b0a894')),
    ('Gompers Houses 2', dict(dict(rows=[(999, S())]), wall='b0a894')),
    ('Gompers Houses 1', dict(dict(rows=[(999, S())]), wall='b0a894')),
    ('140 Washington Street', dict(deco(), wall='b0ada6')),
    ('117 Duane Street', dict(ribbon(), wall='b0ada6')),
    ('200 Hudson Street', dict(dict(rows=[(999, S())]), wall='a09c92')),
    ('Lafayette Hall (80 Lafayette Street)', classic(base=11.)),
    # Job 129, at the exits of the busiest subway stations, again after the tax photographs.
    ('Lipton Hall (35 Washington Square West)', dict(flats(), wall='a8906a')),
    ('50 Varick Street', dict(ribbon(), wall='aaa9a3')),
    ('161 William Street', ribbon()),
    ('53 Park Place', dict(classic(base=8.), wall='b0aa9c')),
    ('849 Broadway', dict(classic(base=8., crown=8.), wall='a8946f')),
    ('62 Essex Street', dict(dict(rows=[(999, S())]), wall='8f8272')),
    ('130 Fulton Street', dict(classic(base=8.), wall='a08868')),
    ('72 Spring Street', dict(classic(base=8., own=True), wall='a3a59c')),
    ('129 Lafayette Street', classic(base=8., crown=4.5)),
    ('530 Broadway', dict(classic(base=8., own=True), wall='9f9d94')),
    ('375 Avenue of the Americas', flats()),
    ('237 Lafayette Street', dict(classic(base=8., own=True), wall='b0aca0')),
    ('90 West Broadway', dict(classic(base=8., crown=4.5), wall='6a5548')),
]

# Job 121: what the city's tax photograph of the 1980s (a small video still of each lot) showed for fronts that were drawn from memory or by type. Checked there: the colour of the wall, light or dark,
# a stone base, upright piers or level bands. Not to be seen on such a still: the number of bays, the size of windows. The others from memory had no photograph, one in deep shade, or are younger than 1985.
TAX = {
    'Federal Reserve Bank of New York': 'rough stone, small windows in rows, an arcade at the foot: as drawn',
    "Surrogate's Courthouse": 'a rusticated base with arches, columns over three storeys, a mansard roof: as drawn',
    'New York County Courthouse': 'a colonnade and pale granite: as drawn',
    'Silver Center (32 Waverly Place)': 'tan brick over a stone base, columns under the top: as drawn',
    '90 Church Street (Federal Office Building)': 'pale limestone, windows in upright rows over a base: as drawn',
    '225 Broadway (Transportation Building)': ('pale grey-cream from top to bottom, not tan', 'a9a396'),
    '39 Broadway (Harriman Building)': 'pale brick, even single windows: as drawn',
    '61 Broadway': 'white, wide window bays, a base of three to four storeys: as drawn',
    '75 Broad Street (ITT Building)': 'grey-buff with a large arch at the foot: as drawn',
    '63 Wall Street': ('brown brick over a limestone base, not pale', '8f7a66'),
    '120 Wall Street': 'white, stepped back like a wedding cake: as drawn',
    '116 John Street': 'pale, with dark upright rows of windows and a white base: as drawn',
    '80 Broad Street': 'pale grey-buff: as drawn',
    '2 Rector Street': 'pale above a darker rusticated base: as drawn',
    '90 John Street': 'grey-buff with strong upright piers over a white base; redrawn with piers (it had pairs)',
    '123 William Street': 'pale, even single windows: as drawn',
    '88 Greenwich Street': 'cream brick with upright rows over a white base: as drawn',
    '67 Wall Street': 'a pale stone base of three storeys under a darker shaft: as drawn',
    '55 Fifth Avenue': ('dark red-brown brick between a pale stone base with arches and pale top storeys, not grey', '6f4f42'),
    '84 William Street': ('red-brown brick with white stone bands and base, not pale', '7a5a4c'),
    '71 West Street': ('brown brick over three storeys of white stone', '7d6a58'),
    '40 Rector Street': ('dark brown brick over a pale base with arches', '6e5a4c'),
    '26 Beaver Street': 'pale: as drawn',
    '299 Broadway': ('a dark brick shaft between a pale base and pale top storeys', '6f5a4e'),
    '2 Wall Street': 'pale, upright: as drawn',
    '100 Maiden Lane': 'pale grey, single windows evenly spaced, no upright rows; redrawn so',
    '80 John Street': 'pale with dark upright rows: as drawn',
    '2 Lafayette Street (Court Square Building)': 'buff-brown brick, a base with arches, even windows, top storeys under a cornice; redrawn as an older office building (it had Art Deco piers)',
    '99 Wall Street': 'white with wide windows: as drawn',
    '100 Church Street': 'level bands of windows: as drawn',
    '20 Broad Street': 'upright piers, not level bands; redrawn so',
    '250 Broadway': 'dark glass in level bands: as drawn',
    '85 John Street': 'dark brick over three storeys of white stone: as drawn',
    '74 Wall Street': 'pale stone, a large arch at the foot: as drawn',
    '111 Fourth Avenue': ('pale grey-white with large loft windows, not red-brown', 'a8a59c'),
    '63 Prince Street': ('buff brick over two white storeys, not red', 'a8946f'),
    '225 Lafayette Street': ('white stone with giant columns on the four storeys of the base (a savings bank); redrawn with the tall base', 'b3aea2'),
    '59 Leonard Street': 'a building of about 1948 with level bands of windows and setbacks; redrawn so (it was drawn as an old loft)',
    '71 Nassau Street': 'pale, narrow: as drawn',
    '30 Wall Street': 'white limestone over a rusticated base with arches: as drawn',
    '364 Broadway': 'brown, with a cornice at every storey: colour as drawn',
    '335 Broadway': ('greenish-white terra cotta with large windows, not red brick', 'a9aa9c'),
    '770 Broadway (Wanamaker Annex)': ('cream-white, arches at the foot, a grid of large windows', 'b0aa9a'),
    'Salvation Army Headquarters (120 West 14th Street)': 'a plain tan tower with a huge arched entrance: as drawn',
    '157 Varick Street': ('a cream concrete loft with wide factory windows in a grid, no piers; redrawn so', 'b5b0a3'),
    '29 Washington Square West': ('tan brick over a pale base, not red', 'a08a6c'),
    '24 Fifth Avenue': ('tan-brown brick over a stone base, not red', '8f7658'),
    '40 Fifth Avenue': 'dark red-brown brick, a pale base and top: as drawn',
    '37 Washington Square W': ('buff-yellow brick over a stone base, not red', 'a89265'),
    '20 Fifth Avenue': ('brown brick of about 1940 with corner windows, not pale; the stone base and top are still by type', '7d6957'),
}
TAX.update({
 "60 Broad Street": "pale level bands between bands of windows",
 "59 Maiden Lane (Home Insurance)": "white upright piers, windows in strips between",
 "125 Broad Street": "dark, with thin upright ribs",
 "101 Barclay Street": "white level bands",
 "85 Broad Street": "pale stone in level bands",
 "One Police Plaza": "a dark red-brown cube with a grid of deep square windows",
 "1 State Street Plaza": "pale level bands and blue-green glass, not dark",
 # 25 Water Street is left as lower.py draws it: the slits of the photograph are gone since its conversion of 2024 (brick painted light grey, large windows cut in, ten floors of glass and metal on top: Architectural Record 17512)
 "Seward Park Cooperative 4": "tan-buff brick slabs with balconies, not red",
 "Seward Park Cooperative 3": "tan-buff brick slabs with balconies, not red",
 "Seward Park Cooperative 2": "tan-buff brick slabs with balconies, not red",
 "Seward Park Cooperative 1": "tan-buff brick slabs with balconies, not red",
 "East River Houses 1": "tan-buff brick, not red",
 "East River Houses 4": "tan-buff brick, not red",
 "East River Houses 3": "tan-buff brick, not red",
 "East River Houses 2": "tan-buff brick, not red",
 "201 Varick Street (Federal Building)": "a cream-white loft with wide windows",
 "Southbridge Towers 1": "dark brown brick with a pale band at every floor",
 "One SoHo Square (161 Avenue of the Americas)": "a cream-white loft, not red",
 "10 Hanover Square": "white upright piers with dark strips of windows, not a dark grid",
 "Masaryk Towers 2": "pale buff brick slabs, not brown",
 "Masaryk Towers 4": "pale buff brick slabs, not brown",
 "175 Water Street": "dark glass in level bands",
 "Gouverneur Hospital": "buff brick piers with upright strips of windows",
 "Southbridge Towers 4": "dark brown brick with a pale band at every floor",
 "150 William Street": "tan stone and brick, arches at the foot, even windows",
 "Southbridge Towers 3": "dark brown brick with a pale band at every floor",
 "Hillman Houses 1": "grey-brown brick, not bright red",
 "John Adams (101 West 12th Street)": "a cream-white brick slab with balconies, not pink",
 "Hillman Houses 2": "grey-brown brick, not bright red",
 "Hillman Houses 3": "grey-brown brick, not bright red",
 "Louis J. Lefkowitz State Office Building": "grey granite, tall strips of windows between giant pilasters over a base, an attic above",
 "Masaryk Towers 3": "pale buff brick slabs, not brown",
 "100 Avenue of the Americas": "a cream-white loft with wide windows",
 "Southbridge Towers 2": "dark brown brick with a pale band at every floor",
 "Masaryk Towers 1": "pale buff brick slabs, not brown",
 "Gompers Houses 2": "pale brick, not red-brown",
 "Gompers Houses 1": "pale brick, not red-brown",
 "140 Washington Street": "white piers with dark upright rows of windows",
 "117 Duane Street": "white level bands",
 "200 Hudson Street": "a grey concrete loft with wide windows",
 "Lafayette Hall (80 Lafayette Street)": "dark red-brown brick over a pale base with columns three storeys high"
})
TAX.update({
 "Lipton Hall (35 Washington Square West)": "tan-buff brick over a stone base, not red",
 "50 Varick Street": "pale concrete with level bands of windows",
 "161 William Street": "pale level bands",
 "53 Park Place": "a cream-white loft over a base with columns",
 "849 Broadway": "tan brick: a base of two storeys, a shaft with tall arches, top storeys under a cornice (LP-2620 says the same), not red-brown",
 "62 Essex Street": "a grey-tan brick tower with even small windows, not red",
 "130 Fulton Street": "buff brick and stone with rich cornices, not red",
 "72 Spring Street": "pale grey-green, large windows, not red-brown",
 "129 Lafayette Street": "a tan-brown brick loft over two storeys of base, a cornice",
 "530 Broadway": "grey stone with large windows and arcades",
 "375 Avenue of the Americas": "grey-buff brick over a stone base",
 "237 Lafayette Street": "a pale loft front",
 "90 West Broadway": "dark brown brick over a pale base, a cornice"
})
ROWS = [(n, dict(r, wall=TAX[n][1]) if n in TAX and isinstance(TAX[n], tuple) else r) for n, r in ROWS]
assert not set(TAX) - {n for n, _ in ROWS}, set(TAX) - {n for n, _ in ROWS}
