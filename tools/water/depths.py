#!/usr/bin/env python3
"""How deep the rivers, the harbour and the bays are, for the colour of the water (site/js/water.js).

    python3 tools/water/depths.py site/data/depths.png [WORK]        (needs numpy, opencv-python-headless and Pillow)

From the federal mosaic of elevation models of the coasts (NOAA National Centers for Environmental Information, "DEM_all"; a work of the US government, public domain): one picture of the whole city is asked for,
17 MB, kept in WORK. Measured: the depths, on a grid of about 25 m, as surveyed over many years, so a channel dredged since may be shallower here than it is.
The file is a grey picture, one place every 50 m, north at the top: 8 steps of grey for a metre of depth below the sea's mean level, 255 for 31.9 m and more. Where the model has land but the map may have water
(under piers, in narrow slips, in ponds, which it does not know) the nearest depth is written, at most SLIP metres, since such places are shallow. Map metres as everywhere: x = (lon + 73.95) * 84478, y = (lat - 40.73) * 111049.
The box is written in site/js/water.js (DEPTHS): change both together."""
import os, sys, urllib.request
import cv2, numpy as np
from PIL import Image
OUT = sys.argv[1]; WORK = sys.argv[2] if len(sys.argv) > 2 else '/tmp/depths'
BOX = (-27200, -27200, 22400, 23200); STEP = 50; SLIP = 4.0   # west, south, east, north in map metres
lon = lambda x: x / 84478 - 73.95; lat = lambda y: y / 111049 + 40.73
w, h = (BOX[2] - BOX[0]) // STEP, (BOX[3] - BOX[1]) // STEP
os.makedirs(WORK, exist_ok=True); raw = os.path.join(WORK, 'depths.tif')
if not os.path.exists(raw):
    url = ('https://gis.ngdc.noaa.gov/arcgis/rest/services/DEM_mosaics/DEM_all/ImageServer/exportImage?bbox=%.5f,%.5f,%.5f,%.5f&bboxSR=4326&imageSR=4326&size=%d,%d'
           '&format=tiff&pixelType=F32&interpolation=RSP_BilinearInterpolation&f=image') % (lon(BOX[0]), lat(BOX[1]), lon(BOX[2]), lat(BOX[3]), w * 2, h * 2)
    urllib.request.urlretrieve(url, raw + '.part'); os.rename(raw + '.part', raw)
a = np.array(Image.open(raw), np.float32); assert a.shape == (h * 2, w * 2), a.shape
wet = a < -.2; deep = np.where(wet, -a, 0)
# The nearest water for every place on land, and its depth.
_, label = cv2.distanceTransformWithLabels((~wet).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
ys, xs = np.nonzero(wet); at = np.zeros(label.max() + 1, np.float32); at[label[ys, xs]] = deep[ys, xs]
deep = np.where(wet, deep, np.minimum(at[label], SLIP))
deep = cv2.resize(cv2.GaussianBlur(deep, (0, 0), 1.2), (w, h), interpolation=cv2.INTER_AREA)
Image.fromarray(np.clip(np.round(deep * 8), 0, 255).astype(np.uint8)).save(OUT, optimize=True)
print(OUT, w, 'x', h, os.path.getsize(OUT), 'bytes; water in the model:', round(float(wet.mean()) * 100), '%; deepest', round(float(-a.min()), 1), 'm')
