"""Packs the pictures of rooms.py, and two drawn here, into the one the map loads.

usage: python3 tools/shops/pack.py WORK site/data      needs numpy, pillow, scipy

site/data/shops.webp: pictures of 512 x 304 in two columns, in the order of LAYERS (site/js/shops.js has the same list), then for each a grey one of 256 x 152, four in a row: for rooms how far in things are (0 at the
window, 255 five metres in), for the others what is there (255) and what is clear (0).
"""
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.ndimage import distance_transform_edt, gaussian_filter, grey_closing, grey_opening

ROOMS = 'deli market cafe restaurant bar pizza clothes books pharmacy bank salon spa laundry wine thrift phones office empty'.split(); SHOWS = 'food cakes curtain figures gifts bottles care plants shoes tools seats'.split()
LAYERS = ROOMS + ['show_' + s for s in SHOWS] + ['fruit', 'flowers', 'papers', 'scrawl']; W, H, R = 512, 304, random.Random(4)
font = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', s)


def papers():
    """Eight things to stick on a window or a door: a menu, a notice of opening hours, posters, small signs."""
    k = 4; m = Image.new('RGB', (W * k, H * k), '#f4f1e8'); d = ImageDraw.Draw(m); w, h = W * k // 4, H * k // 2
    def lines(x, y, x1, y1, ink, step=26, price=True):
        while y < y1: d.rectangle([x, y, x + (x1 - x) * R.uniform(.4, .68), y + 7], fill=ink); price and d.rectangle([x1 - 50, y, x1, y + 7], fill=ink); y += step
    def say(t, x, y, size, ink): d.text((x, y), t, font=font(size), fill=ink, anchor='mm')
    at = lambda i: (i % 4 * w, i // 4 * h)
    x, y = at(0); d.rectangle([x, y, x + w, y + h], fill='#f6f0e0'); say('MENU', x + w / 2, y + 60, 64, '#7a1f18'); lines(x + 50, y + 130, x + w - 50, y + h - 40, '#3a342c')
    x, y = at(1); d.rectangle([x, y, x + w, y + h], fill='#16181a'); say('HOURS', x + w / 2, y + 80, 58, '#f4f4f0'); lines(x + 70, y + 170, x + w - 70, y + h - 120, '#e8e8e0', 52)
    x, y = at(2); d.rectangle([x, y, x + w, y + h], fill='#c4181e'); say('SALE', x + w / 2, y + h * .45, 150, '#ffffff'); d.rectangle([x + 60, y + h * .66, x + w - 60, y + h * .69], fill='#ffffff')
    x, y = at(3); d.rectangle([x, y, x + w, y + h], fill='#1a4c9a'); say('ATM', x + w / 2, y + h * .42, 170, '#ffffff'); d.rectangle([x + 70, y + h * .62, x + w - 70, y + h * .75], fill='#f0c020')
    x, y = at(4); d.rectangle([x, y, x + w, y + h], fill='#f2c84a'); d.ellipse([x + 90, y + 110, x + w - 90, y + w - 70], fill='#d8432a'); d.polygon([(x, y + h), (x, y + h * .7), (x + w * .5, y + h * .55), (x + w, y + h * .78), (x + w, y + h)], fill='#1f5a5a')
    x, y = at(5); d.rectangle([x, y, x + w, y + h], fill='#22303c'); [d.rectangle([x + 60 + i * 80, y + h * (.75 - .5 * abs(math.sin(i * 1.7 + 1))), x + 115 + i * 80, y + h * .78], fill=c) for i, c in enumerate(['#e8674a', '#f0c050', '#58b0a0', '#e8e0d0', '#e8674a'])]; lines(x + 60, y + h * .84, x + w - 60, y + h - 30, '#e8e0d0', 30, False)
    x, y = at(6); d.rectangle([x, y, x + w, y + h], fill='#fafaf6'); say('WE ARE', x + w / 2, y + 170, 74, '#20242a'); say('OPEN', x + w / 2, y + 290, 128, '#1b7a3c'); lines(x + 90, y + 420, x + w - 90, y + h - 60, '#808080', 34, False)
    x, y = at(7); d.rectangle([x, y, x + w, y + h], fill='#e4dccb')
    for i in range(6): a, b = x + 40 + i % 2 * 235, y + 40 + i // 2 * 185; d.rectangle([a, b, a + 200, b + 160], fill=R.choice(['#b0603a', '#d8a040', '#7a8a3c', '#a83a2a', '#c8884a'])); d.ellipse([a + 35, b + 20, a + 165, b + 140], fill='#f4f0e6'); d.ellipse([a + 60, b + 45, a + 140, b + 115], fill=R.choice(['#c84a2a', '#d8a030', '#6a8a30', '#8a4a28']))
    return m.resize((W, H), Image.LANCZOS), Image.new('L', (256, 152), 255)


def far_away(m):
    """How far in things are, made calm: thin things (lamps, chair legs) go to what is behind them and gaps close, because the look into the room (site/js/shops.js) tears what has ragged edges."""
    v = np.array(m.resize((256, 152), Image.LANCZOS)); v = grey_closing(v, (7, 7)); v = grey_opening(v, (9, 9)); return Image.fromarray(np.clip(gaussian_filter(v.astype(float), 1.6), 0, 255).astype(np.uint8))


def scrawl():
    """Spray paint on a shutter, no words: two quick tags, and two rows of fat outlined shapes. One in each quarter of the picture."""
    k = 3; tone = Image.new('RGB', (W * k, H * k), '#20242c'); mask = Image.new('L', tone.size, 0); d, a = ImageDraw.Draw(tone), ImageDraw.Draw(mask); q = W * k / 4
    def spray(points, wide, ink):
        for x, y in points: d.ellipse([x - wide * 1.5, y - wide * 1.5, x + wide * 1.5, y + wide * 1.5], fill=ink); a.ellipse([x - wide, y - wide, x + wide, y + wide], fill=255)
    for g, ink in ((0, '#16161b'), (2, '#b9bec4')):   # one line of loops, each of another height, and a stroke under it
        t = np.linspace(0, 1, 900); n = 5; high = np.interp(t * n, range(n + 1), [R.uniform(28, 95) for _ in range(n + 1)]); lean = np.interp(t * n, range(n + 1), [R.uniform(20, 52) for _ in range(n + 1)]); x, y = g * q + q * (.16 + .62 * t) + lean * np.cos(t * n * 2 * np.pi), H * k * R.uniform(.42, .56) - high * np.sin(t * n * 2 * np.pi) - 30 * t
        spray(zip(x, y), 7, ink); u = np.linspace(0, 1, 300); spray(zip(g * q + q * (.12 + .74 * u), H * k * .68 - 40 * u + 14 * np.sin(u * 7)), 6, ink)
    for g, fill, edge in ((1, '#c9ccd2', '#1b1d26'), (3, '#3f8fb5', '#0e1a2c')):   # shapes that lean on each other
        for i in range(3):
            cx, cy, t = g * q + q * (.24 + .25 * i), H * k * .56 + R.uniform(-22, 22), np.linspace(0, 2 * np.pi, 90); r = 74 * (1 + .20 * np.sin(2 * t + R.uniform(0, 6)) + .13 * np.sin(3 * t + R.uniform(0, 6))); out = list(zip(cx + r * np.cos(t) * .92, cy + r * np.sin(t) * 1.35)); a.polygon(out, fill=255); d.polygon(out, fill=fill); spray(out, 6, edge); h = R.uniform(-14, 14); spray([(cx + h + v * R.uniform(.9, 1.1), cy - 30 + v * 1.6) for v in range(0, 32, 2)], 6, edge)
    return tone.resize((W, H), Image.LANCZOS), mask.filter(ImageFilter.GaussianBlur(3)).resize((256, 152), Image.LANCZOS)


if __name__ == '__main__':
    work, site = sys.argv[1:3]; n = len(LAYERS); top = (n + 1) // 2 * H; out = Image.new('RGB', (W * 2, top + (n + 3) // 4 * 152))
    for i, name in enumerate(LAYERS):
        if name in ('papers', 'scrawl'): c, a = globals()[name]()
        else:
            p = f'{work}/{name}.png'
            if not os.path.exists(p): print('missing', name); continue
            m = Image.open(p)
            if name in ROOMS: c, a = m.convert('RGB').resize((W, H), Image.LANCZOS), far_away(Image.open(f'{work}/{name}_far.png').convert('L'))
            else:   # colours run on beyond the edges of things, or these would get dark rims
                v = np.array(m.convert('RGBA')); near = distance_transform_edt(v[..., 3] < 200, return_distances=False, return_indices=True); v[..., :3] = v[..., :3][tuple(near)]; c = Image.fromarray(v[..., :3]).filter(ImageFilter.GaussianBlur(.3)).resize((W, H), Image.LANCZOS); a = Image.fromarray(v[..., 3]).resize((256, 152), Image.LANCZOS)
                if (v[..., 3] < 200).any(): far = np.array(a.resize((W, H))) < 8; q = np.array(c); q[far] = q[~far].mean(0); c = Image.composite(Image.fromarray(q).filter(ImageFilter.GaussianBlur(6)), c, Image.fromarray((far * 255).astype(np.uint8)))
        out.paste(c, (i % 2 * W, i // 2 * H)); out.paste(a.convert('RGB'), (i % 4 * 256, top + i // 4 * 152))
    out.save(site + '/shops.webp', quality=int(os.environ.get('Q', '66')), method=6); print(out.size, os.path.getsize(site + '/shops.webp') // 1000, 'KB')
