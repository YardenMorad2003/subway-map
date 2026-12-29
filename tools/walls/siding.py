"""More colours of siding for the city's low houses whose colour is only a guess: four colours are added at the end of the palette and given to some of these houses.

usage: python3 tools/walls/siding.py TABLE READ NEW_TABLE [BEFORE]
       TABLE with a palette (lift.py, tax_learn.py); READ: walls/fronts-read.npz of "Match wall colors to reality", in the order of the table: `read` 1 where a front comes from a record, a photo or was set by hand, `row` the same number for houses built together (-1 unknown)
       BEFORE: the table tax_learn.py started from; a front that differs from it has its tone from a 1980s photo and stays

Never changed: a front with read = 1, a front set from a tax photo, brick, and every house of a row in which one front is read or set from a photo (those follow their neighbours as before).
A row takes one colour, so houses built together stay together; a house without a row has its own luck. Two entries at one place get the same.
The four colours (pale yellow, slate blue, a clear pale blue, barn red) are missing among the city's house colours, which are whites, creams, greys and tans; of the guessed boarded fronts about 6, 4, 6 and 2 of 100 take them, by chance.
Both the colours and the shares are made up, from what streets of such houses usually look like. The palette may hold 255 colours (colours.py); places 0 to 250 stay as they are, so the kind of every wall stays and styles.npz with it.
"""
import sys

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

HOUSE = 5; NEW = [(226, 212, 160, .06), (112, 134, 156, .04), (176, 192, 206, .06), (116, 60, 52, .02)]

if __name__ == '__main__':
    T = np.load(sys.argv[1]); R = np.load(sys.argv[2]); P = T['palette']; front = T['front'].copy(); assert len(P) == 251, 'the colours are in already'; assert len(R['read']) == len(front) and (R['x'] == T['x']).all(), 'another order than the table'
    known = R['read'].astype(bool) | ((np.load(sys.argv[4])['front'] != front) if len(sys.argv) > 4 else False); row = R['row'].astype(np.int64); place = T['x'].astype(np.int64) * 1000003 + T['y'].astype(np.int64)
    mixed = np.zeros(row.max() + 2, bool); mixed[row[known & (row >= 0)]] = True; p = P[front]; m = ~known & ~(mixed[row] & (row >= 0)) & (p[:, 3] == HOUSE) & (p[:, 0] < p[:, 2] * 1.45)
    luck = (pd.util.hash_array(np.where(row >= 0, row, -place - 1)) % 100000) / 100000; at = 0.
    for k, c in enumerate(NEW): front[m & (luck >= at) & (luck < at + c[3])] = 251 + k; at += c[3]
    P = np.r_[P, np.array([[*c[:3], HOUSE] for c in NEW], P.dtype)]; print(m.sum(), 'boarded fronts with a guessed colour,', (front != T['front']).sum(), 'of them take a new colour'); np.savez_compressed(sys.argv[3], x=T['x'], y=T['y'], side=T['side'], front=front, palette=P)
