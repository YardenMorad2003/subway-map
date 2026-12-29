"""Finds solar panels in the photos of 2024, and the helipads that OpenStreetMap has on roofs.

usage: python3 tools/roofs/panels.py site/data      after fetch.sh; writes $PHOTO_WORK/roofs/sun/{x}_{y}.pkl; about 20 minutes

It looks where the city has a permit for panels from before the photo was taken, or OpenStreetMap a mark for them, and 22 m around: many permits lead to a neighbour. Panels are dark blue-grey, right-angled and have a fine light grid.
Even dark patches are shade or tar and stay out, as does what lies in the shade of a higher roof. Panels on pitched roofs are not looked for.
"""

import collections
import glob

from find import *
from photos import area
import shapely

P_ = 1 / 8.0
S = 22
n_ = int(2 * S / P_)


def places():
    """one spot per building with a permit or a mark"""
    L = collections.defaultdict(str)
    out = []
    for r in json.load(open(WORK + "/roofs/permits.json")):
        if r.get("filing_status") in ("LOC Issued", "Permit Entire") and (r.get("filing_date") or "9")[:7] < "2024-04":
            L[r["bin"]] = 1
    for r in json.load(open(WORK + "/roofs/houses.json")):
        if r["bin"] in L and r.get("the_geom"):
            c = shapely.from_geojson(json.dumps(r["the_geom"])).centroid
            out.append(((c.x - LO) * KX, (c.y - LA) * KY))
    return out


