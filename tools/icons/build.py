"""Draws the famous buildings that ordinary walls can't do justice, and writes site/data/icons.json.

usage: python3 tools/icons/build.py site/data [NAME ...]      (needs numpy and shapely)

Outlines and heights come from the city's footprints and 3-D Building Model; what makes each building itself (curves, crowns, braces, window patterns, colours)
was drawn by hand from photographs and published descriptions. Small ornament is left out. The simpler shapes that stood here go out of
landmarks.json and tall.json (put a building back there by hand if it is ever taken out of the list below); run tools/shapes/pack.py next, which leaves these places out of d/ and f/.
"""
import importlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import save
from where import clear

PARTS = ['plazas', 'midtown', 'spires', 'needles', 'downtown', 'west', 'homes', 'halls', 'more', 'midtown_east', 'midtown_west', 'lower', 'wallst', 'village', 'boroughs', 'uptown']

if __name__ == '__main__':
    site, *only = sys.argv[1:]; all_ = [b for p in PARTS if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), p + '.py')) for b in importlib.import_module(p).buildings()]
    if only: all_ = [b for b in all_ if any(o.lower() in b.name.lower() for o in only)]
    save(all_, f'{site}/icons.json')
    if not only: clear(site)
