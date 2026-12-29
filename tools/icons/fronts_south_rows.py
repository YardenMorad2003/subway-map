"""The buildings of fronts_south.py, each with what is known about its front and from where. LP-nnnn is the designation report of the city's Landmarks Preservation Commission
(https://s-media.nyc.gov/agencies/lpc/lp/nnnn.pdf). Everything a line does not name is by eye or a guess: the sizes of windows, how light a band is, how deep windows lie.

A row: name as in icons.json, then one dict for each group of walls: rows=[(up to this height in metres, what), ...] from the ground up (below 0: down from the top of the walls),
and only=(from, to) degrees if it is for walls that look one way (0 east, 90 north). S, P, C and U are explained in fronts_south.py.
"""
from fronts_south import C, P, S, U



def tri(base, crown, shaft, foot, cap, band=1.08, high=1., top=1.2, more=(), cornice=None):
    """The three parts of an old office tower: `foot` up to `base` metres, a band, `shaft`, a band, `cap` on the top `crown` metres, a cornice. more: [(height, what)] bands and zones within the shaft."""
    return [(base, foot), (base + high, P(band)), *[(z, w) for z, w in more], (-crown, shaft), (-crown + high, P(band)), (-top, cap), (999, P(cornice or band + .04))]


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
]
