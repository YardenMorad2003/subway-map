"""Trailers placed by hand in the largest truck yards: rows that tools/works/trailers.py did not find, because they stand door to door, and that were only paint on the ground.

usage: python3 tools/works/lots_by_eye.py site/data [OUT.json]      after tools/works/pack.py; it adds to lots.json and is safe to run twice (a place that has a trailer within 3 m is left alone)
       with OUT.json it only writes the places as [x, y, degrees] and leaves lots.json alone

Real: that a truck or trailer stood at about that place on the day of the city's photo of 2016 (NYC Office of Technology and Innovation), the same photo that lies on the map's ground.
By eye: every place and direction, read off that photo with a grid of 10 m, a metre or so wrong; a row is its first and last trailer and a count, the ones between are spread evenly.
Made up: colours (pale ones by chance), and that each is a trailer of 13.4 m."""
import base64
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# x and y of the first and of the last trailer of a row (their middles, in the map's metres), how many, direction of their long side in degrees against the clock from east
ROWS = {
    'Hunts Point, Food Center Drive': [
        (6106.7, 8502.5, 6113, 8469.5, 10, 15), (6120.8, 8505, 6127.2, 8472.7, 10, 15),
        (6158.3, 8532.8, 6160.3, 8523.3, 2, 15), (6164.7, 8509, 6165, 8499.5, 2, 15), (6172.8, 8473, 6174.2, 8457.8, 4, 10),
        (6100.3, 8538, 6100.3, 8538, 1, 15), (6138.7, 8443.3, 6138.7, 8443.3, 1, -11), (6091.7, 8456.7, 6091.3, 8453, 2, 5), (6093, 8446.3, 6094.7, 8441.7, 2, 5),
        (6161.6, 8649.3, 6168.7, 8649.3, 3, 100), (6176.2, 8649.3, 6176.2, 8649.3, 1, 100), (6188.2, 8649.3, 6188.2, 8649.3, 1, 100), (6194.7, 8649.3, 6194.7, 8649.3, 1, 100), (6206.9, 8649.3, 6206.9, 8649.3, 1, 100), (6217.8, 8661.8, 6227.1, 8661.8, 3, 100),
        (6187.3, 8693.8, 6187.3, 8693.8, 1, 98), (6197.3, 8695, 6197.3, 8695, 1, 98), (6216.7, 8686.2, 6216.7, 8686.2, 1, 98), (6221.3, 8688.9, 6221.3, 8688.9, 1, 98), (6224.4, 8690, 6224.4, 8690, 1, 98), (6161.6, 8676.7, 6161.6, 8676.7, 1, 98), (6255.6, 8688.9, 6255.6, 8688.9, 1, 98), 
        (6273.8, 8694.4, 6277.1, 8694.4, 2, 100), (6282.2, 8694.4, 6285.6, 8694.4, 2, 100), (6293.3, 8694.4, 6293.3, 8694.4, 1, 100), (6298.2, 8694.4, 6298.2, 8694.4, 1, 100), (6303.8, 8694.4, 6303.8, 8694.4, 1, 100), (6341.1, 8679.3, 6341.1, 8679.3, 1, 10),
        (6293.3, 8627.8, 6296.7, 8627.8, 2, 100), (6304.9, 8627.8, 6304.9, 8627.8, 1, 100), (6310.7, 8627.8, 6310.7, 8627.8, 1, 100), (6317.8, 8627.8, 6317.8, 8627.8, 1, 100), (6321.8, 8627.8, 6321.8, 8627.8, 1, 100), (6335.6, 8627.8, 6347.1, 8627.8, 4, 100),
        (6235.6, 8631.1, 6235.6, 8631.1, 1, 7), (6236, 8608.9, 6236, 8608.9, 1, 7), (6244.4, 8584.4, 6244.4, 8565.3, 7, 8),
        (6258, 8556.4, 6258, 8533.6, 7, 12), (6308, 8549, 6308, 8549, 1, 97), (6318.2, 8549.6, 6318.2, 8549.6, 1, 97), (6331, 8553, 6331, 8553, 1, 97), (6341, 8554, 6341, 8554, 1, 97), 
        (6323.4, 8493, 6347.6, 8493, 8, 100), (6228, 8448, 6239.6, 8448, 4, 97), (6308.6, 8456, 6308.6, 8456, 1, 98), (6313.4, 8434, 6313.4, 8434, 1, 98), (6317.6, 8414, 6317.6, 8414, 1, 98), (6331, 8411, 6331, 8411, 1, 98), (6335.2, 8411, 6335.2, 8411, 1, 98), (6345.6, 8415, 6345.6, 8415, 1, 98), (6274, 8431, 6274, 8431, 1, 12),
    ],
    'Hunts Point, the lots on the East River': [
        (6592.5, 8822, 6592.5, 8822, 1, 117), (6602.5, 8827, 6615, 8832.5, 4, 117), (6619.5, 8834.5, 6619.5, 8834.5, 1, 117), (6626.8, 8837, 6626.8, 8837, 1, 117), (6632.5, 8838.8, 6637, 8840.5, 2, 117), (6643, 8844.5, 6657.5, 8850, 5, 117),
        (6666.8, 8853, 6666.8, 8853, 1, 117), (6682.5, 8858.8, 6682.5, 8858.8, 1, 117), (6689.5, 8862.5, 6700, 8868.8, 4, 117), (6711.8, 8873.8, 6716.3, 8875.8, 2, 117), (6722.5, 8878, 6726.3, 8880, 2, 117), (6742.5, 8886.3, 6746.3, 8888.8, 2, 112), (6753, 8890.5, 6757, 8891, 2, 108),
        (6789.5, 8794.5, 6807.5, 8760, 11, 20), (6810, 8753.8, 6813, 8747, 2, 20), (6824.5, 8720, 6835, 8698, 7, 20), (6835, 8693.8, 6845, 8673.8, 6, 20), (6845, 8669.5, 6870.5, 8613.5, 16, 20),
        (6800, 8720, 6808.8, 8722.5, 3, 108), (6800, 8672.5, 6800, 8672.5, 1, 20), (6808.8, 8652, 6810.8, 8645, 3, 20), (6816.3, 8635, 6822.5, 8614.5, 6, 20), (6801.3, 8618.8, 6806.3, 8620, 2, 110),
        (6765, 8508, 6791.3, 8510, 7, 100), (6797.5, 8510.5, 6883.8, 8512.5, 21, 91), (6718, 8518.8, 6720, 8503.8, 5, 12), (6733.8, 8516.3, 6735.5, 8507, 4, 12),
        (6727.5, 8526.3, 6771.3, 8540.5, 12, 118), (6778.8, 8545.5, 6833.8, 8568.8, 15, 112), (6790, 8533.8, 6790, 8533.8, 1, 20), (6833.8, 8552.5, 6837.5, 8536.3, 5, 15), (6845, 8573.8, 6848.8, 8561.3, 4, 20),
        (6820, 8615.5, 6832.5, 8587.5, 9, 15), (6842.5, 8595, 6846.3, 8593.8, 2, 105), (6868.8, 8610, 6883.8, 8567.5, 12, 18), (6887.5, 8558.8, 6897.5, 8535, 7, 18), (6896.3, 8525.5, 6895.5, 8521.3, 2, -15), (6803.8, 8616.3, 6807.5, 8616.3, 2, 100),
    ],
    'Hunts Point, the bus lot on Food Center Drive and the lot by the fish market': [
        (6602.5, 8994.5, 6638, 9020.5, 14, 126), (6577.5, 9016.8, 6588.8, 9023.8, 5, 126), (6584.5, 9007, 6596.3, 9014.5, 5, 126),
        (6665.6, 8264.4, 6665.6, 8264.4, 1, 92), (6669.3, 8265.6, 6669.3, 8265.6, 1, 92), (6675.6, 8257.8, 6675.6, 8257.8, 1, 92), (6680.4, 8256.7, 6680.4, 8256.7, 1, 92), (6684.4, 8253.3, 6684.4, 8253.3, 1, 92), (6675.6, 8243.3, 6675.6, 8243.3, 1, 92), (6688.2, 8250, 6688.2, 8250, 1, 92), (6692.2, 8247.8, 6692.2, 8247.8, 1, 92), (6695.6, 8246.7, 6695.6, 8246.7, 1, 92), (6698.9, 8248.9, 6698.9, 8248.9, 1, 92), (6703.3, 8243.3, 6703.3, 8243.3, 1, 92), (6707.1, 8238.9, 6707.1, 8238.9, 1, 92), 
        (6721.1, 8234.4, 6721.1, 8234.4, 1, 95), (6725.6, 8234.4, 6725.6, 8234.4, 1, 95), (6710, 8267.1, 6710, 8267.1, 1, -30), (6707.8, 8263.3, 6707.8, 8263.3, 1, -30), (6688.9, 8272.9, 6688.9, 8272.9, 1, -30), (6726.2, 8274.4, 6726.2, 8274.4, 1, -30), (6724.4, 8260, 6724.4, 8260, 1, -25), (6722.2, 8254.4, 6722.2, 8254.4, 1, -25), (6674, 8280.7, 6674, 8280.7, 1, -25), 
        (6750, 8248.9, 6745.6, 8236.7, 4, 5), (6755.6, 8261.8, 6755.6, 8261.8, 1, 60), (6768.4, 8270.7, 6768.4, 8270.7, 1, 65), (6784.9, 8291.6, 6784.9, 8291.6, 1, 50), (6760, 8303.3, 6751.1, 8291.1, 4, -35), (6643.3, 8278.9, 6643.3, 8278.9, 1, 110), (6638.9, 8270.7, 6638.9, 8270.7, 1, 110), 
    ],
}
PALE = ['#d8d8d8', '#d8d8d8', '#c0c0c0', '#d8d8d8', '#c0c0c0', '#a8a8a8', '#d8d8c0', '#c0d8d8']


