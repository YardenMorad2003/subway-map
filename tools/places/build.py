#!/usr/bin/env python3
"""Builds the famous squares and what stands in them, and writes places.json.

usage: python3 tools/places/build.py site/data/places.json [MODULE ...]      (needs numpy, scipy, scikit-image, trimesh, embreex, fast_simplification and mapbox_earcut)
With modules (statues, monuments, squares, rides, times) only those are built, to try them: give another file then, and look at it with look.mjs.
"""
import importlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit

MODULES = ['statues', 'monuments', 'squares', 'rides', 'times']

if __name__ == '__main__':
    out, *only = sys.argv[1:]
    for name in only or MODULES:
        if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), name + '.py')): importlib.import_module(name).build()
    kit.save(out)
