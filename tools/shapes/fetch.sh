#!/bin/sh
# Downloads the city's 3-D building model (2014) and laser scan (2017), and makes site/data/d and the city's share of site/data/f from them.
# usage: sh tools/shapes/fetch.sh OLD site/data <data/metro>/tracks.json      after tools/photo/fetch.sh, whose $PHOTO_WORK it shares. Needs 25 GB free, about half an hour of
# download (about 43 GB pass through) and numpy pandas shapely pyogrio pyproj laspy[lazrs] numba opencv-python-headless urllib3
# OLD is a copy of site/data as metro/buildings.py leaves it, with b/ and the city's boxes in m/ and f/, which pack.py takes out of site/data.
set -e
export PHOTO_WORK="${PHOTO_WORK:-/tmp/w}"; W="$PHOTO_WORK/shapes"; D=$(dirname "$0"); mkdir -p "$W/model" "$W/cells"
[ -d "$W/model/DA_WISE_Multipatch" ] || { curl -fsSL --retry 4 -o "$W/model.zip" https://maps.nyc.gov/download/3dmodel/DA_WISE_Multipatch.zip; unzip -q -o -d "$W/model" "$W/model.zip"; }
python3 "$D/model.py"; python3 "$D/gather.py" "$1" "$3"
for i in 0 1 2 3; do python3 "$D/scan.py" $i 4 & done; wait
rm -f "$W"/tidy_*.npy "$W/looks.npy"; python3 "$D/roofs.py"; python3 "$D/pack.py" "$1" "$2"