def chance(x, y): v = math.sin(x * 12.9898 + y * 78.233) * 43758.5453; return v - math.floor(v)


def places():
    out = []
    for name, rows in ROWS.items():
        for x0, y0, x1, y1, n, deg in rows: out += [(x0 + (x1 - x0) * k / max(n - 1, 1), y0 + (y1 - y0) * k / max(n - 1, 1), deg) for k in range(n)]
    return [v for i, v in enumerate(out) if not any(math.hypot(v[0] - w[0], v[1] - w[1]) < 2.2 for w in out[max(0, i - 400):i])]   # two rows read off neighbouring pictures may share a trailer


def old(t):
    """lots.json's trailers as the rows kinds.write() took."""
    n = t['n']; get = lambda k, kind: np.frombuffer(base64.b64decode(t[k]), kind); X, Y = np.cumsum(get('x', '<i4')) / 10, np.cumsum(get('y', '<i4')) / 10; turn = get('turn', '<u2') / 65536 * 2 * math.pi; size = lambda k: get(k, '<u2') / 10 if isinstance(t[k], str) else np.full(n, t[k] / 10); dye, seed = get('dye', 'u1'), get('seed', 'u1')
    L, H, W, F = (size(k) for k in ('long', 'high', 'wide', 'foot')); return [(float(X[i]), float(Y[i]), float(turn[i]), float(L[i]), float(H[i]), float(W[i]), float(F[i]), '#' + t['colours'][dye[i]], seed[i] / 255) for i in range(n)]


def main(a):
    l = places()
    if len(a) > 1: json.dump([[round(x, 1), round(y, 1), d] for x, y, d in l], open(a[1], 'w')); print(len(l), 'places'); return
    from kinds import write
    path = a[0] + '/lots.json'; data = json.load(open(path)); have = old(data['trailer']); cell = {}
    for v in have: cell.setdefault((int(v[0] // 4), int(v[1] // 4)), []).append(v)
    near = lambda x, y: any(math.hypot(v[0] - x, v[1] - y) < 3 for i in (-1, 0, 1) for j in (-1, 0, 1) for v in cell.get((int(x // 4) + i, int(y // 4) + j), ()))
    more = [(x, y, math.radians(d) + (math.pi if chance(round(x / 40), round(y / 40)) < .5 else 0), 13.4, 1, 1, 0, PALE[int(chance(x, y) * len(PALE))], chance(y, x)) for x, y, d in l if not near(x, y)]
    data['trailer'] = write(have + more); json.dump(data, open(path, 'w'), separators=(',', ':')); print(len(have), 'trailers before,', len(more), 'more by eye,', len(l) - len(more), 'were there already')


if __name__ == '__main__': main(sys.argv[1:])
