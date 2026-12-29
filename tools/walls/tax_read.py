"""Reads the colour of the street front out of each fetched 1980s tax photo: a few numbers for a building, nothing else is kept.

usage: python3 tools/walls/tax_read.py WORK       after tax_sample.py fetch; writes WORK/tax/read.csv, a row for each photo

How: the photos are video stills, either the whole frame (610 wide, the caption in a box near the bottom) or a strip cut around the building (the caption below it). The front is looked for in the middle of the picture, above the cars:
sky (bright and without colour at the top), window holes and deep shade (nearly black) and leaves (green) are left out, the rest is sorted into three colours and the commonest is taken for the wall.
The photo's own cast: its darkest and its brightest parts should be without colour (shade and window holes, white sky and paint), so their tint is taken off, by how light the wall is.
Columns: bbl, wide (1 whole frame), L a b (the wall, CIE Lab, cast taken off), a0 b0 (before that), rel (how light the wall is between the photo's darkest and lightest parts, 0 to 1), share (of the middle that is wall),
L2 a2 b2 (the second colour), sat (how colourful the whole photo is: black-and-white ones are near 0), n (points counted); and how the photo is exposed: gL g25 g75 (lightness of the ground at its foot), mL (of the whole photo), midL mid25 mid75 (of its middle), lo hi (its darkest and lightest parts), sky (share of white sky at the top), sd (how even the wall is), k25 k50 k75 k90 (lightness of all that may be wall), L3 (the third colour), kept (share of the middle that may be wall). Photos where no wall is found get no row.
"""
import glob, os, sys
from multiprocessing import Pool

import cv2
import numpy as np
import pandas as pd


def lab(im): x = cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(np.float32); return np.stack([x[..., 0] * (100 / 255), x[..., 1] - 128, x[..., 2] - 128], -1)


def read(f):
    im = cv2.imread(f)
    if im is None: return None
    h, w = im.shape[:2]; wide = w > 400
    if wide: pic = im[30:405, 40:570]; mid = pic[int(.22 * 375):int(.78 * 375), int(.27 * 530):int(.73 * 530)]; foot = np.r_[pic[330:372, :130].reshape(-1, 3), pic[330:372, 400:].reshape(-1, 3)][None]   # beside the caption
    else: pic = im[45:345, 4:w - 4]; mid = pic[int(.2 * 300):int(.78 * 300), int(.15 * (w - 8)):int(.85 * (w - 8))]; foot = pic[262:298]
    if pic.size == 0 or mid.size == 0: return None
    A = lab(cv2.GaussianBlur(pic, (3, 3), 0)).reshape(-1, 3); M = lab(cv2.GaussianBlur(mid, (3, 3), 0)).reshape(-1, 3); L = A[:, 0]; lo, hi = np.percentile(L, [3, 97])
    if hi - lo < 25: return None   # an empty or failed frame
    dark, light = A[L <= np.percentile(L, 6)], A[L >= np.percentile(L, 96)]; d, l = np.median(dark, 0), np.median(light, 0)   # the cast at the dark and at the light end
    chroma = np.hypot(M[:, 1], M[:, 2]); keep = (M[:, 0] > lo + .12 * (hi - lo)) & ~((M[:, 0] > hi - .06 * (hi - lo)) & (chroma < 9)) & ~((M[:, 1] - d[1] < -9) & (M[:, 2] - d[2] > 6))
    P = M[keep]
    if len(P) < 400: return None
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, .5); cv2.setRNGSeed(1); _, lab_, c = cv2.kmeans(P, 3, None, crit, 2, cv2.KMEANS_PP_CENTERS); n = np.bincount(lab_.ravel(), minlength=3); o = np.argsort(-n); c1, c2 = c[o[0]], c[o[1]]
    t = np.clip((c1[0] - d[0]) / max(l[0] - d[0], 1), 0, 1); cast = d[1:] * (1 - t) + l[1:] * t; t2 = np.clip((c2[0] - d[0]) / max(l[0] - d[0], 1), 0, 1); cast2 = d[1:] * (1 - t2) + l[1:] * t2
    G = lab(foot).reshape(-1, 3); top = lab(pic[:int(.12 * len(pic))]).reshape(-1, 3); sky = float(((top[:, 0] > hi - .08 * (hi - lo)) & (np.hypot(top[:, 1], top[:, 2]) < 10)).mean())
    k25, k50, k75, k90 = np.percentile(P[:, 0], [25, 50, 75, 90]); c3 = c[o[2]]
    return dict(k25=k25, k50=k50, k75=k75, k90=k90, L3=c3[0], kept=len(P) / len(M), gL=np.median(G[:, 0]), g25=np.percentile(G[:, 0], 25), g75=np.percentile(G[:, 0], 75), mL=np.median(L), midL=np.median(M[:, 0]), mid25=np.percentile(M[:, 0], 25), mid75=np.percentile(M[:, 0], 75), sky=sky, sd=float(P[lab_.ravel() == o[0], 0].std()), bbl=os.path.basename(f)[:10], wide=int(wide), L=c1[0], a=c1[1] - cast[0], b=c1[2] - cast[1], a0=c1[1], b0=c1[2], rel=(c1[0] - lo) / (hi - lo), share=n[o[0]] / len(M), L2=c2[0], a2=c2[1] - cast2[0], b2=c2[2] - cast2[1], share2=n[o[1]] / len(M),
                sat=float(np.median(np.hypot(A[:, 1], A[:, 2]))), lo=lo, hi=hi, da=d[1], db=d[2], la=l[1], lb=l[2], n=len(P))


if __name__ == '__main__':
    work = sys.argv[1]; fs = sorted(glob.glob(f'{work}/tax/photos/*.jpg'))
    with Pool(4) as p: rows = [r for r in p.map(read, fs, chunksize=50) if r]
    pd.DataFrame(rows).round(2).to_csv(f'{work}/tax/read.csv', index=False); print(len(fs), 'photos,', len(rows), 'read')
