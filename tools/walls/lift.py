"""Dark brick and brownstone a step lighter, in the palette of a table of wall colours: every front and side wall that has one of these colours changes with it, nothing else does.

usage: python3 tools/walls/lift.py TABLE NEW_TABLE       TABLE with a palette of its own (again.py, tax_learn.py); then put.py NEW_TABLE site/data

Why: measured against white paint in the same photograph (43 modern photographs of fronts in Central Harlem and Bedford Stuyvesant, landmark reports LP-2607 and LP-2496, overcast sky), brick and brownstone fronts send back about .24 of the light,
the middle half .15 to .26; the table had .10 to .13 for the same streets. In the 1980s tax photos one front in three is dark (tax_eye.csv), in the table more than half of the brick fronts. Free aerial photographs show warm walls about 5 steps of 100 lighter than our map.
The rule: a warm colour (a from 4, b from 6 in CIE Lab) of the kinds brick, row house and small house whose lightness L is under 56 moves half of the way to 56, at most 7 steps; its hue stays. Dark red brick comes to about .15 (the rule of round four says .18 to .20).
This is less than half of the measured difference, on purpose: the exposure of photographs is never known exactly, and white paint was taken for .75.
Run it on the table of again.py first and tax_learn.py after it, so that fronts seen dark in a photo get the colours that are still dark.
"""
import sys

import cv2
import numpy as np

KINDS, TOP, MOST = (0, 1, 5), 56., 7.


def lift(P):
    """The palette [[r, g, b, kind], ...] with its dark warm colours lifted."""
    P = np.array(P); x = cv2.cvtColor(np.float32(P[None, :, :3] / 255.), cv2.COLOR_RGB2Lab)[0]; m = np.isin(P[:, 3], KINDS) & (x[:, 1] >= 4) & (x[:, 2] >= 6) & (x[:, 0] < TOP)
    x[m, 0] += np.minimum((TOP - x[m, 0]) / 2, MOST); out = P.copy(); out[m, :3] = np.round(np.clip(cv2.cvtColor(x[None], cv2.COLOR_Lab2RGB)[0], 0, 1) * 255)[m]; return out, m


if __name__ == '__main__':
    T = np.load(sys.argv[1]); P, m = lift(T['palette']); n = np.bincount(T['front'], minlength=len(P)); print(m.sum(), 'of', len(P), 'colours lifted;', n[m].sum(), 'of', n.sum(), 'fronts have one of them'); np.savez_compressed(sys.argv[2], x=T['x'], y=T['y'], side=T['side'], front=T['front'], palette=P)
