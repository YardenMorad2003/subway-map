"""Learns which colours are plants: writes tools/roofs/colours.npz.      usage: python3 tools/roofs/colours.py site/data      after photos.py; only needed if photos of another year are added

For each year it compares the colours in OpenStreetMap's parks and gardens ($PHOTO_WORK/roofs/use.pkl) with those of all roofs. Parks also hold paths and shade, so what looks more like a roof is left out and the count made again.
"""

from find import *
import shapely
from scipy.ndimage import gaussian_filter

YM = ["14", "16", "18", "20", "22", "24"]
YO = ["16", "18", "20", "22", "24"]


def train(tiles, years):
    gr = [shapely.from_wkb(r["geometry"]) for r in pickle.load(open(WORK + "/roofs/use.pkl", "rb")) if r["class"] in ("grass", "garden", "park", "meadow", "flowerbed", "village_green")]
    tree = shapely.STRtree(gr)
    P = []
    Q = []
    for tx, ty in tiles:
        ims = [load(y, tx, ty) for y in years]
        if any(i is None for i in ims):
            print("missing", tx, ty)
            continue
        L, own, ang, th = roofs(tx, ty)
        x0, y1 = tx * T - PAD, (ty + 1) * T + PAD
        g = np.zeros((N, N), np.uint8)
        bb = shapely.box(x0 / KX + LO, (y1 - T - 2 * PAD) / KY + LA, (x0 + T + 2 * PAD) / KX + LO, y1 / KY + LA)
        for k in tree.query(bb):
            for p in shapely.get_parts(gr[k]):
                if p.geom_type == "Polygon":
                    c = shapely.get_coordinates(p.exterior)
                    cv2.fillPoly(g, [np.round(np.stack([((c[:, 0] - LO) * KX - x0) / RES, (y1 - (c[:, 1] - LA) * KY) / RES], 1) * 16 - 8).astype(np.int32)], 1, shift=4)
        far = cv2.dilate((own > 0).astype(np.uint8), np.ones((9, 9), np.uint8)) == 0
        I = np.stack([idx(i) for i in ims], -1)
        a = I[(g > 0) & far]
        b = I[(own > 0)]
        rng = np.random.default_rng(0)
        P.append(a[rng.permutation(len(a))[:400000]])
        Q.append(b[rng.permutation(len(b))[:500000]])
    P = np.concatenate(P)
    Q = np.concatenate(Q)
    w = np.ones(len(P))
    print(len(P), len(Q))
    for it in range(4):
        tab = []
        for k in range(len(years)):

            def sm(c):
                c = c.reshape(B, B, B).astype(np.float32)
                return gaussian_filter(c, 0.8).ravel()

            p = sm(np.bincount(P[:, k], w, minlength=B**3))
            q = sm(np.bincount(Q[:, k], minlength=B**3))
            p = (p + 1e-3) / (w.sum() + 1e-3 * B**3)
            q = (q + 1e-3) / (len(Q) + 1e-3 * B**3)
            tab.append(np.clip(np.log(p / q), -3, 3).astype(np.float32))
        s = sum(t[P[:, k]] for k, t in enumerate(tab))
        w = (s > 1.5 * 1).astype(float)
        print(it, "kept", w.mean(), "roofs above 3:", (sum(t[Q[:, k]] for k, t in enumerate(tab)) > 3).mean())
    return tab


if __name__ == "__main__":
    setup()
    M = [(-10, -3), (-10, -1), (-11, 1), (-9, 3), (-12, 2), (-10, 0), (-9, 1)]
    O_ = [(-7, -11), (-6, -10), (-3, -10), (-2, -7), (1, 9), (2, 12), (-8, -12)]
    out = {}  # Manhattan; the other boroughs, whose photos have another tint
    for k, y, q in ("M", YM, M), ("O", YO, O_):
        out["years_" + k] = np.array(y)
        out[k] = np.round(np.stack(train(q, y)) * 20).astype(np.int8)
    np.savez_compressed(HERE + "/colours.npz", **out)
