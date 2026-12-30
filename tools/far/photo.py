#!/usr/bin/env python3
"""Our own photo sheets of 8 x 8 km (site/data/p/1) as plain numbers for masses.mjs, and those of 32 x 32 km for where there are none.   photo.py site/data WORK"""
import os
import sys
from PIL import Image

site, work = sys.argv[1:3]
for level in '1', '2':
    os.makedirs(f'{work}/{level}', exist_ok=True)
    for f in os.listdir(f'{site}/p/{level}'):
        with open(f'{work}/{level}/{f[:-5]}.rgb', 'wb') as out: out.write(Image.open(f'{site}/p/{level}/{f}').convert('RGB').tobytes())
