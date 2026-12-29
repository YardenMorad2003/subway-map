"""The buildings of fronts_south.py, each with what is known about its front and from where. LP-nnnn is the designation report of the city's Landmarks Preservation Commission
(https://s-media.nyc.gov/agencies/lpc/lp/nnnn.pdf). Everything a line does not name is by eye or a guess: the sizes of windows, how light a band is, how deep windows lie.

A row: name as in icons.json, then one dict for each group of walls: rows=[(up to this height in metres, what), ...] from the ground up (below 0: down from the top of the walls),
and only=(from, to) degrees if it is for walls that look one way (0 east, 90 north). S, P, C and U are explained in fronts_south.py.
"""
from fronts_south import C, P, S, U

ROWS = [
    # LP-1512: marble; long sides in bays of paired square-headed windows between pilasters, 9 + 3 + 7 bays; a three-storey base under a heavy cornice; more cornices up the shaft;
    # the two top storeys held together by arches under a rich cornice, round-arched windows at the top storey. By eye: all sizes.
    ('346 Broadway (New York Life)', dict(rows=[
        (12.9, S(bay=3.21, n=2, group=2, gap=.5, x=(.2, .8), y=(.12, .84), wall=1.06, deep=.5)), (13.9, P(1.12)),
        (-10.6, S(bay=3.21, floor=4.4, group=2, gap=.45, x=(.22, .78), y=(.2, .8), deep=.4)), (-9.6, P(1.1)),
        (-1.2, S(bay=3.21, n=2, group=2, gap=.45, x=(.2, .8), y=(.16, .9), deep=.6)), (999, P(1.14))])),
]
