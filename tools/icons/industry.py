"""Power stations with their stacks, and the tower at Kennedy airport: thin things that stand far above everything around them and that no other source of the map has.

Where the stacks stand, how high and how wide they are is read from the laser scan of 2017 (to about half a metre); the boiler houses are the city's shapes. Ravenswood's stacks are white with red bands at the top, as photographs show;
those at Astoria are left grey, their paint is not known here.
"""
import numpy as np

import kit
from boroughs import W, bands, bare, city, grid, panes
from kit import circle


def stack(b, x, y, top, foot, head, look, rings=(), n=12, low=0.):
    """A tapering chimney on map metres; rings: (from, to, style) from the top down, in metres."""
    m = np.array([[x - b.x, y - b.y]]) @ b.R.T; r = lambda z: foot + (head - foot) * (z - low) / (top - low); zs = sorted({low, top, *[top - d for a, c, _ in rings for d in (a, c)]})
    for z0, z1 in zip(zs, zs[1:]):
        s = next((s for a, c, s in rings if top - c - .01 <= z0 and z1 <= top - a + .01), look); b.loft([(z0, circle(*m[0], r(z0), n)), (z1, circle(*m[0], r(z1), n))], s, bare('2a2725') if z1 == top else False)


def ravenswood():
    clad = grid('b9bcb8', '6f7a80', floor=9, bay=11, x=(.3, .7), y=(.62, .8), gloss=.5); a = city('Ravenswood Generating Station', 4458051, clad, least=6); b = city('Ravenswood Generating Station, unit 40', 4542936, clad, least=4); white, red = bare('e6e3da'), bare('c0392b')
    for x, y, top in ((327.1, 3197.7, 152.7), (361.6, 3254.7, 152.9), (405.9, 3302.5, 152.6)): stack(a, x, y, top, 5.2, 3.6, white, ((0, 13, red), (26, 39, red)))
    stack(b, 414.4, 3388.8, 122.7, 4.8, 3.6, white, ((0, 12, red), (24, 36, red))); return [a, b]


def astoria():
    b = city('Astoria Generating Station', 4546859, grid('b59a7a', '4a4f50', floor=9, bay=7, x=(.3, .7), y=(.25, .8), gloss=.5), least=6); steel = bare('9a9c9a')   # tan brick; its eight flues stand in pairs
    for x, y in ((3088.6, 6308), (3095.5, 6314), (3129.5, 6351.5), (3136.5, 6357.5), (3174, 6400.5), (3181, 6406.5), (3210.5, 6438.5), (3217.5, 6444.5)): stack(b, x, y, 95.9, 3.3, 2.6, steel, ((0, 5, bare('4a4846')),), 10, 50)
    return [b]


def buildings():
    white = grid('dfe0dc', '39444b', floor=4.2, bay=4, x=(.3, .7), y=(.4, .75), gloss=.6); return [*ravenswood(), *astoria(), city('JFK control tower', 4542152, (81, bare('d8d9d4')), panes('c9ccca', '33454f', floor=4, bay=2, y=(.3, .95)), least=1)]
