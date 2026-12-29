"""Keeps the city's photos from above for the squares where most stands on roofs.

usage: python3 tools/roofs/photos.py      into $PHOTO_WORK/roofs/ph; about ten minutes and 2 GB, goes on where it stopped

The city's photo service has each year cut into tiles. They are true pictures from above: roofs lie where the map has them, to a quarter of a metre.
2014 (Manhattan only) and 2016 were taken with leaves on the trees, 2018 in late April, 2020 to 2024 in March and April with a low sun.
"""

import math, os, time, numpy as np, cv2, urllib3
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Pool

KX, KY, LO, LA = 84478, 111049, -73.95, 40.73
T, PAD, RES = 500, 20, 0.25
N = int((T + 2 * PAD) / RES)
WORK = os.environ.get("PHOTO_WORK", "/tmp/w")
YEARS = ["14", "16", "18", "20", "22", "24"]
# squares of 2 km, the most important first: Manhattan below 96th Street, Brooklyn's brownstones and waterfront, Long Island City, then the others with most buildings
CORE = [
    (-3, 0),
    (-3, 1),
    (-3, -1),
    (-2, 0),
    (-2, 1),
    (-2, 2),
    (-1, 2),
    (-1, 3),
    (-2, -1),
    (-2, 3),
    (-2, -2),
    (-2, -3),
    (-1, 1),
    (-1, 0),
    (0, 1),
    (0, 3),
    (0, 2),
    (-1, -1),
    (-3, -3),
    (-1, -2),
    (-1, -3),
    (-2, -4),
    (0, -1),
    (0, 4),
    (-1, 4),
    (0, 5),
    (0, -2),
    (-3, -2),
    (2, 7),
    (1, 5),
    (-1, -4),
    (0, 6),
    (1, 6),
    (2, 6),
    (1, 4),
    (0, -3),
    (-1, -5),
    (0, -4),
    (2, 5),
    (1, 7),
    (5, 1),
    (1, -3),
    (1, 2),
    (1, 1),
    (-2, -6),
    (-3, -5),
    (1, -4),
    (-1, -6),
    (1, -2),
    (-1, -7),
]
NAME = {"16": "NYC_Orthos_2016", "18": "NYC_Orthos_2018", "20": "NYC_Orthos_-_2020", "22": "NYC_Orthos_2022", "24": "NYC_Orthos_2024", "14": "NYC_Orthos_2014", "12": "NYC_Orthos_2012"}
more = dict(
    maxsize=32,
    ca_certs=os.environ.get("SSL_CERT_FILE") or os.environ.get("CURL_CA_BUNDLE"),
    retries=urllib3.Retry(4, backoff_factor=0.5, status_forcelist=[429, 500, 502, 503, 504]),
    timeout=urllib3.Timeout(connect=8, read=15),
)
pool = urllib3.ProxyManager(os.environ["HTTPS_PROXY"], **more) if os.environ.get("HTTPS_PROXY") else urllib3.PoolManager(**more)


def tx(x, z):
    return (np.asarray(x) / KX + LO + 180) / 360 * 2**z


def ty(y, z):
    return (1 - np.arcsinh(np.tan(np.radians(np.asarray(y) / KY + LA))) / math.pi) / 2 * 2**z


def tile(y, z, i, j):
    r = pool.request("GET", f"https://tiles.arcgis.com/tiles/yG5s3afENB5iO9fj/arcgis/rest/services/{NAME[y]}/MapServer/tile/{z}/{j}/{i}", headers={"User-Agent": "Mozilla/5.0"})
    if r.status != 200:
        return None
    im = cv2.imdecode(np.frombuffer(r.data, np.uint8), cv2.IMREAD_COLOR)
    return im


def area(y, z, x0, y1, w, h, res, ex=None):
    """north-up picture (BGR), top left corner (x0,y1), w x h pixels of res metres"""
    gx = tx(x0 + (np.arange(w) + 0.5) * res, z) * 256
    gy = ty(y1 - (np.arange(h) + 0.5) * res, z) * 256
    a, b, c, d = int(gx[0] // 256), int(gx[-1] // 256), int(gy[0] // 256), int(gy[-1] // 256)
    im = np.zeros(((d - c + 1) * 256, (b - a + 1) * 256, 3), np.uint8)

    def one(q):
        i, j = q
        t = tile(y, z, i, j)
        if t is not None and t.shape[:2] == (256, 256):
            im[(j - c) * 256 : (j - c + 1) * 256, (i - a) * 256 : (i - a + 1) * 256] = t

    own = ex or ThreadPoolExecutor(48)
    list(own.map(one, [(i, j) for i in range(a, b + 1) for j in range(c, d + 1)]))
    step = gx[1] - gx[0]
    if step > 1.6:
        k = int(round(step))
        im = cv2.blur(im, (k, k))
    mx = np.tile((gx - a * 256 - 0.5).astype(np.float32), (h, 1))
    my = np.tile((gy - c * 256 - 0.5).astype(np.float32)[:, None], (1, w))
    return cv2.remap(im, mx, my, cv2.INTER_LINEAR)


def load(y, tx, ty):
    f = f"{WORK}/roofs/ph/{y}/{tx}_{ty}.jpg"
    return cv2.imread(f) if os.path.exists(f) else None


def one(q):
    tx, ty, y = q
    f = f"{WORK}/roofs/ph/{y}/{tx}_{ty}.jpg"
    if os.path.exists(f):
        return
    try:
        im = area(y, 19, tx * T - PAD, (ty + 1) * T + PAD, N, N, RES, EX)
        cv2.imwrite(f + ".part.jpg", im, [1, 93])
        os.replace(f + ".part.jpg", f)
    except Exception as e:
        print("failed", q, repr(e)[:150], flush=True)


def init():
    global EX
    EX = ThreadPoolExecutor(14)
    cv2.setNumThreads(1)


if __name__ == "__main__":
    for y in YEARS:
        os.makedirs(f"{WORK}/roofs/ph/{y}", exist_ok=True)
    todo = [(i * 4 + a, j * 4 + b, y) for i, j in CORE for a in range(4) for b in range(4) for y in YEARS if y != "14" or i >= -3 and j >= -2]
    t = time.time()
    with Pool(3, init) as p:
        for n, _ in enumerate(p.imap(one, todo)):
            if n % 100 == 99:
                print(n + 1, len(todo), round(time.time() - t), flush=True)
    print("done")