def marks():
    """the spots of panels in OpenStreetMap, as far as the city's houses are drawn"""
    out = []
    for r in pickle.load(open(WORK + "/roofs/infra.pkl", "rb")):
        if r["class"] == "generator" and "solar" in str(r["source_tags"]):
            g = shapely.transform(shapely.from_wkb(r["geometry"]), lambda c: (c - [LO, LA]) * [KX, KY]).centroid
            if cellraw(int(g.x // CELL), int(g.y // CELL)) is not None:
                out.append((g.x, g.y))
    return out


def tan(e):
    return np.tan(np.radians(e))


def boxes(m, least=3.5, short=1.4):
    """takes the largest right-angled piece out of a mask again and again: row, column, height, width in pixels of 1/4 m"""
    m = m.copy()
    out = []
    for _ in range(14):
        H_ = np.zeros(m.shape[1], int)
        best = (0,)
        for r in range(m.shape[0]):
            H_ = np.where(m[r], H_ + 1, 0)
            st = []
            for c in range(len(H_) + 1):
                h = H_[c] if c < len(H_) else 0
                s = c
                while st and st[-1][1] >= h:
                    s, k = st.pop()
                    a = k * (c - s)
                    if a > best[0] and min(k, c - s) * 0.25 >= short:
                        best = (a, r - k + 1, s, k, c - s)
                st.append((s, h))
        if best[0] / 16 < least:
            break
        _, r, c, h, w = best
        out.append((r, c, h, w))
        m[max(0, r - 1) : r + h + 1, max(0, c - 1) : c + w + 1] = False
    return out


def tile(q):
    """all panels near the spots of one 500 m tile: x, y, width, depth, angle, height of the roof"""
    (tx, ty), spots = q
    L, own, ang, things = roofs(tx, ty)
    if not L:
        return [], []
    X0, Y1 = tx * T - PAD, (ty + 1) * T + PAD
    top = np.r_[0, [r[1] for r in L]].astype(np.float32)
    flat = np.r_[False, [bool(r[2]) for r in L]]
    Z = top[own]
    for x, y, w, d, a, h, rnd, on in things:
        c, s = np.cos(a), np.sin(a)
        p = np.array([[-w, -d], [w, -d], [w, d], [-w, d]]) @ np.array([[c, s], [-s, c]]) + [x, y]
        k = np.zeros(1)
        i, j = int((Y1 - y) / RES), int((x - X0) / RES)
        if 0 <= i < N and 0 <= j < N:
            cv2.fillPoly(Z, [np.round(np.stack([(p[:, 0] - X0) / RES, (Y1 - p[:, 1]) / RES], 1)).astype(np.int32)], float(Z[i, j] + h))
    seen = np.zeros((N, N), bool)
    out = []
    for x, y in spots:
        now = area("24", 20, x - S, y + S, n_, n_, P_).astype(np.float32)
        yy, xx = np.mgrid[0:n_, 0:n_]
        wx, wy = x - S + (xx + 0.5) * P_, y + S - (yy + 0.5) * P_
        r_, c_ = ((Y1 - wy) / RES).astype(int).clip(0, N - 1), ((wx - X0) / RES).astype(int).clip(0, N - 1)
        o = own[r_, c_]
        z = Z[r_, c_]
        lum = lambda a: cv2.blur(a @ np.float32([0.114, 0.587, 0.299]), (3, 3))
        l = lum(now)
        blue = cv2.blur(now[..., 0] - now[..., 2], (3, 3))
        sh = np.zeros(o.shape, bool)
        for az in (165, 190, 215):
            for s in np.arange(0.75, 22, 0.75):
                M = np.float32([[1, 0, -s * np.sin(np.radians(az)) / P_], [0, 1, s * np.cos(np.radians(az)) / P_]])
                sh |= cv2.warpAffine(z, M, (n_, n_), flags=0, borderValue=0) > z + s * tan(42) + 0.5
        edge = z - cv2.erode(z, np.ones((13, 13), np.uint8)) > 1.5
        L0 = now @ np.float32([0.114, 0.587, 0.299])
        gx, gy = cv2.Sobel(L0, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(L0, cv2.CV_32F, 0, 1, ksize=3)
        far = np.abs(L0 - cv2.blur(L0, (11, 11)))
        for k in np.unique(o):
            if k == 0 or not flat[k]:
                continue
            m = o == k
            if m.sum() * P_ * P_ < 25:
                continue
            mid = np.percentile(l[m], 70)
            if mid < 105:
                continue
            dark = (m & (l < min(148, mid * 0.76)) & (blue > -2) & ~sh & ~edge & ~seen[r_, c_]).astype(np.uint8)
            if dark.sum() * P_ * P_ < 4:
                continue
            dark = cv2.morphologyEx(cv2.morphologyEx(dark, cv2.MORPH_CLOSE, np.ones((13, 13))), cv2.MORPH_OPEN, np.ones((7, 7)))
            n, lab, st, _ = cv2.connectedComponentsWithStats(dark)
            for c0 in range(1, n):
                if st[c0, 4] * P_ * P_ < 3.5:
                    continue
                q = cv2.erode((lab == c0).astype(np.uint8), np.ones((3, 3))) > 0
                g = np.hypot(gx, gy) * q
                a = np.arctan2((g * np.sin(4 * np.arctan2(-gy, gx))).sum(), (g * np.cos(4 * np.arctan2(-gy, gx))).sum()) / 4
                near = (a - ang[L[k - 1][3]][1] + np.pi / 4) % (np.pi / 2) - np.pi / 4
                if abs(near) < 0.22:
                    a -= near
                ca, sa = np.cos(a), np.sin(a)
                G = int(2 * S * 1.42 / 0.25)
                u, v = np.meshgrid((np.arange(G) - G / 2 + 0.5) * 0.25, (np.arange(G) - G / 2 + 0.5) * 0.25)
                dx, dy = u * ca - v * sa, u * sa + v * ca
                mx, my = ((dx + S) / P_ - 0.5).astype(np.float32), ((S - dy) / P_ - 0.5).astype(np.float32)
                R = cv2.remap((lab == c0).astype(np.float32), mx, my, 1) > 0.5
                F = cv2.remap(far, mx, my, 1)
                B_ = cv2.remap(L0, mx, my, 1)
                R = cv2.morphologyEx(R.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5)))
                for r, c, h, w in boxes(R > 0):
                    cu, cv = (c + w / 2 - G / 2) * 0.25, (r + h / 2 - G / 2) * 0.25
                    px, py = x + cu * ca - cv * sa, y + cu * sa + cv * ca
                    z_ = F[r + 1 : r + h - 1, c + 1 : c + w - 1].mean() / max(20, B_[r : r + h, c : c + w].mean())
                    l_, b_ = float(np.median(B_[r : r + h, c : c + w])), float(np.median(cv2.remap(blue, mx, my, 1)[r : r + h, c : c + w]))
                    if (z_ > 0.08 or z_ > 0.045 and b_ < 18 and l_ > 75) and (b_ < 24 or z_ > 0.12) and (l_ > 70 or z_ > 0.14) and (l_ < 150 or z_ > 0.15):
                        out.append((px, py, w * 0.25 + 0.2, h * 0.25 + 0.2, a, float(top[k]), float(z_), l_, b_))
                    q = np.array([[-w, -h], [w, -h], [w, h], [-w, h]]) * 0.125 @ np.array([[ca, sa], [-sa, ca]]) + [px, py]
                    b = seen.astype(np.uint8)
                    cv2.fillPoly(b, [np.round(np.stack([(q[:, 0] - X0) / RES, (Y1 - q[:, 1]) / RES], 1)).astype(np.int32)], 1)
                    seen |= b > 0
    good, gone = [], []
    for b in out:
        x, y, w, d, a = b[:5]
        c, s_ = np.cos(a), np.sin(a)
        bad = []
        for t in things:
            u, v = (t[0] - x) * c + (t[1] - y) * s_, (t[1] - y) * c - (t[0] - x) * s_
            if abs(u) < w / 2 and abs(v) < d / 2:
                bad.append((t[0], t[1], t[5], t[2] * t[3] * 4))
        if any(q[2] > 1.6 and q[3] > 3 for q in bad):
            continue  # a stair head stands there: no panels
        good.append(b)
        gone += [q[:2] for q in bad]
    return good, gone


def jobs(P):
    D = collections.defaultdict(list)
    for x, y in P:
        D[int(x // T), int(y // T)].append((x, y))
    return D


def one(q):
    try:
        return q[0], tile(q)
    except Exception as e:
        return q[0], repr(e)


def pads():
    out = []
    for r in pickle.load(open(WORK + "/roofs/infra.pkl", "rb")):
        if r["class"] != "helipad":
            continue
        g = shapely.transform(shapely.from_wkb(r["geometry"]), lambda c: (c - [LO, LA]) * [KX, KY])
        x, y = g.centroid.x, g.centroid.y
        if cellraw(int(x // CELL), int(y // CELL)) is None:
            continue
        L, own, ang, things = roofs(int(x // T), int(y // T))
        X0, Y1 = (x // T) * T - PAD, (y // T + 1) * T + PAD
        k = own[int((Y1 - y) / RES), int((x - X0) / RES)]
        size = np.sqrt(g.area) if g.geom_type != "Point" else 0
        if k:
            out.append((x, y, size, L[k - 1][1]))
    return out


if __name__ == "__main__":
    P = places() + marks()
    keep = {}  # one spot for every 12 m
    for x, y in P:
        keep.setdefault((int(x // 12), int(y // 12)), (x, y))
    D = jobs(keep.values())
    rank = {c: k for k, c in enumerate(CORE)}
    K = sorted(D, key=lambda k: rank.get((k[0] // 4, k[1] // 4), 999))
    R_ = {}
    t = time.time()
    print(len(P), "marks", len(K), "tiles", flush=True)
    with Pool(3, setup) as p:
        for n, (k, v) in enumerate(p.imap(one, [(k, D[k]) for k in K])):
            R_[k] = v
            if n % 50 == 49:
                print(n + 1, len(K), round(time.time() - t), "s", flush=True)
    setup()
    os.makedirs(WORK + "/roofs/sun", exist_ok=True)
    D = collections.defaultdict(lambda: dict(solar=[], gone=[], pad=[]))
    n, wrong = 0, []
    for k, v in R_.items():
        if isinstance(v, str):
            wrong.append((k, v))
            continue
        for x, y, w, d, a, z, grid, l_, b_ in v[0]:
            q = round(a / (np.pi / 2))
            a -= q * np.pi / 2  # so that the rows look south as far as the house allows
            if q % 2:
                w, d = d, w
            m = int(np.ceil(w / 40))
            c, s = np.cos(a), np.sin(a)
            for e in range(m):
                o = ((e + 0.5) / m - 0.5) * w
                D[k]["solar"].append((x + c * o, y + s * o, w / m / 2, min(d, 48) / 2, a, z, 0.5 if grid > 0.125 and min(w, d) > 3 else 0.2))
                n += 1
        D[k]["gone"] += v[1]
    for x, y, size, z in pads():
        r = min(max(size / 2, 5.5), 11)
        D[int(x // T), int(y // T)]["pad"].append((x, y, r, 0 if x > 0 else np.radians(-29.24), z))
    for f in glob.glob(WORK + "/roofs/sun/*.pkl"):
        os.remove(f)
    for k, v in D.items():
        pickle.dump(dict(v), open(f"{WORK}/roofs/sun/{k[0]}_{k[1]}.pkl", "wb"))
    print(n, "panels", len(wrong), "tiles failed", wrong[:3])
