"""House numbers: the number of each house on a small plate on its street wall.

    python3 tools/signs/house_numbers.py --fetch WORK      the city's address points (NYC Open Data uf93-f8nk, about 970,000, 48 MB) into WORK/address-points.csv
    python3 tools/signs/house_numbers.py WORK site/data    writes site/data/n/<i>_<j>.bin, one file for each square of 2 km; run it after d/ is final

Real: the number and the house it belongs to (the city puts each address point at the front of its building).
Worked out: the spot on the wall: on the house's street front nearest to the address point, at that front's nearer end (the map's windows fill a front in whole bays, so its ends are wall).
Made up: the plate, its height, colour and typeface. Only ordinary houses get one; buildings drawn one by one (icons.json) have entrances of their own and are left out.

A file is a row of records of 8 bytes: x and y in the square in decimetres (2 x uint16), the way the wall looks in steps of 360/256 degrees (uint8),
and the number in three bytes, lowest first: a plain number as it is; a number of Queens such as 156-02 as 156 * 100 + 2 with the highest bit set.
Letters and halves behind a number (12A, 12 1/2) are dropped. Of several numbers at the same end of a front only one is kept.
"""
import csv, os, re, sys, urllib.request
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
URL = 'https://data.cityofnewyork.us/resource/uf93-f8nk.csv?$select=house_number,the_geom&$limit=1200000&$order=objectid'
CELL, FAR, APART, EDGE = 2000, 9., 1., .34   # metres: a square of the data; how far an address point may lie from its wall; least distance of two plates; from the end of a front to the middle of its plate


def fetch(work):
    os.makedirs(work, exist_ok=True); urllib.request.urlretrieve(URL, f'{work}/address-points.csv'); print(sum(1 for _ in open(f'{work}/address-points.csv')) - 1, 'address points')


def code(text):
    """The three bytes' worth of a house number, or None for what the plate cannot say."""
    m = re.fullmatch(r'(\d{1,3})-(\d{1,2})', text)
    if m: return 1 << 23 | int(m[1]) * 100 + int(m[2])
    m = re.match(r'\d{1,5}', text)
    return int(m[0]) if m and 0 < int(m[0]) < 1 << 23 else None


def points(work):
    out = []
    for number, geom in csv.reader(open(f'{work}/address-points.csv')):
        m = re.match(r'POINT \((\S+) (\S+)\)', geom); c = code(number.strip())
        if m and c: out.append(((float(m[1]) + 73.95) * 84478, (float(m[2]) - 40.73) * 111049, c))
    return np.array(out)


def main(a):
    if a[:1] == ['--fetch']: return fetch(a[1])
    import shapely
    from public import squares
    work, site = a; P = points(work); houses = squares(site)
    # every street wall of every house as a piece of line
    A, B, N = [], [], []
    for ring, street, high in houses:
        q = np.roll(ring, -1, 0); d = q - ring; long = np.hypot(*d.T); ok = street & (long >= .3); n = len(ring)
        if not ok.any(): continue
        sign = 1 if (ring[:, 0] * q[:, 1] - q[:, 0] * ring[:, 1]).sum() > 0 else -1; ang = np.arctan2(d[:, 1], d[:, 0])
        # walls in one line are one front, as the map draws its windows: whole bays from end to end, so both ends of a front are wall, not glass
        turned = lambda i, j: abs((ang[j] - ang[i] + np.pi) % (2 * np.pi) - np.pi) > .14; starts = [i for i in range(n) if ok[i] and (not ok[i - 1] or turned(i - 1, i))] or [int(np.flatnonzero(ok)[0])]
        for i in starts:
            k = i
            while (k + 1) % n != i and ok[(k + 1) % n] and not turned(k % n, (k + 1) % n): k += 1
            p0, p1 = ring[i], q[k % n]; run = np.hypot(*(p1 - p0))
            if run >= 1.5: A.append(p0); B.append(p1); N.append(np.array([p1[1] - p0[1], p0[0] - p1[0]]) / run * sign)
    A, B, N = np.array(A), np.array(B), np.array(N); tree = shapely.STRtree(shapely.linestrings(np.stack([A, B], 1)))
    pt, wall = tree.query_nearest(shapely.points(P[:, :2]), max_distance=FAR, all_matches=False)
    t = np.clip(((P[pt, :2] - A[wall]) * (B[wall] - A[wall])).sum(1) / ((B[wall] - A[wall]) ** 2).sum(1), 0, 1); long = np.hypot(*(B[wall] - A[wall]).T)
    t = np.where(long < 1.6, .5, np.where(t < .5, EDGE / long, 1 - EDGE / long)); at = A[wall] + (B[wall] - A[wall]) * t[:, None]   # at the end of the front nearest to the address point
    # the address point must lie on the house's side of the wall or just before it, not across the street
    ahead = ((P[pt, :2] - at) * N[wall]).sum(1); ok = ahead < 3; pt, wall, at = pt[ok], wall[ok], at[ok]
    # one plate for each stretch of wall: in the order of the walls, drop what is too close to one kept
    order = np.lexsort((at[:, 1], at[:, 0], wall)); keep = []; last = None
    for i in order:
        if last is not None and wall[i] == wall[last] and np.hypot(*(at[i] - at[last])) < APART: continue
        keep.append(i); last = i
    keep = np.array(keep); pt, wall, at = pt[keep], wall[keep], at[keep]
    turn = np.round(np.degrees(np.arctan2(N[wall, 1], N[wall, 0])) % 360 * 256 / 360).astype(int) % 256; num = P[pt, 2].astype(np.int64)
    os.makedirs(f'{site}/n', exist_ok=True)
    for f in os.listdir(f'{site}/n'): os.remove(f'{site}/n/{f}')
    ci, cj = np.floor(at[:, 0] / CELL).astype(int), np.floor(at[:, 1] / CELL).astype(int); total = 0
    for i, j in sorted(set(zip(ci, cj))):
        m = (ci == i) & (cj == j); n = int(m.sum()); r = np.zeros((n, 8), np.uint8); x = np.clip(np.round((at[m, 0] - i * CELL) * 10), 0, 19999).astype(np.uint16); y = np.clip(np.round((at[m, 1] - j * CELL) * 10), 0, 19999).astype(np.uint16)
        r[:, 0] = x & 255; r[:, 1] = x >> 8; r[:, 2] = y & 255; r[:, 3] = y >> 8; r[:, 4] = turn[m]; r[:, 5] = num[m] & 255; r[:, 6] = num[m] >> 8 & 255; r[:, 7] = num[m] >> 16 & 255
        open(f'{site}/n/{i}_{j}.bin', 'wb').write(r.tobytes()); total += n
    print(f'{total} house numbers on {len(set(wall))} walls of {len(houses)} houses; {len(P) - total} address points without a street wall of an ordinary house within {FAR:.0f} m, or too close to another')


if __name__ == '__main__': main(sys.argv[1:])
