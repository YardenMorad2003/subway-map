"""Free aerial photos as one picture: New Jersey's of 2020 (NJ Office of GIS) and the city's (NYC Office of Technology and Innovation).
   python3 tools/works/photo.py OUT.jpg x0 y0 x1 y1 zoom [nj|2016|2022|2024]      a picture of a part of the map, with a grid in metres to read places from"""
import io
import math
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image, ImageDraw

HOST = {'nj': 'https://maps.nj.gov/arcgis/rest/services/Basemap/Orthos_Natural_2020_NJ_WM/MapServer/tile'}; KEEP = os.environ.get('TILES', '/tmp/tiles')


def tile(source, z, x, y):
    path = f'{KEEP}/{source}/{z}/{x}_{y}'
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True); url = HOST.get(source, f'https://tiles.arcgis.com/tiles/yG5s3afENB5iO9fj/arcgis/rest/services/NYC_Orthos_{source}/MapServer/tile') + f'/{z}/{y}/{x}'
        for n in range(4):
            try: data = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=30).read(); break
            except Exception: data = b''; time.sleep(1 + n)
        open(path, 'wb').write(data)
    try: return Image.open(path).convert('RGB')
    except Exception: return Image.new('RGB', (256, 256), (90, 90, 90))


def mercator(x, y): return x / 84478 - 73.95, y / 111049 + 40.73


def pixel(x, y, z): lon, lat = mercator(x, y); s = math.sin(math.radians(lat)); n = 256 * 2 ** z; return (lon + 180) / 360 * n, (.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * n


class Photo:
    """at(xs, ys): colours at places of the map."""
    def __init__(self, x0, y0, x1, y1, z, source='nj'):
        self.z = z; a, d = pixel(x0, y0, z); c, b = pixel(x1, y1, z); self.tx, self.ty = int(a // 256), int(b // 256); nx, ny = int(c // 256) - self.tx + 1, int(d // 256) - self.ty + 1; self.im = Image.new('RGB', (nx * 256, ny * 256))
        with ThreadPoolExecutor(12) as pool:
            for i, j, t in pool.map(lambda v: (*v, tile(source, z, self.tx + v[0], self.ty + v[1])), [(i, j) for i in range(nx) for j in range(ny)]): self.im.paste(t, (i * 256, j * 256))
        self.a = np.asarray(self.im); lat = math.radians(mercator(0, (y0 + y1) / 2)[1]); self.metre = 156543.034 * math.cos(lat) / 2 ** z

    def where(self, x, y):
        lon, lat = x / 84478 - 73.95, y / 111049 + 40.73; s = np.sin(np.radians(lat)); n = 256 * 2 ** self.z; return (lon + 180) / 360 * n - self.tx * 256, (.5 - np.log((1 + s) / (1 - s)) / (4 * np.pi)) * n - self.ty * 256

    def at(self, x, y): u, v = self.where(np.asarray(x, float), np.asarray(y, float)); return self.a[np.clip(v.astype(int), 0, self.a.shape[0] - 1), np.clip(u.astype(int), 0, self.a.shape[1] - 1)]


if __name__ == '__main__':
    out, x0, y0, x1, y1, z, *more = sys.argv[1:]; x0, y0, x1, y1 = map(float, (x0, y0, x1, y1)); p = Photo(x0, y0, x1, y1, int(z), *(more or ['nj'])[:1]); im = p.im; d = ImageDraw.Draw(im); step = next(s for s in (50, 100, 200, 500, 1000) if (x1 - x0) / s < 14)
    for v in range(math.ceil(x0 / step) * step, int(x1) + 1, step): u = p.where(v, y0)[0]; d.line([(u, 0), (u, im.height)], fill=(255, 255, 0)); d.text((u + 3, float(p.where(v, y1)[1]) + 3), str(v), fill=(255, 0, 0), font_size=26)
    for v in range(math.ceil(y0 / step) * step, int(y1) + 1, step): u = p.where(x0, v)[1]; d.line([(0, u), (im.width, u)], fill=(255, 255, 0)); d.text((float(p.where(x0, v)[0]) + 3, u + 3), str(v), fill=(255, 0, 0), font_size=26)
    a, b = p.where(x0, y1); c, e = p.where(x1, y0); im.crop((int(a), int(b), int(c), int(e))).save(out, quality=88)
