#!/usr/bin/env python3
"""Builds what big parks and stadiums show from the air and writes grounds.json, which site/js/places.js draws like squares.json, on computers only.

usage: python3 tools/grounds/build.py site/data/grounds.json [stadiums|parks ...]      (needs what tools/places/build.py needs)
Also writes tools/grounds/gone.json: outlines where a plain building stands that is drawn here. tools/icons/clear.py takes those out.
And tools/grounds/trees-gone.json: ground on which no tree may stand; python3 tools/places/clear_trees.py site/data tools/grounds/trees-gone.json takes those out.
"""
import importlib, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/../places', HERE + '/..']
import kit
from squeeze import text

if __name__ == '__main__':
    out, *only = sys.argv[1:]; gone = []; trees = []
    for m in only or ['stadiums', 'parks', 'central']: m = importlib.import_module(m); m.build(); gone += m.GONE; trees += getattr(m, 'TREES', [])
    kit.save(out); json.dump(text(json.load(open(out))), open(out, 'w'), separators=(',', ':'), ensure_ascii=False)
    if not only: json.dump(gone, open(HERE + '/gone.json', 'w'), separators=(',', ':')); json.dump(dict(trees=trees), open(HERE + '/trees-gone.json', 'w'), separators=(',', ':'))
