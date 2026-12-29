"""Do our lit walls have the colour of real ones? Takes pictures of house fronts in three landmark districts on the running map and compares their wall colour with modern colour photographs of the same districts.

usage: LIVE=/tmp/live python3 tools/walls/fronts_check.py [OUT]       needs tools/look/live.mjs running (see there); OUT: a folder for the pictures, default /tmp/fronts

fronts_views.csv: 110 fronts (middle of the street wall, the way out of it, height, place in the palette) in Central Harlem West 130th to 132nd Street, Sunset Park South and Bedford Stuyvesant, drawn by chance.
fronts_modern.csv: the wall colour (CIE Lab) of 254 photographs in the city's landmark designation reports LP-2607 (2018), LP-2622 and LP-2623 (2019), LP-2496 (2013), taken under an overcast sky; numbers only, read by wall() below, the photographs are not kept.
The commonest colour in the middle of a picture is taken for the wall, after sky, leaves and window holes are left out. Hue is the angle of (a, b): 45 is a pinkish red brown, 60 brown, 75 orange brown or tan, 90 yellow.
How light the photographs are exposed is not known, so compare hue and a, b, not L. Fronts that face south stand in the sun at noon; the others are in the shade.
"""
import json, os, subprocess, sys

import cv2
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))


def lab(im): x = cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(np.float32); return np.stack([x[..., 0] * (100 / 255), x[..., 1] - 128, x[..., 2] - 128], -1)


def wall(im):
    """[L, a, b] of the wall in the middle of a picture, or None."""
    h, w = im.shape[:2]; mid = im[int(.06 * h):int(.56 * h), int(.25 * w):int(.75 * w)]; A = lab(cv2.GaussianBlur(im, (3, 3), 0)).reshape(-1, 3); M = lab(cv2.GaussianBlur(mid, (3, 3), 0)).reshape(-1, 3); lo, hi = np.percentile(A[:, 0], [3, 97]); ch = np.hypot(M[:, 1], M[:, 2])
    P = M[(M[:, 0] > lo + .12 * (hi - lo)) & ~((M[:, 2] < -10) & (M[:, 0] > 45)) & ~((M[:, 1] < -9) & (M[:, 2] > 6)) & ~((M[:, 0] > hi - .04 * (hi - lo)) & (ch < 6))]
    if len(P) < 400: return None
    cv2.setRNGSeed(1); _, l, c = cv2.kmeans(P, 3, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, .5), 2, cv2.KMEANS_PP_CENTERS); return c[np.bincount(l.ravel(), minlength=3).argmax()]


def line(name, D):
    q = lambda v: ' '.join(f'{x:5.1f}' for x in np.percentile(v, [25, 50, 75])); print(f'{name:28s} {len(D):3d}  L {q(D.L)}   a {q(D.a)}   b {q(D.b)}   hue {q(np.degrees(np.arctan2(D.b, D.a)))}')


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else '/tmp/fronts'; os.makedirs(out, exist_ok=True); V = pd.read_csv(f'{HERE}/fronts_views.csv'); rows = []
    for s in range(0, len(V), 8):
        g = V.iloc[s:s + 8]; views = [[r.wx, r.wy, min(r.high * .55, 9), 17, float(np.arctan2(r.nx, -r.ny)), 1.5] for r in g.itertuples()]
        subprocess.run([sys.executable, f'{HERE}/../look/go.py', json.dumps({'views': views, 'out': f'{out}/v{s}_'})], capture_output=True, env={**os.environ, 'T': '600'})
        for i in range(len(g)): im = cv2.imread(f'{out}/v{s}_{i}.jpg' if len(g) > 1 else f'{out}/v{s}_.jpg'); c = wall(im) if im is not None else None; rows.append(c if c is not None else [np.nan] * 3)
    V[['L', 'a', 'b']] = np.array(rows); V = V.dropna(); P = pd.read_csv(f'{HERE}/fronts_modern.csv'); T = np.array(json.load(open(f'{HERE}/../../site/data/looks.json'))['palette'])[:, :3]; t = lab(np.uint8(T)[None, :, ::-1].copy())[0]; V[['tL', 'ta', 'tb']] = t[V.face]
    print('the middle half and the median of each, first to third quarter\n')
    for p in ('harlem', 'sunset', 'bedstuy'):
        v = V[V.place == p]; line(p + ', photographs', P[P.place == p]); line(p + ', our table as it is', v.assign(L=v.tL, a=v.ta, b=v.tb)); line(p + ', our map in the shade', v[v.ny >= -.3]); line(p + ', our map in the sun', v[v.ny < -.3]); print()
