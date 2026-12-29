"""The buildings of fronts_south.py, each with what is known about its front and from where. LP-nnnn is the designation report of the city's Landmarks Preservation Commission
(https://s-media.nyc.gov/agencies/lpc/lp/nnnn.pdf). Everything a line does not name is by eye or a guess: the sizes of windows, how light a band is, how deep windows lie.

A row: name as in icons.json, then one dict for each group of walls: rows=[(up to this height in metres, what), ...] from the ground up (below 0: down from the top of the walls),
and only=(from, to) degrees if it is for walls that look one way (0 east, 90 north). S, P, C and U are explained in fronts_south.py.
"""
from fronts_south import C, P, S, U



def tri(base, crown, shaft, foot, cap, band=1.08, high=1., top=1.2, more=()):
    """The three parts of an old office tower: `foot` up to `base` metres, a band, `shaft`, a band, `cap` on the top `crown` metres, a cornice. more: [(height, what)] bands and zones within the shaft."""
    return [(base, foot), (base + high, P(band)), *[(z, w) for z, w in more], (-crown, shaft), (-crown + high, P(band)), (-top, cap), (999, P(band + .04))]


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
]
